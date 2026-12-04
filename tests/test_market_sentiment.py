"""Istoricul CNN Fear & Greed: sursele, combinarea lor, graficul si pagina ?page=fear_greed."""
from datetime import date, datetime, timedelta

import pytest
import requests

import market_sentiment as ms


class _Resp:
    def __init__(self, payload=None, text="", status=200):
        self._payload, self.text, self.status_code = payload, text, status

    def raise_for_status(self):
        if self.status_code >= 400:
            raise requests.HTTPError(str(self.status_code))

    def json(self):
        if isinstance(self._payload, Exception):
            raise self._payload
        return self._payload


def _ms(dt):
    return datetime(*dt).timestamp() * 1000


def test_archive_rows_skips_bad_lines(monkeypatch):
    csv_text = ("Date,Fear Greed,Rating\n2021-02-01,43.4,fear\n2021-02-02,abc,fear\n"
                "2021-02-03,150,greed\n2021-02-04,80,extreme greed\n2021-02-05,50,unknown\n")
    monkeypatch.setattr(ms.requests, "get", lambda *a, **k: _Resp(text=csv_text))
    assert ms._archive_rows() == [(date(2021, 2, 1), 43.4, "fear"), (date(2021, 2, 4), 80.0, "extreme greed")]


def test_archive_rows_network_error_is_empty(monkeypatch):
    def boom(*a, **k):
        raise requests.ConnectionError("down")
    monkeypatch.setattr(ms.requests, "get", boom)
    assert ms._archive_rows() == []


def test_cnn_history_falls_back_to_later_start(monkeypatch):
    calls = []
    good = {"fear_and_greed_historical": {"data": [
        {"x": _ms((2021, 1, 4, 23)), "y": 55.5, "rating": "Greed"},
        {"x": _ms((2021, 1, 5, 23)), "y": 101, "rating": "greed"},       # in afara 0-100: ignorat
        {"x": _ms((2021, 1, 6, 23)), "y": 20, "rating": "extreme fear"},
    ]}}

    def get(url, **kw):
        calls.append(url)
        if url.endswith("2020-09-01"):
            return _Resp(payload=ValueError("not json"))   # CNN raspunde cu HTML la date prea vechi
        return _Resp(payload=good)
    monkeypatch.setattr(ms.requests, "get", get)
    out = ms._cnn_history()
    assert calls[0].endswith("/2020-09-01") and calls[1].endswith("/2021-01-01") and len(calls) == 2
    assert [(p[1], p[2]) for p in out] == [(55.5, "greed"), (20.0, "extreme fear")]
    assert all(p[0].tzinfo is None for p in out)


def test_cnn_history_all_failing_is_empty(monkeypatch):
    monkeypatch.setattr(ms.requests, "get", lambda *a, **k: _Resp(status=500))
    assert ms._cnn_history() == []


def test_merge_history_one_point_per_day_cnn_wins():
    archive = [(date(2021, 2, 2), 40.0, "fear"), (date(2021, 2, 1), 30.0, "fear")]
    cnn = [(datetime(2021, 2, 2, 22, 0), 41.0, "fear"), (datetime(2021, 2, 3, 22, 0), 60.0, "greed")]
    out = ms.merge_history(archive, cnn)
    assert [(p[0].date(), p[1]) for p in out] == [(date(2021, 2, 1), 30.0), (date(2021, 2, 2), 41.0),
                                                  (date(2021, 2, 3), 60.0)]


@pytest.mark.parametrize("choice,expected", [
    ("YTD", datetime(2026, 1, 1)), ("1M", datetime(2026, 11, 3, 12)), ("1Y", datetime(2025, 12, 3, 12)),
    ("Max", None),
])
def test_range_start(choice, expected):
    assert ms.range_start(choice, datetime(2026, 12, 3, 12)) == expected


def _points(days=900, end=datetime(2026, 12, 3, 12)):
    return [(end - timedelta(days=days - i), float(i % 100), "neutral") for i in range(days + 1)]


def test_history_figure_has_zones_crosshair_and_period_window():
    now = datetime(2026, 12, 3, 12)
    pts = _points()
    fig = ms.history_figure(pts, "1Y", now, pan=False)
    assert fig.layout.hovermode == "x unified"
    assert list(fig.layout.yaxis.range) == [0, 100]
    assert sum(s.name == "zone" for s in fig.layout.shapes) == 5   # cele 5 zone, de la frica extrema la lacomie extrema
    x0, x1 = fig.layout.xaxis.range
    assert x1 == now and abs((now - x0) - timedelta(days=365)) < timedelta(seconds=1)
    assert min(fig.data[0].x) >= x0                          # fara tragere: doar perioada aleasa


def test_history_figure_pan_keeps_older_points_but_opens_on_period():
    now = datetime(2026, 12, 3, 12)
    pts = _points()
    fig = ms.history_figure(pts, "3M", now, pan=True)
    assert len(fig.data[0].x) == len(pts)                    # se poate trage spre trecut
    assert fig.layout.xaxis.range[0] > pts[0][0]


def test_history_figure_max_starts_at_first_point():
    now = datetime(2026, 12, 3, 12)
    pts = _points(days=40)
    fig = ms.history_figure(pts, "Max", now)
    assert fig.layout.xaxis.range[0] == pts[0][0]


def test_history_figure_sp500_on_right_axis_fitted_to_period():
    now = datetime(2026, 12, 3, 12)
    pts = _points()
    sp = [(now - timedelta(days=900 - i), 3000.0 + 5 * i) for i in range(901)]
    fig = ms.history_figure(pts, "1Y", now, pan=True, sp500=sp)
    assert [tr.name for tr in fig.data] == ["Fear & Greed", "S&P 500"]
    assert fig.data[1].yaxis == "y2" and fig.layout.yaxis2.overlaying == "y" and fig.layout.yaxis2.side == "right"
    lo, hi = fig.layout.yaxis2.range
    in_window = [v for x, v in sp if x >= now - timedelta(days=365)]
    assert lo < min(in_window) and hi > max(in_window) and lo > 3000.0   # potrivita pe perioada, nu pe tot istoricul
    assert list(fig.layout.yaxis.range) == [0, 100]                     # Fear & Greed ramane 0-100
    assert fig.layout.showlegend


def test_history_figure_without_sp500_has_single_axis():
    fig = ms.history_figure(_points(), "1Y", datetime(2026, 12, 3, 12), sp500=[])
    assert len(fig.data) == 1 and "yaxis2" not in fig.layout.to_plotly_json()


def _page_app():
    from datetime import datetime as _dt, timedelta as _td, timezone as _tz
    import market_sentiment as m
    m.load_fear_and_greed = lambda: (32.0, "fear", _dt(2026, 12, 2, 23, 0, tzinfo=_tz.utc))
    end = _dt(2026, 12, 2, 23, 0)
    m.load_history = lambda: [(end - _td(days=400 - i), float(20 + i % 60), "fear") for i in range(401)]
    m.load_sp500 = lambda: [(end - _td(days=400 - i), 5000.0 + i) for i in range(401)]
    m.load_vstoxx = lambda: [(end - _td(days=400 - i), 15.0 + i % 20) for i in range(401)]
    m.load_vix = lambda: [(end - _td(days=400 - i), 14.0 + i % 25) for i in range(401)]
    m.load_stoxx50 = lambda: [(end - _td(days=400 - i), 4000.0 + 2 * i) for i in range(401)]
    import market_events
    market_events.news_headlines = lambda s, e, limit=4, region="us": [("Stocks fall on [test] news", "https://example.com/a")]
    m.render_history_page()


def _fake_eu(monkeypatch, points):
    """Indicele european fara calcul real si fara retea (monkeypatch le pune la loc dupa test)."""
    import eu_sentiment
    monkeypatch.setattr(eu_sentiment, "history", lambda: points)
    monkeypatch.setattr(eu_sentiment, "start_refresh_background", lambda: False)


def test_history_page_renders_chart_and_period_picker(monkeypatch):
    from streamlit.testing.v1 import AppTest
    end = datetime(2026, 12, 2, 23, 0)
    _fake_eu(monkeypatch, [(end - timedelta(days=400 - i), float(30 + i % 40)) for i in range(401)])
    at = AppTest.from_function(_page_app).run(timeout=30)
    assert not at.exception
    assert at.radio[0].value == "1Y" and "Max" in at.radio[0].options
    chart = at.toggle[:5]
    assert [tg.value for tg in chart] == [True] * 5                     # liniile graficului, toate pornite implicit
    assert [tg.label for tg in chart] == [ms.t(k) for k in ("fear_greed.show_us", "fear_greed.show_vix", "eu_fg.show",
                                                           "fear_greed.show_vstoxx", "fear_greed.show_sp500")]
    assert len(at.toggle) == 6 and at.toggle[5].label == ms.t("fg_alert.email_toggle") and at.toggle[5].value
    at.radio[0].set_value("Max").run(timeout=30)
    assert not at.exception and at.radio[0].value == "Max"
    assert any(c.value.startswith("401 ") for c in at.caption)  # pe Max: toate cele 401 valori
    assert any(e.label == ms.t("fg_stats.title") for e in at.expander)  # tabelele "ce a urmat dupa fiecare zona"
    assert any(e.label == ms.t("fg_tr.title") for e in at.expander)     # episoadele si regula celor trei transe
    assert any(e.label == ms.t("plan.title") for e in at.expander)      # planul de cumparare propus
    at.toggle[4].set_value(False).run(timeout=30)                      # fara S&P 500
    assert not at.exception
    at.toggle[0].set_value(False).run(timeout=30)                      # fara linia CNN
    assert not at.exception and not any(c.value.startswith("401 ") for c in at.caption)
    assert at.expander and "(" in at.expander[0].label          # lista scaderilor cu motivele lor


SHOWN_HTML = []


def _gauge_app():
    from datetime import datetime as _dt, timezone as _tz
    import market_sentiment as m
    m.load_fear_and_greed = lambda: (32.0, "fear", _dt(2026, 12, 2, 23, 0, tzinfo=_tz.utc))
    m.render_fear_and_greed()
    m.render_fear_and_greed(link=False)


def _main_gauges_app():
    from datetime import datetime as _dt, timezone as _tz
    import market_sentiment as m
    m.load_fear_and_greed = lambda: (32.0, "fear", _dt(2026, 12, 2, 23, 0, tzinfo=_tz.utc))
    m.load_vstoxx = lambda: [(_dt(2026, 12, 1), 18.2), (_dt(2026, 12, 2), 17.38)]
    m.load_vix = lambda: [(_dt(2026, 12, 2), 18.5), (_dt(2026, 12, 3), 19.01)]
    m.render_market_gauges()


def test_gauge_links_to_history_page_only_on_main_page(monkeypatch):
    from streamlit.testing.v1 import AppTest
    SHOWN_HTML.clear()
    # monkeypatch pune st.html la loc dupa test (alte teste il folosesc cu argumente in plus)
    monkeypatch.setattr(ms.st, "html", lambda body, **kw: SHOWN_HTML.append(body))
    at = AppTest.from_function(_gauge_app).run(timeout=30)
    assert not at.exception
    with_link, without = SHOWN_HTML
    assert 'href="?page=fear_greed" target="_self"' in with_link
    assert "?page=fear_greed" not in without
    assert 'href="https://www.cnn.com/markets/fear-and-greed"' in with_link   # linkul CNN ramane separat


# ---- motivele scaderilor (market_events)
import market_events as me


@pytest.mark.parametrize("events", [me.EVENTS, me.EVENTS_EU], ids=["us", "eu"])
def test_events_are_consistent(events):
    prev_end = None
    for ev in events:
        assert ev["start"] <= ev["end"]
        assert prev_end is None or ev["start"] > prev_end          # fara suprapuneri, in ordine
        prev_end = ev["end"]
        assert ev["RO"].strip() and ev["EN"].strip() and ev["src"].startswith("https://")
        assert ev["kinds"] and all(k in me.KINDS for k in ev["kinds"])
        assert ev["src2"] is None or ev["src2"].startswith("https://")


def test_event_for_known_dates():
    assert "Liberation Day" in me.event_for(date(2025, 4, 3))["EN"]
    assert "Ukraine" in me.event_for(datetime(2022, 2, 24, 16))["EN"]
    assert me.event_for(date(2023, 6, 15)) is None


def test_hover_text_is_wrapped_and_labeled():
    ev = me.event_for(date(2023, 3, 10))
    out = me.hover_text(ev, "RO")
    assert out.startswith("<b>Financiar</b><br>") and "Silicon Valley Bank" in out
    assert all(len(line) <= 62 for line in out.split("<br>")[1:])


def _series(values, start=datetime(2027, 1, 1, 22)):
    return [(start + timedelta(days=i), float(v), "neutral") for i, v in enumerate(values)]


def test_detect_drops_finds_peak_and_trough():
    pts = _series([60, 62, 70, 66, 55, 40, 30, 28, 29, 35, 50, 55])
    (peak_dt, peak, low_dt, low), = me.detect_drops(pts)
    assert (peak, low) == (70.0, 28.0) and (low_dt - peak_dt).days == 5


def test_detect_drops_ignores_small_or_shallow_falls():
    assert me.detect_drops(_series([60, 55, 50, 45, 42, 45, 50])) == []        # doar 18 puncte
    assert me.detect_drops(_series([90, 80, 70, 60, 58, 60, 70])) == []        # minimul 58 nu e frica


def test_drop_reasons_adds_headlines_for_unexplained_drops():
    pts = _series([60, 62, 70, 66, 55, 40, 30, 28, 29, 35, 50, 55])
    calls = []

    def fake(start, end):
        calls.append((start, end))
        return [("Stocks tumble on test news", "https://example.com/1")]
    out = ms.drop_reasons(pts, "EN", headlines=fake)
    auto = [r for r in out if r["auto"]]
    assert calls == [(date(2027, 1, 3), date(2027, 1, 8))]
    assert len(auto) == 1 and "Stocks tumble on test news" in auto[0]["hover"]
    assert len([r for r in out if not r["auto"]]) == len(me.EVENTS)


def test_drop_reasons_skips_headlines_when_explained():
    pts = _series([60, 62, 70, 66, 55, 40, 30, 28, 29], start=datetime(2025, 3, 28, 22))  # in fereastra aprilie 2025
    out = ms.drop_reasons(pts, "RO", headlines=lambda s, e: pytest.fail("nu trebuie cautate titluri"))
    assert not any(r["auto"] for r in out)


def test_history_figure_shows_reason_in_hover_on_each_day():
    now = datetime(2025, 4, 30, 12)
    pts = _points(days=120, end=now)
    reason = {"start": date(2025, 4, 1), "end": date(2025, 4, 9), "hover": "<b>Trade</b><br>Tariffs"}
    fig = ms.history_figure(pts, "3M", now, reasons=[reason])
    shapes = [s for s in fig.layout.shapes if s.name == "reason"]
    assert len(shapes) == 1
    tr = [d for d in fig.data if d.name == ms.t("fear_greed.reason")]
    assert len(tr) == 1 and len(tr[0].x) == 9 and set(tr[0].customdata) == {"<b>Trade</b><br>Tariffs"}


def test_every_big_drop_in_the_2020_2026_sample_has_a_checked_reason():
    """Scaderile mari cunoscute pana la 3 decembrie 2026 au toate motiv verificat (fara titluri automate)."""
    peaks_and_troughs = [("2026-05-18", "2026-06-10"), ("2026-08-25", "2026-09-16"), ("2025-04-01", "2025-04-08")]
    for a, b in peaks_and_troughs:
        assert me.event_for(date.fromisoformat(a)) and me.event_for(date.fromisoformat(b))


# ---- VSTOXX
def test_parse_vstoxx_reads_stoxx_file_from_start_date():
    text = ("Date;Symbol;Indexvalue\r\n04.01.1999;V2TX;18.2033\r\n31.07.2020;V2TX;26.1\r\n"
            "03.08.2020;V2TX;25.5\r\nstricat;V2TX;x\r\n02.12.2026;V2TX;17.3822\r\n")
    out = ms.parse_vstoxx(text)
    assert out == [(datetime(2020, 8, 3), 25.5), (datetime(2026, 12, 2), 17.3822)]


def test_history_figure_vstoxx_shares_the_0_100_axis():
    now = datetime(2026, 12, 3, 12)
    pts = _points()
    vx = [(now - timedelta(days=900 - i), 15.0 + (i % 30)) for i in range(901)]
    fig = ms.history_figure(pts, "1Y", now, vstoxx=vx)
    tr = [d for d in fig.data if d.name == "VSTOXX"]
    assert len(tr) == 1 and tr[0].yaxis in (None, "y") and tr[0].line.dash is None
    assert tr[0].line.color == ms.VSTOXX_COLOR != ms.VIX_COLOR
    assert list(fig.layout.yaxis.range) == [0, 100] and fig.layout.showlegend
    assert min(tr[0].x) >= now - timedelta(days=365)          # fara tragere: doar perioada aleasa


# ---- VIX si termometrul VSTOXX
def test_history_figure_vix_line_on_0_100_axis():
    now = datetime(2026, 12, 3, 12)
    vix = [(now - timedelta(days=300 - i), 14.0 + (i % 25)) for i in range(301)]
    fig = ms.history_figure(_points(), "1Y", now, vix=vix)
    tr = [d for d in fig.data if d.name == "VIX"]
    assert len(tr) == 1 and tr[0].yaxis in (None, "y") and tr[0].line.color == ms.VIX_COLOR


@pytest.mark.parametrize("value,zone", [(12, "very_calm"), (17.4, "calm"), (22, "normal"), (30, "tense"), (48, "panic")])
def test_vol_zone(value, zone):
    assert ms.vol_zone(value) == zone


def test_vstoxx_gauge_html_marker_zone_and_link():
    out = ms.vstoxx_gauge_html(17.38, datetime(2026, 12, 2))
    assert "17.4" in out and "02.12.2026" in out and 'href="?page=fear_greed" target="_self"' in out
    assert "left: 21.09%" in out                                    # (17.38-10)/(45-10)
    assert "?page=fear_greed" not in ms.vstoxx_gauge_html(17.38, datetime(2026, 12, 2), link=False)
    assert "left: 100.00%" in ms.vstoxx_gauge_html(80, datetime(2026, 12, 2))   # peste scala: la capat


def test_main_page_shows_both_gauges(monkeypatch):
    from streamlit.testing.v1 import AppTest
    SHOWN_HTML.clear()
    monkeypatch.setattr(ms.st, "html", lambda body, **kw: SHOWN_HTML.append(body))
    _fake_eu(monkeypatch, [(datetime(2026, 12, 2), 31.7), (datetime(2026, 12, 3), 35.1)])
    at = AppTest.from_function(_main_gauges_app).run(timeout=30)
    assert not at.exception
    assert any("Fear &amp; Greed" in h for h in SHOWN_HTML) and any("VSTOXX" in h and "17.4" in h for h in SHOWN_HTML)
    vix = [h for h in SHOWN_HTML if ">VIX · " in h]
    assert len(vix) == 1 and "19.0" in vix[0] and "03.12.2026" in vix[0] and "cboe.com" in vix[0]
    assert all('href="?page=fear_greed"' in h for h in SHOWN_HTML)          # toate deschid istoricul
    eu_html = [h for h in SHOWN_HTML if "gr-eu-fg" in h]
    assert len(eu_html) == 1 and ">35<" in eu_html[0] and "03.12.2026" in eu_html[0] and len(SHOWN_HTML) == 4


def test_legend_stays_visible_with_a_single_line():
    fig = ms.history_figure(_points(), "1Y", datetime(2026, 12, 3, 12))
    assert len(fig.data) == 1 and fig.layout.showlegend is True and fig.data[0].name == "Fear & Greed"


@pytest.mark.parametrize("score,rating", [(3, "extreme fear"), (35, "fear"), (50, "neutral"), (60, "greed"), (90, "extreme greed")])
def test_rating_for_uses_cnn_thresholds(score, rating):
    assert ms.rating_for(score) == rating


def test_history_figure_eu_line():
    now = datetime(2026, 12, 3, 12)
    eu_pts = [(now - timedelta(days=300 - i), float(20 + i % 50)) for i in range(301)]
    fig = ms.history_figure(_points(), "1Y", now, eu=eu_pts)
    tr = [d for d in fig.data if d.name == ms.t("eu_fg.line")]
    assert len(tr) == 1 and tr[0].line.color == ms.EU_COLOR


def test_eu_gauge_without_data_only_says_it_is_computing(monkeypatch):
    import eu_sentiment
    shown = []
    monkeypatch.setattr(eu_sentiment, "history", lambda: [])
    monkeypatch.setattr(eu_sentiment, "start_refresh_background",
                        lambda: pytest.fail("pagina nu porneste calculul; il porneste schedulerul de fundal"))
    monkeypatch.setattr(ms.st, "caption", lambda text, **kw: shown.append(text))
    ms.render_eu_gauge()
    assert len(shown) == 1 and ms.t("eu_fg.computing") in shown[0]


# ---- motivele europene
def test_eu_events_are_marked_and_take_precedence():
    assert all(ev["region"] == "eu" for ev in me.EVENTS_EU) and all(ev["region"] == "us" for ev in me.EVENTS)
    assert "Macron" in me.event_for(date(2024, 6, 12), "eu")["EN"]
    assert me.event_for(date(2024, 6, 12)) is None                        # in SUA nu a fost o scadere atunci
    assert "Ukraine" in me.event_for(date(2022, 3, 1), "eu")["EN"]       # cauza globala: motivul din EVENTS
    assert "Stellantis" in me.event_for(date(2024, 11, 26), "eu")["EN"]  # Europa: tarife, nu decizia Fed
    assert me.kinds_label(me.event_for(date(2024, 6, 12), "eu"), "RO") == "Europa: Politic"


def test_drop_reasons_for_europe():
    calls = []
    pts = _series([60, 62, 70, 66, 55, 40, 30, 28, 29, 35, 50, 55])                            # 2027: fara motiv
    pts += _series([45, 44, 40, 30, 20, 10, 5, 4, 8, 15, 30], start=datetime(2022, 2, 18, 22))  # Ucraina
    pts.sort()
    out = ms.drop_reasons(pts, "EN", headlines=lambda s, e: calls.append((s, e)) or [("European stocks slide", "https://x")],
                          region="eu")
    assert all(r["host"] == "eu" for r in out)
    assert len([r for r in out if not r["auto"]]) == len(me.EVENTS_EU) + 1                     # + invazia (globala)
    auto = [r for r in out if r["auto"]]
    assert len(auto) == 1 and calls == [(date(2027, 1, 3), date(2027, 1, 8))] and auto[0]["kinds"] == "Europe"


def test_eu_reasons_sit_on_the_eu_line_only_when_it_is_shown():
    now = datetime(2025, 4, 30, 12)
    pts = _points(days=120, end=now)
    eu_pts = [(p[0], p[1] / 2) for p in pts]
    reason = {"start": date(2025, 4, 1), "end": date(2025, 4, 9), "hover": "<b>Europe</b>", "host": "eu"}
    fig = ms.history_figure(pts, "3M", now, reasons=[reason])
    assert not [s for s in fig.layout.shapes if s.name == "reason_eu"]          # fara linia europeana: nimic
    fig = ms.history_figure(pts, "3M", now, reasons=[reason], eu=eu_pts)
    assert len([s for s in fig.layout.shapes if s.name == "reason_eu"]) == 1
    tr = [d for d in fig.data if d.name == ms.t("eu_fg.reason")]
    assert len(tr) == 1 and list(tr[0].y) == [p[1] for p in eu_pts if datetime(2025, 4, 1) <= p[0] < datetime(2025, 4, 10)]


def test_history_figure_without_us_line():
    now = datetime(2025, 4, 30, 12)
    pts = _points(days=120, end=now)
    eu_pts = [(p[0], p[1] / 2) for p in pts]
    us_reason = {"start": date(2025, 4, 1), "end": date(2025, 4, 9), "hover": "US"}
    eu_reason = {"start": date(2025, 4, 1), "end": date(2025, 4, 9), "hover": "EU", "host": "eu"}
    fig = ms.history_figure(pts, "3M", now, reasons=[us_reason, eu_reason], eu=eu_pts, show_us=False)
    names = [d.name for d in fig.data]
    assert "Fear & Greed" not in names and ms.t("eu_fg.line") in names
    assert not [s for s in fig.layout.shapes if s.name == "reason"] and [s for s in fig.layout.shapes if s.name == "reason_eu"]
    assert fig.layout.xaxis.range[1] == now                                   # axa timpului ramane


def test_toggle_colors_match_the_chart_lines():
    css = ms.toggle_colors_css()
    for key, color in (("fg_us", ms.US_COLOR), ("fg_sp500", ms.SP500_COLOR), ("fg_vstoxx", ms.VSTOXX_COLOR),
                       ("fg_eu", ms.EU_COLOR), ("fg_vix", ms.VIX_COLOR)):
        assert f".st-key-{key} [data-testid=\"stWidgetLabel\"] p {{ color: {color}" in css
        assert f".st-key-{key} label[data-testid=\"stCheckbox\"][data-selected]" in css
    assert len({ms.US_COLOR, ms.SP500_COLOR, ms.VSTOXX_COLOR, ms.EU_COLOR, ms.VIX_COLOR}) == 5   # culori diferite
    fig = ms.history_figure(_points(), "1Y", datetime(2026, 12, 3, 12))
    assert fig.data[0].line.color == ms.US_COLOR


def test_unique_reasons_lists_a_global_reason_once():
    us = ms.drop_reasons(_series([45, 44, 40, 30, 20, 10, 5, 4, 8, 15, 30], start=datetime(2022, 2, 18, 22)), "RO",
                         headlines=lambda s, e: [])
    eu_part = ms.drop_reasons([(d, v, "") for d, v, _r in _series([45, 44, 40, 30, 20, 10, 5, 4, 8, 15, 30],
                                                                       start=datetime(2022, 2, 18, 22))],
                              "RO", headlines=lambda s, e: [], region="eu")
    both = sorted(us + eu_part, key=lambda r: r["start"])
    out = ms.unique_reasons(both, "RO")
    ukraine = [r for r in out if r["text"].startswith("Invazia Rusiei")]
    assert len(ukraine) == 1 and ukraine[0]["kinds"].endswith("(SUA și Europa)")
    assert len(out) == len({(r["start"], r["end"], r["src"]) for r in both})
    assert all(not r["kinds"].endswith(")") for r in out if r["kinds"].startswith("Europa:"))   # EVENTS_EU neschimbate
    only_eu = ms.unique_reasons([r for r in eu_part if r["text"].startswith("Invazia Rusiei")], "RO")
    assert only_eu[0]["kinds"].endswith("(Europa)")


def test_zone_forward_returns_groups_by_zone():
    start = datetime(2021, 1, 1)
    days = [start + timedelta(days=i) for i in range(600)]
    prices = [(d, 100.0 * (1.001 ** i)) for i, d in enumerate(days)]                 # creste constant
    fg = [(d, 10.0 if i % 2 else 80.0, "") for i, d in enumerate(days)]              # alternanta frica/lacomie
    rows, summary = ms.zone_forward_returns(fg, prices, horizon=100)
    assert [r["zone"] for r in rows] == ["extreme fear", "extreme greed"]
    assert summary["days"] == 500 and sum(r["days"] for r in rows) == 500             # ultimele 100 nu au viitor
    expected = 1.001 ** 100 - 1
    assert all(abs(r["mean"] - expected) < 1e-9 and r["positive"] == 1.0 for r in rows)


def test_zone_forward_returns_without_enough_data():
    assert ms.zone_forward_returns([], [(datetime(2021, 1, 1), 1.0)]) == ([], None)
    few = [(datetime(2021, 1, 1) + timedelta(days=i), 1.0) for i in range(10)]
    assert ms.zone_forward_returns([(few[0][0], 50.0)], few) == ([], None)


# ---- anunturile de frica extrema de pe pagina principala
def _fear_now(days_in_fear, n=700):
    start = datetime(2024, 1, 1)
    vals = [60.0] * (n - days_in_fear) + [15.0] * days_in_fear
    fg = [(start + timedelta(days=i), v) for i, v in enumerate(vals)]
    px = [(start + timedelta(days=i), 100.0 + (i % 50)) for i in range(n)]
    return fg, px


@pytest.mark.parametrize("days,key", [(2, "fg_alert.next_second"), (8, "fg_alert.next_third_short"),
                                      (12, "fg_alert.next_third_long"), (25, "fg_alert.long_episode")])
def test_fear_alert_suggests_the_next_tranche(days, key):
    fg, px = _fear_now(days)
    level, text, cur = ms.fear_alert("us", fg, px, [(fg[-1][0], 35.0)], "RO")
    assert level == "extreme" and cur["days"] == days and f"ziua {days} de frică extremă" in text
    assert ms.t(key, day=6, long=10, third=16) in text
    assert "VIX este 35, peste 30" in text and ms.t("fg_alert.not_advice") in text


def test_fear_alert_none_outside_extreme_fear():
    fg, px = _fear_now(0)
    assert ms.fear_alert("eu", fg, px, [], "RO") is None


def _alerts_app():
    import market_sentiment as m
    m.render_fear_alerts()


def test_main_page_alert_shows_until_seen(monkeypatch):
    from streamlit.testing.v1 import AppTest
    import eu_sentiment
    import lang_prefs
    fg, px = _fear_now(3)
    prefs = {}
    monkeypatch.setattr(ms, "load_history", lambda: [(d, v, "extreme fear") for d, v in fg])
    monkeypatch.setattr(eu_sentiment, "history", lambda: [(d, 60.0) for d, _v in fg])   # Europa calma
    for name in ("load_sp500", "load_stoxx50"):
        monkeypatch.setattr(ms, name, lambda: px)
    monkeypatch.setattr(ms, "load_vix", lambda: [(fg[-1][0], 22.0)])
    monkeypatch.setattr(ms, "load_vstoxx", lambda: [(fg[-1][0], 18.0)])
    monkeypatch.setattr(lang_prefs, "load_pref", lambda k: prefs.get(k))
    monkeypatch.setattr(lang_prefs, "save_pref", lambda k, v: prefs.__setitem__(k, v))
    at = AppTest.from_function(_alerts_app).run(timeout=30)
    assert not at.exception
    alerts = [m for m in at.markdown if "gr-fg-alert" in m.value]
    assert len(alerts) == 1 and "bursa americană" in alerts[0].value and "?page=fear_greed" in alerts[0].value
    at.button[0].click().run(timeout=30)
    assert prefs == {"fg_alert_seen_us_extreme": str(fg[-3][0].date())}
    assert not [m for m in at.markdown if "gr-fg-alert" in m.value]                # ascuns pana la episodul urmator


def test_fear_level_alert_has_history_but_no_tranches():
    start = datetime(2024, 1, 1)
    vals = [60.0] * 690 + [35.0] * 4
    fg = [(start + timedelta(days=i), v) for i, v in enumerate(vals)]
    px = [(start + timedelta(days=i), 100.0 + (i % 50)) for i in range(len(vals))]
    level, text, cur = ms.fear_alert("eu", fg, px, [], "EN")
    assert level == "fear" and "European markets are in fear" in text and "day 4 of fear" in text
    assert ms.t("fg_alert.fear_step", _lang="EN") in text and "tranche 1" not in text
    assert cur["fear_start"] == cur["start"]


@pytest.mark.parametrize("vals,key", [([60, 60, 60], "plan.now_none"), ([60, 40, 38], "plan.now_fear"),
                                      ([60, 40, 20, 18], "plan.now_extreme_1"), ([60] + [20] * 8, "plan.now_extreme_2"),
                                      ([60] + [20] * 12, "plan.now_extreme_3"), ([60] + [20] * 20, "plan.now_extreme_4")])
def test_plan_status_follows_the_steps(vals, key):
    import fear_episodes as fe
    pts = [(datetime(2026, 1, 1) + timedelta(days=i), float(v)) for i, v in enumerate(vals)]
    _level, cur = fe.market_level(pts)
    kw = {} if cur is None else {"start": f"{cur['start']:%d.%m.%Y}", "day": cur["days"]}
    assert ms.plan_status("SUA", pts, "RO") == ms.t(key, _lang="RO", market="SUA", **kw)


def test_guidance_says_invest_monthly_and_extra_money_at_once():
    body = ms.t("plan.body", _lang="RO")
    assert "Investiția lunară, integral" in body and "investește-i deodată" in body
    for key in ("fg_alert.fear_step", "fg_alert.next_second", "fg_alert.next_third_short", "fg_alert.next_third_long",
                "fg_alert.long_episode", "plan.now_fear", "plan.now_extreme_1"):
        assert "rezervă" not in ms.t(key, _lang="RO", day=6, long=10, third=16, market="SUA", start="x")
    assert "bani în plus" in ms.t("fg_alert.fear_step", _lang="RO")


def test_alert_title_has_the_date_of_the_value():
    fg, px = _fear_now(3)
    _level, text, _cur = ms.fear_alert("us", fg, px, [], "RO")
    assert f"pe {fg[-1][0]:%d.%m.%Y}, ziua 3" in text


def test_fear_alert_says_when_extreme_fear_ended():
    start = datetime(2024, 1, 1)
    vals = [60.0] * 690 + [35.0, 20.0, 15.0, 18.0, 31.0, 40.0]
    fg = [(start + timedelta(days=i), v) for i, v in enumerate(vals)]
    px = [(start + timedelta(days=i), 100.0 + (i % 50)) for i in range(len(vals))]
    level, text, _cur = ms.fear_alert("eu", fg, px, [], "RO")
    assert level == "fear" and f"ultima zi sub 25 a fost {fg[-3][0]:%d.%m.%Y}" in text
    assert "minimul indicelui: 15" in text and "a urcat la 40" in text


def test_exit_alert_text():
    start = datetime(2024, 1, 1)
    vals = [60.0, 40.0, 30.0, 20.0, 38.0, 50.0]
    fg = [(start + timedelta(days=i), v) for i, v in enumerate(vals)]
    text, ext = ms.exit_alert("eu", fg, "RO")
    assert "Bursele europene au ieșit din zona de frică" in text and f"50 pe {fg[-1][0]:%d.%m.%Y}" in text
    assert "4 zile" in text and "minimul indicelui a fost 20" in text and ext["since"] == 1
    assert ms.exit_alert("eu", fg[:5], "RO") is None


@pytest.mark.parametrize("calm_days,shown", [(2, True), (8, False)])
def test_main_page_shows_a_recent_exit(monkeypatch, calm_days, shown):
    from streamlit.testing.v1 import AppTest
    import eu_sentiment
    import lang_prefs
    start = datetime(2024, 1, 1)
    vals = [60.0] * 50 + [35.0] * 10 + [55.0] * calm_days
    fg = [(start + timedelta(days=i), v) for i, v in enumerate(vals)]
    prefs = {}
    monkeypatch.setattr(ms, "load_history", lambda: [(d, 60.0, "greed") for d, _v in fg])     # SUA calma
    monkeypatch.setattr(eu_sentiment, "history", lambda: fg)
    monkeypatch.setattr(lang_prefs, "load_pref", lambda k: prefs.get(k))
    monkeypatch.setattr(lang_prefs, "save_pref", lambda k, v: prefs.__setitem__(k, v))
    at = AppTest.from_function(_alerts_app).run(timeout=30)
    assert not at.exception
    alerts = [m for m in at.markdown if "gr-fg-alert" in m.value]
    assert len(alerts) == (1 if shown else 0)
    if shown:
        assert "au ieșit din zona de frică" in alerts[0].value
        at.button[0].click().run(timeout=30)
        assert prefs == {"fg_alert_seen_eu_exit": str(fg[50][0].date())}
        assert not [m for m in at.markdown if "gr-fg-alert" in m.value]
