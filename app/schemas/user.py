from __future__ import annotations
from datetime import datetime
from typing import Optional
from pydantic import BaseModel


class UserCreate(BaseModel):
    email: str
    name: Optional[str] = ""


class UserOut(BaseModel):
    id: str
    email: str
    name: Optional[str]
    created_at: datetime

    class Config:
        from_attributes = True


class GoogleAuthCallback(BaseModel):
    code: str
    state: Optional[str] = None
