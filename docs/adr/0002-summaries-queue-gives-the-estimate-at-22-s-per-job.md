---
status: accepted
---

# The summaries queue gives the estimated time left, at a fixed 22 s per job

A survey's **estimated time left** is every pending job in the whole **summaries queue**, from
every survey, × a fixed 22 s, and not that survey's own jobs, nor a duration learned at run
time. The summaries daemon takes the first pending row with no ordering by survey
([`summaries_generator_daemon.py:345-350`](../../src/oceens/summaries_generator_daemon.py#L345-L350)),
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
  [`summaries_generator_daemon.py:121-131`](../../src/oceens/summaries_generator_daemon.py#L121-L131)).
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
  the job duration (assumption B) is likely to be higher (line 33). And a deploy does not set
  the measured model: it configures staging and production for `ministral-14b-latest`
  ([`action.yml:85-86`](../../.github/actions/deploy-to-app-service/action.yml#L85-L86)),
  while 22 s was measured on `gemma4:26b` on Ollama EPF. On staging, with a third model set by
  hand, the mean was 99.8 s and the condition was broken
  ([below](#measured-on-staging-25-december-2026)). **Whether 22 s holds on
  `ministral-14b-latest`, so on production, is not measured.**
- **What does not break it: the size of the queue.** The estimate counts the whole queue, so
  a third survey of 85 jobs raises it to 5 610 s and it is shown as it is
  ([`tests/test_summary_progress.py:55-66`](../../tests/test_summary_progress.py#L55-L66)).
  A long queue breaks requirement D (1 h 30), not the estimate: D holds without any estimate
  up to 245 jobs in the queue at 22 s, and up to 45 jobs if every job takes 120 s
  ([`design-document-v1.md:56-60`](../../issue-107-measurements/design-document-v1.md)), which
  is not the longest a job can take ([below](#120-s-is-not-a-cap-on-a-job)).
  Beyond that, the estimate is what keeps D, which is why its own limits are recorded here.

## Measured on staging, 25 December 2026

**The mean of the last 10 successful jobs was 99.8 s, above 24.2 s: the estimate was short by a
factor 4.54.** Staging ran commit `19d5035`, with `nvidia/nemotron-3.5-lightning:free` through
OpenRouter (provider type `openai`) configured by hand. The survey was "Majeure Design
Industriel Durable 5A", 85 jobs. The first 10 jobs all succeeded; the other 75 were still
pending when the log was read. Output of
[`scripts/summary_job_durations.py`](../../scripts/summary_job_durations.py) on staging's
Docker logs, times in UTC:

```
The last 10 of 10 successful jobs:
  summary 1  nvidia/nemotron-3.5-lightning:free  25/12/2026 16:09  58.7 s
  summary 2  nvidia/nemotron-3.5-lightning:free  25/12/2026 16:10  79.9 s
  summary 3  nvidia/nemotron-3.5-lightning:free  25/12/2026 16:11  87.1 s
  summary 4  nvidia/nemotron-3.5-lightning:free  25/12/2026 16:13  190.1 s
  summary 5  nvidia/nemotron-3.5-lightning:free  25/12/2026 16:16  71.1 s
  summary 6  nvidia/nemotron-3.5-lightning:free  25/12/2026 16:17  67.3 s
  summary 7  nvidia/nemotron-3.5-lightning:free  25/12/2026 16:18  237.0 s
  summary 8  nvidia/nemotron-3.5-lightning:free  25/12/2026 16:22  72.8 s
  summary 9  nvidia/nemotron-3.5-lightning:free  25/12/2026 16:23  58.2 s
  summary 10  nvidia/nemotron-3.5-lightning:free  25/12/2026 16:24  75.9 s
mean 99.8 s, median 74.3 s, from 58.2 to 237.0 s
factor mean/22: 4.54
Above 24.2 s: the estimate is short by a factor 4.54 (ADR 0002).
```

**What the user was told.** "Would take" is the number of pending jobs × 99.8 s, not an observed
end:

| Read on the dashboard | Announced | Would take at 99.8 s a job |
|---|---|---|
| [0/85, 0 failed](../evidence/c1e-staging-estimate-0-of-85.png) | about 31 min | about 2 h 21 |
| [10/85, 0 failed](../evidence/c1e-staging-estimate-10-of-85.png) | about 28 min | about 2 h 05 |

**Why this model.** It is free, and paying was ruled out. The other providers tried gave no
summary: Mistral's free plan answered 402, Gemma's free tier 429, the instructor's gateway 503,
and the school's Ollama server cannot be reached from Azure.

**Why it is slow is not proven.** OpenRouter's catalogue lists it as a model that can reason. The
duration times the speed logged with each job gives about 3,300 to 11,000 tokens per summary.
That most of them are reasoning, and that this explains the durations, is an inference: the app
does not record reasoning tokens separately.

**What this does not say.** Production is configured for `ministral-14b-latest` through the
instructor's gateway, which answered 503 that day. Nothing was measured there, so this neither
confirms nor refutes 22 s for production.

### What is done about `SECONDS_PER_JOB`

**It is left at 22.** The constant is one number for every model, and 99.8 s belongs to a free
model set by hand on staging: written into the code, it would announce about 2 h 21 for 85 jobs
on production, where nothing supports it. So the estimate is known to be wrong on staging with
this model, and unverified on production.

What comes next is still to be decided, on a measurement of production's own model once its
gateway answers: keep 22, take that model's mean, or, if models keep changing, reopen the rate
read from recent jobs, rejected for now [below](#considered-options).

### 120 s is not a cap on a job

Summaries 4 and 7 succeeded after 190.1 s and 237.0 s, although the daemon passes a 120 s timeout
([`summaries_generator_daemon.py:54, 258`](../../src/oceens/summaries_generator_daemon.py#L54)).
`_post` hands that number to `requests`
([`llm_client.py:412-426`](../../src/oceens/services/llm_client.py#L412-L426)), where it
[limits each wait for data, not the whole response](https://requests.readthedocs.io/en/latest/user/quickstart/#timeouts).
Checked locally on `_post` with a 2 s timeout: a server sending one blank byte a second for 6 s gets
its answer accepted after 6.0 s, and a server silent after its headers is cut at 2.0 s. So a
provider that keeps the connection busy can hold a job longer than 120 s. What OpenRouter sent
during those two jobs was not recorded. The 120 s figures in this ADR and in the Design
Document (45 jobs, 2 h 50 for 85 jobs) are therefore not an upper bound.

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
| The mean job is *m* s, above 24.2 s | An estimate that drops more slowly than the clock, short by a factor *m*/22. At the slowest measured job (58.3 s) that is ×2.65; at 120 s a job it is ×5.45: "about 31 min" for 85 jobs, when the survey takes 2 h 50. The estimate never reaches zero while the survey has jobs pending ([`_progress.py:48-55`](../../src/oceens/summary_progress/_progress.py#L48-L55)); it is only too low all the way. | Observed on staging on 25/12/2026: mean 99.8 s over 10 jobs, ×4.54 ([above](#measured-on-staging-25-december-2026)). The other factors are computed. |
| No daemon (it crashed, or was never started) | An estimate that never moves, and a survey that never finishes. Nothing in `main.py` restarts the daemon once its process is gone ([`main.py:69-86, 149-161`](../../src/oceens/main.py#L69-L86): it is started once, in `lifespan`, and only stopped), and upstream issue 157 (tracked on the fork as ENISSAY39/OceENS_fork#22) describes a way it dies. | The crash is described upstream, not measured here. |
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
  ([`summaries_generator_daemon.py:295-296`](../../src/oceens/summaries_generator_daemon.py#L295-L296)),
  and sent to PostHog Logs under `oceens-summaries` when `POSTHOG_*` are set
  ([lines 320-324](../../src/oceens/summaries_generator_daemon.py#L320-L324); the deploy
  writes them, [`action.yml:88-93`](../../.github/actions/deploy-to-app-service/action.yml#L88-L93)).
- **On the deployed fork, the log is the only one of the two that can be read.** The SQLite
  file stays on the container's own disk and is seeded again at every start
  ([`action.yml:50-51`](../../.github/actions/deploy-to-app-service/action.yml#L50-L51)),
  and the image runs no SSH server, so the rows cannot be read from outside.
  [`scripts/summary_job_durations.py`](../../scripts/summary_job_durations.py) reads the
  sentence from the Docker logs that `az webapp log download` returns, and prints the last 10
  durations, their mean, the factor mean/22 and whether the mean is above 24.2 s. On
  24/12/2026 staging's logs held no successful job; on 25/12/2026 they held the 10 jobs
  [above](#measured-on-staging-25-december-2026) (ENISSAY39/OceENS_fork#39). 22 s is still not
  measured on `ministral-14b-latest`.
- **A second daemon** shows as the line "Synthèse *id* : *n* verbatims, modèle …"
  ([lines 244-250](../../src/oceens/summaries_generator_daemon.py#L244-L250)) logged twice
  for the same `summary_id` within one job's duration.
- **A dead daemon** shows only as an absence: rows at `http_status = 0` and no new log line
  from `oceens-summaries` for longer than a job plus the 30 s poll
  ([line 52](../../src/oceens/summaries_generator_daemon.py#L52)). A job can pass 120 s
  ([above](#120-s-is-not-a-cap-on-a-job)): a silence of 4 min was a live daemon on 25/12/2026.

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
moved and were updated; the others were checked and still hold. Those of the 25 December 2026
measurement were read at `19d5035`. They may move again.
