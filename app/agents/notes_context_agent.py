"""
Notes Context Agent
────────────────────
Purpose : Extract deadline hints, task context, and priority signals from
          Google Drive docs, Gmail snippets, and any additional notes.
Input   : list of note/doc dicts {source, title, content}
Output  : {extracted_tasks, deadline_hints, context_summary, priority_signals}
"""
from __future__ import annotations

import json
import logging

from app.services.llm_service import chat

logger = logging.getLogger(__name__)

_SYSTEM = """You are the Notes Context Agent of the Deadline Rescue Squad.
Given a list of document / note contents (Google Docs, emails, notes), extract:

{
  "extracted_tasks": [
    {"title": "...", "due_date_hint": "...", "source": "...", "priority_hint": "high|medium|low"}
  ],
  "deadline_hints": ["...", "..."],
  "priority_signals": ["...", "..."],
  "context_summary": "2-3 sentence summary of the overall workload context found in the docs"
}

Be specific.  If a due date is mentioned, capture it.
Return ONLY the JSON object.
"""


class NotesContextAgent:
    name = "notes_context_agent"

    def run(self, notes: list[dict]) -> dict:
        """
        notes: list of dicts {source, title, content}
        Returns extracted context dict.
        """
        if not notes:
            return {
                "extracted_tasks": [],
                "deadline_hints": [],
                "priority_signals": [],
                "context_summary": "No notes or documents provided.",
            }

        user_msg = f"NOTES AND DOCUMENTS ({len(notes)} items):\n"
        for i, note in enumerate(notes, 1):
            user_msg += (
                f"\n--- [{i}] Source: {note.get('source','?')} | Title: {note.get('title','Untitled')} ---\n"
                f"{note.get('content','(empty)')[:1500]}\n"
            )

        try:
            result = chat(_SYSTEM, user_msg, expect_json=True, max_tokens=512)
            if not isinstance(result, dict):
                raise ValueError("Expected dict")
            return result
        except Exception as exc:
            logger.error("[NotesContextAgent] LLM call failed: %s", exc)
            return {
                "extracted_tasks": [],
                "deadline_hints": [],
                "priority_signals": [],
                "context_summary": "Notes analysis unavailable — please review your docs manually.",
            }
