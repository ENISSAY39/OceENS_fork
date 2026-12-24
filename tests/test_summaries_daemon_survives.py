"""Une ligne qui échoue n'arrête pas le daemon : il passe à la synthèse suivante.

EPF-MDE/OceENS#157 : `POST /surveys/{id}/destroy-summaries` supprime une ligne
pendant que le daemon l'écrit. `finish_summary()` lève `StaleDataError`, le
filet de sécurité réécrit la même ligne hors de tout `try`, et le daemon meurt :
rien ne le relance (`main.py`), et toute synthèse demandée ensuite reste à
`http_status = 0`.

Ces tests font tourner la vraie boucle `main()` sur une base SQLite à eux, avec
deux synthèses en attente. Le fournisseur est remplacé par une fonction locale :
aucun appel réseau, aucun coût. La boucle s'arrête quand la file est vide (au
premier `time.sleep`).
"""

from types import SimpleNamespace

import pytest
from sqlmodel import Session, SQLModel, create_engine, select

from oceens import summaries_generator_daemon as daemon
from oceens.models import Prompt, Summary

# Faux hôte PostHog et ses aides, partagés avec les tests des signaux.
from test_production_signals import (  # noqa: F401  (fixtures importées)
    exceptions_sent,
    posthog_host,
    settings_unset,
)

SURVEY_ID = 42
ANSWER = "Synthèse du faux fournisseur"


class QueueEmpty(BaseException):
    """Levée au premier `time.sleep` : la file est vide, la boucle a fini.

    `BaseException`, comme `KeyboardInterrupt` : ni le filet du daemon ni
    PostHog ne la prennent pour une erreur.
    """


@pytest.fixture
def queue(monkeypatch, tmp_path):
    """Deux synthèses en attente, sur une base à part ; retourne (engine, ids)."""
    engine = create_engine(f"sqlite:///{(tmp_path / 'queue.db').as_posix()}")
    SQLModel.metadata.create_all(engine)
    with Session(engine) as session:
        prompt = Prompt(description="Test", model="m", prompt_text="{ANSWERS}")
        session.add(prompt)
        session.flush()
        rows = [
            Summary(survey_id=SURVEY_ID, question_id=question_id,
                    prompt_id=prompt.prompt_id, http_status=0)
            for question_id in (1, 2)
        ]
        session.add_all(rows)
        session.commit()
        ids = [row.summary_id for row in rows]

    monkeypatch.setattr(daemon, "engine", engine)
    monkeypatch.setattr(daemon, "build_cache_session", lambda path: None)
    monkeypatch.setattr(daemon, "atexit", SimpleNamespace(register=lambda f: None))
    monkeypatch.setattr(daemon, "time", SimpleNamespace(sleep=_queue_empty))
    monkeypatch.setattr(daemon, "check_model", lambda provider, model, session: True)
    monkeypatch.setattr(daemon, "load_verbatims", lambda session, row: ["verbatim"])
    monkeypatch.setattr(
        daemon,
        "get_provider",
        lambda session, prompt: SimpleNamespace(provider_id=1, name="P", default_model="m"),
    )
    yield engine, ids
    engine.dispose()


def _queue_empty(seconds):
    raise QueueEmpty


def provider(on_call):
    """Un faux `ask_model` qui appelle `on_call(prompt)` puis répond 200.

    Au-delà de quatre appels, le daemon reprend la même ligne en boucle : le test
    échoue au lieu de tourner sans fin.
    """
    calls = []

    def ask_model(provider, model, prompt, session, timeout):
        calls.append(prompt)
        if len(calls) > 4:
            pytest.fail(f"le daemon reprend la même ligne en boucle : {calls}")
        on_call(len(calls))
        return ANSWER, {"model": "m"}, 200

    return ask_model, calls


def rows(engine):
    """{summary_id: http_status} de toutes les lignes restantes."""
    with Session(engine) as session:
        return {r.summary_id: r.http_status for r in session.exec(select(Summary))}


def turn_signals_on(monkeypatch, host):
    """Les réglages POSTHOG_* : `main()` démarre lui-même les signaux."""
    monkeypatch.setenv("POSTHOG_PROJECT_TOKEN", "phc_test")
    monkeypatch.setenv("POSTHOG_HOST", host)
    monkeypatch.setenv("POSTHOG_ENVIRONMENT", "test")


def test_a_row_deleted_while_it_is_written_is_dropped_and_the_next_one_is_written(
    monkeypatch, queue, posthog_host, caplog
):
    engine, (first, second) = queue

    def destroy_summaries_meanwhile(call):
        # Ce que fait `destroy_summaries()`, dans une autre session, pendant
        # que le fournisseur rédige la première synthèse.
        if call == 1:
            with Session(engine) as other:
                other.delete(other.get(Summary, first))
                other.commit()

    ask_model, calls = provider(destroy_summaries_meanwhile)
    monkeypatch.setattr(daemon, "ask_model", ask_model)
    turn_signals_on(monkeypatch, posthog_host)

    # Sur le logger du daemon lui-même : `uvicorn` ne propage pas toujours
    # jusqu'à la racine, où caplog écoute par défaut.
    daemon.logger.addHandler(caplog.handler)
    try:
        with pytest.raises(QueueEmpty):
            daemon.main()
    finally:
        daemon.logger.removeHandler(caplog.handler)

    assert rows(engine) == {second: 200}, "la ligne supprimée est réécrite, ou la suivante n'est pas faite"
    assert len(calls) == 2
    assert any(
        f"Synthèse {first} supprimée pendant sa génération" in record.getMessage()
        for record in caplog.records
    )
    sent = exceptions_sent()
    assert [e["properties"]["$exception_list"][0]["type"] for e in sent] == ["StaleDataError"]
    assert sent[0]["distinct_id"] == "oceens-summaries"
    assert sent[0]["properties"]["survey_id"] == SURVEY_ID


def test_when_the_safety_net_cannot_write_the_row_the_daemon_goes_on(
    monkeypatch, queue, posthog_host
):
    engine, (first, second) = queue

    def fails_on_the_first_row(call):
        if call == 1:
            raise RuntimeError("erreur inattendue")

    ask_model, calls = provider(fails_on_the_first_row)
    monkeypatch.setattr(daemon, "ask_model", ask_model)

    real_finish_summary = daemon.finish_summary

    def finish_summary(session, row, status, **kwargs):
        # L'écriture du filet de sécurité échoue elle aussi.
        if row.summary_id == first:
            raise RuntimeError("écriture impossible")
        real_finish_summary(session, row, status, **kwargs)

    monkeypatch.setattr(daemon, "finish_summary", finish_summary)
    turn_signals_on(monkeypatch, posthog_host)

    with pytest.raises(QueueEmpty):
        daemon.main()

    # La première reste en attente pour le prochain démarrage, sans être reprise
    # en boucle (un appel payant au fournisseur à chaque tour).
    assert rows(engine) == {first: 0, second: 200}
    assert len(calls) == 2
    sent = exceptions_sent()
    assert [str(e["properties"]["$exception_list"][0]["value"]) for e in sent] == [
        "erreur inattendue",
        "écriture impossible",
    ]
    assert {e["properties"]["survey_id"] for e in sent} == {SURVEY_ID}
