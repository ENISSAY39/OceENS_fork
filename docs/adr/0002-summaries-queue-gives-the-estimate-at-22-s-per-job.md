---
status: accepted
---

# The summaries queue gives the estimated time left, at a fixed 22 s per job

A survey's **estimated time left** is every pending job in the whole **summaries queue**, from
every survey, × a fixed 22 s, and not that survey's own jobs, nor a duration learned at run
time. The summaries daemon takes the first pending row with no ordering by survey
([`summaries_generator_daemon.py:339-341`](../../src/oceens/summaries_generator_daemon.py#L339-L341)),
so nothing promises a survey that its jobs come before another's; 22 s is the mean of the
10 successful jobs measured on 25/09/2026
([`design-document-v1.md:34`](../../issue-107-measurements/design-document-v1.md),
[`results.jsonl`](../../issue-107-measurements/results.jsonl)), and the estimate is a sum of
durations, so it takes the mean, not the median. The number lives in one place,
[`_progress.py:10`](../../src/oceens/summary_progress/_progress.py#L10), and is applied at
[`_progress.py:48-55`](../../src/oceens/summary_progress/_progress.py#L48-L55).

## When it stops holding

**The estimate holds while exactly one summaries daemon takes jobs from the summaries queue
and the mean duration of the last 10 successful jobs, read from their `metadata_text`, stays
at or below 24.2 s; it breaks as soon as no daemon or a second daemon runs against the same
database, or that mean goes above 24.2 s.**

- **"Exactly one".** 1 is the code's own number: one process runs the loop, and nothing
  claims a row before it is finished (`http_status` only leaves 0 in `finish_summary`,
  [`summaries_generator_daemon.py:120-130`](../../src/oceens/summaries_generator_daemon.py#L120-L130)).
  A second daemon would read the same `.first()` row as the first one.
- **24.2 s is 22 s + 10 %.** The 10 % is a tolerance chosen here, **not measured**. It is
  anchored on the gap the Design Document already judged worth correcting: multiplying by
  the 20 s median instead of the 22 s mean "runs 10 % short"
  ([`design-document-v1.md:98`](../../issue-107-measurements/design-document-v1.md)).
  "The last 10" matches the 10 jobs the constant was measured on.
- **What makes the mean go up, from what is known.** The GPU behind Ollama EPF generates one
  at a time and is shared with the GenAI course, and waiting for it counts inside the job
  ([`design-document-v1.md:74, 80`](../../issue-107-measurements/design-document-v1.md)); the
  slowest measured job took 58.3 s. Real surveys have more answers per job than the seed, so
  the job duration (assumption B) is likely to be higher (line 33). And the deployed staging and production do not use the
  measured model: they run `ministral-14b-latest` on Mistral
  ([`action.yml:72-73`](../../.github/actions/deploy-to-app-service/action.yml#L72-L73)),
  while 22 s was measured on `gemma4:26b` on Ollama EPF. **Whether 22 s holds on the deployed
  fork is not measured.**
- **What does not break it: the size of the queue.** The estimate counts the whole queue, so
  a third survey of 85 jobs raises it to 5 610 s and it is shown as it is
  ([`tests/test_summary_progress.py:55-66`](../../tests/test_summary_progress.py#L55-L66)).
  A long queue breaks requirement D (1 h 30), not the estimate: D holds without any estimate
  up to 245 jobs in the queue at 22 s, and up to 45 jobs if every job hits the 120 s cap
  ([`design-document-v1.md:56-60`](../../issue-107-measurements/design-document-v1.md)).
  Beyond that, the estimate is what keeps D, which is why its own limits are recorded here.

## What the user sees when it breaks

**Today, a wrong number, not nothing:** the three dashboards call `progress()` since #33.
`summaries_progress` wraps it ([`routers/pages.py:21-28`](../../src/oceens/routers/pages.py#L21-L28))
and `program_manager_dashboard`, `facilitator_dashboard` and `admin_dashboard` call it
([lines 371, 800, 967](../../src/oceens/routers/pages.py#L371)). The survey list shows
"Résumés : 12/85 · il reste environ 26 min · 1 en échec"
([`part_show_surveys.html:243-249`](../../src/oceens/templates/template_parts/part_show_surveys.html#L243-L249)),
and the same figures in the title of the generation icon
([lines 354-363](../../src/oceens/templates/template_parts/part_show_surveys.html#L354-L363)).
A broken estimate is therefore visible only as a figure that looks right and is not. The
test is [`tests/test_dashboards_summary_progress.py:88-106`](../../tests/test_dashboards_summary_progress.py#L88-L106).
What follows is what the user sees, now that the dashboards show `estimated_seconds_left`
(ENISSAY39/OceENS_fork#27, merged in #33).

The estimate is a count × 22 s, not a clock: it only drops by 22 s each time a job leaves
the queue.

| What breaks | What the user sees | Measured or not |
|---|---|---|
| The mean job is *m* s, above 24.2 s | An estimate that drops more slowly than the clock, short by a factor *m*/22. At the slowest measured job (58.3 s) that is ×2.65; at the 120 s cap it is ×5.45: "about 31 min" for 85 jobs, when the survey can take up to 2 h 50. The estimate never reaches zero while the survey has jobs pending ([`_progress.py:48-55`](../../src/oceens/summary_progress/_progress.py#L48-L55)); it is only too low all the way. | Factors computed from measured durations; no run was observed with a mean above 22 s. |
| No daemon (it crashed, or was never started) | An estimate that never moves, and a survey that never finishes. Nothing in `main.py` restarts the daemon once its process is gone ([`main.py:69-86, 145-157`](../../src/oceens/main.py#L69-L86): it is started once, in `lifespan`, and only stopped), and upstream issue 157 (tracked on the fork as ENISSAY39/OceENS_fork#22) describes a way it dies. | The crash is described upstream, not measured here. |
| A second daemon on the same database (for example `RUN_SUMMARIES_DAEMON=1` where `launch.sh` already starts one; `main.py:72-74` says `launch.sh` does it in production) | Both daemons pick the same row, since nothing claims it. **Hypothesis, not measured:** on Ollama EPF the two calls wait for the same GPU, so each job takes up to twice as long and the estimate is up to 2× too short; on a cloud provider the estimate stays about right but every job is paid twice, and `input_tokens` / `output_tokens` record only the last call. | Not measured. |

Two failures leave the estimate **too long**, on the safe side, and are not breaks: an
outage, where jobs fail in 0.1 to 0.2 s each
([`design-document-v1.md:100`](../../issue-107-measurements/design-document-v1.md)), and a
regeneration served from the cache in 0.01 s (line 82). A survey clicked first is also
over-announced while later surveys wait behind it, since it is told about the whole queue.

## How it would be noticed

**Signals that exist:**

- **Each successful job's duration** is in its `metadata_text`, as "en *X*s", for every
  provider type: Ollama's own `total_duration`, or the measured wall-clock time for the
  OpenAI and Anthropic APIs
  ([`llm_client.py:233-235, 509, 564`](../../src/oceens/services/llm_client.py#L233-L235)).
  Testing the condition: read the last 10 rows at `http_status = 200` whose `metadata_text`
  has an "en *X*s", and average *X*. Durations under 0.05 s are not written (line 234).
- **The same sentence is logged** by the daemon, "Synthèse *id* : *metadata_text*"
  ([`summaries_generator_daemon.py:294-295`](../../src/oceens/summaries_generator_daemon.py#L294-L295)),
  and sent to PostHog Logs under `oceens-summaries` when `POSTHOG_*` are set
  ([lines 319-323](../../src/oceens/summaries_generator_daemon.py#L319-L323); the deploy
  writes them, [`action.yml:75-80`](../../.github/actions/deploy-to-app-service/action.yml#L75-L80)).
- **On the deployed fork, the log is the only one of the two that can be read.** The SQLite
  file stays on the container's own disk and is seeded again at every start
  ([`action.yml:45-46`](../../.github/actions/deploy-to-app-service/action.yml#L45-L46)),
  and the image runs no SSH server, so the rows cannot be read from outside.
  [`scripts/summary_job_durations.py`](../../scripts/summary_job_durations.py) reads the
  sentence from the Docker logs that `az webapp log download` returns, and prints the last 10
  durations, their mean, the factor mean/22 and whether the mean is above 24.2 s. Read on
  24/12/2026 on staging: the Docker logs downloaded that day cover 22 to 24/12 and hold no
  successful job, so 22 s is still not measured on `ministral-14b-latest`
  (ENISSAY39/OceENS_fork#39).
- **A second daemon** shows as the line "Synthèse *id* : *n* verbatims, modèle …"
  ([lines 243-249](../../src/oceens/summaries_generator_daemon.py#L243-L249)) logged twice
  for the same `summary_id` within one job's duration.
- **A dead daemon** shows only as an absence: rows at `http_status = 0` and no new log line
  from `oceens-summaries` for longer than the 120 s cap plus the 30 s poll
  ([lines 51, 53](../../src/oceens/summaries_generator_daemon.py#L51-L53)).

**Signals that are missing (TODO):** nothing compares the announced estimate with the real
delay, and nothing alerts on any of the above. `summaries` has no column for when a job was
queued or finished ([`models/Summary.py`](../../src/oceens/models/Summary.py)), so the real
delay from the click cannot be read from the database, and the duration is a French sentence,
not a number (`Summary.py:83-84`). There is no saved PostHog query on these log lines, and no
heartbeat from the daemon. Until one exists, the break is noticed by a programme manager whose
summaries come later than announced.

## Considered Options

- **A per-survey estimate** (this survey's pending jobs × 22 s). Rejected: it is wrong in the
  unsafe direction. With no ordering by survey, a survey's jobs can wait behind every other
  survey's; the last of 20 programmes would read about 31 min with 1 615 jobs ahead of it
  ([`design-document-v1.md:60`](../../issue-107-measurements/design-document-v1.md)).
- **A rate read from recent `metadata_text`.** Rejected for now: the duration is a display
  sentence, not a number (`Summary.py:83-84`), so the estimate would depend on parsing a
  French label that `format_metadata_text` may reword; storing it as a number is a schema
  change, which the Spec rules out ([`spec-summary-progress.md:74`](../../issue-107-measurements/spec-summary-progress.md));
  and at the start of an evening there are few finished jobs, from 9.1 s to 58.3 s, to learn
  from. Reading `metadata_text` stays the way the break above is **detected**, by hand.
- **A hard deadline per job** (a shorter cap than 120 s). Rejected: a job that hits the cap is
  marked 504 and never retried, so a deadline turns late summaries into missing ones
  ([`design-document-v1.md:75`](../../issue-107-measurements/design-document-v1.md)), and
  "no deadline on a job brings that back under a few hours" on a campaign evening (line 14).
  It also gives the user no time to read.
- **Ordering the queue by survey**, and counting only the jobs ahead. Rejected for now: it
  changes the daemon, which the Spec leaves as it is (`spec-summary-progress.md:102, 105`),
  and the estimate would then depend on the daemon keeping that order, the same rule in two
  places. Which survey goes first is a product choice nobody has made.
- **Capping what is shown** (for example "more than 1 h 30"). Rejected: a long delay must be
  announced, not hidden; the estimate is never capped (`spec-summary-progress.md:60`,
  [`tests/test_summary_progress.py:46-52`](../../tests/test_summary_progress.py#L46-L52)).
- **The 20 s median.** Rejected: the estimate is a sum of durations, so the mean is the one
  to multiply by ([`_progress.py:7-9`](../../src/oceens/summary_progress/_progress.py#L7-L9)).

Line numbers were read on `feat/28-adr-summary-estimate`, from `f2b04b7`, and re-read at
`d89e57b` (after #33): those into `routers/pages.py`, `part_show_surveys.html` and `main.py`
moved and were updated; the others were checked and still hold. They may move again.
