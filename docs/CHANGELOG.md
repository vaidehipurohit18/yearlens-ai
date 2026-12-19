# YearLens AI — Changelog

All notable changes to the repository are recorded here.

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
