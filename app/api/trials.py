from datetime import datetime
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from typing import Optional
from sqlalchemy.orm import Session

from app.database import get_db
from app import models
from app.agents.pipeline import run_pipeline
from cli import _seed_example_trials

router = APIRouter(prefix="/trials", tags=["trials"])


class TrialCreate(BaseModel):
    trial_id: str
    title: str
    description: Optional[str] = None
    phase: Optional[str] = None
    sponsor: Optional[str] = None
    recruitment_deadline: Optional[datetime] = None
    min_age: Optional[int] = None
    max_age: Optional[int] = None
    gender_requirement: Optional[str] = "any"
    required_diagnoses: Optional[list[str]] = []
    excluded_diagnoses: Optional[list[str]] = []
    required_medications: Optional[list[str]] = []
    excluded_medications: Optional[list[str]] = []
    required_lab_criteria: Optional[list[dict]] = []
    excluded_allergies: Optional[list[str]] = []
    additional_criteria: Optional[str] = None


class PhaseCreate(BaseModel):
    phase_number: int
    phase_name: str
    recruitment_deadline: datetime
    notes: Optional[str] = None


def _is_recruitment_open(trial: models.ClinicalTrial) -> tuple[bool, str]:
    """Return (open, reason). Multi-phase: open if any phase deadline is still future."""
    now = datetime.utcnow()
    if trial.phases:
        open_phases = [p for p in trial.phases if p.recruitment_deadline > now]
        if open_phases:
            return True, ""
        latest = max(trial.phases, key=lambda p: p.recruitment_deadline)
        return False, (
            f"All recruitment phases have closed. "
            f"The last deadline was {latest.recruitment_deadline.date()} ({latest.phase_name})."
        )
    if trial.recruitment_deadline and trial.recruitment_deadline < now:
        return False, (
            f"Recruitment closed on {trial.recruitment_deadline.date()}."
        )
    return True, ""


@router.post("/seed")
def seed_trials(db: Session = Depends(get_db)):
    """Seed the database with example clinical trials."""
    _seed_example_trials(db)
    return {"message": "Example trials seeded"}


@router.get("/")
def list_trials(db: Session = Depends(get_db)):
    rows = []
    for t in db.query(models.ClinicalTrial).all():
        open_, _ = _is_recruitment_open(t)
        rows.append({
            "id": t.id,
            "trial_id": t.trial_id,
            "title": t.title,
            "phase": t.phase,
            "status": t.status,
            "recruitment_deadline": t.recruitment_deadline.isoformat() if t.recruitment_deadline else None,
            "recruitment_open": open_,
        })
    return rows


@router.post("/")
def create_trial(trial_in: TrialCreate, db: Session = Depends(get_db)):
    existing = db.query(models.ClinicalTrial).filter_by(trial_id=trial_in.trial_id).first()
    if existing:
        raise HTTPException(status_code=409, detail=f"Trial {trial_in.trial_id} already exists")
    trial = models.ClinicalTrial(**trial_in.model_dump())
    db.add(trial)
    db.commit()
    db.refresh(trial)
    return {"message": "Trial created", "id": trial.id, "trial_id": trial.trial_id}


@router.get("/{trial_id}")
def get_trial(trial_id: str, db: Session = Depends(get_db)):
    trial = db.query(models.ClinicalTrial).filter_by(trial_id=trial_id).first()
    if not trial:
        raise HTTPException(status_code=404, detail="Trial not found")
    open_, _ = _is_recruitment_open(trial)
    data = {c.name: getattr(trial, c.name) for c in trial.__table__.columns}
    data["recruitment_open"] = open_
    data["phases"] = [
        {
            "id": p.id,
            "phase_number": p.phase_number,
            "phase_name": p.phase_name,
            "recruitment_deadline": p.recruitment_deadline.isoformat(),
            "notes": p.notes,
        }
        for p in trial.phases
    ]
    return data


# ---------------------------------------------------------------------------
# Phase management endpoints
# ---------------------------------------------------------------------------

@router.post("/{trial_id}/phases")
def add_phase(trial_id: str, phase_in: PhaseCreate, db: Session = Depends(get_db)):
    """Add a recruitment phase (with its own deadline) to a multi-phase trial."""
    trial = db.query(models.ClinicalTrial).filter_by(trial_id=trial_id).first()
    if not trial:
        raise HTTPException(status_code=404, detail="Trial not found")
    phase = models.TrialPhase(trial_id=trial.id, **phase_in.model_dump())
    db.add(phase)
    db.commit()
    db.refresh(phase)
    return {
        "message": "Phase added",
        "phase_id": phase.id,
        "phase_name": phase.phase_name,
        "recruitment_deadline": phase.recruitment_deadline.isoformat(),
    }


@router.get("/{trial_id}/phases")
def list_phases(trial_id: str, db: Session = Depends(get_db)):
    trial = db.query(models.ClinicalTrial).filter_by(trial_id=trial_id).first()
    if not trial:
        raise HTTPException(status_code=404, detail="Trial not found")
    now = datetime.utcnow()
    return [
        {
            "id": p.id,
            "phase_number": p.phase_number,
            "phase_name": p.phase_name,
            "recruitment_deadline": p.recruitment_deadline.isoformat(),
            "recruitment_open": p.recruitment_deadline > now,
            "notes": p.notes,
        }
        for p in trial.phases
    ]


@router.delete("/{trial_id}/phases/{phase_id}")
def delete_phase(trial_id: str, phase_id: int, db: Session = Depends(get_db)):
    trial = db.query(models.ClinicalTrial).filter_by(trial_id=trial_id).first()
    if not trial:
        raise HTTPException(status_code=404, detail="Trial not found")
    phase = db.query(models.TrialPhase).filter_by(id=phase_id, trial_id=trial.id).first()
    if not phase:
        raise HTTPException(status_code=404, detail="Phase not found")
    db.delete(phase)
    db.commit()
    return {"message": "Phase deleted"}


@router.patch("/{trial_id}/deadline")
def update_deadline(trial_id: str, recruitment_deadline: Optional[datetime], db: Session = Depends(get_db)):
    """Update the trial-level deadline (used for single-phase trials)."""
    trial = db.query(models.ClinicalTrial).filter_by(trial_id=trial_id).first()
    if not trial:
        raise HTTPException(status_code=404, detail="Trial not found")
    trial.recruitment_deadline = recruitment_deadline
    trial.updated_at = datetime.utcnow()
    db.commit()
    return {
        "message": "Deadline updated",
        "recruitment_deadline": trial.recruitment_deadline.isoformat() if trial.recruitment_deadline else None,
    }


@router.post("/{trial_id}/assess/{patient_id}")
def assess_patient(
    trial_id: str,
    patient_id: int,
    force_rerun: bool = False,
    include_timeline: bool = True,
    db: Session = Depends(get_db),
):
    """Run the eligibility pipeline for a patient against a trial."""
    trial = db.query(models.ClinicalTrial).filter_by(trial_id=trial_id).first()
    if not trial:
        raise HTTPException(status_code=404, detail="Trial not found")

    open_, reason = _is_recruitment_open(trial)
    if not open_:
        raise HTTPException(status_code=409, detail=f"Recruitment is closed. {reason}")

    assessment, pipeline_steps = run_pipeline(
        db, patient_id, trial.id,
        force_rerun=force_rerun,
        include_timeline=include_timeline,
    )

    return {
        "assessment_id": assessment.id,
        "patient_id": patient_id,
        "trial_id": trial_id,
        "composite_score": assessment.composite_score,
        "is_eligible": assessment.is_eligible,
        "action_type": assessment.action_type,
        "action_priority": assessment.action_priority,
        "follow_up_weeks": assessment.follow_up_weeks,
        "coordinator_notes": assessment.coordinator_notes,
        "scores": {
            "diagnosis_match": assessment.score_diagnosis_match,
            "exclusion_check": assessment.score_exclusion_check,
            "age_eligibility": assessment.score_age_eligibility,
            "medications": assessment.score_medications,
            "labs_vitals": assessment.score_labs_vitals,
            "allergies": assessment.score_allergies,
            "social_history": assessment.score_social_history,
        },
        "pipeline_steps": pipeline_steps,
    }


@router.post("/{trial_id}/assess/{patient_id}/timeline")
def assess_timeline(
    trial_id: str,
    patient_id: int,
    db: Session = Depends(get_db),
):
    """Run only the timeline agent against an existing dep-pipeline run."""
    from app.agents.pipeline import USE_DEPENDENCY_PIPELINE
    from app.agents.dep_orchestrator import DependencyOrchestrator

    if not USE_DEPENDENCY_PIPELINE:
        raise HTTPException(status_code=400, detail="Dependency pipeline not enabled")

    trial = db.query(models.ClinicalTrial).filter_by(trial_id=trial_id).first()
    if not trial:
        raise HTTPException(status_code=404, detail="Trial not found")

    assessment = (
        db.query(models.EligibilityAssessment)
        .filter_by(patient_id=patient_id, trial_id=trial.id)
        .first()
    )
    if not assessment:
        raise HTTPException(status_code=404, detail="No existing assessment — run assess first")

    stored = assessment.agent1_structured_data or {}
    run_id = stored.get("run_id")
    if not run_id:
        raise HTTPException(status_code=400, detail="No run_id found — re-run assessment with force_rerun=true")

    timeline = DependencyOrchestrator(db).run_timeline(patient_id, trial.id, run_id)
    return {"timeline": timeline}


@router.get("/{trial_id}/assessments")
def get_trial_assessments(trial_id: str, db: Session = Depends(get_db)):
    """All patient assessments for a trial."""
    trial = db.query(models.ClinicalTrial).filter_by(trial_id=trial_id).first()
    if not trial:
        raise HTTPException(status_code=404, detail="Trial not found")
    return [
        {
            "assessment_id": a.id,
            "patient_id": a.patient_id,
            "patient_name": f"{a.patient.first_name} {a.patient.last_name}".strip(),
            "mrn": a.patient.mrn,
            "composite_score": a.composite_score,
            "is_eligible": a.is_eligible,
            "action_type": a.action_type,
            "action_priority": a.action_priority,
        }
        for a in trial.assessments
    ]
