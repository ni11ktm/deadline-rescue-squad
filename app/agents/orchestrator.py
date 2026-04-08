"""
Orchestrator Agent  (optimised — parallel execution)
─────────────────────────────────────────────────────
Pipeline (with parallelism):

  PHASE 1 (parallel):  gmail_fetch + calendar_fetch + gtasks_fetch
  PHASE 2:             TaskIntakeAgent  (needs phase-1 data)
  PHASE 3 (parallel):  NotesContextAgent + CalendarConflictAgent
  PHASE 4:             RescuePlanningAgent  (needs phase-2 + phase-3)
  PHASE 5:             ExecutionAgent + DB persist
"""
from __future__ import annotations

import logging
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import datetime
from typing import Any

from sqlalchemy.orm import Session

from app.agents.task_intake_agent import TaskIntakeAgent
from app.agents.calendar_conflict_agent import CalendarConflictAgent
from app.agents.notes_context_agent import NotesContextAgent
from app.agents.rescue_planning_agent import RescuePlanningAgent
from app.agents.execution_agent import ExecutionAgent
from app.tools.google_calendar import GoogleCalendarTool
from app.tools.gmail_tool import GmailTool
from app.tools.google_drive import GoogleDriveTool
from app.tools.google_tasks import GoogleTasksTool
from app.db import crud
from app.config import get_settings

logger = logging.getLogger(__name__)
settings = get_settings()

_calendar_tool = GoogleCalendarTool()
_gmail_tool    = GmailTool()
_drive_tool    = GoogleDriveTool()
_tasks_tool    = GoogleTasksTool()

_task_intake  = TaskIntakeAgent()
_cal_conflict = CalendarConflictAgent()
_notes_ctx    = NotesContextAgent()
_planner      = RescuePlanningAgent()
_executor     = ExecutionAgent()


def _fallback_plan(tasks: list[dict], user_message: str) -> dict:
    """
    Deterministic rescue-plan fallback when LLM fails or is rate-limited.
    Ensures the UI still gets a usable, non-empty plan for demos/submission.
    """
    selected = tasks[:5] if tasks else [{"title": "Review your top pending task", "estimated_hours": 1}]
    steps = []
    for i, t in enumerate(selected, start=1):
        duration = t.get("estimated_hours") if isinstance(t.get("estimated_hours"), (int, float)) else 1.5
        steps.append(
            {
                "day_number": i,
                "time_block": "09:00-11:00",
                "action": f"Focus on: {t.get('title', 'Important pending task')}",
                "duration_hours": max(1.0, float(duration)),
                "notes": "Fallback plan generated due to temporary AI quota/rate-limit.",
            }
        )

    critical_actions = [f"Start {s['action'].replace('Focus on: ', '')}" for s in steps[:3]]
    return {
        "summary": (
            "Fallback rescue plan generated successfully. "
            f"Prioritize these steps to recover your week. User context: {user_message[:120]}"
        ),
        "steps": steps,
        "critical_actions": critical_actions,
        "calendar_blocks_to_create": [],
    }


class Orchestrator:

    def run(self, *, user_id, user_message, db: Session,
            include_calendar=True, include_gmail=True,
            include_drive=False, create_calendar_blocks=True) -> dict:

        trace: list[dict] = []
        today = datetime.utcnow()

        def _ok(name, data):
            trace.append({"agent": name, "status": "ok", "summary": _summarise(data)})

        def _err(name, err):
            trace.append({"agent": name, "status": "error", "summary": str(err)[:120]})

        # ── DB: existing tasks ────────────────────────────────────────────────
        db_tasks = crud.get_tasks(db, user_id, status="pending")
        existing_tasks = [
            {"title": t.title,
             "due_date": t.due_date.isoformat() if t.due_date else None,
             "priority": t.priority, "estimated_hours": t.estimated_hours,
             "tags": t.tags or [], "source": t.source, "id": t.id}
            for t in db_tasks
        ]

        # ── PHASE 1: parallel data fetches (no LLM) ───────────────────────────
        raw_inputs     = [{"source": "manual", "content": user_message}]
        calendar_events = []
        notes          = []

        def _fetch_gmail():
            if not include_gmail:
                return []
            r = _gmail_tool.fetch_recent_emails(user_id)
            _ok("gmail_fetch", f"{len(r.data or [])} emails (fallback={r.fallback})")
            return [{"source": "gmail", "content": f"{e['subject']}\n{e['body']}"}
                    for e in (r.data or [])]

        def _fetch_calendar():
            if not include_calendar:
                return []
            r = _calendar_tool.list_events(user_id)
            _ok("calendar_fetch", f"{len(r.data or [])} events (fallback={r.fallback})")
            return r.data or []

        def _fetch_gtasks():
            r = _tasks_tool.list_tasks(user_id)
            _ok("gtasks_fetch", f"{len(r.data or [])} tasks")
            return [{"source": "google_tasks",
                     "content": f"{t['title']} — due:{t.get('due','?')}"}
                    for t in (r.data or [])]

        def _fetch_drive():
            if not include_drive:
                return []
            docs_r = _drive_tool.list_recent_docs(user_id)
            result = []
            for doc in (docs_r.data or []):
                c = _drive_tool.read_doc_content(user_id, doc["id"])
                result.append({"source": "google_docs",
                                "title": doc.get("name", ""),
                                "content": c.data or doc.get("content", "")})
            _ok("drive_fetch", f"{len(result)} docs")
            return result

        with ThreadPoolExecutor(max_workers=4) as pool:
            f_gmail    = pool.submit(_fetch_gmail)
            f_calendar = pool.submit(_fetch_calendar)
            f_gtasks   = pool.submit(_fetch_gtasks)
            f_drive    = pool.submit(_fetch_drive)

            raw_inputs    += f_gmail.result()
            calendar_events = f_calendar.result()
            raw_inputs    += f_gtasks.result()
            notes           = f_drive.result()

        # ── PHASE 2: TaskIntakeAgent (LLM #1) ────────────────────────────────
        try:
            parsed = _task_intake.run(raw_inputs, today=today)
            existing_titles = {t["title"].lower() for t in existing_tasks}
            new_tasks = [t for t in parsed if t["title"].lower() not in existing_titles]
            all_tasks = existing_tasks + new_tasks
            _ok("task_intake_agent", f"Parsed {len(parsed)}; {len(new_tasks)} new")
            # Persist
            for t in new_tasks:
                try:
                    due = None
                    if t.get("due_date"):
                        try:
                            due = datetime.fromisoformat(t["due_date"].replace("Z", "+00:00"))
                        except Exception:
                            pass
                    crud.create_task(db, user_id=user_id, title=t["title"],
                                     description=t.get("description"), due_date=due,
                                     priority=t.get("priority", 2),
                                     estimated_hours=t.get("estimated_hours"),
                                     tags=t.get("tags", []), source=t.get("source", "manual"))
                except Exception:
                    pass
        except Exception as exc:
            _err("task_intake_agent", exc)
            all_tasks = existing_tasks

        # ── PHASE 3: NotesContext then CalendarConflict (sequential — avoids RPM cap)
        import time as _time
        notes_context    = {"extracted_tasks": [], "deadline_hints": [],
                            "priority_signals": [], "context_summary": ""}
        calendar_analysis = {"conflicts": [], "free_blocks": [],
                             "feasibility": "at_risk", "recommendations": []}

        try:
            notes_context = _notes_ctx.run(notes)
            _ok("notes_context_agent", notes_context.get("context_summary", "")[:80])
        except Exception as exc:
            _err("notes_context_agent", exc)

        _time.sleep(max(0, settings.ORCHESTRATOR_LLM_GAP_SECONDS))

        try:
            calendar_analysis = _cal_conflict.run(calendar_events, all_tasks)
            _ok("calendar_conflict_agent",
                f"Feasibility: {calendar_analysis.get('feasibility', '?')}")
        except Exception as exc:
            _err("calendar_conflict_agent", exc)

        _time.sleep(max(0, settings.ORCHESTRATOR_LLM_GAP_SECONDS))

        # ── PHASE 4: RescuePlanningAgent (LLM #4) ────────────────────────────
        try:
            plan_raw = _planner.run(
                tasks=all_tasks, calendar_analysis=calendar_analysis,
                notes_context=notes_context, user_message=user_message, today=today)
            if plan_raw.get("steps"):
                _ok("rescue_planning_agent", plan_raw.get("summary", "")[:80])
            else:
                _err("rescue_planning_agent", "LLM returned empty plan (rate limit or quota)")
                plan_raw = _fallback_plan(all_tasks, user_message)
                _ok("rescue_planning_fallback", f"{len(plan_raw.get('steps', []))} fallback steps")
        except Exception as exc:
            _err("rescue_planning_agent", exc)
            plan_raw = _fallback_plan(all_tasks, user_message)
            _ok("rescue_planning_fallback", f"{len(plan_raw.get('steps', []))} fallback steps")

        # ── PHASE 5: Persist + ExecutionAgent ─────────────────────────────────
        steps_db = [
            {"day_number": s.get("day_number", i + 1),
             "time_block": s.get("time_block"),
             "action": s.get("action", ""),
             "duration_hours": s.get("duration_hours"),
             "notes": s.get("notes")}
            for i, s in enumerate(plan_raw.get("steps", []))
        ]
        saved_plan = crud.create_rescue_plan(
            db, user_id=user_id, summary=plan_raw.get("summary", ""),
            raw_output=plan_raw, steps=steps_db)

        try:
            exec_result = _executor.run(plan_raw, user_id=user_id,
                                        create_calendar_events=create_calendar_blocks)
            _ok("execution_agent",
                f"{len(exec_result['calendar_events_created'])} cal blocks, "
                f"{len(exec_result['tasks_created'])} tasks created")
        except Exception as exc:
            _err("execution_agent", exc)
            exec_result = {"calendar_events_created": [], "tasks_created": [],
                           "summary_text": "", "errors": []}

        return {"plan_id": saved_plan.id, "plan": saved_plan,
                "plan_raw": plan_raw, "exec_result": exec_result, "trace": trace}


def _summarise(data: Any) -> str:
    if isinstance(data, str):   return data[:120]
    if isinstance(data, dict):  return str(data)[:120]
    if isinstance(data, list):  return f"{len(data)} items"
    return str(data)[:120]
