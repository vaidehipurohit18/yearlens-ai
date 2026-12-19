# YearLens AI — Changelog

All notable changes to the repository are recorded here.

## [0.1.1] - 2026-12-19 (GitHub Backup & Supabase Connectivity Audit)
### Added / Completed
- Audited local repository, `.gitignore`, `.env.example`, and scanned all source/doc files for secrets (0 found).
- Initialized Git repository on `main`, linked remote `origin` (`https://github.com/vaidehipurohit18/yearlens-ai.git`), committed and pushed 85 files (commit `028fbcc24b3393c0d83c5e9a521e5fb1bd750105`).
- Created local gitignored `.env` template with freshly generated `APP_SECRET_KEY` and non-secret Supabase metadata (no real secrets stored in repo).
- Diagnosed Supabase connectivity: HTTPS API endpoint reachable; direct PostgreSQL host `db.zogorpctqczdqljlnjmb.supabase.co` resolves to IPv6-only (`AAAA`) with TCP 5432 unreachable from this machine (Session Pooler recommended).
- Updated `PROGRESS.md`, `TEST_REPORT.md`, `RESUME_PROMPT.md`, and `CHANGELOG.md` pending owner credentials in local `.env`.

## [0.1.0] - 2026-12-19 (Phase 0 + Phase 1 Complete Backend)
### Added
- **Foundation & Docs**: `.gitignore`, `.env.example`, `README.md`, `render.yaml`, and 10 documentation files under `docs/`.
- **Core Backend**: `app/core/config.py`, `exceptions.py`, `logging.py`, `security.py`, `app/main.py` (with future same-origin SPA serving support).
- **Database**: SQLAlchemy 2.x 16-entity modular schema (`users`, `sessions`, `workspaces`, `workspace_members`, `data_sources`, `uploaded_files`, `extracted_records`, `analysis_runs`, `monthly_metrics`, `insights`, `evidence`, `conversations`, `messages`, `insight_feedback`, `action_plans`, `reports`), portable `GUID` type, repositories, and Alembic migration `4baaccddef31_initial_schema.py`.
- **Auth & Workspaces**: `/api/v1/auth`, `/api/v1/users`, `/api/v1/workspaces` with Argon2id, opaque hashed sessions, HttpOnly/SameSite cookies, CSRF verification, and sliding-window rate limiting.
- **Ingestion & Normalisation**: `SupabaseStorageBackend` REST client, `InMemoryStorageBackend`, upload validator (ext/MIME/magic bytes/10MB/filename sanitization/SHA-256 dup detection), 7 parsers (CSV, XLSX, PDF selectable text, DOCX, TXT, MD, ICS), flexible normalisation preserving source attribution & null missing values, `/api/v1/sources`, `/api/v1/uploads`.
- **Analytics & Evidence**: Deterministic Python analytics engine distinguishing `has_data`/`no_data`/`incomplete`/`confirmed_inactivity`, per-currency expense tracking, postponed goal tracking, anomalies, deterministic confidence scoring, workspace-scoped evidence ID resolution, `/api/v1/analytics`, `/api/v1/insights`.
- **AI, Chat, Reality Check, Planning, Reports**: Official `google-genai` SDK wrapper (`1.14.0`) with Pydantic structured outputs, prompt-injection fencing, retries/timeouts/token budgeting; `/api/v1/conversations`, `/api/v1/feedback`, `/api/v1/plans`, `/api/v1/reports` with ReportLab PDF generation and signed download URLs.
- **Demo & Bootstrap**: Immutable synthetic dataset (`backend/demo_data/`), `expected_results.json`, idempotent seeding & safe reset (`/api/v1/demo`), and `scripts/bootstrap_evaluator.py`.
- **Tests**: 17 automated pytest tests covering auth/security, ingestion/extraction/normalisation, analytics/evidence, mocked Gemini AI workflows & reports, and demo seeding/bootstrap.

### Fixed
- Added `import app.database.base` to `alembic/script.py.mako` and initial migration `4baaccddef31_initial_schema.py` so `GUID()` resolves cleanly on upgrade.
- Replaced ORM bulk deletes in `reset_demo_workspace` with explicit child-before-parent SQL deletes to eliminate SQLAlchemy cascade warnings.
