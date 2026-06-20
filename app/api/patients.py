from fastapi import APIRouter, Depends, HTTPException, UploadFile, File
from sqlalchemy.orm import Session
import tempfile, os, shutil

from app.database import get_db
from app import models
from app.services import patient_service

router = APIRouter(prefix="/patients", tags=["patients"])


@router.get("/")
def list_patients(db: Session = Depends(get_db)):
    patients = patient_service.get_all_patients(db)
    return [
        {
            "id": p.id,
            "mrn": p.mrn,
            "name": f"{p.first_name} {p.last_name}".strip(),
            "age": p.age,
            "gender": p.gender,
        }
        for p in patients
    ]


@router.get("/{patient_id}")
def get_patient(patient_id: int, db: Session = Depends(get_db)):
    p = patient_service.get_patient_by_id(db, patient_id)
    if not p:
        raise HTTPException(status_code=404, detail="Patient not found")
    return patient_service.get_patient_summary(p)


@router.post("/upload-pdf")
async def upload_patient_pdf(file: UploadFile = File(...), db: Session = Depends(get_db)):
    """Upload a patient PDF and extract structured data into the database."""
    if not file.filename.lower().endswith(".pdf"):
        raise HTTPException(status_code=400, detail="Only PDF files are accepted")

    with tempfile.NamedTemporaryFile(suffix=".pdf", delete=False) as tmp:
        shutil.copyfileobj(file.file, tmp)
        tmp_path = tmp.name

    try:
        patient = patient_service.upsert_patient_from_pdf(db, tmp_path)
    finally:
        os.unlink(tmp_path)

    return {
        "message": "Patient data extracted and saved",
        "patient_id": patient.id,
        "mrn": patient.mrn,
        "name": f"{patient.first_name} {patient.last_name}".strip(),
    }


@router.put("/{patient_id}")
def update_patient(patient_id: int, updates: dict, db: Session = Depends(get_db)):
    """Manually update patient fields (e.g., new blood type, weight, medications)."""
    p = patient_service.get_patient_by_id(db, patient_id)
    if not p:
        raise HTTPException(status_code=404, detail="Patient not found")

    allowed_scalar = {
        "blood_type", "phone", "address", "city", "state", "zip_code",
        "emergency_contact_name", "emergency_contact_relation", "emergency_contact_phone",
    }
    for k, v in updates.items():
        if k in allowed_scalar:
            setattr(p, k, v)

    # Handle nested vitals update
    if "vitals" in updates:
        vdata = updates["vitals"]
        vitals = models.PatientVitals(patient_id=p.id, **vdata)
        db.add(vitals)

    from datetime import datetime
    p.updated_at = datetime.utcnow()
    db.commit()
    db.refresh(p)
    return {"message": "Patient updated", "patient_id": p.id}


@router.get("/{patient_id}/assessments")
def get_patient_assessments(patient_id: int, db: Session = Depends(get_db)):
    p = patient_service.get_patient_by_id(db, patient_id)
    if not p:
        raise HTTPException(status_code=404, detail="Patient not found")
    return [
        {
            "assessment_id": a.id,
            "trial_id": a.trial.trial_id,
            "trial_title": a.trial.title,
            "composite_score": a.composite_score,
            "is_eligible": a.is_eligible,
            "action_type": a.action_type,
            "action_priority": a.action_priority,
            "created_at": a.created_at.isoformat(),
        }
        for a in p.eligibility_assessments
    ]
