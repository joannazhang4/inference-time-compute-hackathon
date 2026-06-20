"""
Database models for the clinical trial recruiter platform.

Eligibility scoring weights (must sum to 100):
  - Diagnosis / condition match      30 %
  - Exclusion criteria check         25 %
  - Age eligibility                  15 %
  - Current medications              10 %
  - Lab values / vitals              10 %
  - Allergies                         5 %
  - Social history (compliance)       5 %
"""

from datetime import datetime
from enum import Enum as PyEnum

from sqlalchemy import (
    Boolean, Column, DateTime, Float, ForeignKey,
    Integer, JSON, String, Text, Enum, UniqueConstraint,
)
from sqlalchemy.orm import relationship

from app.database import Base


class ActionPriority(str, PyEnum):
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"


class ActionType(str, PyEnum):
    FOLLOW_UP_WEEKS = "follow_up_weeks"
    PROCEED_RECRUITMENT = "proceed_recruitment"
    COORDINATOR_REVIEW = "coordinator_review"
    DISQUALIFIED = "disqualified"


class ReminderStatus(str, PyEnum):
    PENDING = "pending"
    SENT = "sent"
    DISMISSED = "dismissed"
    COMPLETED = "completed"


# ---------------------------------------------------------------------------
# Patient core
# ---------------------------------------------------------------------------

class Coordinator(Base):
    __tablename__ = "coordinators"

    id = Column(Integer, primary_key=True, index=True)
    cognito_sub = Column(String(128), unique=True, nullable=False, index=True)
    email = Column(String(255), unique=True, nullable=False, index=True)
    first_name = Column(String(100))
    last_name = Column(String(100))
    company = Column(String(200))
    job_position = Column(String(200))
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)


class Patient(Base):
    __tablename__ = "patients"

    id = Column(Integer, primary_key=True, index=True)
    cognito_sub = Column(String(128), unique=True, nullable=True, index=True)
    email = Column(String(255), unique=True, nullable=True, index=True)
    mrn = Column(String(50), unique=True, nullable=False, index=True)
    first_name = Column(String(100))
    last_name = Column(String(100))
    date_of_birth = Column(String(20))
    age = Column(Integer)
    gender = Column(String(20))
    blood_type = Column(String(10))
    address = Column(Text)
    city = Column(String(100))
    state = Column(String(50))
    zip_code = Column(String(20))
    phone = Column(String(30))
    emergency_contact_name = Column(String(100))
    emergency_contact_relation = Column(String(50))
    emergency_contact_phone = Column(String(30))

    # Raw extracted text from the source PDF (audit trail)
    raw_pdf_text = Column(Text)
    source_pdf_filename = Column(String(255))
    # Section-keyed dict produced by Docling chunking; used by agents for richer context
    raw_sections = Column(JSON)

    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    # Relationships
    vitals = relationship("PatientVitals", back_populates="patient", cascade="all, delete-orphan")
    diagnoses = relationship("PatientDiagnosis", back_populates="patient", cascade="all, delete-orphan")
    medications = relationship("PatientMedication", back_populates="patient", cascade="all, delete-orphan")
    allergies = relationship("PatientAllergy", back_populates="patient", cascade="all, delete-orphan")
    labs = relationship("PatientLab", back_populates="patient", cascade="all, delete-orphan")
    medical_history = relationship("PatientMedicalHistory", back_populates="patient", uselist=False, cascade="all, delete-orphan")
    social_history = relationship("PatientSocialHistory", back_populates="patient", uselist=False, cascade="all, delete-orphan")
    eligibility_assessments = relationship("EligibilityAssessment", back_populates="patient", cascade="all, delete-orphan")
    reminders = relationship("FollowUpReminder", back_populates="patient", cascade="all, delete-orphan")


class PatientVitals(Base):
    __tablename__ = "patient_vitals"

    id = Column(Integer, primary_key=True)
    patient_id = Column(Integer, ForeignKey("patients.id", ondelete="CASCADE"), nullable=False)
    recorded_at = Column(DateTime, default=datetime.utcnow)
    blood_pressure_systolic = Column(Integer)
    blood_pressure_diastolic = Column(Integer)
    heart_rate = Column(Integer)
    respiratory_rate = Column(Integer)
    temperature_celsius = Column(Float)
    oxygen_saturation = Column(Float)
    weight_kg = Column(Float)
    height_cm = Column(Float)
    bmi = Column(Float)
    notes = Column(Text)

    patient = relationship("Patient", back_populates="vitals")


class PatientDiagnosis(Base):
    __tablename__ = "patient_diagnoses"

    id = Column(Integer, primary_key=True)
    patient_id = Column(Integer, ForeignKey("patients.id", ondelete="CASCADE"), nullable=False)
    diagnosis_type = Column(String(30))  # "primary" | "secondary" | "differential"
    icd_code = Column(String(20))
    description = Column(Text, nullable=False)
    diagnosed_at = Column(String(50))
    is_chronic = Column(Boolean, default=False)
    is_active = Column(Boolean, default=True)

    patient = relationship("Patient", back_populates="diagnoses")


class PatientMedication(Base):
    __tablename__ = "patient_medications"

    id = Column(Integer, primary_key=True)
    patient_id = Column(Integer, ForeignKey("patients.id", ondelete="CASCADE"), nullable=False)
    name = Column(String(200), nullable=False)
    dosage = Column(String(100))
    frequency = Column(String(100))
    route = Column(String(50))
    is_current = Column(Boolean, default=True)
    started_at = Column(String(50))
    stopped_at = Column(String(50))

    patient = relationship("Patient", back_populates="medications")


class PatientAllergy(Base):
    __tablename__ = "patient_allergies"

    id = Column(Integer, primary_key=True)
    patient_id = Column(Integer, ForeignKey("patients.id", ondelete="CASCADE"), nullable=False)
    allergen = Column(String(200), nullable=False)
    reaction = Column(String(200))
    severity = Column(String(50))

    patient = relationship("Patient", back_populates="allergies")


class PatientLab(Base):
    __tablename__ = "patient_labs"

    id = Column(Integer, primary_key=True)
    patient_id = Column(Integer, ForeignKey("patients.id", ondelete="CASCADE"), nullable=False)
    test_name = Column(String(200), nullable=False)
    value = Column(String(100))
    unit = Column(String(50))
    reference_range = Column(String(100))
    is_abnormal = Column(Boolean)
    collected_at = Column(String(50))

    patient = relationship("Patient", back_populates="labs")


class PatientMedicalHistory(Base):
    __tablename__ = "patient_medical_history"

    id = Column(Integer, primary_key=True)
    patient_id = Column(Integer, ForeignKey("patients.id", ondelete="CASCADE"), nullable=False, unique=True)
    chronic_conditions = Column(JSON)          # list[str]
    past_illnesses = Column(JSON)              # list[str]
    surgeries = Column(JSON)                   # list[str]
    hospitalizations = Column(JSON)            # list[str]
    family_history = Column(JSON)              # dict[relation, conditions]
    chief_complaint = Column(Text)
    history_of_present_illness = Column(Text)
    differential_diagnoses = Column(JSON)      # list[str]

    patient = relationship("Patient", back_populates="medical_history")


class PatientSocialHistory(Base):
    __tablename__ = "patient_social_history"

    id = Column(Integer, primary_key=True)
    patient_id = Column(Integer, ForeignKey("patients.id", ondelete="CASCADE"), nullable=False, unique=True)
    occupation = Column(String(200))
    marital_status = Column(String(50))
    smoking_status = Column(String(100))       # never | former | current
    alcohol_use = Column(String(200))
    drug_use = Column(String(200))
    exercise_habits = Column(String(200))
    living_situation = Column(String(200))

    patient = relationship("Patient", back_populates="social_history")


# ---------------------------------------------------------------------------
# Clinical Trials
# ---------------------------------------------------------------------------

class ClinicalTrial(Base):
    __tablename__ = "clinical_trials"

    id = Column(Integer, primary_key=True, index=True)
    trial_id = Column(String(50), unique=True, nullable=False)
    title = Column(String(500), nullable=False)
    description = Column(Text)
    phase = Column(String(20))
    sponsor = Column(String(200))
    status = Column(String(50), default="recruiting")

    # Recruitment window — None means open-ended.
    # Ignored when the trial has TrialPhase rows (each phase has its own deadline).
    recruitment_deadline = Column(DateTime, nullable=True)

    # Structured eligibility criteria
    min_age = Column(Integer)
    max_age = Column(Integer)
    gender_requirement = Column(String(20))        # "any" | "male" | "female"
    required_diagnoses = Column(JSON)              # list[str] — must have at least one
    excluded_diagnoses = Column(JSON)              # list[str] — disqualifying conditions
    required_medications = Column(JSON)            # list[str] — must be on these
    excluded_medications = Column(JSON)            # list[str] — must NOT be on these
    required_lab_criteria = Column(JSON)           # list[{test, min, max, unit}]
    excluded_allergies = Column(JSON)              # list[str]
    additional_criteria = Column(Text)             # free-text for agent to reason over

    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    assessments = relationship("EligibilityAssessment", back_populates="trial", cascade="all, delete-orphan")
    phases = relationship("TrialPhase", back_populates="trial", cascade="all, delete-orphan", order_by="TrialPhase.phase_number")


class TrialPhase(Base):
    """One recruitment phase within a multi-phase trial, each with its own deadline."""

    __tablename__ = "trial_phases"
    __table_args__ = (UniqueConstraint("trial_id", "phase_number", name="uq_trial_phase_number"),)

    id = Column(Integer, primary_key=True, index=True)
    trial_id = Column(Integer, ForeignKey("clinical_trials.id", ondelete="CASCADE"), nullable=False)
    phase_number = Column(Integer, nullable=False)   # 1, 2, 3 …
    phase_name = Column(String(100), nullable=False) # e.g. "Phase 1a", "Dose Escalation"
    recruitment_deadline = Column(DateTime, nullable=False)
    notes = Column(Text)
    created_at = Column(DateTime, default=datetime.utcnow)

    trial = relationship("ClinicalTrial", back_populates="phases")


# ---------------------------------------------------------------------------
# Agent pipeline outputs
# ---------------------------------------------------------------------------

class EligibilityAssessment(Base):
    """Agent 1 output: structured intake + eligibility scoring."""

    __tablename__ = "eligibility_assessments"
    __table_args__ = (UniqueConstraint("patient_id", "trial_id", name="uq_patient_trial"),)

    id = Column(Integer, primary_key=True, index=True)
    patient_id = Column(Integer, ForeignKey("patients.id", ondelete="CASCADE"), nullable=False)
    trial_id = Column(Integer, ForeignKey("clinical_trials.id", ondelete="CASCADE"), nullable=False)

    # Component scores (0–100 each)
    score_diagnosis_match = Column(Float)       # weight 30 %
    score_exclusion_check = Column(Float)       # weight 25 %
    score_age_eligibility = Column(Float)       # weight 15 %
    score_medications = Column(Float)           # weight 10 %
    score_labs_vitals = Column(Float)           # weight 10 %
    score_allergies = Column(Float)             # weight  5 %
    score_social_history = Column(Float)        # weight  5 %

    # Weighted composite (0–100)
    composite_score = Column(Float)
    is_eligible = Column(Boolean)

    # Full agent reasoning
    agent1_reasoning = Column(Text)
    agent1_structured_data = Column(JSON)       # structured patient snapshot used for scoring

    # Agent 2 (judge)
    agent2_verdict = Column(Boolean)            # agrees / disagrees with agent 1
    agent2_confidence = Column(String(20))      # "high" | "medium" | "low"
    agent2_reasoning = Column(Text)
    agent2_overrides = Column(JSON)             # list of scoring corrections

    # Agent 3 (action)
    action_type = Column(Enum(ActionType))
    action_priority = Column(Enum(ActionPriority))
    action_reasoning = Column(Text)
    follow_up_weeks = Column(Integer)           # set when action_type == FOLLOW_UP_WEEKS
    coordinator_notes = Column(Text)

    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    patient = relationship("Patient", back_populates="eligibility_assessments")
    trial = relationship("ClinicalTrial", back_populates="assessments")
    reminders = relationship("FollowUpReminder", back_populates="assessment", cascade="all, delete-orphan")


# ---------------------------------------------------------------------------
# Reminders
# ---------------------------------------------------------------------------

class FollowUpReminder(Base):
    __tablename__ = "follow_up_reminders"

    id = Column(Integer, primary_key=True, index=True)
    patient_id = Column(Integer, ForeignKey("patients.id", ondelete="CASCADE"), nullable=False)
    assessment_id = Column(Integer, ForeignKey("eligibility_assessments.id", ondelete="CASCADE"))
    scheduled_for = Column(DateTime, nullable=False)
    message = Column(Text)
    status = Column(Enum(ReminderStatus), default=ReminderStatus.PENDING)
    sent_at = Column(DateTime)
    created_at = Column(DateTime, default=datetime.utcnow)

    patient = relationship("Patient", back_populates="reminders")
    assessment = relationship("EligibilityAssessment", back_populates="reminders")
