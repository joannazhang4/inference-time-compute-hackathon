# Clinical Trial Recruitment Platform

An AI-powered multi-agent platform that automates clinical trial patient screening and recruiter prioritisation. Upload patient medical records as PDFs — the system assesses eligibility, resolves data gaps, surfaces recruiter memory from past decisions, and delivers an explainable action recommendation in under 60 seconds.

---

## The Problem

80% of clinical trials fail to meet enrollment targets on time. The bottleneck is not a lack of eligible patients — it is that identifying them is manual, slow, and error-prone. Recruiters read dense patient records, cross-reference complex trial protocols, and make judgment calls dozens of times a day. Eligible patients get missed. Trials get delayed. Drug development stalls.

---

## What This Builds

- **Automated eligibility screening** across seven weighted clinical dimensions
- **Dependency-aware gap detection** — identifies exactly which missing data is blocking a decision and attempts to resolve it automatically
- **Bias-free dual assessment** — a blind agent independently scores the patient before seeing any prior scores, eliminating anchoring bias
- **Recruiter memory** — past decisions are stored as embeddings and surfaced when similar patients appear
- **Cycle planning** — generates a week-by-week trial timeline personalised to the patient's profile
- **Prioritised action recommendations** — proceed, coordinator review, follow-up, or disqualified

---

## Architecture

### Dependency Graph (Adjacency List)

Rather than a fixed sequential pipeline, eligibility assessment is modelled as a **directed acyclic graph stored in PostgreSQL**. Each node (data field, eligibility score, agent output) stores its dependency IDs as a native `INT[]` array. A `propagate_resolution` PostgreSQL function fires on every write, walking each node's dependents array and automatically flipping downstream nodes from `pending → ready` when all their dependencies resolve.

The orchestrator does not hardcode agent sequence. It polls for `status = 'ready'` nodes and dispatches the appropriate agent. Adding a new agent means adding new node types — the orchestrator requires no changes.

```
data_field: age ──────────────────────────┐
data_field: diagnosis ────────────────────┤──→ score: diagnosis_match ──┐
data_field: medications ──────────────────┤──→ score: exclusion_check ──┤
data_field: hba1c ✗ MISSING (blocked) ───┤──→ score: labs_vitals ─BLOCKED
data_field: smoking_status ───────────────┘──→ score: social_history ───┤
                                                                          ↓
                                                               composite_score
                                                                          ↓
                                                          eligibility_decision
```

### Six Agents

| Agent | Node Type | Role |
|---|---|---|
| **Graph Constructor** | *(builder)* | Parses PDFs via Docling, creates the full adjacency list for a patient × trial run |
| **Gap Resolution** | `gap_resolution` | Traverses the critical path of blocked nodes, infers missing values or flags for human review |
| **Evidence** | `score_dimension` | Scores each eligibility dimension independently from its resolved data dependencies |
| **Blind Assessor** | `blind_score` | Independent assessment with no access to Evidence Agent scores — eliminates anchoring bias. Reconciles afterwards and flags divergences > 15 points |
| **Recruiter Memory** | `pattern_match` | Generates patient embedding, queries pgvector for similar past cases, surfaces recruiter override patterns |
| **Cycle Planning** | `timeline` | Produces week-by-week trial timeline, patient-specific risk flags, and a benefit statement matching the patient's profile to the trial's objectives |

### Orchestration Flow

```
GraphConstructor builds adjacency list
          ↓
Orchestrator polls get_ready_nodes()
          ↓
GapResolutionAgent fires if any data field is blocked
          ↓
EvidenceAgent scores each dimension as dependencies resolve
          ↓
BlindAssessorAgent runs independent assessment
          ↓
ReconciliationAgent reconciles both assessments
          ↓
RecruiterMemoryAgent queries similar past cases
          ↓
CyclePlanningAgent builds personalised timeline
          ↓
FinalDecisionAgent resolves root eligibility_decision node
```

---

## Tech Stack

| Layer | Technology |
|---|---|
| API | FastAPI |
| ORM | SQLAlchemy 2.0 |
| Database | PostgreSQL + pgvector |
| PDF Parsing | Docling |
| LLM | Anthropic Claude (claude-sonnet-4-6) |
| Local inference | Ollama (gemma3:4b default) |
| Task scheduling | APScheduler |
| CLI | Typer + Rich |
| Auth | JWT + cryptography |

---

## Inference-Time Optimisations

**Prompt caching** — Agent system prompts and the shared patient + trial context prefix are marked with `cache_control: ephemeral`. Across six agent calls in one pipeline run, the shared prefix is computed once and cached, reducing both latency and cost.

**Temperature** — Fixed at `0.1` across all agents. Clinical eligibility scoring requires consistency, not creative variance.

**Retry logic** — All LLM calls wrap `json.loads` with up to two retries on parse failure before raising.

**In-memory node cache** — The `AdjacencyList` client caches node reads for the duration of a single run and invalidates specific entries only when they are written, avoiding redundant database queries between agent invocations.

**Blind assessment** — The `BlindAssessorAgent` structurally cannot read `score_dimension` nodes (they are not in its dependency list), ensuring independent scoring without relying on prompt instructions alone.

---

## Project Structure

```
recruiter-platform/
├── app/
│   ├── agents/
│   │   ├── adjacency_list.py       # Shared adjacency list client for all agents
│   │   ├── graph_builder.py        # Builds the dependency graph from patient + trial data
│   │   ├── dep_agents.py           # Six specialised agents
│   │   ├── dep_orchestrator.py     # Dependency-driven orchestrator
│   │   ├── intake_agent.py         # Legacy Agent 1 (eligibility scoring)
│   │   ├── judge_agent.py          # Legacy Agent 2 (audit)
│   │   ├── action_agent.py         # Legacy Agent 3 (action routing)
│   │   ├── pipeline.py             # Orchestration — legacy + new pipeline toggle
│   │   └── llm_client.py           # Unified Anthropic / Ollama client
│   ├── api/
│   │   ├── patients.py
│   │   ├── trials.py
│   │   ├── reminders.py
│   │   └── auth.py
│   ├── services/
│   │   ├── patient_service.py      # Patient CRUD + summary builder
│   │   ├── pdf_extractor.py        # Docling chunking + section parsing
│   │   ├── reminder_service.py
│   │   ├── auth_service.py
│   │   └── encryption_service.py
│   ├── migrations/
│   │   └── add_adjacency_list.sql  # dep_nodes table + propagate_resolution function
│   ├── models.py
│   ├── database.py
│   ├── main.py
│   └── scheduler.py
├── cli.py
├── requirements.txt
└── .env
```

---

## Setup

### Prerequisites

- Python 3.11+
- PostgreSQL 15+ with pgvector extension
- Anthropic API key **or** Ollama running locally

### Installation

```bash
git clone https://github.com/your-repo/recruiter-platform
cd recruiter-platform
python -m venv venv && source venv/bin/activate
pip install -r requirements.txt
```

### Environment

Create a `.env` file:

```env
# Database
DATABASE_URL=postgresql://user:password@localhost:5432/recruiter_db

# LLM backend — set to "anthropic" for Claude or "ollama" for local
LLM_BACKEND=anthropic
ANTHROPIC_API_KEY=sk-ant-...

# Ollama (if using local inference)
OLLAMA_BASE_URL=http://localhost:11434/v1
OLLAMA_MODEL=gemma3:4b
CLAUDE_MODEL=claude-sonnet-4-6

# Pipeline toggle — set to "true" to use dependency graph pipeline
USE_DEPENDENCY_PIPELINE=false

# Auth
SECRET_KEY=your-secret-key
```

### Database

```bash
# Create the database
createdb recruiter_db

# Enable pgvector
psql recruiter_db -c "CREATE EXTENSION IF NOT EXISTS vector;"

# Run migrations
alembic upgrade head

# Apply adjacency list schema
psql recruiter_db -f app/migrations/add_adjacency_list.sql
```

### Run

```bash
uvicorn app.main:app --reload
```

API available at `http://localhost:8000`. Docs at `http://localhost:8000/docs`.

---

## Usage

### Upload a patient record

```bash
curl -X POST http://localhost:8000/api/patients/upload \
  -H "Authorization: Bearer <token>" \
  -F "file=@patient_record.pdf"
```

### Run eligibility assessment

```bash
curl -X POST http://localhost:8000/api/patients/{patient_id}/assess \
  -H "Authorization: Bearer <token>" \
  -d '{"trial_id": 1}'
```

### CLI

```bash
# Upload and assess from the command line
python cli.py assess --patient-pdf path/to/record.pdf --trial-id 1
```

---

## Eligibility Scoring

The Evidence Agent scores seven weighted dimensions:

| Dimension | Weight | Description |
|---|---|---|
| Diagnosis Match | 30% | Primary/secondary diagnosis alignment with trial requirements |
| Exclusion Check | 25% | Absence of disqualifying conditions and medications |
| Age Eligibility | 15% | Patient age within trial window |
| Medications | 10% | Required medications present, excluded medications absent |
| Labs & Vitals | 10% | Key biomarkers within acceptable ranges |
| Allergies | 5% | No allergy to trial interventions |
| Social History | 5% | Compliance factors — smoking, housing stability, adherence history |

Eligibility rule: `composite_score >= 75 AND exclusion_check >= 70`

---

## Switching Pipelines

The legacy three-agent pipeline (intake → judge → action) runs by default. To switch to the dependency graph pipeline:

```env
USE_DEPENDENCY_PIPELINE=true
```

Both pipelines write to the same `eligibility_assessments` table. The dependency pipeline additionally populates `dep_nodes` with the full resolution history for auditability.

---

## License

MIT
