# YearLens AI — Competition Submission Project Report

**Project Title:** YearLens AI  
**Tagline:** *Read your year with the rigor of an annual report — separating verified facts from AI interpretations.*  
**Production URL:** https://yearlens-ai-api.onrender.com  
**GitHub Repository:** https://github.com/vaidehipurohit18/yearlens-ai  

---

## 1. Problem Statement
Most personal productivity and journaling apps trap a year's worth of context across disconnected files—Markdown journals, calendar exports, expense CSVs, spreadsheets, and project logs. Generic LLM wrappers attempt to summarize those dumps directly, frequently introducing three failures:
1. **Hallucinated or ungrounded claims** with no verifiable link back to original records.
2. **Conflating missing data with zero activity** (treating unlogged months as inactivity or `N/A` receipts as `$0`).
3. **Overconfident psychological assumptions** presented as objective facts, with no mechanism to challenge an interpretation without overwriting original records.

## 2. Proposed Solution
**YearLens AI** is a Generative AI-powered **Year-in-Review Analyst** built on a strict **deterministic-first, evidence-grounded** pipeline. Python computes reproducible numerical facts in PostgreSQL **before** any model call; Google Gemini (`gemini-3.5-flash-lite`) interprets only scoped, retrieved evidence using strict Pydantic structured outputs; every cited record ID is verified against the authenticated user's workspace before storage or display.

## 3. Target Users
- **Individual professionals, students, and builders** who keep scattered personal records and want an honest, evidence-backed annual review and realistic next-year plan.
- **Self-directed learners & reflective journalers** who value privacy, explicit uncertainty, and traceability over motivational filler.

## 4. Core Features
1. **Multi-Format Data Studio** — Validates and extracts `CSV`, `XLSX`, selectable-text `PDF`, `DOCX`, `TXT`, `Markdown`, and `ICS` calendar exports (up to 10 MB/file), preserving row/page/section/event source attribution and flagging partial extractions or duplicates honestly.
2. **Deterministic Analytics Engine** — Computes monthly summaries, coverage ratios, missing periods, achievement counts, goal completion rates, repeatedly postponed goals, milestone progress, per-currency expense totals (never mixing currencies silently), month-over-month deltas, and statistical anomalies.
3. **Epistemic Taxonomy & Verified Evidence** — Every finding is classified as `FACT`, `INTERPRETATION`, `HYPOTHESIS`, or `INSUFFICIENT_EVIDENCE`, accompanied by a deterministic confidence score derived from sample size, monthly coverage, source diversity, and extraction quality.
4. **Ask Your Year** — Grounded multi-thread conversational Q&A retrieving relevant records and metrics before calling Gemini, returning verified citations, limitations, and suggested follow-ups.
5. **Reality Check** — Allows users to challenge an interpretation and supply additional context. User context is stored separately as **unverified context**, original source data is never altered, and Gemini generates a separate revised insight with an explicit evidence delta.
6. **Year Ahead Planning** — Produces structured next-year plans (priorities, monthly milestones, habits, goals to continue/reconsider, risks, progress indicators) linked to stored insights, editable and saved in PostgreSQL.
7. **Annual PDF Reports** — Builds downloadable ReportLab PDFs with optional exclusion of private insights, persisted in private Supabase Storage and accessed exclusively via short-lived (300s) signed URLs.
8. **Isolated Synthetic Demo Environment** — Curated 4-file / 40-dated-record dataset processed through the exact same ingestion, normalisation, analytics, and evidence pipeline, isolated per user with safe one-click reset.

## 5. Technical Architecture & Technology Stack
YearLens AI is a **single-service modular monolith** optimized for reliability and free-tier deployment:

- **Backend:** Python 3.12, FastAPI, Pydantic v2, SQLAlchemy 2.x, Alembic (`16` relational entities, portable `GUID` UUID primary keys).
- **Frontend:** React 19, TypeScript 5.7, Vite 6, Tailwind CSS v4, React Router 7, Recharts, Lucide icons (`Hybrid Editorial + Analytical` design system).
- **Database:** Supabase PostgreSQL 17.12 via TLS-encrypted Session Pooler (`psycopg3`).
- **Private Storage:** Supabase Storage private bucket (`yearlens-private`, 10 MB limit) via REST (`httpx`).
- **AI Provider:** Google Gemini API via official `google-genai` SDK (`1.14.0`), model `gemini-3.5-flash-lite`, Pydantic structured JSON outputs.
- **Document Processing & PDF Export:** stdlib `csv`, `openpyxl`, `pypdf`, `python-docx`, `icalendar`, `python-dateutil`, `reportlab`.
- **Security:** `argon2-cffi` (Argon2id), opaque SHA-256 server-side sessions, `HttpOnly`/`SameSite=Lax`/`Secure` cookies, strictly in-memory `X-CSRF-Token`, sliding-window rate limiting.
- **Deployment:** Single Render Free Web Service serving both the React SPA (`frontend/dist`) and FastAPI API (`/api/v1/*`, `/health`, `/docs`, `/openapi.json`) from the same origin.

## 6. Data Ingestion & Normalisation Workflow
```
UPLOAD → VALIDATE (extension, MIME, magic bytes, <=10 MB, safe filename, SHA-256 dup check)
       → STORE ORIGINAL (private Supabase Storage bucket)
       → EXTRACT (format-specific parser; untrusted input handling)
       → NORMALISE (unified record schema; nulls preserved; full source_ref attribution)
       → SAVE RECORDS (PostgreSQL transaction; rollback + storage cleanup on error)
       → MARK STATUS (completed | partial | failed + explicit warnings/errors)
```

## 7. Deterministic Analytics & Evidence-Grounding Design
```
NORMALISED DATA (PostgreSQL)
  → PYTHON ANALYTICS (reproducible MonthlyMetric + summary JSON)
  → RELEVANT RECORD RETRIEVAL (workspace- & year-scoped)
  → GEMINI REQUEST (untrusted records fenced in <untrusted_source_data>)
  → PYDANTIC STRUCTURED OUTPUT VALIDATION
  → EVIDENCE ID RESOLUTION (strips fabricated/foreign UUIDs; downgrades unsupported claims)
  → DETERMINISTIC CONFIDENCE SCORING (sample size 0.35 + coverage 0.25 + diversity 0.20 + quality 0.20)
  → PERSISTENCE (analysis_runs, insights, evidence)
```
Confidence scores are **never invented by the LLM**. `HYPOTHESIS` findings are capped at `0.65` (`medium`); `INSUFFICIENT_EVIDENCE` findings or findings with zero verified supporting records are capped at `0.20` (`insufficient`).

## 8. Reality Check Mechanism
User challenges are written to a separate `insight_feedback` table. During reassessment, user-supplied context is wrapped in `<unverified_user_context>` separately from `<untrusted_source_data>`. A new `Insight` row is created referencing `supersedes_insight_id`; original source records and original findings are never overwritten.

## 9. Privacy & Security Approach
- Zero plaintext passwords (Argon2id hashing) and zero replayable session tokens in DB (SHA-256 hashes only).
- Zero auth tokens or CSRF tokens in browser `localStorage` or `sessionStorage`.
- Every workspace-scoped query enforces server-verified `workspace_members` ownership (cross-user probes return `404`).
- Magic-byte file validation (`.pdf` `%PDF-`, `.xlsx`/`.docx` ZIP structure + decompression bomb check, null-byte rejection for text formats).
- Prompt-injection fencing strips delimiter breakout tags from untrusted document text.
- Private Storage bucket (`public=False`); PDF downloads use short-lived signed URLs issued only after ownership verification.
- Exact `/api` 404 precedence and `Path.is_relative_to()` path-traversal defense on SPA static serving.

## 10. Innovation & Differentiation
- **Epistemic honesty built into the schema and UI** — `FACT`, `INTERPRETATION`, `HYPOTHESIS`, and `INSUFFICIENT_EVIDENCE` are first-class database and interface primitives.
- **Reproducible analytics decoupled from AI availability** — if Gemini quota is exhausted or unavailable, deterministic metrics and facts remain fully functional with honest error reporting.
- **Refutable AI via Reality Check** — treats the user as an equal partner who can challenge interpretations with preserved auditability.
- **Editorial-analytical aesthetic** — feels like a thoughtful annual intelligence publication rather than a noisy generic dashboard.

## 11. Verification Summary (Actual Executed Results)
- **Automated Backend Suite (`pytest`):** `17 passed, 0 failed` (isolated SQLite + mocked external providers).
- **Frontend Production Build (`tsc -b && vite build`):** `0` errors, `0` warnings.
- **Synthetic Demo Audit (`expected_results.json`):** `18/18` metrics matched exactly (`40` dated records, `0` undated, all `4` files `completed`).
- **Live Single-Service Render Verification (Phase 11E):** `21/21` HTTP/API/SPA/Security checks **PASS** + `6/6` read-only browser UI/routing checks **PASS** (zero JS console errors, zero secret leaks).

## 12. Limitations & Future Scope
**Current Limitations:**
- Scanned/image-only PDF OCR is out of scope in v1 (selectable text only).
- Login rate limiter is in-memory (single-instance free Render service).
- Render Free Web Service sleeps after ~15 minutes idle (~30–60s cold start).
- Synchronous file processing bounded to 10 MB / 10,000 rows per file.
- `exclude_private=True` excludes private insights/excerpts in PDF reports, while top-level aggregate workspace counts come from the latest `AnalysisRun`.

**Future Scope:**
- Optional background job queue for large archives and scanned-PDF OCR.
- Direct OAuth calendar/notes connectors (Google Calendar, Notion) with explicit opt-in scopes.
- Distributed rate limiting and team collaboration workflows (schema already includes `workspace_members`).
- Semantic/embedding retrieval layered alongside deterministic keyword retrieval for very large multi-year archives.
