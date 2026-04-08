"""
Rescue Planning Agent
──────────────────────
Purpose : The core value-add.  Takes all gathered context (tasks, calendar
          analysis, notes context) and generates a day-by-day rescue plan.
Input   : {tasks, calendar_analysis, notes_context, user_message, today}
Output  : {summary, steps: [{day_number, time_block, action, duration_hours, notes, task_id}]}
"""
from __future__ import annotations

import json
import logging
from datetime import datetime

from app.services.llm_service import chat

logger = logging.getLogger(__name__)

_SYSTEM = """You are the Rescue Planning Agent of the Deadline Rescue Squad.
You receive a user's workload situation and generate a realistic, day-by-day rescue plan.

The plan must:
1. Prioritise tasks by deadline urgency and priority.
2. Schedule work into free time blocks from the calendar analysis.
3. Be realistic — don't schedule more than 8 focused hours per day.
4. Include short breaks and buffer time.
5. Highlight the 2-3 most critical actions for Day 1.

Return a JSON object in this exact schema:
{
  "summary": "Narrative paragraph (3-5 sentences) summarising the plan and user's situation",
  "feasibility": "feasible|tight|at_risk",
  "critical_actions": ["action 1", "action 2", "action 3"],
  "steps": [
    {
      "day_number": 1,
      "date": "YYYY-MM-DD",
      "time_block": "09:00–11:00",
      "action": "What to do",
      "duration_hours": 2.0,
      "task_title": "Linked task title or null",
      "notes": "Specific tip for this block"
    }
  ],
  "calendar_blocks_to_create": [
    {"title": "Focus: CS501 Assignment", "start": "YYYY-MM-DDTHH:MM:00", "end": "YYYY-MM-DDTHH:MM:00"}
  ]
}

Return ONLY the JSON object.  Be specific, actionable, and realistic.
"""


class RescuePlanningAgent:
    name = "rescue_planning_agent"

    def run(
        self,
        tasks: list[dict],
        calendar_analysis: dict,
        notes_context: dict,
        user_message: str,
        today: datetime = None,
    ) -> dict:
        """
        Generates the full rescue plan.
        Returns plan dict on success; minimal fallback dict on failure.
        """
        today_str = (today or datetime.utcnow()).strftime("%Y-%m-%d")

        user_msg = f"""Today's date: {today_str}

USER'S MESSAGE:
{user_message}

PENDING TASKS ({len(tasks)}):
{json.dumps(tasks, indent=2, default=str)}

CALENDAR ANALYSIS:
{json.dumps(calendar_analysis, indent=2, default=str)}

NOTES & DOCUMENTS CONTEXT:
{json.dumps(notes_context, indent=2, default=str)}

Generate a rescue plan that helps this user recover from deadline overload.
"""

        result = chat(_SYSTEM, user_msg, expect_json=True, max_tokens=8192)
        if not isinstance(result, dict):
            raise ValueError("LLM returned non-dict response")
        result.setdefault("steps", [])
        result.setdefault("summary", "Rescue plan generated.")
        return result
