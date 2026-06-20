"""
Migration: add recruitment_deadline column to clinical_trials,
           create the trial_phases table,
           and backfill deadlines on already-seeded trials.

Run once against an existing database:
    python migrate_add_recruitment_deadline.py
"""

from sqlalchemy import text
from app.database import engine, init_db


DEADLINES = {
    "NCT-HTN-001":    "2027-03-31",
    "NCT-DM2-007":    "2026-12-15",
    "NCT-CAD-012":    "2027-09-01",
    "NCT-TRAUMA-003": "2026-10-01",
    "NCT-PSOA-019":   "2027-06-30",
}


def run():
    # Creates trial_phases (and any other missing tables) without touching existing ones
    init_db()

    with engine.begin() as conn:
        conn.execute(text("""
            ALTER TABLE clinical_trials
            ADD COLUMN IF NOT EXISTS recruitment_deadline TIMESTAMP WITHOUT TIME ZONE
        """))

        for trial_id, deadline in DEADLINES.items():
            conn.execute(text("""
                UPDATE clinical_trials
                SET recruitment_deadline = :deadline
                WHERE trial_id = :trial_id
                  AND recruitment_deadline IS NULL
            """), {"trial_id": trial_id, "deadline": deadline})

    print("Migration complete.")


if __name__ == "__main__":
    run()
