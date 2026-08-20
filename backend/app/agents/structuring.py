from __future__ import annotations

import json
import os
import re

from app.agents.state import ExtractionState

SCHEMA_PROMPTS = {
    "invoice": "Extract: vendor_name, invoice_number, invoice_date, due_date, "
               "line_items (list of {description, quantity, unit_price, total}), "
               "subtotal, tax, total_due.",
    "id_card": "Extract: full_name, id_number, date_of_birth, issue_date, "
               "expiry_date, address, document_type.",
    "generic_kv": "Extract every label/value pair you can find as a flat JSON object.",
    "freeform": "Return a JSON object with a single field 'text' containing the "
               "cleaned-up full text, and a field 'entities' listing any names, "
               "dates, or numbers you can identify.",
}


def _heuristic_kv_parse(text: str) -> dict:
    """No-LLM fallback: parse 'Label: value' style lines into a flat dict."""
    data: dict[str, str] = {}
    for line in text.splitlines():
        match = re.match(r"^\s*([A-Za-z][A-Za-z0-9 _/-]{1,40}?)\s*[:\-]\s*(.+)$", line)
        if match:
            key = match.group(1).strip().lower().replace(" ", "_")
            data[key] = match.group(2).strip()
    if not data:
        data = {"text": text.strip()}
    return data


def _claude_structure(text: str, schema_hint: str) -> dict | None:
    api_key = os.environ.get("ANTHROPIC_API_KEY")
    if not api_key:
        return None

    try:
        import anthropic

        client = anthropic.Anthropic(api_key=api_key)
        instruction = SCHEMA_PROMPTS.get(schema_hint, SCHEMA_PROMPTS["generic_kv"])

        message = client.messages.create(
            model="claude-sonnet-4-6",
            max_tokens=1500,
            system=(
                "You convert raw OCR text into structured JSON. "
                "Respond with ONLY a valid JSON object -- no prose, no markdown fences. "
                "If a field cannot be found, omit it or set it to null."
            ),
            messages=[
                {
                    "role": "user",
                    "content": f"{instruction}\n\nRaw OCR text:\n{text}",
                }
            ],
        )
        raw = "".join(
            block.text for block in message.content if getattr(block, "type", "") == "text"
        )
        cleaned = raw.replace("```json", "").replace("```", "").strip()
        return json.loads(cleaned)
    except Exception:  # noqa: BLE001 - fall back to heuristic on any LLM/parse failure
        return None


def structuring_node(state: ExtractionState) -> ExtractionState:
    text = state.get("raw_text", "")
    schema_hint = state.get("schema_hint", "generic_kv")

    structured = _claude_structure(text, schema_hint)
    if structured is None:
        structured = _heuristic_kv_parse(text)

    return {"structured_data": structured}
