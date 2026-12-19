# YearLens AI

**Read your year with the rigor of an annual report — separating verified facts from AI interpretations.**

[![Live App](https://img.shields.io/badge/Live%20Demo-yearlens--ai--api.onrender.com-1B365D)](https://yearlens-ai-api.onrender.com)
[![GitHub](https://img.shields.io/badge/Repository-public-355E4B)](https://github.com/vaidehipurohit18/yearlens-ai)

**Production URL:** https://yearlens-ai-api.onrender.com  
**Repository:** https://github.com/vaidehipurohit18/yearlens-ai  
**Evaluator Guide:** [docs/EVALUATOR_GUIDE.md](docs/EVALUATOR_GUIDE.md) *(evaluator credentials are distributed privately, never committed)*

---

## 1. Problem Statement

Personal context across a year ends up fragmented across Markdown journals, calendar exports, expense CSVs, spreadsheets, and project logs. Passing raw dumps directly to a generic LLM introduces three chronic failures:

1. **Hallucinated claims** with no verifiable link back to original source records.
2. **Conflating missing data with zero activity** (treating unlogged months as inactivity or `N/A` receipts as `$0`).
3. **Unrefutable conclusions** with no distinction between objective facts, interpretations, and hypotheses.

**YearLens AI** solves this with a **deterministic-first, evidence-grounded** annual analyst: Python computes reproducible metrics in PostgreSQL *before* any Gemini API call, every cited record UUID is validated against the authenticated user's workspace, and every finding carries an explicit epistemic classification.

---

## 2. Key Features

- **Data Studio (7 Formats, ≤10 MB/file):** Upload `CSV`, `XLSX`, selectable-text `PDF`, `DOCX`, `TXT`, `Markdown`, and `ICS` calendar exports with MIME + magic-byte validation, SHA-256 duplicate detection, partial-extraction warnings, private storage, and a full record inspector preserving row/page/section/event attribution.
- **Deterministic Analytics Engine:** Computes monthly activity counts, data coverage (`10/12` months), missing periods, achievements, goal completion rates, repeatedly postponed goals, milestone trends, per-currency expense totals (never mixing currencies), month-over-month deltas, and statistical anomalies.
- **Epistemic Taxonomy & Verified Evidence:** Every finding is labeled `FACT`, `INTERPRETATION`, `HYPOTHESIS`, or `INSUFFICIENT_EVIDENCE` with a **deterministic confidence score** (sample size `35%` + monthly coverage `25%` + source diversity `20%` + record quality `20%`) — never invented by the LLM.
- **Ask Your Year:** Multi-thread conversational Q&A powered by **Google Gemini (`gemini-3.5-flash-lite`)** retrieving relevant records and analytics before generating grounded answers with verified record citations.
- **Reality Check:** Challenge any interpretation with additional context. User context is stored separately as **unverified context**, original source records are never overwritten, and Gemini produces a separate revised insight showing what changed vs. what remained unchanged.
- **Year Ahead Planning:** Generates realistic, editable next-year plans (priorities, monthly milestones, suggested habits, goals to continue/reconsider, risks, progress indicators) linked to stored insights.
- **Annual PDF Reports:** ReportLab PDF generation with optional private-section exclusion (`exclude_private`), stored in private Supabase Storage and delivered via short-lived (`300s`) signed URLs.
- **Isolated Synthetic Demo Mode:** One-click per-user demo workspace seeded from immutable canonical files (`40` dated records, `0` undated) with safe reset.

---

## 3. Screenshot (Live Deployed App)

![YearLens AI — Hybrid Editorial + Analytical UI (Live Production)](submission/screenshots/live_deployed_register_page.png)

*Additional visual walkthrough and pitch deck outline are available under [`submission/`](submission/).*

---

## 4. Architecture Overview

YearLens AI is a **single-service modular monolith** deployed on Render Free tier:

```text
[React 19 + TS + Vite + Tailwind SPA]
        │  Same-Origin HTTPS · HttpOnly Cookie + In-Memory X-CSRF-Token
        ▼
┌────────────────────────────────────────────────────────────────┐
│                  FastAPI Modular Monolith                      │
│  • Serves built SPA (frontend/dist) + /api/v1/* + /health      │
│  • 12 versioned route modules (40 OpenAPI paths / 54 ops)      │
│  • Extraction → Normalisation → Deterministic Analytics        │
│  • Evidence Resolution & Deterministic Confidence Scoring      │
│  • Google Gen AI SDK (Pydantic structured output + fencing)    │
│  • ReportLab PDF Builder · Demo Seeder                         │
└───────────┬───────────────────┬───────────────────┬────────────┘
            ▼                   ▼                   ▼
  Supabase PostgreSQL   Supabase Storage    Google Gemini API
  (17.12 · 16 tables    (Private bucket:    (gemini-3.5-flash-lite,
   Session Pooler TLS)   yearlens-private)   structured JSON)
```

---

## 5. Technology Stack

| Layer | Technologies |
|---|---|
| **Backend** | Python 3.12, FastAPI, Pydantic v2, SQLAlchemy 2.x, Alembic, `psycopg3` |
| **Frontend** | React 19, TypeScript 5.7, Vite 6, Tailwind CSS v4, React Router 7, Recharts, Lucide |
| **Database** | Supabase PostgreSQL 17.12 (TLS Session Pooler, `16` entities) |
| **Storage** | Supabase private Storage bucket (`yearlens-private`, REST via `httpx`) |
| **GenAI** | Google Gemini API via official `google-genai` SDK (`1.14.0`), model `gemini-3.5-flash-lite` |
| **Parsers & PDF** | stdlib `csv`, `openpyxl`, `pypdf` (selectable text), `python-docx`, `icalendar`, `python-dateutil`, `reportlab` |
| **Security** | `argon2-cffi` (Argon2id), opaque SHA-256 server-side sessions, double-check CSRF, sliding-window rate limiting |
| **Hosting** | Render Free Web Service (single-service via `render.yaml`) |

---

## 6. GenAI Integration vs. Deterministic Analytics

| Concern | Handled By | Guarantee |
|---|---|---|
| Counts, rates, coverage, missing months, expense totals, postponed goals | **Python analytics engine** | 100% reproducible; never treats missing data as zero; never mixes currencies |
| Confidence score & level | **Python rules** | Auditable formula (`0.0–1.0`); `HYPOTHESIS` capped at `0.65`; zero evidence capped at `0.20` |
| Pattern synthesis & blind spots | **Gemini (`gemini-3.5-flash-lite`)** | Pydantic structured output; untrusted records fenced in `<untrusted_source_data>` |
| **Ask Your Year** Q&A | **Retriever + Gemini** | Real model call citing verified UUIDs only; honest `INSUFFICIENT_EVIDENCE` when unsupported |
| **Reality Check** reassessment | **Gemini** | User context isolated in `<unverified_user_context>`; original records untouched |
| **Year Ahead** action plan | **Gemini** | Grounded in stored workspace insights; editable & persisted in PostgreSQL |

If Gemini is unconfigured or quota-exhausted, deterministic analytics continue to work and the API honestly reports AI unavailability (`429` / `503`) — **never fabricating AI output**.

---

## 7. Project Structure

```text
YearLens-AI/
├── backend/
│   ├── app/
│   │   ├── main.py              # FastAPI entrypoint, security headers, same-origin SPA serving
│   │   ├── core/                # config.py, security.py, exceptions.py, logging.py
│   │   ├── api/                 # dependencies.py + 12 /api/v1 route modules
│   │   ├── database/            # SQLAlchemy 2.x 16-entity models, session, repositories
│   │   └── services/            # storage, extraction, normalisation, analytics, evidence, ai, reports, demo
│   ├── alembic/                 # Schema migrations (head: 4baaccddef31)
│   ├── demo_data/               # Canonical immutable synthetic dataset (40 dated records)
│   ├── scripts/                 # bootstrap_evaluator.py
│   ├── tests/                   # 5 pytest modules (17 automated tests)
│   ├── pyproject.toml
│   └── requirements.txt
├── frontend/
│   ├── src/
│   │   ├── api/                 # Typed client (credentials: include, in-memory CSRF, XHR progress)
│   │   ├── context/             # AuthContext
│   │   ├── components/          # AppShell, ErrorBoundary, Badges, UI Primitives
│   │   └── pages/               # 16 pages covering full user journey + 404
│   ├── package.json
│   └── vite.config.ts           # Dev proxy to http://127.0.0.1:8000
├── sample_datasets/             # Judge-friendly copies of canonical demo files + README.md
├── submission/                  # Project report, 11-slide outline, pitch/demo script, screenshot
├── docs/                        # Spec, architecture, schema, API contract, security, audit & tracking
├── .env.example                 # Placeholder-only environment template
├── .gitignore
├── render.yaml                  # Single-service Render Free blueprint
└── README.md
```

---

## 8. Sample Datasets

See [`sample_datasets/README.md`](sample_datasets/README.md) for full details and upload instructions. The 4 canonical synthetic files (mirrored in `backend/demo_data/`) produce:
- **40 dated records** (`0` undated) across **4 sources** — all 4 files extract with status `completed`
- **10/12 months covered** (`July` and `November` deliberately missing)
- **18/18 exact matches** against `expected_results.json` (`USD 340.00` valid expenses, `1` `N/A` excluded, `Complete Spanish A2 course` postponed `3x`)

---

## 9. Local Setup & Running

### Prerequisites
- Python **3.12** (recommended for prebuilt wheels)
- Node.js **20+** & npm **10+**
- PostgreSQL database (Supabase PostgreSQL recommended) + private Storage bucket + Gemini API key (optional for running automated tests)

### 1. Clone & configure environment
```bash
git clone https://github.com/vaidehipurohit18/yearlens-ai.git
cd yearlens-ai
cp .env.example .env
# Edit .env with your own APP_SECRET_KEY, DATABASE_URL, SUPABASE_*, GEMINI_API_KEY
# Keep GEMINI_MODEL=gemini-3.5-flash-lite
```

*(Never commit `.env` or real credentials. `.env.example` contains placeholders only.)*

### 2. Backend setup & database migrations
```bash
cd backend
python3.12 -m venv .venv
# Windows: .\.venv\Scripts\Activate.ps1 | macOS/Linux: source .venv/bin/activate
pip install -r requirements.txt

# Apply Alembic migrations (creates all 16 tables + indexes)
alembic upgrade head

# Start API server
uvicorn app.main:app --reload --port 8000
```
Interactive OpenAPI docs: `http://127.0.0.1:8000/docs` · Health check: `http://127.0.0.1:8000/health`

### 3. Frontend setup
```bash
cd frontend
npm ci
npm run dev      # Dev server on http://localhost:5173 (proxies /api & /health to :8000)
# OR build production bundle served same-origin by FastAPI:
npm run build
```

### 4. Automated Testing
```bash
# Backend pytest suite (isolated SQLite + mocked Gemini & Storage)
cd backend
pytest -v

# Frontend strict TypeScript check & production build
cd frontend
npm run build
```

---

## 10. Security & Privacy Notes

- **Auth & Sessions:** Argon2id password hashing; opaque random session tokens stored as SHA-256 hashes only; `HttpOnly`, `SameSite=Lax`, production-`Secure` cookies.
- **CSRF:** Strictly in-memory `X-CSRF-Token` required on all authenticated state-changing requests (`POST`/`PUT`/`PATCH`/`DELETE`). Never stored in `localStorage` or `sessionStorage`.
- **Ownership & Isolation:** Every workspace-scoped query enforces `workspace_members` ownership from the server session; foreign probes return `404`.
- **Storage & Uploads:** Private Supabase Storage bucket (`public=False`); magic-byte signature & zip-bomb checks; 10 MB limit; SHA-256 duplicate guard; short-lived (`300s`) signed PDF download URLs.
- **AI Safety:** Untrusted document text fenced inside `<untrusted_source_data>`; user challenges isolated in `<unverified_user_context>`; fabricated/foreign record UUIDs stripped before persistence.
- **SPA Security:** Exact `/api` 404 precedence and `Path.is_relative_to()` traversal guard on static serving.

---

## 11. Known Limitations

- **Render Free cold starts:** Web service sleeps after ~15 minutes idle (~30–60s first wake).
- **No OCR for scanned PDFs:** Selectable-text PDFs only in v1; image-only PDFs return an honest error.
- **Single-instance rate limiter:** In-memory sliding window suited for single-instance Render Free tier.
- **Synchronous bounded extraction:** 10 MB / 10,000 rows per file cap.
- **PDF privacy toggle scope:** `exclude_private=True` excludes private insights/excerpts; workspace-level aggregate counts in `summary_payload` reflect the latest `AnalysisRun`.

---

## 12. Documentation Index

- [Project Specification](docs/PROJECT_SPEC.md) · [Architecture](docs/ARCHITECTURE.md) · [Database Schema](docs/DATABASE_SCHEMA.md) · [API Contract](docs/API_CONTRACT.md)
- [Security Design](docs/SECURITY.md) · [Architectural Decisions](docs/DECISIONS.md) · [Evaluator Guide](docs/EVALUATOR_GUIDE.md)
- [Progress](docs/PROGRESS.md) · [Test Report](docs/TEST_REPORT.md) · [Final Readiness Report](docs/FINAL_READINESS_REPORT.md) · [Changelog](docs/CHANGELOG.md)
- Submission package: [Project Report](submission/PROJECT_REPORT.md) · [Presentation Outline](submission/PRESENTATION_OUTLINE.md) · [Pitch & Demo Script](submission/PITCH_AND_DEMO_SCRIPT.md)
