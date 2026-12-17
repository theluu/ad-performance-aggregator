from tests.api.conftest import SAMPLE, wait_for_run

HEADER = "campaign_id,total_impressions,total_clicks,total_spend,total_conversions,CTR,CPA"


def test_health(client):
    assert client.get("/api/health").json() == {"status": "ok"}


def test_list_datasets(client):
    body = client.get("/api/datasets").json()
    assert body == [{"name": "sample.csv", "size_bytes": SAMPLE.stat().st_size}]


def test_create_run_succeeds_and_matches_cli_output(client):
    response = client.post("/api/runs", json={"dataset": "sample.csv"})
    assert response.status_code == 202
    run = wait_for_run(client, response.json()["id"])
    assert run["status"] == "succeeded"
    assert run["rows_ok"] == 5
    assert run["rows_bad"] == 1
    assert run["campaigns"] == 3
    assert [row["campaign_id"] for row in run["top_ctr"]] == ["CMP001", "CMP002", "CMP003"]
    assert [row["campaign_id"] for row in run["top_cpa"]] == ["CMP001", "CMP003", "CMP002"]
    assert run["top_ctr"][0] == {
        "campaign_id": "CMP001",
        "total_impressions": "26000",
        "total_clicks": "640",
        "total_spend": "93.70",
        "total_conversions": "27",
        "CTR": "0.0246",
        "CPA": "3.47",
    }
    assert "not,a,valid,row" in run["bad_samples"][0]


def test_unknown_dataset_404(client):
    assert client.post("/api/runs", json={"dataset": "missing.csv"}).status_code == 404


def test_path_traversal_rejected(client):
    for name in ("../data/sample.csv", "/etc/passwd", "..\\x.csv"):
        assert client.post("/api/runs", json={"dataset": name}).status_code == 404


def test_upload_run_succeeds_and_cleans_up(client, tmp_path):
    response = client.post("/api/runs/upload", files={"file": ("my data.csv", SAMPLE.read_bytes())})
    assert response.status_code == 202
    assert response.json()["dataset"] == "my_data.csv"
    run = wait_for_run(client, response.json()["id"])
    assert run["status"] == "succeeded"
    assert list((tmp_path / "uploads").iterdir()) == []


def test_upload_too_large_413(client, tmp_path):
    response = client.post("/api/runs/upload", files={"file": ("big.csv", b"x" * 2048)})
    assert response.status_code == 413
    assert list((tmp_path / "uploads").iterdir()) == []


def test_failed_run_has_error(client, data_dir, monkeypatch):
    def boom(*_args, **_kwargs):
        raise OSError("disk exploded")

    monkeypatch.setattr("api.runner.aggregate_file", boom)
    response = client.post("/api/runs", json={"dataset": "sample.csv"})
    run = wait_for_run(client, response.json()["id"])
    assert run["status"] == "failed"
    assert "disk exploded" in run["error"]


def test_list_runs_newest_first(client):
    first = client.post("/api/runs", json={"dataset": "sample.csv"}).json()["id"]
    wait_for_run(client, first)
    second = client.post("/api/runs", json={"dataset": "sample.csv"}).json()["id"]
    wait_for_run(client, second)
    ids = [run["id"] for run in client.get("/api/runs").json()]
    assert ids[:2] == [second, first]


def test_csv_download(client):
    run_id = client.post("/api/runs", json={"dataset": "sample.csv"}).json()["id"]
    wait_for_run(client, run_id)
    response = client.get(f"/api/runs/{run_id}/ctr.csv")
    assert response.headers["content-type"].startswith("text/csv")
    lines = response.text.splitlines()
    assert lines[0] == HEADER
    assert lines[1] == "CMP001,26000,640,93.70,27,0.0246,3.47"
    assert client.get(f"/api/runs/{run_id}/other.csv").status_code == 404


def test_unknown_run_404(client):
    assert client.get("/api/runs/00000000-0000-0000-0000-000000000000").status_code == 404
