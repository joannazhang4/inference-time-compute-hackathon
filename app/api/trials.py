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


@router.post("/seed")
def seed_trials(db: Session = Depends(get_db)):
    """Seed the database with example clinical trials."""
    _seed_example_trials(db)
    return {"message": "Example trials seeded"}


@router.get("/")
def list_trials(db: Session = Depends(get_db)):
    return [
        {
            "id": t.id,
            "trial_id": t.trial_id,
            "title": t.title,
            "phase": t.phase,
            "status": t.status,
        }
        for t in db.query(models.ClinicalTrial).all()
    ]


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
    return {c.name: getattr(trial, c.name) for c in trial.__table__.columns}


@router.post("/{trial_id}/assess/{patient_id}")
def assess_patient(
    trial_id: str,
    patient_id: int,
    force_rerun: bool = False,
    db: Session = Depends(get_db),
):
    """Run the 3-agent pipeline for a patient against a trial."""
    trial = db.query(models.ClinicalTrial).filter_by(trial_id=trial_id).first()
    if not trial:
        raise HTTPException(status_code=404, detail="Trial not found")

    assessment = run_pipeline(db, patient_id, trial.id, force_rerun=force_rerun)

    return {
        "assessment_id": assessment.id,
        "patient_id": patient_id,
        "trial_id": trial_id,
        "composite_score": assessment.composite_score,
        "is_eligible": assessment.is_eligible,
        "agent1_reasoning": assessment.agent1_reasoning,
        "agent2_verdict": assessment.agent2_verdict,
        "agent2_confidence": assessment.agent2_confidence,
        "agent2_reasoning": assessment.agent2_reasoning,
        "action_type": assessment.action_type,
        "action_priority": assessment.action_priority,
        "action_reasoning": assessment.action_reasoning,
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
    }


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
