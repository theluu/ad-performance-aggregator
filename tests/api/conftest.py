import shutil
import time
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from api.db import Base, make_engine
from api.main import create_app
from api.settings import Settings

SAMPLE = Path(__file__).parent.parent / "fixtures" / "sample.csv"


@pytest.fixture
def data_dir(tmp_path):
    directory = tmp_path / "data"
    directory.mkdir()
    shutil.copy(SAMPLE, directory / "sample.csv")
    return directory


@pytest.fixture
def client(tmp_path, data_dir):
    database_url = f"sqlite:///{tmp_path / 'test.db'}"
    Base.metadata.create_all(make_engine(database_url))
    settings = Settings(
        database_url=database_url,
        data_dir=data_dir,
        upload_dir=tmp_path / "uploads",
        max_upload_bytes=1024,
        run_workers=1,
        allowed_origins=(),
    )
    with TestClient(create_app(settings)) as test_client:
        yield test_client


def wait_for_run(client, run_id, timeout=20.0):
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        run = client.get(f"/api/runs/{run_id}").json()
        if run["status"] in ("succeeded", "failed"):
            return run
        time.sleep(0.05)
    raise AssertionError("run did not finish")
