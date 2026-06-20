"""
Reminder service: checks for pending reminders and fires them.
Used by both the APScheduler job and the CLI.
"""

import json
from datetime import datetime
from typing import Callable, Optional

from sqlalchemy import text
from sqlalchemy.orm import Session

from app import models


def pg_notify_reminder(db: Session, reminder: models.FollowUpReminder, event: str = "new") -> None:
    """Emit a PostgreSQL NOTIFY on the ba_reminders channel."""
    try:
        payload = json.dumps({
            "event": event,
            "id": reminder.id,
            "patient_name": f"{reminder.patient.first_name} {reminder.patient.last_name}".strip(),
            "mrn": reminder.patient.mrn,
            "scheduled_for": reminder.scheduled_for.isoformat(),
            "message": (reminder.message or "")[:200],
        })
        db.execute(text("SELECT pg_notify('ba_reminders', :p)"), {"p": payload})
    except Exception:
        pass  # non-critical — notification best-effort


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
        # Push each fired reminder to connected coordinator clients
        for reminder in due:
            pg_notify_reminder(db, reminder, event="new")
    return due


def dismiss_reminder(db: Session, reminder_id: int) -> Optional[models.FollowUpReminder]:
    reminder = db.query(models.FollowUpReminder).get(reminder_id)
    if reminder:
        reminder.status = models.ReminderStatus.DISMISSED
        db.commit()
    return reminder


def complete_reminder(db: Session, reminder_id: int) -> Optional[models.FollowUpReminder]:
    reminder = db.query(models.FollowUpReminder).get(reminder_id)
    if not reminder:
        return None

    reminder.status = models.ReminderStatus.COMPLETED
    db.commit()
    pg_notify_reminder(db, reminder, event="completed")

    # Auto-renew: if the linked assessment is still coordinator_review, schedule the next nudge
    _maybe_renew_coordinator_review(db, reminder)
    return reminder


def _maybe_renew_coordinator_review(db: Session, completed: models.FollowUpReminder) -> None:
    """If the assessment is still coordinator_review, create the next 14-day reminder."""
    if not completed.assessment_id:
        return
    assessment = db.query(models.EligibilityAssessment).get(completed.assessment_id)
    if not assessment:
        return
    from app import models as m
    if assessment.action_type != m.ActionType.COORDINATOR_REVIEW:
        return

    from datetime import timedelta
    from app.agents.pipeline import COORDINATOR_REVIEW_INTERVAL_DAYS
    patient = assessment.patient
    next_scheduled = datetime.utcnow() + timedelta(days=COORDINATOR_REVIEW_INTERVAL_DAYS)
    new_reminder = m.FollowUpReminder(
        patient_id=patient.id,
        assessment_id=assessment.id,
        scheduled_for=next_scheduled,
        message=(
            f"[Coordinator Review — Follow-up] {patient.first_name} {patient.last_name} "
            f"(MRN: {patient.mrn}) is still pending review for trial {assessment.trial.trial_id}. "
            f"Please review and action this case."
        ),
        status=m.ReminderStatus.PENDING,
    )
    db.add(new_reminder)
    db.commit()
    db.refresh(new_reminder)
    pg_notify_reminder(db, new_reminder, event="new")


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
    pg_notify_reminder(db, reminder, event="new")
    return reminder


def _default_notify(reminder: models.FollowUpReminder) -> None:
    patient = reminder.patient
    print(
        f"\n🔔 FOLLOW-UP DUE [{reminder.scheduled_for.strftime('%Y-%m-%d')}]\n"
        f"   Patient : {patient.first_name} {patient.last_name} (MRN: {patient.mrn})\n"
        f"   Message : {reminder.message[:200]}...\n"
        f"   ID      : {reminder.id}\n"
    )
