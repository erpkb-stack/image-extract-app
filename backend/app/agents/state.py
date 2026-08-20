from __future__ import annotations

from typing import Any, Literal, TypedDict


class ExtractionState(TypedDict, total=False):
    # input
    job_id: str
    image_path: str
    schema_hint: Literal["invoice", "id_card", "generic_kv", "freeform"]

    # intake
    intake_ok: bool
    intake_notes: list[str]
    normalized_image_path: str

    # extraction
    raw_text: str
    server_used: str
    extraction_error: str | None
    retry_count: int
    used_fallback: bool

    # critique
    critique_passed: bool
    critique_notes: list[str]

    # structuring
    structured_data: dict[str, Any]

    # output
    status: Literal["queued", "running", "done", "failed"]
    final_notes: list[str]
