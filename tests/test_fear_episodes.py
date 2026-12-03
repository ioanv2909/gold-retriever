"""Episoadele de frica extrema si regula celor trei transe (date sintetice, fara retea)."""
from datetime import datetime, timedelta

import pytest

import fear_episodes as fe

START = datetime(2024, 1, 1)


def _days(n):
    return [START + timedelta(days=i) for i in range(n)]


def _scenario(fg_values, prices):
    d = _days(len(prices))
    return [(x, v) for x, v in zip(d, fg_values)], [(x, p) for x, p in zip(d, prices)]


def test_find_episodes_merges_short_gaps_and_finds_the_low():
    fg = [60] * 5 + [20, 18, 30, 30, 15, 12] + [60] * 30          # pauza de 2 zile in interiorul episodului
    px = [100] * 5 + [95, 93, 94, 92, 90, 91] + [95 + i for i in range(30)]
    fg_pts, px_pts = _scenario(fg, px)
    (ep,), _j = fe.find_episodes(fg_pts, px_pts)
    assert (ep["start"], ep["end"], ep["days"]) == (START.date() + timedelta(days=5), START.date() + timedelta(days=10), 6)
    assert ep["min_day"] == 5 and ep["low"] == 90 and ep["drop"] == pytest.approx(90 / 95 - 1)


def test_find_episodes_ignores_very_short_dips():
    fg = [60] * 5 + [20, 20] + [60] * 20
    fg_pts, px_pts = _scenario(fg, [100] * len(fg))
    assert fe.find_episodes(fg_pts, px_pts)[0] == []


@pytest.mark.parametrize("days,expected", [(3, (0, 5, 6)), (8, (0, 5, 8)), (11, (0, 5, 15)), (40, (0, 5, 15))])
def test_tranche_days(days, expected):
    assert fe.tranche_days(days) == expected


def test_rule_spreads_the_cost_in_a_long_decline():
    fg = [60] * 5 + [10] * 25 + [60] * 80
    px = [100] * 5 + [100 - 2 * i for i in range(25)] + [60] * 80   # scade toata durata episodului
    rows, summary = fe.test_rule(*_scenario(fg, px))
    (r,) = rows
    prices = [px[5], px[10], px[20]]                                  # zilele 1, 6 si 16 ale episodului
    assert r["rule_vs_first"] == pytest.approx(3 / sum(1 / p for p in prices) / 100 - 1)
    assert r["rule_vs_first"] < 0 and summary["rule_better"] == 1.0


def test_rule_skips_episodes_too_recent_for_all_tranches():
    fg = [60] * 5 + [10] * 12
    fg_pts, px_pts = _scenario(fg, [100] * len(fg))
    assert fe.test_rule(fg_pts, px_pts) == ([], None)
