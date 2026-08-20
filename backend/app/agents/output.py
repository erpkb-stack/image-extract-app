from __future__ import annotations

from app.agents.state import ExtractionState


def output_node(state: ExtractionState) -> ExtractionState:
    notes = list(state.get("critique_notes", []))
    notes += state.get("intake_notes", [])

    if not state.get("critique_passed"):
        notes.append(
            f"delivered best-effort result after {state.get('retry_count', 0)} retries"
        )

    status = "done" if state.get("intake_ok") else "failed"

    return {
        "status": status,
        "final_notes": notes,
    }
