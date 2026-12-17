# Ad Performance Aggregator

Solution to the Flinters Vietnam **FV-SEC-001 Software Engineer Challenge**: aggregate a ~1 GB advertising CSV
(26.8 million rows) and report the **top 10 campaigns by CTR** and the **top 10 by lowest CPA**.

- The graded deliverable is the **CLI**: `python aggregator.py --input ... --output ...` (standard library only, no install needed).
- **Live demo: https://ads.aionlinetest.com** (runs on a 5-million-row sample of the dataset; the full 1 GB file is
  processed with the CLI, see below).
- On top of the same core code there is a **web app** (FastAPI + React + PostgreSQL, Docker Compose) to run analyses
  and browse results.

| | |
|---|---|
| Processing time, 1 GB file | **24 s** (8 workers) · 36 s (4 workers) · 106 s (1 worker) — [benchmark](docs/benchmark.md) |
| Peak memory | **~22 MB per process**, independent of file size |
| CLI runtime dependencies | **none** (Python ≥ 3.12 standard library) |
| Tests | 58 Python + 15 frontend; CI on GitHub Actions |
| Results | [`results/top10_ctr.csv`](results/top10_ctr.csv), [`results/top10_cpa.csv`](results/top10_cpa.csv) (computed from the real 1 GB file) |

## How to test it (for reviewers)

Pick what you have time for. Everything below is copy-paste.

### 1. Two-minute check: tests + sample file (Python ≥ 3.12 only)

```bash
git clone https://github.com/theluu/ad-performance-aggregator.git
cd ad-performance-aggregator

python3 -m venv .venv && source .venv/bin/activate     # Windows: .venv\Scripts\activate
pip install -e ".[api,dev]"
pytest -q                                              # expect: 58 passed

python aggregator.py --input tests/fixtures/sample.csv --output /tmp/sample-out
cat /tmp/sample-out/top10_ctr.csv /tmp/sample-out/top10_cpa.csv
```

`tests/fixtures/sample.csv` is the challenge's 5-row example plus one deliberately malformed line. Expected:

```
5 rows aggregated into 3 campaigns in 0.0xs; 1 malformed rows skipped
  skipped: 'not,a,valid,row': expected 6 columns

# top10_ctr.csv
campaign_id,total_impressions,total_clicks,total_spend,total_conversions,CTR,CPA
CMP001,26000,640,93.70,27,0.0246,3.47
CMP002,16500,270,59.00,9,0.0164,6.56
CMP003,5000,60,15.00,3,0.0120,5.00
```

(The CLI itself needs no `pip install`; the install above is only for the tests.)

### 2. Full run on the real 1 GB dataset

The dataset lives in Flinters' repository as a Git LFS file. Download it without `git-lfs`:

```bash
mkdir -p data && cd data
curl -L -o ad_data.csv.zip \
  "https://media.githubusercontent.com/media/flinters-vietnam/recruitment/main/fv-sec-001-software-engineer-challenge/ad_data.csv.zip"
unzip ad_data.csv.zip && cd ..                         # -> data/ad_data.csv (1,043,304,870 bytes, 26,843,545 lines)

python aggregator.py --input data/ad_data.csv --output results/
# expect: 26843544 rows aggregated into 50 campaigns in ~15-110s (depends on CPU cores and Python version); 0 malformed rows skipped

git diff --stat results/                               # empty: output is identical to the committed files
```

Reproduce the timing/memory table: `scripts/benchmark.sh data/ad_data.csv 1 4 8` (macOS and Linux).

### 3. The web app (Docker)

```bash
cp .env.example .env            # set POSTGRES_PASSWORD; use SITE_ADDRESS=:80 and HTTP_PORT=8080 for local HTTP
mkdir -p data                   # put ad_data.csv here (step 2) to analyse the big file; small CSVs can be uploaded
docker compose up -d --build
open http://localhost:8080      # or the port you set
```

Pick a dataset (or upload a CSV up to 50 MB) → **Run analysis** → progress, stats, two top-10 tables with CSV download,
charts, and run history (stored in PostgreSQL). `docker compose down` stops it (`-v` also removes the database).

Without Docker: `uvicorn api.main:app --reload` (API on :8000, SQLite, `DATA_DIR=data`) and
`cd web && npm install && npm run dev` (UI on :5173, proxies `/api`). Frontend tests: `cd web && npm test`.

## CLI reference

```
python aggregator.py --input ad_data.csv --output results/ [--workers N] [--top N] [--quiet]
python -m adagg ...                       # equivalent
```

| Option | Default | Meaning |
|---|---|---|
| `--input` | required | CSV with header `campaign_id,date,impressions,clicks,spend,conversions` |
| `--output` | `results` | directory for `top10_ctr.csv` and `top10_cpa.csv` (created if missing) |
| `--workers` | CPU count | worker processes; `1` = single process |
| `--top` | `10` | rows per output file |
| `--quiet` | off | suppress the summary printed on stderr |

Output columns: `campaign_id,total_impressions,total_clicks,total_spend,total_conversions,CTR,CPA`
(`CTR` 4 decimals, `CPA` and `total_spend` 2 decimals). Exit code `0` on success, `2` for a missing input file or an
unusable output directory (one-line message on stderr). Malformed rows never fail the run: they are skipped, counted, and
the first five are shown.

## Web API

| Method & path | Purpose |
|---|---|
| `GET /api/health` | liveness |
| `GET /api/datasets` | CSV files in the server's `DATA_DIR` |
| `POST /api/runs` `{"dataset": "ad_data.csv"}` | start a run → `202` + run |
| `POST /api/runs/upload` (multipart `file`, ≤ 50 MB) | run on an uploaded CSV |
| `GET /api/runs` · `GET /api/runs/{id}` | history · run detail with both top-10 lists |
| `GET /api/runs/{id}/ctr.csv` · `.../cpa.csv` | download results |

Interactive docs at `/docs` when the API is exposed directly (`uvicorn`).

## Architecture

```
adagg/  (stdlib only)  ── CLI: aggregator.py
   │
   └── api/  FastAPI ── PostgreSQL (run history + results JSON)
          │
       web/  React + Vite + TypeScript ── Caddy (HTTPS, proxies /api)
```

| Path | Responsibility |
|---|---|
| `adagg/aggregate.py` | row parsing/validation, per-campaign totals, malformed-row accounting |
| `adagg/reader.py` | newline-aligned byte ranges, parallel streaming, merge |
| `adagg/ranking.py` · `adagg/output.py` | top-N selection · CSV formatting |
| `api/` | runs API, background execution, Alembic migration |
| `web/` | React UI with Vitest tests |
| `tests/` · `scripts/` · `docs/` | pytest suite · benchmark script · design, benchmark, deploy notes |

## Libraries used

- **CLI/core:** none beyond the Python standard library (`multiprocessing`, `fractions`, `heapq`, `argparse`).
- **API:** FastAPI, Uvicorn, SQLAlchemy 2, Alembic, psycopg 3, python-multipart.
- **Frontend:** React 19, Vite, TypeScript, Recharts, Vitest + Testing Library.
- **Tooling/ops:** pytest, httpx, ruff, Docker Compose, Caddy, PostgreSQL 16, GitHub Actions.

## Design decisions

- **Streaming + byte-range parallelism.** The file is never loaded. It is cut into 64 MB ranges aligned to the next
  newline; each is processed by a worker (`spawn` context, safe when started from a server thread) and the per-campaign
  totals are merged. Memory depends on the number of campaigns, not the file size. Boundaries are tested down to 1-byte
  chunks (every row counted exactly once).
- **Money as integers.** `spend` is parsed from its string into integer micro-dollars and never goes through a float, so
  sums over 26.8 M rows are exact. Up to 6 fractional digits are accepted; anything else is malformed.
- **Exact ranking.** CTR and CPA are compared as `Fraction`s; rounding happens only when printing (half-up). This matters
  for this dataset: the campaigns are extremely close (CTR ≈ 0.0275, CPA ≈ 19.3), so ranking on rounded or float values
  could reorder them. Ties are broken by `campaign_id` so output is deterministic.
- **Edge cases.** A campaign with 0 impressions is excluded from the CTR ranking; one with 0 conversions has an empty CPA
  and is excluded from the CPA ranking (as the challenge requires). Blank lines are ignored. Rows with a wrong column
  count, non-numeric or negative counts, an invalid date or an invalid spend are skipped and counted. Invalid UTF-8 is
  replaced; CRLF line endings and a missing final newline are handled.
- **`split(",")` instead of `csv.reader`.** About 40% faster per row. The schema has no quoted fields; a quoted field
  containing a comma would show up as a malformed row rather than silently corrupting a total.
- **PostgreSQL stores run metadata and the top-10 results only.** Loading 1 GB into a database would be slower and adds
  nothing to a single-pass aggregation. The browser never uploads the 1 GB file: large files are chosen from the server's
  data directory, uploads are capped at 50 MB, and dataset names are validated against the directory listing (no path
  traversal).
- **One core, two front doors.** The API calls exactly the code the CLI calls; a test asserts both give the same rows.
  Runs execute one at a time in a background thread, so requests never block; runs interrupted by a restart are marked
  `failed`.
- **Charts.** The CSV columns are rounded, which hides the differences between the top campaigns, so the charts recompute
  CTR (%) and CPA from the exact totals and zoom the value axis (stated under each chart).

## Testing

`pytest` covers parsing and malformed input, ranking and ties, CSV formatting, chunk-boundary correctness,
serial-vs-parallel equivalence, CLI behaviour and exit codes, and the API (including path traversal and upload limits).
`npm test` in `web/` covers the UI components and polling. CI also applies the Alembic migration to a real PostgreSQL
service and builds both Docker images. The results for the 1 GB file were cross-checked independently with `awk`
([docs/benchmark.md](docs/benchmark.md)).

## Deployment

Docker Compose + Caddy with automatic HTTPS: see [docs/deploy.md](docs/deploy.md).

## AI usage

AI coding assistants were used while building this project. The raw prompts are in [PROMPTS.md](PROMPTS.md); the
design is in [docs/design.md](docs/design.md).
