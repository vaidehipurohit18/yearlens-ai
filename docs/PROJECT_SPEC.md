# YearLens AI — Project Specification

## 1. Purpose
YearLens AI is a Generative AI-powered Year-in-Review Analyst designed to help individuals understand their year from actual personal data: journals, calendars, expenses, activities, project logs, goals, and reflections.

Unlike generic journaling or summarization tools, YearLens AI separates **deterministic facts** computed in Python from **AI-generated interpretations** and anchors every significant finding to verifiable source records stored in PostgreSQL.

## 2. Epistemic Contract (Evidence Accuracy)
Every insight generated or surfaced by YearLens AI carries an explicit classification:
- `FACT`: Directly derived from deterministic Python analytics over stored, user-accessible records.
- `INTERPRETATION`: A grounded reading of one or more verified facts and cited evidence records.
- `HYPOTHESIS`: A plausible explanation or pattern requiring additional context or verification.
- `INSUFFICIENT_EVIDENCE`: Data is missing, incomplete, or ambiguous; the system explicitly declines to conclude.

Hard rules:
1. Never invent evidence IDs or cite non-existent records.
2. Never treat missing data as zero activity.
3. Never make unsupported psychological claims (emotions, motivation, burnout, energy) unless uploaded records explicitly support them.
4. User-provided context in Reality Check is recorded separately and never overwrites original source data or masquerades as independently verified source evidence.
5. Synthetic demonstration data is explicitly flagged and never represented as real user information.

## 3. Core Capabilities (Phase 1 Backend)
1. **Authentication & Workspaces**: Registration, login, logout, current user, Argon2id hashing, secure server-side HttpOnly sessions, CSRF protection, rate limiting, individual workspaces with team-ready `workspace_members`.
2. **File Ingestion & Extraction**: Upload up to 10 MB per file for `csv`, `xlsx`, `pdf` (selectable text only), `docx`, `txt`, `md`, `ics`. Private Supabase Storage persistence, MIME/signature/size validation, safe filenames, SHA-256 duplicate detection, structured error/partial-extraction reporting, secure deletion.
3. **Normalisation**: Unified internal record representation supporting `journal_entry`, `calendar_event`, `project_milestone`, `activity`, `expense`, `goal`, `habit`, `achievement`, `reflection`. Preserves source attribution, handles missing dates, mixed date formats, time zones, invalid numerics, inconsistent headers, empty rows, and malformed files.
4. **Deterministic Analytics Engine**: Reproducible Python-only calculation of monthly activity summaries, achievement counts, goal completion stats, milestone trends, activity frequency, expense summaries, month-over-month comparisons, data coverage, missing periods, repeatedly postponed goals, and notable changes/anomalies.
5. **Intelligence & Evidence Engine**: Structured insights with deterministic confidence scoring based on evidence coverage, sample size, source quality, and cross-source consistency. Every referenced evidence ID resolves to an accessible record in PostgreSQL.
6. **Gemini Integration**: Official `google-genai` SDK with Pydantic structured outputs, prompt-injection isolation, timeouts, bounded retries, rate-limit handling, token budgeting, usage tracking, caching, and honest failure reporting when unconfigured or quota-exhausted.
7. **Ask Your Year**: Grounded conversational analysis retrieving relevant records, metrics, and evidence before making genuine Gemini calls, storing history, supporting follow-ups, and returning cited responses.
8. **Reality Check**: Challenge an insight, supply context, trigger Gemini reassessment, and store original vs. revised interpretation and evidence delta without altering original source data.
9. **Year Ahead Planning**: Generate, retrieve, and update personalised next-year plans (priorities, monthly milestones, suggested habits, goals to continue/reconsider, risks, progress indicators) linked to actual insights.
10. **PDF Report Generation**: Generate actual PDF reports via ReportLab incorporating overview, metrics, achievements, patterns, insights, limitations, and next-year priorities, with optional exclusion of private sections. Stored in private Supabase Storage with short-lived signed download URLs.
11. **Demo & Evaluator Bootstrap**: Coherent multi-source synthetic dataset processed through the exact same extraction, normalisation, analytics, and evidence pipeline, idempotent seeding, expected-results JSON for numerical verification, and secure evaluator account bootstrap (no hardcoded password).

## 4. Out of Scope for Phase 0 + Phase 1
- React frontend, landing page, dashboard UI, CSS, charts, or forms.
- Scanned PDF OCR.
- Direct Google Calendar OAuth integration.
- Advanced multi-user team collaboration UX.
- Redis, Celery, microservices, Kubernetes, or paid infrastructure.
- Fabricated or canned AI outputs presented as live Gemini responses.
