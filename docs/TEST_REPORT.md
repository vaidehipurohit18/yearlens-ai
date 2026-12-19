# YearLens AI — Test Report

**Last Updated**: 2026-12-19  
**Python**: 3.12.10 (`backend/.venv`)  
**Test Runner**: `pytest 8.3.5`  
**OpenAPI Surface Verified**: **40 paths**, **54 operations**

## 1. Automated Unit & Integration Tests (Executed — Post-Phase 8 Fixes)
Command: `backend\.venv\Scripts\pytest.exe -v`  
Database: Isolated temporary SQLite per test (`PRAGMA foreign_keys=ON`)  
Storage: `InMemoryStorageBackend`  
AI Provider: `FakeGeminiClient` (test double — live Gemini verified separately below)

**Result: 17 passed, 1 upstream warning, 0 failed in 12.70s**

| Test File | Test Name | Status |
|---|---|---|
| `test_ai_workflows_and_reports.py` | `test_health_and_openapi` | PASSED |
| `test_ai_workflows_and_reports.py` | `test_ai_unavailable_keeps_deterministic_analytics_alive` | PASSED |
| `test_ai_workflows_and_reports.py` | `test_mocked_gemini_analysis_strips_fake_evidence_ids` | PASSED |
| `test_ai_workflows_and_reports.py` | `test_ask_your_year_reality_check_year_ahead_and_pdf_reports` | PASSED |
| `test_analytics_and_evidence.py` | `test_deterministic_analytics_known_outcomes_and_missing_vs_zero` | PASSED |
| `test_analytics_and_evidence.py` | `test_mixed_currencies_never_summed_together` | PASSED |
| `test_analytics_and_evidence.py` | `test_confidence_rules_and_evidence_resolution` | PASSED |
| `test_auth_and_security.py` | `test_argon2id_hashing_and_verification` | PASSED |
| `test_auth_and_security.py` | `test_register_login_me_logout_and_csrf` | PASSED |
| `test_auth_and_security.py` | `test_login_rate_limiting` | PASSED |
| `test_auth_and_security.py` | `test_cross_user_workspace_ownership_isolation` | PASSED |
| `test_demo_and_bootstrap.py` | `test_demo_seed_matches_expected_results_and_is_idempotent` | PASSED |
| `test_demo_and_bootstrap.py` | `test_evaluator_bootstrap_generates_strong_password_and_is_idempotent` | PASSED |
| `test_ingestion_extraction_normalisation.py` | `test_file_validation_security_rules` | PASSED |
| `test_ingestion_extraction_normalisation.py` | `test_all_seven_parsers_extract_correctly` | PASSED |
| `test_ingestion_extraction_normalisation.py` | `test_normalisation_preserves_missing_values_and_attribution` | PASSED |
| `test_ingestion_extraction_normalisation.py` | `test_upload_endpoint_pipeline_and_duplicate_detection` | PASSED |

Known warning (upstream, non-blocking):
- `starlette/testclient.py:37: DeprecationWarning: The anyio.abc.BlockingPortal alias is deprecated`

## 2. Live Provider Verification Results (2026-12-19)

| # | Check | Status | Details (Non-Secret) |
|---|---|---|---|
| 1 | Supabase PostgreSQL connection & TLS | **PASS** | Connected to `aws-1-eu-west-2.pooler.supabase.com:5432` as `postgres.zogorpctqczdqljlnjmb` (PostgreSQL `17.12`). Client-side TLS confirmed (`pgconn.ssl_in_use=True`; `pg_stat_ssl` reports internal pooler-to-DB hop as `False`, expected with Supavisor). |
| 2 | Live Alembic migration (`upgrade head`) | **PASS** | Empty `public` schema confirmed (0 tables) before migrating. Executed `alembic upgrade head` -> `4baaccddef31 (head)`. |
| 3 | Live schema & indexes | **PASS** | Verified **16/16 ORM tables** (`missing=[]`) and **17/17 key indexes** (`missing=[]`). |
| 4 | Live PostgreSQL CRUD roundtrip | **PASS** | `CREATE`/`READ`/`UPDATE`/`DELETE` verified via SQLAlchemy session on temporary user + workspace + membership; all test records deleted and verified absent. |
| 5 | Supabase Storage authentication | **PASS** | `sb_secret_*` key authenticated against `GET /storage/v1/bucket/yearlens-private` (HTTP `200`). |
| 6 | Private bucket verification | **PASS** | `public=False`, `file_size_limit=10485760` (10 MB). Unauthenticated `/object/public/...` request denied (`HTTP >=400`). |
| 7 | Private Storage upload & list verify | **PASS** | Uploaded temporary object under `_healthcheck/<uuid>.txt` via `SupabaseStorageBackend` and confirmed via list API. |
| 8 | Signed download URL | **PASS** | Generated 60s signed URL (redacted) and confirmed byte-exact download. |
| 9 | Private Storage deletion | **PASS** | Deleted temporary object and confirmed absent via list API. |
| 10 | Real Gemini API structured-output | **PASS** (`gemini-3.5-flash-lite`) | `gemini-2.5-flash-lite` returned `404 NOT_FOUND` (deprecated for new users); cleanly caught as `AIUnavailableError`. `gemini-3.5-flash-lite` via `GoogleGenAIClient` returned valid `InsightInterpretationAIOutput` (`classification=FACT`, exact UUID cited, `205` total tokens). |

## 3. Phase 8 Backend Acceptance Audit Findings & Fixes
- **Fixed — Render Free-tier compatibility**: Removed `preDeployCommand` (paid-only on Render) from `render.yaml`; moved `alembic upgrade head &&` into `startCommand`.
- **Fixed — SPA path prefix hardening**: Replaced `str(candidate).startswith(...)` with `candidate.is_relative_to(...)` in `backend/app/main.py`.
- **Fixed — Orphaned storage cleanup**: Added rollback + best-effort `storage.delete_object()` in `uploads.py` and `reports.py` if DB persistence fails after uploading bytes.
- **Fixed — Default Gemini model alignment**: Updated `gemini-2.5-flash` -> `gemini-3.5-flash-lite` in `config.py`, `render.yaml`, and `.env.example`.
- **Noted (non-blocking minor observations)**:
  - `GET /health` returns HTTP `200` with `"status": "degraded"` on DB blip (prevents Render restart loops while reporting status honestly).
  - `auth_rate_limiter` is in-memory (appropriate for single-instance Render Free Web Service; not distributed).
  - `exclude_private=True` excludes private insights/excerpts in PDF reports, though aggregate workspace counts in `summary_payload` come from the latest `AnalysisRun`.
  - Project-root `.env` still showed `GEMINI_MODEL=gemini-2.5-flash-lite` during Phase 4 inspection; owner should save `gemini-3.5-flash-lite` locally.

## 4. Security & Hygiene Notes
- Zero credentials, DB URLs with passwords, API keys, service-role keys, session tokens, or signed URLs appear in tracked files or docs.
- Local `.env` remains gitignored and untracked.

## 5. Phase 9 — Render Pre-Deployment Audit (2026-12-19)
- `render.yaml` YAML validity & Free-tier config: **PASS** (`yearlens-ai-api`, `plan: free`, `rootDir: backend`, `PYTHON_VERSION=3.12.7`, no `preDeployCommand`, `startCommand` runs `alembic upgrade head && uvicorn ... --proxy-headers --forwarded-allow-ips='*'`, `healthCheckPath: /health`).
- Production `Settings.validate_production_secrets()` (with dummy non-secret inputs): **PASS** (empty issues list when valid, catches weak `APP_SECRET_KEY`, enables `cookie_secure=True`).
- ASGI app import (`app.main:app`): **PASS** (`YearLens AI API v0.1.0`).
- Live Render URL verification (`/health`, `/docs`, `/openapi.json`, auth/CSRF, DB, Storage, Gemini): **NOT TESTED** (awaiting owner manual Render service creation and public URL).
