import csv
import io
import re
import uuid
from collections.abc import Iterator
from concurrent.futures import ThreadPoolExecutor
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import Depends, FastAPI, File, HTTPException, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import Response
from sqlalchemy import select, update
from sqlalchemy.orm import Session

from adagg.output import HEADER
from api.db import make_engine, make_session_factory
from api.models import Run, RunStatus
from api.runner import execute_run
from api.schemas import DatasetOut, RunCreate, RunDetail, RunSummary
from api.settings import Settings

HISTORY_LIMIT = 50
UPLOAD_CHUNK_BYTES = 1024 * 1024
SAFE_NAME = re.compile(r"[^A-Za-z0-9._-]+")


def create_app(settings: Settings | None = None) -> FastAPI:
    settings = settings or Settings()
    engine = make_engine(settings.database_url)
    session_factory = make_session_factory(engine)
    executor = ThreadPoolExecutor(max_workers=1, thread_name_prefix="run")

    @asynccontextmanager
    async def lifespan(_: FastAPI):
        with session_factory() as session:
            session.execute(
                update(Run)
                .where(Run.status.in_([RunStatus.QUEUED, RunStatus.RUNNING]))
                .values(status=RunStatus.FAILED, error="interrupted by a server restart")
            )
            session.commit()
        yield
        executor.shutdown(wait=False, cancel_futures=True)
        engine.dispose()

    app = FastAPI(title="Ad Performance Aggregator", lifespan=lifespan)
    if settings.allowed_origins:
        app.add_middleware(
            CORSMiddleware, allow_origins=list(settings.allowed_origins), allow_methods=["*"]
        )

    def get_session() -> Iterator[Session]:
        with session_factory() as session:
            yield session

    def dataset_files() -> dict[str, Path]:
        if not settings.data_dir.is_dir():
            return {}
        return {
            entry.name: entry
            for entry in sorted(settings.data_dir.iterdir())
            if entry.is_file() and entry.suffix.lower() == ".csv"
        }

    def queue_run(session: Session, dataset: str, path: Path, delete_when_done: bool) -> Run:
        run = Run(dataset=dataset, status=RunStatus.QUEUED)
        session.add(run)
        session.commit()
        executor.submit(
            execute_run, session_factory, run.id, path, settings.run_workers, delete_when_done
        )
        return run

    def get_run_or_404(session: Session, run_id: uuid.UUID) -> Run:
        run = session.get(Run, run_id)
        if run is None:
            raise HTTPException(404, "run not found")
        return run

    @app.get("/api/health")
    def health() -> dict[str, str]:
        return {"status": "ok"}

    @app.get("/api/datasets", response_model=list[DatasetOut])
    def list_datasets() -> list[DatasetOut]:
        return [
            DatasetOut(name=name, size_bytes=path.stat().st_size)
            for name, path in dataset_files().items()
        ]

    @app.post("/api/runs", response_model=RunSummary, status_code=202)
    def create_run(body: RunCreate, session: Session = Depends(get_session)) -> Run:
        path = dataset_files().get(body.dataset)
        if path is None:
            raise HTTPException(404, "unknown dataset")
        return queue_run(session, body.dataset, path, delete_when_done=False)

    @app.post("/api/runs/upload", response_model=RunSummary, status_code=202)
    def create_run_from_upload(
        file: UploadFile = File(...), session: Session = Depends(get_session)
    ) -> Run:
        settings.upload_dir.mkdir(parents=True, exist_ok=True)
        label = SAFE_NAME.sub("_", file.filename or "upload.csv")[:200]
        target = settings.upload_dir / f"{uuid.uuid4().hex}-{label}"
        written = 0
        try:
            with target.open("wb") as handle:
                while chunk := file.file.read(UPLOAD_CHUNK_BYTES):
                    written += len(chunk)
                    if written > settings.max_upload_bytes:
                        raise HTTPException(
                            413, "file too large; place big files in the data directory"
                        )
                    handle.write(chunk)
        except HTTPException:
            target.unlink(missing_ok=True)
            raise
        return queue_run(session, label, target, delete_when_done=True)

    @app.get("/api/runs", response_model=list[RunSummary])
    def list_runs(session: Session = Depends(get_session)) -> list[Run]:
        query = select(Run).order_by(Run.created_at.desc()).limit(HISTORY_LIMIT)
        return list(session.scalars(query))

    @app.get("/api/runs/{run_id}", response_model=RunDetail)
    def get_run(run_id: uuid.UUID, session: Session = Depends(get_session)) -> Run:
        return get_run_or_404(session, run_id)

    @app.get("/api/runs/{run_id}/{kind}.csv")
    def download_csv(
        run_id: uuid.UUID, kind: str, session: Session = Depends(get_session)
    ) -> Response:
        if kind not in ("ctr", "cpa"):
            raise HTTPException(404, "unknown result")
        run = get_run_or_404(session, run_id)
        rows = run.top_ctr if kind == "ctr" else run.top_cpa
        if rows is None:
            raise HTTPException(409, "run has no results yet")
        buffer = io.StringIO()
        writer = csv.writer(buffer, lineterminator="\n")
        writer.writerow(HEADER)
        for row in rows:
            writer.writerow([row[column] for column in HEADER])
        return Response(
            buffer.getvalue(),
            media_type="text/csv",
            headers={"Content-Disposition": f'attachment; filename="top10_{kind}.csv"'},
        )

    return app


app = create_app()
