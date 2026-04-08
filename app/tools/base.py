"""
Base tool class — every tool adapter inherits from this.
Provides structured logging and a fallback mechanism used by the orchestrator.
"""
from __future__ import annotations
import logging
import time
from typing import Any

logger = logging.getLogger(__name__)


class ToolResult:
    def __init__(self, success: bool, data: Any = None, error: str = None, fallback: bool = False):
        self.success = success
        self.data = data
        self.error = error
        self.fallback = fallback    # True when mock/cached data was served

    def to_dict(self) -> dict:
        return {
            "success": self.success,
            "data": self.data,
            "error": self.error,
            "fallback": self.fallback,
        }


class BaseTool:
    name: str = "base_tool"

    def _timed_call(self, fn, *args, **kwargs) -> tuple[Any, int]:
        """Execute fn and return (result, latency_ms)."""
        t0 = time.monotonic()
        result = fn(*args, **kwargs)
        return result, int((time.monotonic() - t0) * 1000)

    def _fallback_result(self, reason: str) -> ToolResult:
        logger.warning("[%s] Using fallback — %s", self.name, reason)
        return ToolResult(success=True, data=None, error=None, fallback=True)
