# AI-Powered Job Search, Ranking & Application Management Agent

> A production-grade personal AI career agent for discovering, analysing, ranking, and managing job applications — with human approval before every external action.

## Architecture Overview

```
Job Discovery (JobSpy + Jooble + Adzuna)
    → Normalization & Deduplication
    → Hard Filter (pre-AI)
    → JD Enrichment
    → AI Analysis (Gemini)
    → Deterministic Scoring (Python)
    → Google Sheets
    → Human Approval (n8n)
    → Application Router (Email / Portal / API)
    → Tracking & Follow-up
    → Weekly Analytics
```

## Development Status

| Phase | Description | Status |
|-------|-------------|--------|
| 0 | Infrastructure & Environment | ✅ Complete |
| 1 | Configuration System + Models | ✅ Complete |
| 2 | Job Discovery (JobSpy adapter) | 🔜 Next |
| 3 | Normalization + Deduplication | ⏳ Pending |
| 4 | Hard Filter Engine | ⏳ Pending |
| 5 | JD Enrichment | ⏳ Pending |
| 6 | AI Intelligence Engine (Gemini) | ⏳ Pending |
| 7 | Deterministic Scoring Engine | ⏳ Pending |
| 8 | Google Sheets Integration | ⏳ Pending |
| 9 | FastAPI Endpoints | ⏳ Pending |
| 10 | n8n Orchestration Workflows | ⏳ Pending |

## Quick Start

### Prerequisites
- Python 3.11+
- Docker Desktop (for n8n)
- Google account with Sheets + Gmail API enabled
- Gemini API key (free tier)

### Setup

```bash
# 1. Clone and enter directory
cd "Job automation"

# 2. Copy environment template
cp .env.example .env
# Edit .env with your API keys

# 3. Install Python dependencies (development)
cd backend
pip install -r requirements-dev.txt

# 4. Add your resumes
# Copy biomedical_resume.pdf and operations_resume.pdf to resumes/

# 5. Update candidate config
# Edit config/candidate.json with your actual profile

# 6. Run tests
cd backend
pytest tests/unit/ -v

# 7. Start the backend
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000

# 8. Start with Docker (includes n8n)
cd ..
docker-compose up
```

### Run Tests
```bash
cd backend
pytest tests/unit/ -v           # Unit tests (no external APIs needed)
pytest tests/integration/ -v    # Integration tests (requires API keys in .env)
```

## Configuration

All candidate-specific configuration lives in `config/`:

| File | Purpose |
|------|---------|
| `candidate.json` | Name, education, skills, preferences |
| `roles.json` | Role search terms with priorities (3 tiers) |
| `locations.json` | Target cities (Ahmedabad, Gandhinagar) |
| `scoring.json` | Scoring weights and thresholds |
| `salary.json` | Minimum/preferred salary per tier |
| `companies.json` | Preferred employer database with scores |
| `blacklist.json` | Blocked companies and role keywords |
| `sources.json` | Job source adapter configuration |

## Project Structure

```
Job automation/
├── config/                 # All candidate configuration (no code changes needed)
├── resumes/                # Resume files (gitignored - private)
├── backend/
│   ├── app/
│   │   ├── main.py         # FastAPI app factory
│   │   ├── models/         # Pydantic data models
│   │   ├── config/         # Config loader
│   │   ├── services/       # Business logic (discovery, AI, scoring...)
│   │   ├── repositories/   # Data storage (Sheets → PostgreSQL)
│   │   └── utils/          # Shared utilities
│   ├── tests/
│   │   ├── unit/           # No external APIs required
│   │   └── integration/    # Requires .env keys
│   ├── requirements.txt
│   └── Dockerfile
├── n8n/
│   └── workflows/          # n8n workflow JSON exports
├── docker-compose.yml
└── .env.example
```

## Design Principles

1. **Human in the loop** — No job application happens without explicit approval
2. **Configuration-driven** — Candidate preferences never hardcoded in source code
3. **Adapter pattern** — Add/remove job sources without touching core logic
4. **Repository pattern** — Storage layer abstracted (Google Sheets → PostgreSQL)
5. **Deterministic scoring** — Final score computed in Python, not by LLM
6. **No hallucination** — Recruiter contact details only from legitimate sources
7. **Fault tolerance** — One source failing does not abort the pipeline
8. **Cost-conscious** — Targeting ₹0/month using free tiers

## Technology Stack

- **Python 3.11 + FastAPI** — Core engine and API
- **Pydantic v2** — Data validation and schema enforcement
- **python-jobspy** — Multi-board job discovery (LinkedIn, Indeed, Google Jobs)
- **Jooble API + Adzuna API** — Additional free job sources
- **Google Gemini** — AI analysis (free tier)
- **Google Sheets** — V1 data layer
- **n8n Community** — Workflow orchestration (self-hosted)
- **Docker Compose** — Local deployment

## License

Private project. See LICENSE for details.
