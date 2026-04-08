"""
/plans routes — read-back rescue plans.
"""
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.db.database import get_db
from app.db import crud
from app.schemas.plan import RescuePlanOut

router = APIRouter()


@router.get("/{user_id}", response_model=list[RescuePlanOut])
def get_plans(user_id: str, db: Session = Depends(get_db)):
    """Return all rescue plans for a user, most recent first."""
    user = crud.get_user(db, user_id)
    if not user:
        raise HTTPException(status_code=404, detail="User not found.")
    return crud.get_rescue_plans(db, user_id)


@router.get("/{user_id}/latest", response_model=RescuePlanOut)
def get_latest_plan(user_id: str, db: Session = Depends(get_db)):
    user = crud.get_user(db, user_id)
    if not user:
        raise HTTPException(status_code=404, detail="User not found.")
    plan = crud.get_latest_rescue_plan(db, user_id)
    if not plan:
        raise HTTPException(status_code=404, detail="No plans found for this user.")
    return plan
