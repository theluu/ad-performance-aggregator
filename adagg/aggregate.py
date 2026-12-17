from collections.abc import Iterable
from dataclasses import dataclass, field
from datetime import date

from adagg.models import MICROS_PER_UNIT, CampaignTotals

COLUMN_COUNT = 6
MAX_BAD_SAMPLES = 5
SPEND_FRACTION_DIGITS = 6


@dataclass(slots=True)
class AggregationResult:
    totals: dict[str, CampaignTotals] = field(default_factory=dict)
    rows_ok: int = 0
    rows_bad: int = 0
    bad_samples: list[str] = field(default_factory=list)

    def merge(self, other: "AggregationResult") -> None:
        for campaign_id, totals in other.totals.items():
            mine = self.totals.get(campaign_id)
            if mine is None:
                self.totals[campaign_id] = totals
            else:
                mine.merge(totals)
        self.rows_ok += other.rows_ok
        self.rows_bad += other.rows_bad
        room = MAX_BAD_SAMPLES - len(self.bad_samples)
        self.bad_samples.extend(other.bad_samples[:room])


def _is_digits(text: str) -> bool:
    return text.isascii() and text.isdigit()


def parse_spend_micros(text: str) -> int:
    """Parse a decimal string such as ``45.50`` into integer micro-dollars without floats."""
    whole, dot, fraction = text.partition(".")
    if not _is_digits(whole):
        raise ValueError(f"invalid spend: {text!r}")
    if not dot:
        return int(whole) * MICROS_PER_UNIT
    if not _is_digits(fraction) or len(fraction) > SPEND_FRACTION_DIGITS:
        raise ValueError(f"invalid spend: {text!r}")
    return int(whole) * MICROS_PER_UNIT + int(fraction.ljust(SPEND_FRACTION_DIGITS, "0"))


def aggregate_lines(lines: Iterable[str], has_header: bool = True) -> AggregationResult:
    """Aggregate CSV lines per campaign. Malformed rows are counted and skipped."""
    accumulators: dict[str, list[int]] = {}
    valid_dates: set[str] = set()
    result = AggregationResult()
    rows_ok = 0
    rows_bad = 0

    iterator = iter(lines)
    if has_header:
        next(iterator, None)

    for line in iterator:
        if not line.strip():
            continue
        fields = line.rstrip("\r\n").split(",")
        try:
            if len(fields) != COLUMN_COUNT:
                raise ValueError("expected 6 columns")
            campaign_id, day, impressions, clicks, spend, conversions = fields
            if not campaign_id:
                raise ValueError("empty campaign_id")
            if day not in valid_dates:
                date.fromisoformat(day)
                if len(day) != 10:
                    raise ValueError("date must be YYYY-MM-DD")
                valid_dates.add(day)
            if not (_is_digits(impressions) and _is_digits(clicks) and _is_digits(conversions)):
                raise ValueError("counts must be non-negative integers")
            spend_micros = parse_spend_micros(spend)
        except ValueError as error:
            rows_bad += 1
            if len(result.bad_samples) < MAX_BAD_SAMPLES:
                result.bad_samples.append(f"{line.rstrip(chr(13) + chr(10))!r}: {error}")
            continue
        rows_ok += 1
        acc = accumulators.get(campaign_id)
        if acc is None:
            accumulators[campaign_id] = [
                int(impressions),
                int(clicks),
                spend_micros,
                int(conversions),
            ]
        else:
            acc[0] += int(impressions)
            acc[1] += int(clicks)
            acc[2] += spend_micros
            acc[3] += int(conversions)

    result.totals = {key: CampaignTotals(*values) for key, values in accumulators.items()}
    result.rows_ok = rows_ok
    result.rows_bad = rows_bad
    return result
