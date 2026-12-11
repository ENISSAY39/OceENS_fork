# Error Ledger

The place where each error of Fork production is written down and ranked. The course asks
for it as a sub-issue of my Design Document (`EPF-MDE/OceENS#107`); this file is its skeleton
in the repository, so that its structure can be read and reviewed here.

**Status: skeleton.** No production signal has been read yet: production runs commit
`7291905`, deployed on 13 October 2026, three days before the PostHog wiring was merged (see
[Production signals](../README.md#production-signals-posthog-c3)). No row below comes from
PostHog, and none is invented.

- TODO(ledger issue): open the Error Ledger as a sub-issue of the Design Document and link it
  here. This file does not replace it, and nothing has been opened on GitHub from here.
- TODO(PostHog project): name the PostHog project the Ledger reads. Its host is the EU
  ingestion host the deploy writes, `https://eu.i.posthog.com`
  ([`action.yml`](../.github/actions/deploy-to-app-service/action.yml) line 75); every error
  carries an `environment` property, `staging` or `production`
  ([`production_signals.py`](../src/oceens/core/production_signals.py) line 80).

---

## Ranking query

Errors are ranked by **users reached first, then by rate**: an error that reached ten
people comes before one that fired a thousand times for one. The rate of an error is its count
of exceptions divided by the time from `first_seen` to `last_seen` (the course's definition,
step 7 of [`labs/lab3.md`](../labs/lab3.md)).

- Saved query: *Production errors by issue, with users reached* (the course's name for it).
  TODO(saved-query URL): paste the PostHog URL once the query is saved on production.
- Columns to copy with every row: issue, users reached, count, `first_seen`, `last_seen`,
  rate, `environment`.

| Date read | Issue | Users reached | Count | first_seen | last_seen | Rate | Environment | Status |
|-----------|-------|--------------:|------:|------------|-----------|-----:|-------------|--------|
| TODO | TODO: copy the saved query's rows, or write "no row" with the date | | | | | | | |

How to read the ranking here:

- The daemon reports as `oceens-summaries`
  ([`summaries_generator_daemon.py`](../src/oceens/summaries_generator_daemon.py) line 334), a
  single identity, so every daemon error reaches **one user** however many programme managers
  wait on it. Its errors rank low by users reached; read its `survey_id` property instead (line
  348).
- A request with no signed-in user has no email to report, so it reaches nobody by name
  ([`main.py`](../src/oceens/main.py) line 178).

## Left for later

Two defects found while reporting the caught exceptions ([PR
#16](https://github.com/ENISSAY39/OceENS_fork/pull/16)). They are left as found, on purpose,
and each has the condition that reopens it. The PR's Brief forbade changing the answer a user
gets, so the exceptions are now reported and the answers are unchanged.

### 1. `delete_survey` ignores the response its helper returns

- **Where.** `delete_survey_with_relations`
  ([`services/helpers.py`](../src/oceens/services/helpers.py) lines 189-195) catches a
  database failure, rolls back, reports it, and *returns* a 500 `JSONResponse`. Its caller
  ([`routers/surveys.py`](../src/oceens/routers/surveys.py) line 759) discards the return
  value, commits (nothing left to commit) and answers as if the deletion had worked
  (lines 773-774).
- **What each side sees.** The user is told "Sondage supprimé avec succès." or is redirected to
  the dashboard, and the survey is still there. PostHog receives the exception.
- **Why it is left.** Fixing it changes what the user is told, which PR #16 ruled out.
- **Trigger to fix.** Whichever comes first: a row in the saved query whose stack passes
  through `delete_survey_with_relations`; or any other change to `delete_survey` or to that
  helper.

### 2. A missing `f` prefix: the user would read `{e}` literally

- **Where.** `"Impossible de retirer cet étudiant du sondage. ({e})"`
  ([`routers/students.py`](../src/oceens/routers/students.py) line 205) and `"Impossible de
  retirer ce sondage. ({e})"` ([`services/helpers.py`](../src/oceens/services/helpers.py) line
  193). Both strings hold `({e})` without the `f` that would fill it in.
- **Why it is left.** Same Brief: the answer does not change in that PR. It is also a
  decision, not only a typo. Adding the `f` puts the exception's text in the answer, which can
  carry database details; `routers/summaries.py` lines 106 and 160 already do that. The
  alternative is to drop `({e})`. Decide that before fixing.
- **Order.** The helper's message at `helpers.py:193` never reaches a user while defect 1
  stands, since its caller drops it. Fix defect 1 first.
- **Trigger to fix.** Whichever comes first: a row in the saved query from
  `remove_survey_student`; a fix of defect 1; or any other edit of these two handlers.

## Fix proved after deploy

TODO. A fix is proved only by rows read on production before and after a Promotion, and no
fix has been through one yet. Production has not been promoted since 13 October 2026 (one
`promote` run exists), so the first before/after pair can only come after the next Promotion.

| Error (ledger row) | Fix commit | Deployed to staging by run | Promoted by run | Rows before | Rows after | Proved? |
|--------------------|------------|----------------------------|-----------------|-------------|------------|---------|
| TODO | TODO | TODO | TODO | TODO | TODO | not yet |

## Signals that misled

Cases where a signal said something other than what was true. These five come from the code,
the pull requests and the deploy logs; **none was observed as a PostHog row**, because none
has been read. TODO: add each case that misleads once rows exist.

| Signal | What it suggested | What was true | Where it is recorded |
|--------|-------------------|---------------|----------------------|
| No exception in Error tracking, before PR #15 and #16 | The routes were healthy | The caught exceptions sent nothing: 34 call sites now report them, 14 from PR #15 and 20 from PR #16, whose own text says that before it "these 20 `except` blocks send nothing". | [PR #15](https://github.com/ENISSAY39/OceENS_fork/pull/15), [PR #16](https://github.com/ENISSAY39/OceENS_fork/pull/16) |
| No row from production | Production has no errors | Production runs an image built before the wiring: nothing could be sent. "No row" means "not wired" until a Promotion ships it. | Promotion run 38384524251 (commit `7291905`), [PR #15](https://github.com/ENISSAY39/OceENS_fork/pull/15) merged 16 October |
| A daemon error with one user reached | A minor error | The daemon's identity is one distinct user, `oceens-summaries`: its errors are counted in surveys, not users. | `summaries_generator_daemon.py` lines 332-334 |
| An error in Error tracking for `delete_survey` | The user was told it failed | The user was told it succeeded, and the survey is still there (defect 1 above). | `surveys.py` lines 759 and 773-774 |
| The deploy's `/dev/login` answers 200, 0 to 1 s after the image is set (all 9 staging deploys read) | The new revision is up | The wait cannot tell which revision answers, and a previous container may still be serving. Not a PostHog signal, but the same kind of mistake. | [README, What the pipeline does not catch](../README.md#what-the-pipeline-does-not-catch-c2f) |
