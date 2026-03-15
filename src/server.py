from __future__ import annotations

import logging
import os
from pathlib import Path

from dotenv import load_dotenv
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from src.models import IncidentPayload, CopilotResponse
from src.orchestrator import process_incident

load_dotenv()

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s %(levelname)s %(name)s — %(message)s",
)
logger = logging.getLogger(__name__)

app = FastAPI(title="On-Call Copilot", version="1.0.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

UI_PATH = Path(__file__).parent.parent / "ui" / "index.html"
EXAMPLES_PATH = Path(__file__).parent.parent / "examples"

# Serve example files at /examples/*
if EXAMPLES_PATH.exists():
    app.mount("/examples", StaticFiles(directory=str(EXAMPLES_PATH)), name="examples")


@app.get("/")
async def serve_ui() -> FileResponse:
    if not UI_PATH.exists():
        raise HTTPException(status_code=404, detail="UI not found")
    return FileResponse(UI_PATH, media_type="text/html")


@app.get("/health")
async def health() -> dict:
    return {"status": "ok", "model": os.environ.get("ANTHROPIC_MODEL", "claude-sonnet-4-6")}


@app.post("/process", response_model=CopilotResponse)
async def process(payload: IncidentPayload) -> CopilotResponse:
    try:
        result = await process_incident(payload)
    except Exception as exc:
        logger.exception("Unhandled error processing incident %s", payload.incident_id)
        raise HTTPException(status_code=500, detail=str(exc)) from exc
    return result
