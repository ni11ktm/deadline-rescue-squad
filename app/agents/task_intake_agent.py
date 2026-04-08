"""
Task Intake Agent
─────────────────
Purpose : Parse and normalise raw task descriptions from multiple sources
          (user free text, Gmail, Google Tasks, manual list).
Input   : list of raw task strings / email dicts / google task dicts
Output  : list of normalised task dicts with {title, priority, due_date, tags, estimated_hours}
"""
from __future__ import annotations

import json
import logging
from datetime import datetime
from typing import Any

from app.services.llm_service import chat

logger = logging.getLogger(__name__)

_SYSTEM = """You are the Task Intake Agent of the Deadline Rescue Squad.
Your job is to parse raw task data from different sources and return clean, structured tasks.
Always return a valid JSON array.  Each element must have these fields:
  title          : string   — short actionable task title
  description    : string   — what needs to be done (can be empty)
  priority       : integer  — 1 (High), 2 (Medium), 3 (Low)
  due_date       : string   — ISO 8601 date OR null if unknown
  estimated_hours: number   — realistic estimate OR null
  tags           : array    — relevant tags e.g. ["assignment","exam","meeting"]
  source         : string   — origin: "manual" | "gmail" | "google_tasks" | "drive"

Return ONLY the JSON array.  No commentary, no markdown fences.
"""


class TaskIntakeAgent:
    name = "task_intake_agent"

    def run(self, raw_inputs: list[dict], today: datetime = None) -> list[dict]:
        """
        raw_inputs: list of dicts, each with at least 'source' and 'content'.
        Returns list of normalised task dicts.
        """
        if not raw_inputs:
            return []

        today_str = (today or datetime.utcnow()).strftime("%Y-%m-%d")

        user_msg = (
            f"Today's date: {today_str}\n\n"
            "Parse the following raw task inputs and return a JSON array of structured tasks.\n\n"
        )
        for idx, item in enumerate(raw_inputs, 1):
            user_msg += f"[Input {idx}] source={item.get('source','manual')}\n{item.get('content','')}\n\n"

        try:
            result = chat(_SYSTEM, user_msg, expect_json=True, max_tokens=1024)
            if isinstance(result, dict):
                result = [result]  # wrap single task
            return result
        except Exception as exc:
            logger.error("[TaskIntakeAgent] LLM call failed: %s", exc)
            # Graceful degradation — return one generic task
            return [
                {
                    "title": "Review your deadlines manually",
                    "description": str(raw_inputs),
                    "priority": 1,
                    "due_date": None,
                    "estimated_hours": None,
                    "tags": [],
                    "source": "manual",
                }
            ]
