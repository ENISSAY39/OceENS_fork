# OcéEns II

Teaching evaluation platform built for the EPF engineering school.

## Overview

**OcéEns II** lets program managers, facilitators, campus management and administrators
create and run evaluation surveys for EPF's programs, and lets students answer them.
Answers can be exported, visualised, and summarised through an LLM. The interface follows
EPF's official visual identity.

The application itself is in French: its pages, its seeded demo content and the survey
questions are written in French. The documentation is in English — see `GLOSSARY.md` for
where that boundary sits.

### Technical stack

| Component | Technology |
|-----------|------------|
| **Framework** | FastAPI (Python 3.12) |
| **Authentication** | Microsoft Entra ID (Azure AD) via OAuth2.0 / MSAL, Microsoft Graph — or a dev sign-in, see below |
| **Database** | SQLite (via SQLAlchemy + SQLModel) |
| **Templating** | Jinja2 (server-side rendering) |
| **Frontend** | HTML / CSS / JavaScript, no framework |
| **Server** | Uvicorn |
| **Logging** | Standard Python `logging`, through the Uvicorn handlers |
| **Exports** | Pandas (CSV) |
| **Verbatim summaries** | Separate daemon calling an LLM (`requests-cache`, `markdown-it-py`) |

---

## Roles

- `student`: answers the surveys they are invited to.
- `program_manager:<code>`: manages the surveys of their program(s).
- `facilitator:<code>`: runs the surveys of their program(s).
- `campus_manager:<campus>`: campus-wide scope.
- `admin`: general administration.

A user can hold several roles, each with its own scope (program codes or campuses
separated by `;`). The scope is stored inside the role string itself, after the colon.

---

## Running it from a fresh clone

The application starts with no Azure application and no LLM key: `.env.example` ships
`AUTH_MODE=dev`, which replaces Microsoft Entra ID with a local sign-in page.

### Prerequisites

- [uv](https://docs.astral.sh/uv/) — it installs Python 3.12 itself if the machine
  has no such interpreter
- A `.env` file, copied from `.env.example` (see [Configuration](#configuration))

### With Docker Compose (recommended)

```bash
cp .env.example .env
docker compose up --build
```

The application listens on <http://localhost:8000>. Without a `.env`, `docker compose`
fails with `env file .env not found`: copying `.env.example` is the first command of a
fresh clone. The image starts the application alone: for summaries to be written, set
`RUN_SUMMARIES_DAEMON=1` in the `.env` (see [Configuration](#configuration)).

The SQLite database is persisted in a directory of the host, mounted into the container:
`./database/` by default, or the directory named by `LOCAL_DATABASE_DIR`.

```env
LOCAL_DATABASE_DIR=/path/to/database
```

To stop and clean up:

```bash
docker compose down
```

> The image runs the `oceens` entry point without `--reload`, and the source code is
> copied into the image rather than mounted: a code change needs a
> `docker compose up --build`. For a reload loop, run the application directly (below).
>
> The `.env` file is never copied into the image — Compose passes it through `env_file`.

### Without Docker

1. **Clone the project**

   ```bash
   git clone <repository-url>
   cd OceENS
   ```

2. **Copy the configuration**

   ```bash
   cp .env.example .env            # Windows (PowerShell): Copy-Item .env.example .env
   ```

3. **Install the dependencies** with [uv](https://docs.astral.sh/uv/), the same command on
   every system:

   ```bash
   uv sync
   ```

   `uv sync` creates `.venv`, installs the versions pinned in `uv.lock` and the `oceens`
   package itself, and fetches the Python of `.python-version` (3.12) if the machine has
   no such interpreter. Nothing needs to be activated: `uv run` uses that environment.

4. **Start the application**:

   ```bash
   uv run oceens
   ```

   Or with reload while developing:

   ```bash
   uv run uvicorn oceens.main:app --reload
   ```

   > The working directory no longer matters: the templates, the static files and the seed
   > CSV files are installed with the package and found next to it. The exception is the
   > SQLite database, which defaults to `database/` at the repository root — set
   > `LOCAL_DATABASE_DIR` to fix it somewhere else.

5. **Open** <http://localhost:8000>.

6. **(Optional) Start the LLM summaries daemon**:

   ```bash
   uv run oceens-summaries
   ```

   This process loops, writes to the database and calls an external LLM service: start it
   only when summaries are needed. Setting `RUN_SUMMARIES_DAEMON=1` in the `.env` makes
   the application start it as a child process on startup and stop it on shutdown: see
   [Configuration](#configuration) for when to set it. In production without Docker,
   `launch.sh` starts the application and the daemon in two separate `screen` sessions.

### What the first start does

On every start, the application creates the missing tables, adds the columns missing from
already-deployed tables, and seeds what must always be present: the programs (from
`src/oceens/seed_data/Program_list.csv`), the default LLM provider, the exchange rate and
the model price list. All of this is idempotent.

**On an empty database only**, it also inserts a demo dataset: users, surveys, modules,
respondents and answers, so that every screen has something to show. Four surveys are
seeded — three open, one closed with results (`MDID5`, Troyes campus).

The dataset includes three **single-role users**, each holding exactly one scoped role.
Like the rest of the demo dataset they are seeded on an empty database only: a scoped role
is a real permission over a real program, not something to hand out to a database already
in service.

| Mail | Role |
|------|------|
| `oceens.facilitator@epf.fr` | `facilitator:MDAI5` |
| `oceens.program.manager@epf.fr` | `program_manager:MDAI5` |
| `oceens.campus.manager@epf.fr` | `campus_manager:Troyes` |

Each scope matches a seeded survey, so signing in as any of them shows a populated
dashboard. The other demo users `antoine.gademer@epf.fr` (user 1) and
`yassine.gharbi@epfedu.fr` (user 6) combine `admin` with a business role; the seeded
students hold no role at all.

> **If you deployed a build between #84 and #38**, that version seeded the three addresses
> above into a populated database too. Anyone signing in with one of them inherits the
> scope. Check the `users` and `roles` tables and delete those rows if they are there.

---

## Dev sign-in

To work on a fork without an Azure application, the **dev sign-in** lets anyone sign in as
any user, without proof of identity. It must **never** be used in production.

It is turned on by `AUTH_MODE=dev`, and shaped by `DEV_LOGIN_KEY`, `SECRET_KEY` and
`ALLOWED_DOMAINS` — all four described in [Configuration](#configuration). In `dev` mode,
the `ENTRA_*` variables are not needed.

In `dev` mode the session cookie is no longer restricted to HTTPS (`http://localhost`
works), `/login` redirects to `/dev/login`, `/auth/callback` does not exist and `/logout`
clears the session then returns to `/`. A warning is logged at startup. A red,
non-dismissable banner is shown at the top of every page that includes the shared header:
it recalls the signed-in address, offers *Changer d'utilisateur* (`/dev/login`) and says
*accès ouvert à tous* when `DEV_LOGIN_KEY` is unset.

`POST /dev/login` expects a form with `email`, `name` (optional) and `key` (when
`DEV_LOGIN_KEY` is set). The user is fetched or created exactly as on return from Entra:
an unknown mail becomes a new student. Without `name`, the displayed name is derived from
the mail (`bob.leponge@epfedu.fr` → "Bob Leponge"). A new sign-in replaces the session —
that is how you switch user.

In a browser, `GET /dev/login` lists the users of the database, grouped by role name
without its scope (a user with no role appears under `student`, a user with several roles
under each of them). Clicking one signs in as them; a free-text field accepts any other
address, with an optional name. When `DEV_LOGIN_KEY` is set, a single key field appears
and serves every sign-in on the page; the key is never stored in the session.

```bash
AUTH_MODE=dev DEV_LOGIN_KEY=my-key uv run oceens

# Sign in as the seeded admin; -c saves the session cookie
curl -i -c cookies.txt \
  -d email=antoine.gademer@epf.fr -d key=my-key \
  http://localhost:8000/dev/login

# Reuse the cookie (-b) for the following requests
curl -b cookies.txt -c cookies.txt -L http://localhost:8000/
```

> [!WARNING]
> `dev` mode does not require `SECRET_KEY`. Without it the key is random and unknown; but
> if a *known* `SECRET_KEY` is set (shared, copied from an example…), anyone who knows it
> can forge a session cookie and bypass `DEV_LOGIN_KEY`. `dev` mode accepts that, because
> it is only ever meant to run locally.

---

## Authentication with Microsoft Entra ID (OAuth 2.0)

With `AUTH_MODE` unset or `entra`, sign-in goes through **Microsoft Entra ID** using MSAL:

```
1. The user clicks "Se connecter"
   → FastAPI generates a random state (UUID, CSRF protection)
   → Redirect to the Microsoft sign-in page

2. The user authenticates with Microsoft
   → Microsoft redirects to /auth/callback with a code + state

3. The server exchanges the code for an access token
   → Fetches the user's profile through Microsoft Graph
   → Reads the roles and their scopes from the database
   → Creates the session {name, email, roles}
   → Redirects to the matching dashboard

4. On sign-out (/logout)
   → Session and cookies are cleared
   → Sign-out on the Microsoft side
   → Back to the home page
```

Authentication alone authorises no business action: every route then checks the role and
its scope (program or campus) through `require_roles()` and the associated helpers.

---

## Configuration

Copy `.env.example` to `.env` and fill it in. That file is the reference: it lists every
variable the code reads, with its default.

| Variable | Required | Meaning |
|----------|----------|---------|
| `AUTH_MODE` | no (default `entra`) | `entra` or `dev`, case- and space-insensitive. Any other value: the application logs a critical error and exits with code 1. |
| `DEV_LOGIN_KEY` | no | Key required by the dev sign-in (form field `key`), otherwise `401`. Empty: sign-in is open. Ignored, with a warning, in `entra`. |
| `ALLOWED_DOMAINS` | no | Comma-separated mail domains allowed to sign in (`403` for any other), in `dev` as in `entra`. Defaults to `epf.fr,epfedu.fr` in `dev`, to empty in `entra`. |
| `SECRET_KEY` | in `entra` | Signs the session cookies. In `dev`, optional: when missing, a random key is drawn at each start, with a warning, and sessions are lost on restart. |
| `ENTRA_CLIENT_ID` | in `entra` | Azure application ID. |
| `ENTRA_CLIENT_SECRET` | in `entra` | Azure application secret. |
| `ENTRA_TENANT_ID` | in `entra` | Azure tenant (organisation) ID. |
| `REDIRECT_URI` | no (default `https://localhost/auth/callback`) | Callback URL registered in Azure. |
| `LOCAL_DATABASE_DIR` | no (default `database/`) | Directory holding `db_oceens.db`. A relative path is resolved from the repository root. With Docker Compose, the host directory mounted into the container. |
| `LLM_API_KEY` | no | Key of the default LLM provider. Empty: the application starts, but requested summaries are marked as configuration errors. |
| `DEFAULT_PROVIDER_API_TYPE` | no (default `ollama`) | API type of the default provider, seeded when the database does not have it yet: `ollama`, `openai` or `anthropic`. |
| `DEFAULT_PROVIDER_BASE_URL` | no (default `https://locallm.mde.epf.fr/ollama`) | Base URL of the default provider's API. |
| `DEFAULT_PROVIDER_MODEL` | no (default `gemma4:26b`) | Model the default provider uses. |
| `DEFAULT_PROVIDER_KEY_ENV` | no (default `LLM_API_KEY`) | Name of the variable holding the default provider's key, not the key itself. Must start with `LLM_` or end with `_API_KEY`. |
| `RUN_SUMMARIES_DAEMON` | no | `1`/`true`/`yes`/`on` starts the summaries daemon alongside Uvicorn. Set it whenever the application is the only process that runs, as with the image or Docker Compose: otherwise requested summaries stay pending, with no error to say so. Leave it unset where something else starts `oceens-summaries`, as `launch.sh` does, or two daemons run. |
| `FORWARDED_ALLOW_IPS` | behind a proxy that ends TLS | Comma-separated addresses of the proxies whose `X-Forwarded-Proto` and `X-Forwarded-For` Uvicorn believes, or `*` for any. Defaults to `127.0.0.1`. Behind a proxy that ends TLS, set it to that proxy's address as the application sees it: otherwise the application builds its links with `http`, and the browser blocks the pages' CSS as mixed content. The Docker image sets `*`, since its proxy's address is only known at deploy time (on Azure App Service, it is not fixed); set the proxy's address instead where you know it. |

`SECRET_KEY` signs the session cookies: anyone who knows it can forge an admin session. It
is **required unless `AUTH_MODE=dev`**: when missing or empty, the application logs a
critical error and exits at startup (exit code 1). Generate one with
`python -c "import secrets; print(secrets.token_urlsafe(32))"`.

> [!CAUTION]
> Never commit the `.env` file. It is already listed in `.gitignore`, as are the `*.db`
> files (`database/db_oceens.db`, `cache_llm.db`).

---

## Pages and routes

Pages and forms are server-rendered; the `/api` routes are called by the templates, by
`fetch()` or by a form post.

### Pages

| Route | Description |
|-------|-------------|
| `GET /` | Home page, authentication hub. |
| `GET /login`, `GET /auth/callback`, `GET /logout` | Microsoft Entra ID flow. In `dev` mode, `/login` redirects to `/dev/login` and `/auth/callback` does not exist. |
| `GET`/`POST /dev/login` | Dev sign-in: user list in `GET`, sign-in in `POST` (only with `AUTH_MODE=dev`). |
| `GET /dashboard/student` | Student dashboard. |
| `GET /dashboard/program-manager` | Program manager dashboard. |
| `GET /dashboard/facilitator` | Facilitator dashboard. |
| `GET /dashboard/campus-manager` | Campus management dashboard. |
| `GET /dashboard/teachers/analytics` | Satisfaction score per teacher, filterable by year / semester / program / teacher. Open to `campus_manager` and `program_manager`, each within their own scope. |
| `GET /dashboard/admin` | Administrator dashboard. |
| `GET /dashboard/survey-create` | Survey creation / setup. |

### Surveys

| Route | Description |
|-------|-------------|
| `POST /api/surveys` | Creates a survey. |
| `GET /api/surveys/{survey_id}` | The questionnaire itself. |
| `POST /api/surveys/{survey_id}` | Submits the answers. |
| `POST /api/surveys/{survey_id}/status` | Changes the status of a survey. |
| `DELETE`/`POST /api/surveys/{survey_id}/delete` | Deletes a survey. |
| `GET`/`POST`/`DELETE /api/surveys/{survey_id}/students` | Students invited to a survey. |
| `GET /api/surveys/{survey_id}/export` | CSV export of the answers. |
| `GET /api/surveys/{survey_id}/visualisation` | Visualisation of the answers. Accepts `?teacher=<name>` to open already filtered on a teacher. |
| `POST /api/surveys/{survey_id}/generate-summaries` | Requests the LLM summaries. |
| `POST /api/surveys/{survey_id}/destroy-summaries` | Deletes the generated summaries. |
| `GET /api/surveys/{survey_id}/cost` | Summary cost of that survey. |

### Administration

| Route | Description |
|-------|-------------|
| `POST /api/users` | Creates a user from a mail address (admin). |
| `PUT /api/users/{user_id}/role` | Changes the role of a user. |
| `GET /backend/prompts`, `/backend/prompts/new`, `/backend/prompts/{id}/edit` | LLM prompt screens (admin only). |
| `POST /api/prompts`, `PUT`/`DELETE /api/prompts/{id}` | Prompt CRUD. Editing and deleting are refused while the prompt is referenced in `summaries`. |
| `GET /backend/templates` | Survey templates. |
| `POST /api/templates`, `PUT`/`DELETE /api/templates/{id}`, `POST /api/templates/{id}/toggle-active`, `POST /api/templates/{id}/duplicate` | Survey template administration. |
| `POST`/`PUT`/`DELETE /api/sections`, `/api/sections/{id}` | Section administration. |
| `POST`/`PUT`/`DELETE /api/questions`, `/api/questions/{id}` | Question administration. |
| `GET /backend/providers` and `/new`, `/{id}/edit`, `/{id}/test`; `POST /backend/providers/create`, `/{id}/update`, `/{id}/delete` | LLM providers (admin). |
| `GET /backend/llm/prices`; `POST /backend/llm/settings/rate`, `/backend/llm/prices/save`, `/backend/llm/prices/{id}/delete` | Price list and exchange rate. |
| `GET /backend/llm/costs` | Global summary cost. |

Any `404` other than on `/` is redirected to `/` by an HTTP middleware, which then routes
to the right dashboard.

---

## LLM providers (verbatim summaries)

Verbatim summaries are generated by an LLM. The provider is **configurable from the
interface** (`/backend/providers`, admin only), without touching the code. The default
provider, **Ollama EPF**, is created automatically on the first start. It points to the
school's LLM (`https://locallm.mde.epf.fr/ollama`) unless the `DEFAULT_PROVIDER_*`
settings describe another one (see [Configuration](#configuration)). Changing them later
does not touch the existing row: edit it in `/backend/providers`. At every start, a default
provider whose API type or key variable name a call would refuse is logged as a warning.

### Supported API types

| `api_type` | Covers |
|------------|--------|
| `ollama`    | Ollama servers (local, EPF, third-party) |
| `openai`    | OpenAI **and any OpenAI-compatible endpoint**: vLLM, Groq, Mistral, LM Studio… |
| `anthropic` | Claude API (Anthropic) |

### Security principle: no key in the database

The SQLite database is not encrypted and ends up in backups. **No API key is stored in
it.** The `llm_providers` table only holds the *name* of the environment variable
(`api_key_env`, e.g. `OPENAI_API_KEY`); the value stays in the `.env` and is resolved only
at call time. That name is validated against an allow-list (`LLM_*` or `*_API_KEY`) so it
cannot point at a system secret (`SECRET_KEY`, `ENTRA_CLIENT_SECRET`…).

### Adding a provider

1. **Add the key to the `.env`** with a conforming name (`LLM_*` or `*_API_KEY`):

   ```env
   OPENAI_API_KEY=sk-...
   ```

2. **Restart the summaries daemon** (the `.env` is read at startup only):

   ```bash
   uv run oceens-summaries
   ```

3. **Create the provider** in `/backend/providers` → *+ Nouveau fournisseur*: name, API
   type, base URL, environment variable name (`OPENAI_API_KEY`) and a default model. The
   **key present / absent** indicator confirms the variable is loaded. The **Tester**
   button checks that the URL and the key answer, then sends a one-token generation to
   confirm the account can actually generate (see below).

4. **Attach a prompt** to the provider: in `/backend/prompts`, a `<select>` picks the
   provider of a prompt. A prompt without a provider (`provider_id` NULL) falls back to
   Ollama EPF.

> [!NOTE]
> A provider referenced by at least one prompt cannot be deleted (it would break the
> configuration of those prompts).

### Exhausted credit and other provider errors

Every provider reports its failures in its own format: an exhausted credit is a
`429 insufficient_quota` at OpenAI, but a `400 "Your credit balance is too low"` at
Anthropic. `oceens.services.llm_client` normalises those answers into categories (`quota`,
`rate_limit`, `auth`, `model`, `server`) and derives a readable message from them:

> ⚠️ Crédit ou quota épuisé chez le fournisseur : la clé est valide mais le compte ne peut
> plus générer. Rechargez le compte ou choisissez un autre fournisseur. (fournisseur
> OpenAI, modèle gpt-4o-mini, HTTP 429)

That message is written to `Summary.metadata_text` in place of the raw JSON — so it is
visible straight from the interface when a summary fails. The provider's raw answer stays
in the daemon logs for diagnosis.

> [!IMPORTANT]
> The **Tester** button does not merely list the models: at OpenAI as at Anthropic,
> `GET /v1/models` still answers perfectly with a zero balance. A one-token generation
> ping (negligible cost) is therefore sent afterwards — it is the only way to spot an
> exhausted credit **before** launching a summary campaign.

---

## Cost of the summaries

The cost of each summary is **measured, not estimated**. At generation time the daemon
records the token counters returned by the provider (`Summary.input_tokens`,
`output_tokens`, `model_used`): that is the only chance to capture them, no API lets you
ask for them afterwards. The amount is then obtained by crossing those counters with the
price list.

### Price list — `/backend/llm/prices`

Prices live in the database (table `llm_model_prices`) **in euros**, and are editable from
the administration: no release is needed to follow a price revision, nor to cover a
locally added provider.

Two components add up:

- a **flat cost per generation** (`flat_cost_min`, `flat_cost_max`), for a model whose cost
  is not per token;
- a **price per million tokens**, in and out.

Pre-filled at startup (`seed_model_prices`, idempotent — a price corrected by hand is
never rewritten):

| Model | Flat cost per generation | In €/M | Out €/M |
| --- | --- | ---: | ---: |
| `gemma4:26b` (Ollama EPF, self-hosted) | 0.02 – 0.05 € | 0.00 | 0.00 |
| `claude-opus-5` | — | 4.60 | 23.00 |
| `claude-sonnet-5` | — | 2.76 | 13.80 |
| `claude-haiku-4-5` | — | 0.92 | 4.60 |

The school's LLM is not free: self-hosted does not mean costless. GPU, electricity and
hardware amortisation come to 2–5 cents per summary, all included — hence a flat range
rather than a per-token price.

Anthropic publishes in dollars per million tokens; those prices are converted once, at the
`usd_to_eur` rate stored in `settings` (0.92 by default, editable in the administration
alongside the price list). The rate only applies at entry: changing it later does not
rewrite existing prices, so a price already applied to past summaries never changes
retroactively.

Other providers' prices (OpenAI, Mistral, Groq…) are **left to be entered**: they are not
guessed. A provider-specific price wins over a generic price for the same model name.

### Where to look

| Where | What |
| --- | --- |
| `/backend/llm/costs` | Global cost, broken down by survey and by model (admin) |
| The 💰 button on a survey row | Summary cost of that survey |

### What is not priced

A summary cannot be priced when its counters are missing (generated before this feature,
or a provider that does not expose them) or when its model has no recorded price. It is
then **counted separately**, never estimated nor flattened to zero: an invented amount
would be more harmful than a missing one, since it would be displayed with the authority
of a real amount. The screens state explicitly when a total is partial.

Not to be confused with a **zero** cost: a self-hosted model has a real, small flat cost
per generation, which is not the same information as "unknown".

> [!IMPORTANT]
> Tracking starts when the feature goes live: summaries generated before it have no
> counters in the database and cannot be priced retroactively.

---

## Logging

Application logs use the standard Python `logging` module and the `uvicorn` logger, so
that messages from the application, from `auth.py` and from `seed.py` inherit the format,
the colours and the handlers the server already configured.

| Level | Used for |
|-------|----------|
| `DEBUG` | Detailed information useful while developing and seeding. |
| `INFO` | Startup, shutdown and normal application operations. |
| `WARNING` | An expected resource is missing, or a non-blocking situation. |
| `ERROR` / `EXCEPTION` | An operation failed; `logger.exception()` keeps the traceback. |
| `CRITICAL` | Missing mandatory configuration, preventing startup. |

Example:

```python
import logging

logger = logging.getLogger("uvicorn")

logger.info("Opération terminée")

try:
    operation_risquee()
except Exception:
    logger.exception("Échec de l'opération")
```

New diagnostics should use the appropriate logger rather than `print()`. The application
level is currently set to `DEBUG` in `oceens.core.dependencies`. Application logs go through
the Uvicorn handler, usually written to `stderr`; with separate redirection, use for
instance `2> error.log` to collect them.

---

## Production signals (PostHog) (C3)

What the running application reports about itself to a PostHog project: its **errors**, the
**identity** of whoever they reached, and its **logs**. One module does it,
[`src/oceens/core/production_signals.py`](src/oceens/core/production_signals.py), and it is
**off unless the three settings are set**: with none set the service runs exactly as before.

| Part | Where |
|------|-------|
| The three settings, all or none | `read_settings()`, lines 59-72: `POSTHOG_PROJECT_TOKEN`, `POSTHOG_HOST`, `POSTHOG_ENVIRONMENT`. Some but not all: `ValueError: <NAME> missing`, and the service refuses to start. Documented in [`.env.example`](.env.example) lines 77-88. |
| A context for what is sent | `context(identity, **tags)`, lines 153-170: an exception leaving it is sent with `identity` as the user and `tags` as properties, then raised unchanged. It does nothing when the signals are off. |
| An exception the code catches | `report_caught_exception(exception)`, lines 173-180. A caught exception never leaves its context, so each `except` that answers for itself calls this before answering, and the answer does not change. 35 call sites. |
| The web server, one identity per request | [`main.py`](src/oceens/main.py) lines 182-189: a middleware opens a context per request with the signed-in user's email (`identity=user and user.get("email")`). `start()` and `stop()` are at lines 140 and 165. |
| The logs sent, one line per request | `start()` puts the log handler on the root logger and on each named logger that does not propagate to it (lines 119-127). The web server names `uvicorn`, `uvicorn.error` and `uvicorn.access` ([`main.py`](src/oceens/main.py) lines 136-142). `uvicorn.access` writes one line per request (method, path, status, no user); the client address is replaced by `-` before it is sent (`_without_client_address()`, lines 44-56), so the requests of each route can be counted beside its errors: the C3 review's rate, worked out in the [Error Ledger](docs/error-ledger.md#ranking-query). Logs are free up to 10 GB a month ([posthog.com/pricing](https://posthog.com/pricing), read on 24 December 2026). |
| The summaries daemon | [`summaries_generator_daemon.py`](src/oceens/summaries_generator_daemon.py): `start("oceens-summaries")` at line 323, `distinct_id` `oceens-summaries` at line 335 (its errors are counted in surveys, not users), and a `survey_id` tag around each summary at line 362. |
| Tests | [`tests/test_production_signals.py`](tests/test_production_signals.py), against a local stub of PostHog's ingestion host: nothing starts when unset, a partial setting refuses to start, a route that raises answers the same 500 off or on, a caught exception is sent with the user's email and the same answer, the daemon's provider failures are sent as `oceens-summaries` with their `survey_id`, a request line of `uvicorn.access` reaches PostHog Logs with `deployment.environment` and without the client address, which the other handlers still get. |

It reached the fork in two pull requests, both merged:

- [PR #15](https://github.com/ENISSAY39/OceENS_fork/pull/15), 16 October 2026: the module,
  the web server's and the daemon's wiring, and the deploy writing each environment's
  settings. Its commits include `2fdb3c7` (the daemon's provider failures and the unreadable
  exchange rate) and `66c0bb9` (the unexpected failures the daemon's safety net catches).
- [PR #16](https://github.com/ENISSAY39/OceENS_fork/pull/16), 17 October 2026: the 20 caught
  exceptions still left (provider test, survey, template, student, user and summary routes, the
  survey-deletion helper), in commits `a701c70`, `f5164dd` and `c4d22f6`.

Each deploy writes `POSTHOG_HOST=https://eu.i.posthog.com` and `POSTHOG_ENVIRONMENT` (`staging`
or `production`) to its app
([`action.yml`](.github/actions/deploy-to-app-service/action.yml) lines 88-89), and the
token from the Environment's `POSTHOG_PROJECT_TOKEN` secret (see
[How the fork is deployed](#how-the-fork-is-deployed)). A deploy stops before building if that
secret is missing.

**Read on production since 24 December 2026.** One action of mine, read in PostHog both as a
log line and as an error, then the ranking of production's errors, read on 25 December;
nothing else from production is claimed here.

- **Production runs the wiring since 24 December 2026, 18:56 UTC.** Until then it ran
  `7291905`, from the first Promotion (run `38384524251`, 13 October 2026), three days before
  PR #15 was merged: "no error in PostHog" meant "not wired" there. The second Promotion, run
  [`51647503634`](https://github.com/ENISSAY39/OceENS_fork/actions/runs/51647503634),
  deployed `e42183f` ([Promotion to production](#promotion-to-production)), and production
  has answered `x-oceens-revision: e42183f…` since. Its settings hold
  `POSTHOG_ENVIRONMENT` and `POSTHOG_PROJECT_TOKEN` (names read with `az webapp config
  appsettings list`, values not printed).
- **Production reports to PostHog with `environment` `production`.** "Tester" on the provider
  row "Ollama EPF", clicked on production at 18:59:15 and 19:00:02 UTC, wrote two lines read in
  PostHog Logs, project Oceens-Fork, filters `severity_level = warn` and
  `deployment.environment = production`, service `oceens`
  ([screenshot](docs/evidence/c3a-production-logs-test-fournisseur.png), token hidden):

  ```text
  2026-12-24 19:00:02.826  Test fournisseur Ollama EPF : HTTP 503 : 503 Server Error: Service Unavailable for url: https://epf-mde-course-gateway.azurewebsites.net/oceens/<token>/v1/models
  2026-12-24 18:59:15.288  Test fournisseur Ollama EPF : HTTP 503 : 503 Server Error: Service Unavailable for url: https://epf-mde-course-gateway.azurewebsites.net/oceens/<token>/v1/models
  ```

  The times are UTC: they match the container log's `18:59:15.2900333Z` and
  `19:00:02.8271016Z` to 2 ms. The code that wrote them is the `logger.warning("Test
  fournisseur %s : HTTP %s : %s", ...)` of
  [`providers.py`](src/oceens/routers/llm/providers.py) line 447 (logger `uvicorn`), in the
  route's `except HTTPError`. The same click's exception, sent by `report_caught_exception`
  at line 442, is issue `HTTPError` (id `01a2a96c-086a-77b3-a146-be38cc7068fe`) in Error
  tracking: 2 occurrences, 1 user, `environment` `production`, tagged Handled
  ([stack](docs/evidence/c3a-production-httperror-stacktrace.png),
  [properties](docs/evidence/c3a-production-httperror-properties.png)). The 503 came from the
  instructor's gateway, which was down, not from the fork (Error Ledger,
  [Production error read](docs/error-ledger.md#production-error-read-23)).
- **Production's errors are ranked by a saved query** (#24),
  [Production errors by issue, with users reached](https://eu.posthog.com/project/308882/insights/qyhnql1i),
  on the dashboard [Fork Production](https://eu.posthog.com/project/308882/dashboard/1247041). Read on
  25 December 2026, about 13:16 UTC: one row, the same `HTTPError`, 8 exceptions, 1 user reached
  ([Rows read](docs/error-ledger.md#rows-read-on-25-december-2026)).
- **Staging has received the wiring**, with every deploy of the default branch since PR #15
  (for example runs `38960317440` and `39010671386`). Exceptions provoked on staging on
  24 December 2026 were read in PostHog Error tracking, project Oceens-Fork: `StaleDataError`
  (issue `01a2a913-ac4e-71a3-b6e7-9965abc7dd19`) and `ConnectTimeout` (issue
  `01a2a8b0-208b-7341-8f3b-2f928dfd65df`), both tagged `environment` `staging`, with
  screenshots, in the Error Ledger's
  [Fix proved after deploy](docs/error-ledger.md#fix-proved-after-deploy).

What was read from the code and the pull requests, and what is left to do with it, is in
[docs/error-ledger.md](docs/error-ledger.md): the ranking and its rows, two defects left for later,
a fix still to be proved after a deploy, and the
[signals that were missing or misled](docs/error-ledger.md#signals-that-were-missing-or-misled).

---

## Project structure

Everything that Python imports lives under `src/oceens/`, a single installable package.
The repository root keeps only what is not code: configuration, documentation and the
container files.

```
OceENS/
├── pyproject.toml                # Package metadata, dependencies and entry points
├── uv.lock                       # Exact resolved versions (committed)
├── .python-version               # Python 3.12, picked up by uv
├── launch.sh                     # Launch script (production, without Docker)
├── Dockerfile                    # Application image
├── docker-compose.yaml           # Service, port, env_file and volumes
├── .dockerignore                 # Files excluded from the Docker build
├── .env.example                  # Reference configuration, to copy to .env
├── .env                          # Environment variables (⚠️ never committed)
├── .gitignore                    # Files and directories ignored by Git
├── Template_2025.md              # Reference wording of the survey template
├── GLOSSARY.md                   # Domain glossary and language boundary
├── AGENTS.md, CLAUDE.md          # Conventions for coding agents
├── tach.toml                     # The package boundary rule, checked by `tach check`
│
├── .github/
│   ├── workflows/                #   architecture.yml (checks, deploy to staging), promote.yml
│   └── actions/deploy-to-app-service/  # The deploy steps both workflows share
│
├── scripts/
│   └── check_cycles.py           #   Rejects import cycles between packages
│
├── docs/
│   ├── smoke-test.md             #   Manual checks beyond CI's `architecture` and `test` jobs: fresh clone, Docker, exit codes, LLM key
│   ├── c1-non-functional.md      #   The summaries-delay requirement and its evidence (C1)
│   ├── error-ledger.md           #   Error Ledger skeleton: ranking, left for later (C3)
│   ├── c2-cost-of-a-push.md      #   What one push costs in CI, and what was cut (C2.g)
│   ├── adr/                      #   Architecture decision records
│   └── agents/                   #   Issue tracker, triage labels, domain docs
│
├── database/                     # Database directory (ignored by Git)
│   └── db_oceens.db
│
├── .venv/                        # Environment created by uv sync (not committed)
│
└── src/oceens/                   # The package — everything below is importable
    ├── README.md                 # The package boundary convention, next to the code
    ├── main.py                   # FastAPI factory, middlewares and router assembly
    ├── sondage_loader.py         # Loads a full survey for the export
    ├── survey_loader_from_xlsx.py     # Imports surveys from an Excel file
    ├── summaries_generator_daemon.py  # Asynchronous LLM summary processing (separate process)
    │
    ├── core/                     # Low-level access and security
    │   ├── auth.py                #     Microsoft Entra ID flow and dev sign-in
    │   ├── database.py            #     SQLite engine, schema migration, SessionDep
    │   ├── security.py            #     Roles, scopes, access control
    │   ├── dependencies.py        #     Shared Jinja templates and logger
    │   ├── settings_store.py      #     Application settings (exchange rate)
    │   └── seed.py                #     Initial data and program synchronisation
    │
    ├── models/                    # SQLModel schema, one file per table
    │   ├── __init__.py            #     Re-exports every class (see its docstring)
    │   └── User.py, Survey.py, ...
    │
    ├── routers/                   # Routes split by business domain
    │   ├── pages.py               #     Home page and dashboards per role
    │   ├── surveys.py             #     Surveys: CRUD, status, export, visualisation
    │   ├── students.py            #     Students invited to a survey
    │   ├── users.py               #     User creation and roles
    │   ├── summaries.py           #     LLM summary triggering
    │   ├── prompts.py             #     Prompt administration
    │   ├── survey_templates.py    #     Survey template administration
    │   ├── sections_questions.py  #     Section and question administration
    │   └── llm/                   #     LLM administration (URLs unchanged)
    │       ├── _access.py         #       Shared access control of the LLM screens
    │       ├── providers.py       #       LLM providers (CRUD + connection test)
    │       ├── prices.py          #       Per-model price list
    │       └── costs.py           #       Global cost and per-survey cost
    │
    ├── services/                  # Business logic
    │   ├── helpers.py             #     Navigation, statistics, filters, sorting
    │   ├── visualisation_data.py  #     Aggregations and visualisation context
    │   ├── llm_client.py          #     Multi-provider LLM client (ollama/openai/anthropic)
    │   ├── llm_costs.py           #     Summary cost (measured tokens × price list)
    │   └── export_csv.py          #     CSV export of the answers
    │
    ├── seed_data/                 # Seed data read at startup (was import/)
    │   ├── Program_list.csv       #     Programs, synchronised on every start
    │   └── seed_answers*.csv      #     Demo answers of the seeded surveys
    │
    ├── llm_utils/                 # LLM tooling outside the application (was llm-utils/)
    │   └── README.md              #     (cost tracking moved into the app, see above)
    │
    ├── templates/                 # HTML templates (Jinja2)
    │   ├── index.html                  # Home / sign-in page
    │   ├── dev_login.html              # Dev sign-in page
    │   ├── dashboard/
    │   │   ├── admin.html
    │   │   ├── student.html
    │   │   ├── program_manager.html
    │   │   ├── facilitator.html
    │   │   ├── campus_manager.html
    │   │   ├── teachers-analytics.html # Teacher satisfaction
    │   │   ├── survey.html             # Answering a survey
    │   │   ├── survey_create.html      # Survey creation
    │   │   └── visualisation.html      # Answer visualisation
    │   ├── backend/                    # Administration pages (admin only)
    │   │   ├── prompts.html            # LLM prompt list
    │   │   ├── prompt_form.html        # Shared create/edit form
    │   │   ├── templates.html          # Survey templates
    │   │   └── llm/                    # LLM screens (providers, prices, costs)
    │   │       ├── providers.html
    │   │       ├── provider_form.html
    │   │       ├── prices.html         # Editable price list
    │   │       └── costs.html          # Global and per-survey cost
    │   └── template_parts/             # Fragments shared between dashboards
    │       ├── part_site_header.html
    │       ├── part_dashboard_navigation.html
    │       ├── part_theme_switcher.html
    │       └── ...
    │
    └── static/
        ├── css/                   # admin.css, student.css, program_manager.css, survey.css,
        │                          # survey_create.css, visualisation.css, prompt_form.css,
        │                          # llm_backend.css, theme.css, site_header.css,
        │                          # dashboard_navigation.css, responsive.css
        ├── js/
        │   └── survey.js
        └── img/
```

---

## Notable features

### Teacher analytics

`/dashboard/teachers/analytics` (`campus_manager`, `program_manager`) aggregates the
satisfaction score per `(teacher, survey)` from the `QCU_Satisfaction` answers that carry
an `Answer.teacher` (ME sections). The teacher list is sorted with `teacher_sort_key()`,
case- and accent-insensitive, and stays filterable by school year, semester, program and
teacher.

### Teacher filter in the visualisation

A client-side selector filters the visualisation without reloading: only the modules of
the chosen teacher stay visible, the Campus and Formation sections being hidden. The page
reads `?teacher=<name>` on load to pre-filter itself; links from the analytics screen pass
that parameter, so clicking a teacher's score opens their view directly.

### Surveys imported from Excel

Surveys loaded by `oceens.survey_loader_from_xlsx` have no `QCU_Attendance` question:
`oceens.services.visualisation_data` then uses `satisfaction_responses_count` as a fallback
denominator for the teacher score. Teacher names are normalised with `.title()` both at
import and at aggregation, merging case variants (`"GADEMER Antoine"` and
`"Gademer Antoine"` = a single entry). Questions are sorted by `question_id` in the
template, which puts the charts before the verbatims whatever the insertion order.

### Campus management scope

The `campus_manager` dashboard only shows closed surveys with at least one respondent. The
questionnaire link and the QR code are hidden there (`can_view_survey_link=False`): this
role reads results without distributing surveys. The `{% if can_view_survey_link |
default(true) %}` guard leaves the other dashboards unchanged.

### Orphan student cleanup

When a survey is deleted, students no longer attached to **any other** survey are deleted
too, to avoid accumulating unused accounts (`oceens.services.helpers`,
`_delete_orphan_students`). A safeguard protects users holding a privileged role (`admin`,
`program_manager`, `facilitator`, `campus_manager`): a teacher or a manager who answered a
survey is never erased.

### Adding a user by mail

The *Utilisateurs* tab of the administrator dashboard offers a **+ Ajouter un utilisateur**
button: a mail is enough to create the account, with the `student` role by default
(`POST /api/users`, admin only). The mail is validated (format + allowed domain) and
duplicates are refused.

---

## Non-functional requirements (C1)

The requirement defended for this fork is **how soon a closed survey's summaries are ready**,
from the click on "generate": within **1 h 30**, even in the worst case, and longer only with
an estimated time shown instead of a bare "12/45". The evidence, criterion by criterion
(C1.a to C1.e), with the file and line of each claim, is in
**[docs/c1-non-functional.md](docs/c1-non-functional.md)**.

| | |
|---|---|
| The numbers | 85 jobs × 22 s ≈ 31 min typical, 85 × 120 s ≈ 2 h 50 worst case on the survey measured: the worst case is beyond the requirement. Assumptions A to D and their checks: [`design-document-v1.md`](issue-107-measurements/design-document-v1.md). |
| The seam | `oceens.summary_progress`, [`progress()`](src/oceens/summary_progress/__init__.py), with the duration of a job in one place ([`SECONDS_PER_JOB = 22`](src/oceens/summary_progress/_progress.py)). The Spec: [`spec-summary-progress.md`](issue-107-measurements/spec-summary-progress.md). |
| The test | [`tests/test_summary_progress.py`](tests/test_summary_progress.py), written before the module (commits `9e63360`, red, then `6d3d366`, green; [PR #11](https://github.com/ENISSAY39/OceENS_fork/pull/11)). |

> **Where the estimate stops holding.** One summaries daemon, a mean job at or below 24.2 s,
> and until what N requirement D holds without an estimate: see
> [ADR 0002](docs/adr/0002-summaries-queue-gives-the-estimate-at-22-s-per-job.md). On staging,
> on 25 December 2026, with a free model set by hand, the mean was 99.8 s: the estimate was
> 4.54 times too short. Production's model is not measured.

---

## Deployment checklist

- [ ] `.env` created with the real Azure credentials and a dedicated `SECRET_KEY`
      (required unless `AUTH_MODE=dev`, otherwise the application refuses to start)
- [ ] `AUTH_MODE` unset or `entra`
- [ ] Valid SSL certificate (Let's Encrypt or equivalent)
- [ ] Behind a proxy that ends TLS: `FORWARDED_ALLOW_IPS` set to that proxy (the Docker
      image sets `*`), so that pages link their CSS over HTTPS
- [ ] `https_only=True` in the SessionMiddleware (automatic unless `AUTH_MODE=dev`)
- [ ] Database present (`database/db_oceens.db`) or its directory mounted
- [ ] Environment variables kept secret, including `LLM_API_KEY`
- [ ] **Docker Compose**: `.env` loaded through `env_file`, never copied into the image;
      `LOCAL_DATABASE_DIR` pointing at the right directory
- [ ] `oceens-summaries` started if LLM summaries are used (see `RUN_SUMMARIES_DAEMON`)

---

## How the fork is deployed

`.github/workflows/architecture.yml` deploys the fork's default branch to **staging**, an
Azure App Service app. `.github/workflows/promote.yml`, the [Promotion](#promotion-to-production),
then deploys staging's image to **production**, a second app.

- **When.** On a push to the default branch, once both checks of that run, `architecture`
  and `test`, have passed. A pull request, a push to another branch or a red run deploys
  nothing.
- **What.** The `deploy to staging` job builds one image from the pushed commit, tags it
  with that commit and pushes it to GHCR (`ghcr.io/enissay39/oceens_fork:<commit>`). A
  commit whose image already exists is not built again: re-running the job deploys the
  same image. The package must be public, since the app pulls it without credentials.
- **How.** The job logs in to Azure through OpenID Connect, writes staging's settings to
  the app, sets the app to the new image, then requests `/dev/login` until it answers
  `200` with an `X-Oceens-Revision` header equal to the deployed commit (the previous
  container answers `200` too, with the previous commit). If it has not after 700 s, the job
  fails ([`action.yml`](.github/actions/deploy-to-app-service/action.yml) lines 122-148).

The image starts one process, `oceens`. `launch.sh` started two, the website and
`oceens-summaries`, so the deploy sets `RUN_SUMMARIES_DAEMON=1` and the website starts the
summaries daemon itself.

Each app's settings live in the GitHub Environment of its name, `staging` or `production`,
never in a committed file, and none takes its value from `.env.example`:

| In the Environment | Kind | Used for |
|--------------------|------|----------|
| `AZURE_CLIENT_ID`, `AZURE_TENANT_ID`, `AZURE_SUBSCRIPTION_ID` | variables | The Azure login |
| `AZURE_RESOURCE_GROUP`, `AZURE_WEBAPP_NAME` | variables | The app to deploy to |
| `SECRET_KEY` | secret | Signs the session cookies |
| `DEV_LOGIN_KEY` | secret | Key asked by the dev sign-in |
| `MISTRAL_API_KEY` | secret | Key of the default LLM provider |
| `POSTHOG_PROJECT_TOKEN` | secret | Token of the PostHog project the app reports to ([production signals](#production-signals-posthog-c3)) |
| `DEFAULT_PROVIDER_BASE_URL` | secret, **`production` only** | Base URL of the default LLM provider on production: the URL the instructor gave (Lab 3, step 6), ending in `/oceens/<token>/v1`. A secret because the URL carries a token |

A job stops before it builds or deploys if one of them is missing. Every deploy also writes
`AUTH_MODE=dev`: both apps hold generated data and no real users, so they sign in through the
[dev sign-in](#dev-sign-in), each guarded by its own `DEV_LOGIN_KEY`. That is the one exception
to the `AUTH_MODE` line of the [deployment checklist](#deployment-checklist). The default
LLM provider is seeded under its usual name, "Ollama EPF", with
`DEFAULT_PROVIDER_API_TYPE=openai`, `DEFAULT_PROVIDER_MODEL=ministral-14b-latest` and
`DEFAULT_PROVIDER_KEY_ENV=MISTRAL_API_KEY` in both environments. Its base URL is the one
setting that differs, passed to the deploy action as `default-provider-base-url`:

- **Staging** calls Mistral directly, `https://api.mistral.ai/v1`, written in
  `architecture.yml`. It never receives the instructor's URL.
- **Production** calls the URL the instructor gave, read from the `production` Environment's
  `DEFAULT_PROVIDER_BASE_URL` secret by `promote.yml`. That URL relays the same
  `MISTRAL_API_KEY` and never stores it. The Promotion stops before deploying if the secret
  is missing, and the action refuses an empty URL.

[`tests/test_production_provider_url.py`](tests/test_production_provider_url.py) reads the
three files and checks both sides, and that the action writes no URL of its own.

To set the secret (the value is the URL from the instructor's Teams message; `gh` asks for
it, so it never lands in the shell history):

```bash
gh secret set DEFAULT_PROVIDER_BASE_URL --env production --repo ENISSAY39/OceENS_fork
```

The next Promotion writes it to production's app; then test the "Ollama EPF" row in
`/backend/providers` on production.

**Written by run [`51647503634`](https://github.com/ENISSAY39/OceENS_fork/actions/runs/51647503634)**
(24 December 2026). That run started from `248dd61` (PR #54), so its workflow and deploy
action are PR #54's, while the image it deployed is `e42183f`'s; the two commits differ in no
file under `src/`. Its log shows `DEFAULT_PROVIDER_BASE_URL: ***` in the Environment check
(masked: it came from the secret), `default-provider-base-url: ***` passed to the action, and
the action's empty-URL guard passed. Production's app now holds
`DEFAULT_PROVIDER_BASE_URL=https://epf-mde-course-gateway.azurewebsites.net/oceens/<token>/v1`
(read with `az webapp config appsettings list`, token not printed).

**The test on production: HTTP 503, from the gateway. Open.** "Tester" on "Ollama EPF"
answered "Le fournisseur a répondu HTTP 503 (voir les logs serveur)." twice. Production's
container log (`/appsvctmp/volatile/logs/runtime/container.log`, read through Kudu; token
replaced):

```text
2026-12-24T18:59:15.2900333Z WARNING:  Test fournisseur Ollama EPF : HTTP 503 : 503 Server Error: Service Unavailable for url: https://epf-mde-course-gateway.azurewebsites.net/oceens/<token>/v1/models
2026-12-24T19:00:02.8271016Z WARNING:  Test fournisseur Ollama EPF : HTTP 503 : 503 Server Error: Service Unavailable for url: https://epf-mde-course-gateway.azurewebsites.net/oceens/<token>/v1/models
```

The 503 is the answer to the test's first step, `GET <base>/models`
([`llm_client.py`](src/oceens/services/llm_client.py) lines 432-444), before any model name
is sent or any generation is tried. Read from a laptop at 19:04 and 19:06 UTC, the gateway
answered `503` to `GET <base>/models` with and without the `Authorization` header (the same
2686-byte page), and to `GET /` on its root: App Service's own "503 Service Unavailable … The
server is unable to handle your request right now" page, not a JSON error relayed from
Mistral. So the gateway app was unavailable; the app named its status right. Its root still
showed that page at 19:25:20 UTC, by the page's own clock
([screenshot](docs/evidence/c3a-production-gateway-503.png)). Both clicks also reached
PostHog, as two Warn lines in Logs and one `HTTPError` issue in Error tracking, both
`production` ([Production signals](#production-signals-posthog-c3)). Seven more tests on
25 December 2026, 10:11 to 13:08 UTC, got the same 503 (production's container log), and the
gateway's root still answered 503 at 13:32:28 UTC. **TODO:** test the row again once the
gateway answers. When it does, the generation ping relays the same
`MISTRAL_API_KEY`, which Mistral answered with HTTP 402 "You need a subscription to access
this API" on staging the same day (see the
[Error Ledger](docs/error-ledger.md#2-serveur-injoignable-for-a-provider-that-had-answered-misleading)).

### Promotion to production

Production is deployed only by the `promote` workflow, which is started by hand
(`gh workflow run promote.yml`) and builds nothing.

- **Which image.** `find staging's last green deploy` reads the `architecture` workflow's
  push runs on the default branch, newest first, and takes the commit of the first run
  whose `deploy to staging` job passed. It logs every run it skips, and the run and commit
  it takes.
- **Why the runs, not the app.** A deploy sets the app's image before it waits for an
  answer, so after a failed deploy staging is still set to the image that never answered.
  Reading the runs skips that commit and promotes the one before it.
- **How.** `promote to production` deploys that image tag through
  `.github/actions/deploy-to-app-service`, the steps `deploy to staging` runs, with the
  `production` Environment's app and secrets.
- **Where.** [`production.json`](production.json), at the root of the default branch, names
  production's address and nothing else, as Lab 3 step 6 asks:
  `https://oceens-frok-yassine-production.azurewebsites.net` (the app's name has the typo
  `frok`).

If no push run has a `deploy to staging` that passed, the Promotion fails and production
keeps its image.

**The Promotions so far** (both started by hand by the owner; times UTC):

| Run | Date | Promoted | What its log shows |
|-----|------|----------|--------------------|
| [`38384524251`](https://github.com/ENISSAY39/OceENS_fork/actions/runs/38384524251) | 13 October 2026 | `7291905` | The newest run was green and taken at once (no "skipped" line); the wait ended on the first `200`, 77 s after the image was set, before the app named its commit. |
| [`51647503634`](https://github.com/ENISSAY39/OceENS_fork/actions/runs/51647503634) | 24 December 2026, 18:52-18:56 | `e42183f` | The skip, the wait on the revision, and production's provider URL from its secret, below. |

Run `51647503634`, started at 18:52 from `248dd61` while that commit's own staging deploy
(run [`51647175286`](https://github.com/ENISSAY39/OceENS_fork/actions/runs/51647175286), job
`deploy to staging` 18:50:35-18:57:11) was still running:

```text
18:52:12 Run 51647175286, commit 248dd61ddc57840cfd69804ceddd7231dd4f21ef: deploy to staging has no result, skipped
18:52:13 Run https://github.com/ENISSAY39/OceENS_fork/actions/runs/51639633127, commit e42183f9e60976a36d274a5d82254ba7b77e7817: deploy to staging passed
18:52:13 Promoting ghcr.io/enissay39/oceens_fork:e42183f9e60976a36d274a5d82254ba7b77e7817
18:53:00 oceens-frok-yassine-production now runs ghcr.io/enissay39/oceens_fork:e42183f9e60976a36d274a5d82254ba7b77e7817
18:53:02 2 s: https://oceens-frok-yassine-production.azurewebsites.net/dev/login answered 200 from commit unnamed, waiting for 200 from e42183f9e60976a36d274a5d82254ba7b77e7817
         (12 more such lines, about every 16 s, the last at 193 s, 18:56:13)
18:56:29 https://oceens-frok-yassine-production.azurewebsites.net/dev/login answers 200 from commit e42183f9e60976a36d274a5d82254ba7b77e7817, 209 s after the image was set
```

Run [`51639633127`](https://github.com/ENISSAY39/OceENS_fork/actions/runs/51639633127) is the
push of PR #53's merge, `e42183f`, whose `deploy to staging` passed at 18:05:28. Read after
the run, at 19:05 UTC: production answers `x-oceens-revision:
e42183f9e60976a36d274a5d82254ba7b77e7817`, staging `248dd61…` (its deploy passed at 18:57:11,
after the Promotion had read it). Production is one commit behind staging; that commit
changes the workflows, the deploy action, `production.json`, a test and documents, and no
file under `src/`.

### Known limits

- **The data is reset at every deploy and every restart.** The SQLite file lives on the
  container's own disk, so each start creates and seeds the database again
  ([What the first start does](#what-the-first-start-does)).
- **A `200` alone does not say which image answers.** App Service keeps the previous
  container serving until the new one has started. The wait therefore also checks the
  commit the app names, which closes the first gap of
  [What the pipeline does not catch](#what-the-pipeline-does-not-catch-c2f).

### What the pipeline does not catch (C2.f)

A green run means that `architecture` and `test` passed, that the image was built and set on
the app, and that the app answered `200` naming the deployed commit. Five gaps were listed
here, each with what would reveal it. Two are closed by
[#19](https://github.com/ENISSAY39/OceENS_fork/issues/19), one is closed for the app but
not for the image, one has run once in one of its two cases, and one is still open. The first push to the default branch after the
merge, run [`48810976786`](https://github.com/ENISSAY39/OceENS_fork/actions/runs/48810976786)
(commit `d89e57b`; `test`, `architecture` and `deploy to staging` all green), is the first
run of the staging side of gaps 1 and 4: the wait on the revision and the `deploy to
staging` condition that reads the default branch. The Promotion half of both, and gap 3,
ran in the second Promotion, run
[`51647503634`](https://github.com/ENISSAY39/OceENS_fork/actions/runs/51647503634)
(24 December 2026; log in [Promotion to production](#promotion-to-production)).

| # | Gap | What reveals it | Status |
|---|-----|-----------------|--------|
| 1 | The wait did not check the revision | The app names its commit; the wait compares it | **Closed**; run in CI for staging (`48810976786`) and for the Promotion (`51647503634`) |
| 2 | The summaries daemon is not exercised in CI | `tests/test_summaries_daemon.py` | **Closed for the app, open for the image** |
| 3 | The Promotion's skip of a failed deploy had never run | A Promotion while the newest staging deploy is not green | **Run once** (`51647503634`), for a deploy still running; a failed deploy takes the same branch, not seen |
| 4 | The deployed branch was hard-coded | Both workflows read the same setting | **Closed for the job's condition**, run in CI for staging (`48810976786`) and for the Promotion (`51647503634`); the push trigger still names the branch |
| 5 | The 700 s limit is not measured on this plan | Ten timed cold deploys | **Open** |

1. **The wait did not check the revision. Closed.** The wait used to end on the first `200`
   from `/dev/login`, and the previous container answers `200` too. The logs fit it: in all 9
   staging deploys read, the wait ended 0 or 1 s after the image was set, against 77 s for
   the one wait that really waited (production's first deploy, run `38384524251`: `404`,
   `404`, no answer, then `200`). I did not prove that the previous container answered.
   - **What changed.** Every response now carries an `X-Oceens-Revision` header
     ([`main.py`](src/oceens/main.py) lines 66 and 209-218), read from `OCEENS_REVISION`,
     `unknown` when unset. The image receives it as a build arg declared after every other
     layer ([`Dockerfile`](Dockerfile) lines 44-45), and the staging deploy builds with
     `--build-arg "OCEENS_REVISION=$GITHUB_SHA"`
     ([`architecture.yml`](.github/workflows/architecture.yml) line 87). The wait
     ([`action.yml`](.github/actions/deploy-to-app-service/action.yml) lines 122-148) now
     ends only on a `200` whose header names the commit of the image it set, read from the
     image's tag (line 116): `GITHUB_SHA` for staging, the commit of staging's last green run
     for the Promotion, whose own `GITHUB_SHA` is whatever the default branch holds when it
     is started. The previous container names the previous commit, so the wait keeps
     polling, and fails at the limit if the new image never starts.
   - **The tests.** [`tests/test_revision.py`](tests/test_revision.py): the header on
     `/dev/login` and on a redirect, `unknown` without the build arg, and that the
     Dockerfile, the workflow and the action still pass the same names along. The wait
     script itself was run against a local uvicorn started with `OCEENS_REVISION=abc123`: it
     passed on `abc123` and failed at a 20 s limit on `def456`, the app still answering `200`.
   - **What it costs.** An image built before this change names no commit, so it can no longer
     be promoted: its wait would fail at the limit. The first staging deploy after the merge
     builds one that does.
   - **What the first run showed** (staging only; log of run `48810976786`, read on
     11 December 2026). The step set the app to `ghcr.io/enissay39/oceens_fork:d89e57b…`,
     then `/dev/login` answered `200` with no `X-Oceens-Revision` header seven times, at 1, 16,
     32, 47, 63, 78 and 94 s, and the wait kept polling (`waiting for 200 from d89e57b…`).
     At 109 s it logged `answers 200 from commit d89e57b…, 109 s after the image was set` and
     the job went green. The previous wait would have ended at the first of those `200`s: the
     last deploy before this change, run `48810712641` (commit `5b23aea`), logged
     `answers 200, 0 s after the image was set`. So the wait now waits for the new image
     where the old one stopped at once. The image was built in this run (the log has no
     `already built` line) with `--build-arg "OCEENS_REVISION=$GITHUB_SHA"`, and the app
     served that commit.
     What the log does not prove: that the headerless `200`s came from the previous container
     (the log does not name it; the previous image predates the header, which is the only
     explanation I have); the failing path, a wait that reaches the 700 s limit; and the
     Promotion's wait, which reads the revision from the image tag of staging's last green
     run and had not run since this change.
   - **What the Promotion showed** (run `51647503634`, 24 December 2026, log read the same
     day). The wait took its revision from the image tag, `e42183f…`, not from the run's own
     commit, `248dd61…`. `/dev/login` answered `200` with no `X-Oceens-Revision` header 13
     times, from 2 s to 193 s (`answered 200 from commit unnamed, waiting for 200 from
     e42183f…`), then at 209 s `answers 200 from commit e42183f…`. The old wait would have
     stopped at 2 s. This time the platform's own log names the previous container
     (production's `docker.log`, downloaded with `az webapp log download`): the new container
     was created at 18:53:32 and its site started at 18:56:18 (`Site started at 12/24/2026
     18:56:18 (UTC)`), then at 18:56:39 the site `started at 12/08/2026 23:48:48` was stopped.
     Every headerless `200` came before 18:56:18, while the container started on 8 December,
     running `7291905` (an image without the header), was the only one serving.
2. **The summaries daemon is not exercised in CI** ([`EPF-MDE/OceENS#135`](https://github.com/EPF-MDE/OceENS/issues/135)).
   **Closed for the app, open for the image.** The image starts one process, and the daemon
   starts only because every deploy writes `RUN_SUMMARIES_DAEMON=1` (`action.yml` line 83).
   #135 is this failure mode: run from the image, no summary was written and nothing said so.
   - **What closes it for the app.**
     [`tests/test_summaries_daemon.py`](tests/test_summaries_daemon.py) seeds a database in
     its own folder, adds one pending summary whose prompt points at a local stub of an
     OpenAI-compatible provider, then starts the app in its own process with
     `RUN_SUMMARIES_DAEMON=1`. The summary must leave `http_status = 0` at `200`, with the
     stub's text and token counts. It runs with `uv run pytest`, so in the `test` job. I watched
     it fail: with `RUN_SUMMARIES_DAEMON=0` the row stays at `0` and the test fails after its
     90 s wait. A second test reads that `action.yml` still writes `RUN_SUMMARIES_DAEMON=1`.
   - **What stays open, accepted.** The test starts the app with `python -m uvicorn
     oceens.main:app`, not the image's `oceens` command, and not from the built image. A
     broken `CMD`, or an entry point missing from the image, would still pass. Closing it means
     running the built image in CI against a stub provider; the image is only built in
     `deploy to staging`, so that check would run after the merge, not before it. I accept
     that gap for now, because the deploy's own wait now fails on an image that does not
     start, which covers a broken `CMD`, though not a daemon that silently does not start.
3. **The Promotion's skip of a failed deploy had never run. Run once, for a deploy still running.**
   ([PR #13](https://github.com/ENISSAY39/OceENS_fork/pull/13): "has not been observed on this
   fork"). Until 24 December 2026, every `deploy to staging` job read on the default branch
   had passed, and the first `promote` run took the newest run at once, so the skip branch
   ([`promote.yml`](.github/workflows/promote.yml) lines 41-52) had never run.
   **What would reveal it:** give the search a list of runs whose newest failed its deploy
   and an older one passed, and check it logs the first as skipped and promotes the second.
   Then once for real: make one deploy fail on purpose (emptying a staging Environment
   setting stops the job before anything is built) and start the Promotion.
   - **What run `51647503634` showed.** It started at 18:52 while the newest push run,
     `51647175286` (commit `248dd61`), was still in `deploy to staging` (18:50:35-18:57:11). It
     logged `Run 51647175286, commit 248dd61…: deploy to staging has no result, skipped`, then
     took run `51639633127` (`e42183f`, `deploy to staging passed`) and promoted its image.
     That is the case #21 asks for ("fails (or is still running)").
   - **Not seen.** A failed deploy: its line would read `deploy to staging failure, skipped`,
     from the same branch of the loop (any conclusion but `success`,
     [`promote.yml`](.github/workflows/promote.yml) lines 44-51), but no run has shown it. The
     list-of-runs check above is not written either. **TODO:** neither is done.
4. **The deployed branch was hard-coded. Closed.** `deploy to staging` ran only on
   `refs/heads/course-2026-fallback-clean-bench`
   ([PR #14](https://github.com/ENISSAY39/OceENS_fork/pull/14)), while the Promotion reads
   `github.event.repository.default_branch` (`promote.yml` line 37). Changing the default
   branch would have stopped staging deploys silently and left the Promotion reading runs
   that no longer deploy. `deploy to staging` now reads the same setting, as
   `format('refs/heads/{0}', github.event.repository.default_branch)`
   ([`architecture.yml`](.github/workflows/architecture.yml) line 32), which is what the
   comment above the job and [How the fork is deployed](#how-the-fork-is-deployed) already
   said.
   - **What run `48810976786` proves.** It was a push to `course-2026-fallback-clean-bench`,
     which `gh api repos/ENISSAY39/OceENS_fork --jq .default_branch` returns today, and
     `deploy to staging` ran: the new condition is true when the pushed branch is the
     default branch. That is the only case exercised. No run has pushed to a branch that
     is not the default, and no run followed a change of the default branch, so that the
     setting moves staging is read from the workflow, not seen.
   - **It is not yet the one place.** The push trigger, `push: { branches:
     [course-2026-fallback-clean-bench] }` ([`architecture.yml`](.github/workflows/architecture.yml)
     line 4, from [#20](https://github.com/ENISSAY39/OceENS_fork/issues/20)), is still a literal
     branch name, and a trigger filter cannot read the setting. If the default branch changed,
     the `if` on line 32 would follow it but no push to the new branch would start the
     workflow, which is the silent stop this gap was about. Changing the default branch
     therefore takes the setting and line 4. **TODO:** read the branch from one place, or
     accept the two edits and say so in the checklist for changing the default branch.
   - **The Promotion half.** `promote.yml` already read the setting (line 37) before this
     change and was not edited by it; what had not run is the Promotion against runs
     produced by the new staging condition. Run `51647503634` did: its search ran with
     `DEPLOY_BRANCH: course-2026-fallback-clean-bench` and promoted the image of run
     `51639633127`, whose `deploy to staging` ran under the new condition.
5. **The 700 s limit is not measured on this plan. Open.** The limit (`action.yml` lines
   119-121 and 130) is the one upstream measured on its own plan (`EPF-MDE/OceENS#169`). Here
   the longest wait seen is 329 s (run `51647175286`, 24 December 2026), so 700 s is about
   twice that. The last 10 successful staging deploys, read on 25 December 2026, waited 142 to
   329 s, against 93 to 109 s for the first three waits on the revision, on 11 December
   ([the runs](docs/c2-cost-of-a-push.md#the-default-branch-push-measured-again-on-25-december-2026)).
   The margin is thinner than those first waits suggested. These are ordinary deploys, none a
   cold start on purpose, so they do not validate the limit.
   **What would reveal it:** deploy to a cold app ten times (a restart, or a fresh app),
   record the time until the new revision answers (which gap 1 now makes meaningful), and set
   the limit from the worst case with a margin. Prove the failing path once too: an image
   that never starts must fail the job at the limit, not hang.
   **TODO:** not measured.

<!-- BEGIN cost-of-one-push (C2.g, #20): edit the figures in docs/c2-cost-of-a-push.md, not here -->
### Cost of one push (C2.g)

Measured on the fork's 44 `architecture` runs, read-only, on 11 December 2026; the push to the
default branch was measured again on 25 December 2026, on its last 10 successful runs. The fork is
public, so GitHub bills **0 minutes** for every run (`timing` endpoint, all 51 runs on 11 December); the
billed-equivalent is what a private repository would pay, each job rounded up to the minute.

| One push | Job time | Billed-equivalent |
|----------|----------|-------------------|
| To the default branch (`architecture`, `test`, `deploy to staging`), 11 December | 82 to 141 s, median 107 s (10 runs) | 4 min |
| To the default branch, 25 December: the deploy now waits for the new container (gap 1 above) | 260 to 435 s, median 278.5 s (10 runs) | 6 to 7 min (9 min once) |
| To a pull request's branch, before this change (a push run and a pull request run) | 40 to 59 s, median 49 s (7 commits) | 4 min |
| To a pull request's branch, now (the pull request run alone) | 30 s, measured on run `48809176923` (no `push` run started) | 2 min |

`push` now runs on the default branch only
([`architecture.yml`](.github/workflows/architecture.yml) line 4); every pull request still
runs `architecture` and `test`. The base images are pinned by digest
([`Dockerfile`](Dockerfile) lines 4 and 8). The run ids, the method, the reductions looked at
and not made, what still floats, and the commands that measured the "now" line are in
**[docs/c2-cost-of-a-push.md](docs/c2-cost-of-a-push.md)**.
<!-- END cost-of-one-push -->

---

## Required checks (C2.c)

The two checks of `.github/workflows/architecture.yml`, `architecture` (job name at line 9)
and `test` (line 19), are required before anything is merged into the default branch. Since
24 December 2026 this is enforced by the repository ruleset `required-checks`, id `30419775`:
<https://github.com/ENISSAY39/OceENS_fork/rules/30419775>.

- **What the ruleset says.** It targets the default branch (`~DEFAULT_BRANCH`), is `active`,
  has no bypass actors, and holds three rules: the status checks `architecture` and `test`
  must pass (both reported by the GitHub Actions app, `integration_id` 15368), no force-push
  (`non_fast_forward`) and no deletion of the branch. It does not require a review: the owner
  merges alone. Its JSON, from `gh api repos/ENISSAY39/OceENS_fork/rulesets/30419775` on
  24 December 2026 (the `_links` field left out):

  ```json
  {"id":30419775,"name":"required-checks","target":"branch","source_type":"Repository",
   "source":"ENISSAY39/OceENS_fork","enforcement":"active",
   "conditions":{"ref_name":{"exclude":[],"include":["~DEFAULT_BRANCH"]}},
   "rules":[{"type":"required_status_checks","parameters":{
       "strict_required_status_checks_policy":false,"do_not_enforce_on_create":false,
       "required_status_checks":[{"context":"architecture","integration_id":15368},
                                 {"context":"test","integration_id":15368}]}},
     {"type":"non_fast_forward"},{"type":"deletion"}],
   "node_id":"RRS_lACqUmVwb3NpdG9yec5SrO59zgHQKz8",
   "created_at":"2026-12-24T12:29:56.891+01:00","updated_at":"2026-12-24T12:29:56.949+01:00",
   "bypass_actors":[],"current_user_can_bypass":"never"}
  ```

  The rules GitHub applies to the branch, as it reports them
  (`gh api repos/ENISSAY39/OceENS_fork/rules/branches/course-2026-fallback-clean-bench`):
  `required_status_checks`, `non_fast_forward` and `deletion`, all three from ruleset
  `30419775`.
- **What it does to a red pull request.** [PR #12](https://github.com/ENISSAY39/OceENS_fork/pull/12),
  branch `demo/broken-test`, commit `b30d3aa`, puts a duration back to 20 s so that `test`
  fails (runs 37024517566 and 37024777791; `architecture` passes in both). Before the ruleset,
  GitHub reported it as `{"mergeStateStatus":"UNSTABLE","mergeable":"MERGEABLE"}`: it could
  be merged. With the ruleset, on 24 December 2026:

  ```text
  $ gh pr view 12 -R ENISSAY39/OceENS_fork --json mergeStateStatus,mergeable
  {"mergeStateStatus":"BLOCKED","mergeable":"MERGEABLE"}
  ```

  `mergeable` only says that the branch has no conflict; `BLOCKED` is the ruleset refusing
  the merge. A green pull request is not affected: [PR #41](https://github.com/ENISSAY39/OceENS_fork/pull/41),
  whose `architecture` and `test` pass, reports `{"mergeStateStatus":"CLEAN","mergeable":"MERGEABLE"}`
  at the same time.
- **History.** On 2 October 2026 GitHub had already refused PR #12: ["the base branch policy
  prohibits the merge"](https://github.com/ENISSAY39/OceENS_fork/pull/12#issuecomment-5955283664),
  under an earlier ruleset also named `required-checks`. That ruleset was later lost: issue
  [#18](https://github.com/ENISSAY39/OceENS_fork/issues/18) records the rulesets API
  returning `[]` on 11 December 2026 and the branch answering HTTP 404 "Branch not
  protected"; `30419775` replaces it. Its sibling, [PR
  #7](https://github.com/ENISSAY39/OceENS_fork/pull/7), holds the red run of the architecture
  check. Both are kept as evidence.
- **What also stops a red commit from deploying.** `deploy to staging`
  `needs: [architecture, test]`
  ([`architecture.yml`](.github/workflows/architecture.yml) line 31), and the Promotion only
  takes a run whose deploy to staging passed. So a red commit is stopped twice: the ruleset
  keeps it out of the default branch, and the pipeline would not deploy it anyway.
- **Screenshots.** The rulesets page is only visible to the owner, so three screenshots are in
  [`docs/evidence/`](docs/evidence/README.md):
  [`c2c-ruleset.png`](docs/evidence/c2c-ruleset.png) (the rulesets list, with
  `required-checks` active), [`c2c-pr12-blocked.png`](docs/evidence/c2c-pr12-blocked.png)
  (the merge box of PR #12: `test` red, all four checks marked Required, the merge button
  disabled) and [`c2c-pr12-blocked-reason.png`](docs/evidence/c2c-pr12-blocked-reason.png)
  (the same box with the button's tooltip, "Merging is blocked due to failing merge
  requirements").

---

## Validating a change

The automated tests are still few (`uv run pytest`). CI runs two jobs, `test` (`pytest`)
and `architecture` (the two checks below), on every pull request and on every push to the
default branch ([`.github/workflows/architecture.yml`](.github/workflows/architecture.yml)
lines 3-5, jobs at lines 8-9 and 18-19), and the deploy to staging waits for `/dev/login` to
answer with the deployed commit. That leaves behaviour mostly on you
([what the pipeline does not catch](#what-the-pipeline-does-not-catch-c2f)): before proposing a
change, run the tests, then the
manual procedure in **[docs/smoke-test.md](docs/smoke-test.md)**: static checks, startup
from a fresh clone, Docker, exit codes on invalid configuration, and the LLM key. Then
test the routes your change touches, on a throwaway SQLite database (never a copy of
production), with the relevant roles and survey statuses.

Two of those static checks are machine-checked architecture rules rather than behaviour:

```
uv run tach check
uv run python scripts/check_cycles.py
```

No import may reach past a package's public surface, and no two packages may depend on
each other. **[src/oceens/README.md](src/oceens/README.md)** states the rule and how to
write an interface that satisfies it.

---

## Resources

- [FastAPI](https://fastapi.tiangolo.com/)
- [FastAPI and Uvicorn logging guide](https://apitally.io/blog/fastapi-logging-guide)
- [MSAL Python](https://github.com/AzureAD/microsoft-authentication-library-for-python)
- [Microsoft Graph](https://learn.microsoft.com/en-us/graph/)
- [Jinja2](https://jinja.palletsprojects.com/)
- [SQLAlchemy](https://www.sqlalchemy.org/)
- [SQLModel](https://sqlmodel.tiangolo.com/)
- [Pandas](https://pandas.pydata.org/)

---

**Gharbi Yassine** — EPF 5th Year Data & AI student.
