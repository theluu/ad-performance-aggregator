import uuid
from datetime import datetime

from pydantic import BaseModel, ConfigDict


class DatasetOut(BaseModel):
    name: str
    size_bytes: int


class RunCreate(BaseModel):
    dataset: str


class RunSummary(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    dataset: str
    status: str
    created_at: datetime
    started_at: datetime | None
    finished_at: datetime | None
    rows_ok: int | None
    rows_bad: int | None
    campaigns: int | None
    seconds: float | None
    error: str | None


class RunDetail(RunSummary):
    top_ctr: list[dict[str, str | int | None]] | None
    top_cpa: list[dict[str, str | int | None]] | None
    bad_samples: list[str] | None
