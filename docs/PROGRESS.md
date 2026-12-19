# YearLens AI — Progress Tracker

**Current Phase**: Phase 0 (Foundation & Docs) + Phase 1 (Complete Backend) — **COMPLETE (awaiting live credentials & owner manual testing)**  
**Last Updated**: 2026-12-19

## Subphase Status
- [x] Workspace & Python environment inspection (Python 3.12 selected for `backend/.venv`)
- [x] Phase 0: Project foundation (`.gitignore`, `.env.example`, `README.md`, `render.yaml`) and all 10 `docs/*.md` files
- [x] Phase 1.1: `pyproject.toml`, `requirements.txt`, `backend/.venv`, `app/core/*`, `app/database/*` (16 SQLAlchemy 2.x models + repos + session), Alembic initial migration (`4baaccddef31_initial_schema.py`) verified with `upgrade -> downgrade -> upgrade`
- [x] Phase 1.2: Auth, users, workspaces, Argon2id, opaque SHA-256 server-side sessions, HttpOnly/SameSite cookies, CSRF verification, sliding-window rate limiting, ownership enforcement
- [x] Phase 1.3: Supabase Storage REST adapter (+ in-memory test backend), 7 format parsers (CSV, XLSX, PDF selectable text, DOCX, TXT, MD, ICS), validation/magic-bytes/10MB/SHA-256 dedup, normalisation pipeline, `/sources` & `/uploads`
- [x] Phase 1.4: Deterministic analytics engine (missing vs zero, mixed currency separation, postponed goals, anomalies, coverage), evidence resolution, deterministic confidence scoring, `/analytics` & `/insights`
- [x] Phase 1.5: Official `google-genai` SDK integration (`1.14.0`) with Pydantic structured outputs, prompt-injection fencing, retries/timeouts/budgeting, Ask Your Year, Reality Check, Year Ahead, ReportLab PDF reports + short-lived signed URLs, `/conversations`, `/feedback`, `/plans`, `/reports`
- [x] Phase 1.6: Synthetic demo dataset (`backend/demo_data/`) + `expected_results.json` + idempotent seeding + safe reset + evaluator bootstrap script (`scripts/bootstrap_evaluator.py`) + `/demo`
- [x] Phase 1.7: Automated pytest suite (**17/17 passed**), OpenAPI verified (**40 paths / 54 operations**), tracking docs updated

## Pending Owner Actions (External Credentials & Manual Verification)
- Initialize Git repo and push to private GitHub repository (`git init`).
- Provision Supabase PostgreSQL database & private Storage bucket (`yearlens-private`).
- Provision Google Gemini API key and verify `GEMINI_MODEL` availability for your account.
- Populate `.env` (local) and Render Dashboard secrets (production); run `alembic upgrade head` against PostgreSQL.
- Run `python -m scripts.bootstrap_evaluator` against production PostgreSQL to create `evaluator@yearlens.app` with a strong generated password.
- Execute live provider verification and manual API testing before starting Phase 2 (React/TS/Vite/Tailwind frontend).
