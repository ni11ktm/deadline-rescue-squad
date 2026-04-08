"""
Central configuration for Deadline Rescue Squad.
Reads from environment variables; safe defaults for local/Colab dev.
"""
import os
from pathlib import Path
from pydantic_settings import BaseSettings

# Resolve .env relative to this file, not the working directory
_ENV_FILE = Path(__file__).resolve().parent.parent / ".env"


class Settings(BaseSettings):
    # ── App ──────────────────────────────────────────────────────────────────
    APP_NAME: str = "Deadline Rescue Squad"
    APP_VERSION: str = "1.0.0"
    DEBUG: bool = os.getenv("DEBUG", "false").lower() == "true"
    SECRET_KEY: str = os.getenv("SECRET_KEY", "change-me-in-production-32chars!!")

    # ── Database ──────────────────────────────────────────────────────────────
    # SQLite for Colab/local; swap DATABASE_URL for PostgreSQL on Cloud Run
    DATABASE_URL: str = os.getenv("DATABASE_URL", "sqlite:///./deadline_rescue.db")

    # ── Google Gemini (AI Studio) ─────────────────────────────────────────────
    GOOGLE_API_KEY: str = os.getenv("GOOGLE_API_KEY", "")
    GEMINI_MODEL: str = os.getenv("GEMINI_MODEL", "gemini-1.5-flash")
    GEMINI_MAX_TOKENS: int = 4096
    GEMINI_RETRY_ATTEMPTS: int = int(os.getenv("GEMINI_RETRY_ATTEMPTS", "1"))
    GEMINI_RETRY_BASE_SECONDS: int = int(os.getenv("GEMINI_RETRY_BASE_SECONDS", "2"))

    # ── Google OAuth 2.0 ─────────────────────────────────────────────────────
    GOOGLE_CLIENT_ID: str = os.getenv("GOOGLE_CLIENT_ID", "")
    GOOGLE_CLIENT_SECRET: str = os.getenv("GOOGLE_CLIENT_SECRET", "")
    GOOGLE_REDIRECT_URI: str = os.getenv(
        "GOOGLE_REDIRECT_URI", "http://localhost:8000/auth/google/callback"
    )
    # Scopes needed across all Google integrations
    GOOGLE_SCOPES: list[str] = [
        "https://www.googleapis.com/auth/calendar.readonly",
        "https://www.googleapis.com/auth/calendar.events",
        "https://www.googleapis.com/auth/gmail.readonly",
        "https://www.googleapis.com/auth/drive.readonly",
        "https://www.googleapis.com/auth/tasks",
        "openid",
        "email",
        "profile",
    ]

    # ── Token storage path (for Colab / local dev) ───────────────────────────
    TOKEN_STORAGE_DIR: str = os.getenv("TOKEN_STORAGE_DIR", "./tokens")

    # ── Agent behaviour ──────────────────────────────────────────────────────
    MAX_AGENT_ITERATIONS: int = 10
    CALENDAR_DAYS_AHEAD: int = 7     # look-ahead window for calendar scanning
    GMAIL_MAX_EMAILS: int = 20       # max emails to scan per sync
    ORCHESTRATOR_LLM_GAP_SECONDS: int = int(os.getenv("ORCHESTRATOR_LLM_GAP_SECONDS", "1"))

    # ── CORS / deployment ────────────────────────────────────────────────────
    ALLOWED_ORIGINS: list[str] = ["*"]
    PORT: int = int(os.getenv("PORT", "8000"))
    ENABLE_DEBUG_ENDPOINTS: bool = os.getenv("ENABLE_DEBUG_ENDPOINTS", "false").lower() == "true"

    class Config:
        env_file = str(_ENV_FILE)
        case_sensitive = True


def get_settings() -> Settings:
    """Always reads from .env fresh — no caching so key changes are picked up."""
    return Settings()
