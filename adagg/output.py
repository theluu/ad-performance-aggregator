import csv
from decimal import ROUND_HALF_UP, Decimal
from fractions import Fraction
from pathlib import Path

from adagg.models import CampaignTotals

HEADER = (
    "campaign_id",
    "total_impressions",
    "total_clicks",
    "total_spend",
    "total_conversions",
    "CTR",
    "CPA",
)


def _fixed(value: Fraction, places: int) -> str:
    quantum = Decimal(1).scaleb(-places)
    exact = Decimal(value.numerator) / Decimal(value.denominator)
    return str(exact.quantize(quantum, rounding=ROUND_HALF_UP))


def format_row(campaign_id: str, totals: CampaignTotals) -> list[str]:
    ctr = totals.ctr
    cpa = totals.cpa
    return [
        campaign_id,
        str(totals.impressions),
        str(totals.clicks),
        _fixed(totals.spend, 2),
        str(totals.conversions),
        "" if ctr is None else _fixed(ctr, 4),
        "" if cpa is None else _fixed(cpa, 2),
    ]


def write_csv(path: Path, rows: list[tuple[str, CampaignTotals]]) -> None:
    with path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.writer(handle, lineterminator="\n")
        writer.writerow(HEADER)
        for campaign_id, totals in rows:
            writer.writerow(format_row(campaign_id, totals))
