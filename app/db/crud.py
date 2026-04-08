"""
CRUD helpers — thin wrappers used by agents and API routes.
All functions are synchronous (compatible with FastAPI + SQLAlchemy sync sessions).
"""
from __future__ import annotations

from datetime import datetime
from typing import Optional

from sqlalchemy.orm import Session

from app.db.models import (
    User, Task, EmailTask, CalendarEvent,
    Note, RescuePlan, RescuePlanStep, WorkflowRun, ToolLog,
)


# ── Users ─────────────────────────────────────────────────────────────────────

def get_user(db: Session, user_id: str) -> Optional[User]:
    return db.query(User).filter(User.id == user_id).first()


def get_user_by_email(db: Session, email: str) -> Optional[User]:
    return db.query(User).filter(User.email == email).first()


def get_user_by_google_sub(db: Session, sub: str) -> Optional[User]:
    return db.query(User).filter(User.google_sub == sub).first()


def create_user(db: Session, email: str, name: str = "", google_sub: str = None, tokens: dict = None) -> User:
    user = User(email=email, name=name, google_sub=google_sub or None, google_tokens=tokens or {})
    db.add(user)
    db.commit()
    db.refresh(user)
    return user


def update_user_tokens(db: Session, user_id: str, tokens: dict) -> User:
    user = get_user(db, user_id)
    if user:
        user.google_tokens = tokens
        user.updated_at = datetime.utcnow()
        db.commit()
        db.refresh(user)
    return user


# ── Tasks ─────────────────────────────────────────────────────────────────────

def create_task(db: Session, user_id: str, **kwargs) -> Task:
    task = Task(user_id=user_id, **kwargs)
    db.add(task)
    db.commit()
    db.refresh(task)
    return task


def get_tasks(db: Session, user_id: str, status: str = None) -> list[Task]:
    q = db.query(Task).filter(Task.user_id == user_id)
    if status:
        q = q.filter(Task.status == status)
    return q.order_by(Task.due_date.asc().nullslast()).all()


def update_task_status(db: Session, task_id: str, status: str) -> Optional[Task]:
    task = db.query(Task).filter(Task.id == task_id).first()
    if task:
        task.status = status
        task.updated_at = datetime.utcnow()
        db.commit()
        db.refresh(task)
    return task


# ── Email tasks ───────────────────────────────────────────────────────────────

def upsert_email_task(db: Session, user_id: str, gmail_message_id: str, **kwargs) -> EmailTask:
    et = db.query(EmailTask).filter_by(user_id=user_id, gmail_message_id=gmail_message_id).first()
    if not et:
        et = EmailTask(user_id=user_id, gmail_message_id=gmail_message_id, **kwargs)
        db.add(et)
    else:
        for k, v in kwargs.items():
            setattr(et, k, v)
    db.commit()
    db.refresh(et)
    return et


# ── Calendar events ──────────────────────────────────────────────────────────

def upsert_calendar_event(db: Session, user_id: str, google_event_id: str, **kwargs) -> CalendarEvent:
    ev = db.query(CalendarEvent).filter_by(user_id=user_id, google_event_id=google_event_id).first()
    if not ev:
        ev = CalendarEvent(user_id=user_id, google_event_id=google_event_id, **kwargs)
        db.add(ev)
    else:
        for k, v in kwargs.items():
            setattr(ev, k, v)
    db.commit()
    db.refresh(ev)
    return ev


def get_calendar_events(db: Session, user_id: str, from_dt: datetime = None, to_dt: datetime = None):
    q = db.query(CalendarEvent).filter(CalendarEvent.user_id == user_id)
    if from_dt:
        q = q.filter(CalendarEvent.start_time >= from_dt)
    if to_dt:
        q = q.filter(CalendarEvent.end_time <= to_dt)
    return q.order_by(CalendarEvent.start_time).all()


# ── Notes ────────────────────────────────────────────────────────────────────

def upsert_note(db: Session, user_id: str, source_id: str, **kwargs) -> Note:
    note = db.query(Note).filter_by(user_id=user_id, source_id=source_id).first()
    if not note:
        note = Note(user_id=user_id, source_id=source_id, **kwargs)
        db.add(note)
    else:
        for k, v in kwargs.items():
            setattr(note, k, v)
    db.commit()
    db.refresh(note)
    return note


def get_notes(db: Session, user_id: str) -> list[Note]:
    return db.query(Note).filter(Note.user_id == user_id).order_by(Note.created_at.desc()).all()


# ── Rescue plans ──────────────────────────────────────────────────────────────

def create_rescue_plan(db: Session, user_id: str, summary: str, raw_output: dict, steps: list[dict]) -> RescuePlan:
    plan = RescuePlan(user_id=user_id, summary=summary, raw_output=raw_output)
    db.add(plan)
    db.flush()  # get plan.id before adding steps
    for s in steps:
        step = RescuePlanStep(plan_id=plan.id, **s)
        db.add(step)
    db.commit()
    db.refresh(plan)
    return plan


def get_rescue_plans(db: Session, user_id: str) -> list[RescuePlan]:
    return (
        db.query(RescuePlan)
        .filter(RescuePlan.user_id == user_id)
        .order_by(RescuePlan.created_at.desc())
        .all()
    )


def get_latest_rescue_plan(db: Session, user_id: str) -> Optional[RescuePlan]:
    return (
        db.query(RescuePlan)
        .filter(RescuePlan.user_id == user_id)
        .order_by(RescuePlan.created_at.desc())
        .first()
    )


# ── Workflow runs ─────────────────────────────────────────────────────────────

def create_workflow_run(db: Session, user_id: str, trigger: str, input_data: dict) -> WorkflowRun:
    run = WorkflowRun(user_id=user_id, trigger=trigger, input_data=input_data, status="running")
    db.add(run)
    db.commit()
    db.refresh(run)
    return run


def finish_workflow_run(db: Session, run_id: str, output_data: dict = None, error: str = None):
    run = db.query(WorkflowRun).filter(WorkflowRun.id == run_id).first()
    if run:
        run.status = "failed" if error else "success"
        run.output_data = output_data
        run.error = error
        run.finished_at = datetime.utcnow()
        db.commit()


# ── Tool logs ─────────────────────────────────────────────────────────────────

def log_tool_call(db: Session, run_id: str, tool_name: str, input_data: dict,
                  output_data: dict, status: str, latency_ms: int):
    log = ToolLog(
        run_id=run_id, tool_name=tool_name,
        input_data=input_data, output_data=output_data,
        status=status, latency_ms=latency_ms,
    )
    db.add(log)
    db.commit()
