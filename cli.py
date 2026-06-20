#!/usr/bin/env python3
"""
Clinical Trial Recruiter — interactive CLI.

Usage:
  python cli.py --help
  python cli.py ingest  path/to/patient.pdf
  python cli.py assess  --patient-id 1 --trial-id NCT001
  python cli.py trials  create
  python cli.py reminders due
  python cli.py patients list
"""

import json
import os
from datetime import datetime
from pathlib import Path
from typing import Optional

import typer
from dotenv import load_dotenv
from rich import print as rprint
from rich.console import Console
from rich.panel import Panel
from rich.progress import Progress, SpinnerColumn, TextColumn
from rich.table import Table
from rich.text import Text

load_dotenv()

from app.database import init_db, SessionLocal
from app.services import patient_service, reminder_service
from app import models
from app.agents import pipeline

console = Console()
app = typer.Typer(
    name="recruiter",
    help="Clinical Trial Recruiter Platform CLI",
    add_completion=False,
)

patients_app = typer.Typer(help="Patient management commands")
trials_app = typer.Typer(help="Clinical trial commands")
reminders_app = typer.Typer(help="Follow-up reminder commands")

app.add_typer(patients_app, name="patients")
app.add_typer(trials_app, name="trials")
app.add_typer(reminders_app, name="reminders")


def _db():
    init_db()
    return SessionLocal()


# ────────────────────────────────────────────────────────────────────────────
# Patients
# ────────────────────────────────────────────────────────────────────────────

@patients_app.command("ingest")
def ingest_pdf(
    pdf_path: str = typer.Argument(..., help="Path to patient PDF file"),
):
    """Extract patient data from a PDF and store it in the database."""
    path = Path(pdf_path)
    if not path.exists():
        rprint(f"[red]File not found: {pdf_path}[/red]")
        raise typer.Exit(1)

    db = _db()
    try:
        with Progress(SpinnerColumn(), TextColumn("[progress.description]{task.description}")) as prog:
            prog.add_task("Extracting PDF and storing patient data...", total=None)
            patient = patient_service.upsert_patient_from_pdf(db, str(path))

        console.print(Panel(
            f"[green]Patient ingested successfully[/green]\n\n"
            f"ID      : [bold]{patient.id}[/bold]\n"
            f"MRN     : [bold]{patient.mrn}[/bold]\n"
            f"Name    : {patient.first_name} {patient.last_name}\n"
            f"Age     : {patient.age}  |  Gender: {patient.gender}\n"
            f"Diagnoses: {len(patient.diagnoses)}  |  "
            f"Medications: {len(patient.medications)}",
            title="Patient Loaded",
            border_style="green",
        ))
    finally:
        db.close()


@patients_app.command("list")
def list_patients():
    """List all patients in the database."""
    db = _db()
    try:
        patients = patient_service.get_all_patients(db)
        if not patients:
            rprint("[yellow]No patients found.[/yellow]")
            return

        table = Table(title="Patients", show_lines=True)
        table.add_column("ID", style="cyan", width=5)
        table.add_column("MRN", style="cyan", width=14)
        table.add_column("Name", width=25)
        table.add_column("Age", width=5)
        table.add_column("Gender", width=8)
        table.add_column("Diagnoses", width=8)
        table.add_column("Assessments", width=12)

        for p in patients:
            table.add_row(
                str(p.id),
                p.mrn,
                f"{p.first_name} {p.last_name}".strip(),
                str(p.age or "—"),
                p.gender or "—",
                str(len(p.diagnoses)),
                str(len(p.eligibility_assessments)),
            )
        console.print(table)
    finally:
        db.close()


@patients_app.command("show")
def show_patient(patient_id: int = typer.Argument(..., help="Patient database ID")):
    """Show full patient summary."""
    db = _db()
    try:
        p = patient_service.get_patient_by_id(db, patient_id)
        if not p:
            rprint(f"[red]Patient {patient_id} not found[/red]")
            raise typer.Exit(1)
        summary = patient_service.get_patient_summary(p)
        console.print_json(json.dumps(summary, default=str, indent=2))
    finally:
        db.close()


@patients_app.command("update")
def update_patient(
    patient_id: int = typer.Argument(...),
    blood_type: Optional[str] = typer.Option(None),
    phone: Optional[str] = typer.Option(None),
):
    """Update specific patient fields."""
    db = _db()
    try:
        p = patient_service.get_patient_by_id(db, patient_id)
        if not p:
            rprint(f"[red]Patient {patient_id} not found[/red]")
            raise typer.Exit(1)

        updates = {}
        if blood_type:
            updates["blood_type"] = blood_type
        if phone:
            updates["phone"] = phone

        if not updates:
            rprint("[yellow]No fields to update provided.[/yellow]")
            return

        for k, v in updates.items():
            setattr(p, k, v)
        p.updated_at = datetime.utcnow()
        db.commit()
        rprint(f"[green]Patient {patient_id} updated:[/green] {updates}")
    finally:
        db.close()


# ────────────────────────────────────────────────────────────────────────────
# Trials
# ────────────────────────────────────────────────────────────────────────────

@trials_app.command("list")
def list_trials():
    """List all clinical trials."""
    db = _db()
    try:
        trials = db.query(models.ClinicalTrial).all()
        if not trials:
            rprint("[yellow]No trials found. Use 'trials seed' to add example trials.[/yellow]")
            return

        table = Table(title="Clinical Trials", show_lines=True)
        table.add_column("ID", style="cyan", width=5)
        table.add_column("Trial ID", width=15)
        table.add_column("Title", width=40)
        table.add_column("Phase", width=8)
        table.add_column("Status", width=12)
        table.add_column("Assessments", width=12)

        for t in trials:
            table.add_row(
                str(t.id), t.trial_id, t.title[:38],
                t.phase or "—", t.status or "—",
                str(len(t.assessments)),
            )
        console.print(table)
    finally:
        db.close()


@trials_app.command("seed")
def seed_trials():
    """Seed the database with example clinical trials."""
    db = _db()
    try:
        _seed_example_trials(db)
        rprint("[green]Example trials seeded.[/green]")
    finally:
        db.close()


@trials_app.command("assess")
def assess_patient(
    patient_id: int = typer.Option(..., "--patient-id", "-p", help="Patient database ID"),
    trial_id: str = typer.Option(..., "--trial-id", "-t", help="Trial ID string (e.g. NCT001)"),
    force: bool = typer.Option(False, "--force", help="Re-run even if assessment exists"),
):
    """Run the 3-agent eligibility pipeline for a patient × trial pair."""
    db = _db()
    try:
        trial = db.query(models.ClinicalTrial).filter_by(trial_id=trial_id).first()
        if not trial:
            rprint(f"[red]Trial '{trial_id}' not found. Use 'trials list' to see available trials.[/red]")
            raise typer.Exit(1)

        patient = patient_service.get_patient_by_id(db, patient_id)
        if not patient:
            rprint(f"[red]Patient {patient_id} not found.[/red]")
            raise typer.Exit(1)

        rprint(f"\nRunning eligibility pipeline for [bold]{patient.first_name} {patient.last_name}[/bold] "
               f"→ [bold]{trial.title}[/bold]\n")

        with Progress(SpinnerColumn(), TextColumn("[progress.description]{task.description}")) as prog:
            t1 = prog.add_task("Agent 1: Intake & Eligibility Scoring...", total=None)
            # Pipeline runs all three agents internally
            assessment, _ = pipeline.run_pipeline(db, patient_id, trial.id, force_rerun=force)
            prog.update(t1, description="[green]All agents completed.[/green]")

        _print_assessment(assessment, patient, trial)
    finally:
        db.close()


@trials_app.command("results")
def show_results(
    trial_id: str = typer.Argument(..., help="Trial ID"),
):
    """Show all patient assessments for a trial."""
    db = _db()
    try:
        trial = db.query(models.ClinicalTrial).filter_by(trial_id=trial_id).first()
        if not trial:
            rprint(f"[red]Trial '{trial_id}' not found.[/red]")
            raise typer.Exit(1)

        if not trial.assessments:
            rprint(f"[yellow]No assessments yet for {trial_id}.[/yellow]")
            return

        table = Table(title=f"Assessments — {trial.title}", show_lines=True)
        table.add_column("Patient", width=25)
        table.add_column("MRN", width=12)
        table.add_column("Score", width=8)
        table.add_column("Eligible", width=10)
        table.add_column("Action", width=22)
        table.add_column("Priority", width=10)

        for a in sorted(trial.assessments, key=lambda x: x.composite_score or 0, reverse=True):
            score_color = "green" if (a.composite_score or 0) >= 70 else "yellow" if (a.composite_score or 0) >= 50 else "red"
            table.add_row(
                f"{a.patient.first_name} {a.patient.last_name}".strip(),
                a.patient.mrn,
                Text(f"{a.composite_score:.1f}" if a.composite_score else "—", style=score_color),
                "[green]YES[/green]" if a.is_eligible else "[red]NO[/red]",
                str(a.action_type.value if a.action_type else "—"),
                str(a.action_priority.value if a.action_priority else "—"),
            )
        console.print(table)
    finally:
        db.close()


# ────────────────────────────────────────────────────────────────────────────
# Reminders
# ────────────────────────────────────────────────────────────────────────────

@reminders_app.command("due")
def show_due_reminders():
    """Show all overdue follow-up reminders."""
    db = _db()
    try:
        reminders = reminder_service.get_due_reminders(db)
        _print_reminders(reminders, title="Due Follow-Up Reminders")
    finally:
        db.close()


@reminders_app.command("upcoming")
def show_upcoming_reminders(days: int = typer.Option(14, "--days", "-d")):
    """Show upcoming reminders in the next N days."""
    db = _db()
    try:
        reminders = reminder_service.get_upcoming_reminders(db, days_ahead=days)
        _print_reminders(reminders, title=f"Upcoming Reminders (next {days} days)")
    finally:
        db.close()


@reminders_app.command("fire")
def fire_reminders():
    """Fire all due reminders (mark as sent, print to console)."""
    db = _db()
    try:
        fired = reminder_service.fire_due_reminders(db)
        if fired:
            rprint(f"[green]Fired {len(fired)} reminder(s).[/green]")
        else:
            rprint("[yellow]No due reminders at this time.[/yellow]")
    finally:
        db.close()


@reminders_app.command("dismiss")
def dismiss_reminder(reminder_id: int = typer.Argument(...)):
    """Dismiss a reminder by ID."""
    db = _db()
    try:
        reminder_service.dismiss_reminder(db, reminder_id)
        rprint(f"[green]Reminder {reminder_id} dismissed.[/green]")
    finally:
        db.close()


@reminders_app.command("complete")
def complete_reminder(reminder_id: int = typer.Argument(...)):
    """Mark a reminder as completed."""
    db = _db()
    try:
        reminder_service.complete_reminder(db, reminder_id)
        rprint(f"[green]Reminder {reminder_id} marked as completed.[/green]")
    finally:
        db.close()


# ────────────────────────────────────────────────────────────────────────────
# Helpers
# ────────────────────────────────────────────────────────────────────────────

def _print_assessment(
    assessment: models.EligibilityAssessment,
    patient: models.Patient,
    trial: models.ClinicalTrial,
):
    score = assessment.composite_score or 0
    score_color = "green" if score >= 70 else "yellow" if score >= 50 else "red"
    eligible_str = "[green]ELIGIBLE[/green]" if assessment.is_eligible else "[red]NOT ELIGIBLE[/red]"

    # Score breakdown table
    score_table = Table(title="Eligibility Score Breakdown", show_lines=True)
    score_table.add_column("Dimension", width=25)
    score_table.add_column("Weight", width=8)
    score_table.add_column("Score", width=8)
    score_table.add_column("Weighted", width=10)

    weights = {
        "Diagnosis Match":   ("score_diagnosis_match",  "30%", 0.30),
        "Exclusion Check":   ("score_exclusion_check",  "25%", 0.25),
        "Age Eligibility":   ("score_age_eligibility",  "15%", 0.15),
        "Medications":       ("score_medications",       "10%", 0.10),
        "Labs & Vitals":     ("score_labs_vitals",       "10%", 0.10),
        "Allergies":         ("score_allergies",          "5%", 0.05),
        "Social History":    ("score_social_history",     "5%", 0.05),
    }
    for label, (attr, wt_str, wt) in weights.items():
        raw = getattr(assessment, attr)
        if raw is not None:
            color = "green" if raw >= 70 else "yellow" if raw >= 50 else "red"
            score_table.add_row(
                label, wt_str,
                Text(f"{raw:.0f}", style=color),
                f"{raw * wt:.1f}",
            )

    console.print(score_table)

    # Agent verdicts
    agent2_agree = "✓ AGREES" if assessment.agent2_verdict else "✗ DISAGREES"
    agent2_color = "green" if assessment.agent2_verdict else "red"

    action_colors = {
        "proceed_recruitment": "green",
        "coordinator_review": "yellow",
        "follow_up_weeks": "blue",
        "disqualified": "red",
    }
    action_val = assessment.action_type.value if assessment.action_type else "—"
    action_color = action_colors.get(action_val, "white")

    console.print(Panel(
        f"[bold]Patient[/bold]: {patient.first_name} {patient.last_name} (MRN: {patient.mrn})\n"
        f"[bold]Trial[/bold]  : {trial.title}\n\n"
        f"[bold]Composite Score[/bold]: [{score_color}]{score:.1f}/100[/{score_color}]   "
        f"Verdict: {eligible_str}\n\n"
        f"[bold]Agent 1 Reasoning[/bold]:\n{assessment.agent1_reasoning or '—'}\n\n"
        f"[bold]Agent 2 ({assessment.agent2_confidence or '?'} confidence)[/bold]: "
        f"[{agent2_color}]{agent2_agree}[/{agent2_color}]\n"
        f"{assessment.agent2_reasoning or '—'}\n\n"
        f"[bold]Action[/bold]: [{action_color}]{action_val.upper()}[/{action_color}]  "
        f"Priority: {assessment.action_priority.value if assessment.action_priority else '—'}\n"
        + (f"Follow-up in: {assessment.follow_up_weeks} week(s)\n" if assessment.follow_up_weeks else "")
        + f"\n[bold]Recruiter Note[/bold]:\n{assessment.action_reasoning or '—'}",
        title="Assessment Result",
        border_style=score_color,
    ))

    if assessment.coordinator_notes:
        console.print(Panel(assessment.coordinator_notes, title="Coordinator Notes", border_style="yellow"))


def _print_reminders(reminders, title: str):
    if not reminders:
        rprint(f"[yellow]No reminders found.[/yellow]")
        return

    table = Table(title=title, show_lines=True)
    table.add_column("ID", width=5)
    table.add_column("Patient", width=25)
    table.add_column("MRN", width=12)
    table.add_column("Scheduled", width=18)
    table.add_column("Status", width=12)
    table.add_column("Message", width=40)

    for r in reminders:
        patient = r.patient
        overdue = r.scheduled_for < datetime.utcnow()
        date_style = "red" if overdue else "white"
        table.add_row(
            str(r.id),
            f"{patient.first_name} {patient.last_name}".strip(),
            patient.mrn,
            Text(r.scheduled_for.strftime("%Y-%m-%d %H:%M"), style=date_style),
            str(r.status.value),
            (r.message or "")[:38],
        )
    console.print(table)


def _seed_example_trials(db):
    """Create a set of realistic example clinical trials."""
    examples = [
        {
            "trial_id": "NCT-HTN-001",
            "title": "Novel ACE Inhibitor for Resistant Hypertension — Phase III",
            "description": "Evaluating a novel ACE inhibitor for patients with treatment-resistant hypertension.",
            "phase": "Phase III",
            "sponsor": "CardioResearch Inc.",
            "recruitment_deadline": datetime(2027, 3, 31),
            "min_age": 40,
            "max_age": 75,
            "gender_requirement": "any",
            "required_diagnoses": ["Hypertension", "hypertension"],
            "excluded_diagnoses": ["End-stage renal disease", "ESRD", "Bilateral renal artery stenosis"],
            "required_medications": [],
            "excluded_medications": ["Aliskiren"],
            "required_lab_criteria": [],
            "excluded_allergies": ["ACE inhibitors", "Lisinopril"],
            "additional_criteria": "Patient must have tried at least two antihypertensive medications.",
        },
        {
            "trial_id": "NCT-DM2-007",
            "title": "GLP-1 Agonist Combination Therapy in Type 2 Diabetes — Phase II",
            "description": "Assessing a combination GLP-1 agonist for poorly controlled Type 2 Diabetes (A1C 7–11%).",
            "phase": "Phase II",
            "sponsor": "DiabetesCure Labs",
            "recruitment_deadline": datetime(2026, 12, 15),
            "min_age": 30,
            "max_age": 70,
            "gender_requirement": "any",
            "required_diagnoses": ["Diabetes Mellitus Type 2", "Type 2 Diabetes", "DM2"],
            "excluded_diagnoses": ["Type 1 Diabetes", "Pancreatitis", "Medullary thyroid carcinoma", "thyroid cancer"],
            "required_medications": ["Metformin"],
            "excluded_medications": ["Insulin pump"],
            "required_lab_criteria": [{"test": "A1C", "min": 7.0, "max": 11.0, "unit": "%"}],
            "excluded_allergies": ["GLP-1", "Semaglutide", "Liraglutide"],
            "additional_criteria": "Patient must not have active foot ulcers or active infections.",
        },
        {
            "trial_id": "NCT-CAD-012",
            "title": "Omega-3 Supplementation Post-CABG Cardiac Outcomes — Phase III",
            "description": "Long-term omega-3 supplementation for CAD patients post-CABG or stent placement.",
            "phase": "Phase III",
            "sponsor": "HeartWell Foundation",
            "recruitment_deadline": datetime(2027, 9, 1),
            "min_age": 45,
            "max_age": 80,
            "gender_requirement": "any",
            "required_diagnoses": ["Coronary Artery Disease", "CAD"],
            "excluded_diagnoses": ["Active endocarditis", "Mediastinitis", "Active bacteremia"],
            "required_medications": ["Aspirin", "Atorvastatin"],
            "excluded_medications": [],
            "required_lab_criteria": [],
            "excluded_allergies": ["Fish", "Omega-3"],
            "additional_criteria": "Patient must be post-CABG or post-stent placement. Stable cardiac status required.",
        },
        {
            "trial_id": "NCT-TRAUMA-003",
            "title": "Neuroprotection Protocol for Traumatic Brain Injury — Phase II",
            "description": "Evaluating a neuroprotective agent administered within 24h of severe TBI.",
            "phase": "Phase II",
            "sponsor": "NeuroShield Research",
            "recruitment_deadline": datetime(2026, 10, 1),
            "min_age": 18,
            "max_age": 65,
            "gender_requirement": "any",
            "required_diagnoses": ["Traumatic Brain Injury", "TBI", "Head trauma", "Intracranial hemorrhage"],
            "excluded_diagnoses": ["Terminal cancer", "End-stage organ failure"],
            "required_medications": [],
            "excluded_medications": ["Warfarin", "Dabigatran"],
            "required_lab_criteria": [],
            "excluded_allergies": [],
            "additional_criteria": "GCS must be between 5–12 at presentation. Patient must be within 24h of injury.",
        },
        {
            "trial_id": "NCT-PSOA-019",
            "title": "IL-17 Inhibitor in Psoriatic Arthritis with Comorbid Conditions — Phase II",
            "description": "Safety and efficacy of IL-17 inhibition in PsA patients with complex comorbidities.",
            "phase": "Phase II",
            "sponsor": "ImmunoBridge Therapeutics",
            "recruitment_deadline": datetime(2027, 6, 30),
            "min_age": 25,
            "max_age": 70,
            "gender_requirement": "any",
            "required_diagnoses": ["Psoriatic Arthritis"],
            "excluded_diagnoses": ["Active MRSA infection", "Active bacteremia", "Active TB"],
            "required_medications": [],
            "excluded_medications": ["Etanercept"],
            "required_lab_criteria": [],
            "excluded_allergies": [],
            "additional_criteria": "Must have failed at least one DMARD. No active serious infections.",
        },
    ]

    deadlines = {
        "NCT-HTN-001":  datetime(2027, 3, 31),
        "NCT-DM2-007":  datetime(2026, 12, 15),
        "NCT-CAD-012":  datetime(2027, 9, 1),
        "NCT-TRAUMA-003": datetime(2026, 10, 1),
        "NCT-PSOA-019": datetime(2027, 6, 30),
    }

    for ex in examples:
        existing = db.query(models.ClinicalTrial).filter_by(trial_id=ex["trial_id"]).first()
        if existing:
            # Backfill deadline on already-seeded trials
            if existing.recruitment_deadline is None:
                existing.recruitment_deadline = deadlines[ex["trial_id"]]
        else:
            db.add(models.ClinicalTrial(**ex))
    db.commit()


if __name__ == "__main__":
    app()
