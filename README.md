# Deadline Rescue Squad 🚨

> **Multi-agent AI productivity assistant** that analyses your tasks, Google Calendar, Gmail and Drive, then generates a personalised day-by-day rescue plan to help you recover from deadline overload.

---

## Live Demo
| Resource | Link |
|---|---|
| Cloud Run API | `https://YOUR-SERVICE.a.run.app` |
| API Docs (Swagger) | `https://YOUR-SERVICE.a.run.app/docs` |
| GitHub Repo | `https://github.com/YOUR_ORG/deadline-rescue-squad` |
| Demo Video | `https://youtu.be/YOUR_DEMO_LINK` |

---

## Problem
Students and professionals routinely face **deadline overload** — multiple assignments, exams, meetings, and emails all converging at once. Generic to-do apps don't help because they can't:
- Read your calendar and find free time
- Scan your emails for hidden deadlines
- Generate a realistic, day-by-day plan that fits your actual schedule

---

## Solution Architecture

```
User Request
     │
     ▼
┌─────────────────────────────────────────────────────────────────┐
│                     FastAPI Backend (Cloud Run)                 │
│                                                                 │
│  POST /workflow/rescue-plan                                     │
│         │                                                       │
│         ▼                                                       │
│  ┌──────────────────────────────────────────────────────────┐   │
│  │                   ORCHESTRATOR AGENT                     │   │
│  │  Coordinates the full multi-agent pipeline               │   │
│  └──────┬───────────┬──────────────┬────────────┬───────────┘   │
│         │           │              │            │               │
│         ▼           ▼              ▼            ▼               │
│  ┌────────────┐ ┌──────────┐ ┌──────────┐ ┌──────────────┐     │
│  │  Task      │ │ Calendar │ │  Notes   │ │   Rescue     │     │
│  │  Intake    │ │ Conflict │ │ Context  │ │   Planning   │     │
│  │  Agent     │ │  Agent   │ │  Agent   │ │   Agent      │     │
│  └─────┬──────┘ └────┬─────┘ └────┬─────┘ └──────┬───────┘     │
│        │             │            │               │             │
│        └─────────────┴────────────┴───────────────┘             │
│                               │                                 │
│                               ▼                                 │
│                    ┌──────────────────┐                         │
│                    │ Execution Agent  │                         │
│                    │ (Calendar blocks │                         │
│                    │  + Tasks create) │                         │
│                    └──────────────────┘                         │
│                                                                 │
│  ┌──────────────────────────────────────────────────────────┐   │
│  │                    Tool Adapters                         │   │
│  │  Google Calendar │ Gmail │ Drive/Docs │ Google Tasks     │   │
│  └──────────────────────────────────────────────────────────┘   │
│                                                                 │
│  ┌──────────────────────────────────────────────────────────┐   │
│  │           SQLite (dev) / Cloud SQL PostgreSQL (prod)     │   │
│  │  users │ tasks │ calendar_events │ rescue_plans │ logs   │   │
│  └──────────────────────────────────────────────────────────┘   │
└─────────────────────────────────────────────────────────────────┘
```

---

## Agents

| Agent | Role |
|---|---|
| **Orchestrator** | Coordinates the full pipeline; manages tool calls and agent sequencing |
| **Task Intake Agent** | Parses raw task data from multiple sources via Gemini LLM |
| **Calendar Conflict Agent** | Detects scheduling conflicts; maps available free time blocks |
| **Notes Context Agent** | Extracts deadline hints and priority signals from Google Docs and emails |
| **Rescue Planning Agent** | Synthesises all context into a day-by-day rescue plan |
| **Execution Agent** | Creates Google Calendar blocks and Google Tasks from the plan |

---

## Google Integrations

| Service | What It Does | API |
|---|---|---|
| Google Calendar | Read events, detect free blocks, create focus blocks | `calendar.v3` |
| Gmail | Scan recent emails for deadlines and action items | `gmail.v1` |
| Google Drive / Docs | Read study notes and project docs for context | `drive.v3` |
| Google Tasks | List pending tasks; create action items from plan | `tasks.v1` |

**Auth:** Google OAuth 2.0 with offline access (refresh token).

---

## API Endpoints

| Method | Endpoint | Description |
|---|---|---|
| `GET` | `/health` | Health check |
| `POST` | `/users/register` | Register user |
| `GET` | `/auth/google/login` | Get OAuth URL |
| `POST` | `/auth/google/callback` | Exchange code for tokens |
| `POST` | `/sync/calendar` | Sync calendar events |
| `POST` | `/sync/gmail` | Sync Gmail emails |
| `POST` | `/sync/docs` | Sync Google Drive docs |
| `POST` | `/tasks/ingest` | Manually ingest tasks |
| `POST` | `/workflow/rescue-plan` | **Run full agent workflow** |
| `GET` | `/plans/{user_id}` | List all plans |
| `GET` | `/plans/{user_id}/latest` | Get latest plan |

---

## Quick Start (Local)

```bash
# 1. Clone
git clone https://github.com/YOUR_ORG/deadline-rescue-squad
cd deadline-rescue-squad

# 2. Create virtual environment
python -m venv .venv && source .venv/bin/activate  # Windows: .venv\Scripts\activate

# 3. Install dependencies
pip install -r requirements.txt

# 4. Configure environment
cp .env.example .env
# Edit .env — add GOOGLE_API_KEY, GOOGLE_CLIENT_ID, GOOGLE_CLIENT_SECRET

# 5. Run
uvicorn app.main:app --reload --port 8000

# 6. Open docs
open http://localhost:8000/docs
```

---

## Google Colab

Open `deadline_rescue_colab.ipynb` in Google Colab.  The notebook handles:
- Package installation
- OAuth credential setup
- Database initialisation
- FastAPI + ngrok public URL
- Live demo requests

---

## Cloud Run Deployment

```bash
# 1. Build & push Docker image
gcloud builds submit --tag gcr.io/YOUR_PROJECT/deadline-rescue-squad

# 2. Deploy to Cloud Run
gcloud run deploy deadline-rescue-squad \
  --image gcr.io/YOUR_PROJECT/deadline-rescue-squad \
  --platform managed \
  --region us-central1 \
  --allow-unauthenticated \
  --set-env-vars "GOOGLE_API_KEY=your-google-ai-studio-key" \
  --set-env-vars "GOOGLE_CLIENT_ID=..." \
  --set-env-vars "GOOGLE_CLIENT_SECRET=..." \
  --set-env-vars "DATABASE_URL=postgresql+psycopg2://..." \
  --port 8080
```

For production, use **Cloud Secret Manager** instead of env vars for secrets.

---

## Environment Variables

| Variable | Required | Description |
|---|---|---|
| `GOOGLE_API_KEY` | ✅ | Google AI Studio API key |
| `GOOGLE_CLIENT_ID` | ✅ | OAuth client ID |
| `GOOGLE_CLIENT_SECRET` | ✅ | OAuth client secret |
| `GOOGLE_REDIRECT_URI` | ✅ | OAuth redirect URI |
| `DATABASE_URL` | ✅ | SQLite or PostgreSQL URL |
| `SECRET_KEY` | ✅ | App secret key |
| `GEMINI_MODEL` | | Default: `gemini-1.5-flash` |
| `CALENDAR_DAYS_AHEAD` | | Default: `7` |

---

## Repository Structure

```
deadline-rescue-squad/
├── app/
│   ├── main.py                  # FastAPI entry point
│   ├── config.py                # Settings (pydantic-settings)
│   ├── agents/
│   │   ├── orchestrator.py      # Primary coordinator
│   │   ├── task_intake_agent.py
│   │   ├── calendar_conflict_agent.py
│   │   ├── notes_context_agent.py
│   │   ├── rescue_planning_agent.py
│   │   └── execution_agent.py
│   ├── tools/
│   │   ├── base.py              # ToolResult base class
│   │   ├── google_auth.py       # OAuth helper
│   │   ├── google_calendar.py
│   │   ├── gmail_tool.py
│   │   ├── google_drive.py
│   │   ├── google_tasks.py
│   │   └── notification_tool.py
│   ├── db/
│   │   ├── database.py          # Engine + session factory
│   │   ├── models.py            # SQLAlchemy ORM models
│   │   └── crud.py              # DB operations
│   ├── schemas/                 # Pydantic request/response models
│   ├── services/
│   │   ├── llm_service.py       # Gemini API wrapper
│   │   ├── workflow_service.py
│   │   └── auth_service.py
│   └── api/                     # FastAPI routers
├── demo_assets/
│   ├── sample_request.json
│   └── curl_demo.sh
├── slides/                      # PPT content (see SLIDES.md)
├── deadline_rescue_colab.ipynb  # Google Colab notebook
├── Dockerfile
├── requirements.txt
├── .env.example
└── README.md
```

---

## Demo Scenario

> *"I have two assignments due this week, one project meeting, and exam preparation. I'm totally overloaded. Help me recover my week."*

1. User registers → gets `user_id`
2. Tasks ingested (manual + Gmail scan)
3. Calendar synced → conflicts detected
4. `POST /workflow/rescue-plan` fires the full 6-agent pipeline
5. Response: day-by-day plan + calendar blocks created + Google Tasks created

---

## Hackathon Submission Checklist

- [x] Primary orchestrator agent + 5 sub-agents
- [x] SQLite DB (dev) / PostgreSQL-ready (prod)
- [x] Google Calendar, Gmail, Drive, Tasks integrations
- [x] Multi-step workflow with agent coordination
- [x] FastAPI REST API
- [x] Docker + Cloud Run deployment
- [x] Agent trace / observability in API response
- [x] Graceful fallback to mock data when OAuth not configured

---

## Tech Stack

- **Backend:** Python 3.11, FastAPI, SQLAlchemy
- **LLM:** Google Gemini (`gemini-1.5-flash`)
- **Google:** Calendar, Gmail, Drive, Tasks APIs via `google-api-python-client`
- **Database:** SQLite (dev) → PostgreSQL / Cloud SQL (prod)
- **Deployment:** Docker, Google Cloud Run
