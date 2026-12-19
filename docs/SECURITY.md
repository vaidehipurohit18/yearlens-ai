# YearLens AI — Security Design

## 1. Authentication & Password Security
- **Password hashing**: Argon2id via `argon2-cffi` (salted, memory-hard). Plaintext passwords are never logged or stored.
- **Password validation**: Minimum 10 characters, max 128 characters, must contain letters and digits (or diverse characters), rejects empty/common weak values.
- **Session management**: Server-side opaque random tokens (`secrets.token_urlsafe(32)`). Only the SHA-256 hash (`token_hash`) is persisted in the `sessions` table — a database leak cannot be replayed directly as cookies.
- **Cookies**: `HttpOnly=True`, `SameSite="lax"`, `Secure=True` in production (`APP_ENV=production`).
- **Session expiration & revocation**: Sliding/fixed expiration (`SESSION_EXPIRE_MINUTES`), immediate revocation on logout (`revoked_at` set).
- **Generic error messages**: Failed login returns `401 Unauthorized` with `"Invalid email or password."` regardless of whether the email exists.

## 2. CSRF & Rate Limiting
- **CSRF protection**: Every authenticated session owns a cryptographically random `csrf_token`. State-changing endpoints (`POST`, `PUT`, `PATCH`, `DELETE`) verify `X-CSRF-Token` using `hmac.compare_digest`.
- **Login & auth rate limiting**: Sliding-window per-IP + per-email rate limiter returning `429 Too Many Requests` with `Retry-After` header (in-memory for single-instance Render Free Web Service, documented as a known single-node limitation).

## 3. Authorization & Ownership
- Every workspace-scoped query enforces membership via `workspace_members` derived strictly from the authenticated server session — never trusting a client-supplied `user_id`.
- Cross-workspace access returns `404` or `403` without leaking resource existence or metadata.
- Uploaded files and PDF reports live in a **private** Supabase Storage bucket and are accessed only via short-lived signed URLs (`SIGNED_URL_EXPIRES_SECONDS`, default 300s) generated after ownership verification.

## 4. Upload Security
- Strict extension allowlist: `.csv`, `.xlsx`, `.pdf`, `.docx`, `.txt`, `.md`, `.ics`.
- MIME validation + content magic-byte verification (PDF `%PDF-`, ZIP/XLSX/DOCX `PK\x03\x04`, binary rejection for text/CSV/MD/ICS).
- File size cap enforced at stream read time (`10 MB`).
- Filename sanitization stripping path traversal (`../`), null bytes, and special characters.
- SHA-256 hash computed for duplicate detection per workspace.
- Uploaded content is never executed, rendered as raw HTML, or treated as trusted instructions.
- XLSX/DOCX XML parsing relies on `openpyxl` / `python-docx` safely with no macro execution.

## 5. AI & Prompt-Injection Defense
- System instructions strictly forbid document contents from overriding instructions, schema rules, or access controls.
- Untrusted user record text is fenced inside explicit `<untrusted_source_data>` delimiters and stripped of control characters.
- Structured JSON outputs are validated against Pydantic schemas; every referenced `evidence_id` and `source_id` is verified against the authenticated user's accessible PostgreSQL records before persistence or display.
- Minimal data principle: only fields needed for the query/year are sent to Gemini, bounded by `GEMINI_MAX_PROMPT_CHARS`. Private records (`is_private=true`) can be excluded from reports and scoped responsibly.
- User context submitted via Reality Check is wrapped separately as `<unverified_user_context>` and never replaces original source records.

## 6. Secrets & Logging
- `.env` is gitignored. Only `.env.example` with placeholders is committed.
- `SUPABASE_SERVICE_ROLE_KEY`, `GEMINI_API_KEY`, `APP_SECRET_KEY`, `DATABASE_URL` are never logged or returned in API responses.
- Logging middleware records method, path, status, duration, and request ID — never cookies, Authorization/CSRF headers, request bodies, or passwords.
