from datetime import datetime
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy.orm import Session

from app.database import get_db
from app.services import reminder_service

router = APIRouter(prefix="/reminders", tags=["reminders"])


class ReminderCreate(BaseModel):
    patient_id: int
    message: str
    scheduled_for: datetime
    assessment_id: Optional[int] = None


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
