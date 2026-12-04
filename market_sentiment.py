"""CNN's US stock market sentiment indicator."""
import csv
from datetime import date, datetime, timedelta, timezone
from io import StringIO

import requests
import streamlit as st

from i18n import t

_SOURCE = "https://www.cnn.com/markets/fear-and-greed"
_LIVE = "https://production.dataviz.cnn.io/index/fearandgreed/graphdata"
_CNN_HEADERS = {
    "User-Agent": "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36",
    "Accept": "application/json, text/plain, */*",
    "Accept-Language": "en-US,en;q=0.9",
    "Referer": "https://www.cnn.com/",
    "Origin": "https://www.cnn.com",
}
_REFRESH_SECONDS = 60
_ARCHIVE = "https://raw.githubusercontent.com/whit3rabbit/fear-greed-data/main/datasets/cnn_fear_greed.csv"
_RATINGS = {"extreme fear", "fear", "neutral", "greed", "extreme greed"}


def _load_live():
    try:
        response = requests.get(_LIVE, headers=_CNN_HEADERS, timeout=3)
        response.raise_for_status()
        reading = response.json()["fear_and_greed"]
        score = float(reading["score"])
        rating = reading["rating"].strip().lower()
        updated = datetime.fromisoformat(reading["timestamp"])
        if 0 <= score <= 100 and rating in _RATINGS and updated.tzinfo is not None:
            return score, rating, updated
    except (requests.RequestException, AttributeError, KeyError, TypeError, ValueError):
        pass
    return None


def _archive_rows(timeout=3):
    """[(date, score, rating)] valide din arhiva CSV, in ordinea fisierului; [] la eroare."""
    try:
        response = requests.get(_ARCHIVE, timeout=timeout)
        response.raise_for_status()
        out = []
        for row in csv.DictReader(StringIO(response.text)):
            try:
                day = date.fromisoformat(row["Date"])
                score = float(row["Fear Greed"])
                rating = row["Rating"].strip().lower()
            except (AttributeError, KeyError, TypeError, ValueError):
                continue
            if 0 <= score <= 100 and rating in _RATINGS:
                out.append((day, score, rating))
        return out
    except (requests.RequestException, csv.Error):
        return []


@st.cache_data(ttl=900, show_spinner=False)
def _load_archive():
    rows = _archive_rows()
    if not rows:
        return None
    day, score, rating = max(rows, key=lambda row: row[0])
    return score, rating, day


# Istoricul CNN incepe in 2020; ce data de start accepta variaza, asa ca se incearca pe rand.
_HISTORY_STARTS = ("2020-09-01", "2021-01-01", "")


def _cnn_history():
    """[(datetime local fara fus, score, rating)] din graficul CNN (zilnic + valoarea de acum); [] la eroare."""
    for start in _HISTORY_STARTS:
        url = f"{_LIVE}/{start}" if start else _LIVE
        try:
            response = requests.get(url, headers=_CNN_HEADERS, timeout=10)
            response.raise_for_status()
            data = response.json()["fear_and_greed_historical"]["data"]
        except (requests.RequestException, KeyError, TypeError, ValueError):
            continue
        out = []
        for point in data:
            try:
                when = datetime.fromtimestamp(float(point["x"]) / 1000, tz=timezone.utc).astimezone().replace(tzinfo=None)
                score = float(point["y"])
                rating = str(point.get("rating", "")).strip().lower()
            except (KeyError, TypeError, ValueError, OverflowError, OSError):
                continue
            if 0 <= score <= 100 and rating in _RATINGS:
                out.append((when, score, rating))
        if out:
            return out
    return []


def merge_history(archive_rows, cnn_rows):
    """Un punct pe zi, cel mai vechi primul: arhiva completeaza zilele, CNN are prioritate in aceeasi zi."""
    by_day = {day: (datetime(day.year, day.month, day.day), score, rating) for day, score, rating in archive_rows}
    for when, score, rating in cnn_rows:
        by_day[when.date()] = (when, score, rating)
    return [by_day[d] for d in sorted(by_day)]


@st.cache_data(ttl=3600, show_spinner=False)
def load_history():
    """Toate valorile disponibile ale indicelui (din septembrie 2020), una pe zi, cea mai veche prima."""
    return merge_history(_archive_rows(timeout=10), _cnn_history())


@st.cache_data(ttl=_REFRESH_SECONDS, show_spinner=False)
def load_fear_and_greed():
    return _load_live() or _load_archive()


HISTORY_PAGE = "fear_greed"  # ?page=fear_greed: graficul cu tot istoricul


@st.fragment(run_every=_REFRESH_SECONDS)
def render_fear_and_greed(link=True):
    """Termometrul; link=True: un clic pe el deschide pagina cu istoricul."""
    reading = load_fear_and_greed()
    source = f"[CNN Fear & Greed Index]({_SOURCE})"
    if reading is None:
        st.caption(f"{source} · {t('fear_greed.unavailable')}")
        return

    score, rating, updated = reading
    sentiment = t(f"fear_greed.{rating}")
    if isinstance(updated, datetime):
        reading_date = t("fear_greed.updated", date=updated.astimezone().strftime("%d.%m.%Y %H:%M %Z"))
    else:
        reading_date = t("fear_greed.archive", date=updated.strftime("%d.%m.%Y"))
    if link:
        open_tag = (f'<a class="gr-fear-greed-open" href="?page={HISTORY_PAGE}" target="_self" '
                    f'title="{t("fear_greed.open_history")}">')
        close_tag = "</a>"
        footer_right = f"{reading_date} · {t('fear_greed.history_link')}"
    else:
        open_tag = close_tag = ""
        footer_right = reading_date
    st.html(f"""
        <style>
          .gr-fear-greed {{
            box-sizing: border-box;
            max-width: 30rem;
            padding: .75rem 1rem;
            border: 1px solid color-mix(in srgb, currentColor 20%, transparent);
            border-radius: .75rem;
            margin-bottom: .25rem;
          }}
          .gr-fear-greed-header, .gr-fear-greed-footer {{
            display: flex;
            justify-content: space-between;
            align-items: baseline;
            flex-wrap: wrap;
            gap: .25rem .75rem;
          }}
          .gr-fear-greed-header a {{ font-weight: 600; }}
          .gr-fear-greed-score {{ font-size: 1.35rem; font-weight: 700; line-height: 1; }}
          .gr-fear-greed-score small {{ font-size: .8rem; font-weight: 500; }}
          .gr-fear-greed-track {{
            position: relative;
            height: .55rem;
            margin: .7rem .25rem .5rem;
            border-radius: .35rem;
            background: linear-gradient(to right,
              #db555c 0% 25%, #e88b55 25% 45%, #e3bd58 45% 55%,
              #8cb978 55% 75%, #3c9b74 75% 100%);
          }}
          .gr-fear-greed-marker {{
            position: absolute;
            top: 50%;
            width: .85rem;
            height: .85rem;
            border: 2px solid currentColor;
            border-radius: 50%;
            background: var(--st-background-color, var(--background-color, #fff));
            transform: translate(-50%, -50%);
          }}
          .gr-fear-greed-footer {{ font-size: .8rem; }}
          a.gr-fear-greed-open {{ display: block; color: inherit; text-decoration: none; border-radius: .5rem; }}
          a.gr-fear-greed-open:hover .gr-fear-greed-footer span:last-child {{ text-decoration: underline; }}
          a.gr-fear-greed-open:focus-visible {{ outline: 2px solid currentColor; outline-offset: 2px; }}
        </style>
        <div class="gr-fear-greed">
          <div class="gr-fear-greed-header">
            <a href="{_SOURCE}" target="_blank" rel="noopener noreferrer">CNN Fear &amp; Greed Index</a>
            <span class="gr-fear-greed-score">{score:.0f}<small> / 100</small></span>
          </div>
          {open_tag}
          <div class="gr-fear-greed-track" aria-hidden="true">
            <span class="gr-fear-greed-marker" style="left: {score:.2f}%"></span>
          </div>
          <div class="gr-fear-greed-footer">
            <strong>{sentiment}</strong><span>{footer_right}</span>
          </div>
          {close_tag}
        </div>
    """)


# Termometrul VSTOXX: scala 10-45 (valorile obisnuite), zone de volatilitate de la verde (calm) la rosu (panica)
VOL_SCALE = (10.0, 45.0)
VOL_ZONES = ((15, "very_calm", "#3c9b74"), (20, "calm", "#8cb978"), (25, "normal", "#e3bd58"),
             (35, "tense", "#e88b55"), (None, "panic", "#db555c"))


def vol_zone(value):
    """Cheia zonei de volatilitate (very_calm ... panic) pentru o valoare VSTOXX/VIX."""
    for limit, key, _c in VOL_ZONES:
        if limit is None or value < limit:
            return key
    return "panic"


def _vol_gradient():
    lo, hi = VOL_SCALE
    stops, prev = [], 0.0
    for limit, _k, color in VOL_ZONES:
        end = 100.0 if limit is None else (limit - lo) / (hi - lo) * 100
        stops.append(f"{color} {prev:.1f}% {end:.1f}%")
        prev = end
    return ", ".join(stops)


def vstoxx_gauge_html(value, day, link=True):
    """HTML-ul termometrului VSTOXX (acelasi aspect ca Fear & Greed); link: clic -> pagina cu istoricul."""
    return vol_gauge_html("VSTOXX", t("vstoxx.subtitle"), _VSTOXX_SOURCE, t("fear_greed.vstoxx_help"),
                          value, day, link)


def vix_gauge_html(value, day, link=True):
    """HTML-ul termometrului VIX (aceleasi zone de volatilitate ca VSTOXX)."""
    return vol_gauge_html("VIX", t("vix.subtitle"), _VIX_SOURCE, t("fear_greed.vix_help"), value, day, link)


def vol_gauge_html(name, subtitle, source, help_text, value, day, link=True):
    """Termometru de volatilitate (VSTOXX, VIX): scala VOL_SCALE, zonele VOL_ZONES; link: clic -> istoricul."""
    lo, hi = VOL_SCALE
    pos = min(max((value - lo) / (hi - lo) * 100, 0.0), 100.0)
    zone = t(f"vstoxx.{vol_zone(value)}")
    footer_right = t("vstoxx.close", date=f"{day:%d.%m.%Y}")
    open_tag = close_tag = ""
    if link:
        open_tag = (f'<a class="gr-fear-greed-open" href="?page={HISTORY_PAGE}" target="_self" '
                    f'title="{t("fear_greed.open_history")}">')
        close_tag = "</a>"
        footer_right += f" · {t('fear_greed.history_link')}"
    return f"""
        <style>
          .gr-vol {{ box-sizing: border-box; max-width: 30rem; padding: .75rem 1rem; margin-bottom: .25rem;
                     border: 1px solid color-mix(in srgb, currentColor 20%, transparent); border-radius: .75rem; }}
          .gr-vol-header, .gr-vol-footer {{ display: flex; justify-content: space-between; align-items: baseline;
                                            flex-wrap: wrap; gap: .25rem .75rem; }}
          .gr-vol-header a {{ font-weight: 600; }}
          .gr-vol-score {{ font-size: 1.35rem; font-weight: 700; line-height: 1; }}
          .gr-vol-track {{ position: relative; height: .55rem; margin: .7rem .25rem .5rem; border-radius: .35rem;
                           background: linear-gradient(to right, {_vol_gradient()}); }}
          .gr-vol-marker {{ position: absolute; top: 50%; width: .85rem; height: .85rem; border: 2px solid currentColor;
                            border-radius: 50%; background: var(--st-background-color, var(--background-color, #fff));
                            transform: translate(-50%, -50%); }}
          .gr-vol-footer {{ font-size: .8rem; }}
          a.gr-fear-greed-open {{ display: block; color: inherit; text-decoration: none; border-radius: .5rem; }}
          a.gr-fear-greed-open:hover .gr-vol-footer span:last-child {{ text-decoration: underline; }}
        </style>
        <div class="gr-vol">
          <div class="gr-vol-header">
            <a href="{source}" target="_blank" rel="noopener noreferrer"
               title="{help_text}">{name} · {subtitle}</a>
            <span class="gr-vol-score">{value:.1f}</span>
          </div>
          {open_tag}
          <div class="gr-vol-track" aria-hidden="true"><span class="gr-vol-marker" style="left: {pos:.2f}%"></span></div>
          <div class="gr-vol-footer"><strong>{zone}</strong><span>{footer_right}</span></div>
          {close_tag}
        </div>
    """


_VSTOXX_SOURCE = "https://www.stoxx.com/index/v2tx/"
_VIX_SOURCE = "https://www.cboe.com/tradable_products/vix/"


def render_vstoxx_gauge(link=True):
    """Termometrul VSTOXX (ultima inchidere din fisierul oficial STOXX)."""
    data = load_vstoxx()
    if not data:
        st.caption(f"VSTOXX · {t('fear_greed.vstoxx_missing')}")
        return
    day, value = data[-1]
    st.html(vstoxx_gauge_html(value, day, link=link))


def render_vix_gauge(link=True):
    """Termometrul VIX (ultima valoare zilnica de la Yahoo)."""
    data = load_vix()
    if not data:
        st.caption(f"VIX · {t('fear_greed.vix_missing')}")
        return
    day, value = data[-1]
    st.html(vix_gauge_html(value, day, link=link))


def rating_for(score):
    """Zona Fear & Greed (aceleasi praguri ca CNN) pentru o valoare 0-100."""
    for lo, hi, _c, rating in _ZONES:
        if score < hi:
            return rating
    return "extreme greed"


EU_COLOR = "#00897b"


def eu_gauge_html(score, day, link=True):
    """Termometrul Fear & Greed European estimat (acelasi aspect ca cel CNN)."""
    sentiment = t(f"fear_greed.{rating_for(score)}")
    footer_right = t("eu_fg.as_of", date=f"{day:%d.%m.%Y}")
    open_tag = close_tag = ""
    if link:
        open_tag = (f'<a class="gr-fear-greed-open" href="?page={HISTORY_PAGE}" target="_self" '
                    f'title="{t("fear_greed.open_history")}">')
        close_tag = "</a>"
        footer_right += f" · {t('fear_greed.history_link')}"
    gradient = ", ".join(f"{c} {lo}% {hi}%" for lo, hi, c, _r in _ZONES)
    return f"""
        <style>
          .gr-eu-fg {{ box-sizing: border-box; max-width: 30rem; padding: .75rem 1rem; margin-bottom: .25rem;
                       border: 1px solid color-mix(in srgb, currentColor 20%, transparent); border-radius: .75rem; }}
          .gr-eu-fg-header, .gr-eu-fg-footer {{ display: flex; justify-content: space-between; align-items: baseline;
                                                flex-wrap: wrap; gap: .25rem .75rem; }}
          .gr-eu-fg-header span:first-child {{ font-weight: 600; }}
          .gr-eu-fg-score {{ font-size: 1.35rem; font-weight: 700; line-height: 1; }}
          .gr-eu-fg-score small {{ font-size: .8rem; font-weight: 500; }}
          .gr-eu-fg-track {{ position: relative; height: .55rem; margin: .7rem .25rem .5rem; border-radius: .35rem;
                             background: linear-gradient(to right, {gradient}); }}
          .gr-eu-fg-marker {{ position: absolute; top: 50%; width: .85rem; height: .85rem; border: 2px solid currentColor;
                              border-radius: 50%; background: var(--st-background-color, var(--background-color, #fff));
                              transform: translate(-50%, -50%); }}
          .gr-eu-fg-footer {{ font-size: .8rem; }}
          a.gr-fear-greed-open {{ display: block; color: inherit; text-decoration: none; border-radius: .5rem; }}
          a.gr-fear-greed-open:hover .gr-eu-fg-footer span:last-child {{ text-decoration: underline; }}
        </style>
        <div class="gr-eu-fg">
          <div class="gr-eu-fg-header">
            <span title="{t('eu_fg.help')}">Fear &amp; Greed {t('eu_fg.europe')} <small>({t('eu_fg.estimated')})</small></span>
            <span class="gr-eu-fg-score">{score:.0f}<small> / 100</small></span>
          </div>
          {open_tag}
          <div class="gr-eu-fg-track" aria-hidden="true"><span class="gr-eu-fg-marker" style="left: {score:.2f}%"></span></div>
          <div class="gr-eu-fg-footer"><strong>{sentiment}</strong><span>{footer_right}</span></div>
          {close_tag}
        </div>
    """


def render_eu_gauge(link=True):
    """Termometrul Fear & Greed European (ultimul calcul din eu_sentiment). Calculul il porneste schedulerul de
    fundal (background.py), nu pagina: 54 de descarcari nu au ce cauta in randarea unei pagini."""
    import eu_sentiment
    hist = eu_sentiment.history()
    if not hist:
        st.caption(f"Fear & Greed {t('eu_fg.europe')} · {t('eu_fg.computing')}")
        return
    day, score = hist[-1]
    st.html(eu_gauge_html(score, day, link=link))


def render_market_gauges(link=True):
    """Fear & Greed SUA si Europa pe primul rand, VIX si VSTOXX pe al doilea (pe telefon unul sub altul);
    link: clic -> pagina cu istoricul."""
    import mobile
    rows = ((lambda: render_fear_and_greed(link=link), lambda: render_eu_gauge(link=link)),
            (lambda: render_vix_gauge(link=link), lambda: render_vstoxx_gauge(link=link)))
    if mobile.compact():
        for row in rows:
            for g in row:
                g()
        return
    for row in rows:
        for col, g in zip(st.columns(2), row):
            with col:
                g()


_ZONES = ((0, 25, "#db555c", "extreme fear"), (25, 45, "#e88b55", "fear"), (45, 55, "#e3bd58", "neutral"),
          (55, 75, "#8cb978", "greed"), (75, 100, "#3c9b74", "extreme greed"))
HISTORY_RANGES = ("1M", "3M", "6M", "YTD", "1Y", "3Y", "5Y", "Max")
HISTORY_RANGES_COMPACT = ("1M", "3M", "YTD", "1Y", "Max")
_RANGE_DAYS = {"1M": 30, "3M": 91, "6M": 182, "1Y": 365, "3Y": 3 * 365, "5Y": 5 * 365}


def range_start(choice, now):
    """Inceputul perioadei alese (None = tot istoricul)."""
    if choice == "YTD":
        return datetime(now.year, 1, 1)
    if choice in _RANGE_DAYS:
        import pandas as pd
        return (pd.Timestamp(now) - pd.Timedelta(days=_RANGE_DAYS[choice])).to_pydatetime()
    return None


def _yahoo_daily(symbol, start):
    """[(datetime local fara fus, inchidere)] zilnic de la Yahoo; [] la eroare (seriile sunt un plus pe grafic)."""
    try:
        import yfinance as yf
        from benchmark import to_local_naive
        closes = to_local_naive(yf.Ticker(symbol).history(start=start, interval="1d", timeout=10)["Close"])
        return [(ts.to_pydatetime(), float(v)) for ts, v in closes.items()]
    except Exception:
        return []


@st.cache_data(ttl=3600, show_spinner=False)
def load_sp500(start="2020-08-01"):
    """[(datetime local fara fus, inchidere)] zilnic pentru S&P 500 (^GSPC, in puncte); [] la eroare."""
    from benchmark import SYMBOL
    return _yahoo_daily(SYMBOL, start)


@st.cache_data(ttl=3600, show_spinner=False)
def load_stoxx50(start="2020-08-01"):
    """[(datetime local fara fus, inchidere)] zilnic pentru Euro Stoxx 50; [] la eroare."""
    return _yahoo_daily("^STOXX50E", start)


FORWARD_DAYS = 252   # un an de bursa


def zone_forward_returns(fg_points, prices, horizon=FORWARD_DAYS):
    """Ce a urmat dupa fiecare zona: pentru fiecare zi cu valoare Fear & Greed si pret, randamentul indicelui in
    urmatoarele `horizon` zile de bursa, grupat pe zonele CNN. fg_points: [(moment, valoare, ...)], prices:
    [(moment, pret)]. Intoarce (rows, summary): rows = [{"zone", "days", "mean", "positive", "worst"}] pentru
    zonele cu date, summary = {"days", "mean", "first", "last"}; ([], None) fara date suficiente."""
    import pandas as pd
    if not fg_points or len(prices) <= horizon:
        return [], None
    px = pd.Series({pd.Timestamp(p[0]).normalize(): float(p[1]) for p in prices}).sort_index()
    fwd = px.shift(-horizon) / px - 1
    fg = pd.Series({pd.Timestamp(p[0]).normalize(): float(p[1]) for p in fg_points}).sort_index()
    j = pd.concat([fg.rename("fg"), fwd.rename("fwd")], axis=1, join="inner").dropna()
    if j.empty:
        return [], None
    rows = []
    for lo, hi, _c, rating in _ZONES:
        s = j[(j.fg >= lo) & ((j.fg < hi) if hi < 100 else (j.fg <= hi))].fwd
        if len(s):
            rows.append({"zone": rating, "days": int(len(s)), "mean": float(s.mean()),
                         "positive": float((s > 0).mean()), "worst": float(s.min())})
    return rows, {"days": int(len(j)), "mean": float(j.fwd.mean()), "first": j.index[0], "last": j.index[-1]}


def render_zone_returns(us_points, eu_points):
    """Sectiunea de sub grafic: tabelele "ce a urmat dupa fiecare zona" pentru SUA si Europa."""
    import pandas as pd
    tables = ((t("fg_stats.us"), us_points, load_sp500()), (t("fg_stats.eu"), eu_points, load_stoxx50()))
    import mobile
    with st.expander(t("fg_stats.title")):
        st.caption(t("fg_stats.intro"))
        if st.session_state.get("fg_horizon") not in (1, 2, 3):
            st.session_state["fg_horizon"] = 1
        years = mobile.period_picker(t("fg_stats.horizon"), [1, 2, 3], key="fg_horizon",
                                     format_func=lambda y: t("fg_stats.years", n=y))
        for title, fg_points, prices in tables:
            rows, summary = zone_forward_returns(fg_points, prices, horizon=FORWARD_DAYS * years)
            st.markdown(f"**{title}**")
            if not rows:
                st.caption(t("fg_stats.no_data"))
                continue
            st.dataframe(pd.DataFrame([{
                t("fg_stats.col_zone"): t(f"fear_greed.{r['zone']}"),
                t("fg_stats.col_days"): r["days"],
                t("fg_stats.col_mean", n=years): f"{r['mean'] * 100:+.1f}%",
                t("fg_stats.col_positive"): f"{r['positive'] * 100:.0f}%",
                t("fg_stats.col_worst"): f"{r['worst'] * 100:+.1f}%",
            } for r in rows]), hide_index=True, width="stretch")
            st.caption(t("fg_stats.summary", n=summary["days"], a=f"{summary['first']:%d.%m.%Y}",
                         b=f"{summary['last']:%d.%m.%Y}", mean=f"{summary['mean'] * 100:+.1f}%", years=years))
        st.caption(t("fg_stats.caveat"))


ALERT_VOL = 30   # VIX / VSTOXX peste acest prag = panica confirmata si de volatilitate


def fear_alert(region, fg_points, prices, vol_points, lang_now=None):
    """Anuntul pentru o piata (region "us" sau "eu"): (nivel, text, episod) cand indicele e in frica (sub 45) sau
    in frica extrema (sub 25), altfel None. Textul are **bold** (pagina il face <b>, emailul il scoate).
    Statisticile vin din episoadele incheiate (fear_episodes) si se schimba singure in timp.
    lang_now: limba textului ("RO"/"EN"); implicit limba paginii (emailurile trimit limba utilizatorului)."""
    import fear_episodes as fe

    def tl(key, **kw):
        return t(key, _lang=lang_now, **kw) if lang_now else t(key, **kw)
    level, cur = fe.market_level(fg_points)
    if not level:
        return None
    fear_cur = fe.current_episode(fg_points, fe.FEAR)          # inceputul episodului de frica (sub 45)
    cur = dict(cur, fear_start=fear_cur["start"] if fear_cur else cur["start"])
    d = cur["days"]
    vol = ""
    if vol_points and vol_points[-1][1] > ALERT_VOL:
        vol = tl("fg_alert.vol", name="VIX" if region == "us" else "VSTOXX", value=f"{vol_points[-1][1]:.0f}",
                 limit=ALERT_VOL)
    title = tl(f"fg_alert.{level}_{region}", value=f"{cur['value']:.0f}", day=d, start=f"{cur['start']:%d.%m.%Y}",
               asof=f"{cur['date']:%d.%m.%Y}")
    if level == "fear":
        # frica extrema s-a incheiat in acest episod de frica: spunem cand si cat a urcat indicele de atunci
        ext = fe.last_exit(fg_points, fe.THRESHOLD)
        if ext and ext["end"] >= cur["fear_start"]:
            title += tl("fg_alert.extreme_ended", end=f"{ext['end']:%d.%m.%Y}", low=f"{ext['low']:.0f}",
                        value=f"{cur['value']:.0f}")
    if level == "extreme":
        _rows, s = fe.test_rule(fg_points, prices)
        if d < fe.SECOND:
            step = tl("fg_alert.next_second", day=fe.SECOND)
        elif d <= fe.LONG_EPISODE:
            step = tl("fg_alert.next_third_short", long=fe.LONG_EPISODE, third=fe.LONG_THIRD)
        elif d < fe.LONG_THIRD:
            step = tl("fg_alert.next_third_long", third=fe.LONG_THIRD)
        else:
            step = tl("fg_alert.long_episode")
        history = "" if not s else tl(
            "fg_alert.history", min_day=f"{s['median_min_day']:.0f}",
            rebound="–" if s["median_rebound"] is None else f"{s['median_rebound'] * 100:+.0f}%")
    else:
        _rows, s = fe.test_rule(fg_points, prices, threshold=fe.FEAR)
        step = tl("fg_alert.fear_step")
        history = "" if not s else tl(
            "fg_alert.fear_history", per_year=f"{s['episodes'] / s['years']:.0f}", days=f"{s['median_days']:.0f}",
            min_day=f"{s['median_min_day']:.0f}", first=f"{s['median_first_vs_low'] * 100:.1f}%",
            rebound="–" if s["median_rebound"] is None else f"{s['median_rebound'] * 100:+.0f}%")
    return level, title + vol + history + " " + step + " " + tl("fg_alert.not_advice"), cur


def market_alerts(lang_now=None):
    """Anunturile active acum, pentru pagina si pentru email: [(region, nivel, text, episod)]."""
    import eu_sentiment
    import fear_episodes as fe
    out = []
    markets = (("us", load_history(), load_sp500, load_vix),
               ("eu", [(d, v) for d, v in eu_sentiment.history()], load_stoxx50, load_vstoxx))
    for region, fg_points, prices, vol in markets:
        if not fe.market_level(fg_points)[0]:
            continue   # cazul obisnuit: fara frica nu se incarca nimic in plus
        try:
            res = fear_alert(region, fg_points, prices(), vol(), lang_now)
        except Exception:   # un anunt nu are voie sa strice pagina principala sau jobul de email
            res = None
        if res:
            out.append((region,) + res)
    return out


def exit_alert(region, fg_points, lang_now=None):
    """Anuntul "piata a iesit din zona de frica" (ultima valoare peste 45 dupa un episod de frica): (text, episod)
    sau None. episod = fear_episodes.last_exit (start, end, days, low, value, date, since)."""
    import fear_episodes as fe

    def tl(key, **kw):
        return t(key, _lang=lang_now, **kw) if lang_now else t(key, **kw)
    ext = fe.last_exit(fg_points, fe.FEAR)
    if not ext:
        return None
    text = tl(f"fg_alert.exit_{region}", value=f"{ext['value']:.0f}", asof=f"{ext['date']:%d.%m.%Y}",
              days=ext["days"], start=f"{ext['start']:%d.%m.%Y}", end=f"{ext['end']:%d.%m.%Y}", low=f"{ext['low']:.0f}")
    return text + tl("fg_alert.exit_note", gap=fe.GAP), ext


def market_exits(lang_now=None):
    """Pietele care nu mai sunt in frica, cu ultimul episod de frica incheiat: [(region, text, episod)].
    O piata fara date nu apare (emailul de iesire nu are voie sa plece dintr-o eroare de date)."""
    import eu_sentiment
    import fear_episodes as fe
    out = []
    for region, load in (("us", load_history), ("eu", lambda: [(d, v) for d, v in eu_sentiment.history()])):
        try:
            fg_points = [(p[0], p[1]) for p in load()]
            if not fg_points or fe.market_level(fg_points)[0]:
                continue
            res = exit_alert(region, fg_points, lang_now)
        except Exception:
            res = None
        if res:
            out.append((region,) + res)
    return out


def _alert_card(region, icon, text, seen_key, on_seen):
    """Un anunt pe pagina principala (culoarea pietei) cu butonul "Am vazut"."""
    import html
    import re
    color = {"us": US_COLOR, "eu": EU_COLOR}[region]
    r_, g_, b_ = (int(color[i:i + 2], 16) for i in (1, 3, 5))
    body = re.sub(r"\*\*(.+?)\*\*", r"<b>\1</b>", html.escape(text))
    body += f' · <a href="?page={HISTORY_PAGE}" target="_self">{html.escape(t("fg_alert.details"))} ›</a>'
    c1, c2 = st.columns([6, 1], vertical_alignment="center")
    c1.markdown(f'<div class="gr-fg-alert" style="background:rgba({r_},{g_},{b_},0.18);border-left:4px solid {color};'
                f'border-radius:0.5rem;padding:0.75rem 1rem;line-height:1.5">{icon} {body}</div>',
                unsafe_allow_html=True)
    if c2.button(t("alert.seen"), key=seen_key, width="stretch"):
        on_seen()
        st.rerun()


def render_fear_alerts():
    """Pagina principala: un anunt pe piata (SUA, Europa) cand indicele Fear & Greed e in frica sau frica extrema.
    "Am vazut" il ascunde pana la urmatorul episod sau pana la trecerea in frica extrema (preferinta per utilizator).
    Dupa iesirea din frica (peste 45) apare cateva zile de bursa (fear_episodes.GAP) anuntul de iesire."""
    import fear_episodes as fe
    from lang_prefs import load_pref, save_pref
    for region, level, text, cur in market_alerts():
        pref = f"fg_alert_seen_{region}_{level}"
        if load_pref(pref) == str(cur["start"]):
            continue
        _alert_card(region, "😨" if level == "extreme" else "😟", text, f"{pref}_{cur['start']}",
                    lambda p=pref, v=str(cur["start"]): save_pref(p, v))
    for region, text, ext in market_exits():
        pref = f"fg_alert_seen_{region}_exit"
        if ext["since"] > fe.GAP or load_pref(pref) == str(ext["start"]):
            continue
        _alert_card(region, "🙂", text, f"{pref}_{ext['start']}", lambda p=pref, v=str(ext["start"]): save_pref(p, v))


def plan_status(market, fg_points, lang_now=None):
    """Unde e o piata in planul de cumparare propus, ca text (vezi "plan.body")."""
    import fear_episodes as fe

    def tl(key, **kw):
        return t(key, _lang=lang_now, **kw) if lang_now else t(key, **kw)
    level, cur = fe.market_level(fg_points)
    if not level:
        return tl("plan.now_none", market=market)
    kw = {"market": market, "start": f"{cur['start']:%d.%m.%Y}", "day": cur["days"]}
    if level == "fear":
        return tl("plan.now_fear", **kw)
    d = cur["days"]
    if d < fe.SECOND:
        return tl("plan.now_extreme_1", **kw)
    if d <= fe.LONG_EPISODE:
        return tl("plan.now_extreme_2", **kw)
    if d < fe.LONG_THIRD:
        return tl("plan.now_extreme_3", **kw)
    return tl("plan.now_extreme_4", **kw)


@st.cache_data(ttl=3600, show_spinner=False)
def _plan_tests(fg_points, prices):
    """(testul strategiei cu rezerva, testul bonusului) pentru o piata; argumentele sunt tuple (cheie de cache)."""
    import plan_backtest as pb
    try:
        bt = pb.run(list(fg_points), list(prices), reserve_share=0.2, cash_rate=0.03)
    except Exception:
        bt = None
    try:
        bonus = pb.bonus_test(list(fg_points), list(prices))
    except Exception:
        bonus = None
    return bt, bonus


def render_buy_plan(us_points, eu_points):
    """Sectiunea de sub grafic: cum se folosesc termometrele (testat), cu testele recalculate din date."""
    import pandas as pd
    markets = ((t("fg_stats.us").split(":")[0], us_points, load_sp500()),
               (t("fg_stats.eu").split(":")[0], eu_points, load_stoxx50()))
    with st.expander(t("plan.title")):
        st.markdown(t("plan.body"))
        st.markdown(t("plan.now_title"))
        st.markdown("\n".join(f"- {plan_status(name, pts)}" for name, pts, _px in markets))
        results = [(name, *_plan_tests(tuple((p[0], p[1]) for p in pts), tuple(px))) for name, pts, px in markets
                   if pts and px]
        if any(bt for _n, bt, _b in results):
            st.markdown(t("plan.bt_title"))
            for name, bt, _b in results:
                if not bt:
                    continue
                d, p = bt["dca"], bt["plan"]
                st.markdown("- " + t("plan.bt_row", market=name, months=bt["months"], a=f"{bt['first']:%m.%Y}",
                                     b=f"{bt['last']:%m.%Y}", dca=f"{d['value']:,.0f}", dca_r=f"{d['xirr'] * 100:.2f}%",
                                     plan=f"{p['value']:,.0f}", plan_r=f"{p['xirr'] * 100:.2f}%",
                                     diff=f"{(p['value'] / d['value'] - 1) * 100:+.2f}%"))
        bonus_rows = [(name, b) for name, _bt, b in results if b]
        if bonus_rows:
            st.markdown(t("plan.bonus_title"))
            spreads = [s["months"] for s in bonus_rows[0][1]["spreads"]]
            st.dataframe(pd.DataFrame([{t("plan.bonus_col_market"): name,
                                        **{t("plan.bonus_col_spread", k=s["months"]): f"{s['lump_better'] * 100:.0f}%"
                                           for s in b["spreads"]}} for name, b in bonus_rows]),
                         hide_index=True, width="stretch")
            for name, b in bonus_rows:
                zones = ", ".join(f"{t('fear_greed.' + z['zone']).lower()} {z['lump_better'] * 100:.0f}%" for z in b["zones"])
                st.caption(t("plan.bonus_zones", market=name, zones=zones, k=b["zones"][0]["vs"] if b["zones"] else spreads[0]))
        st.caption(t("plan.caveat"))


def render_tranche_test(us_points, eu_points):
    """Sectiunea de sub grafic: episoadele de frica extrema si testul regulii celor trei transe (fear_episodes)."""
    import pandas as pd
    import fear_episodes as fe
    with st.expander(t("fg_tr.title")):
        st.caption(t("fg_tr.rule", second=fe.SECOND, long=fe.LONG_EPISODE, third=fe.LONG_THIRD))
        for title, fg_points, prices in ((t("fg_stats.us"), us_points, load_sp500()),
                                         (t("fg_stats.eu"), eu_points, load_stoxx50())):
            st.markdown(f"**{title}**")
            rows, s = fe.test_rule(fg_points, prices)
            if not rows:
                st.caption(t("fg_stats.no_data"))
                continue
            st.caption(t("fg_tr.summary", n=s["episodes"], per_year=f"{s['episodes'] / s['years']:.1f}",
                         days=f"{s['median_days']:.0f}", min_day=f"{s['median_min_day']:.0f}",
                         first=f"{s['median_first_vs_low'] * 100:.1f}%", rule=f"{s['median_rule_vs_low'] * 100:.1f}%",
                         diff=f"{s['median_rule_vs_first'] * 100:+.1f}%", better=f"{s['rule_better'] * 100:.0f}%",
                         best=f"{s['best'] * 100:+.1f}%", worst=f"{s['worst'] * 100:+.1f}%"))
            st.dataframe(pd.DataFrame([{
                t("fg_tr.col_start"): f"{r['start']:%d.%m.%Y}",
                t("fg_tr.col_days"): r["days"],
                t("fg_tr.col_min_day"): r["min_day"],
                t("fg_tr.col_drop"): f"{r['drop'] * 100:+.1f}%",
                t("fg_tr.col_first"): f"{r['first_vs_low'] * 100:+.1f}%",
                t("fg_tr.col_rule"): f"{r['rule_vs_low'] * 100:+.1f}%",
                t("fg_tr.col_diff"): f"{r['rule_vs_first'] * 100:+.1f}%",
                t("fg_tr.col_rebound"): "–" if r["rebound"] is None else f"{r['rebound'] * 100:+.1f}%",
            } for r in reversed(rows)]), hide_index=True, width="stretch")
        st.caption(t("fg_tr.conclusion"))


@st.cache_data(ttl=3600, show_spinner=False)
def load_vix(start="2020-08-01"):
    """[(datetime local fara fus, inchidere)] zilnic pentru VIX (volatilitatea asteptata a S&P 500); [] la eroare."""
    return _yahoo_daily("^VIX", start)


US_COLOR = "#4a6fa5"
SP500_COLOR = "#8e6bbf"
VSTOXX_COLOR = "#e08a00"
VIX_COLOR = "#c2185b"
_VSTOXX = "https://www.stoxx.com/document/Indices/Current/HistoricalData/h_v2tx.txt"


def parse_vstoxx(text, start=date(2020, 8, 1)):
    """[(datetime, valoare)] din fisierul STOXX "Date;Symbol;Indexvalue" (data dd.mm.yyyy), de la start."""
    out = []
    for line in text.splitlines():
        parts = line.strip().split(";")
        if len(parts) < 3:
            continue
        try:
            day = datetime.strptime(parts[0], "%d.%m.%Y")
            value = float(parts[2])
        except ValueError:  # antetul sau o linie stricata
            continue
        if day.date() >= start and 0 < value < 200:
            out.append((day, value))
    return sorted(out)


@st.cache_data(ttl=3600, show_spinner=False)
def load_vstoxx():
    """Istoricul zilnic VSTOXX (volatilitatea asteptata a Euro Stoxx 50) de la STOXX; [] la eroare."""
    try:
        response = requests.get(_VSTOXX, headers={"User-Agent": _CNN_HEADERS["User-Agent"]}, timeout=15)
        response.raise_for_status()
        return parse_vstoxx(response.text)
    except requests.RequestException:
        return []


def history_figure(points, choice, now, pan=False, sp500=None, reasons=None, vstoxx=None, vix=None, eu=None,
                   show_us=True):
    """Graficul Plotly al istoricului: linia indicelui peste benzile zonelor, axa Y 0-100, bara verticala la hover.
    pan: graficul primeste si datele dinainte de perioada aleasa (se poate trage in timp), dar se deschide pe ea.
    sp500: [(moment, pret)] desenat pe axa din dreapta (alte unitati decat 0-100).
    reasons: [{"start": date, "end": date, "hover": text}] scaderile explicate: zona gri pe grafic si motivul in
    popup pentru fiecare zi din interval.
    vstoxx: [(moment, valoare)] volatilitatea europeana, pe aceeasi axa 0-100 (valorile ei stau de regula intre 10 si
    90; cand urca, Fear & Greed de obicei coboara).
    vix: [(moment, valoare)] volatilitatea americana (S&P 500), tot pe axa 0-100."""
    import plotly.graph_objects as go
    xs = [p[0] for p in points]
    start = range_start(choice, now)
    first = xs[0] if xs else now
    x0 = max(start, first) if start is not None else first
    if start is not None and not pan:
        sel = [p for p in points if p[0] >= start]
        points = sel if len(sel) >= 2 else points[-2:]
        if sp500:
            sp500 = [p for p in sp500 if p[0] >= start]
        if vstoxx:
            vstoxx = [p for p in vstoxx if p[0] >= start]
        if vix:
            vix = [p for p in vix if p[0] >= start]
        if eu:
            eu = [p for p in eu if p[0] >= start]
    fig = go.Figure()
    for lo, hi, color, _r in _ZONES:
        fig.add_hrect(y0=lo, y1=hi, fillcolor=color, opacity=0.13, line_width=0, layer="below", name="zone")
    # show_us=False: fara linia CNN si fara motivele ei; points raman doar pentru axa timpului
    if show_us:
        fig.add_trace(go.Scatter(
            x=[p[0] for p in points], y=[p[1] for p in points], mode="lines", name="Fear & Greed",
            line=dict(color=US_COLOR, width=2),
            customdata=[t(f"fear_greed.{p[2]}") for p in points],
            hovertemplate="%{y:.0f} / 100 · %{customdata}<extra></extra>",
        ))
    shown_from = min((p[0] for p in points), default=now)
    for r in reasons or []:
        r_start = datetime(r["start"].year, r["start"].month, r["start"].day)
        r_end = datetime(r["end"].year, r["end"].month, r["end"].day) + timedelta(days=1)
        is_eu = r.get("host") == "eu"
        host = eu if is_eu else points
        if r_end < shown_from or (is_eu and not eu) or (not is_eu and not show_us):  # motive doar cu linia lor
            continue
        fig.add_vrect(x0=r_start, x1=r_end, fillcolor=EU_COLOR if is_eu else "#7f7f7f", opacity=0.08 if is_eu else 0.12,
                      line_width=0, layer="below", name="reason_eu" if is_eu else "reason")
        days = [p for p in host if r_start <= p[0] < r_end]
        if days:
            # puncte invizibile pe linia indicelui: cu hovermode "x unified" motivul apare in popup in fiecare zi
            fig.add_trace(go.Scatter(
                x=[p[0] for p in days], y=[p[1] for p in days], mode="markers",
                name=t("eu_fg.reason") if is_eu else t("fear_greed.reason"),
                marker=dict(size=8, opacity=0, color="#7f7f7f"), showlegend=False,
                customdata=[r["hover"]] * len(days), hovertemplate="%{customdata}<extra></extra>",
            ))
    # legenda ramane si cand se vede o singura linie (Plotly o ascunde implicit la o singura serie)
    fig.update_layout(height=380, margin=dict(l=10, r=10, t=40, b=10), showlegend=True,
                      legend=dict(orientation="h", yanchor="bottom", y=1.01, x=0, itemclick=False,
                                  itemdoubleclick=False),
                      paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)", hovermode="x unified")
    fig.update_yaxes(range=[0, 100], tickvals=[0, 25, 45, 55, 75, 100])
    legend = dict(showlegend=True, legend=dict(orientation="h", yanchor="bottom", y=1.01, x=0, itemclick=False,
                                               itemdoubleclick=False), margin=dict(l=10, r=10, t=40, b=10))
    if eu:
        fig.add_trace(go.Scatter(
            x=[p[0] for p in eu], y=[p[1] for p in eu], mode="lines", name=t("eu_fg.line"),
            line=dict(color=EU_COLOR, width=2), hovertemplate="%{y:.0f} / 100<extra></extra>",
        ))
    for name, series, color in (("VSTOXX", vstoxx, VSTOXX_COLOR), ("VIX", vix, VIX_COLOR)):
        if series:
            fig.add_trace(go.Scatter(
                x=[p[0] for p in series], y=[p[1] for p in series], mode="lines", name=name,
                line=dict(color=color, width=1.5), hovertemplate="%{y:.1f}<extra></extra>",
            ))
            fig.update_layout(**legend)
    if sp500:
        fig.add_trace(go.Scatter(
            x=[p[0] for p in sp500], y=[p[1] for p in sp500], mode="lines", name="S&P 500", yaxis="y2",
            line=dict(color=SP500_COLOR, width=1.6), hovertemplate="%{y:,.0f}<extra></extra>",
        ))
        # axa din dreapta se potriveste pe pretul din perioada aleasa (la tragere ramane fixa, ca axa 0-100)
        seen = [p[1] for p in sp500 if x0 <= p[0] <= now] or [p[1] for p in sp500]
        lo, hi = min(seen), max(seen)
        pad = max((hi - lo) * 0.08, hi * 0.002)
        fig.update_layout(
            yaxis2=dict(overlaying="y", side="right", showgrid=False, range=[lo - pad, hi + pad],
                        tickformat=",.0f", fixedrange=True, title=dict(text="S&P 500", font=dict(color=SP500_COLOR)),
                        tickfont=dict(color=SP500_COLOR)),
            **legend)
    fig.update_xaxes(range=[x0, now])
    return fig


def drop_reasons(points, lang, headlines=None, region="us"):
    """Motivele scaderilor pentru grafic si lista de sub el: explicatiile verificate (market_events.EVENTS) plus,
    pentru scaderile mari gasite automat si neexplicate, titluri de stiri din acele zile.
    headlines(start, end) -> [(titlu, link)]; implicit Google News (market_events.news_headlines).
    region="eu": scaderile indicelui european (points = istoricul lui): motivele din EVENTS_EU, plus motivele globale
    din EVENTS pentru scaderile europene care cad in ele; popup-ul lor sta pe linia europeana ("host": "eu").
    Intoarce [{"start", "end", "hover", "text", "src", "kinds", "auto", "headlines", "host"}], cele mai vechi primele."""
    import textwrap
    import market_events as me
    if headlines is None:
        headlines = (lambda s, e: me.news_headlines(s, e, region="eu")) if region == "eu" else me.news_headlines

    def entry(ev):
        return {"start": ev["start"], "end": ev["end"], "hover": me.hover_text(ev, lang), "text": ev[lang],
                "src": ev["src"], "src2": ev.get("src2"), "kinds": me.kinds_label(ev, lang), "auto": False,
                "headlines": [], "host": region}
    out = [entry(ev) for ev in (me.EVENTS_EU if region == "eu" else me.EVENTS)]
    used = {(r["start"], r["end"]) for r in out}
    for peak_dt, _peak, low_dt, _low in me.detect_drops(points):
        ev = me.event_for(low_dt, region) or me.event_for(peak_dt, region)
        if ev:
            if (ev["start"], ev["end"]) not in used:   # in Europa, o scadere cu cauza globala (motiv din EVENTS)
                used.add((ev["start"], ev["end"]))
                out.append(entry(ev))
            continue
        start, end = peak_dt.date(), low_dt.date()
        news = headlines(start, end)
        if news:
            lines = "<br>".join("• " + "<br>  ".join(textwrap.wrap(title, 60)) for title, _l in news)
            hover = f"<b>{t('fear_greed.auto_news')}</b><br>{lines}"
        else:
            hover = f"<b>{t('fear_greed.auto_news')}</b><br>{t('fear_greed.no_news')}"
        out.append({"start": start, "end": end, "hover": hover, "text": "", "src": "",
                    "kinds": me.REGION_LABEL["eu"][lang] if region == "eu" else "", "auto": True, "headlines": news,
                    "host": region})
    return sorted(out, key=lambda r: r["start"])


def unique_reasons(reasons, lang):
    """Lista de sub grafic: fiecare motiv o singura data. Pe grafic, un motiv global (din EVENTS) poate aparea de doua
    ori (pe linia CNN si pe linia europeana); aici se arata o data, cu "SUA si Europa" cand a afectat ambele, sau cu
    "Europa" cand se vede doar pe linia europeana. Ordinea ramane cea primita."""
    groups = {}
    for r in reasons:
        key = (r["start"], r["end"], r.get("src") or tuple(h[0] for h in r.get("headlines") or []))
        groups.setdefault(key, []).append(r)
    out = []
    for items in groups.values():
        r = dict(items[0])
        hosts = {i.get("host", "us") for i in items}
        if not r["auto"] and not r["kinds"].startswith(t("eu_fg.europe")):   # motivele EVENTS_EU au deja "Europa:"
            if hosts == {"us", "eu"}:
                r["kinds"] = f"{r['kinds']} ({t('fear_greed.both_regions')})"
            elif hosts == {"eu"}:
                r["kinds"] = f"{r['kinds']} ({t('eu_fg.europe')})"
        out.append(r)
    return out


def toggle_colors_css():
    """CSS: fiecare comutator al graficului are culoarea liniei lui (textul, o liniuta ca in legenda si sina
    comutatorului cand e pornit). Streamlit pune pe container clasa st-key-<cheie>; in 1.66 comutatorul e un
    <label data-testid="stCheckbox"> care primeste data-selected cand e pornit, iar primul div din el e sina.
    Daca structura se schimba intr-o versiune noua, raman cel putin textul si liniuta colorate."""
    colors = {"fg_us": US_COLOR, "fg_sp500": SP500_COLOR, "fg_vstoxx": VSTOXX_COLOR, "fg_eu": EU_COLOR,
              "fg_vix": VIX_COLOR}
    rules = []
    for key, c in colors.items():
        k = f".st-key-{key}"
        rules.append(f'{k} [data-testid="stWidgetLabel"] p {{ color: {c}; font-weight: 600; }}')
        rules.append(f'{k} [data-testid="stWidgetLabel"] p::before {{ content: ""; display: inline-block; width: 1.1em; '
                     f'height: 3px; border-radius: 2px; background: {c}; margin-right: .45em; vertical-align: middle; }}')
        rules.append(f'{k} label[data-testid="stCheckbox"][data-selected] > div > div:first-child '
                     f'{{ background-color: {c} !important; }}')
    return "<style>\n" + "\n".join(rules) + "\n</style>"


def render_history_page():
    """Pagina ?page=fear_greed: termometrul de acum si graficul cu toate valorile, cu alegerea perioadei."""
    import mobile
    from i18n import lang
    if st.button(t("dv.back"), key="fg_back"):
        st.query_params.pop("page", None)
        st.rerun()
    st.subheader(t("fear_greed.history_title"))
    render_market_gauges(link=False)
    with st.spinner(t("fear_greed.history_loading")):
        points = load_history()
    if len(points) < 2:
        st.caption(t("fear_greed.unavailable"))
        return
    ranges = HISTORY_RANGES_COMPACT if mobile.compact() else HISTORY_RANGES
    if st.session_state.get("fg_range") not in ranges:
        st.session_state["fg_range"] = "1Y"
    choice = mobile.period_picker(t("fear_greed.period"), list(ranges), key="fg_range", label_visibility="collapsed")
    st.markdown(toggle_colors_css(), unsafe_allow_html=True)
    # ordinea comutatoarelor: SUA (Fear & Greed, VIX), apoi Europa (Fear & Greed, VSTOXX), apoi S&P 500
    show_us = st.toggle(t("fear_greed.show_us"), value=True, key="fg_us")
    show_vix = st.toggle(t("fear_greed.show_vix"), value=True, key="fg_vix", help=t("fear_greed.vix_help"))
    vix = load_vix() if show_vix else None
    if show_vix and not vix:
        st.caption(t("fear_greed.vix_missing"))
    show_eu = st.toggle(t("eu_fg.show"), value=True, key="fg_eu", help=t("eu_fg.help"))
    import eu_sentiment
    eu = eu_sentiment.history() if show_eu else None
    if show_eu and not eu:
        st.caption(t("eu_fg.computing"))
    show_vx = st.toggle(t("fear_greed.show_vstoxx"), value=True, key="fg_vstoxx",
                        help=t("fear_greed.vstoxx_help"))
    vstoxx = load_vstoxx() if show_vx else None
    if show_vx and not vstoxx:
        st.caption(t("fear_greed.vstoxx_missing"))
    show_sp = st.toggle(t("fear_greed.show_sp500"), value=True, key="fg_sp500")
    sp500 = load_sp500() if show_sp else None
    if show_sp and not sp500:
        st.caption(t("fear_greed.sp500_missing"))
    now = datetime.now()
    pan = not mobile.compact()
    reasons = drop_reasons(points, lang())
    if eu:
        reasons = sorted(reasons + drop_reasons([(d, v, "") for d, v in eu], lang(), region="eu"),
                         key=lambda r: r["start"])
    fig = history_figure(points, choice, now, pan=pan, sp500=sp500, reasons=reasons, vstoxx=vstoxx, vix=vix, eu=eu,
                         show_us=show_us)
    mobile.plotly_chart(fig, pan=pan, width="stretch", key="fear_greed_history_chart")
    st.caption(t("fear_greed.reasons_help"))
    start = range_start(choice, now)
    in_range = unique_reasons([r for r in reasons if (start is None or r["end"] >= start.date())
                               and (show_us or r.get("host") == "eu")], lang())
    if in_range:
        with st.expander(t("fear_greed.drops_title", n=len(in_range))):
            for r in reversed(in_range):  # cele mai noi sus
                when = f"**{r['start']:%d.%m.%Y} – {r['end']:%d.%m.%Y}**"
                if r["auto"]:
                    links = " · ".join(f"[{title.replace('[', '(').replace(']', ')')}]({link})" for title, link in r["headlines"]) or t("fear_greed.no_news")
                    st.markdown(f"{when} · _{t('fear_greed.auto_news')}_ {links}")
                else:
                    src = f"[{t('fear_greed.source')}]({r['src']})"
                    if r.get("src2"):
                        src += f" · [{t('fear_greed.source')} 2]({r['src2']})"
                    st.markdown(f"{when} · _{r['kinds']}_  \n{r['text']} {src}")
    if show_us:  # statisticile sunt ale liniei CNN
        shown = [p for p in points if start is None or p[0] >= start] or points
        low = min(shown, key=lambda p: p[1])
        high = max(shown, key=lambda p: p[1])
        st.caption(t("fear_greed.history_stats", n=len(shown), a=f"{shown[0][0]:%d.%m.%Y}", b=f"{shown[-1][0]:%d.%m.%Y}",
                     low=f"{low[1]:.0f}", low_d=f"{low[0]:%d.%m.%Y}", high=f"{high[1]:.0f}", high_d=f"{high[0]:%d.%m.%Y}"))
    if pan:
        st.caption(t("chart.pan_help"))
    st.caption(t("fear_greed.history_source", first=f"{points[0][0]:%d.%m.%Y}"))
    import sentiment_alerts
    on = st.toggle(t("fg_alert.email_toggle"), value=sentiment_alerts.email_enabled(), key="fg_alert_email",
                   help=t("fg_alert.email_help"))
    if on != sentiment_alerts.email_enabled():
        sentiment_alerts.set_email_enabled(on)
    eu_all = eu_sentiment.history()
    render_buy_plan(points, eu_all)
    render_zone_returns(points, eu_all)
    render_tranche_test(points, eu_all)
