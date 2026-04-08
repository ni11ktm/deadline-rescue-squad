"""
Notification / summary tool.
Currently: builds formatted summary text.
Extension point: send email via Gmail API, push to Slack, etc.
"""
from __future__ import annotations

import logging
from typing import Optional

from app.tools.base import BaseTool, ToolResult

logger = logging.getLogger(__name__)


class NotificationTool(BaseTool):
    name = "notification"

    def build_rescue_summary(self, plan_data: dict) -> ToolResult:
        """
        Convert raw rescue plan dict to a human-readable text summary.
        Returns ToolResult.data as a formatted string.
        """
        try:
            lines = [
                "╔══════════════════════════════════════════════════╗",
                "║          DEADLINE RESCUE SQUAD — YOUR PLAN       ║",
                "╚══════════════════════════════════════════════════╝",
                "",
                plan_data.get("summary", ""),
                "",
                "📅  DAY-BY-DAY PLAN:",
            ]
            for step in plan_data.get("steps", []):
                lines.append(
                    f"  Day {step.get('day_number', '?')}  [{step.get('time_block', 'TBD')}]"
                    f"  →  {step.get('action', '')}  ({step.get('duration_hours', '?')}h)"
                )
                if step.get("notes"):
                    lines.append(f"        Note: {step['notes']}")
            lines += [
                "",
                "─────────────────────────────────────────────────",
                "✅  Follow this plan and you'll make it. Good luck!",
            ]
            return ToolResult(success=True, data="\n".join(lines))
        except Exception as exc:
            logger.error("[notification] build_rescue_summary failed: %s", exc)
            return ToolResult(success=False, error=str(exc))

    def send_gmail_summary(self, user_id: str, summary_text: str) -> ToolResult:
        """
        Placeholder — extend to send via Gmail API.
        Returns fallback=True until implemented.
        """
        logger.info("[notification] Gmail send not yet implemented — returning fallback")
        return ToolResult(
            success=True,
            data={"sent": False, "reason": "Gmail send not implemented in MVP"},
            fallback=True,
        )
