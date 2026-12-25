# Non-functional requirements (C1)

The one non-functional requirement defended for this fork is **how soon a closed survey's
summaries are ready**, from the click on "generate". This page points, criterion by
criterion, at the evidence that already exists, and says plainly where it does not exist
yet. It adds no new number: every figure below is read from the files it links.

The headings run C1.a to C1.e in the order the evidence builds up (the requirement, its
sources, the seam, the test, the limits). The criteria's own wording is the course's and is
not copied here.

Every line number was read on `course-2026-fallback-clean-bench` at commit `34f0e74`, and
may move with later commits, except those into `routers/pages.py`,
`part_show_surveys.html` and `tests/test_dashboards_summary_progress.py` in C1.c, which were
re-read at `d89e57b` (after #33).

| Where the evidence lives | What it is |
|--------------------------|------------|
| [`issue-107-measurements/design-document-v1.md`](../issue-107-measurements/design-document-v1.md) | The Design Document v1: the requirement, the assumptions A to D with my check, the calculations, the seam. |
| [`issue-107-measurements/spec-summary-progress.md`](../issue-107-measurements/spec-summary-progress.md) | The Spec of the seam (issue #151 on `EPF-MDE/OceENS`). |
| [`issue-107-measurements/README.md`](../issue-107-measurements/README.md) | Where the 16 measured calls come from, and what is only on my machine. |
| [`src/oceens/summary_progress/`](../src/oceens/summary_progress/) | The module that answers "how far, and how long is left". |
| [`tests/test_summary_progress.py`](../tests/test_summary_progress.py) | The test of the Design Document's number. |

---

## C1.a — The requirement and its number

> One survey's summaries are ready within **1 h 30** of the click on "generate", even in the
> worst case. Longer only with an estimated time shown, not a bare "12/45".

- The requirement table is at
  [`design-document-v1.md`](../issue-107-measurements/design-document-v1.md) lines 9-14: the
  number (**1 h 30**), where it comes from (assumption D), what the code gives today (about
  15 min typical and about 1 h 30 worst case on the Group's values), and the seam that holds
  it (the summaries queue and its one daemon).
- The same two rows with my measured values (85 jobs, 22 s a job, 20 programmes) are at lines
  16-21: about **31 min** typical and about **2 h 50** worst case for the survey I measured,
  which is beyond the requirement.
- Line 7 sets the rule the whole page follows: no owners' answers this year, so every number
  is either a written assumption or a measure, and says which.
- What the user saw before #33, and what the Spec wants them to see, is at
  [`spec-summary-progress.md`](../issue-107-measurements/spec-summary-progress.md) lines 5-9
  (a bare "12/85", failures invisible) and line 13 ("12/85, about 26 min left, 1 failed").

## C1.b — Where each number comes from

Assumptions A to D are at [`design-document-v1.md`](../issue-107-measurements/design-document-v1.md)
lines 29-38. A to C are the Group's, D is the requirement; each one has a **My check** that
says where my own number comes from.

| | Group's value | My check | Lines |
|---|---|---|---|
| **A** jobs per survey | 45, assumed | **85** on survey 1 of the demo database, from the route's own `group_by` query: 6 survey-wide jobs + 79 (question × module × teacher) triples. The module count is the gap: 20, not 12. | 31-32 |
| **B** duration of a job | 20 s, a median measured on 25/09/2026 | **22 s** mean on 10 successful jobs of my own run (median 18 s, 9.1 s to 58.3 s). The queue time is a sum, so the mean is the one to multiply by. | 33-34 |
| **C** programmes clicking the same evening | 10, assumed | **20** majeures in 4A and 5A in `Program_list.csv`; 10 is half of the programmes that can cluster. | 35-36 |
| **D** the requirement | 1 h 30 for one survey, even in the worst case | Kept as the requirement. On my 85 jobs the worst case is about 2 h 50, so the estimated time is needed for one survey alone, not only for a campaign evening. | 37-38 |

- The arithmetic is at lines 42-60: the worst case is `30 s + C × A × 120 s` and does not
  depend on B; the typical case is `C × A × B`. Lines 51-54 give both tables, the Group's
  values and mine.
- The raw data behind A and B is the 16 real calls of 25/09/2026, in the
  [evidence block](../issue-107-measurements/design-document-v1.md) (lines 134-177) and in
  [`results.jsonl`](../issue-107-measurements/results.jsonl).
  [`issue-107-measurements/README.md`](../issue-107-measurements/README.md) says what each
  file proves.

**What is not as solid as it looks.**

- **Assumption D is calibrated on the code's current worst case.** Line 37 says it itself:
  "1 h 30 is the worst case the code gives today". Line 38 draws the consequence: D sits
  exactly on the Group's A of 45 jobs, and one more job puts the worst case past it. The
  requirement was not derived from what a programme manager needs; it was read off what the
  code already does.
- **The measurements are one session.** 16 calls on 25/09/2026, on a GPU shared with another
  course. Line 81 calls the 6 failures of 16 "one observation, not a rate to plan on".
- **Part of the raw data is only on my machine.** The throwaway `db_oceens.db`,
  `cache_llm.db` and the two logs are ignored by git (`issue-107-measurements/README.md`,
  design document lines 139-150). They are shown at the Oral, not in the repository.

## C1.c — The seam that holds the number

The seam is **the summaries queue and its one daemon**, and the module that answers for it is
`oceens.summary_progress`.

- **Interface:** one function and one return type. `progress(session, survey_id,
  seconds_per_job=SECONDS_PER_JOB) -> SurveyProgress`, where `SurveyProgress` holds `done`,
  `total`, `errors`, `estimated_seconds_left` and `finished`. The public surface is two
  names, [`__init__.py`](../src/oceens/summary_progress/__init__.py) lines 8-10.
- **The number, in one place:**
  [`_progress.py:10`](../src/oceens/summary_progress/_progress.py#L10) is
  `SECONDS_PER_JOB = 22`, with the comment on lines 7-9 saying it is the mean of 10
  successful jobs and why it is not the median.
- **What it depends on:** `oceens.models` only
  ([`_progress.py:5`](../src/oceens/summary_progress/_progress.py#L5)), so it adds no import
  cycle; `uv run tach check` and `uv run python scripts/check_cycles.py` would fail on a
  private import or a cycle.
- **Why this is a seam:** the design document argues it is locality, not leverage
  ([line 90](../issue-107-measurements/design-document-v1.md)): one table and one daemon sit
  behind it, there is no second version to plug in today, and deleting the module would send
  the three dashboards back to counting for themselves.
- **What it promises** is written in the Spec, "Implementation Decisions",
  [lines 36-74](../issue-107-measurements/spec-summary-progress.md).

**Done since #33: the three dashboards call it.** The module is tested and a page uses it,
so the user sees an estimated time and the failures instead of a bare "12/85".

- [`routers/pages.py`](../src/oceens/routers/pages.py) imports `progress` (line 15) and wraps
  it in `summaries_progress(session, surveys)` (lines 21-28), which returns one
  `SurveyProgress` per displayed survey. `program_manager_dashboard` (line 371),
  `facilitator_dashboard` (line 800) and `admin_dashboard` (line 967) each call it and pass
  the result to the template as `summaries` (lines 391, 820 and 988). None of them counts
  `summaries` rows with its own `group_by` any more.
- The template no longer decides alone what "finished" means:
  [`part_show_surveys.html`](../src/oceens/templates/template_parts/part_show_surveys.html)
  reads `survey_progress.finished`, `.done`, `.total`, `.errors` and
  `.estimated_seconds_left` from `summaries` (lines 243-249 for the row, 354-363 for the
  icon, 382 for the cost button) and turns the seconds into "il reste environ 26 min"
  with the `time_left` macro (lines 10-19).
- The test is
  [`tests/test_dashboards_summary_progress.py`](../tests/test_dashboards_summary_progress.py)
  (lines 88-106): it signs in as a programme manager, a facilitator and an admin, opens
  `/dashboard/program-manager`, `/dashboard/facilitator` and `/dashboard/admin` on a survey
  with 12 done, 1 failed and 72 pending jobs, and asserts the page contains "12/85",
  "environ 26 min" and "1 en échec". The numbers are the Spec's example.
- The importers of `oceens.summary_progress` are now `routers/pages.py`, this test and
  `tests/test_summary_progress.py`. Merged in
  [PR #33](https://github.com/ENISSAY39/OceENS_fork/pull/33) (issue #27); the
  "do not call it yet" quoted from PR #11 was true of the first slice only.

What is still not shown: the estimate is the Spec's, a count of the whole queue times 22 s.
It is not checked against a real clock on a deployed survey (see C1.e).

## C1.d — The test that checks the number

[`tests/test_summary_progress.py`](../tests/test_summary_progress.py) lines 33-66 are the
Design Document's number as three tests, through `progress` only, on an in-memory database:

| Lines | The test says | Expected |
|-------|---------------|----------|
| 33-43 | 85 pending rows, one survey | `estimated_seconds_left == 1_870` (85 × 22 s, about 31 min), within 5 400 s |
| 46-52 | the same rows with `seconds_per_job=120` | `10_200` (about 2 h 50), beyond 5 400 s and not capped |
| 55-66 | a second survey's 85 rows, then a third | 3 740 s, then 5 610 s: beyond 1 h 30 from the third programme |

Lines 69-115 cover the failures (6 errors out of 85 add nothing to the estimate), a survey
finished with errors and one empty summary, a survey with no jobs, and a duration of zero or
less.

**The order the work was done in**, from the commits (the first three are the documents the
test comes from, the last two are the test and then the code):

| Order | Commit | What | How CI saw it |
|-------|--------|------|---------------|
| 1 | `d91f255` | the measurements behind the Design Document (PR #5, 1 October) | green (the `Package structure` workflow of that date, run 36840443363) |
| 2 | `ff1b686` | the Design Document v1 (PR #9, 2 October) | green, run 37018829521 |
| 3 | `21ebd9f` | the Spec (PR #10, 2 October) | green, run 37020691143 |
| 4 | `9e63360` | the test, with the `test` CI job that runs it, and no module yet | **red**: `test` job failed, run 37022125144 |
| 5 | `6d3d366` | the module that passes it | **green**: run 37022385782, merged in [PR #11](https://github.com/ENISSAY39/OceENS_fork/pull/11) |

PR #11 gives the red run (`ModuleNotFoundError: No module named 'oceens.summary_progress'`)
and the green one (22 passed). It also says that only the first two tests were red in CI; the
others were each seen failing locally before the code that passes them. That is the PR's
statement, not something the CI history can show.

**A red test blocks the merge: shown, then undone.**
[PR #12](https://github.com/ENISSAY39/OceENS_fork/pull/12), branch `demo/broken-test`, commit
`b30d3aa`, puts the duration of a job back to 20 s, so the acceptance test fails
(`assert 1700 == 1870`) in runs 37024517566, 37024525791 and 37024777791. The PR's comment
records the refusal: ["the base branch policy prohibits the
merge"](https://github.com/ENISSAY39/OceENS_fork/pull/12#issuecomment-5955283664). The
branch is kept for the Oral and `b30d3aa` is not on the default branch.

> **That refusal came from an earlier ruleset, later lost; a new one holds today.** The
> ruleset `required-checks`, id `30419775`, created on 24 December 2026, requires `architecture`
> and `test` on the default branch, and `gh pr view 12 -R ENISSAY39/OceENS_fork --json
> mergeStateStatus,mergeable` now gives `{"mergeStateStatus":"BLOCKED","mergeable":"MERGEABLE"}`.
> Its JSON and the before/after are in [Required checks (C2.c)](../README.md#required-checks-c2c).

## C1.e — Where it holds, and where it breaks

Where the Design Document says it breaks is at
[lines 56-60](../issue-107-measurements/design-document-v1.md), with my values (against D's
5 400 s):

- **One survey, typical:** it fits. At 22 s a job, 1 h 30 holds 245 jobs, and the survey I
  measured has 85.
- **One survey, worst case:** it fits only up to 45 jobs. My 85 give about 2 h 50.
- **A campaign evening, typical:** with the Group's values the shared queue is past 1 h 30
  from the 7th programme (315 × 20 s = 1 h 45). With mine it is past it from the 3rd
  (255 × 22 s, about 1 h 33). The last of 20 programmes has 1 615 jobs ahead of it.
- **Why only an estimated time brings it back inside D:** no deadline on a job brings a
  campaign evening, about 15 h in the worst case, back under a few hours
  ([line 128](../issue-107-measurements/design-document-v1.md)).

What the Spec leaves outside, on purpose
([`spec-summary-progress.md`](../issue-107-measurements/spec-summary-progress.md) lines
99-106): retrying a failed job, ordering the queue by survey, learning the duration from
finished jobs (the 22 s is a constant), the 120 s cap, the daemon itself, and a faster outage
(when the model server is down, jobs fail in about 0.1 s each and the queue drains faster than
announced).

**Where the estimate itself stops holding** is
[ADR 0002](adr/0002-summaries-queue-gives-the-estimate-at-22-s-per-job.md): the condition
in one sentence (exactly one summaries daemon, and a mean job at or below 24.2 s), what a
user sees when it breaks, the signal that would show it, and the alternatives rejected. It
also says until what N requirement D holds without an estimate (245 jobs typical, 45 at
120 s a job), and records the one measurement on staging, on 25 December 2026: a mean of 99.8 s
over 10 jobs with a free model set by hand, so an estimate 4.54 times too short. Production's
model is not measured. Two of those jobs passed 120 s, so the 2 h 50 above is not an upper
bound.

**Not done yet, in this part:**

- **The requirement is not stress-tested beyond the measured survey.** Nothing here has been
  run with 20 programmes clicking; lines 53-54 are arithmetic on 16 measured calls, not a
  load test.
