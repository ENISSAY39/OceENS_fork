# Evidence screenshots

Screenshots of pages that only the repository owner can open, so that a reader without
admin rights can still see them. Each one backs a claim in the README or the Error
Ledger; the claim itself is also backed by text there (command output, log lines, issue
ids).

| File | What it shows | Backs |
| ---- | ------------- | ----- |
| [`c2c-ruleset.png`](c2c-ruleset.png) | Settings > Rules > Rulesets: the ruleset `required-checks` (id `30419775`), shown active, with "3 branch rules • targeting 1 branch". The rules themselves (no deletion, no force push, `architecture` and `test` required) are in the JSON in the README | [Required checks (C2.c)](../../README.md#required-checks-c2c) |
| [`c2c-pr12-blocked.png`](c2c-pr12-blocked.png) | The merge box at the bottom of [PR #12](https://github.com/ENISSAY39/OceENS_fork/pull/12): `architecture / test` failing on `pull_request` and `push`, all four checks marked Required, and the "Merge pull request" button disabled | [Required checks (C2.c)](../../README.md#required-checks-c2c) |
| [`c3f-provider-402-staging.png`](c3f-provider-402-staging.png) | `/backend/providers` on staging, 24 December 2026: the provider's HTTP 402 read as "Crédit ou quota épuisé", not "Serveur injoignable". The dev-mode banner stays, with the signed-in email masked | [Error Ledger, signal 2](../error-ledger.md#2-serveur-injoignable-for-a-provider-that-had-answered-misleading) |
| [`c3f-posthog-logs-402-staging.png`](c3f-posthog-logs-402-staging.png) | PostHog Logs, project Oceens-Fork, 24 December 2026: the same 402 as the Warn line of a click on **Tester**, at 13:27:09 UTC | [Error Ledger, signal 2](../error-ledger.md#2-serveur-injoignable-for-a-provider-that-had-answered-misleading) |
| [`c3e-before-pendingrollback-stacktrace.png`](c3e-before-pendingrollback-stacktrace.png) | PostHog Error tracking, project Oceens-Fork, read 24 December 2026: issue `PendingRollbackError` (#22 before, staging), 1 occurrence, 1 user, its stack (`main` line 358, `context` line 170) caused by `StaleDataError` (`finish_summary` 130, `process_summary` 207, `main` 350), caused by `ConnectTimeout` to `example.com:81` | [Error Ledger, Fix proved after deploy](../error-ledger.md#fix-proved-after-deploy) |
| [`c3e-before-pendingrollback-properties.png`](c3e-before-pendingrollback-properties.png) | The same issue's Properties tab: `environment` `staging`, `survey_id` `4`, first and last seen together: the volume chart's single bar, at about 15:34 | [Error Ledger, Fix proved after deploy](../error-ledger.md#fix-proved-after-deploy) |
| [`c3e-before-error-tracking-list.png`](c3e-before-error-tracking-list.png) | Error tracking's issue list, last hour, 24 December 2026: `PendingRollbackError` (1), two `ConnectTimeout` (1 each: the daemon's model check and the provider test) and `ConnectionError` (85, the first try that did not reproduce) | [Error Ledger, Fix proved after deploy](../error-ledger.md#fix-proved-after-deploy) |

The screenshots must not show an email address or any other personal data.
