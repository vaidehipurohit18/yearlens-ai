# YearLens AI — Progress Tracker

**Current Phase**: GitHub Backup Complete / Live Supabase & Gemini Verification Paused Pending Local `.env` Credentials  
**Last Updated**: 2026-12-19

## Subphase Status
- [x] Phase 0: Project foundation (`.gitignore`, `.env.example`, `README.md`, `render.yaml`) and all 10 `docs/*.md` files
- [x] Phase 1: Complete FastAPI modular monolith backend (16 SQLAlchemy 2.x models, Alembic initial migration `4baaccddef31_initial_schema.py`, Argon2id/sessions/CSRF, 7-format ingestion & normalisation, deterministic analytics, evidence/confidence engine, official `google-genai` SDK integration, Ask Your Year, Reality Check, Year Ahead, ReportLab PDF reports, synthetic demo dataset + evaluator bootstrap, 17/17 pytest passed on isolated SQLite + mocks)
- [x] Audit & Secrets Scan: Zero tracked/staged secrets, `.env` and `.venv/` and `*.db` verified ignored by `.gitignore`, `.env.example` contains placeholders only
- [x] GitHub Backup: Initialized `main`, configured `origin` -> `https://github.com/vaidehipurohit18/yearlens-ai.git`, pushed commit `028fbcc24b3393c0d83c5e9a521e5fb1bd750105`
- [x] Local `.env` Scaffolded: Created gitignored `.env` with freshly generated `APP_SECRET_KEY` and non-secret Supabase metadata (`zogorpctqczdqljlnjmb`, `yearlens-private`)
- [ ] **BLOCKED (Owner Action)**: Fill `DATABASE_URL` (Session Pooler recommended — see network finding below), `SUPABASE_SERVICE_ROLE_KEY`, and optionally `GEMINI_API_KEY` inside local `.env`
- [ ] Phase 4: Live Supabase PostgreSQL connection, `alembic upgrade head`, schema/index verification, and temporary CRUD check
- [ ] Phase 5: Live Supabase private Storage (`yearlens-private`) privacy check, upload, signed URL verification, delete
- [ ] Phase 6: Live Google Gemini API structured-output verification
- [ ] Phase 7: Post-verification regression test run & final documentation push

## Key Network Finding (2026-12-19)
- `https://zogorpctqczdqljlnjmb.supabase.co:443` — **Reachable (TCP 443 = True)**
- `db.zogorpctqczdqljlnjmb.supabase.co` — Resolved to **IPv6 (`AAAA`) only** (`2a05:d01c:b72:2a02:ddd6:2e8a:7453:d3f9`); **TCP 5432 = False** from this machine's IPv4 network.
- Recommended fix: use Supabase's **Session Pooler** URI (IPv4-compatible, port `5432`, username `postgres.zogorpctqczdqljlnjmb`) from **Supabase Dashboard → Connect → Session pooler** inside local `.env`.

## Exact Next Steps
1. Owner edits local `.env` (never paste secrets in chat) to replace `<DATABASE_PASSWORD>` / use Session Pooler URI, `<SUPABASE_SERVICE_ROLE_KEY>`, and `<GEMINI_API_KEY>`.
2. Resume live verification: Phases 4 (PostgreSQL migrations & CRUD), 5 (private Storage), 6 (Gemini API), and 7 (regression tests + docs + GitHub push).
