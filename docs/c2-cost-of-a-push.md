# Cost of one push (C2.g)

What one push to the fork costs in CI, measured on its real runs, what was changed to make it
cost less, and what still makes a build drift. Issue: ENISSAY39/OceENS_fork#20.

Every figure was read on 11 December 2026, read-only, from `ENISSAY39/OceENS_fork`: the 44
runs of `architecture.yml` (2 October to 11 December 2026) and the one `promote` run. The
exception is the push to the default branch, which costs more since then and was
[measured again on 25 December 2026](#the-default-branch-push-measured-again-on-25-december-2026).
Line numbers are those of the commit that adds this page, and may move with later commits.

## How it was measured

```bash
# Every run, with its event, branch and commit
gh run list -R ENISSAY39/OceENS_fork -L 100 -w architecture \
  --json databaseId,event,headBranch,headSha,attempt
# The jobs of one run, every attempt, with their start and end
gh api "repos/ENISSAY39/OceENS_fork/actions/runs/<run>/jobs?filter=all"
# What GitHub bills for one run
gh api repos/ENISSAY39/OceENS_fork/actions/runs/<run>/timing
# A run's logs: build steps, resolved image digests, cache hits
gh run view <run> -R ENISSAY39/OceENS_fork --log
```

A job's time is its `completed_at` minus its `started_at`, in whole seconds. Skipped jobs
are left out, and so are the re-run attempts of run `38376530741`, except where named.

**Billed minutes.** The fork is public, and GitHub does not bill standard hosted runners on a
public repository: the `timing` endpoint returns `total_ms: 0` for **all 51 runs** of the
fork. The figures below therefore also give the **billed-equivalent** minutes: what the same
jobs would cost on a private repository, where GitHub rounds each job up to the next whole
minute. That is the cost to cut, since a job of 9 s bills as much as a job of 59 s.

## What one push cost before this change

| Job | When it ran | Seen over the runs |
|-----|-------------|--------------------|
| `architecture` | every push, every pull request | 7 to 13 s, median 9 s (44 jobs) |
| `test` | every push, every pull request, since [PR #11](https://github.com/ENISSAY39/OceENS_fork/pull/11) | 9 to 26 s, median 14.5 s (30 jobs) |
| `deploy to staging` | a push to the default branch whose two checks passed | 60 to 118 s, median 77.5 s (10 jobs) |

| One push | Runs | Job time | Billed-equivalent | Billed |
|----------|------|----------|-------------------|--------|
| **To the default branch** (deploys), on 11 December; [6 to 7 min on 25 December](#the-default-branch-push-measured-again-on-25-december-2026) | 1 run, 3 jobs | 82 to 141 s, median 107 s (10 runs) | **4 min** (3 min once) | 0 |
| **To a branch with an open pull request** | 2 runs, 4 jobs | 40 to 59 s, median 49 s (7 commits) | **4 min** | 0 |
| To a branch with no pull request | 1 run, 2 jobs | 20 and 24 s (2 runs) | 2 min | 0 |
| The Promotion (by hand) | 1 run, 2 jobs | 5 s + 115 s (run `38384524251`) | 3 min | 0 |

- **The default branch.** The 10 first attempts are runs `38376530741` (whose deploy failed
  after 62 s), `38381933693`, `38383801761`, `38385701630`, `38951979472`, `38960317440`,
  `39008249457`, `39010671386`, `48762119693` and `48770399113`. The deploy is over a minute in
  all but one, so it bills 2 minutes, and the push 4: `architecture` 1, `test` 1, deploy 2.
  Run `48762119693` (push of `34f0e74`): 9 s, 17 s and 89 s, so 4 billed-equivalent
  minutes, not 3. The exception is `39008249457`, whose deploy took exactly 60 s.
- **A branch with an open pull request.** `on: push` and `on: pull_request` had no filter, so
  each commit pushed to such a branch ran the two checks twice, on the same commit. The 7
  commits that have both runs with both jobs:

  | Commit | Push run | Pull request run | Together |
  |--------|----------|------------------|----------|
  | `9e63360` | `37022125144`, 23 s | `37022133706`, 23 s | 46 s |
  | `6d3d366` | `37022385782`, 23 s | `37022393681`, 20 s | 43 s |
  | `b30d3aa` | `37024517566`, 19 s | `37024525791`, 21 s | 40 s |
  | `5ffbef5` | `38383557980`, 26 s | `38383589005`, 23 s | 49 s |
  | `b01e7db` | `38385514953`, 27 s | `38385633380`, 22 s | 49 s |
  | `66c0bb9` | `38960045758`, 31 s | `38960116488`, 28 s | 59 s |
  | `c4d22f6` | `39010531526`, 32 s | `39010612999`, 25 s | 57 s |

  Every job is under a minute, so each run bills 2 minutes and each commit 4. Merging the pull
  request then pays the default-branch push once more: 4 minutes on 11 December, 6 to 7 on
  25 December.
- **Where the deploy's time goes**, in run `48770399113` (77 s): the step `Build and push the
  image, unless it exists` took 38 s. Of that, the build's `RUN` layers took 2.9 s (`apt-get`),
  5.9 s (`uv sync --frozen --no-install-project`) and 1.2 s (`uv sync --frozen`), exporting the
  image 15.0 s, and pushing it about 5 s. The rest of the job is the Azure login, writing the
  settings and setting the image.

## The reduction: `push` runs on the default branch only

[`architecture.yml`](../.github/workflows/architecture.yml) line 4 now reads:

```yaml
  push: { branches: [course-2026-fallback-clean-bench] }  # other branches: their pull request runs the checks, once
```

A commit pushed to a pull request's branch is now checked once, by its `pull_request` run.

- **The required checks still run on every pull request.** `pull_request:` (line 5) has no
  filter, and both jobs keep their names, `architecture` (line 9) and `test` (line 19), so a
  ruleset requiring those two checks ([Required checks (C2.c)](../README.md#required-checks-c2c))
  still finds them on every pull request.
- **The default branch is unchanged.** A push to it runs `architecture`, `test` and
  `deploy to staging` as before (the `if` on line 32 reads the repository's default branch since #30). The Promotion reads only
  the push runs of the default branch
  ([`promote.yml`](../.github/workflows/promote.yml) line 39), and those still exist.

| One push to a branch with an open pull request | Runs | Job time | Billed-equivalent |
|-------------------------------------------------|------|----------|-------------------|
| Before (measured, 7 commits above) | 2 | 40 to 59 s, median 49 s | 4 min |
| After (expected: the pull request runs above, alone) | 1 | 20 to 28 s, median 23 s | 2 min |
| After (measured, run `48809176923`, commit `568c8fe`) | 1 | 30 s (`architecture` 10 s + `test` 20 s) | 2 min (1 + 1) |

The "expected" line is not a measurement of the new workflow: it is the pull request half of
the runs measured above, on the assumption that removing the push run changes nothing in the
other one. The "measured" line is the first run of the new workflow: this branch,
`feat/20-cost-of-a-push`, has exactly one `architecture` run, `48809176923`, of event
`pull_request` on commit `568c8fe`, and **no run of event `push`**: pushing the branch started
none. Its jobs, `gh api` read on 11 December 2026: `architecture` 10 s, `test` 20 s,
`deploy to staging` skipped (0 s). The two jobs ran in parallel; their sum, 30 s, is the
"job time" as counted everywhere above, and each bills 1 minute, so 2 billed-equivalent
minutes (the `timing` endpoint still returns `total_ms: 0`, the fork being public). That is
2 minutes where the same commit cost 4 before: the push run is gone. The 30 s is a little
over the expected 20 to 28 s: the `test` job took 20 s, inside the 9 to 26 s seen before, and
the pull request half of the earlier commits is a different set of commits. One run is one
sample. The next commits pushed to this branch will add more `pull_request` runs, and still
no `push` run:

```bash
# Expect only "pull_request" events for the branch's commits, never "push"
gh run list -R ENISSAY39/OceENS_fork -w architecture -b feat/20-cost-of-a-push \
  --json databaseId,event,headSha,conclusion
# Then, for each run id listed, the job times
gh api "repos/ENISSAY39/OceENS_fork/actions/runs/<run>/jobs" \
  --jq '.jobs[] | "\(.name) \(.started_at) \(.completed_at) \(.conclusion)"'
```

Applied to the history, the filter would have removed 14 of the 44 runs: 23 jobs, 282 s of
the 1666 s of job time (17 %), 23 billed-equivalent minutes. Those 14 are the push runs on
branches other than the default one: the 7 push runs in the table above, 5 older ones of
`architecture` alone (`37010758228`, `37011531879`, `37017205111`, `37018829521`,
`37020691143`), and 2 runs of branches that never had a pull request.

**What it costs.** Those last 2 runs (`38951431014` on `docs/labs`, `39009893792` on
`claude/epic-noether-4z93r1`) would not run at all now: a branch with no pull request gets no
check until one is opened. Open a draft pull request to have them, or run the checks locally
(`uv run pytest`, `uv run tach check`, `uv run python scripts/check_cycles.py`). The branch
name is also written in the workflow, on line 4 only: line 32 reads the repository's default
branch since [PR #30](https://github.com/ENISSAY39/OceENS_fork/pull/30). Renaming the default
branch still means changing line 4, or no push would start the workflow (the fourth gap of
[What the pipeline does not catch](../README.md#what-the-pipeline-does-not-catch-c2f)).

## The default-branch push, measured again on 25 December 2026

The last 10 successful push runs of `architecture.yml` on the default branch, read on
25 December 2026 with the same commands and counted the same way:

| Run | `architecture` | `test` | `deploy to staging` | Job time | Billed-equivalent |
|-----|----------------|--------|---------------------|----------|-------------------|
| `51593083651` | 12 s | 27 s | 288 s | 327 s | 7 min |
| `51593507696` | 12 s | 31 s | 232 s | 275 s | 6 min |
| `51600220122` | 12 s | 22 s | 229 s | 263 s | 6 min |
| `51601817802` | 13 s | 24 s | 229 s | 266 s | 6 min |
| `51608854360` | 11 s | 20 s | 292 s | 323 s | 7 min |
| `51624800829` | 13 s | 25 s | 263 s | 301 s | 7 min |
| `51639633127` | 9 s | 24 s | 227 s | 260 s | 6 min |
| `51647175286` | 10 s | 29 s | 396 s | 435 s | 9 min |
| `51780050807` | 13 s | 23 s | 227 s | 263 s | 6 min |
| `51794294081` | 9 s | 27 s | 246 s | 282 s | 7 min |

So 260 to 435 s, median 278.5 s, and 6 or 7 billed-equivalent minutes (9 once), where the
11 December measurement gave 82 to 141 s, median 107 s, and 4 minutes. GitHub still bills 0:
the `timing` endpoint of run `51794294081` returns `total_ms: 0`.

**Why it rose: the deploy now waits for the new container.** Since
[PR #30](https://github.com/ENISSAY39/OceENS_fork/pull/30) (commit `1ec7607`), the deploy's
last step ends only when `/dev/login` answers with the deployed commit, not on the first `200`,
which the previous container could give. The step's own log line gives the wait, "*N* s after
the image was set":

| Runs | Wait | `deploy to staging` | Billed-equivalent, whole push |
|------|------|---------------------|-------------------------------|
| The last 3 before the change (`48770399113`, `48810563251`, `48810712641`, 11 December) | 0 to 5 s | 75 to 82 s | 4 min |
| The first 3 after it (`48810976786`, `48818205556`, `48819130494`, 11 December) | 93 to 109 s | 167 to 189 s | 5 to 6 min |
| The 10 runs above (24 and 25 December) | 142 to 329 s | 227 to 396 s | 6 to 9 min |

Building and pushing the image did not get slower: 35 to 58 s in the 10 runs above, 38 to
46 s in the last 3 before the change. Why the wait itself grew from 93 to 109 s on 11 December
to 142 to 329 s two weeks later was not looked into.

The reduction above is not affected: it is about pushes to a pull request's branch, which
deploy nothing.

## What already kept the cost down

- **One image per commit, built once.** The deploy builds the pushed commit's image only if
  `docker manifest inspect` finds no image tagged with that commit
  ([`architecture.yml`](../.github/workflows/architecture.yml) lines 72-90). Run
  `38376530741`, attempt 3, re-ran the deploy alone in **36 s**, and its log says the image was
  "already built". Only a push to the default branch builds an image.
- **The Promotion builds nothing** ([`promote.yml`](../.github/workflows/promote.yml)
  lines 1-3): it deploys the tag of staging's last green deploy.
- **One deploy at a time.** `deploy to staging` and `promote to production` each have a
  `concurrency` group with `cancel-in-progress: false` (`architecture.yml` lines 39-41,
  `promote.yml` lines 66-68): a second deploy waits for the first instead of cancelling it.

## Reductions looked at and not made

- **The uv cache is already on.** `setup-uv` caches by default on GitHub-hosted runners: the
  `test` job of run `48770399113` logs `enable-cache: auto`, then `Cache hit for:
  setup-uv-2-…` and `Cache Size: ~48 MB`. `uv sync --locked` took 0 or 1 s in every
  `architecture` and `test` job read. There is nothing left to save there.
- **A Docker layer cache would save at most about 9 s of the deploy.** The two layers that do
  not depend on the code (`apt-get` and the dependencies) took 2.9 + 5.9 s in run
  `48770399113`; the export and the push, 20 s together, would remain, and a cache adds its own
  import and export. The deploy took 77 s there: minus 9 s it is still over a minute, so still
  2 billed-equivalent minutes. Not done: it means replacing the build step (lines 84-88) with
  `docker/setup-buildx-action` and `docker/build-push-action`, for a gain smaller than the
  spread between two deploys (60 to 118 s). With the longer deploys of 25 December (227 to
  396 s), the same 9 s would have saved a minute in one run of the 10, `51794294081` (246 s).

## Base images pinned by digest

**They floated, and it showed.** The [`Dockerfile`](../Dockerfile) used the tags
`python:3.12-slim` and `ghcr.io/astral-sh/uv:0.9`. BuildKit logs the digest it resolves each
tag to, and the deploy logs show `python:3.12-slim` move between two deploys:

| Deploy runs | `python:3.12-slim` resolved to | `ghcr.io/astral-sh/uv:0.9` resolved to |
|-------------|--------------------------------|----------------------------------------|
| `38381933693` to `39010671386` (13 to 17 October, 7 runs) | `sha256:a6e34c598f2467ed0e9a8d349809fcd8b5c603269512df273a0bb1784edc11b1` | `sha256:538e0b39736e7feae937a65983e49d2ab75e1559d35041f9878b7b7e51de91e4` |
| `48762119693`, `48770399113` (11 December) | `sha256:5b5fe805d367f8f5a359ded6ab2652b7f9a206453ee6ee789c0045ba6ec15016` | `sha256:538e0b39736e7feae937a65983e49d2ab75e1559d35041f9878b7b7e51de91e4` |

(Run `38376530741`'s log is that of its third attempt, which built nothing.) So the same
commit, built in October and in December, would have started from two different Python base
images.

**Now pinned.** `Dockerfile` line 4 is
`FROM python:3.12-slim@sha256:5b5fe805…ec15016` and line 8 copies from
`ghcr.io/astral-sh/uv:0.9@sha256:538e0b39…de91e4`. These are the digests of the multi-platform
index, the same ones the last deploy, run `48770399113`, resolved, and the same ones
`docker buildx imagetools inspect python:3.12-slim` and `… ghcr.io/astral-sh/uv:0.9` returned
on 11 December 2026. The tag stays in front of the digest for the reader; Docker uses the
digest.

**What the pin risks.** A security fix in Debian or in Python 3.12 no longer reaches the image
by itself: the image stays on 11 December's base until someone moves the digest. Nothing does
it automatically yet (Dependabot's `docker` ecosystem can open those pull requests; it is not
set up on the fork).

**What still floats**, so the same commit can still build a different image:

- **The Debian packages.** `Dockerfile` line 18 runs `apt-get update && apt-get install curl
  ca-certificates` with no version, so it installs whatever Debian serves that day.
- **The runner.** `runs-on: ubuntu-latest` was Ubuntu 24.04 in run `38381933693`
  (13 October) and Ubuntu 26.04 in run `48770399113` (11 December), both green.
- **The uv of CI.** `setup-uv` is given no `version`, and installed uv 0.13.0 in run
  `38381933693` and 0.13.14 in run `48770399113`. The dependencies do not move with it:
  `uv sync --locked` installs `uv.lock`.
- **The actions** are pinned to exact version tags, `actions/checkout@v7.0.1`
  (`architecture.yml` lines 12, 22 and 46, `promote.yml` line 74), `astral-sh/setup-uv@v10.2.0`
  (`architecture.yml` lines 13 and 23) and `azure/login@v3.1.0` (`architecture.yml` line 94,
  `promote.yml` line 102), but not to commit SHAs: a tag can be moved.

### Refreshing the pinned base images

```bash
docker buildx imagetools inspect python:3.12-slim          # first "Digest:" line
docker buildx imagetools inspect ghcr.io/astral-sh/uv:0.9  # same
```

Put each digest after its tag in the `Dockerfile` (lines 4 and 8), commit, and the next push
to the default branch builds and deploys on the new base. Take the index digest (the first
`Digest:` line, media type `…image.index…`), not one platform's manifest.

**Measured after the merge.** Run `48810976786` (push of `d89e57b` to the default branch;
`test`, `architecture` and `deploy to staging` all green) built the image from the pinned
`Dockerfile`, and BuildKit resolved exactly the pinned digests. Read on 11 December 2026:

```bash
gh run view 48810976786 -R ENISSAY39/OceENS_fork --log | grep -o 'resolve [^ ]*@sha256:[0-9a-f]*' | sort -u
```

```
resolve docker.io/library/python:3.12-slim@sha256:5b5fe805d367f8f5a359ded6ab2652b7f9a206453ee6ee789c0045ba6ec15016
resolve ghcr.io/astral-sh/uv:0.9@sha256:538e0b39736e7feae937a65983e49d2ab75e1559d35041f9878b7b7e51de91e4
```
