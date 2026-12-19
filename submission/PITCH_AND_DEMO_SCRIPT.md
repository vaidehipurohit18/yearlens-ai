# YearLens AI — Pitch, Demo Script & Short Submission Copy

## 1. Short Description (Submission Form Blurb — ~70 words)
YearLens AI is an evidence-grounded Year-in-Review Analyst that turns scattered journals, calendars, expenses, goals, and project logs into a structured annual report. Unlike generic AI summarizers, it computes deterministic metrics in Python before calling Google Gemini (`gemini-3.5-flash-lite`), verifies every cited record against PostgreSQL, distinguishes `FACT` from `INTERPRETATION`, `HYPOTHESIS`, and `INSUFFICIENT_EVIDENCE`, lets users challenge conclusions via Reality Check, and exports private PDF reports.

---

## 2. Concise 60–90 Second Pitch
> Every December, most of us try to summarize our year from scattered notes, calendars, spreadsheets, and faded memory. If you paste all of that into a generic chatbot, it happily invents patterns, treats missing months as failure, and offers motivational fluff with zero proof.
>
> **YearLens AI** approaches your year like an honest analyst. You upload journals, calendars, expenses, goals, and project logs in seven supported formats. First, a deterministic Python engine computes reproducible facts—separating missing data from zero activity and keeping currencies separate. Only then does Google Gemini synthesize insights using strict structured outputs. Every single citation is validated against your real database records; fabricated IDs are automatically dropped, and confidence scores are calculated by deterministic rules—never invented by the model.
>
> You can ask follow-up questions in **Ask Your Year**, challenge any conclusion in **Reality Check** without altering original records, build a realistic **Year Ahead** plan, and export a private PDF report via short-lived signed links.
>
> YearLens AI is live right now as a single-service FastAPI and React application backed by Supabase PostgreSQL, private Storage, and Gemini—built for accuracy, privacy, and epistemic honesty.

---

## 3. 3–5 Minute Live Product Demonstration Script

1. **0:00–0:30 — Landing Page (`/`)**
   - Open `https://yearlens-ai-api.onrender.com`.
   - Highlight the Hybrid Editorial + Analytical design and the **Epistemic Contract** (`FACT`, `INTERPRETATION`, `HYPOTHESIS`, `INSUFFICIENT_EVIDENCE`).
2. **0:30–1:15 — Evaluator Sign-in & Demo Dashboard (`/dashboard`)**
   - Sign in with `evaluator@yearlens.app` (private password).
   - Point out the explicit **Synthetic Demo** banner.
   - Show the **40 dated records** (`0` undated) across `4` sources, `10/12` months covered (`July` & `November` clearly marked `no_data`), `3/6` goals completed, `4` achievements, and `USD 340.00` expenses (`1` `N/A` entry excluded, not coerced to `0`).
3. **1:15–1:55 — Data Studio & Timeline (`/data-studio`, `/timeline`)**
   - Confirm all 4 synthetic files show status `completed`.
   - Click **Inspect** on `goals_and_milestones_2025.csv` to prove every record keeps its row/source attribution.
   - Open **Monthly Timeline** to contrast active months against dashed `no_data` cards.
4. **1:55–2:40 — Analysis, Insights & Evidence (`/analysis`, `/insights`)**
   - Show the repeatedly postponed goal (`Complete Spanish A2 course`, `3x`).
   - Open an insight to inspect the **deterministic confidence bar & rationale**, **limitations**, and **verified supporting evidence excerpts**.
5. **2:40–3:25 — Ask Your Year (Live Gemini) (`/ask`)**
   - Click the starter question chip: *"Which goals did I postpone repeatedly in 2025?"*
   - Point out the real `gemini-3.5-flash-lite` response, `FACT` badge, verified record citation IDs, and honest limitations.
6. **3:25–4:05 — Reality Check (`/reality-check`)**
   - Challenge an insight with context (*"I paused Spanish A2 intentionally to finish the launch"*).
   - Highlight the side-by-side **Original vs. Revised** comparison and note that original source records remain untouched and user context is flagged unverified.
7. **4:05–4:45 — Year Ahead & PDF Report (`/year-ahead`, `/reports`)**
   - Open or generate a `2026` plan referencing stored insights.
   - Generate an annual PDF report with **Exclude private insights** enabled and open the short-lived signed download URL.
8. **4:45–5:00 — Security & Close**
   - Briefly mention Argon2id passwords, HttpOnly/Secure/SameSite cookies, in-memory CSRF, private Storage, and verified live checks (`21/21` HTTP/API/security + `6/6` browser checks + `17/17` pytest).
