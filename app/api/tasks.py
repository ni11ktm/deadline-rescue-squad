"""
/tasks routes.
"""
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.db.database import get_db
from app.db import crud
from app.schemas.task import TaskIngestRequest, TaskIngestResponse, TaskOut

router = APIRouter()


@router.post("/ingest", response_model=TaskIngestResponse, status_code=201)
def ingest_tasks(payload: TaskIngestRequest, db: Session = Depends(get_db)):
    """Bulk-ingest manually provided tasks for a user."""
    user = crud.get_user(db, payload.user_id)
    if not user:
        raise HTTPException(status_code=404, detail="User not found.")

    created = []
    for t in payload.tasks:
        task = crud.create_task(
            db,
            user_id=payload.user_id,
            title=t.title,
            description=t.description,
            due_date=t.due_date,
            priority=t.priority,
            estimated_hours=t.estimated_hours,
            tags=t.tags,
            source=t.source or "manual",
        )
        created.append(task)

    return TaskIngestResponse(created=len(created), tasks=created)


@router.get("/{user_id}", response_model=list[TaskOut])
def list_tasks(user_id: str, status: str = None, db: Session = Depends(get_db)):
    user = crud.get_user(db, user_id)
    if not user:
        raise HTTPException(status_code=404, detail="User not found.")
    return crud.get_tasks(db, user_id, status=status)
