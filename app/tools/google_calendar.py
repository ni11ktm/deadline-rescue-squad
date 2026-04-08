"""
Google Calendar tool adapter.
Functions:
  - list_events(user_id, days_ahead) → list of event dicts
  - create_event(user_id, title, start, end, description) → event dict
  - detect_conflicts(events) → list of conflict pairs

Fallback: returns mock events when credentials are unavailable.
"""
from __future__ import annotations

import logging
from datetime import datetime, timedelta, timezone
from typing import Optional

from googleapiclient.discovery import build

from app.tools.base import BaseTool, ToolResult
from app.tools.google_auth import get_credentials
from app.config import get_settings

logger = logging.getLogger(__name__)
settings = get_settings()

# ── Mock data used when Google auth is not configured ────────────────────────
_MOCK_EVENTS = [
    {
        "id": "mock_evt_1",
        "title": "Project Kickoff Meeting",
        "start": (datetime.now(timezone.utc) + timedelta(days=1)).isoformat(),
        "end": (datetime.now(timezone.utc) + timedelta(days=1, hours=1)).isoformat(),
        "description": "Team meeting to discuss project scope",
    },
    {
        "id": "mock_evt_2",
        "title": "Exam Prep Block",
        "start": (datetime.now(timezone.utc) + timedelta(days=2)).isoformat(),
        "end": (datetime.now(timezone.utc) + timedelta(days=2, hours=3)).isoformat(),
        "description": "Reserved for exam study",
    },
    {
        "id": "mock_evt_3",
        "title": "Assignment Submission Deadline",
        "start": (datetime.now(timezone.utc) + timedelta(days=4)).isoformat(),
        "end": (datetime.now(timezone.utc) + timedelta(days=4, minutes=30)).isoformat(),
        "description": "CS501 final assignment due",
    },
]


class GoogleCalendarTool(BaseTool):
    name = "google_calendar"

    def list_events(self, user_id: str, days_ahead: int = None) -> ToolResult:
        days_ahead = days_ahead or settings.CALENDAR_DAYS_AHEAD
        creds = get_credentials(user_id)
        if not creds or not creds.valid:
            logger.warning("[calendar] No valid creds for %s — using mock data", user_id)
            return ToolResult(success=True, data=_MOCK_EVENTS, fallback=True)

        try:
            service = build("calendar", "v3", credentials=creds, cache_discovery=False)
            now = datetime.now(timezone.utc)
            time_max = now + timedelta(days=days_ahead)
            result = (
                service.events()
                .list(
                    calendarId="primary",
                    timeMin=now.isoformat(),
                    timeMax=time_max.isoformat(),
                    singleEvents=True,
                    orderBy="startTime",
                    maxResults=50,
                )
                .execute()
            )
            events = [
                {
                    "id": e.get("id"),
                    "title": e.get("summary", "(No title)"),
                    "start": e.get("start", {}).get("dateTime") or e.get("start", {}).get("date"),
                    "end": e.get("end", {}).get("dateTime") or e.get("end", {}).get("date"),
                    "description": e.get("description", ""),
                }
                for e in result.get("items", [])
            ]
            return ToolResult(success=True, data=events)
        except Exception as exc:
            logger.error("[calendar] list_events failed: %s", exc)
            return ToolResult(success=False, data=_MOCK_EVENTS, error=str(exc), fallback=True)

    def create_event(
        self,
        user_id: str,
        title: str,
        start: datetime,
        end: datetime,
        description: str = "",
    ) -> ToolResult:
        creds = get_credentials(user_id)
        if not creds or not creds.valid:
            return ToolResult(success=False, error="No valid credentials", fallback=True)

        try:
            service = build("calendar", "v3", credentials=creds, cache_discovery=False)
            body = {
                "summary": title,
                "description": description,
                "start": {"dateTime": start.isoformat(), "timeZone": "UTC"},
                "end": {"dateTime": end.isoformat(), "timeZone": "UTC"},
            }
            event = service.events().insert(calendarId="primary", body=body).execute()
            return ToolResult(success=True, data={"id": event["id"], "link": event.get("htmlLink")})
        except Exception as exc:
            logger.error("[calendar] create_event failed: %s", exc)
            return ToolResult(success=False, error=str(exc))

    def detect_conflicts(self, events: list[dict]) -> list[dict]:
        """Return list of overlapping event pairs."""
        conflicts = []
        for i, a in enumerate(events):
            for b in events[i + 1:]:
                try:
                    a_start = datetime.fromisoformat(a["start"].replace("Z", "+00:00"))
                    a_end   = datetime.fromisoformat(a["end"].replace("Z", "+00:00"))
                    b_start = datetime.fromisoformat(b["start"].replace("Z", "+00:00"))
                    b_end   = datetime.fromisoformat(b["end"].replace("Z", "+00:00"))
                    if a_start < b_end and b_start < a_end:
                        conflicts.append({"event_a": a["title"], "event_b": b["title"],
                                          "overlap_start": max(a_start, b_start).isoformat(),
                                          "overlap_end": min(a_end, b_end).isoformat()})
                except Exception:
                    continue
        return conflicts
