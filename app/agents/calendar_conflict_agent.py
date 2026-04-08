"""
Calendar Conflict Agent
────────────────────────
Purpose : Analyse calendar events and tasks to detect scheduling conflicts
          and calculate free time blocks for the rescue plan.
Input   : list of calendar events, list of tasks (with due dates)
Output  : {conflicts, free_blocks, overloaded_days, recommendations}
"""
from __future__ import annotations

import json
import logging
from datetime import datetime
from typing import Any

from app.services.llm_service import chat

logger = logging.getLogger(__name__)

_SYSTEM = """You are the Calendar Conflict Agent of the Deadline Rescue Squad.
Analyse the provided calendar events and pending tasks, then return a JSON object with:

{
  "conflicts": [
    {"description": "...", "event_a": "...", "event_b": "...", "severity": "high|medium|low"}
  ],
  "free_blocks": [
    {"day": "YYYY-MM-DD", "block": "HH:MM–HH:MM", "duration_hours": float, "note": "..."}
  ],
  "overloaded_days": ["YYYY-MM-DD"],
  "total_free_hours": float,
  "total_task_hours_needed": float,
  "feasibility": "feasible|tight|at_risk|impossible",
  "recommendations": ["..."]
}

Return ONLY the JSON object.  No markdown, no commentary.
"""


class CalendarConflictAgent:
    name = "calendar_conflict_agent"

    def run(self, events: list[dict], tasks: list[dict]) -> dict:
        """
        events: list of calendar event dicts {title, start, end}
        tasks:  list of task dicts {title, due_date, estimated_hours, priority}
        Returns conflict analysis dict.
        """
        user_msg = (
            f"CALENDAR EVENTS ({len(events)} total):\n"
            + json.dumps(events, indent=2, default=str)
            + f"\n\nPENDING TASKS ({len(tasks)} total):\n"
            + json.dumps(tasks, indent=2, default=str)
        )

        try:
            result = chat(_SYSTEM, user_msg, expect_json=True, max_tokens=1024)
            if not isinstance(result, dict):
                raise ValueError("Expected dict from LLM")
            return result
        except Exception as exc:
            logger.error("[CalendarConflictAgent] LLM call failed: %s", exc)
            return {
                "conflicts": [],
                "free_blocks": [],
                "overloaded_days": [],
                "total_free_hours": 0,
                "total_task_hours_needed": 0,
                "feasibility": "at_risk",
                "recommendations": ["Unable to analyse calendar — please review manually."],
            }
