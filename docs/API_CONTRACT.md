# YearLens AI — API Contract (v1)

Base prefix: `/api/v1`  
Authentication: HttpOnly server-side session cookie (`yearlens_session`).  
CSRF Protection: All state-changing requests (`POST`, `PUT`, `PATCH`, `DELETE`) on authenticated routes require header `X-CSRF-Token` matching the current session's `csrf_token` (returned by `/auth/register`, `/auth/login`, and `/auth/me`).

## 1. Standard Error Format
```json
{
  "error": {
    "code": "RESOURCE_NOT_FOUND",
    "message": "The requested resource could not be found.",
    "details": null,
    "request_id": "uuid"
  }
}
```

## 2. System Endpoints
- `GET /health` — Lightweight readiness/liveness probe (app status, env, DB check, configured integrations booleans; never leaks secrets).
- `GET /docs` — FastAPI Swagger UI.
- `GET /openapi.json` — OpenAPI 3.1 contract.

## 3. Auth (`/api/v1/auth`)
- `POST /api/v1/auth/register` — Register user, auto-create personal workspace, start session cookie + return `csrf_token`. Rate-limited.
- `POST /api/v1/auth/login` — Authenticate with email/password, start session cookie + return `csrf_token`. Generic error on failure. Rate-limited.
- `POST /api/v1/auth/logout` — Revoke session & clear cookie. (CSRF protected)
- `GET /api/v1/auth/me` — Return authenticated user profile, default workspace summary, and active `csrf_token`.

## 4. Users (`/api/v1/users`)
- `GET /api/v1/users/me` — Current user details.
- `PATCH /api/v1/users/me` — Update mutable profile fields (`full_name`).

## 5. Workspaces (`/api/v1/workspaces`)
- `GET /api/v1/workspaces` — List workspaces owned by / shared with current user.
- `POST /api/v1/workspaces` — Create workspace.
- `GET /api/v1/workspaces/{workspace_id}` — Get workspace detail (membership required).
- `PATCH /api/v1/workspaces/{workspace_id}` — Update workspace metadata (owner/admin).
- `DELETE /api/v1/workspaces/{workspace_id}` — Delete non-demo workspace (owner only).

## 6. Sources & Extracted Records (`/api/v1/sources`)
- `GET /api/v1/sources?workspace_id=...` — List sources in workspace (paginated).
- `POST /api/v1/sources` — Create logical data source.
- `GET /api/v1/sources/{source_id}` — Get source details.
- `PATCH /api/v1/sources/{source_id}` — Update source metadata.
- `DELETE /api/v1/sources/{source_id}` — Delete source and cascade records/files.
- `GET /api/v1/sources/{source_id}/records?page=1&page_size=50&record_type=...&year=...` — Inspect normalised records with full attribution.

## 7. Uploads (`/api/v1/uploads`)
- `POST /api/v1/uploads` — Multipart upload (`workspace_id`, `source_id` optional, `file`, `is_private` optional). Validates ext/MIME/magic bytes/10MB, checks SHA-256 duplicates, stores original privately, extracts & normalises records.
- `GET /api/v1/uploads?workspace_id=...&page=1&page_size=20` — List uploads & processing statuses.
- `GET /api/v1/uploads/{file_id}` — Upload detail including `extraction_errors`, `extraction_warnings`, `record_count`, `skipped_count`.
- `GET /api/v1/uploads/{file_id}/records?page=1&page_size=50` — Extracted records from this file.
- `DELETE /api/v1/uploads/{file_id}` — Delete file from private storage and remove its DB metadata + extracted records.

## 8. Analytics (`/api/v1/analytics`)
- `POST /api/v1/analytics/run` — Trigger deterministic analytics (and optionally Gemini interpretation if `include_ai=true`, reusing cache unless `force_refresh=true`). Always returns deterministic facts even if Gemini is unavailable.
- `GET /api/v1/analytics/runs?workspace_id=...&year=...` — List analysis runs.
- `GET /api/v1/analytics/runs/{run_id}` — Full analysis run detail + monthly metrics.
- `GET /api/v1/analytics/summary?workspace_id=...&year=...` — Latest deterministic summary + coverage + missing periods + anomalies.
- `GET /api/v1/analytics/monthly?workspace_id=...&year=...` — Monthly metrics table distinguishing `has_data` vs `no_data` vs `incomplete`.

## 9. Insights (`/api/v1/insights`)
- `GET /api/v1/insights?workspace_id=...&year=...&classification=...&page=1&page_size=20` — List structured insights with resolved evidence count and confidence metadata.
- `GET /api/v1/insights/{insight_id}` — Full insight detail with resolved `evidence` items, linked source metadata, rationale, and limitations.
- `POST /api/v1/insights/generate` — Run full pipeline (analytics → evidence retrieval → Gemini → schema/evidence validation → deterministic confidence → persistence). Returns honest `503` / structured status if AI unavailable.

## 10. Conversations / Ask Your Year (`/api/v1/conversations`)
- `GET /api/v1/conversations?workspace_id=...` — List conversations.
- `POST /api/v1/conversations` — Create conversation (`workspace_id`, `target_year`, `title`).
- `GET /api/v1/conversations/{conversation_id}` — Conversation detail with ordered messages and resolved citations.
- `POST /api/v1/conversations/{conversation_id}/messages` — Send question, retrieve relevant records/analytics/evidence, call Gemini, persist & return grounded structured answer.
- `DELETE /api/v1/conversations/{conversation_id}` — Delete conversation and messages.

## 11. Feedback / Reality Check (`/api/v1/feedback`)
- `GET /api/v1/feedback?workspace_id=...&insight_id=...` — List challenge/reassessment records.
- `POST /api/v1/feedback/insights/{insight_id}/challenge` — Submit challenge + user context, optionally trigger immediate Gemini reassessment (`reassess=true`).
- `POST /api/v1/feedback/{feedback_id}/reassess` — Trigger or retry Gemini reassessment for a saved challenge.
- `GET /api/v1/feedback/{feedback_id}` — View original vs. revised interpretation and evidence delta.

## 12. Plans / Year Ahead (`/api/v1/plans`)
- `GET /api/v1/plans?workspace_id=...` — List action plans.
- `POST /api/v1/plans/generate` — Generate Year Ahead plan grounded in stored insights via Gemini and persist.
- `GET /api/v1/plans/{plan_id}` — Get plan detail.
- `PATCH /api/v1/plans/{plan_id}` — Update plan fields manually.
- `DELETE /api/v1/plans/{plan_id}` — Delete plan.

## 13. Reports (`/api/v1/reports`)
- `GET /api/v1/reports?workspace_id=...` — List generated reports.
- `POST /api/v1/reports/generate` — Build PDF via ReportLab (`workspace_id`, `target_year`, `exclude_private`, optional `action_plan_id`), upload to private Supabase Storage, persist metadata.
- `GET /api/v1/reports/{report_id}` — Get report metadata.
- `GET /api/v1/reports/{report_id}/download` — Generate short-lived signed download URL (default 300s) after strict ownership verification.
- `DELETE /api/v1/reports/{report_id}` — Delete report metadata and stored PDF.

## 14. Demo (`/api/v1/demo`)
- `GET /api/v1/demo/status` — Status of current user's demo workspace (counts, synthetic flag, expected results availability).
- `POST /api/v1/demo/seed` — Idempotently clone/seed the synthetic sample dataset into the authenticated user's isolated demo workspace (never mutates shared canonical demo data).
- `POST /api/v1/demo/reset` — Safely reset only the authenticated user's own demo workspace back to the canonical synthetic dataset.
- `GET /api/v1/demo/expected-results` — Returns documented expected deterministic analytics outcomes for the synthetic dataset.
