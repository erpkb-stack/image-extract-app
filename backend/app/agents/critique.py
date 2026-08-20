from __future__ import annotations

import re

from app.agents.state import ExtractionState

MIN_CHARS = 3
# very rough "garbled" heuristic: too many non-alphanumeric, non-whitespace chars
GARBLE_RATIO_THRESHOLD = 0.4


def _looks_garbled(text: str) -> bool:
    if not text:
        return True
    junk = len(re.findall(r"[^\w\s.,:;!?'\"()\-/@#&%]", text))
    return (junk / max(len(text), 1)) > GARBLE_RATIO_THRESHOLD


def critique_node(state: ExtractionState) -> ExtractionState:
    notes: list[str] = []
    retry_count = state.get("retry_count", 0)
    text = state.get("raw_text", "")
    extraction_error = state.get("extraction_error")

    passed = True

    if extraction_error:
        passed = False
        notes.append(f"extraction error: {extraction_error}")
    elif len(text.strip()) < MIN_CHARS:
        passed = False
        notes.append("extracted text too short / empty")
    elif _looks_garbled(text):
        passed = False
        notes.append("extracted text looks garbled")
    else:
        notes.append(f"passed critique using {state.get('server_used')}")

    return {
        "critique_passed": passed,
        "critique_notes": state.get("critique_notes", []) + notes,
        "retry_count": retry_count + (0 if passed else 1),
    }


def should_retry(state: ExtractionState) -> str:
    """Conditional edge: retry, switch to fallback, or move on."""
    from app.config import settings

    if state.get("critique_passed"):
        return "structure"

    if state.get("retry_count", 0) > settings.max_retries:
        return "structure"  # give up, pass whatever we have downstream

    if not state.get("used_fallback") and settings.fallback_enabled:
        return "retry_with_fallback"

    return "retry_same_server"
