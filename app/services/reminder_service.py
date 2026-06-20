"""
Reminder service: checks for pending reminders and fires them.
Used by both the APScheduler job and the CLI.
"""

from datetime import datetime
from typing import Callable, Optional

from sqlalchemy.orm import Session

from app import models


def get_due_reminders(db: Session) -> list[models.FollowUpReminder]:
    return (
        db.query(models.FollowUpReminder)
        .filter(
            models.FollowUpReminder.status == models.ReminderStatus.PENDING,
            models.FollowUpReminder.scheduled_for <= datetime.utcnow(),
        )
        .order_by(models.FollowUpReminder.scheduled_for)
        .all()
    )


def get_upcoming_reminders(db: Session, days_ahead: int = 14) -> list[models.FollowUpReminder]:
    from datetime import timedelta
    cutoff = datetime.utcnow() + timedelta(days=days_ahead)
    return (
        db.query(models.FollowUpReminder)
        .filter(
            models.FollowUpReminder.status == models.ReminderStatus.PENDING,
            models.FollowUpReminder.scheduled_for <= cutoff,
        )
        .order_by(models.FollowUpReminder.scheduled_for)
        .all()
    )


def fire_due_reminders(
    db: Session,
    notify_fn: Optional[Callable[[models.FollowUpReminder], None]] = None,
) -> list[models.FollowUpReminder]:
    """
    Mark due reminders as SENT and invoke notify_fn for each.
    notify_fn receives the reminder object; defaults to printing to stdout.
    """
    due = get_due_reminders(db)
    for reminder in due:
        if notify_fn:
            notify_fn(reminder)
        else:
            _default_notify(reminder)
        reminder.status = models.ReminderStatus.SENT
        reminder.sent_at = datetime.utcnow()
    if due:
        db.commit()
    return due


def dismiss_reminder(db: Session, reminder_id: int) -> Optional[models.FollowUpReminder]:
    reminder = db.query(models.FollowUpReminder).get(reminder_id)
    if reminder:
        reminder.status = models.ReminderStatus.DISMISSED
        db.commit()
    return reminder


def complete_reminder(db: Session, reminder_id: int) -> Optional[models.FollowUpReminder]:
    reminder = db.query(models.FollowUpReminder).get(reminder_id)
    if reminder:
        reminder.status = models.ReminderStatus.COMPLETED
        db.commit()
    return reminder


def create_manual_reminder(
    db: Session,
    patient_id: int,
    message: str,
    scheduled_for: datetime,
    assessment_id: Optional[int] = None,
) -> models.FollowUpReminder:
    reminder = models.FollowUpReminder(
        patient_id=patient_id,
        assessment_id=assessment_id,
        scheduled_for=scheduled_for,
        message=message,
        status=models.ReminderStatus.PENDING,
    )
    db.add(reminder)
    db.commit()
    db.refresh(reminder)
    return reminder


def _default_notify(reminder: models.FollowUpReminder) -> None:
    patient = reminder.patient
    print(
        f"\n🔔 FOLLOW-UP DUE [{reminder.scheduled_for.strftime('%Y-%m-%d')}]\n"
        f"   Patient : {patient.first_name} {patient.last_name} (MRN: {patient.mrn})\n"
        f"   Message : {reminder.message[:200]}...\n"
        f"   ID      : {reminder.id}\n"
    )
