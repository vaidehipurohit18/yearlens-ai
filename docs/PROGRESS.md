# YearLens AI — Progress Tracker

**Current Phase**: Phase 9 — Render Pre-Deployment Audit **COMPLETE** / Awaiting Owner Manual Render Service Creation & URL  
**Last Updated**: 2026-12-19

## Subphase Status
- [x] Phase 0: Project foundation (`.gitignore`, `.env.example`, `README.md`, `render.yaml`) and all 10 `docs/*.md` files
- [x] Phase 1: Complete FastAPI modular monolith backend (16 SQLAlchemy 2.x models, Alembic initial migration `4baaccddef31_initial_schema.py`, Argon2id/sessions/CSRF, 7-format ingestion & normalisation, deterministic analytics, evidence/confidence engine, official `google-genai` SDK integration, Ask Your Year, Reality Check, Year Ahead, ReportLab PDF reports, synthetic demo dataset + evaluator bootstrap)
- [x] GitHub Backup: `main` pushed to `https://github.com/vaidehipurohit18/yearlens-ai.git`
- [x] **Phase 4 — Live Supabase PostgreSQL (PASS)**:
  - Connected via Session Pooler (`aws-1-eu-west-2.pooler.supabase.com:5432`, user `postgres.zogorpctqczdqljlnjmb`, PostgreSQL `17.12`).
  - Client-side TLS confirmed (`pgconn.ssl_in_use = True`).
  - Confirmed `public` schema was empty (0 existing tables) before migrating.
  - Executed `alembic upgrade head` -> `4baaccddef31 (head)`.
  - Verified **16/16 ORM tables** and **17/17 key indexes** present.
  - Executed SQLAlchemy CRUD roundtrip (`CREATE`/`READ`/`UPDATE`/`DELETE`) and removed all temporary test records.
- [x] **Phase 5 — Live Supabase Private Storage (`yearlens-private`) (PASS)**:
  - Verified `public=False`, `file_size_limit=10485760` (10 MB), service-role/secret key auth (`HTTP 200`), upload, list check, public access denial, 60s signed URL download, deletion, and post-delete confirmation.
- [x] **Phase 6 — Live Google Gemini API (PASS with `gemini-3.5-flash-lite`)**:
  - `gemini-3.5-flash-lite` structured-output call via `GoogleGenAIClient` succeeded (`InsightInterpretationAIOutput`, `FACT`, exact cited UUID matched, `205` tokens).
  - Note: project-root `.env` still read `gemini-2.5-flash-lite` during the Phase 4 check — owner should save `GEMINI_MODEL=gemini-3.5-flash-lite` in local `.env` before local runs.
- [x] **Phase 8 — Backend Acceptance Audit (PASS with targeted hardening fixes)**:
  - Replaced `startswith` with `is_relative_to` in SPA static serving (`backend/app/main.py`).
  - Added rollback + orphan storage object cleanup in `uploads.py` and `reports.py` if DB persistence fails after upload.
  - Fixed `render.yaml` for Render **Free Plan** by moving `alembic upgrade head` from unsupported `preDeployCommand` into `startCommand`.
  - Updated default `GEMINI_MODEL` to `gemini-3.5-flash-lite` in `config.py`, `render.yaml`, and `.env.example`.
  - Re-ran full pytest suite: **17 passed, 1 upstream warning, 0 failed** in `12.70s`.
- [~] **Phase 9 — Render Backend Deployment**:
  - Pre-deployment audit **PASSED**: `render.yaml` valid YAML, `plan: free`, `runtime: python`, `rootDir: backend`, `PYTHON_VERSION=3.12.7`, `alembic upgrade head && uvicorn ... --proxy-headers --forwarded-allow-ips='*'` (no paid `preDeployCommand`), `healthCheckPath: /health`, `generateValue: true` on `APP_SECRET_KEY`, `cookie_secure=True` in production, `GEMINI_MODEL=gemini-3.5-flash-lite`.
  - **Awaiting Owner Action**: Create the Render Free Web Service from `vaidehipurohit18/yearlens-ai` (`main`) and share the public `https://*.onrender.com` URL for live endpoint verification.
- [ ] **Phase 10 — Frontend Development (React + TS + Vite + Tailwind)**
- [ ] **Phase 11 — Frontend/Backend Integration**
- [ ] **Phase 12 — End-to-End Testing & Security Audit (Render URL)**
- [ ] **Phase 13 — Final Evaluator Readiness**

## Remaining Owner Actions Before / During Phase 9
1. Verify/save `GEMINI_MODEL=gemini-3.5-flash-lite` in local `.env` (was still `gemini-2.5-flash-lite` during Phase 4 inspection).
2. Approve Phase 9 (Render Free Web Service deployment). During Render setup, enter `DATABASE_URL`, `SUPABASE_URL`, `SUPABASE_SERVICE_ROLE_KEY`, `GEMINI_API_KEY`, and `ALLOWED_ORIGINS` in the Render Dashboard (`APP_SECRET_KEY` auto-generates via `render.yaml`; `GEMINI_MODEL` defaults to `gemini-3.5-flash-lite`).
