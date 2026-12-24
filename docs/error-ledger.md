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

## Signals that were missing or misled

A signal is **missing** when something went wrong and nothing said so, and **misleading** when
it said something other than what was true. Each case gives what was seen, what was actually
happening, how it was found, and the commit or PR that closed the gap, or why it stays open.
They come from the code, the pull requests and the logs; **none was observed as a PostHog
row**, because none has been read. TODO: add each case a PostHog row misleads once rows exist.

### 1. Caught exceptions were invisible (missing)

- **What was seen.** Nothing in Error tracking for a failure that a route or the daemon caught
  and answered for itself: at most a line in the app's own log, and the answer the user got
  (a 500 JSON, an `"ok": false`, a summary written as failed).
- **What was happening.** PostHog captures an exception that *leaves* a
  `production_signals.context`. An `except` that answers for itself keeps the exception
  inside, so it was never sent. PR #16 says it of its own 20 blocks: before it, "these 20
  `except` blocks send nothing".
- **How it was found.** By reading every `except` block while wiring PostHog (Lab 3, step 4),
  not from a signal: what is never sent cannot show up in what is received. The daemon's test
  shows the gap: without its `report_caught_exception` line it fails, "expected 1, got 0"
  ([PR #15](https://github.com/ENISSAY39/OceENS_fork/pull/15), Evidence).
- **Closed by.** `report_caught_exception()` is called before each answer, and the answer
  does not change. 34 call sites at `f2b04b7`:
  - [PR #15](https://github.com/ENISSAY39/OceENS_fork/pull/15), merged 16 October 2026, 14
    sites: `bf7dc12` (the daemon's model check), `c20e594` (the prompt, section and question
    admin routes), `2fdb3c7` (the daemon's provider failures and the unreadable exchange
    rate) and `66c0bb9` (the daemon's safety net in `main()`).
  - [PR #16](https://github.com/ENISSAY39/OceENS_fork/pull/16), merged 17 October 2026, 20
    sites: `a701c70` (the provider test), `f5164dd` (the survey, template, student, user and
    summary routes) and `c4d22f6` (the survey-deletion helper).
- **Still open.** That one of them arrives: no `$exception` from staging is shown yet
  ([README, Production signals](../README.md#production-signals-posthog-c3), TODO(evidence)).

### 2. "Serveur injoignable" for a provider that had answered (misleading)

- **What was seen.** On `/backend/providers`, the **Tester** button answered "Serveur
  injoignable (voir les logs serveur)."
- **What was happening.** The provider had been reached, and had answered **HTTP 401**: the
  key was wrong. The test lists the models first, and `_list_models` calls
  `response.raise_for_status()`
  ([`services/llm_client.py`](../src/oceens/services/llm_client.py) line 443). A 401 there
  raises `requests.HTTPError`, a subclass of `RequestException`, which the handler meant for
  an unreachable server caught
  ([`routers/llm/providers.py` lines 440-446 at `f2b04b7`](https://github.com/ENISSAY39/OceENS_fork/blob/f2b04b7/src/oceens/routers/llm/providers.py#L440-L446)).
  The log said "serveur injoignable" too, with the 401 only after it. The test below
  reproduces it **locally** against a fake provider answering 401 (this is not the
  production line):

  ```text
  WARNING  uvicorn:providers.py:443 Test fournisseur Faux fournisseur : serveur injoignable : 401 Client Error: Unauthorized for url: http://127.0.0.1:63792/v1/models
  ```

  The ping's handler (lines 473-478 at `f2b04b7`) shows the same message, but no status can
  reach it: `ask_model` returns the status instead of raising (`llm_client.py` lines 496, 546
  and 582), and the ping classifies it, so a 401 there already reads "Clé d'API refusée". In
  that handler, "Serveur injoignable" is true.
- **How it was found.** Neither from the interface nor from PostHog: with `az webapp log
  tail`, in the app's log stream.

  > TODO(utilisateur): date = ?, environnement = ?, ligne de log = ?

  Whether PostHog could have shown it depends on that date: the provider test reports what it
  catches only since `a701c70` (PR #16, 17 October 2026). From then on, the `HTTPError` it
  sends carries "401 Client Error: Unauthorized" in its message.
- **Closed by.** Commit `821b5c6`, merged in [PR #32](https://github.com/ENISSAY39/OceENS_fork/pull/32). The
  test now catches `HTTPError` before `RequestException`
  ([`providers.py`](../src/oceens/routers/llm/providers.py) lines 441-457). A 401 or 403
  answers "Clé d'API refusée par le fournisseur (voir les logs serveur)." with
  `"kind": "auth"`, as the ping does; any other status answers "Le fournisseur a répondu HTTP
  <status> (voir les logs serveur).". The provider's body stays in the log, since it can quote
  the key, and the exception is still reported. A server nobody answers for still gets
  "Serveur injoignable". Tests: [`tests/test_provider_test_route.py`](../tests/test_provider_test_route.py);
  the 401 and 500 tests fail on `f2b04b7` with "Serveur injoignable", the unreachable one
  passes on both.
- **Found on the way, left.** The French messages already in `providers.py` are stored
  double-encoded (already in `0da8b48`, the file's first commit under that path), so the ping's "Clé d'API refusée" reaches the browser as
  "ClÃ© d'API refusÃ©e" (as do "Non authentifiÃ©." and "AccÃ¨s refusÃ©."). The two messages
  added by `821b5c6` are plain UTF-8. Re-encoding the file is a change of its own.

### 3. Other signals that misled

| What was seen | What it suggested | What was actually happening | How it was found | Closed by, or why open |
|---------------|-------------------|-----------------------------|------------------|------------------------|
| No row from production | Production has no errors | Production runs an image built before the wiring: nothing could be sent. "No row" means "not wired" until a Promotion ships it. | Comparing the only Promotion, run 38384524251 (commit `7291905`, 13 October), with the merge of [PR #15](https://github.com/ENISSAY39/OceENS_fork/pull/15) on 16 October | Open: nothing to fix in the code; it closes with the next Promotion. |
| A daemon error with one user reached | A minor error | The daemon's identity is one distinct user, `oceens-summaries`: its errors are counted in surveys, not users. | Reading `summaries_generator_daemon.py` lines 332-334 | Open by design: the daemon has one identity. The ranking reads its `survey_id` instead ([Ranking query](#ranking-query)). |
| An error in Error tracking for `delete_survey` | The user was told it failed | The user was told it succeeded, and the survey is still there. | Reading the code while reporting the caught exceptions ([PR #16](https://github.com/ENISSAY39/OceENS_fork/pull/16), "Left as found") | Open: defect 1 in [Left for later](#left-for-later), with its trigger. `surveys.py` lines 759 and 773-774. |
| The deploy's `/dev/login` answers 200, 0 to 1 s after the image is set (all 9 staging deploys read) | The new revision is up | The wait cannot tell which revision answers, and a previous container may still be serving. Not a PostHog signal, but the same kind of mistake. | Reading the logs of the 9 staging deploys | Closed for staging by #30: the app names its commit (`tests/test_revision.py`) and the wait compares it; first run of it, `48810976786`. Open for the Promotion, which has not run since ([README, What the pipeline does not catch](../README.md#what-the-pipeline-does-not-catch-c2f)). |
