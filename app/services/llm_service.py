"""
LLM service — powered by Google Gemini (AI Studio).
All agents call chat() or chat_with_tools() from here.
Get your free API key at: https://aistudio.google.com/app/apikey
"""
from __future__ import annotations

import json
import logging
import time
from typing import Any, Optional

import google.generativeai as genai

from app.config import get_settings

logger = logging.getLogger(__name__)

_configured = False


def _ensure_configured():
    """Read settings fresh every time so .env changes are picked up on reload."""
    global _configured
    if not _configured:
        settings = get_settings()
        if not settings.GOOGLE_API_KEY:
            raise RuntimeError(
                "GOOGLE_API_KEY is not set. "
                "Get your free key at https://aistudio.google.com/app/apikey "
                "and add it to your .env file as GOOGLE_API_KEY=..."
            )
        genai.configure(api_key=settings.GOOGLE_API_KEY)
        _configured = True


def chat(
    system: str,
    user_message: str,
    *,
    expect_json: bool = False,
    temperature: float = 0.3,
    max_tokens: int = None,
) -> str | dict | list:
    """
    Single-turn chat with Gemini.
    Returns str unless expect_json=True — then returns parsed dict/list.
    """
    _ensure_configured()
    cfg = get_settings()
    max_tokens = max_tokens or cfg.GEMINI_MAX_TOKENS

    model = genai.GenerativeModel(
        model_name=cfg.GEMINI_MODEL,
        system_instruction=system,
        generation_config=genai.GenerationConfig(
            temperature=temperature,
            max_output_tokens=max_tokens,
        ),
    )

    # Retry a small number of times on quota/rate-limit errors
    last_exc = None
    retry_attempts = max(1, cfg.GEMINI_RETRY_ATTEMPTS)
    for attempt in range(retry_attempts):
        try:
            response = model.generate_content(user_message)
            break
        except Exception as e:
            last_exc = e
            err_text = str(e)
            # Daily quota exhausted: fail fast so agents can fallback quickly.
            if "GenerateRequestsPerDayPerProjectPerModel" in err_text or "Quota exceeded" in err_text:
                raise
            if "429" in err_text or "RESOURCE_EXHAUSTED" in err_text:
                wait = cfg.GEMINI_RETRY_BASE_SECONDS * (attempt + 1)
                logger.warning(
                    "[llm] Rate limit hit, retrying in %ss (attempt %d/%d)",
                    wait, attempt + 1, retry_attempts
                )
                time.sleep(wait)
            else:
                raise
    else:
        raise last_exc

    raw = response.text.strip()
    logger.debug("[llm] raw response (%d chars): %s…", len(raw), raw[:200])

    if not expect_json:
        return raw

    # Strip markdown code fences if present  (```json ... ```)
    cleaned = raw
    if cleaned.startswith("```"):
        cleaned = cleaned.split("\n", 1)[-1]
        cleaned = cleaned.rsplit("```", 1)[0].strip()

    try:
        return json.loads(cleaned)
    except json.JSONDecodeError:
        # Attempt to repair truncated JSON by closing open structures
        repaired = _repair_json(cleaned)
        try:
            return json.loads(repaired)
        except json.JSONDecodeError as exc:
            logger.error("[llm] JSON parse failed after repair: %s\nRaw: %s", exc, cleaned[:300])
            raise ValueError(f"LLM returned non-JSON output: {exc}") from exc


def _repair_json(s: str) -> str:
    """Close any open JSON arrays/objects caused by token truncation."""
    stack = []
    in_string = False
    escape_next = False
    for ch in s:
        if escape_next:
            escape_next = False
            continue
        if ch == '\\' and in_string:
            escape_next = True
            continue
        if ch == '"':
            in_string = not in_string
            continue
        if not in_string:
            if ch in '{[':
                stack.append('}' if ch == '{' else ']')
            elif ch in '}]' and stack:
                stack.pop()
    # Close any unterminated string first
    if in_string:
        s += '"'
    # Close open structures in reverse order
    s += ''.join(reversed(stack))
    return s


def chat_with_tools(
    system: str,
    messages: list[dict],
    tools: list[dict],
    *,
    max_tokens: int = None,
) -> Any:
    """
    Multi-turn chat — returns the raw Gemini response object.
    Tool-use via function calling (Gemini native format).
    """
    _ensure_configured()
    cfg = get_settings()

    # Convert tool defs to Gemini function declarations
    gemini_tools = []
    for t in tools:
        gemini_tools.append(
            genai.protos.Tool(
                function_declarations=[
                    genai.protos.FunctionDeclaration(
                        name=t.get("name", "tool"),
                        description=t.get("description", ""),
                        parameters=t.get("input_schema", {}),
                    )
                ]
            )
        )

    model = genai.GenerativeModel(
        model_name=cfg.GEMINI_MODEL,
        system_instruction=system,
        tools=gemini_tools if gemini_tools else None,
    )

    # Build history from messages list
    history = []
    for m in messages[:-1]:
        history.append({"role": m["role"], "parts": [m["content"]]})

    chat_session = model.start_chat(history=history)
    last_msg = messages[-1]["content"] if messages else ""
    return chat_session.send_message(last_msg)
