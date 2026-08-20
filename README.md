# Extract — Multi-Agent Image Text Extraction

A multi-agent application that extracts and structures text from images. A
[LangGraph](https://github.com/langchain-ai/langgraph) agent pipeline
orchestrates image validation, OCR (via an [MCP](https://modelcontextprotocol.io)
server), quality critique with automatic retry/fallback, and structured JSON
output — served through a FastAPI backend and a React frontend.

## Features

- **5-agent LangGraph pipeline**: Intake → Extraction → Critique → Structuring → Output
- **Pluggable OCR via MCP servers**: primary vision-LLM OCR (Gemini) with automatic fallback to local Tesseract OCR on low-confidence or failed extractions
- **Critique-and-retry loop**: garbled or empty OCR output triggers a retry, switching engines rather than failing outright
- **Schema-aware structuring**: raw OCR text is converted into structured JSON (invoice, ID card, generic key/value, or freeform) via Claude, with a heuristic parser fallback when no LLM key is configured
- **Async job pipeline**: upload returns immediately with a job ID; status/result are polled separately
- **React frontend**: drag-and-drop upload, live pipeline status tracker, raw text vs. structured JSON view, CSV/JSON export

## Architecture

```
┌──────────┐     ┌──────────────────────────────────────────────────┐     ┌───────────┐
│  React   │────▶│                FastAPI Backend                    │────▶│  MCP OCR  │
│ Frontend │◀────│                                                    │◀────│  Server   │
└──────────┘     │   ┌────────────────────────────────────────────┐  │     │ (Gemini /  │
                 │   │             LangGraph Agent Graph           │  │     │ Tesseract) │
                 │   │                                              │  │     └───────────┘
                 │   │  Intake → Extraction → Critique ─┬─▶ Struct.  │  │
                 │   │                ▲                  │           │  │
                 │   │                └── retry/fallback ┘           │  │
                 │   │                                    └─▶ Output │  │
                 │   └────────────────────────────────────────────┘  │
                 └──────────────────────────────────────────────────┘
```

## Tech Stack

| Layer | Technology |
|---|---|
| Agent orchestration | LangGraph, LangChain core |
| Backend API | FastAPI, Uvicorn, Pydantic |
| OCR integration | Model Context Protocol (MCP) — `gemini-ocr-mcp` (primary), `mcp-ocr` / Tesseract (fallback) |
| Structuring | Anthropic Claude (optional), heuristic key/value parser (fallback) |
| Frontend | React, Vite |
| Image processing | Pillow |

## Project Structure

```
image-extract-app/
├── backend/
│   ├── app/
│   │   ├── agents/          # LangGraph nodes: intake, extraction, critique, structuring, output, graph
│   │   ├── config.py        # MCP server configuration
│   │   ├── mcp_client.py    # MCP stdio client wrapper
│   │   ├── jobs.py          # Async job store and runner
│   │   └── main.py          # FastAPI app and endpoints
│   ├── requirements.txt
│   └── .env.example
└── frontend/
    ├── src/
    │   ├── components/      # UploadZone, StatusView, ResultView
    │   ├── App.jsx
    │   ├── api.js
    │   └── styles.css
    └── package.json
```

## Getting Started (local development, macOS)

### Prerequisites

```bash
brew install python@3.11 node uv tesseract
```

### 1. Clone the OCR MCP servers

```bash
git clone https://github.com/WindoC/gemini-ocr-mcp.git
cd gemini-ocr-mcp && uv sync
```

Get a Gemini API key at [aistudio.google.com/apikey](https://aistudio.google.com/apikey).

### 2. Backend

```bash
cd backend
python3.11 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
pip install mcp-ocr

cp .env.example .env
# edit .env: GEMINI_API_KEY, GEMINI_OCR_MCP_DIR (absolute path), ANTHROPIC_API_KEY (optional)

uvicorn app.main:app --reload --port 8000
```

### 3. Frontend

```bash
cd frontend
npm install
npm run dev
```

Open **http://localhost:5173**.

## API Endpoints

| Method | Path | Description |
|---|---|---|
| `GET` | `/health` | Health check |
| `POST` | `/extract?schema_hint=<schema>` | Submit an image for extraction; returns `job_id` |
| `GET` | `/extract/{job_id}/status` | Poll job status |
| `GET` | `/extract/{job_id}/result` | Retrieve structured/raw result |

`schema_hint` accepts: `invoice`, `id_card`, `generic_kv`, `freeform`.

## Configuration

All OCR engine settings live in `backend/.env` (see `.env.example`). Swapping
or adding an OCR MCP server is a config change in `backend/app/config.py` —
no changes needed in the agent graph itself.

## Roadmap / Extending

- Add new structuring schemas in `app/agents/structuring.py`
- Add additional OCR MCP servers as extra fallback tiers
- Swap the in-memory job store (`app/jobs.py`) for Redis/Postgres for persistence across restarts


## Additional Details 
## 1. Prerequisites (macOS)

```bash
# Homebrew, if you don't have it
/bin/bash -c "$(curl -fsSL https://raw.githubusercontent.com/Homebrew/install/HEAD/install.sh)"

# Python 3.11+, Node 18+, uv (for the gemini-ocr-mcp server), tesseract
brew install python@3.11 node uv tesseract
```

## 2. Get the OCR MCP servers

**Primary — gemini-ocr-mcp** (vision-LLM OCR, best accuracy):

```bash
cd ~/mcp-servers   # or wherever you keep third-party servers
git clone https://github.com/WindoC/gemini-ocr-mcp.git
cd gemini-ocr-mcp
uv sync           # installs its deps into a local .venv via uv
```

Note the absolute path to this directory — you'll put it in `.env` as
`GEMINI_OCR_MCP_DIR`. Get a Gemini API key from
[aistudio.google.com/apikey](https://aistudio.google.com/apikey).

**Fallback — mcp-ocr** (local Tesseract, no API key):

```bash
pip install mcp-ocr    # installed into the backend venv in step 3, see below
```

> Before wiring either server into `mcp_client.py`, run
> `mcp dev <server command>` (or check the server's README) and confirm the
> exact tool name and argument schema with `list_tools()` — server APIs do
> change between versions, and `app/config.py` / `app/mcp_client.py` are
> where you adjust `tool_name` / argument keys if they differ from what's
> scaffolded here.

## 3. Backend setup

```bash
cd image-extract-app/backend
python3.11 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
pip install mcp-ocr        # fallback OCR server, lives in this venv

cp .env.example .env
# now edit .env:
#   GEMINI_API_KEY=...
#   GEMINI_OCR_MCP_DIR=/absolute/path/to/gemini-ocr-mcp
#   ANTHROPIC_API_KEY=...   (optional — enables LLM-based JSON structuring)
```

Run it:

```bash
uvicorn app.main:app --reload --port 8000
```

Check it's alive:

```bash
curl http://localhost:8000/health
# {"ok": true, "env": "local"}
```

## 4. Frontend setup

In a second terminal:

```bash
cd image-extract-app/frontend
npm install
npm run dev
```

Open **http://localhost:5173**. Drop an image, pick a target schema, and
watch it move through queued → running → done.

## 5. Smoke test via curl (optional, no frontend needed)

```bash
curl -X POST "http://localhost:8000/extract?schema_hint=generic_kv" \
  -F "file=@/path/to/some_image.png"
# => {"job_id": "...", "status": "queued"}

curl http://localhost:8000/extract/<job_id>/status
curl http://localhost:8000/extract/<job_id>/result
```

## 6. Running both together (optional convenience script)

```bash
#!/bin/bash
# run.sh — from the image-extract-app/ root
(cd backend && source .venv/bin/activate && uvicorn app.main:app --port 8000) &
(cd frontend && npm run dev) &
wait
```

```bash
chmod +x run.sh && ./run.sh
```

## Troubleshooting

- **"gemini-ocr-mcp" fails to launch** — confirm `uv sync` completed inside
  that repo and `GEMINI_OCR_MCP_DIR` in `.env` is an absolute path, not
  relative.
- **Every extraction falls back to Tesseract** — check `GEMINI_API_KEY` is
  set and valid; the critique agent silently falls back on any primary-server
  error, so check backend logs (`extraction_error` shows up in job notes).
- **CORS errors in the browser console** — the backend only allows
  `http://localhost:5173` by default; update `allow_origins` in
  `app/main.py` if you change the frontend port.
- **Tesseract not found** — `brew install tesseract` and make sure it's on
  `PATH` (`which tesseract`).

## Extending

- **New schema**: add an entry to `SCHEMA_PROMPTS` in
  `app/agents/structuring.py` and to the `SCHEMAS` list in
  `frontend/src/components/UploadZone.jsx`.
- **Swap OCR provider**: edit `_gemini_server()` / `_tesseract_server()` in
  `app/config.py`, or add a third `MCPServerConfig` and reference it in
  `extraction.py`.
- **Persistent job store**: swap the in-memory dict in `app/jobs.py` for
  Redis/Postgres if you need jobs to survive a backend restart.


## License

MIT

## Author

**Pradeep K. Badhai**
Email: perfecto.pradeep@gmail.com
