"""
Clinical Trial Recruiter Platform — FastAPI application entry point.
"""

import asyncio
import logging
import os
import select
import threading
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from app.database import init_db
from app.api import patients, trials, reminders, auth
from app import scheduler

STATIC_DIR = Path(__file__).parent / "static"
logger = logging.getLogger(__name__)


def _pg_listen_thread(loop: asyncio.AbstractEventLoop) -> None:
    """
    Background thread: opens a raw psycopg2 connection, LISTENs on the
    'ba_reminders' channel, and forwards each notification to all SSE subscribers.
    Reconnects automatically on error.
    """
    import time

    db_url = os.getenv("DATABASE_URL", "postgresql://postgres:password@localhost:5432/clinical_recruiter")
    try:
        import psycopg2
    except ImportError:
        logger.warning("psycopg2 not available — LISTEN/NOTIFY disabled")
        return

    while True:
        conn = None
        try:
            conn = psycopg2.connect(db_url)
            conn.set_isolation_level(0)  # autocommit — required for LISTEN
            with conn.cursor() as cur:
                cur.execute("LISTEN ba_reminders;")
            logger.info("pg LISTEN ba_reminders active")

            while True:
                if select.select([conn], [], [], 5)[0]:
                    conn.poll()
                    while conn.notifies:
                        notify = conn.notifies.pop(0)
                        payload = f"event: reminder\ndata: {notify.payload}\n\n"
                        asyncio.run_coroutine_threadsafe(
                            _async_broadcast(payload), loop
                        )
        except Exception as exc:
            logger.warning("pg LISTEN error (%s) — reconnecting in 10 s", exc)
            time.sleep(10)
        finally:
            if conn:
                try:
                    conn.close()
                except Exception:
                    pass


async def _async_broadcast(payload: str) -> None:
    from app.api.reminders import broadcast_reminder_event
    broadcast_reminder_event(payload)


@asynccontextmanager
async def lifespan(app: FastAPI):
    init_db()
    scheduler.start()

    loop = asyncio.get_event_loop()
    t = threading.Thread(target=_pg_listen_thread, args=(loop,), daemon=True, name="pg-listen")
    t.start()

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

app.include_router(auth.router)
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
