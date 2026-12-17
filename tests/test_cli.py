import subprocess
import sys
from pathlib import Path

from adagg.cli import main

FIXTURE = Path(__file__).parent / "fixtures" / "sample.csv"
ROOT = Path(__file__).parent.parent
HEADER = "campaign_id,total_impressions,total_clicks,total_spend,total_conversions,CTR,CPA"

EXPECTED_CTR = [
    HEADER,
    "CMP001,26000,640,93.70,27,0.0246,3.47",
    "CMP002,16500,270,59.00,9,0.0164,6.56",
    "CMP003,5000,60,15.00,3,0.0120,5.00",
]
EXPECTED_CPA = [
    HEADER,
    "CMP001,26000,640,93.70,27,0.0246,3.47",
    "CMP003,5000,60,15.00,3,0.0120,5.00",
    "CMP002,16500,270,59.00,9,0.0164,6.56",
]


def test_end_to_end_sample_matches_expected_files(tmp_path):
    code = main(["--input", str(FIXTURE), "--output", str(tmp_path), "--workers", "1"])
    assert code == 0
    assert (tmp_path / "top10_ctr.csv").read_text().splitlines() == EXPECTED_CTR
    assert (tmp_path / "top10_cpa.csv").read_text().splitlines() == EXPECTED_CPA


def test_missing_input_exit_2(tmp_path, capsys):
    code = main(["--input", str(tmp_path / "nope.csv"), "--output", str(tmp_path)])
    assert code == 2
    assert "not found" in capsys.readouterr().err


def test_creates_output_dir(tmp_path):
    target = tmp_path / "a" / "b"
    assert main(["--input", str(FIXTURE), "--output", str(target)]) == 0
    assert (target / "top10_ctr.csv").exists()


def test_output_dir_is_a_file_exit_2(tmp_path, capsys):
    blocker = tmp_path / "blocker"
    blocker.write_text("x")
    assert main(["--input", str(FIXTURE), "--output", str(blocker)]) == 2
    assert "output" in capsys.readouterr().err


def test_bad_rows_reported_but_exit_0(tmp_path, capsys):
    assert main(["--input", str(FIXTURE), "--output", str(tmp_path)]) == 0
    err = capsys.readouterr().err
    assert "1 malformed" in err
    assert "not,a,valid,row" in err


def test_top_flag_limits_rows(tmp_path):
    main(["--input", str(FIXTURE), "--output", str(tmp_path), "--top", "1"])
    assert len((tmp_path / "top10_ctr.csv").read_text().splitlines()) == 2


def test_invalid_top_and_workers_rejected(tmp_path):
    for flag in ("--top", "--workers"):
        result = subprocess.run(
            [
                sys.executable,
                "aggregator.py",
                "--input",
                str(FIXTURE),
                "--output",
                str(tmp_path),
                flag,
                "0",
            ],
            cwd=ROOT,
            capture_output=True,
            text=True,
            check=False,
        )
        assert result.returncode == 2


def test_subprocess_invocation(tmp_path):
    result = subprocess.run(
        [sys.executable, "aggregator.py", "--input", str(FIXTURE), "--output", str(tmp_path)],
        cwd=ROOT,
        capture_output=True,
        text=True,
        check=False,
    )
    assert result.returncode == 0
    assert (tmp_path / "top10_cpa.csv").read_text().splitlines() == EXPECTED_CPA
