import asyncio
from datetime import datetime
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Request
from fastapi.responses import StreamingResponse
from pydantic import BaseModel
from sqlalchemy.orm import Session

from app.database import get_db
from app.services import reminder_service

router = APIRouter(prefix="/reminders", tags=["reminders"])

# All active SSE subscriber queues — one per open /reminders/events connection
_subscribers: list[asyncio.Queue] = []


def broadcast_reminder_event(payload: str) -> None:
    """Push a raw SSE payload string to all connected coordinator browsers."""
    for q in list(_subscribers):
        try:
            q.put_nowait(payload)
        except asyncio.QueueFull:
            pass


class ReminderCreate(BaseModel):
    patient_id: int
    message: str
    scheduled_for: datetime
    assessment_id: Optional[int] = None


@router.get("/events")
async def reminder_events(request: Request):
    """SSE stream — coordinator portal subscribes here for live reminder push."""
    q: asyncio.Queue = asyncio.Queue(maxsize=50)
    _subscribers.append(q)

    async def generator():
        try:
            # Send a heartbeat immediately so the browser knows the stream is alive
            yield "event: ping\ndata: {}\n\n"
            while True:
                if await request.is_disconnected():
                    break
                try:
                    payload = await asyncio.wait_for(q.get(), timeout=25)
                    yield payload
                except asyncio.TimeoutError:
                    yield "event: ping\ndata: {}\n\n"
        finally:
            _subscribers.remove(q)

    return StreamingResponse(
        generator(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "X-Accel-Buffering": "no",
        },
    )


@router.get("/due")
def get_due_reminders(db: Session = Depends(get_db)):
    reminders = reminder_service.get_due_reminders(db)
    return _serialize_list(reminders)


@router.get("/upcoming")
def get_upcoming_reminders(days_ahead: int = 14, db: Session = Depends(get_db)):
    reminders = reminder_service.get_upcoming_reminders(db, days_ahead)
    return _serialize_list(reminders)


@router.post("/")
def create_reminder(payload: ReminderCreate, db: Session = Depends(get_db)):
    reminder = reminder_service.create_manual_reminder(
        db,
        patient_id=payload.patient_id,
        message=payload.message,
        scheduled_for=payload.scheduled_for,
        assessment_id=payload.assessment_id,
    )
    return {"message": "Reminder created", "reminder_id": reminder.id}


@router.post("/{reminder_id}/fire")
def fire_reminder(reminder_id: int, db: Session = Depends(get_db)):
    """Manually trigger a reminder (mark as sent)."""
    reminder = db.query(__import__("app.models", fromlist=["FollowUpReminder"]).FollowUpReminder).get(reminder_id)
    if not reminder:
        raise HTTPException(status_code=404, detail="Reminder not found")
    reminder_service.fire_due_reminders(db)
    return {"message": f"Reminder {reminder_id} processed"}


@router.post("/test/coordinator-review")
def test_coordinator_review_reminder(
    patient_id: int,
    assessment_id: int,
    db: Session = Depends(get_db),
):
    """
    Dev/test endpoint: immediately fires a coordinator-review reminder
    for the given patient+assessment without waiting for the 14-day delay.
    Useful for end-to-end SSE testing.
    """
    from app import models as m
    from datetime import timedelta
    from sqlalchemy import text as _text

    patient = db.query(m.Patient).get(patient_id)
    assessment = db.query(m.EligibilityAssessment).get(assessment_id)
    if not patient:
        raise HTTPException(status_code=404, detail="Patient not found")
    if not assessment:
        raise HTTPException(status_code=404, detail="Assessment not found")

    reminder = m.FollowUpReminder(
        patient_id=patient.id,
        assessment_id=assessment.id,
        scheduled_for=datetime.utcnow() + timedelta(seconds=5),  # fires almost immediately
        message=(
            f"[TEST — Coordinator Review] {patient.first_name} {patient.last_name} "
            f"(MRN: {patient.mrn}) needs manual review for trial {assessment.trial.trial_id}. "
            f"Please assess eligibility and decide next steps."
        ),
        status=m.ReminderStatus.PENDING,
    )
    db.add(reminder)
    db.commit()
    db.refresh(reminder)
    reminder_service.pg_notify_reminder(db, reminder, event="new")
    return {"reminder_id": reminder.id, "scheduled_for": reminder.scheduled_for.isoformat()}


@router.post("/{reminder_id}/dismiss")
def dismiss_reminder(reminder_id: int, db: Session = Depends(get_db)):
    r = reminder_service.dismiss_reminder(db, reminder_id)
    if not r:
        raise HTTPException(status_code=404, detail="Reminder not found")
    return {"message": "Reminder dismissed"}


@router.post("/{reminder_id}/complete")
def complete_reminder(reminder_id: int, db: Session = Depends(get_db)):
    r = reminder_service.complete_reminder(db, reminder_id)
    if not r:
        raise HTTPException(status_code=404, detail="Reminder not found")
    return {"message": "Reminder marked complete"}


def _serialize_list(reminders):
    return [
        {
            "id": r.id,
            "patient_id": r.patient_id,
            "patient_name": f"{r.patient.first_name} {r.patient.last_name}".strip(),
            "mrn": r.patient.mrn,
            "scheduled_for": r.scheduled_for.isoformat(),
            "message": r.message,
            "status": r.status,
            "assessment_id": r.assessment_id,
        }
        for r in reminders
    ]
