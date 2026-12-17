# Ad Performance Aggregator — Design

## Intent
Submission for the Flinters Vietnam Software Engineer challenge (FV-SEC-001), due 2026-12-18 23:59.
The graded deliverable is a **CLI** that aggregates a ~1GB ad CSV and writes `top10_ctr.csv` and
`top10_cpa.csv`. On top of that the candidate wants to show full-stack ability: a FastAPI service,
a React UI and PostgreSQL run history, deployed at `ads.aionlinetes.com` on their own VPS.

## Goals
- Correct, exact results; streaming, low-memory, fast on 1GB.
- CLI exactly as the challenge says: `python aggregator.py --input ad_data.csv --output results/`.
- Web app that runs the *same* core code, shows top-10 tables + charts, keeps run history.
- Professional repo: clear README (setup, run, libraries, time, peak memory, decisions), tests, CI,
  Dockerfile/Compose, benchmark log, `PROMPTS.md` (raw prompts).

## Non-goals / anti-goals
- No loading the 1GB file into PostgreSQL (slower, adds nothing). DB stores run metadata/results only.
- No browser upload of 1GB. Large files are picked from a server-side data directory; small uploads allowed.
- The web layer must never weaken or fork the CLI logic (one core, two front doors).
- No auth/multi-tenant features.

## Constraints
- Python 3.12, FastAPI, SQLAlchemy 2 + Alembic, PostgreSQL 16; React + Vite + TypeScript.
- Core has zero third-party runtime dependencies (stdlib only).
- Money is never summed as float: integer micro-units parsed from the string.
- Expected output formats: `CTR` 4 decimals, `CPA` 2 decimals, `total_spend` 2 decimals.

## Approaches considered
A. Monorepo, shared core, self-hosted Docker Compose on VPS — **chosen by the user**.
B. Split free tiers (Vercel + Render) — cold starts, RAM limits for 1GB.
C. CLI + static page — does not show full-stack.

## Design
```
core (adagg/)  ── CLI  (python aggregator.py / python -m adagg)
      │
      └── API (FastAPI) ── PostgreSQL (runs: id, dataset, status, timings, results JSON, errors)
                │
          React SPA (Vite) ── served by Caddy, /api proxied, HTTPS on ads.aionlinetes.com
```
- **Core**: stream rows with `csv` in byte-range chunks; `--workers N` processes chunks in parallel
  (`multiprocessing`) and merges per-campaign totals. Malformed rows are skipped and counted
  (first few reported). Ranking uses exact fractions; ties broken by `campaign_id`.
  CTR undefined when impressions = 0 (excluded from CTR ranking); CPA `null` when conversions = 0
  (excluded from CPA ranking).
- **API**: `GET /api/health`, `GET /api/datasets`, `POST /api/runs` (dataset name or small upload),
  `GET /api/runs`, `GET /api/runs/{id}`, `GET /api/runs/{id}/{ctr|cpa}.csv`. Runs execute in a
  background worker process; status `queued|running|succeeded|failed`.
- **UI**: run form, live status, two top-10 tables with bar charts, run history, CSV download.
- **Deploy**: Compose services `db`, `api`, `web` (Caddy). CI on GitHub Actions: ruff, pytest, vitest, build.

## Left to the builder
File-level naming, styling, chunk size, chart library (Recharts).
