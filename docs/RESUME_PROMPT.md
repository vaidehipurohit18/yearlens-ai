# YearLens AI — Resume Prompt

Use this prompt once the owner updates the Render service settings and confirms redeploy of `https://yearlens-ai-api.onrender.com`:

> Resume work on YearLens AI in `c:\Users\Vaidehi\Documents\Vaidehi\YearLens-AI`.
> First read `docs/PROGRESS.md`, `docs/TEST_REPORT.md`, `docs/API_CONTRACT.md`, and `docs/SECURITY.md`.
> Current state:
> - Backend + Frontend single-service Render config pushed to `origin/main`.
> - `npm --prefix frontend run build` **PASS** (0 errors), `pytest` **17 passed, 0 failed**, SPA auto-detect/relative/`/api`/traversal checks **PASS**.
> - Render service (`https://yearlens-ai-api.onrender.com`, Free plan) is awaiting owner settings update (clear Root Directory, update Build & Start commands, add `FRONTEND_DIST_DIR=../frontend/dist`) and redeploy.
> - Next: Run **Phase 11 Part E — Live Production Verification** across all 20 checks on `https://yearlens-ai-api.onrender.com`, clean up disposable test accounts, update docs, push to GitHub, then proceed to **Phase 13 (evaluator bootstrap `evaluator@yearlens.app`)**.
> - NEVER print, log, commit, or document secrets, DB URLs with passwords, API keys, service-role keys, session tokens, or signed URLs.
> - Do NOT enable billing or use paid services.