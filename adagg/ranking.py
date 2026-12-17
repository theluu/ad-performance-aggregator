import heapq
from fractions import Fraction

from adagg.models import CampaignTotals

DEFAULT_TOP_N = 10

Ranked = list[tuple[str, CampaignTotals]]


class _Reversed(str):
    """String that sorts in reverse, so ties on a descending sort still break by ascending id."""

    def __lt__(self, other: str) -> bool:
        return str.__gt__(self, other)

    def __gt__(self, other: str) -> bool:
        return str.__lt__(self, other)


def top_by_ctr(totals: dict[str, CampaignTotals], n: int = DEFAULT_TOP_N) -> Ranked:
    """Highest CTR first; campaigns without impressions are excluded; ties by campaign_id."""
    candidates = [(cid, t) for cid, t in totals.items() if t.ctr is not None]
    return heapq.nlargest(n, candidates, key=_ctr_key)


def top_by_cpa(totals: dict[str, CampaignTotals], n: int = DEFAULT_TOP_N) -> Ranked:
    """Lowest CPA first; campaigns without conversions are excluded; ties by campaign_id."""
    candidates = [(cid, t) for cid, t in totals.items() if t.cpa is not None]
    return heapq.nsmallest(n, candidates, key=_cpa_key)


def _ctr_key(item: tuple[str, CampaignTotals]) -> tuple[Fraction, _Reversed]:
    campaign_id, campaign = item
    return campaign.ctr, _Reversed(campaign_id)


def _cpa_key(item: tuple[str, CampaignTotals]) -> tuple[Fraction, str]:
    campaign_id, campaign = item
    return campaign.cpa, campaign_id
