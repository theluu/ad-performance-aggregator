# Ad Performance Aggregator

Solution to the Flinters Vietnam **FV-SEC-001 Software Engineer Challenge**: aggregate a ~1 GB advertising CSV
(26.8 M rows) and report the top 10 campaigns by **CTR** and by lowest **CPA**.

The graded deliverable is the **CLI** (`aggregator.py`). A **FastAPI + React + PostgreSQL** web app built on
the very same core code is included on top (live demo: https://ads.aionlinetes.com).

| | |
|---|---|
| Time for the 1 GB file | **24 s** with 8 workers, 36 s with 4, 106 s with 1 (details in [docs/benchmark.md](docs/benchmark.md)) |
| Peak memory | **~22 MB per process**, constant regardless of file size |
| Runtime dependencies (CLI) | **none** (Python standard library only) |
| Tests | 58 Python + 12 frontend, CI on GitHub Actions |

## Quick start (CLI)

Requires Python 3.12+.

```bash
unzip ad_data.csv.zip -d data/            # from the challenge repository
python aggregator.py --input data/ad_data.csv --output results/
```

Options: `--workers N` (default: CPU count), `--top N` (default 10), `--quiet`. Exit code 2 on a missing input
file or unusable output directory. The summary (rows aggregated, malformed rows skipped, time) goes to stderr.

Outputs `results/top10_ctr.csv` and `results/top10_cpa.csv` (committed for the 1 GB dataset):

```
campaign_id,total_impressions,total_clicks,total_spend,total_conversions,CTR,CPA
CMP005,13648608306,375627610,394780333.96,20403485,0.0275,19.35
...
```

Run the tests:

```bash
python -m venv .venv && source .venv/bin/activate
pip install -e ".[api,dev]"
pytest
```

## Web app

```bash
cp .env.example .env            # set POSTGRES_PASSWORD; SITE_ADDRESS=:80 for local plain HTTP
mkdir -p data && cp /path/to/ad_data.csv data/
docker compose up -d --build    # http://localhost (or HTTP_PORT from .env)
```

Pick a dataset from the server's `data/` directory (or upload a CSV up to 50 MB), watch the run progress, view the
two top-10 tables and charts, download the CSVs, and browse run history. Local development without Docker:

```bash
uvicorn api.main:app --reload                  # API on :8000 (SQLite by default, DATA_DIR=data)
cd web && npm install && npm run dev           # UI on :5173, proxies /api to :8000
```

Deployment on a VPS with automatic HTTPS is described in [docs/deploy.md](docs/deploy.md).

## Architecture

```
adagg/ (stdlib only)  --- CLI: aggregator.py
        |
        +--- api/ FastAPI --- PostgreSQL (run history + results as JSON)
                   |
              web/ React (Vite, TypeScript) --- Caddy (HTTPS, /api proxy)
```

| Path | Responsibility |
|---|---|
| `adagg/aggregate.py` | Parse/validate rows, per-campaign totals, malformed-row accounting |
| `adagg/reader.py` | Byte-range splitting and parallel streaming of the file |
| `adagg/ranking.py`, `adagg/output.py` | Top-N selection and CSV formatting |
| `api/` | Runs API, background execution, Alembic migration |
| `web/` | React UI (Vitest tests) |

## Libraries used

- CLI/core: **none** beyond the Python standard library (`csv` is not even needed; `multiprocessing`, `fractions`, `heapq`, `argparse`).
- API: FastAPI, Uvicorn, SQLAlchemy 2, Alembic, psycopg 3, python-multipart.
- Frontend: React 19, Vite, TypeScript, Recharts, Vitest + Testing Library.
- Tooling: pytest, httpx, ruff; Docker Compose, Caddy, PostgreSQL 16.

## Design decisions

- **Streaming + byte-range parallelism.** The file is never loaded; it is cut into 64 MB byte ranges aligned to the
  next newline, each processed by a worker (`spawn` context, safe from threads) and merged. Memory is bounded by the
  number of campaigns, not the file size. Chunk boundaries are tested down to 1-byte chunks (each row counted once).
- **Money as integers.** `spend` is parsed from its string into integer micro-dollars and never touched by floats,
  so sums over 26 M rows are exact. Up to 6 fractional digits are accepted; more is treated as malformed.
- **Exact ranking.** CTR and CPA are compared as `Fraction`s, rounding only when printing (CTR 4 dp, CPA and spend
  2 dp, half-up). This matters here: the campaigns in the dataset are extremely close (CTR about 0.0275, CPA about
  19.3), so comparing rounded or float values could reorder them. Ties break by `campaign_id` for determinism.
- **Edge cases.** Campaigns with 0 impressions are excluded from the CTR ranking; campaigns with 0 conversions
  have an empty CPA and are excluded from the CPA ranking (as required). Blank lines are ignored; malformed rows
  (wrong column count, non-numeric or negative counts, bad date, invalid spend) are skipped, counted and the first
  five are reported - the run never crashes on bad data. Invalid UTF-8 is replaced, CRLF is handled.
- **Plain `split(",")` instead of `csv.reader`.** About 40% faster per row; the schema has no quoted fields, and a
  quoted field containing a comma would simply surface as a malformed row rather than a wrong total.
- **PostgreSQL only stores run metadata and the top-10 results.** Loading 1 GB into a database would be slower and
  add nothing for a single pass aggregation. The web app never uploads the 1 GB file through the browser: large
  files are selected from the server's data directory; uploads are capped at 50 MB.
- **One core, two front doors.** The API calls exactly the code the CLI calls; a test asserts both produce the same
  rows. Runs execute one at a time in a background thread, so a request never blocks.

## Testing

`pytest` covers parsing and malformed input, ranking and ties, CSV formatting, chunk-boundary correctness,
serial/parallel equivalence, CLI behaviour and the API (including path-traversal and upload limits).
`npm test` (in `web/`) covers the UI components and polling. CI additionally applies the Alembic migration to a real
PostgreSQL service and builds both Docker images. Results were cross-checked independently with `awk`
(see [docs/benchmark.md](docs/benchmark.md)).

## AI usage

This project was built with Claude Code. The raw prompts are in [PROMPTS.md](PROMPTS.md); the design and plan
that guided the work are in [docs/superpowers/](docs/superpowers/).
