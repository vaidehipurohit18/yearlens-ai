# YearLens AI — Changelog

All notable changes to the repository are recorded here.

## [1.0.0] - 2026-12-19 (Phases 13–15: Demo Fix, Evaluator Bootstrap, Submission Package & Final Audit)
### Fixed
- `backend/demo_data/journal_2025.md`: Removed stray undated Markdown header lines so extraction emits exactly 10 dated entries (`0` undated) and `status=completed` (`18/18` `expected_results.json` match).
- `.gitignore`: Added `*.local.txt` to ensure local evaluator credentials handoff file is never tracked.

### Added
- Bootstrapped `evaluator@yearlens.app` with strong random password stored strictly in local gitignored `EVALUATOR_CREDENTIALS.local.txt` and verified isolated demo workspace (`460ba54a-c286-4583-8f78-6334a13ae77a`), 4/4 `completed` files, 40 dated records, live Ask Your Year, and cross-user `404` isolation.
- `docs/EVALUATOR_GUIDE.md` — judge login, walkthrough, and limitations guide (no passwords).
- `docs/FINAL_READINESS_REPORT.md` — final Phase 15 security, reliability, and readiness audit.
- `submission/` competition package: `PROJECT_REPORT.md`, `PRESENTATION_OUTLINE.md`, `PITCH_AND_DEMO_SCRIPT.md`, and `screenshots/live_deployed_register_page.png`.

## [0.5.1] - 2026-12-19 (Phase 11 Part E Live Single-Service Production Verification)
### Verified
- Live single-service production deployment verified at `https://yearlens-ai-api.onrender.com` (commit `d0eac57388a3efe3bafded70c0dc7ecf02ab9b45`).
- Automated live HTTP/SPA/AI/Security suite: **21/21 PASS, 0 FAIL, 0 BLOCKED** (including full auth/CSRF, demo seed/idempotency/reset, file validation, private Storage, deterministic analytics, live Gemini insights/Q&A/Reality Check/Year Ahead, PDF signed download, logout, and 5/5 cross-user `404` isolation).
- Read-only browser UI/routing check: **6/6 PASS** (zero JS console errors, auth guard, 404 view, `#methodology` anchor, refresh).
- Cleaned up all disposable test records, 4 disposable demo Storage objects, and 2 temporary user rows.

## [0.5.0] - 2026-12-19 (Phase 11 Visual Quality Audit, UI Refinements & Single-Service Render Config)
### Changed / Fixed
- **UI & Accessibility Refinements**:
  - `AppShell.tsx`: Escape key closes mobile drawer, added `aria-expanded`, added `2027` to year switcher.
  - `RealityCheckPage.tsx`: Fixed redundant re-fetch loop when changing selected insight dropdown.
  - `DataStudioPage.tsx`: Display all extraction errors and warnings per uploaded file.
  - `AskYourYearPage.tsx`: Added starter grounded prompt chips on empty threads.
  - `DashboardPage.tsx`: Added chart legend explaining `has_data`, `incomplete`, and empty slot = `no_data` (not zero).
  - `TimelinePage.tsx`: Added compact status summary count strip.
  - `InsightDetailPage.tsx`: Added deterministic confidence hairline bar.
  - `ReportsPage.tsx`: Added popup-blocker fallback signed download link (in-memory only).
  - `YearAheadPage.tsx`: Added direct link to export PDF report with the plan.
  - `LandingPage.tsx`: Replaced duplicate logged-out button with `"How it works"` `#methodology` anchor.
  - `SettingsPage.tsx`: Added `"Open Dashboard →"` shortcut after demo seed/reset.
- **Single-Service Render Architecture**:
  - `backend/app/core/config.py`: Added `resolved_frontend_dist_dir()` with safe repo-root `frontend/dist` auto-detection.
  - `backend/app/main.py`: Added exact `/api` 404 precedence guard and `Cache-Control: no-cache` on `index.html`; removed unused `Path` import.
  - `render.yaml`: Switched to repo-root build (`npm --prefix frontend ci && npm --prefix frontend run build && pip install --upgrade pip && pip install -r backend/requirements.txt`), `cd backend && alembic upgrade head && uvicorn ...`, and `FRONTEND_DIST_DIR=../frontend/dist`.

## [0.4.0] - 2026-12-19 (Phase 10 Complete React + TypeScript + Vite + Tailwind Frontend)
### Added
- Built modular React 19 + TypeScript + Vite 6 + Tailwind CSS v4 frontend under `frontend/` using the **Hybrid Editorial + Analytical** design system (warm ivory `#faf7f2`, charcoal `#1f1d1a`, muted terracotta `#b5533c`, deep navy `#1b365d`, stone `#ece6dc`, `Newsreader` serif + `Inter` sans + `JetBrains Mono`).
- Implemented typed API client (`frontend/src/api/client.ts`, `types.ts`) with `credentials: "include"`, strictly in-memory `X-CSRF-Token`, XHR upload progress, and `AuthContext`.
- Implemented all required pages & states: `LandingPage`, `LoginPage`, `RegisterPage`, `OnboardingPage`, `DashboardPage`, `DataStudioPage`, `AnalysisPage`, `TimelinePage`, `InsightsPage`, `InsightDetailPage`, `AskYourYearPage`, `RealityCheckPage`, `YearAheadPage`, `ReportsPage`, `SettingsPage`, `NotFoundPage`, `ErrorBoundary`, responsive `AppShell` + mobile drawer, and epistemic/confidence/status/synthetic badges.
- Verified clean production build (`tsc -b && vite build`), FastAPI same-origin SPA serving & traversal protection, and zero secrets/localStorage usage.
- Scoped `"typeRoots": ["./node_modules/@types"]` in `tsconfig.app.json` and `tsconfig.node.json` for deterministic builds.

## [0.3.0] - 2026-12-19 (Phase 9 Live Render Deployment & 13/13 E2E API Verification)
### Verified
- Live production backend deployed on Render Free plan at `https://yearlens-ai-api.onrender.com` (`status=ok`, `database=connected`, `supabase_storage_configured=true`, `gemini_configured=true`, `gemini_model=gemini-3.5-flash-lite`).
- Verified **13/13 live end-to-end API steps** (`PASS`) including registration, login + `HttpOnly`/`Secure`/`SameSite=lax` cookie & CSRF enforcement (`403`/`200`), profile, workspace, CSV upload + private Storage + extraction, deterministic analytics, live Gemini insights/Ask Your Year/Reality Check/Year Ahead, ReportLab PDF report generation & 300s signed URL download, logout revocation (`401`), and cross-user isolation (`404`).
- Safely deleted all disposable test resources, Storage files, and 2 temporary user accounts.

## [0.2.1] - 2026-12-19 (Phase 9 Render Pre-Deployment Audit)
### Verified
- Validated `render.yaml` YAML syntax and Free-tier Blueprint settings (`yearlens-ai-api`, `plan: free`, `rootDir: backend`, `PYTHON_VERSION=3.12.7`, no `preDeployCommand`, `startCommand` runs `alembic upgrade head && uvicorn ... --proxy-headers --forwarded-allow-ips='*'`).
- Verified production `Settings.validate_production_secrets()` passes with strong secret + required env vars, rejects weak secrets, enables `cookie_secure=True`, and loads `app.main:app` cleanly without local `.env`.
- Prepared exact Render dashboard setup instructions; awaiting owner-created public Render URL before live deployment verification.

## [0.2.0] - 2026-12-19 (Phase 4 Live PostgreSQL PASS + Phase 8 Backend Acceptance Audit)
### Verified
- **Supabase PostgreSQL 17.12 (`aws-1-eu-west-2.pooler.supabase.com:5432`)**: Connected via Session Pooler with client-side TLS (`pgconn.ssl_in_use=True`), confirmed empty `public` schema, executed `alembic upgrade head` -> `4baaccddef31 (head)`, verified 16/16 ORM tables and 17/17 key indexes, verified SQLAlchemy `CREATE`/`READ`/`UPDATE`/`DELETE` roundtrip and cleaned up temporary test records.
- **Regression Suite**: `backend\.venv\Scripts\pytest.exe -v` — **17 passed, 1 upstream warning, 0 failed** in `12.70s`.

### Fixed (Phase 8 Audit)
- `render.yaml`: Removed Render paid-only `preDeployCommand`; chained `alembic upgrade head &&` into `startCommand` for Free-tier compatibility; updated default `GEMINI_MODEL` to `gemini-3.5-flash-lite`.
- `backend/app/main.py`: Replaced `startswith` with `is_relative_to` in SPA static file handler to prevent sibling-prefix path traversal.
- `backend/app/api/routes/uploads.py` & `reports.py`: Added DB rollback and best-effort storage deletion if persistence fails after uploading objects.
- `backend/app/core/config.py` & `.env.example`: Updated default `GEMINI_MODEL` to `gemini-3.5-flash-lite`.

## [0.1.2] - 2026-12-19 (Live Integration Verification — Storage & Gemini PASS, DB Auth Blocked)
### Verified
- **Supabase Private Storage (`yearlens-private`)**: Live authentication (`sb_secret_*`), private flag (`public=False`, 10 MB limit), upload, list check, public access denial, short-lived signed URL generation & byte-exact download, deletion, and post-delete verification all **PASSED**.
- **Google Gemini API (`google-genai==1.14.0`)**: `gemini-2.5-flash-lite` returned `404 NOT_FOUND` (deprecated for new users); `gemini-3.5-flash-lite` passed real structured-output validation (`205` tokens).
- **Regression Suite**: 17 passed, 0 failed.

## [0.1.1] - 2026-12-19 (GitHub Backup & Supabase Connectivity Audit)
### Added / Completed
- Audited local repository, `.gitignore`, `.env.example`, and scanned all source/doc files for secrets (0 found).
- Initialized Git repository on `main`, linked remote `origin`, committed and pushed initial backend (`028fbcc`).
- Diagnosed IPv6-only direct DB host; adopted Supabase Session Pooler URI.

## [0.1.0] - 2026-12-19 (Phase 0 + Phase 1 Complete Backend)
### Added
- Full project foundation, 10 documentation files, 16-entity SQLAlchemy 2.x schema, Alembic migration `4baaccddef31_initial_schema.py`, Argon2id/session/CSRF auth, 7-format ingestion & normalisation, deterministic analytics, evidence/confidence engine, `google-genai` integration, Ask Your Year, Reality Check, Year Ahead, ReportLab PDF reports, synthetic demo dataset, evaluator bootstrap, and 17 pytest tests.
