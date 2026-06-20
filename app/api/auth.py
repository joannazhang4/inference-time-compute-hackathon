"""
Authentication API.

POST /auth/register   Create a Cognito account + PostgreSQL record.
POST /auth/login      Authenticate → return tokens + user profile.
GET  /auth/me         Return current user profile from access token.
"""

import os

from fastapi import APIRouter, Depends, Form, File, Header, UploadFile, HTTPException
from fastapi.responses import JSONResponse
from sqlalchemy.orm import Session

from app.database import get_db
from app.services import auth_service
from app import models

router = APIRouter(prefix="/auth", tags=["auth"])

_COGNITO_CONFIGURED = bool(os.getenv("COGNITO_USER_POOL_ID") and os.getenv("COGNITO_CLIENT_ID"))


@router.post("/register")
async def register(
    email:        str = Form(...),
    role:         str = Form(...),           # "patient" | "coordinator"
    firstName:    str = Form(...),
    lastName:     str = Form(...),
    # patient-only
    dob:          str | None = Form(None),
    gender:       str | None = Form(None),
    medicalFile: UploadFile | None = File(None),
    # coordinator-only
    company:      str | None = Form(None),
    jobPosition:  str | None = Form(None),
    # internal — passed from step 1
    password:     str | None = Form(None),
    db: Session = Depends(get_db),
):
    if not _COGNITO_CONFIGURED:
        # Dev mode: create/update PostgreSQL records with a stable fake sub.
        fake_sub = "dev-" + email.replace("@", "-at-").replace(".", "-")
        _upsert_db_record(db, fake_sub, email, role, firstName, lastName,
                          dob=dob, gender=gender, company=company, job_position=jobPosition)
        return JSONResponse({"sub": fake_sub, "role": role, "dev_mode": True})

    try:
        pwd = password or _default_dev_password()
        if role == "patient":
            if not dob or not gender:
                raise HTTPException(status_code=422, detail="DOB and gender are required for patient accounts.")
            sub = auth_service.register_patient(
                email=email, password=pwd,
                first_name=firstName, last_name=lastName,
                dob=dob, gender=gender,
            )
            _upsert_db_record(db, sub, email, role, firstName, lastName, dob=dob, gender=gender)
            if medicalFile and medicalFile.filename:
                await _ingest_medical_file(sub, medicalFile, db)

        elif role == "coordinator":
            if not company or not jobPosition:
                raise HTTPException(status_code=422, detail="Company and job position are required for coordinator accounts.")
            sub = auth_service.register_coordinator(
                email=email, password=pwd,
                first_name=firstName, last_name=lastName,
                company=company, job_position=jobPosition,
            )
            _upsert_db_record(db, sub, email, role, firstName, lastName,
                              company=company, job_position=jobPosition)
        else:
            raise HTTPException(status_code=422, detail=f"Unknown role: {role}")

        return JSONResponse({"sub": sub, "role": role})

    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.post("/login")
async def login(
    email:    str = Form(...),
    password: str = Form(...),
    db: Session = Depends(get_db),
):
    if not _COGNITO_CONFIGURED:
        # Dev mode: look up the stored user record by email.
        patient = db.query(models.Patient).filter_by(email=email).first()
        coord   = db.query(models.Coordinator).filter_by(email=email).first()
        if patient:
            return JSONResponse({
                "sub": patient.cognito_sub, "role": "patient",
                "name": (patient.first_name or "") + " " + (patient.last_name or ""),
                "email": email, "dev_mode": True,
            })
        if coord:
            return JSONResponse({
                "sub": coord.cognito_sub, "role": "coordinator",
                "name": (coord.first_name or "") + " " + (coord.last_name or ""),
                "email": email, "dev_mode": True,
            })
        raise HTTPException(status_code=401, detail="No account found for that email. Please sign up first.")

    try:
        tokens = auth_service.authenticate(email, password)
        attrs  = auth_service.get_user_attributes(tokens["AccessToken"])
        sub    = attrs.get("sub", "")
        role   = attrs.get("custom:role", "patient")
        name   = (attrs.get("given_name", "") + " " + attrs.get("family_name", "")).strip()
        return JSONResponse({
            "sub": sub, "role": role, "name": name, "email": email,
            "access_token": tokens["AccessToken"],
            "id_token": tokens.get("IdToken"),
        })
    except ValueError as e:
        raise HTTPException(status_code=401, detail=str(e))


@router.get("/me")
async def me(authorization: str = Header(...), db: Session = Depends(get_db)):
    """Return user profile for the bearer token."""
    token = authorization.removeprefix("Bearer ").strip()
    if not _COGNITO_CONFIGURED:
        raise HTTPException(status_code=501, detail="Auth not configured")
    try:
        attrs = auth_service.get_user_attributes(token)
        return JSONResponse({
            "sub": attrs.get("sub"), "email": attrs.get("email"),
            "role": attrs.get("custom:role", "patient"),
            "name": (attrs.get("given_name", "") + " " + attrs.get("family_name", "")).strip(),
        })
    except ValueError as e:
        raise HTTPException(status_code=401, detail=str(e))


async def _ingest_medical_file(cognito_sub: str, upload: UploadFile, db: Session):
    """Save the uploaded PDF to a temp file and run the patient ingestion pipeline."""
    import tempfile, os
    from app.services.patient_service import upsert_patient_from_pdf

    suffix = os.path.splitext(upload.filename or "")[1] or ".pdf"
    data = await upload.read()
    with tempfile.NamedTemporaryFile(suffix=suffix, delete=False) as tmp:
        tmp.write(data)
        tmp_path = tmp.name

    try:
        patient = upsert_patient_from_pdf(db, tmp_path)
        # Link the newly ingested patient record to the Cognito identity
        if patient and not patient.cognito_sub:
            patient.cognito_sub = cognito_sub
            db.commit()
    finally:
        os.unlink(tmp_path)


def _upsert_db_record(
    db: Session, sub: str, email: str, role: str,
    first_name: str, last_name: str, *,
    dob: str | None = None, gender: str | None = None,
    company: str | None = None, job_position: str | None = None,
):
    """Create or update the PostgreSQL identity record for this Cognito sub."""
    if role == "coordinator":
        rec = db.query(models.Coordinator).filter_by(cognito_sub=sub).first()
        if not rec:
            rec = models.Coordinator(cognito_sub=sub)
            db.add(rec)
        rec.email = email
        rec.first_name = first_name
        rec.last_name = last_name
        if company:     rec.company = company
        if job_position: rec.job_position = job_position
    else:
        # patient: look up existing record (might have been created via PDF ingestion)
        rec = db.query(models.Patient).filter_by(cognito_sub=sub).first()
        if not rec:
            # try to match by email before creating a new one
            rec = db.query(models.Patient).filter_by(email=email).first()
        if not rec:
            import uuid as _uuid
            rec = models.Patient(mrn="MRN-" + _uuid.uuid4().hex[:8].upper())
            db.add(rec)
        rec.cognito_sub = sub
        rec.email = email
        rec.first_name = first_name
        rec.last_name = last_name
        if dob:    rec.date_of_birth = dob
        if gender: rec.gender = gender
    db.commit()


def _default_dev_password() -> str:
    return "ChangeMe1!"
