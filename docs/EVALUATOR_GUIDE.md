# YearLens AI — Evaluator Guide

**Production URL:** https://yearlens-ai-api.onrender.com  
**Repository:** https://github.com/vaidehipurohit18/yearlens-ai  
**Evaluator Email:** `evaluator@yearlens.app`  
**Password:** Provided privately alongside the competition submission (never committed to source code or public docs).

> **Cold Start Note:** YearLens AI runs on a free-tier Render Web Service. If the service has been idle for ~15 minutes, the first request may take **30–60 seconds** to wake. Subsequent requests respond normally.

---

## 1. Signing In
1. Open **https://yearlens-ai-api.onrender.com**.
2. Click **Sign in** in the header.
3. Enter `evaluator@yearlens.app` and the privately supplied password.
4. *(Optional)* You may also register your own fresh account at `/register` — your data is strictly isolated from the evaluator account.

## 2. Workspaces Provided
After login, the sidebar **Workspace** selector provides two isolated workspaces:
1. **YearLens Synthetic Demo (2025)** *(labeled `SYNTHETIC DEMO`)* — preloaded with 4 synthetic sample files (`40` dated records, `0` undated records, `10/12` months covered, deliberate missing months `July` & `November`).
2. **Evaluator Personal Workspace** — blank workspace where you can upload your own test files (CSV, XLSX, selectable-text PDF, DOCX, TXT, MD, or ICS up to 10 MB).

Every user receives their own isolated demo workspace, so concurrent evaluators never overwrite each other's changes.

## 3. Recommended Walkthrough (3–5 Minutes)
1. **Dashboard (`/dashboard`)** — Select the **YearLens Synthetic Demo (2025)** workspace. Observe:
   - `40` dated records across `4` sources (`0` undated)
   - `10/12` months covered (`2` missing months clearly distinguished from `0`)
   - `3/6` goals completed (`3` postponed/deferred) and `4` recorded achievements
   - `USD 340.00` recorded expenses across `8` valid entries (`1` `N/A` receipt excluded, never coerced to `0`)
2. **Data Studio (`/data-studio`)** — Confirm all 4 synthetic files (`journal_2025.md`, `calendar_2025.ics`, `goals_and_milestones_2025.csv`, `expenses_2025.csv`) show status `completed`. Click **Inspect** on any file to verify row/section/event source attribution.
3. **Analysis (`/analysis`) & Monthly Timeline (`/timeline`)** — Review reproducible Python metrics, repeatedly postponed goal detection (`Complete Spanish A2 course`, `3x`), and July/November shown as `no_data` (dashed cards — not zero). Optionally click **Run with Gemini** for live synthesis.
4. **Insights & Evidence (`/insights`)** — Filter between `FACT`, `INTERPRETATION`, `HYPOTHESIS`, and `INSUFFICIENT_EVIDENCE`. Open any finding to inspect its **deterministic confidence breakdown**, **limitations**, and **verified supporting evidence excerpts**.
5. **Ask Your Year (`/ask`)** — Click a starter question chip (e.g., *"Which goals did I postpone repeatedly in 2025?"*) to send a live request to **Google Gemini (`gemini-3.5-flash-lite`)** and inspect its classification and verified record citation IDs.
6. **Reality Check (`/reality-check`)** — Challenge an insight with additional personal context (e.g., *"I paused Spanish intentionally to finish the launch"*). Notice original source records and original findings are preserved untouched, and user context is explicitly flagged as unverified context.
7. **Year Ahead (`/year-ahead`)** — Generate a grounded `2026` action plan referencing stored insights, edit its title/summary, and save.
8. **Annual Reports (`/reports`)** — Generate a downloadable PDF report (with `Exclude private insights and excerpts` option) stored in private Supabase Storage and delivered through a short-lived (300s) signed URL.
9. **Settings & Privacy (`/settings`)** — Inspect the security posture and use **Reset Demo Data** if you wish to restore the demo workspace back to the canonical 40-record dataset.

## 4. Known Limitations & Epistemic Boundaries
- **Synthetic demo labeling:** The preloaded 2025 workspace contains synthetic data created solely for evaluation — it never represents real personal records.
- **No OCR for scanned PDFs:** PDFs must contain selectable text; image-only/scanned PDFs are honestly rejected with an explanation.
- **Free-tier Gemini quota:** Live AI endpoints call the configured Google Gemini model (`gemini-3.5-flash-lite`). If free-tier quota is temporarily exhausted, the API returns an honest error (`429` / `503`) while deterministic analytics remain fully operational — no fabricated AI output is ever shown.
- **In-memory rate limiting:** Login rate limiting is single-instance (appropriate for a single Render Free Web Service).
- **Reset safety:** Clicking **Reset Demo Data** resets **only** the signed-in user's own demo workspace (`is_demo=True`). Personal workspaces and other accounts are never affected.
