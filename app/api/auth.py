"""
/auth routes — Google OAuth 2.0 flow.
"""
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from app.db.database import get_db
from app.schemas.user import GoogleAuthCallback
from app.services.auth_service import handle_google_callback
from app.tools.google_auth import get_auth_url

router = APIRouter()


@router.get("/google/login")
def google_login(user_id: str = ""):
    """Return the Google OAuth consent URL.  Redirect the user there."""
    url = get_auth_url(state=user_id)
    return {"auth_url": url}


@router.post("/google/callback")
def google_callback(payload: GoogleAuthCallback, db: Session = Depends(get_db)):
    """Exchange auth code for tokens and create/update the user."""
    try:
        result = handle_google_callback(payload.code, db)
        return result
    except Exception as exc:
        raise HTTPException(status_code=400, detail=str(exc))


@router.get("/google/callback")
def google_callback_get(
    code: str = Query(..., description="OAuth authorization code from Google"),
    state: str | None = Query(default=None),
    db: Session = Depends(get_db),
):
    """
    Browser-friendly OAuth callback endpoint.
    Google redirects here with query params after user consent.
    """
    try:
        _ = state  # kept for future CSRF/state validation extension
        result = handle_google_callback(code, db)
        return result
    except Exception as exc:
        raise HTTPException(status_code=400, detail=str(exc))
