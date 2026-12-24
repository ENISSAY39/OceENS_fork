#!/usr/bin/env python3
"""Mean duration of the last successful summary jobs, read from logs.

ADR 0002 (docs/adr/0002-summaries-queue-gives-the-estimate-at-22-s-per-job.md)
says the estimated time left holds while the mean of the last 10 successful
jobs stays at or below 24.2 s (22 s + 10 %). Each successful job's duration is
in its ``metadata_text``, "Réponse synthétisée par <model> le <date> en <X>s",
and the summaries daemon logs that sentence as "Synthèse <id> : <metadata_text>".

On the deployed fork, the SQLite file lives on the container's own disk and
cannot be read from outside, so this reads the sentence from text instead:

- the Docker logs of the app, from ``az webapp log download`` (unzip it and
  give the folder: every ``*_docker.log`` under it is read, in name order,
  which is date order);
- or any text file holding the sentences, such as a PostHog Logs export or the
  text of the survey's visualisation page.

Usage:
    python scripts/summary_job_durations.py LogFiles/            # the 10 last
    python scripts/summary_job_durations.py page.txt --count 10

Exit code 1 when fewer jobs than ``--count`` are found: that is not a
measurement yet.
"""

from __future__ import annotations

import argparse
import re
import statistics
import sys
from dataclasses import dataclass
from pathlib import Path

# ADR 0002: the constant the estimate multiplies by, and the mean above which
# the estimate is said to break (22 s + 10 %). Not imported from
# `oceens.summary_progress`, where the 22 is private.
SECONDS_PER_JOB = 22.0
THRESHOLD_SECONDS = 24.2

# `format_metadata_text` (src/oceens/services/llm_client.py) writes "en X.Xs"
# only for durations of 0.05 s or more: a cached answer has no duration.
_SENTENCE = re.compile(
    r"(?:Synthèse (?P<id>\d+) : )?"
    r"Réponse synthétisée par (?P<model>\S+) le "
    r"(?P<date>\d{2}/\d{2}/\d{4} \d{2}:\d{2}) en (?P<seconds>\d+(?:\.\d+)?)s"
)


@dataclass(frozen=True)
class Job:
    summary_id: int | None
    model: str
    date: str
    seconds: float


@dataclass(frozen=True)
class Report:
    jobs: list[Job]
    mean: float
    factor: float
    holds: bool


def parse_jobs(lines) -> list[Job]:
    """Every successful job in ``lines``, in order, each line counted once.

    App Service writes the same container output to more than one file, so a
    line seen twice is one job. A sentence without its "Synthèse <id>" prefix
    (copied from a page) is kept every time it appears.
    """
    jobs = []
    seen = set()
    for line in lines:
        match = _SENTENCE.search(line)
        if match is None:
            continue
        job = Job(
            summary_id=int(match["id"]) if match["id"] else None,
            model=match["model"],
            date=match["date"],
            seconds=float(match["seconds"]),
        )
        if job.summary_id is not None:
            if job in seen:
                continue
            seen.add(job)
        jobs.append(job)
    return jobs


def summarise(jobs: list[Job], count: int = 10) -> Report:
    """The mean of the last ``count`` jobs, against ADR 0002's threshold."""
    last = jobs[-count:]
    mean = statistics.fmean(job.seconds for job in last)
    return Report(
        jobs=last,
        mean=mean,
        factor=mean / SECONDS_PER_JOB,
        holds=mean <= THRESHOLD_SECONDS,
    )


def _read_lines(paths: list[Path]):
    for path in paths:
        files = sorted(path.rglob("*_docker.log")) if path.is_dir() else [path]
        for file in files:
            yield from file.read_text(encoding="utf-8", errors="replace").splitlines()


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("paths", nargs="+", type=Path, help="log files or folders")
    parser.add_argument("--count", type=int, default=10)
    args = parser.parse_args(argv)

    jobs = parse_jobs(_read_lines(args.paths))
    if len(jobs) < args.count:
        print(f"{len(jobs)} successful jobs found, {args.count} needed.")
        return 1

    report = summarise(jobs, args.count)
    print(f"The last {args.count} of {len(jobs)} successful jobs:")
    for job in report.jobs:
        summary = "?" if job.summary_id is None else job.summary_id
        print(f"  summary {summary}  {job.model}  {job.date}  {job.seconds:.1f} s")
    print(
        f"mean {report.mean:.1f} s, "
        f"median {statistics.median(j.seconds for j in report.jobs):.1f} s, "
        f"from {min(j.seconds for j in report.jobs):.1f} "
        f"to {max(j.seconds for j in report.jobs):.1f} s"
    )
    print(f"factor mean/{SECONDS_PER_JOB:g}: {report.factor:.2f}")
    if report.holds:
        print(f"At or below {THRESHOLD_SECONDS} s: the estimate holds (ADR 0002).")
    else:
        print(
            f"Above {THRESHOLD_SECONDS} s: the estimate is short by a factor "
            f"{report.factor:.2f} (ADR 0002)."
        )
    return 0


if __name__ == "__main__":
    sys.exit(main())
