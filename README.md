<div align="center">

# Connected University · Campaign Planner

**From event brief to reviewed, compliant, simulated-ready admissions campaigns.**

A full-stack campaign-planning prototype built for the EDMO 360 SDE Intern assignment. It combines a React workspace, a FastAPI backend, SQLAlchemy persistence, rule-based compliance checks, human approval gates, an append-only audit trail, and optional Gemini-powered copy generation.

[**Live prototype ↗**](https://campaign-planner-3mu7.onrender.com/) · [**Source code**](https://github.com/NUBAID-UDDIN/Campaign-Planner) · [**API documentation**](https://campaign-planner-3mu7.onrender.com/docs)

![Python](https://img.shields.io/badge/Python-3.10%2B-3776AB?logo=python&logoColor=white)
![FastAPI](https://img.shields.io/badge/API-FastAPI-009688?logo=fastapi&logoColor=white)
![React](https://img.shields.io/badge/UI-React_18-61DAFB?logo=react&logoColor=black)
![Vite](https://img.shields.io/badge/Build-Vite-646CFF?logo=vite&logoColor=white)
![Database](https://img.shields.io/badge/Database-SQLite_%7C_PostgreSQL-4169E1?logo=postgresql&logoColor=white)
![Tests](https://img.shields.io/badge/Backend_tests-27_passing-success)
![License](https://img.shields.io/badge/License-MIT-green)

</div>

---

## Contents

- [Overview](#overview)
- [What the application does](#what-the-application-does)
- [Product walkthrough](#product-walkthrough)
- [Architecture](#architecture)
- [Technology stack](#technology-stack)
- [Project structure](#project-structure)
- [Data model](#data-model)
- [Workflow and server-side gates](#workflow-and-server-side-gates)
- [Text generation](#text-generation)
- [Compliance rules](#compliance-rules)
- [Roles and demo accounts](#roles-and-demo-accounts)
- [API reference](#api-reference)
- [Quick start](#quick-start)
- [Environment variables](#environment-variables)
- [Run in development mode](#run-in-development-mode)
- [Run tests](#run-tests)
- [Deploy on Render with Neon](#deploy-on-render-with-neon)
- [Security and design decisions](#security-and-design-decisions)
- [Known limitations and next steps](#known-limitations-and-next-steps)
- [AI usage disclosure](#ai-usage-disclosure)
- [Assignment coverage](#assignment-coverage)
- [License](#license)

## Overview

Connected University is a fictional institution. This application implements one slice of an agentic admissions platform: a marketing user enters an event brief, reviews channel recommendations, generates campaign assets, resolves compliance issues, approves each asset, and confirms a simulated launch.

The application is designed around one core principle:

> **AI can draft; deterministic server-side rules and a human user decide what may be approved or launched.**

All institution, campaign, and account data in this prototype is fictional. No real advertising platform is connected, and no campaign budget is spent.

## What the application does

| Area | Capability |
|---|---|
| Event brief | Captures event type, program, event title, date/time, target audience, registration goal, and paid budget. |
| Channel recommendations | Produces six channel options: Google Search, Meta, LinkedIn, Retargeting, Email, and Organic Social. Each includes an audience, rationale, suggested budget, and illustrative cost per registration (CPR). |
| Forecast | Estimates registrations as `floor(channel budget / channel CPR)` and compares the selected-channel forecast with the registration goal. |
| Plan approval | Lets Marketing select channels and adjust channel budgets. The API rejects duplicate/unknown channels and plans that exceed the paid budget. |
| Draft generation | Creates one advertisement for every selected channel, one landing page, and one registration form. |
| Asset review | Supports preview, edit, regenerate, rule-based “Fix for me,” and individual approval. Editing or regenerating returns an asset to draft status. |
| Compliance | Checks Google Search character limits, prohibited admission/outcome promises, non-empty text, and the registration form's email-consent checkbox. |
| Simulated launch | Requires every asset to be approved and an explicit confirmation. The UI displays the channels and assets included in the simulated launch. |
| Role access | Marketing can use the planner. Admissions advisors receive HTTP 403 from protected planner APIs and see a restricted state in the UI. |
| Audit | Records brief creation, plan approval, edits, regeneration, asset approvals, automatic fixes, reset, deletion, and launch. Audit rows are protected against update/delete by database triggers. |
| Persistence | Uses SQLite locally by default and supports PostgreSQL through `DATABASE_URL` (used with Neon for the hosted deployment). |

### Current implementation boundaries

A few assignment-related items are not implemented in this repository version and are intentionally called out rather than represented as completed:

- **Editable CPR:** CPR values are configured in `backend/app/recommend.py` as illustrative assumptions. The current UI lets users edit channel budgets, but not CPR values. The assignment's configurable-CPR requirement therefore remains a gap to address.
- **Natural-language chat panel:** The optional stretch chat flow is not present in the current source. The command palette is a keyboard-driven navigation/action menu, not an AI chat interface.
- **Real ad delivery:** Launch is simulated. There are no Meta, LinkedIn, Google Ads, or email-provider integrations.
- **Production authentication:** The included accounts and shared demo password are for a fictional prototype only.

## Product walkthrough

1. **Sign in** as the Marketing demo user.
2. **Create a brief** with the event details and registration/budget targets.
3. **Review recommendations** and select the channels to include. Adjust their budgets while staying within the total paid budget.
4. **Approve the plan.** The backend creates an ad for each selected channel, plus a landing page and registration form.
5. **Review the assets** in the three-column review board: Needs review, Blocked, and Approved.
6. **Edit, regenerate, or fix** content as required. Any saved edit or regeneration requires a fresh approval.
7. **Approve every asset.** The server runs compliance checks again at approval time.
8. **Launch the simulation.** The backend checks the campaign state, checks every asset's approval state and content, and requires `confirm: true`.
9. **Inspect Activity log** to see the user, timestamp, action, campaign, and details.

The frontend also includes dark/light theme switching, campaign selection, draft search, All/Ads/Pages filters, a `Ctrl+K` command palette, reset/delete confirmations, and loading/error states.

## Architecture

```mermaid
flowchart TD
    U[Marketing user] --> FE[React 18 + Vite + Tailwind]
    FE -->|Bearer token /api requests| API[FastAPI application]
    API --> AUTH[Role dependency]
    AUTH --> ROUTES[Campaign and asset endpoints]
    ROUTES --> REC[Recommendation module]
    ROUTES --> GEN[TextGenerator interface]
    GEN --> TPL[TemplateGenerator]
    GEN --> LLM[LlmGenerator]
    LLM --> GEM[Gemini generateContent API]
    GEN --> CHECK[Compliance checks]
    ROUTES --> ORM[SQLAlchemy ORM]
    ORM --> DB[(SQLite locally / PostgreSQL on Render)]
    ROUTES --> AUD[Audit entries + DB triggers]
    AUD --> DB
    FE -->|Production build served by FastAPI| STATIC[frontend/dist]
```

### Request and approval authority

The frontend provides the user experience, but it is not the security boundary. Protected API routes use a shared `marketing_user` dependency. Approval and launch endpoints repeat their relevant checks on the server, so bypassing a disabled button does not bypass the rules.

### Local and hosted request paths

- **Local development:** Vite serves the React app on port `5173` and proxies `/api` requests to FastAPI on port `8000`.
- **Single-service deployment:** Vite builds the frontend into `frontend/dist`. FastAPI serves those static files and the `/api` endpoints from the same Render service and origin.

## Technology stack

| Layer | Technology | Responsibility |
|---|---|---|
| Frontend | React 18 | Single-page campaign workspace and component state. |
| Frontend build | Vite 6 | Development server and production bundle. |
| Styling | Tailwind CSS 4 + custom CSS variables | Responsive layout, dark/light themes, cards, controls, and typography. |
| Backend | Python + FastAPI | REST endpoints, dependency-based authorization, workflow transitions, and static-file serving. |
| Validation | Pydantic 2 (via FastAPI) | Validates request bodies, field lengths, positive goals, and non-negative budgets. |
| Persistence | SQLAlchemy 2 | ORM models, sessions, transactions, and database portability. |
| Local database | SQLite | Zero-configuration local persistence. |
| Hosted database | PostgreSQL (Neon) | Persistent hosted campaign, asset, and audit records. |
| Text generation | Template generator + Gemini REST API | Deterministic offline drafts and optional LLM-generated ad/landing copy. |
| Tests | pytest + FastAPI TestClient/httpx | API, compliance, role, workflow, audit, and generator tests. |

## Project structure

```text
Campaign-Planner/
├── .env.example
├── .gitignore
├── LICENSE
├── README.md
├── render.yaml
│
├── backend/
│   ├── app/
│   │   ├── __init__.py
│   │   ├── auth.py          # Demo login, HMAC tokens, Marketing-only dependency
│   │   ├── checks.py        # Character limits, prohibited claims, consent validation
│   │   ├── db.py            # SQLAlchemy models, engine, audit immutability triggers
│   │   ├── fix.py           # Deterministic repair of blocked assets
│   │   ├── generator.py     # TextGenerator, TemplateGenerator, LlmGenerator
│   │   ├── main.py          # Pydantic schemas, routes, gates, audit writes, static UI
│   │   └── recommend.py     # Six channel recommendations and illustrative CPR values
│   ├── tests/
│   │   └── test_app.py      # Parameterized backend/API tests
│   ├── pytest.ini
│   └── requirements.txt
│
└── frontend/
    ├── index.html
    ├── package.json
    ├── package-lock.json
    ├── vite.config.js
    └── src/
        ├── main.jsx
        ├── App.jsx          # Session, campaign state, workflow, filters, modals, audit drawer
        ├── api.js           # Bearer-token API helper
        ├── Login.jsx        # Demo sign-in UI
        ├── Brief.jsx        # Event brief form
        ├── Plan.jsx         # Channel selection, budget input, forecast
        ├── Asset.jsx        # Asset editing and approval controls
        ├── Preview.jsx      # Ad, landing-page, and registration-form previews
        ├── Stats.jsx        # Campaign metric display
        └── index.css        # Tailwind import and theme/design tokens
```

## Data model

The application uses three SQLAlchemy tables. The `brief`, `options`, and `content` columns use JSON so campaign-specific fields can evolve without adding a database column for every creative field.

### `campaigns`

| Field | Meaning |
|---|---|
| `id` | Primary key. |
| `brief` | JSON object containing event type, program, title, start date/time, audience, goal, and budget. |
| `options` | JSON array containing the recommended channels, audience, reason, CPR, budget, and selected flag. |
| `status` | `draft`, `planned`, `launched`, or `deleted`. |

### `assets`

| Field | Meaning |
|---|---|
| `id` | Primary key. |
| `campaign_id` | Foreign key to `campaigns.id`. |
| `kind` | `ad`, `landing`, or `form`. |
| `channel` | Channel key for ads; empty string for shared landing/form assets. |
| `content` | JSON creative content. |
| `status` | `draft` or `approved`. |
| `variant` | Regeneration counter used to vary template wording. |

### `audit`

| Field | Meaning |
|---|---|
| `id` | Primary key. |
| `at` | UTC ISO-8601 timestamp. |
| `user` | Authenticated email address. |
| `action` | Event type such as `approve_plan`, `edit`, `approve`, or `launch`. |
| `campaign_id` | Related campaign. |
| `detail` | Short contextual description, such as asset ID or selected channels. |

### Relationships

```mermaid
erDiagram
    CAMPAIGNS ||--o{ ASSETS : contains
    CAMPAIGNS ||--o{ AUDIT : records
    CAMPAIGNS {
        int id PK
        json brief
        json options
        string status
    }
    ASSETS {
        int id PK
        int campaign_id FK
        string kind
        string channel
        json content
        string status
        int variant
    }
    AUDIT {
        int id PK
        string at
        string user
        string action
        int campaign_id
        string detail
    }
```

The current app creates tables at startup using `Base.metadata.create_all(engine)`. It does not yet use Alembic migrations; schema migrations are a recommended next step if the data model evolves.

## Workflow and server-side gates

### Campaign state

```mermaid
stateDiagram-v2
    [*] --> draft: Create brief
    draft --> planned: Approve channel plan
    planned --> draft: Reset plan (before launch)
    planned --> launched: Confirm launch after all assets are approved
    draft --> deleted: Soft delete
    planned --> deleted: Soft delete before launch
```

### Asset state

```mermaid
stateDiagram-v2
    [*] --> draft: Generate asset
    draft --> approved: Server checks pass
    approved --> draft: Edit / regenerate / fix
    draft --> draft: Compliance check fails
```

### Plan approval

`POST /api/campaigns/{campaign_id}/plan` validates that:

- the campaign is still in `draft` state;
- at least one channel was selected;
- every selected channel exists in the generated recommendation set;
- there are no duplicate channel keys; and
- the sum of selected channel budgets does not exceed the brief's paid budget (with a one-cent floating-point tolerance).

After validation, the campaign transitions to `planned` and the generator creates one ad per selected channel, one landing page, and one registration form.

### Asset approval

`POST /api/assets/{asset_id}/approve`:

1. checks that the asset belongs to a campaign in `planned` state;
2. runs the shared `check(kind, channel, content)` function;
3. returns HTTP `422` with the issues if any rule fails; otherwise
4. marks the asset `approved` and writes an audit entry.

### Launch

`POST /api/campaigns/{campaign_id}/launch` requires:

- the campaign to be `planned` and not already launched;
- every asset to have status `approved`;
- every asset to pass compliance checks again; and
- request body `{ "confirm": true }`.

The campaign then transitions to `launched`. The audit detail records the selected channels. The frontend displays the selected channels and the landing page/registration form as the simulated launch manifest.

### Edit, regenerate, fix, reset, and delete

- **Edit:** validates that the submitted JSON keys match the asset's existing shape and that text/form fields have valid types. It sets the asset back to `draft`.
- **Regenerate:** increments the asset variant, calls the configured generator, and returns it to `draft`.
- **Fix for me:** uses deterministic template/rule-based repair, removes detected promise sentences, clips limited fields, and restores the consent checkbox. The repaired asset is still a draft and must be approved by a person.
- **Reset plan:** removes generated assets and returns an unlaunched `planned` campaign to `draft`.
- **Delete:** soft-deletes a `draft` or `planned` campaign. The campaign row and audit history remain. Launched campaigns cannot be reset or deleted.

## Text generation

All content generation is behind the `TextGenerator` abstraction in `backend/app/generator.py`.

### `TemplateGenerator` (required/offline)

- Works without network access or an API key.
- Deterministically generates an ad, landing page, or registration form from the brief.
- Uses a small set of variant openers so regeneration can change template wording.
- Always includes `full_name`, `email`, and an `email_consent` checkbox in the registration form.

### `LlmGenerator` (optional/Gemini)

- Uses `GEMINI_API_KEY` from the backend environment.
- Calls Google's Gemini `generateContent` REST endpoint using `urllib.request`.
- Uses `GEMINI_MODEL` to choose the model; the code default is `gemini-3.5-flash-lite`.
- Requests JSON output with the same keys as the template asset.
- Parses and validates the returned JSON shape before accepting it.
- Falls back to `TemplateGenerator` on network errors, API errors, invalid JSON, or unexpected response shape.
- Keeps registration-form/consent language template-generated rather than LLM-generated.

If `GEMINI_API_KEY` is unset, `get_generator()` returns `TemplateGenerator` directly. The LLM is a drafting aid, not an approval authority. Every generated asset still passes the server-side checks and human approval process.

## Compliance rules

The rules live in `backend/app/checks.py` and are reused by API responses and approval endpoints.

### Character limits

| Channel | Headline limit | Description limit | Source |
|---|---:|---:|---|
| Google Search | 30 | 90 | Explicit assignment requirement. |
| Meta | 40 | 125 | Prototype house limits. |
| LinkedIn | 70 | 150 | Prototype house limits. |
| Retargeting | 40 | 90 | Prototype house limits. |
| Email | 60 | 600 | Prototype house limits. |
| Organic Social | 80 | 280 | Prototype house limits. |

Only the Google Search limits are specified by the assignment. The other values are internal prototype assumptions, not platform-policy claims.

### Other checks

- **Empty text:** recursively inspects string values in asset content and flags empty/whitespace-only text.
- **Admission/outcome promises:** a case-insensitive regular expression detects phrases such as “guaranteed admission,” “you'll land a job,” “assured placement,” and “100% placement.” This is a heuristic, not semantic AI moderation: it can over-flag or miss paraphrases.
- **Email consent:** a registration form must contain a field with `name == "email_consent"` and `type == "checkbox"`.

Checks are enforced by the backend when approving assets. Launch re-runs them as a second line of defense.

## Roles and demo accounts

| Account | Email | Password | Access |
|---|---|---|---|
| Marketing | `maya@example.edu` | `demo1234` | Full planner access. |
| Admissions advisor | `adam@example.edu` | `demo1234` | Blocked from planner APIs with HTTP 403. |

The role mapping is held server-side in `backend/app/auth.py`; the frontend cannot submit a role to gain access. Planner routes are grouped under an API router with `Depends(marketing_user)`. The login route is outside that protected router so both demo accounts can authenticate and then receive the appropriate role/access behavior.

**Demo-only authentication warning:** this prototype uses one shared hardcoded password for both fictional accounts and an HMAC-signed 8-hour token. If `SECRET_KEY` is not configured, a random secret is generated at process startup, which invalidates previously issued tokens after a restart. This is not production identity management. Use a stable secret in deployment and replace the demo account design before real use.

## API reference

All paths are relative to `/api`. Except for `POST /login`, endpoints are protected by the Marketing-role dependency.

| Method | Path | Purpose | Important behavior |
|---|---|---|---|
| `POST` | `/login` | Authenticate a demo account. | Returns token, email, and role. |
| `GET` | `/campaigns` | List non-deleted campaigns. | Marketing only. |
| `POST` | `/campaigns` | Create a campaign brief and recommendations. | Validates the brief; returns HTTP 201. |
| `POST` | `/campaigns/{campaign_id}/plan` | Approve selected channel plan and create assets. | Rejects invalid/duplicate channels and over-budget plans. |
| `PUT` | `/assets/{asset_id}` | Edit asset content. | Content keys must match the original asset; edit resets approval. |
| `POST` | `/assets/{asset_id}/regenerate` | Generate another variant. | Increments variant and resets approval. |
| `POST` | `/assets/{asset_id}/fix` | Repair blocked copy. | Uses deterministic repair; still requires human approval. |
| `POST` | `/assets/{asset_id}/approve` | Approve an asset. | Runs checks; returns HTTP 422 if blocked. |
| `POST` | `/campaigns/{campaign_id}/launch` | Simulate campaign launch. | Requires every asset approved and `{ "confirm": true }`. |
| `POST` | `/campaigns/{campaign_id}/reset` | Reset an unlaunched plan. | Removes its assets and returns the campaign to draft. |
| `DELETE` | `/campaigns/{campaign_id}` | Soft-delete an unlaunched campaign. | Retains the campaign row and audit records. |
| `GET` | `/audit` | Read audit history. | Marketing only. |

### Common HTTP responses

| Status | Meaning in this application |
|---:|---|
| `200` | Request succeeded. |
| `201` | Campaign created. |
| `400` | Launch request omitted explicit confirmation. |
| `401` | Missing/invalid/expired token or bad login credentials. |
| `403` | Authenticated Admissions advisor attempted a protected planner action. |
| `404` | Campaign or asset ID does not exist. |
| `409` | Invalid state transition, such as editing a locked/launched campaign or launching before all approvals. |
| `422` | Pydantic request validation or business/compliance validation failed. |

### Example request bodies

**Create a brief**

```json
{
  "event_type": "Webinar",
  "program": "Online MBA",
  "title": "Meet the Online MBA",
  "starts_at": "2027-01-14T18:00:00",
  "audience": "Working professionals aged 25 to 40",
  "goal": 100,
  "budget": 4000
}
```

**Approve a selected plan**

```json
{
  "options": [
    { "channel": "google_search", "budget": 1400 },
    { "channel": "meta", "budget": 1000 },
    { "channel": "linkedin", "budget": 800 },
    { "channel": "retargeting", "budget": 400 },
    { "channel": "email", "budget": 200 },
    { "channel": "organic", "budget": 200 }
  ]
}
```

**Confirm simulated launch**

```json
{ "confirm": true }
```

Use the interactive API documentation at `/docs` on the deployed application to inspect and exercise the live API.

## Quick start

### Prerequisites

- Python 3.10 or newer
- Node.js 20 or newer (npm included)
- Git (to clone the repository)

### Windows PowerShell — five setup/run commands

Clone the repository and open a terminal in its root directory. The following is the production-style local run: Vite builds the React app and FastAPI serves `frontend/dist`.

```powershell
# 1. Create a virtual environment
py -m venv .venv

# 2. Activate it
.\.venv\Scripts\Activate.ps1

# 3. Install backend dependencies
pip install -r backend/requirements.txt

# 4. Install frontend dependencies and build the React app
npm --prefix frontend ci; if ($LASTEXITCODE -eq 0) { npm --prefix frontend run build }

# 5. Start the application (from the repository root)
uvicorn app.main:app --app-dir backend --host 127.0.0.1 --port 8000
```

Open **http://127.0.0.1:8000**.

For Gemini, create a local `.env` file from `.env.example`, add `GEMINI_API_KEY`, and start the backend with `--env-file .env`. Without a key, the offline template generator is used. For a stable local session secret, set `SECRET_KEY` in `.env` as well.

### macOS / Linux

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r backend/requirements.txt
npm --prefix frontend ci && npm --prefix frontend run build
uvicorn app.main:app --app-dir backend --host 127.0.0.1 --port 8000
```

The five setup/run steps are the same; the virtual-environment activation command differs by operating system.

## Environment variables

Copy `.env.example` to `.env` when you want to configure Gemini or use a stable local secret. Keep `.env` out of Git.

| Variable | Purpose | Default / behavior |
|---|---|---|
| `GEMINI_API_KEY` | Enables Gemini-backed ad and landing-page generation. | Unset means TemplateGenerator only. |
| `GEMINI_MODEL` | Gemini model identifier. | `gemini-3.5-flash-lite`. |
| `DATABASE_URL` | SQLAlchemy database connection. | `sqlite:///planner.db`. Set to the Neon PostgreSQL URL in hosted deployment. |
| `SECRET_KEY` | HMAC token-signing secret. | Random per process if unset; set a stable random value for hosted use. |

Example `.env` (use your own private values):

```dotenv
GEMINI_API_KEY=your-google-ai-studio-key
GEMINI_MODEL=gemini-3.5-flash-lite
DATABASE_URL=sqlite:///planner.db
SECRET_KEY=replace-with-a-long-random-secret
```

Do not commit `.env`, API keys, database URLs containing passwords, or production secrets.

## Run in development mode

For hot-reloading frontend development, use two terminals from the repository root.

**Terminal 1 — FastAPI**

```bash
uvicorn app.main:app --app-dir backend --reload --host 127.0.0.1 --port 8000
```

If you use `.env`, add `--env-file .env`.

**Terminal 2 — Vite**

```bash
npm --prefix frontend run dev
```

Open **http://localhost:5173**. `frontend/vite.config.js` proxies `/api` requests to `http://127.0.0.1:8000`.

## Run tests

The test configuration is under `backend/`. From the repository root:

```bash
cd backend
python -m pytest -q
```

The current suite reports **27 passing test cases**. There are 13 test functions; parameterized tests expand into 27 executions. Coverage includes role denial across protected routes, unknown users, Google Search limits, promise detection, consent validation, budget gates, approval/launch sequencing, edit invalidation, audit immutability, Gemini response parsing/fallback, token tampering, auto-fix behavior, and reset/soft-delete behavior.

The automated suite mocks Gemini's HTTP response. It does not call a live Gemini API, Neon database, Render service, or browser-based end-to-end test environment.

## Deploy on Render with Neon

The repository includes `render.yaml` for a Render Blueprint using the native Python runtime. Docker is not required.

1. Push the repository to GitHub with `render.yaml` at the repository root.
2. In Render, choose **New → Blueprint** and connect the GitHub repository.
3. Review the service created from `render.yaml` (`campaign-planner`, Python runtime).
4. Set the environment variables in the Render service:
   - `DATABASE_URL`: Neon PostgreSQL connection string. A pooled Neon connection URL is recommended for web workloads.
   - `GEMINI_API_KEY`: Google AI Studio API key (optional; templates still work without it).
   - `SECRET_KEY`: use the generated Render value or provide a long random secret.
5. Deploy and inspect the build/runtime logs.

The Blueprint build command installs backend dependencies, installs frontend dependencies, and creates the Vite production build. The start command runs Uvicorn; FastAPI serves the static React build from `frontend/dist`.

### Hosted database notes

- Set `DATABASE_URL` to the Neon connection string; do not commit it to the repository.
- The application converts `postgres://` / `postgresql://` URLs to the SQLAlchemy Psycopg driver format.
- Tables and audit triggers are created during application startup.
- Neon is external to Render's filesystem, so campaign data is not stored on Render's ephemeral local disk when PostgreSQL is configured.
- The free Render web service may spin down after inactivity; the first request after a spin-down can be slower. Neon compute may also suspend when idle and resume when a connection is made.

## Security and design decisions

- **Server-authoritative permissions:** every protected planner route is behind one Marketing-role dependency. The browser's UI state is not trusted for authorization.
- **Human approval remains mandatory:** Gemini output is never auto-approved. Every asset requires an explicit Marketing approval.
- **Validation is repeated:** approval validates the asset, and launch checks every asset's status and content again.
- **Audit is part of the write:** each important mutation inserts an audit row in the same SQLAlchemy session/transaction before commit.
- **Append-only audit:** SQLite triggers and PostgreSQL trigger/function DDL reject audit updates and deletes.
- **Soft delete:** campaigns are hidden from the active list but retained in the database with their audit history.
- **Safe fallback:** when Gemini is absent, unavailable, or returns an invalid response, the deterministic template generator keeps the workflow usable.
- **Fictional data:** the prototype uses `example.edu` accounts and Connected University sample content.

## Known limitations and next steps

These are deliberate prototype boundaries and useful follow-up engineering tasks:

1. Make CPR editable per channel and persist the updated CPR in the plan request/model before approval.
2. Replace the shared demo password and hardcoded user map with proper user records, password hashing, and an identity provider (OIDC).
3. Add the optional natural-language chat panel with a confirmation preview before each approval and launch action.
4. Improve promise detection with a broader test set and, if appropriate, a second review layer. Regex checks are only a heuristic.
5. Add database migrations with Alembic instead of relying only on `create_all`.
6. Add browser-level end-to-end tests for the complete user journey.
7. Add request throttling, structured logging, monitoring, and more robust session revocation.
8. Integrate advertising platforms only after credentials, consent, budgets, and human approval workflows are designed.
9. Replace illustrative CPR assumptions with measured or explicitly sourced campaign performance data.

## AI usage disclosure

AI coding assistance was used during development for implementation planning, code scaffolding/refinement, debugging support, and test/documentation drafting. The resulting code was reviewed and the backend test suite was executed. AI-generated campaign text is treated as a draft: server-side compliance checks and explicit human approval remain required. The Gemini key is supplied through an environment variable and is not stored in the repository.

## Assignment coverage

| Assignment requirement | Implementation status |
|---|---|
| Event brief with all required fields | Implemented |
| 4–6 channel recommendations | Implemented (six channels) |
| Audience, rationale, budget, CPR, forecast | Audience, rationale, budget, CPR, and forecast are present; CPR is currently fixed rather than editable |
| Plan selection and approval | Implemented, server-validated |
| Per-channel ads, one landing page, one form | Implemented |
| Edit, regenerate, approve assets | Implemented |
| Google Search 30/90 character limits | Implemented server-side |
| Prohibited admission/outcome promise check | Implemented using a regex heuristic |
| Email-consent field requirement | Implemented server-side |
| All-assets-approved launch gate and confirmation | Implemented; launch is simulated |
| Marketing / Admissions role restriction | Implemented at UI and API levels |
| Append-only audit history | Implemented with database triggers |
| Template + optional LLM generator | Implemented; Gemini is optional and falls back to templates |
| Persistent data | SQLite locally; PostgreSQL when configured |
| At least eight meaningful tests | Implemented; 27 test executions currently pass |
| Optional natural-language chat panel | Not implemented in this version |

## License

This project is distributed under the MIT License. See [`LICENSE`](LICENSE).
