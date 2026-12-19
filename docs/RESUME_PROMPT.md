# YearLens AI — Resume Prompt

Use this prompt after owner approval to run **Phase 13 (Final Evaluator Readiness & Submission Package)**:

> Resume work on YearLens AI in `c:\Users\Vaidehi\Documents\Vaidehi\YearLens-AI`.
> First read `docs/PROGRESS.md`, `docs/TEST_REPORT.md`, `docs/API_CONTRACT.md`, and `docs/SECURITY.md`.
> Current state:
> - **FULL-STACK SINGLE-SERVICE APP LIVE & VERIFIED** on Render Free plan: `https://yearlens-ai-api.onrender.com` (deployed commit `d0eac57388a3efe3bafded70c0dc7ecf02ab9b45`).
> - Phase 11 Part E live production verification: **21/21 HTTP/API/Security PASS** + **6/6 read-only browser UI/routing PASS** (zero JS console errors, zero secret leaks, disposable test data cleaned up).
> - Automated backend tests: `17/17 PASS`. Frontend build: `0` TS errors.
> - Next checkpoint (awaiting owner approval): **Phase 13 — Final Evaluator Readiness** (run `scripts/bootstrap_evaluator.py` for `evaluator@yearlens.app` with generated strong random password handed securely to owner only, verify demo workspace & evaluator flow, finalize submission README/docs).
> - Minor non-blocking polish items: `<button>` inside `<a>` in `NotFoundPage.tsx`; manual mobile check (`390x844`).
> - NEVER print, log, commit, or document secrets, DB URLs with passwords, API keys, service-role keys, session tokens, or signed URLs.
> - Do NOT enable billing or use paid services.