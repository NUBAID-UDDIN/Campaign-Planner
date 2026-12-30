# Connected University campaign planner

Turn an event brief into approved, ready-to-launch campaigns. All data is fictional and launches are simulated.

## Setup (Python 3.10+, Node 20+)

```bash
python3 -m venv .venv && source .venv/bin/activate
pip install -r backend/requirements.txt
npm --prefix frontend install
npm --prefix frontend run build
uvicorn app.main:app --app-dir backend
```
Open http://localhost:8000. Run tests with `cd backend && pytest`.
For Gemini, copy `.env.example` to `.env`, add `GEMINI_API_KEY`, and add `--env-file .env` to the uvicorn command. Without a key, templates are used.

## Architecture

```
React (Vite, Tailwind) --/api, Bearer token--> FastAPI
                                          |- role dependency (401 / 403)
                                          |- main.py: gates + audit
                                          |- checks.py: compliance rules
                                          |- recommend.py: channels and CPR
                                          |- generator.py: TextGenerator
                                          |     |- TemplateGenerator
                                          |     '- LlmGenerator (falls back)
                                          '- SQLAlchemy -> SQLite
```

## Data model

| Table | Columns |
|---|---|
| campaigns | id, brief (JSON), options (JSON), status: draft, planned, launched, deleted |
| assets | id, campaign_id, kind, channel, content (JSON), status: draft, approved; variant |
| audit | id, at (UTC), user, action, campaign_id, detail |

## API

| Method and path under /api | Purpose | Gate |
|---|---|---|
| GET, POST /campaigns | list, create from brief | valid brief |
| POST /campaigns/{id}/plan | approve plan, create drafts | once; within budget |
| PUT /assets/{id} | edit | resets to draft |
| POST /assets/{id}/regenerate | new variant | resets to draft |
| POST /assets/{id}/approve | approve | passes all checks, else 422 |
| POST /campaigns/{id}/launch | simulated launch | all approved (409), confirm (400) |
| POST /login | sign in | password |
| POST /assets/{id}/fix | repair blocked copy | resets to draft |
| POST /campaigns/{id}/reset, DELETE /campaigns/{id} | reset, soft delete | not after launch |
| GET /audit | read log | marketing only |

## Key decisions

- **Server is the authority.** The UI mirrors the gates but cannot bypass them. Launch re-runs every check.
- **Audit entries commit in the same transaction** as the change, and SQLite triggers reject updates and deletes.
- **Demo authentication.** Seeded users (`maya@example.edu`, `adam@example.edu`, password `demo1234`) get an HMAC-signed, 8-hour token. The role is decided on the server. It is not production auth.
- **Delete is soft**, so history stays. Launched campaigns cannot be deleted or reset.
- **Fix for me** repairs blocked copy with fixed rules; a person still has to approve it.
- **Promise detection is a conservative regex.** It can over-flag (any "guarantee") and miss paraphrases.
- **Limits:** Google's come from the brief; other channels use house limits in `checks.py`.
- **Cost per registration** values are illustrative assumptions in `recommend.py`, not researched benchmarks. Email and organic budgets cover production.

## Deploy

Render (`render.yaml`, Blueprint) with a Neon Postgres database. Set `DATABASE_URL` to the Neon connection string; `SECRET_KEY` is generated. Without `DATABASE_URL` the app uses local SQLite.

## Build next

Real sign-in (OIDC), the plain-language chat panel with confirm buttons (not built), campaign history, migrations, LLM-assisted claim review, real ad platform integrations and measured cost per registration.
