"""
Clinical Trial Recruiter Platform — FastAPI application entry point.
"""

import os
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from app.database import init_db
from app.api import patients, trials, reminders
from app import scheduler

STATIC_DIR = Path(__file__).parent / "static"


@asynccontextmanager
async def lifespan(app: FastAPI):
    init_db()
    scheduler.start()
    yield
    scheduler.stop()


app = FastAPI(
    title="Clinical Trial Recruiter Platform",
    description=(
        "AI-powered platform for assessing patient eligibility for clinical trials. "
        "Uses a 3-agent pipeline: intake, judge, and action planner."
    ),
    version="1.0.0",
    lifespan=lifespan,
)

app.include_router(patients.router)
app.include_router(trials.router)
app.include_router(reminders.router)

# Serve static files (JS, CSS, etc.) at /static/*
app.mount("/static", StaticFiles(directory=str(STATIC_DIR)), name="static")


@app.get("/health")
def health():
    return {"status": "ok"}


# Catch-all: serve the SPA for any unmatched route
@app.get("/{full_path:path}")
def serve_spa(full_path: str):
    return FileResponse(str(STATIC_DIR / "index.html"))
