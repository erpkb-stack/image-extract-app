from __future__ import annotations

from app.agents.state import ExtractionState
from app.config import settings
from app.mcp_client import run_ocr


async def extraction_node(state: ExtractionState) -> ExtractionState:
    use_fallback = state.get("used_fallback", False)
    server = settings.fallback_server if use_fallback else settings.primary_server

    result = await run_ocr(server, state["normalized_image_path"])

    return {
        "raw_text": result.text,
        "server_used": result.server_used,
        "extraction_error": result.error,
    }
