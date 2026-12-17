# Deploying to a VPS

Target: `https://ads.aionlinetes.com`, Docker Compose + Caddy (automatic Let's Encrypt certificates).

1. **DNS**: create an `A` record `ads.aionlinetes.com` pointing to the VPS IPv4 address (add `AAAA` for IPv6).
   Ports 80 and 443 must be reachable from the internet.
2. **Docker** on the VPS (Ubuntu example): `curl -fsSL https://get.docker.com | sh`.
3. **Code**: `git clone https://github.com/theluu/ad-performance-aggregator.git && cd ad-performance-aggregator`.
4. **Config**: `cp .env.example .env`, then set a strong `POSTGRES_PASSWORD` and keep
   `SITE_ADDRESS=ads.aionlinetes.com`. Set `RUN_WORKERS` to the number of vCPUs.
   If another service already uses ports 80/443, put this stack behind it (reverse proxy to the `web` container)
   or change `HTTP_PORT`/`HTTPS_PORT`; automatic HTTPS needs 80/443.
5. **Data**: copy `ad_data.csv` into `./data/` (for example `scp data/ad_data.csv user@vps:~/ad-performance-aggregator/data/`).
6. **Start**: `docker compose up -d --build`. The API container applies migrations on start.
7. **Verify**: `curl https://ads.aionlinetes.com/api/health` returns `{"status":"ok"}`; open the site and run
   an analysis.

Update: `git pull && docker compose up -d --build`. Logs: `docker compose logs -f api`.
Back up the `pgdata` volume if the run history matters.

Memory: each worker process needs about 22 MB, so a 1 GB VPS is enough (plus Postgres and Caddy).

## Without Docker (shared host with nginx and PostgreSQL) — how the live demo runs

The live demo at `https://ads.aionlinetest.com` runs on an Ubuntu 22.04 host that already serves other sites with
nginx and has PostgreSQL, so Docker/Caddy were not used. Everything is additive:

1. Dedicated PostgreSQL role and database `adagg`; system user `adagg`; code in `/opt/ad-aggregator`.
2. `uv venv --python 3.12 .venv && uv pip install ".[api]"`; settings in `/opt/ad-aggregator/.env`
   (`DATABASE_URL`, `DATA_DIR`, `UPLOAD_DIR`, `RUN_WORKERS=2`); `alembic upgrade head`.
3. systemd unit `ad-aggregator.service` runs `uvicorn api.main:app --host 127.0.0.1 --port 8010`.
4. `npm run build` locally, copy `web/dist` to `/opt/ad-aggregator/site`.
5. nginx site for the domain: serves `site/`, proxies `/api/` to `127.0.0.1:8010`; certificate via
   `certbot certonly --webroot -w /var/www/html -d ads.aionlinetest.com`.
6. The host disk is small, so only a 5M-row sample of `ad_data.csv` is placed in `data/`.
