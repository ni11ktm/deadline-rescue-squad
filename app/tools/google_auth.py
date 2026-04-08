"""
Google OAuth 2.0 helper shared by all Google tool wrappers.
Handles:
  - Building the authorization URL
  - Exchanging the auth code for tokens
  - Refreshing expired access tokens
  - Persisting tokens in token_storage_dir / DB
"""
from __future__ import annotations

import json
import logging
import os
from datetime import datetime, timedelta
from pathlib import Path
from typing import Optional

from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import Flow
from google.auth.transport.requests import Request

from app.config import get_settings

logger = logging.getLogger(__name__)
settings = get_settings()


def _token_path(user_id: str) -> Path:
    p = Path(settings.TOKEN_STORAGE_DIR) / f"{user_id}.json"
    p.parent.mkdir(parents=True, exist_ok=True)
    return p


def get_auth_url(state: str = "") -> str:
    """Return the Google OAuth consent-screen URL."""
    flow = Flow.from_client_config(
        {
            "web": {
                "client_id": settings.GOOGLE_CLIENT_ID,
                "client_secret": settings.GOOGLE_CLIENT_SECRET,
                "auth_uri": "https://accounts.google.com/o/oauth2/auth",
                "token_uri": "https://oauth2.googleapis.com/token",
                "redirect_uris": [settings.GOOGLE_REDIRECT_URI],
            }
        },
        scopes=settings.GOOGLE_SCOPES,
    )
    flow.redirect_uri = settings.GOOGLE_REDIRECT_URI
    url, _ = flow.authorization_url(
        access_type="offline",
        include_granted_scopes="true",
        state=state,
        prompt="consent",
    )
    return url


def exchange_code(code: str) -> dict:
    """Exchange auth code for access + refresh tokens.  Returns token dict."""
    flow = Flow.from_client_config(
        {
            "web": {
                "client_id": settings.GOOGLE_CLIENT_ID,
                "client_secret": settings.GOOGLE_CLIENT_SECRET,
                "auth_uri": "https://accounts.google.com/o/oauth2/auth",
                "token_uri": "https://oauth2.googleapis.com/token",
                "redirect_uris": [settings.GOOGLE_REDIRECT_URI],
            }
        },
        scopes=settings.GOOGLE_SCOPES,
    )
    flow.redirect_uri = settings.GOOGLE_REDIRECT_URI
    flow.fetch_token(code=code)
    creds = flow.credentials
    return _creds_to_dict(creds)


def get_credentials(user_id: str, tokens: dict = None) -> Optional[Credentials]:
    """
    Build a refreshed Credentials object.
    tokens: dict stored in DB (user.google_tokens) or loaded from file.
    """
    if not tokens:
        p = _token_path(user_id)
        if p.exists():
            tokens = json.loads(p.read_text())
        else:
            logger.info("No Google tokens found for user %s; using fallback mode.", user_id)
            return None

    creds = Credentials(
        token=tokens.get("token"),
        refresh_token=tokens.get("refresh_token"),
        token_uri="https://oauth2.googleapis.com/token",
        client_id=settings.GOOGLE_CLIENT_ID,
        client_secret=settings.GOOGLE_CLIENT_SECRET,
        scopes=settings.GOOGLE_SCOPES,
    )

    if creds.expired and creds.refresh_token:
        try:
            creds.refresh(Request())
            # Persist refreshed token
            updated = _creds_to_dict(creds)
            _token_path(user_id).write_text(json.dumps(updated))
        except Exception as exc:
            logger.warning("Token refresh failed for %s: %s", user_id, exc)

    return creds


def save_tokens(user_id: str, tokens: dict):
    _token_path(user_id).write_text(json.dumps(tokens))


def _creds_to_dict(creds: Credentials) -> dict:
    return {
        "token": creds.token,
        "refresh_token": creds.refresh_token,
        "token_uri": creds.token_uri,
        "client_id": creds.client_id,
        "client_secret": creds.client_secret,
        "scopes": creds.scopes,
        "expiry": creds.expiry.isoformat() if creds.expiry else None,
    }
