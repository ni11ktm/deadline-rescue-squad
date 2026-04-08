from __future__ import annotations
from typing import Optional, List
from pydantic import BaseModel
from app.schemas.plan import RescuePlanOut


class RescuePlanRequest(BaseModel):
    user_id: str
    user_message: str                   # free-text from the user
    include_calendar: bool = True
    include_gmail: bool = True
    include_drive: bool = False


class RescuePlanResponse(BaseModel):
    workflow_run_id: str
    status: str
    plan: Optional[RescuePlanOut]
    agent_trace: Optional[List[dict]] = []
    error: Optional[str] = None


class SyncRequest(BaseModel):
    user_id: str


class SyncResponse(BaseModel):
    status: str
    synced_items: int
    details: Optional[dict] = {}
