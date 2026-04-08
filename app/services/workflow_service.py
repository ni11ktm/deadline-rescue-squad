"""
Workflow Service
────────────────
Thin coordinator between the FastAPI route and the Orchestrator.
Handles workflow_run DB records (audit trail) around orchestration.
"""
from __future__ import annotations

import logging
from datetime import datetime

from sqlalchemy.orm import Session

from app.agents.orchestrator import Orchestrator
from app.db import crud

logger = logging.getLogger(__name__)
_orchestrator = Orchestrator()


def run_rescue_plan(
    *,
    user_id: str,
    user_message: str,
    db: Session,
    include_calendar: bool = True,
    include_gmail: bool = True,
    include_drive: bool = False,
) -> dict:
    """
    Runs the full rescue-plan workflow.
    Returns result dict; stores WorkflowRun record for audit.
    """
    run = crud.create_workflow_run(
        db,
        user_id=user_id,
        trigger="rescue_plan",
        input_data={"user_message": user_message},
    )

    try:
        result = _orchestrator.run(
            user_id=user_id,
            user_message=user_message,
            db=db,
            include_calendar=include_calendar,
            include_gmail=include_gmail,
            include_drive=include_drive,
        )
        crud.finish_workflow_run(db, run.id, output_data={"plan_id": result["plan_id"]})
        result["workflow_run_id"] = run.id
        return result

    except Exception as exc:
        crud.finish_workflow_run(db, run.id, error=str(exc))
        logger.error("[WorkflowService] rescue_plan failed: %s", exc, exc_info=True)
        raise
