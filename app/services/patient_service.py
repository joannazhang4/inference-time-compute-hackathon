"""CRUD operations for patients and related records."""

from datetime import datetime
from typing import Optional

from sqlalchemy.orm import Session

from app import models
from app.services.pdf_extractor import extract_text_from_pdf, parse_patient_data


def upsert_patient_from_pdf(db: Session, pdf_path: str) -> models.Patient:
    """Extract a PDF with Docling chunking, parse it, then insert or update the patient record."""
    try:
        from app.services.pdf_extractor import extract_chunks_from_pdf, chunks_to_section_text, chunks_to_sections_dict
        chunks = extract_chunks_from_pdf(pdf_path)
        raw_text = chunks_to_section_text(chunks)
        sections = chunks_to_sections_dict(chunks)
    except Exception:
        raw_text = extract_text_from_pdf(pdf_path)
        sections = None
    data = parse_patient_data(raw_text, filename=pdf_path, sections=sections)
    return upsert_patient(db, data)


def upsert_patient(db: Session, data: dict) -> models.Patient:
    """Create or update a patient from a parsed data dict."""
    mrn = data.get("mrn")
    patient = db.query(models.Patient).filter_by(mrn=mrn).first()

    scalar_fields = [
        "mrn", "first_name", "last_name", "date_of_birth", "age", "gender",
        "blood_type", "address", "city", "state", "zip_code", "phone",
        "emergency_contact_name", "emergency_contact_relation", "emergency_contact_phone",
        "raw_pdf_text", "source_pdf_filename", "raw_sections",
    ]

    if patient is None:
        patient = models.Patient()
        db.add(patient)

    for f in scalar_fields:
        if data.get(f) is not None:
            setattr(patient, f, data[f])

    patient.updated_at = datetime.utcnow()
    db.flush()  # get patient.id

    # --- Vitals (append latest) ---
    vitals_data = data.get("vitals", {})
    if any(v is not None for v in vitals_data.values()):
        vitals = models.PatientVitals(patient_id=patient.id, **vitals_data)
        db.add(vitals)

    # --- Diagnoses (replace) ---
    db.query(models.PatientDiagnosis).filter_by(patient_id=patient.id).delete()
    for d in data.get("diagnoses", []):
        db.add(models.PatientDiagnosis(patient_id=patient.id, **d))

    # --- Medications (replace) ---
    db.query(models.PatientMedication).filter_by(patient_id=patient.id).delete()
    for m in data.get("medications", []):
        db.add(models.PatientMedication(patient_id=patient.id, **m))

    # --- Allergies (replace) ---
    db.query(models.PatientAllergy).filter_by(patient_id=patient.id).delete()
    for a in data.get("allergies", []):
        db.add(models.PatientAllergy(patient_id=patient.id, **a))

    # --- Medical history (upsert) ---
    history_data = data.get("medical_history", {})
    if history_data:
        hist = db.query(models.PatientMedicalHistory).filter_by(patient_id=patient.id).first()
        if hist is None:
            hist = models.PatientMedicalHistory(patient_id=patient.id)
            db.add(hist)
        for k, v in history_data.items():
            if v is not None:
                setattr(hist, k, v)

    # --- Social history (upsert) ---
    social_data = data.get("social_history", {})
    if social_data:
        soc = db.query(models.PatientSocialHistory).filter_by(patient_id=patient.id).first()
        if soc is None:
            soc = models.PatientSocialHistory(patient_id=patient.id)
            db.add(soc)
        for k, v in social_data.items():
            if v is not None:
                setattr(soc, k, v)

    db.commit()
    db.refresh(patient)
    return patient



def get_patient_summary(patient: models.Patient) -> dict:
    """Build a compact summary dict for agent consumption."""
    latest_vitals = (
        sorted(patient.vitals, key=lambda v: v.recorded_at, reverse=True)[0]
        if patient.vitals else None
    )
    history = patient.medical_history
    social = patient.social_history

    return {
        "patient_id": patient.id,
        "mrn": patient.mrn,
        "name": f"{patient.first_name} {patient.last_name}".strip(),
        "age": patient.age,
        "gender": patient.gender,
        "blood_type": patient.blood_type,
        "diagnoses": {
            "primary": [d.description for d in patient.diagnoses if d.diagnosis_type == "primary"],
            "secondary": [d.description for d in patient.diagnoses if d.diagnosis_type == "secondary"],
        },
        "medications": [f"{m.name} {m.dosage}".strip() for m in patient.medications if m.is_current],
        "allergies": [a.allergen for a in patient.allergies],
        "chronic_conditions": history.chronic_conditions if history else [],
        "past_illnesses": history.past_illnesses if history else [],
        "surgeries": history.surgeries if history else [],
        "chief_complaint": history.chief_complaint if history else None,
        "hpi_summary": (history.history_of_present_illness or "")[:1500] if history else None,
        "family_history": history.family_history if history else {},
        "vitals": {
            "bp": (
                f"{latest_vitals.blood_pressure_systolic}/{latest_vitals.blood_pressure_diastolic}"
                if latest_vitals and latest_vitals.blood_pressure_systolic else None
            ),
            "hr": latest_vitals.heart_rate if latest_vitals else None,
            "temp_c": latest_vitals.temperature_celsius if latest_vitals else None,
            "spo2": latest_vitals.oxygen_saturation if latest_vitals else None,
            "weight_kg": latest_vitals.weight_kg if latest_vitals else None,
            "height_cm": latest_vitals.height_cm if latest_vitals else None,
            "bmi": latest_vitals.bmi if latest_vitals else None,
        },
        "social": {
            "smoking": social.smoking_status if social else None,
            "alcohol": social.alcohol_use if social else None,
            "occupation": social.occupation if social else None,
            "exercise": social.exercise_habits if social else None,
        },
        # Raw sections extracted by Docling chunking — gives agents full
        # clinical text per section for anything the regex parser missed.
        "raw_sections": patient.raw_sections or {},
    }


def get_all_patients(db: Session) -> list[models.Patient]:
    return db.query(models.Patient).order_by(models.Patient.last_name).all()


def get_patient_by_mrn(db: Session, mrn: str) -> Optional[models.Patient]:
    return db.query(models.Patient).filter_by(mrn=mrn).first()


def get_patient_by_id(db: Session, patient_id: int) -> Optional[models.Patient]:
    return db.query(models.Patient).filter_by(id=patient_id).first()
