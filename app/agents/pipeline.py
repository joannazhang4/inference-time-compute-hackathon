"""
Orchestrates Agents 1 → 2 → 3 and persists results to the database.
"""

from datetime import datetime, timedelta
from typing import Optional

from sqlalchemy.orm import Session

from app import models
from app.agents import intake_agent, judge_agent, action_agent
from app.services.patient_service import get_patient_summary


ACTION_TYPE_MAP = {
    "proceed_recruitment": models.ActionType.PROCEED_RECRUITMENT,
    "coordinator_review":  models.ActionType.COORDINATOR_REVIEW,
    "follow_up_weeks":     models.ActionType.FOLLOW_UP_WEEKS,
    "disqualified":        models.ActionType.DISQUALIFIED,
}

PRIORITY_MAP = {
    "high":   models.ActionPriority.HIGH,
    "medium": models.ActionPriority.MEDIUM,
    "low":    models.ActionPriority.LOW,
}


def _trial_to_dict(trial: models.ClinicalTrial) -> dict:
    return {
        "trial_id": trial.trial_id,
        "title": trial.title,
        "description": trial.description,
        "phase": trial.phase,
        "min_age": trial.min_age,
        "max_age": trial.max_age,
        "gender_requirement": trial.gender_requirement,
        "required_diagnoses": trial.required_diagnoses or [],
        "excluded_diagnoses": trial.excluded_diagnoses or [],
        "required_medications": trial.required_medications or [],
        "excluded_medications": trial.excluded_medications or [],
        "required_lab_criteria": trial.required_lab_criteria or [],
        "excluded_allergies": trial.excluded_allergies or [],
        "additional_criteria": trial.additional_criteria,
    }


def run_pipeline(
    db: Session,
    patient_id: int,
    trial_id: int,
    force_rerun: bool = False,
) -> models.EligibilityAssessment:
    """
    Run the full 3-agent pipeline for a patient × trial pair.
    Returns the saved EligibilityAssessment record.
    """
    patient = db.query(models.Patient).get(patient_id)
    trial = db.query(models.ClinicalTrial).get(trial_id)

    if patient is None:
        raise ValueError(f"Patient {patient_id} not found")
    if trial is None:
        raise ValueError(f"Trial {trial_id} not found")

    # Check for existing assessment
    existing = (
        db.query(models.EligibilityAssessment)
        .filter_by(patient_id=patient_id, trial_id=trial_id)
        .first()
    )
    if existing and not force_rerun:
        return existing

    patient_summary = get_patient_summary(patient)
    trial_dict = _trial_to_dict(trial)

    # ── Agent 1: Intake & Scoring ─────────────────────────────────────────
    a1 = intake_agent.run(patient_summary, trial_dict)

    # ── Agent 2: Judge ────────────────────────────────────────────────────
    a2 = judge_agent.run(patient_summary, trial_dict, a1)

    # Use Agent 2's corrected composite if it disagreed
    final_composite = (
        a2.get("final_composite_score", a1["composite_score"])
        if not a2.get("agrees_with_agent1", True)
        else a1["composite_score"]
    )
    final_eligible = (
        a2.get("final_is_eligible", a1["is_eligible"])
        if not a2.get("agrees_with_agent1", True)
        else a1["is_eligible"]
    )

    # ── Agent 3: Action ───────────────────────────────────────────────────
    a3 = action_agent.run(patient_summary, trial_dict, a1, a2)

    # ── Persist ──────────────────────────────────────────────────────────
    scores = a1.get("scores", {})

    if existing:
        assessment = existing
    else:
        assessment = models.EligibilityAssessment(
            patient_id=patient_id,
            trial_id=trial_id,
        )
        db.add(assessment)

    # Agent 1 scores
    assessment.score_diagnosis_match = scores.get("diagnosis_match")
    assessment.score_exclusion_check = scores.get("exclusion_check")
    assessment.score_age_eligibility = scores.get("age_eligibility")
    assessment.score_medications      = scores.get("medications")
    assessment.score_labs_vitals      = scores.get("labs_vitals")
    assessment.score_allergies        = scores.get("allergies")
    assessment.score_social_history   = scores.get("social_history")
    assessment.composite_score        = final_composite
    assessment.is_eligible            = final_eligible
    assessment.agent1_reasoning       = a1.get("reasoning")
    assessment.agent1_structured_data = a1

    # Agent 2 verdict
    assessment.agent2_verdict   = a2.get("agrees_with_agent1")
    assessment.agent2_confidence = a2.get("confidence")
    assessment.agent2_reasoning = a2.get("reasoning")
    assessment.agent2_overrides = a2.get("score_corrections", {})

    # Agent 3 action
    action_str = a3.get("action_type", "coordinator_review")
    assessment.action_type       = ACTION_TYPE_MAP.get(action_str, models.ActionType.COORDINATOR_REVIEW)
    assessment.action_priority   = PRIORITY_MAP.get(a3.get("priority", "medium"), models.ActionPriority.MEDIUM)
    assessment.action_reasoning  = a3.get("reasoning")
    assessment.follow_up_weeks   = a3.get("follow_up_weeks")
    assessment.coordinator_notes = a3.get("coordinator_notes")
    assessment.updated_at        = datetime.utcnow()

    db.flush()

    # ── Create follow-up reminder if needed ──────────────────────────────
    if assessment.action_type == models.ActionType.FOLLOW_UP_WEEKS and assessment.follow_up_weeks:
        _create_follow_up_reminder(db, patient, assessment, a3)

    db.commit()
    db.refresh(assessment)
    return assessment


def _create_follow_up_reminder(
    db: Session,
    patient: models.Patient,
    assessment: models.EligibilityAssessment,
    a3_result: dict,
) -> models.FollowUpReminder:
    weeks = assessment.follow_up_weeks or 4
    scheduled = datetime.utcnow() + timedelta(weeks=weeks)

    reminder = models.FollowUpReminder(
        patient_id=patient.id,
        assessment_id=assessment.id,
        scheduled_for=scheduled,
        message=(
            f"Follow-up required for {patient.first_name} {patient.last_name} "
            f"(MRN: {patient.mrn}) regarding trial {assessment.trial.trial_id}.\n\n"
            f"Recruiter note: {a3_result.get('recruiter_message', '')}\n\n"
            f"Next steps:\n" + "\n".join(f"• {s}" for s in a3_result.get("next_steps", []))
        ),
        status=models.ReminderStatus.PENDING,
    )
    db.add(reminder)
    return reminder
