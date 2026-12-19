# YearLens AI — Architecture

## 1. Architectural Style
YearLens AI is a **modular monolith** built with Python and FastAPI, targeting Supabase PostgreSQL, Supabase private Storage, Google Gemini API, and Render Free Web Services.

```
[Future React/TS/Vite SPA]
        │  HTTPS / Same-Origin JSON + HttpOnly Cookie + CSRF Header
        ▼
┌────────────────────────────────────────────────────────────────┐
│                  FastAPI Modular Monolith                      │
│  ┌──────────────────────────────────────────────────────────┐  │
│  │ app/api/routes/*  (auth, users, workspaces, sources,     │  │
│  │   uploads, analytics, insights, conversations, feedback, │  │
│  │   plans, reports, demo)                                  │  │
│  └───────────────────────────┬──────────────────────────────┘  │
│                              ▼                                 │
│  ┌──────────────────────────────────────────────────────────┐  │
│  │ app/services/*                                           │  │
│  │  • storage/     (Supabase Storage REST + memory test)    │  │
│  │  • extraction/  (CSV, XLSX, PDF, DOCX, TXT, MD, ICS)     │  │
│  │  • normalisation/ (unified record schema & cleansing)    │  │
│  │  • analytics/   (deterministic Python metrics & anomalies)│ │
│  │  • evidence/    (resolution & deterministic confidence)  │  │
│  │  • ai/          (google-genai SDK, structured outputs,   │  │
│  │                  budgeting, retries, caching, injection) │  │
│  │  • reports/     (ReportLab PDF builder)                  │  │
│  │  • demo/        (idempotent synthetic seed & reset)      │  │
│  └───────────────────────────┬──────────────────────────────┘  │
│                              ▼                                 │
│  ┌──────────────────────────────────────────────────────────┐  │
│  │ app/database/  (SQLAlchemy 2.x models, session, repos)   │  │
│  └───────────────────────────┬──────────────────────────────┘  │
└──────────────────────────────┼─────────────────────────────────┘
         │                     │                     │
         ▼                     ▼                     ▼
  Supabase PostgreSQL   Supabase Storage       Google Gemini API
  (Metadata, Records,   (Private Original      (google-genai SDK,
   Metrics, Insights,    Uploads & PDFs,        structured JSON)
   Sessions, Audit)      Signed URLs)
```

## 2. Core Pipelines

### 2.1 File Ingestion Pipeline
```
UPLOAD → VALIDATE (ext, MIME, magic bytes, <=10MB, safe name, SHA-256 dup check)
       → STORE ORIGINAL (Supabase private bucket, private object key)
       → EXTRACT (format-specific parser, untrusted input handling)
       → NORMALISE (unified schema, date/numeric handling, source attribution)
       → SAVE RECORDS (PostgreSQL transaction)
       → MARK PROCESSING STATUS (completed | partial | failed + error details)
```
No persistent upload is written to Render's local filesystem.

### 2.2 Analysis & AI Pipeline
```
NORMALISED DATA (PostgreSQL)
  → PYTHON ANALYTICS (reproducible MonthlyMetric + summary JSON)
  → RELEVANT EVIDENCE RETRIEVAL (scoped to workspace & period)
  → GEMINI REQUEST (system instructions isolated from untrusted record text)
  → STRUCTURED RESPONSE VALIDATION (Pydantic schema)
  → EVIDENCE VALIDATION (verify all IDs exist & belong to workspace)
  → DETERMINISTIC CONFIDENCE SCORING (Python rules, never LLM-invented)
  → DATABASE PERSISTENCE (analysis_runs, insights, evidence)
```
If Gemini is unavailable or quota-exceeded, deterministic analytics (`FACT` metrics and computed summaries) succeed independently, and the API transparently reports AI unavailability.

### 2.3 Reality Check Pipeline
```
USER CHALLENGE + CONTEXT
  → VERIFY OWNERSHIP & ORIGINAL INSIGHT
  → STORE FEEDBACK RECORD (separate table; source data untouched)
  → RETRIEVE ORIGINAL INSIGHT + LINKED EVIDENCE + RELEVANT RECORDS
  → GEMINI REASSESSMENT (user context clearly marked as unverified context)
  → VALIDATE EVIDENCE IDS & RESPONSE SCHEMA
  → PERSIST REVISED INTERPRETATION & EVIDENCE DELTA
```

## 3. Resource Efficiency (Render Free Tier)
- Synchronous processing bounded by 10 MB upload cap and parser timeouts (no Redis/Celery).
- Lightweight pure-Python dependencies (no ML frameworks, pandas, torch, or headless browsers).
- SQLAlchemy connection pooling tuned conservatively (`pool_size=3`, `max_overflow=2`, `pool_pre_ping=True`).
- Analysis run caching keyed by workspace + year + dataset fingerprint (record count & latest timestamp/hash) to avoid redundant Gemini calls.
- Pagination on list endpoints.
- Startup performs lightweight configuration validation without blocking on external AI calls.

## 4. Same-Origin Frontend Readiness
When `FRONTEND_DIST_DIR` is configured (or `frontend/dist` exists in a future build), FastAPI serves built SPA assets under `/assets` and falls back non-API GET routes to `index.html`. API routes under `/api/v1/*`, `/health`, `/docs`, `/redoc`, and `/openapi.json` always take precedence.
