# YearLens AI — Resume Prompt

Use this prompt to start Phase 2 (Frontend) or continue live-credential verification in a fresh session:

> Resume work on YearLens AI in `c:\Users\Vaidehi\Documents\Vaidehi\YearLens-AI`.
> First read `docs/PROGRESS.md`, `docs/API_CONTRACT.md`, `docs/DATABASE_SCHEMA.md`, `docs/SECURITY.md`, `docs/TEST_REPORT.md`, and `docs/DECISIONS.md`.
> Current state:
> - Phase 0 (Foundation & Documentation) and Phase 1 (Complete FastAPI Backend) are COMPLETE.
> - All 16 SQLAlchemy 2.x models, Alembic initial migration (`4baaccddef31_initial_schema.py`), 40 OpenAPI paths / 54 operations, 7 file extractors, normalisation, deterministic analytics, evidence/confidence validation, official `google-genai` SDK integration, Ask Your Year, Reality Check, Year Ahead, ReportLab PDF reports, synthetic demo dataset + `expected_results.json`, and `scripts/bootstrap_evaluator.py` are implemented.
> - Automated test suite: `17 passed` in `backend\.venv\Scripts\pytest.exe -v` (using isolated SQLite + mocked Gemini/Storage).
> - Live verification against Supabase PostgreSQL, Supabase private Storage, and Gemini API is pending owner credentials in `.env`.
> Remember:
> - Always use `backend\.venv\Scripts\python.exe` (Python 3.12).
> - When starting Phase 2 (React + TypeScript + Vite + Tailwind CSS), consume the frozen `/api/v1/*` contract, send cookies (`credentials: "include"`) and `X-CSRF-Token` header on state-changing requests, never store auth tokens in localStorage, and configure Vite proxy to `http://127.0.0.1:8000` (with production build deployable to `FRONTEND_DIST_DIR`).
