"""
Gmail tool adapter.
Functions:
  - fetch_recent_emails(user_id, max_results) → list of email dicts
  - extract_task_hints(email_body) → hints extracted via simple heuristics (LLM extraction in agent layer)

Fallback: returns mock email data when credentials unavailable.
"""
from __future__ import annotations

import base64
import logging
import re
from typing import Optional

from googleapiclient.discovery import build

from app.tools.base import BaseTool, ToolResult
from app.tools.google_auth import get_credentials
from app.config import get_settings

logger = logging.getLogger(__name__)
settings = get_settings()

_MOCK_EMAILS = [
    {
        "id": "mock_email_1",
        "subject": "CS501 Assignment 3 due Friday",
        "sender": "prof.smith@university.edu",
        "received_at": "2024-04-05T10:00:00Z",
        "snippet": "Please submit Assignment 3 by Friday 11:59 PM. Late submissions will not be accepted.",
        "body": "Dear Students,\n\nPlease submit Assignment 3 by Friday 11:59 PM.\nTopic: Dynamic Programming.\n\nRegards,\nProf. Smith",
    },
    {
        "id": "mock_email_2",
        "subject": "Project milestone review — Monday 2pm",
        "sender": "manager@company.com",
        "received_at": "2024-04-04T14:30:00Z",
        "snippet": "We have a project milestone review scheduled for Monday at 2pm. Please prepare your slides.",
        "body": "Hi,\n\nWe have a milestone review on Monday at 2pm.\nPlease prepare your presentation slides.\n\nThanks",
    },
    {
        "id": "mock_email_3",
        "subject": "Exam schedule released",
        "sender": "registrar@university.edu",
        "received_at": "2024-04-03T09:00:00Z",
        "snippet": "Final exam schedule has been released. Your exams are next week.",
        "body": "Dear Students,\n\nFinal exams are scheduled for next week.\nCS501: Wednesday 9am-12pm\nMATH301: Thursday 2pm-5pm\n\nGood luck!",
    },
]


class GmailTool(BaseTool):
    name = "gmail"

    def fetch_recent_emails(self, user_id: str, max_results: int = None) -> ToolResult:
        max_results = max_results or settings.GMAIL_MAX_EMAILS
        creds = get_credentials(user_id)
        if not creds or not creds.valid:
            logger.warning("[gmail] No valid creds for %s — using mock data", user_id)
            return ToolResult(success=True, data=_MOCK_EMAILS, fallback=True)

        try:
            service = build("gmail", "v1", credentials=creds, cache_discovery=False)
            msgs = (
                service.users()
                .messages()
                .list(userId="me", maxResults=max_results, q="is:unread newer_than:7d")
                .execute()
            )
            items = msgs.get("messages", [])
            emails = []
            for m in items:
                msg = service.users().messages().get(userId="me", id=m["id"], format="full").execute()
                headers = {h["name"]: h["value"] for h in msg["payload"].get("headers", [])}
                body = self._extract_body(msg["payload"])
                emails.append({
                    "id": m["id"],
                    "subject": headers.get("Subject", ""),
                    "sender": headers.get("From", ""),
                    "received_at": headers.get("Date", ""),
                    "snippet": msg.get("snippet", ""),
                    "body": body[:2000],  # cap body size
                })
            return ToolResult(success=True, data=emails)
        except Exception as exc:
            logger.error("[gmail] fetch_recent_emails failed: %s", exc)
            return ToolResult(success=True, data=_MOCK_EMAILS, error=str(exc), fallback=True)

    def _extract_body(self, payload: dict) -> str:
        """Recursively extract plain text body from Gmail payload."""
        if payload.get("mimeType") == "text/plain":
            data = payload.get("body", {}).get("data", "")
            if data:
                return base64.urlsafe_b64decode(data + "==").decode("utf-8", errors="replace")
        for part in payload.get("parts", []):
            result = self._extract_body(part)
            if result:
                return result
        return payload.get("snippet", "")

    def extract_task_hints(self, text: str) -> list[str]:
        """
        Simple regex-based deadline hint extractor.
        The LLM-based extraction is done by the TaskIntakeAgent.
        Returns list of hint strings like 'due Friday', 'submit by Monday'.
        """
        patterns = [
            r"due\s+(?:by\s+)?(\w+day|\w+ \d+)",
            r"submit\s+by\s+(\w+day|\w+ \d+)",
            r"deadline[:\s]+(\w+day|\w+ \d+)",
            r"by\s+(monday|tuesday|wednesday|thursday|friday|saturday|sunday)",
            r"(next\s+\w+day)",
        ]
        hints = []
        for pat in patterns:
            for m in re.finditer(pat, text, re.IGNORECASE):
                hints.append(m.group(0))
        return list(set(hints))
