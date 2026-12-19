# YearLens AI — Sample Datasets

This folder provides easy, judge-accessible copies of YearLens AI's **canonical synthetic 2025 demonstration dataset** (exact mirrors of the immutable template files in [`backend/demo_data/`](../backend/demo_data/)).

> **Important:** Every record in these files is **100% synthetic demonstration data**. No real personal information, financial records, or PII are included.

## Included Files

| File | Format | Source Type | Records | Status | Highlights |
|---|---|---|---:|---|---|
| `journal_2025.md` | Markdown (`.md`) | `journal` | 10 dated | `completed` | Monthly reflections referencing portfolio progress, Spanish A2 deferrals, and intentional July/November gaps |
| `calendar_2025.ics` | iCalendar (`.ics`) | `calendar` | 6 dated | `completed` | Kickoff, architecture review, 5K community run, peer demo, study group, year-end retro |
| `goals_and_milestones_2025.csv` | CSV (`.csv`) | `goals` | 15 dated | `completed` | 6 goals (`3` completed, `3` postponed — `"Complete Spanish A2 course"` deferred `3x`), 4 milestones (`3` completed), 4 achievements, 1 activity |
| `expenses_2025.csv` | CSV (`.csv`) | `expenses` | 9 dated | `completed` | 8 valid USD entries (`$340.00` total) + 1 deliberate `N/A` entry left `null` (never coerced to `0`) |
| `expected_results.json` | JSON | reference | — | — | Benchmark expected outputs for deterministic analytics verification (`18/18` assertions) |

## Expected Deterministic Analytics (`2025`)

- **Total dated records:** `40` (`0` undated) across **`4` distinct sources**
- **Monthly coverage:** `10 / 12` months (`missing_months: [7, 11]` — July & November explicitly treated as `no_data`, never inactivity)
- **Achievements:** `4`
- **Goals:** `6` total (`3` completed, `3` postponed, `50%` completion rate; `"Complete Spanish A2 course"` postponed `3x` in Jan, Mar, Jun)
- **Project milestones:** `4` total (`3` completed, `75%` completion rate)
- **Expenses:** `9` records (`8` valid amounts totaling **`USD 340.00`**, `1` missing `N/A` excluded)

## How to Test Uploading Manually

1. Sign in at **https://yearlens-ai-api.onrender.com** (or register a fresh account).
2. Switch to a **blank personal workspace** (e.g., **Evaluator Personal Workspace** — do not re-upload into the already-seeded demo workspace, which intentionally blocks duplicate files with HTTP `409`).
3. Open **Data Studio** (`/data-studio`).
4. Upload each of the four source files with the matching **Source Type** (`journal`, `calendar`, `goals`, `expenses`).
5. Confirm all 4 uploads display status `completed` and verify the exact counts above on **Dashboard** (`/dashboard`) and **Analysis** (`/analysis`).

*Note: YearLens AI also includes a one-click **Seed Demo Workspace** button on Onboarding and Settings that ingests the canonical files in `backend/demo_data/` through the exact same validation, extraction, normalisation, and analytics pipeline.*
