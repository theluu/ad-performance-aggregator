from adagg.models import CampaignTotals
from adagg.output import HEADER, format_row, write_csv


def test_format_row():
    totals = CampaignTotals(125000, 6250, 12_500_500_000, 625)
    assert format_row("CMP042", totals) == [
        "CMP042",
        "125000",
        "6250",
        "12500.50",
        "625",
        "0.0500",
        "20.00",
    ]


def test_format_row_rounds_half_up():
    totals = CampaignTotals(1000, 1, 1_005_000, 1)
    assert format_row("X", totals)[3] == "1.01"


def test_format_row_empty_cpa_without_conversions():
    row = format_row("X", CampaignTotals(100, 1, 5_000_000, 0))
    assert row[-1] == ""


def test_write_csv_header_only_when_empty(tmp_path):
    path = tmp_path / "out.csv"
    write_csv(path, [])
    assert path.read_text() == ",".join(HEADER) + "\n"


def test_write_csv_rows(tmp_path):
    path = tmp_path / "out.csv"
    write_csv(path, [("A", CampaignTotals(10, 1, 2_000_000, 1))])
    lines = path.read_text().splitlines()
    assert lines[1] == "A,10,1,2.00,1,0.1000,2.00"
