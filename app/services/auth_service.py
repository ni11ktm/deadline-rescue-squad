"""
Auth Service
────────────
Handles Google OAuth callback, user upsert, and token persistence.
"""
from __future__ import annotations

import logging

from sqlalchemy.orm import Session

from app.db import crud
from app.tools.google_auth import exchange_code, save_tokens

logger = logging.getLogger(__name__)


def handle_google_callback(code: str, db: Session) -> dict:
    """
    Exchange OAuth code → tokens, look up / create user.
    Returns {user_id, email, name, tokens}.
    """
    tokens = exchange_code(code)

    # Fetch basic profile from Google
    import google.oauth2.id_token
    import google.auth.transport.requests

    try:
        id_info = google.oauth2.id_token.verify_oauth2_token(
            tokens.get("token", ""),
            google.auth.transport.requests.Request(),
        )
    except Exception:
        # token may not be an ID token — try a userinfo call
        id_info = {}

    email = id_info.get("email", "")
    name  = id_info.get("name", "")
    sub   = id_info.get("sub", "")

    if not email:
        # Fallback: call userinfo endpoint
        import httpx
        resp = httpx.get(
            "https://www.googleapis.com/oauth2/v2/userinfo",
            headers={"Authorization": f"Bearer {tokens.get('token', '')}"},
            timeout=10,
        )
        if resp.status_code == 200:
            info = resp.json()
            email = info.get("email", "")
            name  = info.get("name", "")
            sub   = info.get("id", "")

    user = crud.get_user_by_google_sub(db, sub) or crud.get_user_by_email(db, email)

    if user:
        user = crud.update_user_tokens(db, user.id, tokens)
    else:
        user = crud.create_user(db, email=email, name=name, google_sub=sub, tokens=tokens)

    save_tokens(user.id, tokens)

    return {
        "user_id": user.id,
        "email": user.email,
        "name": user.name,
        "message": "Authentication successful.",
    }
