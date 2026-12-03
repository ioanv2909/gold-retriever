"""Fear & Greed European estimat: indicatorii, scala 0-100, fisierul comun si calculul in fundal (fara retea)."""
import time
from datetime import datetime, timedelta

import numpy as np
import pandas as pd
import pytest

import eu_sentiment as eu


def test_percentile_is_position_in_window():
    s = pd.Series(range(300), dtype=float)
    p = eu.percentile(s, window=252)
    assert p.iloc[-1] == 100.0                      # valoare record: peste toate zilele anterioare
    assert np.isnan(p.iloc[100])                    # prea putin istoric
    assert eu.percentile(pd.Series(range(300, 0, -1), dtype=float)).iloc[-1] == 0.0


def _market(n=400, trend=1.0, seed=1):
    rng = np.random.default_rng(seed)
    days = pd.bdate_range("2021-01-01", periods=n)
    index = pd.Series(4000 * np.cumprod(1 + 0.0004 * trend + rng.normal(0, 0.008, n)), index=days)
    closes = pd.DataFrame({f"S{i}": index * (1 + rng.normal(0, 0.02, n)).cumprod() ** 0.1 for i in range(20)})
    volumes = pd.DataFrame(rng.integers(1_000, 5_000, (n, 20)), index=days, columns=closes.columns).astype(float)
    vol = pd.Series(20 + rng.normal(0, 1, n), index=days)
    bonds = pd.Series(100 * np.cumprod(1 + rng.normal(0, 0.002, n)), index=days)
    return index, vol, bonds * 0.9, bonds, closes, volumes


def test_components_have_the_expected_direction():
    index, vol, hy, bund, closes, volumes = _market()
    vol.iloc[-5:] = 45                              # panica la final: volatilitate dubla fata de medie
    index.iloc[-20:] = index.iloc[-21] * np.linspace(1, 0.8, 20)   # scadere de 20% in ultima luna
    comp = eu.components(index, vol, hy, bund, closes, volumes)
    assert list(comp.columns) == list(eu.COMPONENTS)
    assert comp["vol"].iloc[-1] < -0.5 and comp["momentum"].iloc[-1] < 0 and comp["safe"].iloc[-1] < 0
    fg, scored = eu.fear_greed(comp)
    assert 0 <= fg.dropna().min() and fg.dropna().max() <= 100
    assert fg.iloc[-1] < 35                         # frica la sfarsitul scenariului
    # indicatorii legati direct de scadere si de volatilitate ajung la capatul de frica al scalei
    assert scored["momentum"].iloc[-1] <= 5 and scored["vol"].iloc[-1] <= 5 and scored["safe"].iloc[-1] <= 5


def test_compute_uses_downloads_and_keeps_points_from_show_date(monkeypatch):
    index, vol, hy, bund, closes, volumes = _market(n=900)
    main = pd.DataFrame({eu.INDEX: index, eu.HIGH_YIELD: hy, eu.BUND: bund})
    monkeypatch.setattr(eu, "_download", lambda symbols: (main, volumes * 0) if eu.INDEX in symbols else (closes, volumes))
    monkeypatch.setattr(eu, "_vstoxx_series", lambda: vol)
    monkeypatch.setattr(eu, "SHOW_FROM", "2022-06-01")
    out = eu.compute()
    assert out["points"][0][0] >= "2022-06-01" and len(out["points"]) > 100
    assert set(out["components"]) <= set(eu.COMPONENTS) and out["basket"] == 0   # cosul real lipseste din date sintetice
    assert all(0 <= v <= 100 for _d, v in out["points"])


def test_save_load_history_and_freshness():
    assert eu.history() == [] and not eu.is_fresh()
    eu.save_json_file(eu.EU_FG_FILE, {"updated": datetime.now().isoformat(timespec="seconds"),
                                      "points": [["2026-12-02", 31.7], ["2026-12-03", 35.1], ["stricat", 1]]})
    assert eu.history() == [(datetime(2026, 12, 2), 31.7), (datetime(2026, 12, 3), 35.1)]
    assert eu.is_fresh()
    assert not eu.is_fresh(now=time.time() + eu.REFRESH_SECONDS + 5)


def test_background_refresh_runs_once_and_skips_when_fresh(monkeypatch):
    calls = []

    def fake_refresh():
        calls.append(1)
        eu.save_json_file(eu.EU_FG_FILE, {"updated": datetime.now().isoformat(timespec="seconds"),
                                          "points": [["2026-12-03", 35.0]]})
    monkeypatch.setattr(eu, "refresh", fake_refresh)
    assert eu.start_refresh_background() is True
    for _ in range(100):
        if calls and not eu._running.locked():
            break
        time.sleep(0.02)
    assert calls == [1]
    assert eu.start_refresh_background() is False       # rezultat proaspat: nu mai porneste
    assert eu.history() == [(datetime(2026, 12, 3), 35.0)]
