"""
/users routes.
"""
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.db.database import get_db
from app.db import crud
from app.schemas.user import UserCreate, UserOut

router = APIRouter()


@router.post("/register", response_model=UserOut, status_code=200)
def register_user(payload: UserCreate, db: Session = Depends(get_db)):
    """Register a new user — returns existing user if email already registered."""
    existing = crud.get_user_by_email(db, payload.email)
    if existing:
        # Return the existing user so the frontend can grab the ID
        return existing
    user = crud.create_user(db, email=payload.email, name=payload.name or "")
    return user


@router.get("/{user_id}", response_model=UserOut)
def get_user(user_id: str, db: Session = Depends(get_db)):
    user = crud.get_user(db, user_id)
    if not user:
        raise HTTPException(status_code=404, detail="User not found.")
    return user
