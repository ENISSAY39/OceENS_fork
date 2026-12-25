# Error Ledger

The place where each error of Fork production is written down and ranked. The course asks
for it as a sub-issue of my Design Document (`EPF-MDE/OceENS#107`); this file is its skeleton
in the repository, so that its structure can be read and reviewed here.

**Status: skeleton, with one production error read and ranked.** Until 24 December 2026, production ran
commit `7291905`, deployed on 13 October 2026, three days before the PostHog wiring was
merged; since the second Promotion, [run 51647503634](https://github.com/ENISSAY39/OceENS_fork/actions/runs/51647503634) (production answering `e42183f`
from 18:56 UTC), it runs the wiring (see
[Production signals](../README.md#production-signals-posthog-c3)). The first production rows
were read in PostHog the same evening: one `HTTPError` from the provider test, in Error
tracking and in Logs ([Production error read](#production-error-read-23)), and an issue list
for #22's after ([Fix proved after deploy](#fix-proved-after-deploy)). On 25 December 2026 the
ranking query was saved and read on production: one row, the same `HTTPError`
([Rows read](#rows-read-on-25-december-2026)). None is invented. The
rest was read on staging, on 24 December 2026: a log line for signal 2, the before of #22, and
its after on staging, in the container log and in PostHog Error tracking.

- TODO(ledger issue): open the Error Ledger as a sub-issue of the Design Document and link it
  here. This file does not replace it, and nothing has been opened on GitHub from here.
- **PostHog project:** Oceens-Fork (id 308882, EU region), the one every read below comes
  from. Its host is the EU ingestion host the deploy writes, `https://eu.i.posthog.com`
  ([`action.yml`](../.github/actions/deploy-to-app-service/action.yml) line 88); every error
  carries an `environment` property, `staging` or `production`
  ([`production_signals.py`](../src/oceens/core/production_signals.py) line 97).

## Production error read (#23)

The first error read from production's own signals ([#23](https://github.com/ENISSAY39/OceENS_fork/issues/23),
C3.a). It was provoked by one action: "Tester" on the provider row "Ollama EPF" in
production's `/backend/providers`, clicked at 18:59:15 and 19:00:02 UTC on 24 December 2026,
revision `e42183f`. Read in PostHog the same evening, about 19:21 to 19:28 UTC.

- **PostHog project:** Oceens-Fork (id 308882).
- **Error tracking:** issue `HTTPError`, id `01a2a96c-086a-77b3-a146-be38cc7068fe`, at
  `https://eu.posthog.com/project/308882/error-tracking/01a2a96c-086a-77b3-a146-be38cc7068fe`.
  Message: `503 Server Error: Service Unavailable for url:
  https://epf-mde-course-gateway.azurewebsites.net/oceens/<token>/v1/models`. 2 occurrences,
  0 sessions, 1 user (the signed-in admin), tagged Handled. Stack: `_list_models`
  (`oceens/services/llm_client.py` line 443, `response.raise_for_status()`), `list_models`
  (line 456), `test_provider` (`oceens/routers/llm/providers.py` line 433). Properties:
  `environment` `production`, library `posthog-python 7.60.0`. Its two exceptions were listed
  21 and 22 minutes before the stack was read, and the volume chart puts first and last seen
  side by side at about 18:59-19:00. Sent by `report_caught_exception(error)`,
  [`providers.py`](../src/oceens/routers/llm/providers.py) line 442. Screenshots:
  [stack](evidence/c3a-production-httperror-stacktrace.png),
  [properties](evidence/c3a-production-httperror-properties.png).
- **Logs:** filters `severity_level = warn` and `deployment.environment = production`, last
  hour: 2 lines, service `oceens`, written by `logger.warning("Test fournisseur %s : HTTP %s :
  %s", ...)`, [`providers.py`](../src/oceens/routers/llm/providers.py) line 447 (logger
  `uvicorn`):

  ```text
  2026-12-24 19:00:02.826  Test fournisseur Ollama EPF : HTTP 503 : 503 Server Error: Service Unavailable for url: https://epf-mde-course-gateway.azurewebsites.net/oceens/<token>/v1/models
  2026-12-24 18:59:15.288  Test fournisseur Ollama EPF : HTTP 503 : 503 Server Error: Service Unavailable for url: https://epf-mde-course-gateway.azurewebsites.net/oceens/<token>/v1/models
  ```

  PostHog shows these times in UTC: they match the container log's `18:59:15.2900333Z` and
  `19:00:02.8271016Z` to 2 ms (case 2 below), and the chart's axis for the last hour ran
  18:28-19:25 when the gateway's own page said 19:25:20 UTC. The severity facet of the same
  view also counts 3 Error and 201 Info lines for `production` in that hour; they were not
  opened. Screenshot: [Logs](evidence/c3a-production-logs-test-fournisseur.png).
- **Cause:** the instructor's gateway was down, not the fork. Its root answered App Service's
  own "503 Service Unavailable" page at 19:04-19:06 UTC (read with `curl`) and still at
  19:25:20 UTC (the page's own clock, in a browser:
  [screenshot](evidence/c3a-production-gateway-503.png)). The fork named the status right
  (case 2 below). Nothing to fix in the fork; the provider test has still to succeed on
  production once the gateway answers (README,
  [How the fork is deployed](../README.md#how-the-fork-is-deployed)).
- **Second reading, 25 December 2026, about 13:16 UTC,** from the saved
  [ranking query](#ranking-query): the same issue, now **8 exceptions**, still 1 user, first
  seen 24 December 18:59:15 UTC, last seen 25 December 13:08:34 UTC
  ([screenshot](evidence/c3c-query-errors-by-issue.png)). Production's container log, read the
  same day, has **9** tests since the Promotion, and all 9 got HTTP 503 from the same gateway
  URL: 24 December 18:59:15 and 19:00:02; 25 December 10:11:16, 11:29:34, 11:31:40, 12:03:25,
  13:08:27, 13:08:29 and 13:08:34. No test has succeeded. So one 503 is in the log and not in
  the issue's count; which one, and why, is not known (posthog-python's exception rate limit is
  off by default, and the fork does not set it). The provider row was saved twice, at 11:31:37
  and 12:03:18 UTC on 25 December: the log does not hold what was changed, but the next test
  after each still called the same gateway URL. The gateway's root answered 503 again at
  13:32:28 UTC (`curl`).

---

## Ranking query

Errors are ranked by **users reached first, then by rate**: an error that reached ten
people comes before one that fired a thousand times for one.

The course gives two definitions of the **rate**, and this file keeps both:

- **Lab 3's, the one the saved query sorts by.** "An error's rate is its count of exceptions
  divided by the time from first_seen to last_seen" ([`labs/lab3.md`](../labs/lab3.md), step 7,
  lines 371-373). [#24](https://github.com/ENISSAY39/OceENS_fork/issues/24) asks for this one,
  and it can be computed from the exceptions alone. It says how often an error fires, not how
  often its route fails, and it measures bursts: the first two exceptions below, 47 s apart,
  made about 153 an hour; the same issue a day later is at 0.4.
- **The C3 review's, worked out by hand beside it.** "The rate of an error is its errors divided
  by the requests on its route" (step "Rank by the users reached, then by the rate"): how often
  that route fails. With twice as many exports, twice as many errors look like a worse error
  by Lab 3's rate, though the export fails just as often (the course's example: 40 failed out
  of 60 exports a day, then 80 out of 120, is two in three both weeks). It is not a column of
  the saved query: a `$exception` does not carry its route, and PostHog refuses one query over
  both `events` and `logs` (below). The course counts requests from PostHog Logs, where one
  logger, `uvicorn.access`, writes one line per request; on the course's branch, commit
  `666e4cb` (`EPF-MDE/OceENS`, `course-2026-c3-review`) adds it to the loggers sent, at
  `src/oceens/production_signals.py` lines 37-42.

### Where the requests come from

- **Sent since this PR.** The web server sends `uvicorn.access` to PostHog Logs
  ([`main.py`](../src/oceens/main.py) lines 136-142). Under uvicorn, `uvicorn.access` does not
  propagate to the root logger (uvicorn's `LOGGING_CONFIG`), so it gets the handler itself
  ([`production_signals.py`](../src/oceens/core/production_signals.py) lines 122-127). Test:
  `test_each_request_line_of_uvicorn_access_reaches_posthog_logs`
  ([`tests/test_production_signals.py`](../tests/test_production_signals.py) line 291). It
  fails without the change (`assert [] == [...]`: no access line arrives) and passes with it.
- **What one line carries.** Its body, as uvicorn writes it after each response
  (`uvicorn/protocols/http/h11_impl.py` lines 482-489, uvicorn 0.52.4):
  `- - "<METHOD> <path and query string> HTTP/<version>" <status>`, for example
  `- - "GET /api/surveys/12/export HTTP/1.1" 500`: uvicorn puts the client address first,
  and the handler sends `-` in its place (see below). Its resource:
  `service.name` = `oceens` and `deployment.environment` = the `POSTHOG_ENVIRONMENT` setting
  (`production_signals.py` lines 100-106); the test checks both. Its attributes: only
  `code.file.path`, `code.function.name` and `code.line.number` (read locally from
  OpenTelemetry's `LoggingHandler`, opentelemetry-sdk 1.44.0).
- **What it does not carry.** No user identity: uvicorn writes the line outside the request's
  PostHog context, and the log handler does not read that context anyway. Requests can be
  counted per route, not per user. No route template either: the path holds the real ids
  and the query string.
- **No IP address goes with it.** The image sets `FORWARDED_ALLOW_IPS="*"`
  ([`Dockerfile`](../Dockerfile) line 41), so uvicorn reads the client address from
  `X-Forwarded-For`: behind App Service, that is the user's IP address. The rate does not
  need it, so a filter on the PostHog log handler sends a copy of the line with `-` in its
  place (`_without_client_address()`,
  [`production_signals.py`](../src/oceens/core/production_signals.py) lines 44-56). Azure's
  own logs, written by uvicorn's console handler, keep it as before. Test:
  `test_the_other_handlers_of_uvicorn_access_still_get_the_client_address` (line 323): it
  fails without the filter (the body sent starts with `203.0.113.7:50000`) and passes with it.
- **Cost.** One log line per request, from the web server only (the daemon serves no
  request). PostHog Logs is free up to **10 GB a month**, then $0.25 per GB
  ([posthog.com/pricing](https://posthog.com/pricing), "Free every month" table, Logs row,
  read on 24 December 2026). One access line encodes to about 250 bytes of OTLP (measured
  locally with opentelemetry-exporter-otlp-proto-common 1.44.0, a batch of 100 lines: 248.7
  bytes each), so 10 GB is in the order of 40 million lines a month. That is an estimate:
  PostHog's pricing page does not say how it measures the size of a line, and the fork's
  number of requests a month has not been read.

### Grouping by route

A path holds ids (`/api/surveys/12/export`), so lines are grouped by **route**: drop the query
string, then replace every all-digit segment with `:id`. `GET /api/surveys/12/export?x=1`
becomes `GET /api/surveys/:id/export`. Every path parameter of the fork's routes is an integer
id (`{survey_id}`, `{template_id}`, `{provider_id}`, `{prompt_id}`, `{user_id}`,
`{section_id}`, `{question_id}`), so this gives back the route
template, with `:id` for the parameter.

An exception does not carry its route: a `$exception` event has the user, `environment`, and
`survey_id` for the daemon, not the path. The route of an error is read from its issue's stack:
the handler in the top frame of the fork's code, and the decorator above it. For example
`export_sondage_csv` is `GET /api/surveys/{survey_id}/export`
([`routers/surveys.py`](../src/oceens/routers/surveys.py) lines 781-782). A daemon error has no
route, so it has no rate by the C3 review's definition: read its surveys reached (below).

### The two saved queries

Saved on 25 December 2026 in PostHog project Oceens-Fork (308882), both on the dashboard
[Fork Production](https://eu.posthog.com/project/308882/dashboard/1247041)
([screenshot](evidence/c3c-dashboard-fork-production.png)). Both read the same window: since the
Promotion of 24 December 2026, 18:56 UTC.

1. **[Production errors by issue, with users reached](https://eu.posthog.com/project/308882/insights/qyhnql1i)**,
   the ranking:

   ```sql
   SELECT properties.$exception_issue_id AS issue,
          any(properties.$exception_types) AS types,
          count() AS exceptions,
          countDistinctIf(distinct_id, distinct_id LIKE '%@%') AS users,
          count(DISTINCT properties.survey_id) AS surveys,
          greatest(countDistinctIf(distinct_id, distinct_id LIKE '%@%'), count(DISTINCT properties.survey_id)) AS reached,
          round(count() * 3600 / nullIf(dateDiff('second', min(timestamp), max(timestamp)), 0), 1) AS rate_per_hour,
          min(timestamp) AS first_seen,
          max(timestamp) AS last_seen,
          any(properties.$exception_functions) AS functions
   FROM events
   WHERE event = '$exception'
     AND properties.environment = 'production'
     AND timestamp >= toDateTime('2026-12-24T18:56:00Z')
   GROUP BY issue
   ORDER BY reached DESC, rate_per_hour DESC
   ```

   - `users` counts only the ids that hold an `@`, the signed-in emails. posthog-python gives
     an event with no signed-in user a random id, which would count as one more user each time.
   - `reached` is `users`, or `surveys` for the daemon, the only code that sets `survey_id`.
   - `rate_per_hour` is Lab 3's rate. It is empty when all the exceptions fall in the same
     second (a single one, for example).
   - `functions` lists the functions of the stack, from the one that caught the exception to
     the one that raised it: it is how a row is matched to a route, and to the defects of
     [Left for later](#left-for-later).

2. **[Production requests by route](https://eu.posthog.com/project/308882/insights/pEsSWCO7)**,
   the requests the C3 review's rate divides by:

   ```sql
   SELECT concat(
            extract(body, '"([A-Z]+) '), ' ',
            replaceRegexpAll(extract(body, '"[A-Z]+ ([^ ?]+)'), '/[0-9]+', '/:id')
          ) AS route,
          count() AS requests
   FROM logs
   WHERE service_name = 'oceens'
     AND resource_attributes['deployment.environment'] = 'production'
     AND body LIKE '- - "% HTTP/%'
     AND body NOT LIKE '%/static/%'
     AND timestamp >= toDateTime('2026-12-24T18:56:00Z')
   GROUP BY route
   ORDER BY requests DESC
   LIMIT 1000
   ```

   It is a second query because PostHog keeps `logs` on another cluster than `events`, and its
   SQL refuses a query that reads both (PostHog's source, `posthog/hogql/workload.py`, read on
   25 December 2026). PostHog keeps logs 14 days by default
   ([posthog.com/docs/logs/start-here](https://posthog.com/docs/logs/start-here)), so from
   7 January 2027 this query starts to lose the first requests while the exceptions stay: the
   requests counted are therefore copied below when they are read.

### Rows read on 25 December 2026

Read about 13:16 UTC, on results computed about 13:11. The first table is **every row** the
ranking returned: one ([screenshot](evidence/c3c-query-errors-by-issue.png); PostHog displays
UTC+1 there, the times below are UTC).

| Date read | Issue | Types | Exceptions | Users | Surveys | Reached | Rate per hour (Lab 3) | first_seen | last_seen | Functions | Route | Requests on route | Exceptions / requests (C3 review) | Status |
|-----------|-------|-------|-----------:|------:|--------:|--------:|----------------------:|------------|-----------|-----------|-------|------------------:|----------------------------------:|--------|
| 25 December 2026, ~13:16 UTC | `01a2a96c-086a-77b3-a146-be38cc7068fe` | `HTTPError` | 8 | 1 | 0 | 1 | 0.4 | 24 December 2026, 18:59:15 | 25 December 2026, 13:08:34 | `test_provider`, `list_models`, `_list_models` | `GET /backend/providers/:id/test` | 9 | 8 / 9 = 0.89 | Open: the instructor's gateway answers 503 ([Production error read](#production-error-read-23)) |

The last four columns are not in the saved query: the route is read from `functions`
([`providers.py`](../src/oceens/routers/llm/providers.py) line 395), the requests from the second
query, the division is made by hand.

**Looked at first: this `HTTPError`.** It is the only row, so the ranking has nothing to
separate yet: neither `reached` nor the rate has put it before another error. It is still the
one to look at, because it reached a user (`reached` 1, the signed-in admin) and it keeps coming
back (0.4 an hour over 18 hours, last seen minutes before the read; 8 of the 9 requests of its
route). Looking at it leads outside the app: the 503 comes from the instructor's gateway, and
there is nothing to fix in the fork.

The requests, 22 rows ([query and row count](evidence/c3c-query-requests-by-route.png),
[20 of the rows](evidence/c3c-insight-requests-by-route.png)):

| Route | Requests |
|-------|---------:|
| `GET /` | 168 |
| `GET /dashboard/admin` | 94 |
| `GET /favicon.ico` | 59 |
| `GET /backend/providers` | 12 |
| `GET /backend/providers/:id/test` | 9 |
| `GET /dev/login` | 9 |
| `HEAD /dev/login` | 7 |
| `HEAD /` | 6 |
| `GET /backend/providers/:id/edit` | 4 |
| `POST /backend/providers/:id/update` | 2 |
| `HEAD /favicon.ico` | 2 |
| `GET /healthz`, `GET /robots933456.txt`, `GET /api/surveys/:id/visualisation`, `GET /backend/providers/new`, `GET /dashboard/survey-create`, `GET /backend/llm/costs`, `POST /dev/login`, `GET /login`, `GET /favicon.png` | 1 each |
| 2 more rows, below the fold of the screenshot (the container log has two routes not listed above, one request each: `POST /backend/providers/create`, `GET /backend/templates`) | not read |

**PostHog does not hold everything production did.** Checked against production's container log
over the same window (to 13:11 UTC), downloaded on 25 December 2026:

- `GET /backend/providers/:id/test`: 9 requests in both, but the log shows that all 9 failed
  with a 503, and PostHog has 8 exceptions. The route failed 9 times out of 9, not 8.
- `GET /`: 368 in the log, 168 in PostHog. `GET /backend/llm/costs`: 2 in the log, 1 in PostHog.
  The other 18 routes read above have the same count in both.

Why these are missing is not known. Until it is, a count read in PostHog is a minimum, and a
rate worked out from it is checked against the container log when it decides something.

How to read the ranking here:

- The daemon reports as `oceens-summaries`
  ([`summaries_generator_daemon.py`](../src/oceens/summaries_generator_daemon.py) line 335), a
  single identity with no `@`: its errors show 0 in `users`, however many programme managers
  wait on it. They are ranked by `surveys`, from its `survey_id` property (line 362). It serves
  no request, so its errors have Lab 3's rate and not the C3 review's.
- A request with no signed-in user has no email to report, so it reaches nobody by name
  ([`main.py`](../src/oceens/main.py) lines 187-188).
- Requests nobody made by hand count too: the deploy's wait polls `/dev/login`
  ([`action.yml`](../.github/actions/deploy-to-app-service/action.yml) line 128). They add to
  that route's requests only, and lower only its rate by the C3 review's definition.

## Left for later

Two defects found while reporting the caught exceptions ([PR
#16](https://github.com/ENISSAY39/OceENS_fork/pull/16)). They are left as found, on purpose,
and each has the condition that reopens it. The PR's Brief forbade changing the answer a user
gets, so the exceptions are now reported and the answers are unchanged.

**Decided on production rows, read 25 December 2026, about 13:16 UTC**
([#25](https://github.com/ENISSAY39/OceENS_fork/issues/25)), window since 24 December 2026,
18:56 UTC. The saved query
[Production errors by issue, with users reached](https://eu.posthog.com/project/308882/insights/qyhnql1i)
returned one row, the provider test's `HTTPError`
([Rows read](#rows-read-on-25-december-2026)), whose `functions` are `test_provider`,
`list_models` and `_list_models`: **no row** for any of the code paths below.

| Code path | Row in the saved query | Exceptions | Users reached | Requests on its routes (container log) | Decision |
|-----------|------------------------|-----------:|--------------:|---------------------------------------:|----------|
| `delete_survey_with_relations` (defect 1, and its message in defect 2) | no row, 25 December 2026 | 0 | 0 | 0 on `DELETE /api/surveys/:id` and `POST /api/surveys/:id/delete` | Leave for later |
| `remove_survey_student` (defect 2) | no row, 25 December 2026 | 0 | 0 | 0 on `DELETE /api/surveys/:id/students` | Leave for later |

What "no row" is worth here:

- **The query would show them.** Both `except` blocks call `report_caught_exception` before they
  answer (`helpers.py` line 191, `students.py` line 203), so neither failure is swallowed. The
  function that catches is in the stack PostHog receives, so its name would be in `functions`,
  as `test_provider` is in the row above.
- **It does not say that these paths work.** Production's container log has no request on these
  three routes in the window: nobody deleted a survey or removed a student, so nothing could
  fail.
- **One exception out of 9 is missing from PostHog's count** in the same window
  ([Rows read](#rows-read-on-25-december-2026)), so a single failure could be missed there. For
  `remove_survey_student`, the request line would still show it, with status 500. For
  `delete_survey`, it would not: the route answers 200 or 303 even when the deletion failed
  (defect 1), so the exception is the only signal, and the other trace is the survey still on
  the dashboard.

The triggers below are watched in that saved query, on the dashboard
[Fork Production](https://eu.posthog.com/project/308882/dashboard/1247041), by reading it: no PostHog
alert is set.

### 1. `delete_survey` ignores the response its helper returns

- **Where.** `delete_survey_with_relations`
  ([`services/helpers.py`](../src/oceens/services/helpers.py) lines 189-195) catches a
  database failure, rolls back, reports it, and *returns* a 500 `JSONResponse`. Its caller
  ([`routers/surveys.py`](../src/oceens/routers/surveys.py) line 759) discards the return
  value, commits (nothing left to commit) and answers as if the deletion had worked
  (lines 773-774).
- **What each side sees.** The user is told "Sondage supprimé avec succès." or is redirected to
  the dashboard, and the survey is still there. PostHog receives the exception.
- **Decision: leave for later.** Fixing it changes what the user is told, which PR #16 ruled
  out, and production has no row for it (0 exceptions, 0 users reached, read 25 December 2026).
- **Trigger to fix.** Whichever comes first: one row in the
  [saved query](https://eu.posthog.com/project/308882/insights/qyhnql1i) with
  `delete_survey_with_relations` in `functions`; or any other change to `delete_survey` or to that
  helper.

### 2. A missing `f` prefix: the user would read `{e}` literally

- **Where.** `"Impossible de retirer cet étudiant du sondage. ({e})"`
  ([`routers/students.py`](../src/oceens/routers/students.py) line 205) and `"Impossible de
  retirer ce sondage. ({e})"` ([`services/helpers.py`](../src/oceens/services/helpers.py) line
  193). Both strings hold `({e})` without the `f` that would fill it in.
- **Decision: leave for later.** Same Brief: the answer does not change in that PR, and
  production has no row for either path (0 exceptions, 0 users reached, read 25 December
  2026). It is also a
  decision, not only a typo. Adding the `f` puts the exception's text in the answer, which can
  carry database details; `routers/summaries.py` lines 106 and 160 already do that. The
  alternative is to drop `({e})`. Decide that before fixing.
- **Order.** The helper's message at `helpers.py:193` never reaches a user while defect 1
  stands, since its caller drops it. Fix defect 1 first.
- **Trigger to fix.** Whichever comes first: one row in the
  [saved query](https://eu.posthog.com/project/308882/insights/qyhnql1i) with
  `remove_survey_student` in `functions`; a fix of defect 1; or any other edit of these two handlers.

## Fix proved after deploy

TODO. A fix is proved only by rows read on production before and after a Promotion. The
first fix to go through one is #22's: [run 51647503634](https://github.com/ENISSAY39/OceENS_fork/actions/runs/51647503634), 24 December 2026, deployed `e42183f` (which holds
PR #47's `348fda3`) to production, answering that revision from 18:56 UTC. No production row
can exist from before: production ran `7291905`, which sent nothing. After, one issue list was
read on production (below); it shows the error absent, not the fix at work.

| Error (ledger row) | Fix commit | Deployed to staging by run | Promoted by run | Rows before | Rows after | Proved? |
|--------------------|------------|----------------------------|-----------------|-------------|------------|---------|
| Summaries daemon stops on a row deleted mid-write (`StaleDataError`, then `PendingRollbackError`; #22, upstream EPF-MDE/OceENS#157). | [PR #47](https://github.com/ENISSAY39/OceENS_fork/pull/47), merged 24 December 2026 16:27 UTC as `348fda3` | Run 51624800829, job "deploy to staging", success 24 December 2026 16:33 UTC, revision `348fda3` (read in `x-oceens-revision` on `/dev/login` before the reproduction) | [run 51647503634](https://github.com/ENISSAY39/OceENS_fork/actions/runs/51647503634), 24 December 2026 18:52-18:56 UTC: skipped run 51647175286 (`248dd61`, deploy still running), promoted `ghcr.io/enissay39/oceens_fork:e42183f…` from run 51639633127; production answers `x-oceens-revision: e42183f…` from 18:56:29 UTC | **Staging only**, read 24 December 2026 ~16:10 UTC: issue `PendingRollbackError` (id `01a2a8b0-2089-7173-9ebf-486a8a8a6824`), caused by `StaleDataError`, caused by `ConnectTimeout`; 1 exception, 1 user (the daemon's identity), 1 survey (`survey_id` 4), first and last seen 24 December ~15:34 UTC, `environment` `staging`. Screenshots: [stack](evidence/c3e-before-pendingrollback-stacktrace.png), [properties](evidence/c3e-before-pendingrollback-properties.png), [issue list](evidence/c3e-before-error-tracking-list.png). Reproduction below. No production row: production ran `7291905`, which sent nothing, until the Promotion. | **Staging only**, 24 December 2026 17:21-17:31 UTC, read in the container log and on the dashboard: the deleted row is dropped ("Synthèse 1 supprimée pendant sa génération : abandonnée.", 17:22:45), no `PendingRollbackError`, and the daemon goes on: after a new generation, one row fails about every 60 s ("0/85 [...] (5 en échec)" at 17:29:17; before the fix, "(0 en échec)" with no daemon left). PostHog Error tracking, read 24 December 2026 ~17:35 UTC, last hour: 2 issues only, `StaleDataError` (id `01a2a913-ac4e-71a3-b6e7-9965abc7dd19`; 2 occurrences, 1 user, `survey_id` 4, `environment` `staging`, tagged Handled, raised in `finish_summary` line 131: the one sent on purpose) and `ConnectTimeout` (id `01a2a8b0-208b-7341-8f3b-2f928dfd65df`; 7 occurrences, 1 user, `environment` `staging`); no `PendingRollbackError`. Screenshots: [issue list](evidence/c3e-after-staging-error-tracking-list.png), [`StaleDataError` stack](evidence/c3e-after-staging-staledataerror-stacktrace.png), [`StaleDataError` properties](evidence/c3e-after-staging-staledataerror-properties.png), [`ConnectTimeout` stack](evidence/c3e-after-staging-connecttimeout-stacktrace.png), [`ConnectTimeout` properties](evidence/c3e-after-staging-connecttimeout-properties.png). Reproduction below. **Production**, PostHog Error tracking, project Oceens-Fork, last hour, read 24 December 2026 ~19:27 UTC (window from about 18:27, so it covers the deploy of 18:56): one issue only, `HTTPError` (id `01a2a96c-086a-77b3-a146-be38cc7068fe`; 2 occurrences, 1 user, `environment` `production`: the provider test, [Production error read](#production-error-read-23)); no `PendingRollbackError`. No `environment` filter was set, so the list covers staging too. Screenshot: [issue list](evidence/c3e-after-production-error-tracking-list.png). This shows the error absent from production in that hour, not that the fix ran there: the reproduction (deleting a survey's summaries while one is being written) was not run on production. | **Not proved on production.** No production row before exists (production sent nothing before the Promotion), and the production after shows only an absence, with the trigger not run. Staging has both (above), but the rule of this section asks for production rows. |

**#22 before, on staging** (revision `5c6874b`, 24 December 2026, times UTC). No LLM was
called: the summaries used a fake provider, "Faux fournisseur", whose base URL
`http://example.com:81/v1` drops connections, so the daemon's model check (`GET /v1/models`)
waits for its 30 s connect timeout; its key is a staging-only setting, `LLM_FAKE_API_KEY`. A
first try with `http://10.255.255.1/v1` did not reproduce: from Azure that address is refused at
once, so all 85 rows failed in 9 s, before the deletion (issue `ConnectionError`, 85
exceptions, ~15:11).

1. 15:32:37: summaries generated for survey 4, 85 rows.
2. 15:33:24: `POST /api/surveys/4/destroy-summaries`, while the daemon waits in `check_model`.
3. 15:34:02-03: the check fails, the daemon writes the failure to the deleted row, and dies
   (container log, `az webapp log tail`):

   ```text
   15:34:02.55 ERROR:     Vérification du modèle faux-modele impossible chez Faux fournisseur
   15:34:03.69 sqlalchemy.orm.exc.StaleDataError: UPDATE statement on table 'summaries' expected to update 1 row(s); 0 were matched.
   15:34:03.73 sqlalchemy.exc.PendingRollbackError: This Session's transaction has been rolled back due to a previous exception during flush. [...]
   ```

   `StaleDataError` comes from `finish_summary` (line 130), called by `process_summary` (line
   207) from `main` (line 350); the safety net then reads `summary_row.summary_id` (line 358) on
   that session, which raises `PendingRollbackError` out of `main()`
   ([`summaries_generator_daemon.py` at `5c6874b`](https://github.com/ENISSAY39/OceENS_fork/blob/5c6874b/src/oceens/summaries_generator_daemon.py#L347-L367)).
   The entry point's `sys.exit(main())` ends the process, and nothing restarts it: `main.py`
   starts it with a bare `Popen` ([`main.py`](../src/oceens/main.py) line 86).
4. 15:35:32: summaries generated again for survey 4. At 15:38:02 the dashboard still read
   "Génération des résumés en cours : 0/85, il reste environ 31 min (0 en échec)", and the daemon
   had written no line since 15:34:03 (case 4 of
   [Signals that were missing or misled](#signals-that-were-missing-or-misled)).

**#22 after, on staging** (revision `348fda3`, deployed by run 51624800829, 24 December 2026,
times UTC). Same setup as the before, recreated after the deploy wiped the database: "Faux
fournisseur" (`openai`, `http://example.com:81/v1`, key setting `LLM_FAKE_API_KEY`, model
`faux-modele`) and a prompt that uses it. Staging was not restarted during the reproduction.

1. 17:21:36: summaries generated for survey 4, 85 rows.
2. 17:22:26: `POST /api/surveys/4/destroy-summaries` (303), while the daemon waits in
   `check_model`.
3. 17:22:45: the check fails, the daemon drops the deleted row, and goes on (container log,
   `az webapp log tail`):

   ```text
   17:22:45.20 ERROR:     Vérification du modèle faux-modele impossible chez Faux fournisseur
   17:22:45.66 WARNING:   Synthèse 1 supprimée pendant sa génération : abandonnée.
   ```

   No `StaleDataError` traceback and no `PendingRollbackError` in the log: `StaleDataError` is
   caught, logged as that warning, sent to Error tracking on purpose, and rolled back
   ([`summaries_generator_daemon.py` at `348fda3`](https://github.com/ENISSAY39/OceENS_fork/blob/348fda3/src/oceens/summaries_generator_daemon.py#L359-L375));
   the row's id is read before the processing (line 359), so nothing reads the failed session.
4. 17:23:37: summaries generated again for survey 4. The daemon takes the rows one by one, and
   each fails its model check, about 60 s apart:

   ```text
   17:24:46.06 ERROR:     Vérification du modèle faux-modele impossible chez Faux fournisseur
   17:25:46.33 ERROR:     Vérification du modèle faux-modele impossible chez Faux fournisseur
   17:26:46.68 ERROR:     Vérification du modèle faux-modele impossible chez Faux fournisseur
   17:27:47.06 ERROR:     Vérification du modèle faux-modele impossible chez Faux fournisseur
   17:28:47.43 ERROR:     Vérification du modèle faux-modele impossible chez Faux fournisseur
   ```

   The dashboard read "Génération des résumés en cours : 0/85, il reste environ 30 min (3 en
   échec)" at 17:27:22, then "0/85, il reste environ 29 min (5 en échec)" at 17:29:17. Before the
   fix it stayed at "(0 en échec)".
5. 17:29:26: `destroy-summaries` again, to empty the queue rather than let 80 more rows fail. At
   17:29:48 the daemon dropped the row it was on, "Synthèse 6 supprimée pendant sa génération :
   abandonnée.", with again no `PendingRollbackError`. Across 17:21-17:31, the container log has
   7 model-check tracebacks (`ConnectTimeout`) and nothing else from the daemon.

6. PostHog Error tracking, project Oceens-Fork, read 24 December 2026 ~17:35 UTC, range "Last
   hour": 2 issues, and no `PendingRollbackError`
   ([issue list](evidence/c3e-after-staging-error-tracking-list.png)).
   - `StaleDataError` (id `01a2a913-ac4e-71a3-b6e7-9965abc7dd19`): 2 occurrences, 1 user, seen
     13 and 6 minutes before the read, so about 17:22 and 17:29 (steps 3 and 5). Tagged
     Handled: it is the exception the fix sends on purpose, raised in `finish_summary` (line
     131), called by `process_summary` (line 208) from `main` (line 364), caused by
     `ConnectTimeout` from `check_model` (`llm_client.py` line 467), then `MaxRetryError`
     ([stack](evidence/c3e-after-staging-staledataerror-stacktrace.png)). Properties:
     `environment` `staging`, `survey_id` 4
     ([properties](evidence/c3e-after-staging-staledataerror-properties.png)).
   - `ConnectTimeout` (id `01a2a8b0-208b-7341-8f3b-2f928dfd65df`): 7 occurrences, 1 user, as many
     as the model-check tracebacks in the container log; stack `_list_models`
     (`llm_client.py` line 442), `check_model` (line 467), `process_summary` (line 197)
     ([stack](evidence/c3e-after-staging-connecttimeout-stacktrace.png)). Properties:
     `environment` `staging`, `survey_id` 4
     ([properties](evidence/c3e-after-staging-connecttimeout-properties.png)).

## Signals that were missing or misled

A signal is **missing** when something went wrong and nothing said so, and **misleading** when
it said something other than what was true. Each case gives what was seen, what was actually
happening, how it was found, and the commit or PR that closed the gap, or why it stays open.
Cases 1 to 3 come from the code, the pull requests and the logs; **none of them was observed
as a PostHog row**. Since then, PostHog was read on 24 December 2026: on staging, a log line
showing that case 2 now reads right, and the rows of #22's before, from which case 4 comes; on
production, the provider test's `HTTPError`, which closes case 1's last open point and shows
case 2 reading right there. No production row has misled so far. TODO: add each case a
production row misleads once one does.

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
- **Arrived on production.** The provider test's caught `HTTPError` of 18:59:15 and 19:00:02
  UTC, 24 December 2026, is in Error tracking as issue `01a2a96c-086a-77b3-a146-be38cc7068fe`,
  2 occurrences, `environment` `production`, tagged Handled
  ([Production error read](#production-error-read-23)). On staging, they arrived the same day:
  `ConnectTimeout` and `ConnectionError` (85) from the daemon's model check, and
  `ConnectTimeout` from the provider test
  ([screenshot](evidence/c3e-before-error-tracking-list.png)).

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

  **Date, environment and log line: not kept.** The log stream was read live and not saved,
  and the staging logs that can still be downloaded start on 12 December 2026. The 401 seen
  on staging on 11 December at 15:08 is not this case: it came from a dev login key left out
  on `/dev/login`, not from a provider. So whether PostHog could have shown it is not known
  either: the provider test reports what it catches only since `a701c70` (PR #16, 17 October
  2026), and from then on the `HTTPError` it sends carries "401 Client Error: Unauthorized"
  in its message.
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
- **Seen since the fix.** On 24 December 2026 on staging (deploy of `d49d780`), the Mistral
  key answered **HTTP 402** "You need a subscription to access this API". It was read right in
  both places, and neither says "Serveur injoignable":
  - `/backend/providers`, under the provider: "Crédit ou quota épuisé chez le fournisseur : la clé est valide
    mais le compte ne peut plus générer. […] (fournisseur Ollama EPF, modèle
    ministral-14b-latest, HTTP 402)"
    ([`evidence/c3f-provider-402-staging.png`](evidence/c3f-provider-402-staging.png));
  - **PostHog Logs**, project Oceens-Fork, at level Warn: the click on **Tester**, logged by
    the route `GET /backend/providers/1/test` three seconds after the `/dev/login` that
    opened the session
    ([`evidence/c3f-posthog-logs-402-staging.png`](evidence/c3f-posthog-logs-402-staging.png)):

    ```text
    2026-12-24 13:27:09.461  Ping fournisseur Ollama EPF (quota) : ⚠️ Crédit ou quota épuisé chez le fournisseur : la clé est valide mais le compte ne peut plus générer. Rechargez le compte ou choisissez un autre fournisseur. (fournisseur Ollama EPF, modèle ministral-14b-latest, HTTP 402) Détail : You need a subscription to access this API.
    ```

    The time is UTC (14:27 in Paris), and the same click is in the container log with
    `GET /backend/providers/1/test HTTP/1.1" 200 OK` right after it (the route answers 200
    with `"ok": false`, so the status line alone says nothing). So this signal now reaches
    PostHog without `az webapp log tail`. The line comes from the last step of the test, the
    generation ping (`ping_generation`), which named HTTP statuses before `821b5c6` too: it
    shows the signal reading right, not the fix itself. The 401 on the model listing, which
    `821b5c6` changed, is shown by the tests above only.
  - **On production**, 24 December 2026, revision `e42183f` (the first production image with
    `821b5c6`), times UTC: "Tester" on "Ollama EPF" answered "Le fournisseur a répondu HTTP
    503 (voir les logs serveur)." at 18:59:15 and 19:00:02. Before `821b5c6` it would have
    read "Serveur injoignable". Container log
    (`/appsvctmp/volatile/logs/runtime/container.log`, read through Kudu; token replaced):

    ```text
    2026-12-24T18:59:15.2900333Z WARNING:  Test fournisseur Ollama EPF : HTTP 503 : 503 Server Error: Service Unavailable for url: https://epf-mde-course-gateway.azurewebsites.net/oceens/<token>/v1/models
    ```

    The 503 is the gateway's own: at 19:04-19:06 the gateway answered `503` to
    `GET <base>/models` with and without the key, and to `GET /` on its root, with App
    Service's "503 Service Unavailable" page (README,
    [How the fork is deployed](../README.md#how-the-fork-is-deployed)); its root still did at
    19:25:20 UTC ([screenshot](evidence/c3a-production-gateway-503.png)). Read in PostHog the
    same evening: both lines in Logs, Warn, `production`, at 18:59:15.288 and 19:00:02.826
    ([screenshot](evidence/c3a-production-logs-test-fournisseur.png)), and the `HTTPError` in
    Error tracking, 2 occurrences, `environment` `production`
    ([stack](evidence/c3a-production-httperror-stacktrace.png)); details in
    [Production error read](#production-error-read-23).
- **Found on the way, open: the provider's URL is written in the line.** The warning prints the
  `HTTPError`, whose message ends with the URL called. On production that URL carries the
  gateway's token, so the token is in the container log line above. The same message is what
  the route sends to Error tracking (`report_caught_exception(error)`), and the line goes to
  PostHog Logs through the `uvicorn` logger: both were read there on 24 December 2026 with the
  token in clear (the exception's message, and the two Warn lines). So anyone who can read the
  PostHog project can read the token. The screenshots in `evidence/` hide it under a black box;
  the rows in PostHog do not. Not fixed: the line and the exception would have to drop the
  URL's path, or the token would have to move out of the URL.
- **Found on the way, left.** The French messages already in `providers.py` are stored
  double-encoded (already in `0da8b48`, the file's first commit under that path), so the ping's "Clé d'API refusée" reaches the browser as
  "ClÃ© d'API refusÃ©e" (as do "Non authentifiÃ©." and "AccÃ¨s refusÃ©."). The two messages
  added by `821b5c6` are plain UTF-8. Re-encoding the file is a change of its own.

### 3. Other signals that misled

| What was seen | What it suggested | What was actually happening | How it was found | Closed by, or why open |
|---------------|-------------------|-----------------------------|------------------|------------------------|
| No row from production | Production has no errors | Production runs an image built before the wiring: nothing could be sent. "No row" means "not wired" until a Promotion ships it. | Comparing the only Promotion, run 38384524251 (commit `7291905`, 13 October), with the merge of [PR #15](https://github.com/ENISSAY39/OceENS_fork/pull/15) on 16 October | Closed by the Promotion: production runs the wiring since run 51647503634 (24 December 2026, 18:56 UTC). From then on, "no row" is a real "no row". |
| A daemon error with one user reached | A minor error | The daemon's identity is one distinct user, `oceens-summaries`: its errors are counted in surveys, not users. | Reading `summaries_generator_daemon.py` lines 333-335 | Open by design: the daemon has one identity. The ranking reads its `survey_id` instead ([Ranking query](#ranking-query)). |
| An error in Error tracking for `delete_survey` | The user was told it failed | The user was told it succeeded, and the survey is still there. | Reading the code while reporting the caught exceptions ([PR #16](https://github.com/ENISSAY39/OceENS_fork/pull/16), "Left as found") | Open: defect 1 in [Left for later](#left-for-later), with its trigger. `surveys.py` lines 759 and 773-774. |
| The deploy's `/dev/login` answers 200, 0 to 1 s after the image is set (all 9 staging deploys read) | The new revision is up | The wait cannot tell which revision answers, and a previous container may still be serving. Not a PostHog signal, but the same kind of mistake. | Reading the logs of the 9 staging deploys | Closed for staging by #30: the app names its commit (`tests/test_revision.py`) and the wait compares it; first run of it, `48810976786`. Closed for the Promotion too: run 51647503634 waited 209 s on `e42183f`, through 13 headerless `200`s from the previous container ([README, What the pipeline does not catch](../README.md#what-the-pipeline-does-not-catch-c2f)). |

### 4. A dead daemon: absent from Logs (missing), and a progress that still counts down (misleading)

Seen on staging on 24 December 2026, while reproducing #22
([Fix proved after deploy](#fix-proved-after-deploy)); times UTC.

- **(a) Missing: the daemon's death is not in PostHog Logs.** The dying daemon's only lines
  there are "Daemon de synthèses démarré." (15:29:31) and the `Vérification du modèle …` ERROR
  (15:34:02.5); nothing says it stopped. The exception that ended it at 15:34:03 is uncaught:
  Python writes it to stderr through `sys.excepthook`, not through `logging`, so the
  OpenTelemetry log handler never gets it. It reaches Error tracking only because it leaves
  `production_signals.context()`, which sends any exception leaving it
  ([`production_signals.py`](../src/oceens/core/production_signals.py) lines 153-170). Found by
  comparing Logs with the container log, which has the traceback. 6 log batches also failed to
  export that afternoon (read timeout to the PostHog host); which lines they held is not known.
  **Open.** It closes when the daemon logs the exception before it exits (a `logger.exception`
  around the loop of `main()`, or a `sys.excepthook` that logs). PR #47 does not do it: it keeps
  the daemon alive in this case, but an exception leaving `main()` for another reason, for
  example from the queue's `select`, outside the `try`, still skips `logging`.
- **(b) Misleading: the dashboard counts down for a dead daemon.** At 15:38:02 it read
  "Génération des résumés en cours : 0/85, il reste environ 31 min (0 en échec)", though no
  daemon had run since 15:34:03. The estimate is the queue's pending rows times 22 s (85 × 22 s
  ≈ 31 min, [`summary_progress/_progress.py`](../src/oceens/summary_progress/_progress.py) lines
  48-55): it reads the `summaries` table only, and nothing tells it whether a daemon consumes
  it. There is no heartbeat, and `main.py` keeps the `Popen` (line 86) only to stop it at
  shutdown (lines 155-161). Found in the container log: no daemon line after 15:34:03.
  **Partly closed by [PR #47](https://github.com/ENISSAY39/OceENS_fork/pull/47)**, merged 24
  December 2026 and seen on staging the same day ([Fix proved after deploy](#fix-proved-after-deploy)):
  in this case the daemon drops the deleted row and goes on
  ([`tests/test_summaries_daemon_survives.py`](../tests/test_summaries_daemon_survives.py)).
  **Open** for a daemon that dies for any other reason: the estimate keeps running with nothing
  consuming the queue. Restarting the daemon, or showing that it is gone, is out of scope of
  EPF-MDE/OceENS#157.
