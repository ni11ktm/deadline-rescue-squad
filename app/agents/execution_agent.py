"""
Execution / Notification Agent
────────────────────────────────
Purpose : Post-plan execution — creates Google Calendar blocks for plan steps,
          creates Google Tasks for action items, and formats the final summary.
Input   : rescue plan dict, user_id
Output  : {calendar_events_created, tasks_created, summary_text}
"""
from __future__ import annotations

import logging
from datetime import datetime

from app.tools.google_calendar import GoogleCalendarTool
from app.tools.google_tasks import GoogleTasksTool
from app.tools.notification_tool import NotificationTool

logger = logging.getLogger(__name__)

calendar_tool = GoogleCalendarTool()
tasks_tool = GoogleTasksTool()
notification_tool = NotificationTool()


class ExecutionAgent:
    name = "execution_agent"

    def run(self, plan: dict, user_id: str, create_calendar_events: bool = True) -> dict:
        """
        Execute post-planning actions.
        Returns execution summary dict.
        """
        calendar_events_created = []
        tasks_created = []
        errors = []

        # 1. Create calendar blocks
        if create_calendar_events:
            for block in plan.get("calendar_blocks_to_create", []):
                try:
                    start = datetime.fromisoformat(block["start"])
                    end   = datetime.fromisoformat(block["end"])
                    result = calendar_tool.create_event(
                        user_id=user_id,
                        title=block["title"],
                        start=start,
                        end=end,
                        description="Created by Deadline Rescue Squad",
                    )
                    if result.success:
                        calendar_events_created.append(block["title"])
                    else:
                        errors.append(f"Calendar: {result.error}")
                except Exception as exc:
                    logger.warning("[ExecutionAgent] calendar block failed: %s", exc)
                    errors.append(str(exc))

        # 2. Create Google Tasks for critical actions
        for action in plan.get("critical_actions", []):
            result = tasks_tool.create_task(user_id=user_id, title=action)
            if result.success:
                tasks_created.append(action)
            else:
                errors.append(f"Task: {result.error}")

        # 3. Build human-readable summary
        summary_result = notification_tool.build_rescue_summary(plan)
        summary_text = summary_result.data if summary_result.success else plan.get("summary", "")

        return {
            "calendar_events_created": calendar_events_created,
            "tasks_created": tasks_created,
            "summary_text": summary_text,
            "errors": errors,
        }
