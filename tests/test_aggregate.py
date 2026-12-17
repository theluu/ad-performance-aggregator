import pytest

from adagg.aggregate import aggregate_lines, parse_spend_micros
from adagg.models import CampaignTotals

HEADER = "campaign_id,date,impressions,clicks,spend,conversions"

README_EXAMPLE = [
    HEADER,
    "CMP001,2025-01-01,12000,300,45.50,12",
    "CMP002,2025-01-01,8000,120,28.00,4",
    "CMP001,2025-01-02,14000,340,48.20,15",
    "CMP003,2025-01-01,5000,60,15.00,3",
    "CMP002,2025-01-02,8500,150,31.00,5",
]


def test_sums_per_campaign():
    result = aggregate_lines(README_EXAMPLE)
    assert result.totals["CMP001"] == CampaignTotals(26000, 640, 93_700_000, 27)
    assert result.rows_ok == 5
    assert result.rows_bad == 0


def test_spend_not_float_drift():
    lines = [HEADER] + ["CMP001,2025-01-01,10,1,0.10,0"] * 10_000
    result = aggregate_lines(lines)
    assert result.totals["CMP001"].spend_micros == 1_000_000_000


def test_malformed_rows_counted():
    lines = [
        HEADER,
        "CMP001,2025-01-01,100,10,5.00,1",
        "CMP001,2025-01-01,100,10",
        "CMP001,2025-01-01,abc,10,5.00,1",
        "CMP001,2025-01-01,100,-5,5.00,1",
        "CMP001,2025-13-40,100,10,5.00,1",
        ",2025-01-01,100,10,5.00,1",
        "",
    ]
    result = aggregate_lines(lines)
    assert result.rows_ok == 1
    assert result.rows_bad == 5
    assert len(result.bad_samples) == 5
    assert result.totals["CMP001"].impressions == 100


def test_bad_samples_are_capped():
    result = aggregate_lines([HEADER] + ["broken"] * 50)
    assert result.rows_bad == 50
    assert len(result.bad_samples) == 5


def test_header_is_skipped():
    result = aggregate_lines([HEADER])
    assert result.totals == {}
    assert result.rows_ok == 0
    assert result.rows_bad == 0


def test_lines_with_line_endings_are_accepted():
    lines = ["CMP001,2025-01-01,100,10,5.00,1\r\n", "CMP001,2025-01-02,100,10,5.00,1\n"]
    result = aggregate_lines(lines, has_header=False)
    assert result.rows_ok == 2


def test_ctr_none_when_zero_impressions():
    assert CampaignTotals(0, 0, 0, 0).ctr is None


def test_cpa_none_when_zero_conversions():
    assert CampaignTotals(10, 1, 5_000_000, 0).cpa is None


def test_ctr_and_cpa_exact():
    totals = CampaignTotals(125000, 6250, 12_500_500_000, 625)
    assert totals.ctr == pytest.approx(0.05)
    assert totals.cpa == pytest.approx(20.0008)


@pytest.mark.parametrize(
    ("text", "micros"),
    [("45.5", 45_500_000), ("45.555", 45_555_000), ("7", 7_000_000), ("0.000001", 1)],
)
def test_spend_formats(text, micros):
    assert parse_spend_micros(text) == micros


@pytest.mark.parametrize("text", ["1e3", "-1", "", ".5", "45.", "1.0000001", "1,5", "NaN"])
def test_spend_rejected(text):
    with pytest.raises(ValueError):
        parse_spend_micros(text)
