FROM python:3.12-slim AS base
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1
WORKDIR /app

COPY pyproject.toml ./
COPY adagg ./adagg
COPY api ./api
COPY alembic.ini aggregator.py ./
RUN pip install --no-cache-dir ".[api]"

RUN useradd --create-home --uid 1000 app && mkdir -p /app/uploads && chown app /app/uploads
USER app

EXPOSE 8000
CMD ["sh", "-c", "alembic upgrade head && exec uvicorn api.main:app --host 0.0.0.0 --port 8000"]
