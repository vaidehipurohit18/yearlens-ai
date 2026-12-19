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

## 5. Phase 9 — Render Deployment & Live API Verification (2026-12-19)
**Production URL**: `https://yearlens-ai-api.onrender.com`  
**Owner-confirmed baseline**: `GET /health` -> `status=ok`, `env=production`, `database=connected`, `supabase_storage_configured=true`, `gemini_configured=true`, `gemini_model=gemini-3.5-flash-lite`; `GET /docs` and `GET /openapi.json` accessible.

### Live End-to-End Workflow Results — **13 PASS, 0 FAIL, 0 BLOCKED**
Executed using disposable accounts and synthetic data only; **all temporary records, private Storage objects, workspace, and both disposable user rows were cleaned up**.

| Step | Check | HTTP Status | Status | Result (Non-Secret) |
|---|---|---|---|---|
| 1 | Register disposable account | `201` | **PASS** | User created with auto-created default workspace. |
| 2 | Login + cookie flags + CSRF | `login=200`, `no_csrf=403`, `with_csrf=200` | **PASS** | `HttpOnly=True`, `Secure=True`, `SameSite=lax`. |
| 3 | Get authenticated user profile | `200` | **PASS** | Returned updated profile matching authenticated session. |
| 4 | Create workspace | `201` | **PASS** | Workspace created for target year `2025`. |
| 5 | Upload CSV + extract + private Storage | `upload=201`, `records=200` | **PASS** | `processing_status=completed`, `record_count=4`, `fetched=4`. |
| 6 | Run deterministic analytics | `200` | **PASS** | `total=4`, `achievements=1`, `postponed=2`, `expense_usd=45.0`, `months=12`. |
| 7 | Generate evidence-linked insights (live Gemini) | `200` | **PASS** | `ai_status=completed`, `gemini-3.5-flash-lite`, `total_insights=9`, `gemini_insights=3`, `gemini_evidence_links=4`. |
| 8 | Ask Your Year (live Gemini) | `conv=201`, `msg=201` | **PASS** | `cls=FACT`, `cited=3`, grounded answer mentioning postponed Spanish A2 & `$45`, tokens `1254+257`. |
| 9 | Reality Check challenge & reassessment | `201` | **PASS** | `status=reassessed`, `revised_cls=FACT`, `user_context_verified_as_source=False`. |
| 10 | Generate Year Ahead plan (live Gemini) | `201` | **PASS** | `priorities=2`, `milestones=2`, `ref_insights=5`. |
| 11 | Generate & download PDF report | `gen=201`, `sign=200`, `pdf_get=200` | **PASS** | `8954` bytes stored & downloaded, `%PDF-` magic confirmed, `expires_in=300s` (signed URL redacted). |
| 12 | Logout & session invalidation | `logout=200`, `me_after=401` | **PASS** | Session revoked and cookie cleared. |
| 13 | Cross-user workspace/resource isolation | `404` on all 4 probes | **PASS** | Foreign `workspace`, `upload`, `insight`, and `report_dl` all denied with `404`. |

**Cleanup verified**: Temp PDF report (`200`), temp CSV upload + private Storage object (`200`), temp conversation (`200`), temp plan (`200`), temp workspace (`200`), and `2` disposable user rows deleted. Evaluator account and schema untouched.

## 6. Phase 10 — Frontend Build, SPA Integration & Security Checks (2026-12-19)
- `cd frontend && npm install`: **PASS** (`127` packages added, `0 vulnerabilities`).
- `cd frontend && npm run build` (`tsc -b && vite build`): **PASS** (0 TypeScript errors, built in `8.00s`).
  - `dist/index.html`: `1.23 kB` (`gzip: 0.63 kB`)
  - `dist/assets/index-*.css`: `29.50 kB` (`gzip: 5.98 kB`)
  - `dist/assets/vendor-*.js`: `52.91 kB` (`gzip: 18.63 kB`)
  - `dist/assets/index-*.js`: `341.06 kB` (`gzip: 96.10 kB`)
  - `dist/assets/charts-*.js`: `395.85 kB` (`gzip: 108.85 kB`)
- FastAPI same-origin SPA serving check (via `TestClient`, no local web server started):
  - `GET /` -> `200` (`text/html`, contains `YearLens AI`): **PASS**
  - `GET /insights/some-id` (SPA deep-link fallback) -> `200` (`text/html`): **PASS**
  - `GET /api/v1/auth/me` (API precedence) -> `401`: **PASS**
  - `GET /health` (health precedence) -> `200`: **PASS**
  - `GET /..%2F..%2F.env` (traversal blocked) -> returns SPA HTML, no `.env` leaked: **PASS**
- Frontend secret & storage scan (`GEMINI_API_KEY`, `SUPABASE_SERVICE_ROLE_KEY`, `DATABASE_URL`, `sb_secret_`, `AIza*`, `localStorage`, `sessionStorage`): **PASS** (0 secrets; only comment/UI text explaining CSRF stays in memory).
- Live Render frontend deployment & browser E2E testing: **NOT TESTED** (deferred to Phase 11/12 after owner review).

## 7. Phase 11 — Refinement Build, Regression & Single-Service SPA Checks (2026-12-19)
- `npm --prefix frontend run build` (`tsc -b && vite build`): **PASS** (`0` errors, `0` warnings, `9.51s`).
  - `dist/index.html`: `1.23 kB` (`gzip: 0.62 kB`)
  - `dist/assets/index-*.css`: `29.85 kB` (`gzip: 6.04 kB`)
  - `dist/assets/vendor-*.js`: `52.91 kB` (`gzip: 18.63 kB`)
  - `dist/assets/index-*.js`: `345.01 kB` (`gzip: 96.91 kB`)
  - `dist/assets/charts-*.js`: `395.85 kB` (`gzip: 108.85 kB`)
- `backend\.venv\Scripts\pytest.exe -v`: **PASS** (`17 passed, 1 upstream warning, 0 failed` in `15.44s`).
- `render.yaml` & Single-Service FastAPI SPA Checks:
  - `render.yaml` valid YAML (`rootDir: None`, `plan: free`): **PASS**
  - `resolved_frontend_dist_dir()` auto-detection (`frontend/dist`) and relative (`../frontend/dist`): **PASS**
  - `GET /` -> `200`, `Cache-Control: no-cache`: **PASS**
  - `GET /reality-check?insight=abc` -> `200` (`text/html`): **PASS**
  - `GET /api` (exact) -> `404` (`RESOURCE_NOT_FOUND`): **PASS**
  - `GET /api/v1/auth/me` -> `401`: **PASS**
  - `GET /health` -> `200`: **PASS**
  - `GET /..%2F..%2F.env` -> SPA HTML, no `.env` leaked: **PASS**
- Live single-service Render frontend verification (Part E): **Completed below (2026-12-19)**.

## 8. Phase 11 Part E — Live Single-Service Production Verification (2026-12-19)
**Production URL**: `https://yearlens-ai-api.onrender.com`  
**Deployed Commit**: `d0eac57388a3efe3bafded70c0dc7ecf02ab9b45`  
**Note**: Owner-reported manual journey (registration, onboarding, demo seed 40 records/4 sources, deterministic analysis, Ask Your Year `FACT` w/ 3 citations) is logged as an observation only and verified independently below.

### 8.1 Automated Live HTTP, SPA, AI & Security Suite — **21 PASS, 0 FAIL, 0 BLOCKED**
All disposable accounts, workspace resources, 4 disposable demo Storage objects, and 2 temporary user rows were cleaned up. Existing user accounts and schema were untouched.

| # | Category | Check | Status | Observed | Expected |
|---|---|---|---|---|---|
| 1 | SPA | `GET /` (landing & headers) | **PASS** | HTTP `200`, `title=True`, `no-cache=True`, `nosniff=True`, `XFO=DENY` | 200 HTML + security headers |
| 2 | SPA | Static assets & secret scan | **PASS** | `charts-*.js`, `index-*.js`, `index-*.css`, `vendor-*.js` all `200`, `secret_leak=False` | All bundles 200, 0 secrets |
| 3 | SPA | Deep-link refresh routes | **PASS** | `6/6` returned `200 text/html` (`/login`, `/register`, `/dashboard`, `/data-studio`, `/insights/...`, `/reality-check`) | All return SPA shell |
| 4 | System | `GET /health` | **PASS** | HTTP `200`, `status=ok`, `database=connected`, `model=gemini-3.5-flash-lite` | Healthy + integrations true |
| 5 | Security | API precedence, unauth & traversal | **PASS** | `/api=404`, `/api/v1/workspaces(unauth)=401`, `traversal_safe=True` | 404 JSON, 401, no `.env` |
| 6 | Validation | Weak password rejected | **PASS** | HTTP `422`, `code=WEAK_PASSWORD` | 422 WEAK_PASSWORD |
| 7 | Auth | Register, cookie flags & `/auth/me` | **PASS** | `reg=201`, `me=200`, `HttpOnly/Secure/SameSite=lax=True` | Cookie flags + persistence |
| 8 | Security | CSRF enforcement | **PASS** | `missing=403`, `wrong=403`, `valid=200` | Reject missing/invalid |
| 9 | Demo | Seed, idempotency & reset | **PASS** | `expected=40`, `seed1=40`, `seed2_skipped=4`, `reset=40` | Matches expected, idempotent |
| 10 | Workspaces | Create & list workspaces | **PASS** | `create=201`, `listed=3` | Personal, demo & custom |
| 11 | Security | File validation (`.exe` & fake PDF) | **PASS** | `exe=422`, `fake_pdf=422` | Both rejected 422 |
| 12 | Ingestion | Private CSV upload, extract & dup | **PASS** | `upload=201`, `count=4`, `dup=409`, `fetched=4` | Extracted 4, dup 409 |
| 13 | Analytics | Deterministic analytics accuracy | **PASS** | HTTP `200`, `total=4`, `postponed=2`, `usd=20.0` | Exact computed values |
| 14 | AI | Gemini insights & evidence detail | **PASS** | HTTP `200`, `ai_status=completed`, `gemini-3.5-flash-lite`, `gemini=3`, `detail_ev=2` | Resolved evidence |
| 15 | AI | Ask Your Year (live Gemini) | **PASS** | HTTP `201`, `cls=FACT`, `cited=3`, `gemini-3.5-flash-lite` | Grounded cited answer |
| 16 | AI | Reality Check reassessment | **PASS** | HTTP `201`, `status=reassessed`, `user_context_verified_as_source=False` | Persisted separately |
| 17 | Planning | Year Ahead generate & edit | **PASS** | `gen=201`, `patch=200` | Persisted edits |
| 18 | Reports | PDF report & private signed download | **PASS** | `gen=201`, `sign=200`, `pdf_get=200`, `5325` bytes, `%PDF-` magic (URL redacted) | Private signed download |
| 19 | Errors | Nonexistent resource 404 | **PASS** | HTTP `404` standard JSON error envelope | 404 error envelope |
| 20 | Auth | Logout revokes session | **PASS** | `logout=200`, `me_after=401` | Revoked |
| 21 | Security | Cross-user isolation (5 probes) | **PASS** | `custom_ws=404`, `demo_ws=404`, `upload=404`, `insight=404`, `report_dl=404` | All 5 denied 404 |

**Cleanup verified**: Temp report (`200`), upload (`200`), conversation (`200`), plan (`200`), custom workspace (`200`), `4` disposable demo Storage objects, and `2` disposable user rows deleted.

### 8.2 Read-Only Browser UI & Routing Check (`1280x800`) — **6 PASS, 0 FAIL**
- `GET /` landing page: **PASS** (warm ivory/editorial layout, Epistemic Contract & Methodology rendered, 0 broken images, 0 horizontal overflow).
- Click `"How it works"` → scrolls to `#methodology`: **PASS**.
- `GET /login`: **PASS** (email/password inputs & Register link rendered).
- Unauthenticated `GET /dashboard` → redirects to `/login`: **PASS** (auth guard).
- `GET /this-page-does-not-exist` → 404 `"Page not found"` view: **PASS** *(minor note: `<button>` nested inside `<a href="/">` — non-blocking)*.
- `GET /register` + browser reload: **PASS**.
- Browser console JS errors: **0**. Expected unauthenticated `GET /api/v1/auth/me -> 401` observed during initial session probe.

### 8.3 Items Intentionally Not Forced Live
- **Forced live Gemini quota exhaustion (`429`)**: **NOT TESTED** live to conserve free-tier quota (verified in automated unit test suite via mocked `AIQuotaExceededError`).
- **Mobile drawer interaction (`390x844`)**: **NOT TESTED** in automated browser check (CSS responsive breakpoints & `Escape` handler implemented; manual phone check recommended before submission).

## 9. Phase 13A & 13B — Demo Fix, Dataset Audit & Live Evaluator Verification (2026-12-19)
### 9.1 Phase 13A — `journal_2025.md` Fix (`166688b`)
- `journal_2025.md`: `raw=10, norm=10, undated=0, non_valid=0, status=completed` (**PASS**)
- `calendar_2025.ics`: `raw=6, norm=6, undated=0, non_valid=0, status=completed` (**PASS**)
- `goals_and_milestones_2025.csv`: `raw=15, norm=15, undated=0, non_valid=0, status=completed` (**PASS**)
- `expenses_2025.csv`: `raw=9, norm=9, undated=0, non_valid=0, status=completed` (**PASS**)
- `expected_results.json` diff: **`18/18 MATCH`**, `40` dated records, `0` undated.
- `backend\.venv\Scripts\pytest.exe -v`: **`17 passed, 1 upstream warning, 0 failed`** in `13.09s`.

### 9.2 Phase 13B — Live `evaluator@yearlens.app` Verification
- Account created idempotently (was absent); strong random password written **only** to gitignored `EVALUATOR_CREDENTIALS.local.txt`.
- Demo workspace ID: `460ba54a-c286-4583-8f78-6334a13ae77a` (`is_synthetic=True`).
- `POST /api/v1/auth/login`: **`HTTP 200`** (**PASS**)
- `GET /api/v1/uploads` (4 demo files): **ALL 4 `completed`** (`expenses_2025.csv`: `9`, `goals_and_milestones_2025.csv`: `15`, `calendar_2025.ics`: `6`, `journal_2025.md`: `10`) (**PASS**)
- `GET /api/v1/analytics/summary`: `total=40, undated=0, sources=4, months=10, missing=[7, 11], usd=340.0` (**PASS**)
- `GET /api/v1/insights`: `6` deterministic insights resolved (**PASS**)
- `POST /api/v1/conversations/.../messages` (Ask Your Year live Gemini): **`PASS`** (`cls=FACT`, `cited=3`, `gemini-3.5-flash-lite`; smoke-check thread deleted afterward).
- Cross-user isolation probe against evaluator demo workspace: `ws=404`, `insights=404` (**PASS**; disposable probe user deleted).
