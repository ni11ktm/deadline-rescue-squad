"""
/sync routes — trigger data sync from Google services.
"""
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from datetime import datetime

from app.db.database import get_db
from app.db import crud
from app.tools.google_calendar import GoogleCalendarTool
from app.tools.gmail_tool import GmailTool
from app.tools.google_drive import GoogleDriveTool
from app.schemas.workflow import SyncRequest, SyncResponse

router = APIRouter()

_calendar_tool = GoogleCalendarTool()
_gmail_tool    = GmailTool()
_drive_tool    = GoogleDriveTool()


@router.post("/calendar", response_model=SyncResponse)
def sync_calendar(payload: SyncRequest, db: Session = Depends(get_db)):
    user = crud.get_user(db, payload.user_id)
    if not user:
        raise HTTPException(status_code=404, detail="User not found.")

    result = _calendar_tool.list_events(payload.user_id)
    events = result.data or []

    synced = 0
    for ev in events:
        try:
            start = datetime.fromisoformat(ev["start"].replace("Z", "+00:00")) if ev.get("start") else None
            end   = datetime.fromisoformat(ev["end"].replace("Z", "+00:00")) if ev.get("end") else None
            crud.upsert_calendar_event(
                db,
                user_id=payload.user_id,
                google_event_id=ev.get("id", ev["title"]),
                title=ev.get("title"),
                description=ev.get("description"),
                start_time=start,
                end_time=end,
            )
            synced += 1
        except Exception:
            continue

    return SyncResponse(
        status="ok",
        synced_items=synced,
        details={"fallback": result.fallback, "total_fetched": len(events)},
    )


@router.post("/gmail", response_model=SyncResponse)
def sync_gmail(payload: SyncRequest, db: Session = Depends(get_db)):
    user = crud.get_user(db, payload.user_id)
    if not user:
        raise HTTPException(status_code=404, detail="User not found.")

    result = _gmail_tool.fetch_recent_emails(payload.user_id)
    emails = result.data or []

    synced = 0
    for email in emails:
        try:
            hints = _gmail_tool.extract_task_hints(email.get("body", ""))
            crud.upsert_email_task(
                db,
                user_id=payload.user_id,
                gmail_message_id=email.get("id", email["subject"]),
                subject=email.get("subject"),
                sender=email.get("sender"),
                extracted_task=email.get("snippet"),
                due_date_hint=", ".join(hints) if hints else None,
            )
            synced += 1
        except Exception:
            continue

    return SyncResponse(
        status="ok",
        synced_items=synced,
        details={"fallback": result.fallback, "total_fetched": len(emails)},
    )


@router.post("/docs", response_model=SyncResponse)
def sync_docs(payload: SyncRequest, db: Session = Depends(get_db)):
    user = crud.get_user(db, payload.user_id)
    if not user:
        raise HTTPException(status_code=404, detail="User not found.")

    docs_result = _drive_tool.list_recent_docs(payload.user_id, max_results=5)
    docs = docs_result.data or []

    synced = 0
    for doc in docs:
        content_result = _drive_tool.read_doc_content(payload.user_id, doc["id"])
        crud.upsert_note(
            db,
            user_id=payload.user_id,
            source_id=doc["id"],
            source="google_docs",
            title=doc.get("name", "Untitled"),
            content=content_result.data or doc.get("content", ""),
        )
        synced += 1

    return SyncResponse(
        status="ok",
        synced_items=synced,
        details={"fallback": docs_result.fallback, "total_fetched": len(docs)},
    )
