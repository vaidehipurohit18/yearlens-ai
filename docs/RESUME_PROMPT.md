# YearLens AI — Resume Prompt

Use this prompt after filling credentials into local `.env` to finish live Supabase + Gemini verification:

> Resume work on YearLens AI in `c:\Users\Vaidehi\Documents\Vaidehi\YearLens-AI`.
> First read `docs/PROGRESS.md`, `docs/TEST_REPORT.md`, `docs/DECISIONS.md`, and `docs/SECURITY.md`.
> Current state:
> - Backend (Phase 0 + Phase 1) is complete and pushed to private GitHub repo `https://github.com/vaidehipurohit18/yearlens-ai` on branch `main` (commit `028fbcc24b3393c0d83c5e9a521e5fb1bd750105` + docs update).
> - Local gitignored `.env` has been created with a freshly generated `APP_SECRET_KEY` and non-secret Supabase details (`zogorpctqczdqljlnjmb`, `yearlens-private`).
> - Note: `db.zogorpctqczdqljlnjmb.supabase.co` resolved to IPv6-only (`AAAA`) with TCP 5432 unreachable from this machine; use the Supabase **Session Pooler** URI (IPv4, port 5432, username `postgres.zogorpctqczdqljlnjmb`) in `.env`.
> - Local `.env` credentials are now populated — execute Phases 4 (live Supabase PostgreSQL migration + schema/index check + temporary CRUD + cleanup), 5 (live private `yearlens-private` Storage privacy check + upload + signed URL check + delete), 6 (live `google-genai` structured output check), and 7 (regression pytest + update docs + push to GitHub).
> - NEVER print, log, commit, or document passwords, API keys, service-role keys, DB URLs with credentials, session tokens, or signed URLs.
> - Do NOT build frontend, deploy to Render, or start a local web server.
