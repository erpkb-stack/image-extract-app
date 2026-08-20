from __future__ import annotations

import time
import uuid
from dataclasses import dataclass, field
from typing import Any

from app.agents.graph import extraction_graph
from app.agents.state import ExtractionState
from app.config import settings


@dataclass
class Job:
    job_id: str
    status: str = "queued"
    created_at: float = field(default_factory=time.time)
    result: dict[str, Any] | None = None
    error: str | None = None
    log: list[str] = field(default_factory=list)


_JOBS: dict[str, Job] = {}


def create_job() -> Job:
    job = Job(job_id=str(uuid.uuid4()))
    _JOBS[job.job_id] = job
    return job


def get_job(job_id: str) -> Job | None:
    _prune_expired()
    return _JOBS.get(job_id)


def _prune_expired() -> None:
    ttl_seconds = settings.job_result_ttl_minutes * 60
    now = time.time()
    expired = [jid for jid, j in _JOBS.items() if now - j.created_at > ttl_seconds]
    for jid in expired:
        _JOBS.pop(jid, None)


async def run_extraction_job(job_id: str, image_path: str, schema_hint: str) -> None:
    job = _JOBS[job_id]
    job.status = "running"

    initial_state: ExtractionState = {
        "job_id": job_id,
        "image_path": image_path,
        "schema_hint": schema_hint,  # type: ignore[typeddict-item]
        "retry_count": 0,
        "used_fallback": False,
        "critique_notes": [],
    }

    try:
        final_state = await extraction_graph.ainvoke(initial_state)
        job.status = final_state.get("status", "done")
        job.result = {
            "structured_data": final_state.get("structured_data"),
            "raw_text": final_state.get("raw_text"),
            "server_used": final_state.get("server_used"),
            "used_fallback": final_state.get("used_fallback", False),
            "retry_count": final_state.get("retry_count", 0),
            "notes": final_state.get("final_notes", []),
        }
        if job.status == "failed":
            job.error = "; ".join(final_state.get("intake_notes", ["unknown failure"]))
    except Exception as exc:  # noqa: BLE001
        job.status = "failed"
        job.error = f"{type(exc).__name__}: {exc}"
