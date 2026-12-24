"""Durées des jobs de synthèse lues dans les logs, pour le test de l'ADR 0002.

Les lignes sont construites avec `format_metadata_text`, la fonction même dont
le daemon tire la phrase qu'il journalise : si elle change de forme, ces tests
cassent avant que le script ne lise zéro durée sur staging.
"""

import importlib.util
import sys
from datetime import datetime
from pathlib import Path

import pytest

from oceens.services.llm_client import format_metadata_text

SCRIPT = Path(__file__).resolve().parents[1] / "scripts" / "summary_job_durations.py"
_spec = importlib.util.spec_from_file_location("summary_job_durations", SCRIPT)
durations = importlib.util.module_from_spec(_spec)
# `dataclass` cherche le module de la classe dans sys.modules.
sys.modules[_spec.name] = durations
_spec.loader.exec_module(durations)


def daemon_line(summary_id, seconds, model="ministral-14b-latest", minute=5):
    """Une ligne du log Docker d'App Service, telle que le daemon l'écrit."""
    metadata_text = format_metadata_text(
        {
            "model": model,
            "created_at": datetime(2026, 12, 24, 13, minute),
            "duration_s": seconds,
        }
    )
    return (
        f"2026-12-24T13:{minute:02d}:00.0000000Z INFO:     "
        f"Synthèse {summary_id} : {metadata_text}"
    )


def test_reads_the_duration_model_and_id_of_a_successful_job():
    jobs = durations.parse_jobs([daemon_line(12, 3.4)])

    assert jobs == [
        durations.Job(
            summary_id=12,
            model="ministral-14b-latest",
            date="24/12/2026 13:05",
            seconds=3.4,
        )
    ]


def test_ignores_the_lines_that_carry_no_duration():
    lines = [
        '2026-12-24T13:00:00Z INFO:     127.0.0.1:1 - "GET / HTTP/1.1" 200 OK',
        "INFO:     Synthèse 7 : 3 verbatims, modèle ministral-14b-latest",
        "ERROR:     Synthèse 8 : réponse vide (HTTP 500) — boom — réponse brute : {}",
        # Sous 0,05 s (cache), la phrase n'a pas de « en Xs » : pas une durée.
        daemon_line(9, 0.01),
    ]

    assert durations.parse_jobs(lines) == []


def test_a_line_seen_twice_counts_once():
    line = daemon_line(12, 3.4)

    assert len(durations.parse_jobs([line, line])) == 1


def test_a_sentence_copied_from_the_visualisation_page_counts_without_an_id():
    page = "Réponse synthétisée par ministral-14b-latest le 24/12/2026 13:05 en 4.0s"

    (job,) = durations.parse_jobs([page])

    assert job.summary_id is None
    assert job.seconds == 4.0


def test_takes_the_last_ten_in_log_order():
    lines = [daemon_line(i, float(i)) for i in range(1, 13)]

    report = durations.summarise(durations.parse_jobs(lines), count=10)

    assert [job.summary_id for job in report.jobs] == list(range(3, 13))
    assert report.mean == pytest.approx(7.5)


def test_a_mean_at_the_threshold_still_holds():
    lines = [daemon_line(i, 24.2) for i in range(10)]

    report = durations.summarise(durations.parse_jobs(lines), count=10)

    assert report.holds
    assert report.factor == pytest.approx(1.1)


def test_a_mean_above_the_threshold_breaks_the_estimate():
    lines = [daemon_line(i, 33.0) for i in range(10)]

    report = durations.summarise(durations.parse_jobs(lines), count=10)

    assert not report.holds
    assert report.factor == pytest.approx(1.5)


def test_fewer_jobs_than_asked_is_not_a_measurement(tmp_path, capsys):
    log = tmp_path / "2026_12_24_machine_default_docker.log"
    log.write_text("\n".join(daemon_line(i, 5.0) for i in range(3)), encoding="utf-8")

    exit_code = durations.main([str(tmp_path)])

    assert exit_code == 1
    assert "3 successful jobs found, 10 needed" in capsys.readouterr().out


def test_reads_the_docker_logs_of_a_downloaded_folder_in_date_order(tmp_path, capsys):
    logs = tmp_path / "LogFiles"
    logs.mkdir()
    (logs / "2026_12_25_m_default_docker.log").write_text(
        "\n".join(daemon_line(i, 30.0) for i in range(10, 15)), encoding="utf-8"
    )
    (logs / "2026_12_24_m_default_docker.log").write_text(
        "\n".join(daemon_line(i, 10.0) for i in range(10)), encoding="utf-8"
    )

    exit_code = durations.main([str(tmp_path)])

    out = capsys.readouterr().out
    assert exit_code == 0
    # Les 10 derniers : 5 du 24 (10 s) puis les 5 du 25 (30 s).
    assert "mean 20.0 s" in out
    assert "holds" in out
