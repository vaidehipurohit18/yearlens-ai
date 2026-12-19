# YearLens AI — Competition Presentation Outline (11 Slides)

> **Design Note:** Match the product's **Hybrid Editorial + Analytical** visual identity — warm ivory background (`#FAF7F2`), charcoal text (`#1F1D1A`), muted terracotta accent (`#B5533C`), deep navy (`#1B365D`), `Newsreader` serif headlines, `Inter` body text.

---

### Slide 1 — Title Slide
- **Headline:** YearLens AI
- **Tagline:** *Read your year with the rigor of an annual report.*
- **Visual:** Clean screenshot of the deployed Landing Page (`/`).
- **Footer:** Live URL `https://yearlens-ai-api.onrender.com` · GitHub `vaidehipurohit18/yearlens-ai`

### Slide 2 — The Problem
- Personal data from a year is scattered across journals, calendars, CSV expenses, goals, and project logs.
- Generic AI summaries invent claims, treat missing months as zero activity, and offer no way to verify or challenge conclusions.
- **Takeaway:** Insight without evidence isn't reflection — it's guesswork.

### Slide 3 — The Solution: YearLens AI
- An evidence-grounded Year-in-Review Analyst combining **deterministic Python analytics**, **Google Gemini structured outputs**, and **verifiable citations**.
- Distinguishes four explicit epistemic states: **FACT**, **INTERPRETATION**, **HYPOTHESIS**, **INSUFFICIENT_EVIDENCE**.

### Slide 4 — How It Works (Architecture)
- Simple horizontal diagram:
  `Upload (7 Formats)` → `Validate & Private Storage` → `Normalise (source_ref)` → `Python Analytics` → `Gemini Structured Output` → `Evidence Verification` → `PDF Report / Planning`
- Single-service Render Free deployment serving React SPA + FastAPI API same-origin, backed by Supabase PostgreSQL 17.12 & private Storage.

### Slide 5 — Data Studio & Epistemic Rigor
- Supports CSV, XLSX, selectable-text PDF, DOCX, TXT, MD, and ICS (10 MB max, magic-byte validation, SHA-256 duplicate detection).
- Visual: Synthetic demo dataset (`4` files, `40` dated records, `0` undated, all `completed`).
- Deliberate missing periods (`July`, `November`) and `N/A` expense values stay `null` — never coerced to `0`.

### Slide 6 — Deterministic Analytics & Timeline
- Python computes counts, completion rates, postponed goals (`Complete Spanish A2 course`, `3x`), per-currency expense totals (`USD 340.00`), and coverage (`10/12` months) *before* calling Gemini.
- Even when AI quota is unavailable, deterministic facts stay 100% accessible.

### Slide 7 — Evidence-Linked Insights & Confidence Rules
- Every AI-cited record UUID is verified against the authenticated user's PostgreSQL records; fake/inaccessible IDs are stripped automatically.
- Confidence scores are computed **deterministically** (sample size `35%`, monthly coverage `25%`, source diversity `20%`, record quality `20%`) — never invented by the LLM.

### Slide 8 — Ask Your Year & Reality Check
- **Ask Your Year:** Multi-thread Q&A powered by live `gemini-3.5-flash-lite` returning grounded classifications and verified citation IDs.
- **Reality Check:** Challenge any interpretation with personal context stored separately as **unverified context** — original source records are never overwritten.

### Slide 9 — Year Ahead & Annual PDF Export
- **Year Ahead:** Realistic, editable next-year plans anchored in stored insights (priorities, monthly milestones, habits, risks, progress indicators).
- **PDF Reports:** Generated with ReportLab, private-section exclusion toggle, stored in private Supabase Storage, served via 300-second signed URLs.

### Slide 10 — Security, Privacy & Verification
- Argon2id passwords, opaque SHA-256 server-side sessions, `HttpOnly`/`Secure`/`SameSite=Lax` cookies, strictly in-memory `X-CSRF-Token`, cross-user `404` isolation, prompt-injection fencing.
- **Verified results:** `17/17` backend pytest passing · `18/18` demo benchmark metrics matching · `21/21` live Render production checks passing · `6/6` browser checks passing.

### Slide 11 — Limitations, Roadmap & Live Demo
- Transparent v1 boundaries: selectable-text PDFs only (no OCR), single-instance free-tier rate limiting, Render cold-start wake delay.
- Future scope: OAuth connectors, OCR/background workers, semantic retrieval, team workspaces.
- **Live URL:** `https://yearlens-ai-api.onrender.com` (evaluator credentials supplied privately).
