"""
Google Tasks tool adapter.
Functions:
  - list_tasks(user_id) → list of task dicts
  - create_task(user_id, title, due, notes) → task dict

Fallback: returns mock tasks when credentials unavailable.
"""
from __future__ import annotations

import logging
from datetime import datetime, timezone
from typing import Optional

from googleapiclient.discovery import build

from app.tools.base import BaseTool, ToolResult
from app.tools.google_auth import get_credentials

logger = logging.getLogger(__name__)

_MOCK_TASKS = [
    {"id": "mt1", "title": "Submit CS501 Assignment 3", "due": "2024-04-12T00:00:00Z", "notes": "", "status": "needsAction"},
    {"id": "mt2", "title": "Prepare exam notes for MATH301", "due": "2024-04-14T00:00:00Z", "notes": "Focus on integration chapters", "status": "needsAction"},
    {"id": "mt3", "title": "Send project report to manager", "due": "2024-04-10T00:00:00Z", "notes": "", "status": "needsAction"},
]


class GoogleTasksTool(BaseTool):
    name = "google_tasks"

    def list_tasks(self, user_id: str) -> ToolResult:
        creds = get_credentials(user_id)
        if not creds or not creds.valid:
            logger.warning("[tasks] No valid creds for %s — using mock data", user_id)
            return ToolResult(success=True, data=_MOCK_TASKS, fallback=True)

        try:
            service = build("tasks", "v1", credentials=creds, cache_discovery=False)
            task_lists = service.tasklists().list().execute()
            all_tasks = []
            for tl in task_lists.get("items", []):
                tasks = service.tasks().list(tasklist=tl["id"], showCompleted=False).execute()
                for t in tasks.get("items", []):
                    all_tasks.append({
                        "id": t.get("id"),
                        "title": t.get("title", ""),
                        "due": t.get("due"),
                        "notes": t.get("notes", ""),
                        "status": t.get("status", "needsAction"),
                    })
            return ToolResult(success=True, data=all_tasks)
        except Exception as exc:
            logger.error("[tasks] list_tasks failed: %s", exc)
            return ToolResult(success=True, data=_MOCK_TASKS, error=str(exc), fallback=True)

    def create_task(
        self, user_id: str, title: str, due: Optional[datetime] = None, notes: str = ""
    ) -> ToolResult:
        creds = get_credentials(user_id)
        if not creds or not creds.valid:
            return ToolResult(success=False, error="No credentials", fallback=True)

        try:
            service = build("tasks", "v1", credentials=creds, cache_discovery=False)
            body: dict = {"title": title, "notes": notes}
            if due:
                body["due"] = due.strftime("%Y-%m-%dT%H:%M:%S.000Z")
            task = service.tasks().insert(tasklist="@default", body=body).execute()
            return ToolResult(success=True, data={"id": task["id"], "title": task["title"]})
        except Exception as exc:
            logger.error("[tasks] create_task failed: %s", exc)
            return ToolResult(success=False, error=str(exc))
