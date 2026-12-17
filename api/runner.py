import time
from pathlib import Path

from sqlalchemy.orm import Session, sessionmaker

from adagg.models import CampaignTotals
from adagg.output import HEADER, format_row
from adagg.ranking import top_by_cpa, top_by_ctr
from adagg.reader import aggregate_file
from api.models import Run, RunStatus, utcnow


def to_row_dicts(ranked: list[tuple[str, CampaignTotals]]) -> list[dict[str, str]]:
    return [
        dict(zip(HEADER, format_row(campaign_id, totals), strict=True))
        for campaign_id, totals in ranked
    ]


def execute_run(
    session_factory: sessionmaker[Session],
    run_id,
    path: Path,
    workers: int,
    delete_when_done: bool = False,
) -> None:
    """Run the aggregation for ``run_id`` and persist the outcome. Never raises."""
    with session_factory() as session:
        run = session.get(Run, run_id)
        run.status = RunStatus.RUNNING
        run.started_at = utcnow()
        session.commit()
        started = time.perf_counter()
        try:
            result = aggregate_file(path, workers=workers)
            run.top_ctr = to_row_dicts(top_by_ctr(result.totals))
            run.top_cpa = to_row_dicts(top_by_cpa(result.totals))
            run.rows_ok = result.rows_ok
            run.rows_bad = result.rows_bad
            run.campaigns = len(result.totals)
            run.bad_samples = result.bad_samples
            run.status = RunStatus.SUCCEEDED
        except Exception as error:  # noqa: BLE001 - any failure must be recorded on the run
            run.status = RunStatus.FAILED
            run.error = f"{type(error).__name__}: {error}"
        finally:
            run.seconds = time.perf_counter() - started
            run.finished_at = utcnow()
            session.commit()
            if delete_when_done:
                path.unlink(missing_ok=True)
