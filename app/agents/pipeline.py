"""
2-Agent Pipeline:
  1. top-k chunk retrieval (pre-processing)
  2. Agent 1  — initial assessment with focused context
  3. Agent 2  — critique → identifies data gaps
  4. gap-filling retrieval (gaps as queries → pull missing chunks)
  5. Agent 1  — refinement with gap-filling context
  6. Agent 2  — final verdict + recruiter action
"""

import os
from datetime import datetime, timedelta

from sqlalchemy.orm import Session

from app import models
from app.agents import intake_agent, judge_agent

USE_DEPENDENCY_PIPELINE = os.getenv("USE_DEPENDENCY_PIPELINE", "false").lower() == "true"
from app.services.patient_service import get_patient_summary
from app.services.retrieval import (
    sections_to_chunks,
    build_eligibility_query,
    top_k_chunks,
    retrieve_gap_chunks,
)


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

# How many chunks to retrieve in initial top-K pass
TOP_K_INITIAL = 6
# How many additional chunks to retrieve per identified gap
TOP_K_PER_GAP = 3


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
    include_timeline: bool = True,
) -> tuple[models.EligibilityAssessment, dict]:
    """
    Run the 2-agent pipeline for a patient × trial pair.
    Returns (assessment, pipeline_steps) where pipeline_steps contains
    the intermediate outputs of all 4 agent invocations.
    """
    if USE_DEPENDENCY_PIPELINE:
        from app.agents.dep_orchestrator import DependencyOrchestrator
        result = DependencyOrchestrator(db).run(patient_id, trial_id, include_timeline=include_timeline)
        return _persist_dep_result(db, patient_id, trial_id, result, force_rerun)

    patient = db.query(models.Patient).get(patient_id)
    trial   = db.query(models.ClinicalTrial).get(trial_id)

    if patient is None:
        raise ValueError(f"Patient {patient_id} not found")
    if trial is None:
        raise ValueError(f"Trial {trial_id} not found")

    existing = (
        db.query(models.EligibilityAssessment)
        .filter_by(patient_id=patient_id, trial_id=trial_id)
        .first()
    )
    if existing and not force_rerun:
        # Reconstruct steps from stored data for display consistency
        steps = {
            "a1_initial": existing.agent1_structured_data or {},
            "critique": {"reasoning": existing.agent2_reasoning, "data_gaps": [], "score_corrections": existing.agent2_overrides or {}},
            "a1_refined": existing.agent1_structured_data or {},
            "a2_final": {
                "reasoning": existing.agent2_reasoning,
                "agrees_with_agent1": existing.agent2_verdict,
                "confidence": existing.agent2_confidence,
                "score_corrections": existing.agent2_overrides or {},
                "action_type": existing.action_type.value if existing.action_type else None,
                "priority": existing.action_priority.value if existing.action_priority else None,
                "recruiter_message": existing.action_reasoning,
                "coordinator_notes": existing.coordinator_notes,
                "follow_up_weeks": existing.follow_up_weeks,
            },
        }
        return existing, steps

    patient_summary = get_patient_summary(patient)
    trial_dict = _trial_to_dict(trial)

    # ── Step 1: top-K chunk retrieval ─────────────────────────────────────
    chunks = sections_to_chunks(patient_summary.get("raw_sections") or {})
    eligibility_query = build_eligibility_query(trial_dict)
    focused_chunks = top_k_chunks(chunks, eligibility_query, k=TOP_K_INITIAL)

    # ── Step 2: Agent 1 — initial assessment with focused context ─────────
    a1 = intake_agent.run(patient_summary, trial_dict, focused_chunks)

    # ── Step 3: Agent 2 — critique, identifies data gaps ─────────────────
    critique = judge_agent.critique(patient_summary, trial_dict, a1)

    # ── Step 4: gap-filling retrieval ─────────────────────────────────────
    # Merge gaps from both Agent 1 and Agent 2's critique for broader coverage
    all_gaps = list({
        *a1.get("data_gaps", []),
        *critique.get("data_gaps", []),
    })
    gap_chunks = retrieve_gap_chunks(
        chunks,
        all_gaps,
        already_included=focused_chunks,
        k_per_gap=TOP_K_PER_GAP,
    )

    # ── Step 5: Agent 1 refinement with gap-filling context ───────────────
    a1_refined = intake_agent.refine(patient_summary, trial_dict, a1, gap_chunks)

    # ── Step 6: Agent 2 final verdict + action ────────────────────────────
    a2_final = judge_agent.final(patient_summary, trial_dict, a1_refined, critique)

    # Resolve final scores from Agent 2's verdict
    final_composite = (
        a2_final.get("final_composite_score", a1_refined["composite_score"])
        if not a2_final.get("agrees_with_agent1", True)
        else a1_refined["composite_score"]
    )
    final_eligible = (
        a2_final.get("final_is_eligible", a1_refined["is_eligible"])
        if not a2_final.get("agrees_with_agent1", True)
        else a1_refined["is_eligible"]
    )

    # ── Persist ───────────────────────────────────────────────────────────
    scores = a1_refined.get("scores", {})

    if existing:
        assessment = existing
    else:
        assessment = models.EligibilityAssessment(
            patient_id=patient_id,
            trial_id=trial_id,
        )
        db.add(assessment)

    assessment.score_diagnosis_match = scores.get("diagnosis_match")
    assessment.score_exclusion_check = scores.get("exclusion_check")
    assessment.score_age_eligibility = scores.get("age_eligibility")
    assessment.score_medications      = scores.get("medications")
    assessment.score_labs_vitals      = scores.get("labs_vitals")
    assessment.score_allergies        = scores.get("allergies")
    assessment.score_social_history   = scores.get("social_history")
    assessment.composite_score        = final_composite
    assessment.is_eligible            = final_eligible
    assessment.agent1_reasoning       = a1_refined.get("reasoning")
    assessment.agent1_structured_data = a1_refined

    assessment.agent2_verdict    = a2_final.get("agrees_with_agent1")
    assessment.agent2_confidence = a2_final.get("confidence")
    assessment.agent2_reasoning  = a2_final.get("reasoning")
    assessment.agent2_overrides  = a2_final.get("score_corrections", {})

    action_str = a2_final.get("action_type", "coordinator_review")
    assessment.action_type       = ACTION_TYPE_MAP.get(action_str, models.ActionType.COORDINATOR_REVIEW)
    assessment.action_priority   = PRIORITY_MAP.get(a2_final.get("priority", "medium"), models.ActionPriority.MEDIUM)
    assessment.action_reasoning  = a2_final.get("reasoning")
    assessment.follow_up_weeks   = a2_final.get("follow_up_weeks")
    assessment.coordinator_notes = a2_final.get("coordinator_notes")
    assessment.updated_at        = datetime.utcnow()

    db.flush()

    reminder = None
    if assessment.action_type == models.ActionType.FOLLOW_UP_WEEKS and assessment.follow_up_weeks:
        reminder = _create_follow_up_reminder(db, patient, assessment, a2_final)
    elif assessment.action_type == models.ActionType.COORDINATOR_REVIEW:
        reminder = _create_coordinator_review_reminder(db, patient, assessment, a2_final)

    db.commit()
    db.refresh(assessment)

    if reminder:
        from app.services.reminder_service import pg_notify_reminder
        db.refresh(reminder)
        pg_notify_reminder(db, reminder, event="new")

    pipeline_steps = {
        "a1_initial": a1,
        "critique": critique,
        "a1_refined": a1_refined,
        "a2_final": a2_final,
    }
    return assessment, pipeline_steps


def _create_follow_up_reminder(
    db: Session,
    patient: models.Patient,
    assessment: models.EligibilityAssessment,
    a2_final: dict,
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
            f"Recruiter note: {a2_final.get('recruiter_message', '')}\n\n"
            f"Next steps:\n" + "\n".join(f"• {s}" for s in a2_final.get("next_steps", []))
        ),
        status=models.ReminderStatus.PENDING,
    )
    db.add(reminder)
    return reminder


def _persist_dep_result(
    db: Session,
    patient_id: int,
    trial_id: int,
    result: dict,
    force_rerun: bool,
) -> tuple[models.EligibilityAssessment, dict]:
    """Map dependency pipeline result to the existing assessment model and persist."""
    patient = db.query(models.Patient).get(patient_id)
    trial   = db.query(models.ClinicalTrial).get(trial_id)

    existing = (
        db.query(models.EligibilityAssessment)
        .filter_by(patient_id=patient_id, trial_id=trial_id)
        .first()
    )
    if existing and not force_rerun:
        steps = {"dep_pipeline": result}
        return existing, steps

    if existing:
        assessment = existing
    else:
        assessment = models.EligibilityAssessment(patient_id=patient_id, trial_id=trial_id)
        db.add(assessment)

    scores = result.get("scores") or {}
    assessment.score_diagnosis_match = scores.get("diagnosis_match")
    assessment.score_exclusion_check = scores.get("exclusion_check")
    assessment.score_age_eligibility = scores.get("age_eligibility")
    assessment.score_medications      = scores.get("medications")
    assessment.score_labs_vitals      = scores.get("labs_vitals")
    assessment.score_allergies        = scores.get("allergies")
    assessment.score_social_history   = scores.get("social_history")
    assessment.composite_score        = result.get("composite_score")
    assessment.is_eligible            = result.get("is_eligible")
    assessment.agent1_reasoning       = result.get("reasoning")
    assessment.agent1_structured_data = result
    assessment.agent2_verdict         = result.get("is_eligible")
    assessment.agent2_confidence      = "high" if result.get("composite_score") else "low"
    assessment.agent2_reasoning       = result.get("reasoning")
    assessment.agent2_overrides       = {}

    action_str = result.get("action_type", "coordinator_review")
    assessment.action_type     = ACTION_TYPE_MAP.get(action_str, models.ActionType.COORDINATOR_REVIEW)
    assessment.action_priority = PRIORITY_MAP.get(result.get("priority", "medium"), models.ActionPriority.MEDIUM)
    assessment.action_reasoning  = result.get("recruiter_message")
    assessment.coordinator_notes = result.get("coordinator_notes")
    assessment.updated_at        = datetime.utcnow()

    db.flush()

    reminder = None
    if assessment.action_type == models.ActionType.COORDINATOR_REVIEW:
        reminder = _create_coordinator_review_reminder(db, patient, assessment, result)

    db.commit()
    db.refresh(assessment)

    if reminder:
        from app.services.reminder_service import pg_notify_reminder
        db.refresh(reminder)
        pg_notify_reminder(db, reminder, event="new")

    return assessment, {"dep_pipeline": result}


COORDINATOR_REVIEW_INTERVAL_DAYS = 14


def _create_coordinator_review_reminder(
    db: Session,
    patient: models.Patient,
    assessment: models.EligibilityAssessment,
    a2_final: dict,
    delay_days: int = COORDINATOR_REVIEW_INTERVAL_DAYS,
) -> models.FollowUpReminder:
    scheduled = datetime.utcnow() + timedelta(days=delay_days)
    reminder = models.FollowUpReminder(
        patient_id=patient.id,
        assessment_id=assessment.id,
        scheduled_for=scheduled,
        message=(
            f"[Coordinator Review Required] {patient.first_name} {patient.last_name} "
            f"(MRN: {patient.mrn}) is pending manual review for trial {assessment.trial.trial_id}.\n\n"
            f"Notes: {a2_final.get('coordinator_notes') or a2_final.get('recruiter_message', 'No additional notes.')}\n\n"
            f"Action: Review the eligibility assessment and decide whether to proceed, schedule follow-up, or disqualify."
        ),
        status=models.ReminderStatus.PENDING,
    )
    db.add(reminder)
    return reminder
