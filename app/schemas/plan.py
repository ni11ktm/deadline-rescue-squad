from __future__ import annotations
from datetime import datetime
from typing import Optional, List
from pydantic import BaseModel


class PlanStepOut(BaseModel):
    id: str
    day_number: int
    time_block: Optional[str]
    action: str
    duration_hours: Optional[float]
    notes: Optional[str]
    done: bool

    class Config:
        from_attributes = True


class RescuePlanOut(BaseModel):
    id: str
    user_id: str
    summary: str
    status: str
    steps: List[PlanStepOut]
    created_at: datetime

    class Config:
        from_attributes = True
