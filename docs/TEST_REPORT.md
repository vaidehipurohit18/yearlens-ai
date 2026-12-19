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

**Result: 17 passed, 1 upstream warning, 0 failed in 11.78s**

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

## 3. Live Provider Verification Results (2026-12-19)

| # | Check | Status | Details (Non-Secret) |
|---|---|---|---|
| 1 | Supabase PostgreSQL connection & SSL | **FAIL** | Reached `aws-1-eu-west-2.pooler.supabase.com:5432` as `postgres.zogorpctqczdqljlnjmb` (`sslmode=require`), but rejected with `psycopg.OperationalError: FATAL: password authentication failed for user "postgres"`. URL syntax verified clean. |
| 2 | Live Alembic migration (`upgrade head`) | **BLOCKED** | Blocked by PostgreSQL password authentication failure. No tables modified. |
| 3 | Live schema & indexes (16 tables) | **BLOCKED** | Blocked by PostgreSQL password authentication failure. |
| 4 | Live PostgreSQL CRUD roundtrip | **BLOCKED** | Blocked by PostgreSQL password authentication failure. |
| 5 | Supabase Storage authentication | **PASS** | Server-side secret key (`sb_secret_*` format, 41 chars) authenticated cleanly against `GET /storage/v1/bucket/yearlens-private` (HTTP `200`). |
| 6 | Private bucket verification | **PASS** | `bucket_id=yearlens-private`, `public=False`, `file_size_limit=10485760` (10 MB). Unauthenticated `/object/public/...` request was denied (HTTP `>=400`). |
| 7 | Private Storage upload & list verify | **PASS** | Uploaded temporary object under `_healthcheck/<uuid>.txt` via `SupabaseStorageBackend` and confirmed present via authenticated list API. |
| 8 | Signed download URL | **PASS** | Created 60s signed URL via `SupabaseStorageBackend.create_signed_url` (URL redacted) and verified downloaded bytes matched uploaded payload identically. |
| 9 | Private Storage deletion | **PASS** | Deleted temporary object via `SupabaseStorageBackend.delete_object` and confirmed absent via authenticated list API. |
| 10 | Real Gemini API structured-output | **PASS** (`gemini-3.5-flash-lite`) | Configured `.env` value `gemini-2.5-flash-lite` returned `404 NOT_FOUND` ("no longer available to new users. Please update your code to use models/gemini-3.5-flash-lite"), cleanly mapped to `AIUnavailableError`. Retested with existing `GoogleGenAIClient` + `gemini-3.5-flash-lite` and `InsightInterpretationAIOutput` schema: **PASS** (`classification=FACT`, exact cited UUID matched, `prompt=103`, `completion=102`, `total=205` tokens). |

### Accessible Flash-Lite Models Observed
`models/gemini-flash-lite-latest`, `models/gemini-2.5-flash-lite` (returns 404 on generation for new users), `models/gemini-3.1-flash-lite-preview`, `models/gemini-3.1-flash-lite`, `models/gemini-3.1-flash-lite-image`, `models/gemini-3.5-flash-lite`, `models/gemini-3.8-flash-lite-tts`.

## 4. Security & Hygiene Notes
- Zero credentials, DB URLs with passwords, API keys, service-role keys, session tokens, or signed URLs are stored in tracked files or docs.
- Local `.env` remains gitignored and untracked.
