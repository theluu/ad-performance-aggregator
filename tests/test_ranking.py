from adagg.models import CampaignTotals
from adagg.ranking import top_by_cpa, top_by_ctr


def totals(impressions, clicks, spend_micros, conversions):
    return CampaignTotals(impressions, clicks, spend_micros, conversions)


def test_top_ctr_order_and_tiebreak():
    data = {
        "B": totals(1000, 50, 0, 0),
        "A": totals(1000, 50, 0, 0),
        "C": totals(1000, 90, 0, 0),
        "D": totals(1000, 10, 0, 0),
    }
    ranked = [campaign_id for campaign_id, _ in top_by_ctr(data, 3)]
    assert ranked == ["C", "A", "B"]


def test_top_ctr_excludes_zero_impressions():
    data = {"A": totals(0, 0, 0, 0), "B": totals(10, 1, 0, 0)}
    assert [c for c, _ in top_by_ctr(data)] == ["B"]


def test_top_cpa_excludes_zero_conversions():
    data = {
        "A": totals(100, 1, 10_000_000, 0),
        "B": totals(100, 1, 10_000_000, 5),
        "C": totals(100, 1, 10_000_000, 10),
    }
    assert [c for c, _ in top_by_cpa(data)] == ["C", "B"]


def test_n_larger_than_population():
    data = {"A": totals(10, 1, 1_000_000, 1)}
    assert len(top_by_ctr(data, 10)) == 1
    assert len(top_by_cpa(data, 10)) == 1


def test_exact_fraction_comparison():
    close_high = totals(3_000_000, 150_001, 0, 0)
    close_low = totals(3_000_000, 150_000, 0, 0)
    data = {"A": close_low, "B": close_high}
    assert [c for c, _ in top_by_ctr(data)] == ["B", "A"]


def test_default_is_ten():
    data = {f"C{i:02d}": totals(1000, i, 1_000_000, 1) for i in range(1, 30)}
    assert len(top_by_ctr(data)) == 10
