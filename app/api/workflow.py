"""
/workflow routes — the primary agent orchestration trigger.
"""
import logging
from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import JSONResponse
from sqlalchemy.orm import Session

from app.db.database import get_db
from app.db import crud
from app.schemas.workflow import RescuePlanRequest
from app.services.workflow_service import run_rescue_plan

router = APIRouter()
logger = logging.getLogger(__name__)


def _plan_to_dict(plan_orm) -> dict:
    """Convert ORM RescuePlan to plain dict — avoids lazy-load issues."""
    try:
        steps = [
            {
                "id": s.id,
                "day_number": s.day_number or 1,
                "time_block": s.time_block,
                "action": s.action or "",
                "duration_hours": s.duration_hours,
                "notes": s.notes,
                "done": bool(s.done),
            }
            for s in (plan_orm.steps or [])
        ]
    except Exception:
        steps = []

    return {
        "id": plan_orm.id,
        "user_id": plan_orm.user_id,
        "summary": plan_orm.summary or "",
        "status": plan_orm.status or "active",
        "steps": steps,
        "created_at": plan_orm.created_at.isoformat() if plan_orm.created_at else None,
    }


@router.post("/rescue-plan")
def rescue_plan(payload: RescuePlanRequest, db: Session = Depends(get_db)):
    """
    PRIMARY ENDPOINT — triggers the full multi-agent rescue-plan workflow.

    The orchestrator will:
      1. Parse tasks from message + Google sources
      2. Analyse calendar conflicts
      3. Read notes/docs context
      4. Generate a day-by-day rescue plan
      5. Create calendar blocks & Google Tasks
      6. Return the plan + agent trace
    """
    try:
        user = crud.get_user(db, payload.user_id)
        if not user:
            return JSONResponse(
                status_code=404,
                content={"detail": "User not found. Register first via POST /users/register"}
            )

        result = run_rescue_plan(
            user_id=payload.user_id,
            user_message=payload.user_message,
            db=db,
            include_calendar=payload.include_calendar,
            include_gmail=payload.include_gmail,
            include_drive=payload.include_drive,
        )

        plan_dict = _plan_to_dict(result["plan"])

        return JSONResponse(content={
            "workflow_run_id": result.get("workflow_run_id", ""),
            "status": "success",
            "plan": plan_dict,
            "agent_trace": result.get("trace", []),
            "error": None,
        })

    except Exception as exc:
        logger.error("[workflow/rescue-plan] Unhandled error: %s", exc, exc_info=True)
        return JSONResponse(
            status_code=500,
            content={"detail": str(exc), "status": "error", "plan": None, "agent_trace": [], "error": str(exc)}
        )
