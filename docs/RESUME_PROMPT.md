# YearLens AI — Resume Prompt

Use this prompt to start **Phase 10 (Frontend Development — React + TypeScript + Vite + Tailwind CSS)**:

> Resume work on YearLens AI in `c:\Users\Vaidehi\Documents\Vaidehi\YearLens-AI`.
> First read `docs/PROGRESS.md`, `docs/TEST_REPORT.md`, `docs/API_CONTRACT.md`, `docs/SECURITY.md`, and `docs/DECISIONS.md`.
> Current state:
> - **BACKEND COMPLETE & LIVE IN PRODUCTION**: `https://yearlens-ai-api.onrender.com` (Render Free Web Service, branch `main`).
> - Supabase PostgreSQL 17.12 (`4baaccddef31 (head)`, 16/16 tables, 17/17 indexes), Supabase private Storage (`yearlens-private`, `public=False`, 10 MB limit), and Google Gemini (`gemini-3.5-flash-lite`) are ALL live-verified **PASS**.
> - Phase 9 live API verification: **13/13 PASS** (auth, `HttpOnly`/`Secure`/`SameSite=lax` cookies, CSRF `403`/`200`, uploads, deterministic analytics, real Gemini insights/Ask Your Year/Reality Check/Year Ahead, PDF report signed download, logout, cross-user `404` isolation). Disposable test data cleaned up.
> - Automated pytest suite: **17 passed, 0 failed**.
> - Next phase (awaiting owner approval): **Phase 10 — Build the Hybrid Editorial + Analytical React + TypeScript + Vite + Tailwind CSS frontend** (warm ivory background, charcoal typography, muted terracotta accent, deep navy analytical color, stone secondary surfaces; zero purple/blue gradients, neon, or fake buttons), designed to build into `frontend/dist` and be served same-origin by FastAPI (`FRONTEND_DIST_DIR`).
> - Remember: consume frozen `/api/v1/*` contract with `credentials: "include"` and in-memory `X-CSRF-Token` (never localStorage).
> - NEVER print, log, commit, or document secrets, DB URLs with passwords, API keys, service-role keys, session tokens, or signed URLs.
> - Do NOT enable billing or use paid services.