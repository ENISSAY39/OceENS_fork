"""Démarré avec `RUN_SUMMARIES_DAEMON=1`, le site lance un daemon qui vide la file.

C'est ainsi que tourne l'image déployée : un seul processus, `oceens`, que le
déploiement règle avec `RUN_SUMMARIES_DAEMON=1`, et qui lance lui-même le
daemon de synthèses. Le jour où ce chemin casse (EPF-MDE/OceENS#135 : aucune
synthèse écrite, et rien pour le dire), les lignes restent à
`http_status = 0`. Ce test le fait tourner pour de vrai : une base semée dans un
dossier à lui, l'application dans un processus à part, comme dans l'image, et un
faux fournisseur compatible OpenAI sur 127.0.0.1. Une synthèse en attente doit
en sortir à `200`.

Il ne lance pas l'image Docker elle-même : le point d'entrée de l'image et le
réglage que le déploiement écrit restent hors de portée d'un test.
"""

import json
import os
import socket
import subprocess
import sys
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

import pytest
import requests
from sqlmodel import Session, create_engine, select

from oceens.models import Answer, LLMProvider, Prompt, Submission, Summary

MODEL = "stub-model"
STUB_SUMMARY = "Synthèse écrite par le faux fournisseur"
DEPLOY_ACTION = (
    Path(__file__).resolve().parents[1]
    / ".github"
    / "actions"
    / "deploy-to-app-service"
    / "action.yml"
)

# Large : le démarrage semé et le premier tour du daemon prennent quelques
# secondes ; au-delà, c'est que la ligne ne sortira pas de la file.
WAIT_SECONDS = 90


class _OpenAIStub(BaseHTTPRequestHandler):
    """Répond comme un fournisseur compatible OpenAI, avec un seul modèle."""

    def _answer(self, payload):
        body = json.dumps(payload).encode()
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        self._answer({"data": [{"id": MODEL}]})

    def do_POST(self):
        self.rfile.read(int(self.headers["Content-Length"]))
        self._answer(
            {
                "model": MODEL,
                "created": 1_700_000_000,
                "choices": [{"message": {"content": STUB_SUMMARY}}],
                "usage": {"prompt_tokens": 12, "completion_tokens": 7},
            }
        )

    def log_message(self, *args):
        pass


@pytest.fixture
def llm_stub():
    server = ThreadingHTTPServer(("127.0.0.1", 0), _OpenAIStub)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    yield f"http://127.0.0.1:{server.server_port}/v1"
    server.shutdown()
    server.server_close()


def free_port():
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


def environment(database_dir):
    """L'environnement de l'image, sur une base à part, sans signaux sortants."""
    env = dict(os.environ)
    env.update(
        LOCAL_DATABASE_DIR=str(database_dir),
        AUTH_MODE="dev",
        DEV_LOGIN_KEY="",
        RUN_SUMMARIES_DAEMON="1",
        # Vides plutôt qu'absentes : `load_dotenv()` ne remplace pas une
        # variable présente, même vide, par celle d'un `.env` local.
        POSTHOG_PROJECT_TOKEN="",
        POSTHOG_HOST="",
        POSTHOG_ENVIRONMENT="",
    )
    return env


def stop(process):
    """Arrête le site, et le daemon qu'il a lancé avec lui."""
    if sys.platform == "win32":
        # Pas de SIGTERM sous Windows : le site s'arrêterait sans arrêter son
        # daemon. On tue l'arbre entier.
        subprocess.run(
            ["taskkill", "/F", "/T", "/PID", str(process.pid)],
            capture_output=True,
        )
    else:
        # SIGTERM : uvicorn s'arrête proprement, et son lifespan arrête le daemon.
        process.terminate()
    try:
        process.wait(timeout=20)
    except subprocess.TimeoutExpired:
        process.kill()
        process.wait()


def wait_for(condition, what):
    deadline = time.monotonic() + WAIT_SECONDS
    while time.monotonic() < deadline:
        value = condition()
        if value:
            return value
        time.sleep(0.5)
    pytest.fail(f"{what} : rien après {WAIT_SECONDS} s")


def test_the_app_started_with_the_daemon_takes_a_summary_out_of_the_queue(
    tmp_path, llm_stub
):
    database_dir = tmp_path / "database"
    env = environment(database_dir)

    # 1. Une base semée, comme au premier démarrage de l'image.
    subprocess.run(
        [
            sys.executable,
            "-c",
            "from oceens.core.database import create_db_and_tables;"
            "from oceens.core.seed import seed_all_if_necessary;"
            "create_db_and_tables(); seed_all_if_necessary()",
        ],
        env=env,
        cwd=tmp_path,
        check=True,
        capture_output=True,
    )

    # 2. Une synthèse en attente, sur des verbatims semés, avec un prompt qui
    #    vise le faux fournisseur.
    engine = create_engine(f"sqlite:///{(database_dir / 'db_oceens.db').as_posix()}")
    with Session(engine) as session:
        survey_id, question_id = session.exec(
            select(Submission.survey_id, Answer.question_id)
            .join(Submission, Submission.submission_id == Answer.submission_id)
            .where(Answer.value.is_not(None), Answer.value != "")
        ).first()

        provider = LLMProvider(
            name="Faux fournisseur", api_type="openai", base_url=llm_stub,
            default_model=MODEL,
        )
        session.add(provider)
        session.flush()
        prompt = Prompt(
            description="Test", model=MODEL, prompt_text="{ANSWERS}",
            provider_id=provider.provider_id,
        )
        session.add(prompt)
        session.flush()
        summary = Summary(
            survey_id=survey_id, question_id=question_id,
            prompt_id=prompt.prompt_id, http_status=0,
        )
        session.add(summary)
        session.commit()
        summary_id = summary.summary_id

    # 3. Le site, dans son propre processus, réglé comme au déploiement.
    port = free_port()
    log = (tmp_path / "app.log").open("wb")
    app = subprocess.Popen(
        [sys.executable, "-m", "uvicorn", "oceens.main:app", "--port", str(port)],
        env=env,
        cwd=tmp_path,
        stdout=log,
        stderr=subprocess.STDOUT,
    )
    try:
        def answers():
            try:
                return requests.get(
                    f"http://127.0.0.1:{port}/dev/login", timeout=5
                ).status_code == 200
            except requests.RequestException:
                return False

        wait_for(answers, "le site ne répond pas")

        def status():
            with Session(engine) as session:
                row = session.get(Summary, summary_id)
                return row if row.http_status != 0 else None

        row = wait_for(status, f"la synthèse {summary_id} est restée à http_status = 0")
    finally:
        stop(app)
        log.close()
        engine.dispose()

    output = (tmp_path / "app.log").read_text(encoding="utf-8", errors="replace")
    assert row.http_status == 200, f"{row.http_status} {row.metadata_text}\n{output}"
    assert STUB_SUMMARY in row.summary_text
    assert (row.input_tokens, row.output_tokens) == (12, 7)


def test_every_deploy_asks_the_app_to_start_the_daemon():
    """Sans ce réglage, l'image ne lance pas le daemon : le test ci-dessus le pose."""
    assert "RUN_SUMMARIES_DAEMON=1" in DEPLOY_ACTION.read_text(encoding="utf-8")
