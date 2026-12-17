import os
from dataclasses import dataclass, field
from pathlib import Path


@dataclass(frozen=True, slots=True)
class Settings:
    database_url: str = field(
        default_factory=lambda: os.environ.get("DATABASE_URL", "sqlite:///./adagg-dev.db")
    )
    data_dir: Path = field(default_factory=lambda: Path(os.environ.get("DATA_DIR", "data")))
    upload_dir: Path = field(default_factory=lambda: Path(os.environ.get("UPLOAD_DIR", "uploads")))
    max_upload_bytes: int = field(
        default_factory=lambda: int(os.environ.get("MAX_UPLOAD_MB", "50")) * 1024 * 1024
    )
    run_workers: int = field(
        default_factory=lambda: int(os.environ.get("RUN_WORKERS", str(os.cpu_count() or 1)))
    )
    allowed_origins: tuple[str, ...] = field(
        default_factory=lambda: tuple(
            origin for origin in os.environ.get("ALLOWED_ORIGINS", "").split(",") if origin
        )
    )
