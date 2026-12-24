# Evidence screenshots

Screenshots of pages that only the repository owner can open, so that a reader without
admin rights can still see them. Each one backs a claim in the README; the claim itself is
also backed by command output there.

| File | What it shows | Backs |
| ---- | ------------- | ----- |
| [`c2c-ruleset.png`](c2c-ruleset.png) | Settings > Rules > Rulesets: the ruleset `required-checks` (id `30419775`), shown active, with "3 branch rules • targeting 1 branch". The rules themselves (no deletion, no force push, `architecture` and `test` required) are in the JSON in the README | [Required checks (C2.c)](../../README.md#required-checks-c2c) |
| [`c2c-pr12-blocked.png`](c2c-pr12-blocked.png) | The merge box at the bottom of [PR #12](https://github.com/ENISSAY39/OceENS_fork/pull/12): `architecture / test` failing on `pull_request` and `push`, all four checks marked Required, and the "Merge pull request" button disabled | [Required checks (C2.c)](../../README.md#required-checks-c2c) |

The screenshots must not show an email address or any other personal data.
