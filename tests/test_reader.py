import random

import pytest

from adagg.aggregate import aggregate_lines
from adagg.reader import aggregate_file

HEADER = "campaign_id,date,impressions,clicks,spend,conversions\n"


def make_rows(count, seed=7):
    rng = random.Random(seed)
    return [
        f"CMP{rng.randint(1, 40):03d},2025-03-{rng.randint(1, 28):02d},"
        f"{rng.randint(1, 9999)},{rng.randint(0, 99)},"
        f"{rng.randint(0, 999)}.{rng.randint(0, 99):02d},"
        f"{rng.randint(0, 9)}\n"
        for _ in range(count)
    ]


@pytest.fixture
def big_file(tmp_path):
    path = tmp_path / "big.csv"
    path.write_text(HEADER + "".join(make_rows(5000)))
    return path


def test_parallel_equals_serial(big_file):
    serial = aggregate_file(big_file, workers=1, chunk_bytes=4096)
    parallel = aggregate_file(big_file, workers=4, chunk_bytes=4096)
    expected = aggregate_lines(big_file.read_text().splitlines(keepends=True))
    assert serial.totals == parallel.totals == expected.totals
    assert serial.rows_ok == parallel.rows_ok == 5000


def test_each_row_counted_once_across_boundaries(big_file):
    for chunk_bytes in (1, 7, 100, 999, 1_000_000):
        result = aggregate_file(big_file, workers=1, chunk_bytes=chunk_bytes)
        assert result.rows_ok + result.rows_bad == 5000


def test_no_trailing_newline(tmp_path):
    path = tmp_path / "f.csv"
    path.write_text(HEADER + "A,2025-01-01,10,1,1.00,1\nA,2025-01-02,10,1,1.00,1")
    result = aggregate_file(path, workers=1, chunk_bytes=16)
    assert result.rows_ok == 2


def test_crlf(tmp_path):
    path = tmp_path / "f.csv"
    path.write_bytes((HEADER.replace("\n", "\r\n") + "A,2025-01-01,10,1,1.00,1\r\n").encode())
    result = aggregate_file(path, workers=2, chunk_bytes=16)
    assert result.rows_ok == 1
    assert result.rows_bad == 0


def test_empty_file_and_header_only(tmp_path):
    empty = tmp_path / "empty.csv"
    empty.write_text("")
    header_only = tmp_path / "header.csv"
    header_only.write_text(HEADER)
    for path in (empty, header_only):
        result = aggregate_file(path, workers=2)
        assert result.totals == {}
        assert result.rows_ok == result.rows_bad == 0


def test_bad_rows_are_merged_across_chunks(tmp_path):
    path = tmp_path / "f.csv"
    path.write_text(HEADER + "A,2025-01-01,10,1,1.00,1\nbroken\n" * 50)
    result = aggregate_file(path, workers=3, chunk_bytes=64)
    assert result.rows_ok == 50
    assert result.rows_bad == 50
    assert len(result.bad_samples) == 5


def test_invalid_utf8_does_not_crash(tmp_path):
    path = tmp_path / "f.csv"
    path.write_bytes(HEADER.encode() + b"A\xff,2025-01-01,10,1,1.00,1\n")
    result = aggregate_file(path, workers=1)
    assert result.rows_ok == 1
