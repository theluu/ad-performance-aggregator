# Ad Performance Aggregator Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Ship the Flinters CLI challenge plus a FastAPI + React + PostgreSQL app deployed at ads.aionlinetes.com.

**Architecture:** One stdlib-only core package `adagg` (streaming, parallel byte-range chunks) used by both the CLI and the FastAPI service. API persists runs in PostgreSQL; React SPA consumes the API; Docker Compose + Caddy deploy.

**Tech Stack:** Python 3.12, pytest, ruff, FastAPI, SQLAlchemy 2, Alembic, psycopg, React 18, Vite, TypeScript, Vitest, Recharts, Docker Compose, Caddy, GitHub Actions.

**Spec:** `docs/superpowers/specs/2026-12-17-ad-aggregator-design.md`

## Global Constraints
- Core: stdlib only; Python >= 3.12.
- Output columns exactly: `campaign_id,total_impressions,total_clicks,total_spend,total_conversions,CTR,CPA`.
- `CTR` printed 4 decimals, `CPA` 2 decimals, `total_spend` 2 decimals; CPA empty when conversions = 0.
- `top10_cpa.csv` excludes campaigns with 0 conversions.
- Spend never summed as float (integer micro-units, 1e-6 USD).
- CLI: `python aggregator.py --input ad_data.csv --output results/` works from repo root.
- No dead code, no commented-out blocks.
- Dataset `data/ad_data.csv` is gitignored; `results/top10_*.csv` are committed.

## Review Focus
- Header-only / empty file → both CSVs written with header only, exit 0.
- Malformed rows (wrong column count, non-numeric, negative, bad date) → skipped, counted, never crash.
- Impressions = 0 campaign → excluded from CTR ranking, no ZeroDivisionError.
- Ties in CTR/CPA → deterministic order by `campaign_id`.
- Missing input file / unwritable output dir → clear error message, exit code 2.
- Final line without trailing newline and CRLF line endings parse correctly; chunk boundaries never split or duplicate a row.
- Spend like `1e3`, `45.5`, `45.555` → handled (see Task 1).

---

### Task 1: Core parsing and aggregation

**Files:**
- Create: `pyproject.toml`, `adagg/__init__.py`, `adagg/models.py`, `adagg/aggregate.py`, `tests/test_aggregate.py`

**Interfaces:**
- Produces:
  - `models.CampaignTotals` dataclass: `impressions:int, clicks:int, spend_micros:int, conversions:int` with `merge(other)` and properties `ctr: Fraction | None`, `cpa: Fraction | None` (spend in USD as Fraction).
  - `aggregate.parse_row(fields: list[str]) -> tuple[str, int, int, int, int]` (campaign_id, impressions, clicks, spend_micros, conversions); raises `ValueError` on malformed.
  - `aggregate.aggregate_lines(lines: Iterable[str]) -> AggregationResult` where `AggregationResult(totals: dict[str, CampaignTotals], rows_ok: int, rows_bad: int, bad_samples: list[str])` (max 5 samples).

- [ ] **Step 1: Write failing tests** in `tests/test_aggregate.py`: `test_sums_per_campaign` (the README 5-row example → CMP001 impressions 26000, clicks 640, spend_micros 93_700_000, conversions 27), `test_spend_not_float_drift` (10 000 rows of `0.10` → exactly 1_000_000_000 micros), `test_malformed_rows_counted` (short row, `abc` impressions, negative clicks, clicks > impressions allowed? → no: clicks > impressions is accepted, only negatives and non-numeric rejected; bad date `2025-13-40` rejected), `test_header_is_skipped`, `test_ctr_none_when_zero_impressions`, `test_cpa_none_when_zero_conversions`, `test_spend_formats` (`"45.5"`, `"45.555"`, `"7"` parse to exact micros; `"1e3"` rejected as malformed).
- [ ] **Step 2: Run** `pytest tests/test_aggregate.py -v` → FAIL (module missing).
- [ ] **Step 3: Implement** the interfaces above. Parse spend with `str.partition('.')` into integer + fraction padded/validated to ≤6 digits (more than 6 fractional digits → malformed). Use `csv.reader` over lines so quoted fields work.
- [ ] **Step 4: Run** → PASS. `ruff check .` clean.
- [ ] **Step 5: Commit** `feat(core): row parsing and per-campaign aggregation`.

### Task 2: Ranking and CSV output

**Files:**
- Create: `adagg/ranking.py`, `adagg/output.py`, `tests/test_ranking.py`, `tests/test_output.py`

**Interfaces:**
- Consumes: `CampaignTotals`.
- Produces:
  - `ranking.top_by_ctr(totals: dict[str, CampaignTotals], n: int = 10) -> list[tuple[str, CampaignTotals]]` (CTR desc, tie → campaign_id asc, impressions 0 excluded).
  - `ranking.top_by_cpa(totals, n=10)` (CPA asc, tie → campaign_id asc, conversions 0 excluded).
  - `output.write_csv(path: Path, rows) -> None` and `output.format_row(campaign_id, totals) -> list[str]`.

- [ ] **Step 1: Failing tests:** `test_top_ctr_order_and_tiebreak`, `test_top_cpa_excludes_zero_conversions`, `test_n_larger_than_population`, `test_exact_fraction_comparison` (two CTRs equal at 4 decimals but different exactly rank by exact value), `test_format_row` (`CMP042,125000,6250,12500.50,625,0.0500,20.00`), `test_write_csv_header_only_when_empty`.
- [ ] **Step 2: Run** → FAIL. **Step 3: Implement** using `heapq.nlargest/nsmallest` with key tuples of Fractions. **Step 4: Run** → PASS. **Step 5: Commit** `feat(core): top-N ranking and csv writer`.

### Task 3: Parallel streaming reader

**Files:**
- Create: `adagg/reader.py`, `tests/test_reader.py`

**Interfaces:**
- Consumes: `aggregate_lines`, `AggregationResult`.
- Produces: `reader.aggregate_file(path: Path, workers: int = 1, chunk_bytes: int = 64 * 1024 * 1024) -> AggregationResult` — splits file into byte ranges aligned to the next newline, processes each range (in a `ProcessPoolExecutor` when `workers > 1`) and merges. Header handled only in the first range. Reads in binary and decodes lines as UTF-8 with `errors="replace"`.

- [ ] **Step 1: Failing tests:** `test_parallel_equals_serial` (generated 50k-row file, workers 1 vs 4, small `chunk_bytes=4096` → identical totals and counts), `test_no_trailing_newline`, `test_crlf`, `test_empty_file_and_header_only`, `test_each_row_counted_exactly_once_across_boundaries` (rows_ok + rows_bad == line count − 1).
- [ ] **Step 2:** FAIL. **Step 3:** implement. **Step 4:** PASS. **Step 5:** Commit `feat(core): parallel byte-range reader`.

### Task 4: CLI

**Files:**
- Create: `adagg/cli.py`, `adagg/__main__.py`, `aggregator.py`, `tests/test_cli.py`, `tests/fixtures/sample.csv`, `results/.gitkeep`

**Interfaces:**
- Produces: `cli.main(argv: list[str] | None = None) -> int`. Flags: `--input` (required), `--output` (default `results/`), `--workers` (default `os.cpu_count()`), `--top` (default 10), `--quiet`. Writes `top10_ctr.csv`, `top10_cpa.csv`; prints summary to stderr (rows ok/bad, campaigns, seconds). Exit 2 on missing input / unwritable output with a one-line message. `aggregator.py` at repo root calls `main()`.

- [ ] **Step 1: Failing tests** (`capsys`, `tmp_path`): `test_end_to_end_sample_matches_expected_files`, `test_missing_input_exit_2`, `test_creates_output_dir`, `test_bad_rows_reported_but_exit_0`, `test_subprocess_invocation` (`python aggregator.py --input ... --output ...`).
- [ ] **Step 2:** FAIL. **Step 3:** implement with `argparse`. **Step 4:** PASS. **Step 5:** Commit `feat(cli): aggregator command line`.

### Task 5: Real dataset run, benchmark, committed results

**Files:**
- Create: `scripts/benchmark.sh`, `docs/benchmark.md`, `results/top10_ctr.csv`, `results/top10_cpa.csv`, `.gitignore`

- [ ] **Step 1:** Confirm `data/ad_data.csv` exists (`wc -l`); inspect header and a sample for surprises (extra columns, blank lines, odd values) and add a test for any real quirk found.
- [ ] **Step 2:** `scripts/benchmark.sh` runs workers 1 and N with `/usr/bin/time -l` and appends results to `docs/benchmark.md` (wall time, peak RSS, machine info).
- [ ] **Step 3:** Cross-check top-10 results against an independent computation (`awk` or DuckDB one-liner) and record that in `docs/benchmark.md`.
- [ ] **Step 4:** Commit `docs: benchmark on 1GB dataset and committed results`.

### Task 6: FastAPI service and PostgreSQL

**Files:**
- Create: `api/main.py`, `api/db.py`, `api/models.py`, `api/schemas.py`, `api/runner.py`, `api/settings.py`, `alembic.ini`, `api/migrations/versions/0001_runs.py`, `tests/api/test_runs_api.py`

**Interfaces:**
- Consumes: `reader.aggregate_file`, `ranking`, `output.format_row`.
- Produces: SQLAlchemy `Run(id:uuid, dataset:str, status, created_at, started_at, finished_at, rows_ok, rows_bad, campaigns, seconds, top_ctr:JSON, top_cpa:JSON, error:str|None)`. Endpoints: `GET /api/health`, `GET /api/datasets` (files in `DATA_DIR`, with size), `POST /api/runs` (JSON `{dataset}` or multipart `file` ≤ 50 MB; returns 202 + run), `GET /api/runs`, `GET /api/runs/{id}`, `GET /api/runs/{id}/ctr.csv`, `GET /api/runs/{id}/cpa.csv`. Execution in a `ProcessPoolExecutor(max_workers=1)` so the event loop is never blocked; startup marks stale `running` rows as `failed`. Dataset name is validated against the directory listing (no path traversal). `DATABASE_URL` env; tests use SQLite.

- [ ] **Step 1: Failing tests:** `test_health`, `test_list_datasets`, `test_create_run_succeeds_and_matches_cli_output`, `test_unknown_dataset_404`, `test_path_traversal_rejected` (`../etc/passwd` → 422/404), `test_upload_too_large_413`, `test_run_failure_recorded` (unreadable file → status failed + error), `test_csv_download_content_type`.
- [ ] **Step 2:** FAIL. **Step 3:** implement; Alembic migration creates `runs`. **Step 4:** PASS. **Step 5:** Commit `feat(api): runs API backed by PostgreSQL`.

### Task 7: React frontend

**Files:**
- Create: `web/` (Vite React TS): `src/api.ts`, `src/App.tsx`, `src/components/RunForm.tsx`, `ResultsTable.tsx`, `CtrChart.tsx`, `RunHistory.tsx`, `src/*.test.tsx`

**Interfaces:**
- Consumes: the API above. `api.ts` exports `listDatasets()`, `createRun(input)`, `getRun(id)`, `listRuns()`.
- Produces: SPA with dataset select / small-file upload, status polling every 1s until terminal, two top-10 tables + Recharts bar charts, CSV download links, run history, readable error banner.

- [ ] **Step 1: Failing Vitest tests:** `RunForm submits selected dataset`, `ResultsTable renders 10 rows with CTR 4 decimals and CPA 2 decimals`, `polling stops on succeeded`, `error banner on failed run`.
- [ ] **Step 2:** FAIL. **Step 3:** implement; clean, accessible, responsive layout. **Step 4:** `npm test` and `npm run build` pass. **Step 5:** Commit `feat(web): React UI`.

### Task 8: Docker, Compose, Caddy, CI

**Files:**
- Create: `Dockerfile` (api, multi-stage), `web/Dockerfile`, `docker-compose.yml`, `Caddyfile`, `.env.example`, `.github/workflows/ci.yml`, `.dockerignore`

- [ ] **Step 1:** Compose services `db` (postgres:16, volume, healthcheck), `api` (runs `alembic upgrade head` then uvicorn), `web` (Caddy serving built SPA, `/api/*` reverse proxy, host from `SITE_ADDRESS`). `./data` mounted read-only into api at `DATA_DIR`.
- [ ] **Step 2:** `docker compose up --build` locally; verify `curl localhost/api/health` and a full run through the UI against the real dataset.
- [ ] **Step 3:** CI workflow: ruff, pytest (with Postgres service), vitest, web build, docker build. Commit `build: docker compose and CI`.

### Task 9: Documentation, PROMPTS.md, push

**Files:**
- Create: `README.md`, `PROMPTS.md`, `docs/deploy.md`

- [ ] **Step 1:** README: overview, architecture diagram, quick start (CLI), web/compose start, libraries, measured time and peak memory (from Task 5), design decisions (streaming, byte-range parallelism, integer money, exact-fraction ranking, tie-break, malformed rows policy, why Postgres holds only metadata), testing, project layout, live URL.
- [ ] **Step 2:** `PROMPTS.md`: the user's prompts from this conversation, verbatim and unedited.
- [ ] **Step 3:** `docs/deploy.md`: VPS steps (DNS A record for `ads`, install Docker, clone, `.env`, `docker compose up -d`, copy dataset to `data/`).
- [ ] **Step 4:** Push to `origin main`; confirm CI green.

### Task 10: Deploy to VPS

- [ ] **Step 1:** With VPS SSH details from the user and DNS `ads.aionlinetes.com` pointing at it, follow `docs/deploy.md`. Verify HTTPS, health endpoint and a full run on the real dataset. Add the live URL to README and push.

## Self-review
- Spec coverage: core/CLI (T1–4), benchmark and results (T5), API+DB (T6), UI (T7), Compose/Caddy/CI (T8), docs/PROMPTS (T9), deploy (T10). Non-goals respected: no 1GB in Postgres, no browser 1GB upload.
- Type names consistent: `CampaignTotals`, `AggregationResult`, `aggregate_file`, `top_by_ctr`, `top_by_cpa`, `format_row`.
