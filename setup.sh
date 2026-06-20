#!/bin/bash
# One-shot setup for the Clinical Trial Recruiter Platform

set -e

echo ""
echo "==== Clinical Trial Recruiter Platform — Setup ===="
echo ""

# 1. Python deps
echo "→ Installing Python dependencies..."
pip3 install -q anthropic pdfplumber sqlalchemy psycopg2-binary fastapi uvicorn \
    apscheduler python-dotenv rich typer openai 2>/dev/null

# 2. Poppler (for pdftotext fallback)
if ! which pdftotext &>/dev/null; then
    echo "→ Installing poppler..."
    brew install poppler
fi

# 3. PostgreSQL
if ! which psql &>/dev/null; then
    echo "→ Installing PostgreSQL 16..."
    brew install postgresql@16
    brew services start postgresql@16
    sleep 3
fi

# Check if service is running
if ! pg_isready &>/dev/null 2>&1; then
    export PATH="/opt/homebrew/opt/postgresql@16/bin:$PATH"
    brew services start postgresql@16
    sleep 3
fi

# 4. Create database
export PATH="/opt/homebrew/opt/postgresql@16/bin:$PATH"
createdb clinical_recruiter 2>/dev/null || echo "  (database already exists)"

# 5. .env file
if [ ! -f .env ]; then
    cp .env.example .env
    echo "  Created .env from .env.example — please edit if needed"
fi

# 6. Init DB schema
echo "→ Creating database tables..."
python3 -c "from app.database import init_db; init_db(); print('  Tables created.')"

# 7. Seed example trials
echo "→ Seeding example clinical trials..."
python3 -c "
from app.database import init_db, SessionLocal
from cli import _seed_example_trials
init_db()
db = SessionLocal()
_seed_example_trials(db)
db.close()
print('  Trials seeded.')
"

# 8. Ollama model
if which ollama &>/dev/null; then
    MODEL=$(grep OLLAMA_MODEL .env | cut -d= -f2 || echo "gemma3:4b")
    echo "→ Pulling Ollama model: $MODEL ..."
    ollama pull "$MODEL"
else
    echo ""
    echo "  [OPTIONAL] Install Ollama for local inference:"
    echo "    brew install ollama"
    echo "    ollama pull gemma3:4b"
    echo ""
    echo "  Or set LLM_BACKEND=anthropic in .env and add your ANTHROPIC_API_KEY."
fi

echo ""
echo "==== Setup complete! ===="
echo ""
echo "Quick start:"
echo "  python3 cli.py patients ingest <path/to/patient.pdf>"
echo "  python3 cli.py trials list"
echo "  python3 cli.py trials assess --patient-id 1 --trial-id NCT-TRAUMA-003"
echo "  python3 cli.py reminders due"
echo ""
echo "API server:"
echo "  uvicorn app.main:app --reload"
echo "  Then visit http://localhost:8000/docs"
echo ""
