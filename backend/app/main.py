from __future__ import annotations

import os
import shutil
import tempfile
from pathlib import Path

from dotenv import load_dotenv

load_dotenv()

from fastapi import BackgroundTasks, FastAPI, File, HTTPException, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

from app.config import settings
from app.jobs import create_job, get_job, run_extraction_job

app = FastAPI(title="Multi-Agent Image Text Extraction")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173"],  # vite dev server
    allow_methods=["*"],
    allow_headers=["*"],
)

UPLOAD_DIR = Path(tempfile.gettempdir()) / "image-extract-app-uploads"
UPLOAD_DIR.mkdir(exist_ok=True)

ALLOWED_SCHEMAS = {"invoice", "id_card", "generic_kv", "freeform"}


class ExtractResponse(BaseModel):
    job_id: str
    status: str


class StatusResponse(BaseModel):
    job_id: str
    status: str
    error: str | None = None


class ResultResponse(BaseModel):
    job_id: str
    status: str
    result: dict | None = None
    error: str | None = None


@app.get("/health")
def health():
    return {"ok": True, "env": settings.app_env}


@app.post("/extract", response_model=ExtractResponse)
async def extract(
    background_tasks: BackgroundTasks,
    file: UploadFile = File(...),
    schema_hint: str = "generic_kv",
):
    if schema_hint not in ALLOWED_SCHEMAS:
        raise HTTPException(400, f"schema_hint must be one of {sorted(ALLOWED_SCHEMAS)}")

    contents = await file.read()
    size_mb = len(contents) / (1024 * 1024)
    if size_mb > settings.max_upload_mb:
        raise HTTPException(413, f"file exceeds {settings.max_upload_mb}MB limit")

    job = create_job()
    ext = os.path.splitext(file.filename or "")[1] or ".png"
    saved_path = UPLOAD_DIR / f"{job.job_id}{ext}"
    with open(saved_path, "wb") as f:
        f.write(contents)

    background_tasks.add_task(
        run_extraction_job, job.job_id, str(saved_path), schema_hint
    )

    return ExtractResponse(job_id=job.job_id, status=job.status)


@app.get("/extract/{job_id}/status", response_model=StatusResponse)
def extract_status(job_id: str):
    job = get_job(job_id)
    if not job:
        raise HTTPException(404, "job not found (it may have expired)")
    return StatusResponse(job_id=job.job_id, status=job.status, error=job.error)


@app.get("/extract/{job_id}/result", response_model=ResultResponse)
def extract_result(job_id: str):
    job = get_job(job_id)
    if not job:
        raise HTTPException(404, "job not found (it may have expired)")
    return ResultResponse(
        job_id=job.job_id, status=job.status, result=job.result, error=job.error
    )
