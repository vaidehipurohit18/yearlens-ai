# YearLens AI — Backend Foundation & API

**YearLens AI** is a Generative AI-powered Year-in-Review Analyst built as a modular monolith in Python/FastAPI. It transforms personal records (journals, calendars, expenses, activities, project logs, goals, and reflections) into deterministic analytics, evidence-backed insights, grounded conversational Q&A, insight reassessment, next-year plans, and downloadable PDF reports.

Every finding distinguishes:
- `FACT` — directly computed from stored records
- `INTERPRETATION` — structured reading grounded in stored evidence
- `HYPOTHESIS` — plausible pattern requiring further verification
- `INSUFFICIENT_EVIDENCE` — missing, incomplete, or unsupported conclusion

## Repository Status

**Current phase:** Backend **live in production** on Render Free tier (`https://yearlens-ai-api.onrender.com`) — Supabase PostgreSQL 17.12, private Storage (`yearlens-private`), and Gemini (`gemini-3.5-flash-lite`) verified **13/13 PASS** live (`17/17` pytest passing).  
Frontend implementation (React, TypeScript, Vite, Tailwind CSS) is intentionally deferred to Phase 10.

## Structure

```
YearLens-AI/
├── backend/
│   ├── app/
│   │   ├── main.py              # FastAPI application entrypoint & SPA-ready static mounting
│   │   ├── core/                # Config, security (Argon2id, sessions, CSRF), exceptions, logging
│   │   ├── api/                 # Dependencies & versioned /api/v1 route modules
│   │   ├── database/            # SQLAlchemy 2.x models, session management, repositories
│   │   └── services/            # Storage, extraction, normalisation, analytics, evidence, AI, PDF, demo
│   ├── alembic/                 # Database schema migrations
│   ├── demo_data/               # Coherent synthetic sample dataset & expected-results JSON
│   ├── scripts/                 # Evaluator bootstrap & utility CLI scripts
│   ├── tests/                   # Automated pytest unit & integration tests
│   ├── pyproject.toml
│   └── requirements.txt
├── docs/                        # Project specification, architecture, DB, API, security & tracking
├── .env.example
├── .gitignore
├── render.yaml                  # Render Web Service deployment blueprint
└── README.md
```

## Documentation Index

- [Project Specification](docs/PROJECT_SPEC.md)
- [Architecture](docs/ARCHITECTURE.md)
- [Database Schema](docs/DATABASE_SCHEMA.md)
- [API Contract](docs/API_CONTRACT.md)
- [Security](docs/SECURITY.md)
- [Architectural Decisions](docs/DECISIONS.md)
- [Progress](docs/PROGRESS.md)
- [Test Report](docs/TEST_REPORT.md)
- [Changelog](docs/CHANGELOG.md)
- [Resume Prompt](docs/RESUME_PROMPT.md)

## Quick Start (Local Backend)

```powershell
# 1. Create virtual environment (Python 3.12 recommended)
cd backend
py -3.12 -m venv .venv   # or path to Python 3.12 python.exe
.\.venv\Scripts\Activate.ps1

# 2. Install dependencies
pip install -r requirements.txt

# 3. Configure environment
copy ..\.env.example ..\.env
# Edit ..\.env with APP_SECRET_KEY, DATABASE_URL, SUPABASE_*, GEMINI_*

# 4. Run migrations (against configured PostgreSQL database)
alembic upgrade head

# 5. Start API server
uvicorn app.main:app --reload --port 8000
```

Visit `http://127.0.0.1:8000/docs` for interactive OpenAPI documentation and `http://127.0.0.1:8000/health` for service status.

## Running Automated Tests

```powershell
cd backend
.\.venv\Scripts\pytest -q
```

Automated tests run against an isolated in-memory/temporary SQLite database with mocked Gemini and Supabase Storage providers. Live PostgreSQL, Supabase Storage, and Gemini API verification are tracked separately in `docs/TEST_REPORT.md`.

## Security Notice

- Never commit `.env` or secrets.
- `SUPABASE_SERVICE_ROLE_KEY` and `GEMINI_API_KEY` are strictly server-side.
- Synthetic demo data is clearly labeled (`is_synthetic` / demo workspace metadata) and never presented as real personal data.
