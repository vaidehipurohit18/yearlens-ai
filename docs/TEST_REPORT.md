# YearLens AI — Test Report

**Last Updated**: 2026-12-19  
**Python**: 3.12.10 (`backend/.venv`)  
**Test Runner**: `pytest 8.3.5`  
**OpenAPI Surface Verified**: **40 paths**, **54 operations**

## 1. Automated Unit & Integration Tests (Executed — Mocked External Providers)
Command: `backend\.venv\Scripts\pytest.exe -v`  
Database: Isolated temporary SQLite per test (`PRAGMA foreign_keys=ON`)  
Storage: `InMemoryStorageBackend`  
AI Provider: `FakeGeminiClient` (test double — **does NOT verify live Gemini API**)

**Result: 17 passed, 1 upstream warning, 0 failed in 11.91s**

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

## 2. Database Migration Verification (SQLite Only — NOT Proof of PostgreSQL Compatibility)
- `alembic revision --autogenerate -m "initial_schema"` -> `4baaccddef31_initial_schema.py` (16 tables + indexes)
- `alembic upgrade head` -> PASSED (SQLite)
- `alembic downgrade base` -> PASSED (SQLite)
- `alembic upgrade head` -> PASSED (SQLite)

## 3. Repository Security & Network Connectivity Audit (2026-12-19)
- Secret pattern scan across tracked/workspace files (excluding `.venv`): **0 secrets found**.
- `.gitignore` verified blocking `.env`, `backend/.env`, `backend/.venv`, `backend/yearlens_dev.db`.
- GitHub private remote push (`origin/main`): **PASSED** (commit `028fbcc24b3393c0d83c5e9a521e5fb1bd750105`).
- Supabase HTTPS endpoint (`zogorpctqczdqljlnjmb.supabase.co:443`): **REACHABLE (`True`)**.
- Supabase direct DB host (`db.zogorpctqczdqljlnjmb.supabase.co:5432`): **IPv6-only (`AAAA`), TCP 5432 NOT reachable (`False`)** from this machine; Session Pooler URI recommended.

## 4. Live Provider Verification (NOT YET EXECUTED — Local `.env` Credentials Needed)
- [ ] Supabase PostgreSQL (`DATABASE_URL`) — live `alembic upgrade head`, schema/index inspection, and temporary CRUD verification
- [ ] Supabase Private Storage (`SUPABASE_URL`, `SUPABASE_SERVICE_ROLE_KEY`, `SUPABASE_STORAGE_BUCKET=yearlens-private`) — privacy check, upload, signed URL verification, delete
- [ ] Google Gemini API (`GEMINI_API_KEY`, `GEMINI_MODEL`) — live minimal structured-output request using `google-genai==1.14.0`
