from dataclasses import dataclass
from fractions import Fraction

MICROS_PER_UNIT = 1_000_000


@dataclass(slots=True)
class CampaignTotals:
    """Running totals for one campaign. Spend is kept in integer micro-dollars."""

    impressions: int = 0
    clicks: int = 0
    spend_micros: int = 0
    conversions: int = 0

    def merge(self, other: "CampaignTotals") -> None:
        self.impressions += other.impressions
        self.clicks += other.clicks
        self.spend_micros += other.spend_micros
        self.conversions += other.conversions

    @property
    def spend(self) -> Fraction:
        return Fraction(self.spend_micros, MICROS_PER_UNIT)

    @property
    def ctr(self) -> Fraction | None:
        if self.impressions == 0:
            return None
        return Fraction(self.clicks, self.impressions)

    @property
    def cpa(self) -> Fraction | None:
        if self.conversions == 0:
            return None
        return Fraction(self.spend_micros, MICROS_PER_UNIT * self.conversions)
