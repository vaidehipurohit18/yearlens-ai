# YearLens AI — Resume Prompt

Use this prompt once the owner provides the live Render URL to complete Phase 9 verification:

> Resume work on YearLens AI in `c:\Users\Vaidehi\Documents\Vaidehi\YearLens-AI`.
> First read `docs/PROGRESS.md`, `docs/TEST_REPORT.md`, `docs/DECISIONS.md`, and `docs/SECURITY.md`.
> Current state:
> - Backend complete, hardened (Phase 8), all live providers verified (Supabase PostgreSQL 17.12, Supabase private Storage `yearlens-private`, Gemini `gemini-3.5-flash-lite`), and 17/17 pytest passing.
> - Phase 9 pre-deployment audit **PASSED** (`render.yaml` valid Free-tier Blueprint, no `preDeployCommand`, `generateValue: true` on `APP_SECRET_KEY`, `cookie_secure=True` in prod).
> - **Awaiting**: Owner creates the Render Free Web Service (`yearlens-ai-api`) from `https://github.com/vaidehipurohit18/yearlens-ai` (`main`) and supplies the public `https://*.onrender.com` URL.
> - Next: Verify live Render `/health`, `/docs`, `/openapi.json`, auth register/login/me/logout + CSRF, DB connectivity, Storage, and Gemini availability; record actual URL & results; push docs; then wait for approval before **Phase 10 (React + TypeScript + Vite + Tailwind frontend)**.
> - NEVER print, log, commit, or document secrets, DB URLs with passwords, API keys, service-role keys, session tokens, or signed URLs.
> - Do NOT enable billing or use paid services.
