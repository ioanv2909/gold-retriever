"""Testul strategiei cu rezerva si al bonusului (date sintetice, fara retea)."""
from datetime import datetime, timedelta

import pytest

import plan_backtest as pb


def _market(fg_values, prices, start=datetime(2021, 1, 1)):
    days = [start + timedelta(days=i) for i in range(len(prices))]
    return [(d, v) for d, v in zip(days, fg_values)], [(d, p) for d, p in zip(days, prices)]


def test_xirr_of_a_simple_deposit():
    from datetime import date
    assert pb._xirr([(date(2021, 1, 1), -100.0), (date(2022, 1, 1), 110.0)]) == pytest.approx(0.1, abs=1e-3)


def test_without_fear_the_reserve_is_invested_after_12_months_and_trails_in_a_rising_market():
    n = 800
    fg, px = _market([60.0] * n, [100.0 * 1.0005 ** i for i in range(n)])
    r = pb.run(fg, px, monthly=1000, reserve_share=0.2)
    assert r["steps"] == 0 and r["plan"]["from_reserve"] > 0          # regula celor 12 luni
    assert r["plan"]["value"] < r["dca"]["value"]                    # banii care asteapta pierd cresterea
    assert r["deposited"] == 1000 * r["months"]


def test_a_dip_during_fear_is_bought_from_the_reserve():
    n = 500
    prices = [100.0] * 200 + [70.0] * 40 + [100.0] * 260              # scadere de 30% cat tine frica extrema
    fg = [60.0] * 200 + [10.0] * 40 + [60.0] * 260
    fgp, pxp = _market(fg, prices)
    r = pb.run(fgp, pxp, monthly=1000, reserve_share=0.3)
    assert r["steps"] >= 3 and r["plan"]["value"] > r["dca"]["value"]   # rezerva a cumparat ieftin


def test_bonus_at_once_beats_spreading_in_a_rising_market():
    n = 900
    fg, px = _market([50.0] * n, [100.0 * 1.0004 ** i for i in range(n)])
    out = pb.bonus_test(fg, px, horizon=300)
    assert out["months"] > 10
    assert all(s["lump_better"] == 1.0 and s["mean_gain"] > 0 for s in out["spreads"])
    assert [z["zone"] for z in out["zones"]] == ["neutral"]
