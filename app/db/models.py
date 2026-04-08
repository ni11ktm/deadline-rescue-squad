"""
SQLAlchemy ORM models for Deadline Rescue Squad.
All tables use UUID primary keys for Cloud SQL / PostgreSQL portability.
"""
import uuid
from datetime import datetime

from sqlalchemy import (
    Boolean, Column, DateTime, Float, ForeignKey,
    Integer, String, Text, JSON,
)
from sqlalchemy.orm import relationship

from app.db.database import Base


def _uuid():
    return str(uuid.uuid4())


# ─────────────────────────────────────────────────────────────────────────────
# Users
# ─────────────────────────────────────────────────────────────────────────────
class User(Base):
    __tablename__ = "users"

    id             = Column(String(36), primary_key=True, default=_uuid)
    email          = Column(String(320), unique=True, nullable=False, index=True)
    name           = Column(String(255))
    google_sub     = Column(String(255), unique=True, index=True)   # Google OAuth subject
    google_tokens  = Column(JSON)           # {access_token, refresh_token, expiry}
    created_at     = Column(DateTime, default=datetime.utcnow)
    updated_at     = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    tasks           = relationship("Task",          back_populates="user", cascade="all, delete")
    email_tasks     = relationship("EmailTask",     back_populates="user", cascade="all, delete")
    calendar_events = relationship("CalendarEvent", back_populates="user", cascade="all, delete")
    notes           = relationship("Note",          back_populates="user", cascade="all, delete")
    rescue_plans    = relationship("RescuePlan",    back_populates="user", cascade="all, delete")
    workflow_runs   = relationship("WorkflowRun",   back_populates="user", cascade="all, delete")


# ─────────────────────────────────────────────────────────────────────────────
# Tasks  (manually entered OR extracted by agents)
# ─────────────────────────────────────────────────────────────────────────────
class Task(Base):
    __tablename__ = "tasks"

    id          = Column(String(36), primary_key=True, default=_uuid)
    user_id     = Column(String(36), ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    title       = Column(String(512), nullable=False)
    description = Column(Text)
    due_date    = Column(DateTime)
    priority    = Column(Integer, default=2)   # 1=High, 2=Medium, 3=Low
    estimated_hours = Column(Float)
    status      = Column(String(50), default="pending")  # pending|in_progress|done|overdue
    source      = Column(String(50), default="manual")   # manual|gmail|calendar|drive|google_tasks
    source_id   = Column(String(255))           # external id from source system
    tags        = Column(JSON)                  # ["assignment","exam","meeting"]
    created_at  = Column(DateTime, default=datetime.utcnow)
    updated_at  = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    user             = relationship("User", back_populates="tasks")
    rescue_plan_steps = relationship("RescuePlanStep", back_populates="task")


# ─────────────────────────────────────────────────────────────────────────────
# Email-extracted tasks
# ─────────────────────────────────────────────────────────────────────────────
class EmailTask(Base):
    __tablename__ = "email_tasks"

    id              = Column(String(36), primary_key=True, default=_uuid)
    user_id         = Column(String(36), ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    gmail_message_id = Column(String(255), index=True)
    subject         = Column(String(512))
    sender          = Column(String(320))
    received_at     = Column(DateTime)
    extracted_task  = Column(Text)              # LLM-extracted task description
    due_date_hint   = Column(String(255))       # raw text hint from email
    priority_hint   = Column(String(50))
    processed       = Column(Boolean, default=False)
    created_at      = Column(DateTime, default=datetime.utcnow)

    user = relationship("User", back_populates="email_tasks")


# ─────────────────────────────────────────────────────────────────────────────
# Calendar events
# ─────────────────────────────────────────────────────────────────────────────
class CalendarEvent(Base):
    __tablename__ = "calendar_events"

    id               = Column(String(36), primary_key=True, default=_uuid)
    user_id          = Column(String(36), ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    google_event_id  = Column(String(255), index=True)
    title            = Column(String(512))
    description      = Column(Text)
    start_time       = Column(DateTime)
    end_time         = Column(DateTime)
    is_blocking      = Column(Boolean, default=True)  # blocks work time
    conflict_flag    = Column(Boolean, default=False)
    created_at       = Column(DateTime, default=datetime.utcnow)

    user = relationship("User", back_populates="calendar_events")


# ─────────────────────────────────────────────────────────────────────────────
# Notes / Docs context
# ─────────────────────────────────────────────────────────────────────────────
class Note(Base):
    __tablename__ = "notes"

    id          = Column(String(36), primary_key=True, default=_uuid)
    user_id     = Column(String(36), ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    source      = Column(String(50))    # google_docs | google_drive | manual
    source_id   = Column(String(255))   # Drive file id
    title       = Column(String(512))
    content     = Column(Text)
    summary     = Column(Text)          # LLM summary
    created_at  = Column(DateTime, default=datetime.utcnow)

    user = relationship("User", back_populates="notes")


# ─────────────────────────────────────────────────────────────────────────────
# Rescue plans
# ─────────────────────────────────────────────────────────────────────────────
class RescuePlan(Base):
    __tablename__ = "rescue_plans"

    id          = Column(String(36), primary_key=True, default=_uuid)
    user_id     = Column(String(36), ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    summary     = Column(Text)                  # narrative summary
    status      = Column(String(50), default="active")  # active|archived
    raw_output  = Column(JSON)                  # full LLM JSON payload
    created_at  = Column(DateTime, default=datetime.utcnow)
    updated_at  = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    user  = relationship("User", back_populates="rescue_plans")
    steps = relationship("RescuePlanStep", back_populates="plan", cascade="all, delete",
                         order_by="RescuePlanStep.day_number")


class RescuePlanStep(Base):
    __tablename__ = "rescue_plan_steps"

    id          = Column(String(36), primary_key=True, default=_uuid)
    plan_id     = Column(String(36), ForeignKey("rescue_plans.id", ondelete="CASCADE"), nullable=False)
    task_id     = Column(String(36), ForeignKey("tasks.id", ondelete="SET NULL"), nullable=True)
    day_number  = Column(Integer)               # day 1, 2, 3 …
    time_block  = Column(String(100))           # "09:00–11:00"
    action      = Column(Text)                  # what to do
    duration_hours = Column(Float)
    notes       = Column(Text)
    done        = Column(Boolean, default=False)
    created_at  = Column(DateTime, default=datetime.utcnow)

    plan = relationship("RescuePlan", back_populates="steps")
    task = relationship("Task", back_populates="rescue_plan_steps")


# ─────────────────────────────────────────────────────────────────────────────
# Workflow runs  (audit trail)
# ─────────────────────────────────────────────────────────────────────────────
class WorkflowRun(Base):
    __tablename__ = "workflow_runs"

    id          = Column(String(36), primary_key=True, default=_uuid)
    user_id     = Column(String(36), ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    trigger     = Column(String(255))           # "rescue_plan" | "calendar_sync" …
    status      = Column(String(50), default="running")  # running|success|failed
    input_data  = Column(JSON)
    output_data = Column(JSON)
    error       = Column(Text)
    started_at  = Column(DateTime, default=datetime.utcnow)
    finished_at = Column(DateTime)

    user      = relationship("User", back_populates="workflow_runs")
    tool_logs = relationship("ToolLog", back_populates="run", cascade="all, delete")


# ─────────────────────────────────────────────────────────────────────────────
# Tool execution logs
# ─────────────────────────────────────────────────────────────────────────────
class ToolLog(Base):
    __tablename__ = "tool_logs"

    id          = Column(String(36), primary_key=True, default=_uuid)
    run_id      = Column(String(36), ForeignKey("workflow_runs.id", ondelete="CASCADE"), nullable=False)
    tool_name   = Column(String(255))
    input_data  = Column(JSON)
    output_data = Column(JSON)
    status      = Column(String(50))    # success|error|fallback
    latency_ms  = Column(Integer)
    called_at   = Column(DateTime, default=datetime.utcnow)

    run = relationship("WorkflowRun", back_populates="tool_logs")
