<div align="center">

# 🎓 Connected University · Campaign Planner

**Turn an event brief into checked, human-approved, ready-to-launch admissions campaigns.**

[**Live demo ↗**](https://campaign-planner-3mu7.onrender.com/) · [**API docs ↗**](https://campaign-planner-3mu7.onrender.com/docs) · [**Source**](https://github.com/NUBAID-UDDIN/Campaign-Planner)

![Python](https://img.shields.io/badge/FastAPI-Python_3.10+-009688?logo=fastapi&logoColor=white)
![React](https://img.shields.io/badge/React_18-Vite_+_Tailwind-61DAFB?logo=react&logoColor=black)
![Database](https://img.shields.io/badge/SQLite_|_PostgreSQL-4169E1?logo=postgresql&logoColor=white)
![Tests](https://img.shields.io/badge/tests-30_passing-success)


</div>

---

## ✨ What it does

`Brief` → `Recommendations` → `Drafts` → `Checks` → `Approval` → `Launch`

| Step | What happens |
|---|---|
| **Brief** | Event type, program, title, date and time, audience, registration goal, paid budget |
| **Recommend** | Six channels with audience, reason, editable budget and estimated registrations, compared with the goal |
| **Draft** | One ad per selected channel, a landing page and a registration form |
| **Review** | Approve, edit, regenerate, or use **Fix for me** on blocked copy |
| **Launch** | Unlocks only when every asset is approved, then asks for confirmation |
| **Chat** | Runs the same flow from plain language, with a confirm button before every approval and launch |
| **Audit** | Records who did what, and when |

## 🚀 Try it in two minutes

| Demo account | Password | Access |
|---|---|---|
| `maya@example.edu` (Marketing) | `demo1234` | Full planner |
| `adam@example.edu` (Admissions advisor) | `demo1234` | Blocked in the UI and API (403) |

> The demo runs on a free plan, so the first visit can take up to a minute.

1. Sign in as Maya, choose **Fill sample brief**, then **Get recommendations**.
2. Select Google Search, Meta, Retargeting and Email: **105 of 100** registrations for **$3,000 of $4,000**.
3. Approve the plan.
4. Edit the Google headline to `Study the Online MBA at CU today` (32 characters). It moves to **Blocked**.
5. Click **Fix for me**, approve every draft and launch.
6. Open the activity log, then sign in as Adam.

**Or use the chat planner:** `Plan a webinar for the Online MBA on Jan 14 with $4,000`

## ⚡ Setup

Needs Git, Python 3.10+ and Node.js 20+.

```bash
git clone https://github.com/NUBAID-UDDIN/Campaign-Planner.git ; cd Campaign-Planner
python3 -m venv .venv ; source .venv/bin/activate
pip install -r backend/requirements.txt
npm --prefix frontend ci ; npm --prefix frontend run build
uvicorn app.main:app --app-dir backend
```

Open **http://localhost:8000**. On Windows PowerShell, replace line 2 with `py -m venv .venv ; .\.venv\Scripts\Activate.ps1`.

**Optional settings:** copy `.env.example` to `.env` and add `--env-file .env` to the last command.

| Variable | Purpose | If empty |
|---|---|---|
| `GEMINI_API_KEY` | Gemini copy generation | Offline templates |
| `GEMINI_MODEL` | Model override | `gemini-3.5-flash-lite` |
| `DATABASE_URL` | PostgreSQL connection | Local SQLite |
| `SECRET_KEY` | Signs login tokens | Random on each start |

**Tests:** `cd backend` then `python -m pytest -q`. The 30 cases cover content checks, approval and launch gates, role access, audit protection, Gemini fallback, chat parsing, fix, reset and delete.

## 🏗️ Architecture

```mermaid
flowchart LR
    UI["React app<br/>planner + chat"] -->|"/api + token"| API["FastAPI<br/>roles · gates · audit"]
    API --> CHECKS["checks.py<br/>compliance rules"]
    API --> GEN["TextGenerator"]
    GEN --> T["TemplateGenerator"]
    GEN --> L["LlmGenerator (Gemini)"]
    L -. on failure .-> T
    API --> DB[("SQLite / Neon Postgres")]
```

```text
backend/app/     main · auth · checks · fix · chat · recommend · generator · db
backend/tests/   test_app.py
frontend/src/    App · Login · Brief · Plan · Asset · Preview · Chat · Stats
render.yaml      one Render service for API and UI
```

## 🗃️ Data model

```mermaid
erDiagram
    CAMPAIGNS ||--o{ ASSETS : has
    CAMPAIGNS ||--o{ AUDIT : "is logged in"
    CAMPAIGNS {
        int id PK
        json brief
        json options
        string status "draft, planned, launched, deleted"
    }
    ASSETS {
        int id PK
        int campaign_id FK
        string kind "ad, landing, form"
        string channel
        json content
        string status "draft, approved"
        int variant
    }
    AUDIT {
        int id PK
        string at "UTC"
        string user
        string action
        int campaign_id
        string detail
    }
```

## 🛡️ Rules enforced on the server

| Rule | Behaviour |
|---|---|
| Google Search limits | Headline ≤ 30, description ≤ 90 |
| Promises | Admission or outcome claims are blocked |
| Consent | The form needs an email-consent checkbox |
| Changes | Editing, regenerating or fixing removes approval |
| Launch | All assets approved and passing, plus `confirm: true` |
| Roles | Every planner route requires the Marketing role |

Limits for other channels are house limits set in `checks.py`.

<details>
<summary><b>API reference</b></summary>

| Method and path (under `/api`) | Purpose |
|---|---|
| `POST /login` | Get a signed token |
| `GET, POST /campaigns` | List campaigns, create from a brief |
| `POST /campaigns/{id}/plan` | Approve the plan and generate drafts |
| `PUT /assets/{id}` | Edit a draft |
| `POST /assets/{id}/regenerate` · `/fix` · `/approve` | Review actions |
| `POST /campaigns/{id}/launch` | Simulated launch |
| `POST /campaigns/{id}/reset` · `DELETE /campaigns/{id}` | Reset or delete before launch |
| `POST /chat` | Read a plain-language request into a brief |
| `GET /audit` | Activity log |

</details>

## 🧠 Key decisions

- **The server is the authority.** Disabled buttons are a convenience; the API repeats every check.
- **AI drafts, people approve.** Model output passes the same checks as typed text. Consent wording is never model-written.
- **One generator interface.** Templates work offline and take over if Gemini fails.
- **Chat cannot bypass gates.** A rule-based parser only fills the brief. Actions use the normal API after a button click.
- **History is protected.** Each change and its audit entry are saved together, database triggers reject log edits, and deletion is soft.
- **Costs per registration are assumptions**, set per channel in `recommend.py`. They are not market benchmarks.
- **Hosted data lives in Neon**, because Render's free filesystem is temporary.

## ☁️ Deployment

In Render choose **New → Blueprint**, select this repository, then set `DATABASE_URL` (Neon connection string) and `GEMINI_API_KEY`. `render.yaml` handles the build, start command and `SECRET_KEY`.

## 🔭 Limitations and next steps

| Today | Next |
|---|---|
| Shared demo password | Real accounts or single sign-on, rate limiting |
| No protection against simultaneous edits | Version numbers or row locking |
| Tables created at startup | Alembic migrations |
| Pattern-based promise check and chat parser | LLM-assisted review and parsing |
| API tests only | End-to-end browser tests |
| Simulated launch | Ad platform integrations and measured costs |

## 🤖 AI usage

I used three AI assistants—Claude, ChatGPT, and Gemini—to plan features and build the project UI, discussing my ideas with them throughout. Most of the frontend was generated by AI, while the backend coding and AI/ML components reflect my primary contributions. Generated campaign copy is always treated as a draft that a person must approve.

## 📄 License

[MIT](LICENSE)
