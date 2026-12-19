# YearLens AI — Resume Prompt

Use this prompt after updating `DATABASE_URL` password and `GEMINI_MODEL` in local `.env`:

> Resume work on YearLens AI in `c:\Users\Vaidehi\Documents\Vaidehi\YearLens-AI`.
> First read `docs/PROGRESS.md`, `docs/TEST_REPORT.md`, `docs/DECISIONS.md`, and `docs/SECURITY.md`.
> Current state:
> - Backend (Phase 0 + Phase 1) is complete and pushed to `https://github.com/vaidehipurohit18/yearlens-ai` on branch `main`.
> - Local project-root `.env` is gitignored and untracked; backend reads it automatically.
> - **VERIFIED PASS**:
>   - Live Supabase private Storage (`yearlens-private`, `public=False`, 10 MB limit): auth, upload, list verify, public denial, signed URL download, delete, confirm deleted.
>   - Live Gemini API via `google-genai==1.14.0` using `gemini-3.5-flash-lite` (note: `gemini-2.5-flash-lite` returned `404 NOT_FOUND` for new users).
>   - Automated pytest suite: `17 passed, 1 upstream warning, 0 failed` (isolated SQLite + mocked providers).
> - **STILL BLOCKED**:
>   - Live Supabase PostgreSQL (`aws-1-eu-west-2.pooler.supabase.com:5432`, user `postgres.zogorpctqczdqljlnjmb`, `sslmode=require`) failed with `FATAL: password authentication failed for user "postgres"`.
>   - Owner must verify/reset database password in Supabase Dashboard and update `DATABASE_URL` (and change `GEMINI_MODEL=gemini-3.5-flash-lite`) in local `.env`.
> - Once updated, run ONLY Phase 4 live PostgreSQL verification (connection + SSL, existing schema check, `alembic upgrade head`, 16-table/index verification, temp CRUD + cleanup), update docs, commit, and push to `origin/main`.
> - NEVER print, log, commit, or document secrets, DB URLs with passwords, API keys, service-role keys, session tokens, or signed URLs.
> - Do NOT build frontend, deploy to Render, or start a local web server yet.
