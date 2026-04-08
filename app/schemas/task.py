from __future__ import annotations
from datetime import datetime
from typing import Optional, List
from pydantic import BaseModel


class TaskCreate(BaseModel):
    title: str
    description: Optional[str] = None
    due_date: Optional[datetime] = None
    priority: Optional[int] = 2       # 1=High 2=Medium 3=Low
    estimated_hours: Optional[float] = None
    tags: Optional[List[str]] = []
    source: Optional[str] = "manual"


class TaskOut(BaseModel):
    id: str
    user_id: str
    title: str
    description: Optional[str]
    due_date: Optional[datetime]
    priority: int
    estimated_hours: Optional[float]
    status: str
    source: str
    tags: Optional[List[str]]
    created_at: datetime

    class Config:
        from_attributes = True


class TaskIngestRequest(BaseModel):
    user_id: str
    tasks: List[TaskCreate]


class TaskIngestResponse(BaseModel):
    created: int
    tasks: List[TaskOut]
