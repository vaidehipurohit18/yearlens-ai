# YearLens AI — Resume Prompt

Use this prompt to proceed to **Phase 11 (Single-Service Render Deployment of Frontend + Backend)** and **Phase 12 (Live E2E Browser & Security Verification)**:

> Resume work on YearLens AI in `c:\Users\Vaidehi\Documents\Vaidehi\YearLens-AI`.
> First read `docs/PROGRESS.md`, `docs/TEST_REPORT.md`, `docs/API_CONTRACT.md`, `docs/SECURITY.md`, and `docs/DECISIONS.md`.
> Current state:
> - **Backend live on Render Free**: `https://yearlens-ai-api.onrender.com` (`13/13 PASS` live API, Supabase PostgreSQL 17.12, private Storage `yearlens-private`, Gemini `gemini-3.5-flash-lite`, `17/17` pytest).
> - **Phase 10 Frontend COMPLETE (NOT YET DEPLOYED)**: React 19 + TypeScript + Vite 6 + Tailwind CSS v4 under `frontend/` (Hybrid Editorial + Analytical theme, all 16 pages + ErrorBoundary/404, strictly in-memory CSRF, `credentials: "include"`, Recharts bound to live API data, 0 TS errors, clean `frontend/dist` build, SPA serving & traversal check verified via `TestClient`).
> - Next step (awaiting owner approval): update `render.yaml` to install Node/build `frontend/dist` during Render build (or commit-free build command), set `FRONTEND_DIST_DIR=../frontend/dist` on Render, deploy single-service, run Phase 12 E2E testing on the live Render URL, and run Phase 13 evaluator bootstrap (`evaluator@yearlens.app`).
> - NEVER print, log, commit, or document secrets, DB URLs with passwords, API keys, service-role keys, session tokens, or signed URLs.
> - Do NOT enable billing or use paid services.