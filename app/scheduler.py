"""
APScheduler-based background reminder engine.
Runs as part of the FastAPI process; fires due reminders every 15 minutes.
"""

import logging
from apscheduler.schedulers.background import BackgroundScheduler
from apscheduler.triggers.interval import IntervalTrigger

from app.database import SessionLocal
from app.services import reminder_service

logger = logging.getLogger(__name__)

_scheduler: BackgroundScheduler | None = None


def _check_reminders() -> None:
    db = SessionLocal()
    try:
        fired = reminder_service.fire_due_reminders(db)
        if fired:
            logger.info("Fired %d reminder(s)", len(fired))
    except Exception as exc:
        logger.exception("Reminder check failed: %s", exc)
    finally:
        db.close()


def start() -> BackgroundScheduler:
    global _scheduler
    if _scheduler and _scheduler.running:
        return _scheduler

    _scheduler = BackgroundScheduler()
    _scheduler.add_job(
        _check_reminders,
        trigger=IntervalTrigger(minutes=15),
        id="reminder_check",
        name="Check and fire due follow-up reminders",
        replace_existing=True,
    )
    _scheduler.start()
    logger.info("Reminder scheduler started (interval: 15 min)")
    return _scheduler


def stop() -> None:
    global _scheduler
    if _scheduler and _scheduler.running:
        _scheduler.shutdown(wait=False)
        logger.info("Reminder scheduler stopped")
