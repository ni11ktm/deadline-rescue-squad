"""
Google Drive / Docs tool adapter.
Functions:
  - list_recent_docs(user_id, max_results) → list of file metadata dicts
  - read_doc_content(user_id, file_id) → plain text content of a Google Doc

Fallback: returns mock doc list when credentials unavailable.
"""
from __future__ import annotations

import logging

from googleapiclient.discovery import build

from app.tools.base import BaseTool, ToolResult
from app.tools.google_auth import get_credentials

logger = logging.getLogger(__name__)

_MOCK_DOCS = [
    {
        "id": "mock_doc_1",
        "name": "Week 14 Study Notes — CS501",
        "mimeType": "application/vnd.google-apps.document",
        "modifiedTime": "2024-04-04T18:00:00Z",
        "content": (
            "Topics covered: Dynamic Programming, Graph Algorithms.\n"
            "Exam topics: DP on trees, Dijkstra's, BFS/DFS.\n"
            "TODO: Review chapter 8 and 9 before exam."
        ),
    },
    {
        "id": "mock_doc_2",
        "name": "Project Plan — Team Deadline Rescue",
        "mimeType": "application/vnd.google-apps.document",
        "modifiedTime": "2024-04-03T12:00:00Z",
        "content": (
            "Milestones:\n"
            "1. Backend API — due April 10\n"
            "2. Frontend prototype — due April 12\n"
            "3. Final demo — April 15\n"
            "Blockers: need Google OAuth setup."
        ),
    },
]


class GoogleDriveTool(BaseTool):
    name = "google_drive"

    def list_recent_docs(self, user_id: str, max_results: int = 10) -> ToolResult:
        creds = get_credentials(user_id)
        if not creds or not creds.valid:
            logger.warning("[drive] No valid creds for %s — using mock data", user_id)
            return ToolResult(success=True, data=_MOCK_DOCS, fallback=True)

        try:
            service = build("drive", "v3", credentials=creds, cache_discovery=False)
            results = (
                service.files()
                .list(
                    pageSize=max_results,
                    orderBy="modifiedTime desc",
                    q="mimeType='application/vnd.google-apps.document'",
                    fields="files(id, name, mimeType, modifiedTime)",
                )
                .execute()
            )
            files = results.get("files", [])
            return ToolResult(success=True, data=files)
        except Exception as exc:
            logger.error("[drive] list_recent_docs failed: %s", exc)
            return ToolResult(success=True, data=_MOCK_DOCS, error=str(exc), fallback=True)

    def read_doc_content(self, user_id: str, file_id: str) -> ToolResult:
        creds = get_credentials(user_id)
        if not creds or not creds.valid:
            # Return content from mock if file_id matches
            for d in _MOCK_DOCS:
                if d["id"] == file_id:
                    return ToolResult(success=True, data=d["content"], fallback=True)
            return ToolResult(success=False, error="No credentials and no mock match", fallback=True)

        try:
            service = build("drive", "v3", credentials=creds, cache_discovery=False)
            content = (
                service.files()
                .export(fileId=file_id, mimeType="text/plain")
                .execute()
            )
            text = content.decode("utf-8") if isinstance(content, bytes) else content
            return ToolResult(success=True, data=text[:5000])  # cap at 5k chars
        except Exception as exc:
            logger.error("[drive] read_doc_content failed: %s", exc)
            return ToolResult(success=False, error=str(exc))
