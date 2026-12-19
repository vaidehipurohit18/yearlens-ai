# YearLens AI — Architectural Decision Log

## ADR-001: Modular Monolith over Microservices
- **Date**: 2026-12-19
- **Status**: Accepted
- **Decision**: Build a single FastAPI modular monolith with clear package separation (`core`, `api`, `database`, `services`).
- **Rationale**: Free Render Web Service deployment, simpler debugging, zero inter-service latency, atomic DB transactions, no need for Redis/Celery/Kubernetes.

## ADR-002: Python 3.12 Runtime Target
- **Date**: 2026-12-19
- **Status**: Accepted
- **Decision**: Use Python 3.12 (`backend/.venv` locally and `PYTHON_VERSION=3.12.7` on Render).
- **Rationale**: Workspace host has Python 3.14 (MSYS2) first on PATH, while Python 3.12 has full prebuilt binary wheel support for `psycopg`, `argon2-cffi`, `cryptography`, `reportlab`, and `openpyxl`.

## ADR-003: Server-Side Opaque Sessions + Argon2id + Double-Check CSRF
- **Date**: 2026-12-19
- **Status**: Accepted
- **Decision**: Store only SHA-256 hashes of opaque session tokens in PostgreSQL; issue `HttpOnly`, `SameSite=Lax`, prod-`Secure` cookies; require `X-CSRF-Token` on state-changing authenticated endpoints.
- **Rationale**: Avoids JWT revocation gaps and localStorage XSS exposure. A DB snapshot cannot be replayed directly as cookies.

## ADR-004: Portable SQLAlchemy 2.x Types (`GUID` + `JSON`)
- **Date**: 2026-12-19
- **Status**: Accepted
- **Decision**: Use a custom `TypeDecorator` `GUID` storing native PostgreSQL `UUID` in production and `CHAR(36)` in SQLite tests, and standard SQLAlchemy `JSON` (mapped cleanly on PostgreSQL/SQLite).
- **Rationale**: Keeps PostgreSQL as the production target while allowing fast, isolated automated pytest suites without requiring a running Postgres server.

## ADR-005: Official `google-genai` SDK with Strict Pydantic Structured Output
- **Date**: 2026-12-19
- **Status**: Accepted
- **Decision**: Use `google-genai` (`from google import genai`, `from google.genai import types`) with `response_mime_type="application/json"` and `response_schema=<PydanticModel>`. Model name is always driven by `GEMINI_MODEL`.
- **Rationale**: Current officially supported SDK; avoids legacy `google-generativeai`; enforces typed schemas and validates every cited evidence ID against PostgreSQL before persisting.

## ADR-006: Lightweight Pure-Python Parsers & PDF Generator
- **Date**: 2026-12-19
- **Status**: Accepted
- **Decision**:
  - CSV: Python stdlib `csv`
  - XLSX: `openpyxl` (read-only mode)
  - PDF extraction: `pypdf` (selectable text only; OCR explicitly out of scope)
  - DOCX: `python-docx`
  - TXT / Markdown: stdlib UTF-8 decoding with fallback
  - ICS: `icalendar`
  - PDF report generation: `reportlab`
- **Rationale**: Small footprint suitable for Render Free Tier; no heavy system libraries (like WeasyPrint/Pango/Cairo or pandas/numpy/tesseract).

## ADR-007: Supabase Storage via Direct REST (`httpx`)
- **Date**: 2026-12-19
- **Status**: Accepted
- **Decision**: Implement a clean `StorageBackend` protocol with `SupabaseStorageBackend` using `httpx` against Supabase Storage REST APIs (upload, delete, create signed URL) and `InMemoryStorageBackend` for unit/integration tests.
- **Rationale**: Avoids heavy transitive SDK dependencies while supporting private buckets, explicit timeouts, and clean test isolation.

## ADR-008: Deterministic Confidence Scoring (Never LLM-Invented)
- **Date**: 2026-12-19
- **Status**: Accepted
- **Decision**: Compute confidence scores (`0.0–1.0`) and levels (`high`/`medium`/`low`/`insufficient`) in Python from sample size, evidence coverage, distinct source diversity, and cross-record date span/consistency.
- **Rationale**: Keeps epistemic rigor auditable and reproducible; prevents LLM overconfidence.

## ADR-009: Demo Account Multi-Evaluator Isolation
- **Date**: 2026-12-19
- **Status**: Accepted
- **Decision**: Each user (including evaluators) can seed/reset **their own** isolated demo workspace (`is_demo=True`, `is_synthetic=True`) cloned from canonical files under `backend/demo_data/`. The canonical dataset on disk is immutable. For simultaneous evaluators, the bootstrap script can provision the primary evaluator account plus support separate evaluator workspaces without destructive cross-session mutation.
- **Rationale**: Prevents simultaneous evaluators from overwriting each other's uploads, Reality Check edits, or conversations.

## ADR-010: Synchronous Bounded File Processing
- **Date**: 2026-12-19
- **Status**: Accepted
- **Decision**: Process uploads synchronously within the request with a 10 MB size cap and safe parser bounds.
- **Rationale**: No Celery/Redis required on free Render tier; immediate error/status feedback in API responses.
