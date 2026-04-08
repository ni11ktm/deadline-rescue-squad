# Deadline Rescue Squad — PPT Content Plan
## (Copy each section into your slide deck)

---

### SLIDE 1 — Title
**Title:** Deadline Rescue Squad  
**Tagline:** Your AI-powered emergency response team for deadline overload  
**Presenter:** [Your Name]  
**Date:** [Hackathon Date]

---

### SLIDE 2 — The Problem
**Headline:** Deadline overload is real — and getting worse

- Students and professionals manage 10–20 tasks simultaneously
- Calendar, email, notes, and task apps all live in silos
- Generic to-do apps can't read your calendar or emails
- Result: missed deadlines, all-nighters, and burnout

**Stat (optional):** 73% of students report deadline-related anxiety  
**Visual:** Overwhelmed person surrounded by apps, emails, calendars

---

### SLIDE 3 — The Solution
**Headline:** Deadline Rescue Squad — one message, complete rescue plan

> *"I have two assignments, an exam, and a meeting this week. Help me."*
>
> → Agents analyse your calendar, Gmail, and notes  
> → Conflicts detected, free blocks found  
> → Day-by-day rescue plan generated  
> → Calendar blocks + Google Tasks created automatically

**Visual:** Before (chaos) vs After (clean day-by-day plan)

---

### SLIDE 4 — Architecture

```
User Request
     ↓
FastAPI API (Cloud Run)
     ↓
Orchestrator Agent
     ↓
┌─────────────┬──────────────┬──────────────┬──────────────┐
│ Task Intake │ Cal Conflict │ Notes Context│ Rescue Planner│
│   Agent     │    Agent     │    Agent     │    Agent      │
└─────────────┴──────────────┴──────────────┴──────────────┘
     ↓
Execution Agent → Calendar Blocks + Google Tasks
     ↓
SQLite / Cloud SQL DB → API Response
```

**Key point:** 6 agents, 4 Google APIs, 1 coherent plan

---

### SLIDE 5 — The 6 Agents
| Agent | What It Does |
|---|---|
| Orchestrator | Coordinates the full pipeline |
| Task Intake | Parses tasks from message, Gmail, Google Tasks |
| Calendar Conflict | Detects clashes, maps free time |
| Notes Context | Extracts deadlines from Google Docs |
| Rescue Planning | Generates the day-by-day plan via Gemini |
| Execution | Creates calendar blocks & tasks |

---

### SLIDE 6 — Google Integrations
| API | Live Capability |
|---|---|
| Google Calendar | Read events → detect conflicts → create focus blocks |
| Gmail | Scan emails → extract hidden deadlines |
| Google Drive | Read study notes and project docs |
| Google Tasks | List + create action items |

**Auth:** Google OAuth 2.0 (offline access + refresh tokens)  
**Fallback:** Realistic mock data when credentials not configured

---

### SLIDE 7 — Live Workflow Demo
**Step-by-step:**
1. `POST /users/register` → get user ID
2. `POST /tasks/ingest` → seed 3 tasks
3. `POST /sync/calendar` → sync events (live or mock)
4. `POST /workflow/rescue-plan` → **6-agent pipeline fires**
5. Response: summary + day-by-day steps + agent trace
6. `GET /plans/{user_id}/latest` → retrieve plan

**Show:** Swagger UI at `/docs` OR cURL demo

---

### SLIDE 8 — Sample Output
```json
{
  "summary": "You have 3 critical tasks due this week with 17h of work needed.
               Monday's meeting is your first deadline...",
  "feasibility": "tight",
  "critical_actions": [
    "Finish project slides by Sunday night",
    "Start CS501 Assignment 3 — Day 1 target: problems 1 and 2",
    "Block Wednesday 9am-12pm for exam prep"
  ],
  "steps": [
    {"day": 1, "block": "09:00–12:00", "action": "Project slides — draft structure", "hours": 3},
    {"day": 1, "block": "14:00–16:00", "action": "CS501 Assignment — Problem 1", "hours": 2},
    ...
  ]
}
```

---

### SLIDE 9 — Deployment
- **Google Cloud Run** — serverless, scales to zero, HTTPS out of the box
- **Docker** — reproducible build from Dockerfile
- **SQLite** for Colab/local; **Cloud SQL PostgreSQL** for production
- **Cloud Secret Manager** for API keys in production
- Health check at `/health` for Cloud Run probe

**Live URL:** `https://YOUR-SERVICE.a.run.app`

---

### SLIDE 10 — Impact & Differentiation
**Why this is different:**
- Not a chatbot — a structured multi-agent workflow
- Not a to-do app — it reads your real schedule
- Not a demo with fake data — real Google API integrations
- Agent trace shows the reasoning chain (observability)

**Who benefits:** Students, knowledge workers, project managers  
**Scale:** Works with any Google Workspace user

---

### SLIDE 11 — Future Work
- Google Sheets integration (grade/deadline tracking)
- Proactive re-planning when calendar changes (webhook trigger)
- Slack / WhatsApp notification delivery
- Mobile-friendly frontend
- Team-level deadline management (shared calendar analysis)
- Fine-tuned planning model on real scheduling data

---

### SLIDE 12 — Thank You
**Try it:**  
`curl https://YOUR-SERVICE.a.run.app/health`

**Repo:** `github.com/YOUR_ORG/deadline-rescue-squad`  
**Demo video:** `youtu.be/YOUR_DEMO_LINK`

*"Rescue your deadlines — one plan at a time."*
