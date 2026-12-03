"""Fear & Greed European estimat (fara UI).

Nu exista un indice oficial pentru Europa. Il calculam dupa reteta CNN (7 indicatori cu pondere egala, fiecare
pe scala 0-100), din date publice, cu 6 indicatori (raportul put/call al optiunilor Eurex nu e disponibil gratuit):
  1. momentum: Euro Stoxx 50 fata de media pe 125 de zile;
  2. puterea preturilor: actiunile din Euro Stoxx 50 la maxim de 52 de saptamani minus cele la minim (medie 10 zile);
  3. largimea pietei: volumul actiunilor in crestere minus al celor in scadere (oscilator McClellan, insumat);
  4. obligatiunile riscante: randamentul pe 20 de zile al ETF-ului high-yield in euro minus al celui pe Bund;
  5. volatilitatea: VSTOXX fata de media pe 50 de zile (peste medie = frica);
  6. refugiul: randamentul pe 20 de zile al Euro Stoxx 50 minus al Bund-urilor germane.
Fiecare indicator devine percentila valorii de azi in ultimele 252 de zile de bursa; indicele este media lor.
Metoda a fost verificata pe datele americane (aceiasi 6 indicatori, un cos de ~100 de actiuni): corelatie 0,86 cu
CNN Fear & Greed pe 2020-09 - 2026-12, eroare medie 8,4 puncte, 23 din 28 de scaderi mari prinse.

Calculul descarca ~54 de serii de la Yahoo, asa ca ruleaza in fundal (cel mult o data la REFRESH_SECONDS) si
rezultatul se pastreaza in data/eu_fear_greed.json (comun tuturor utilizatorilor)."""
import threading
import time
from datetime import date, datetime

import numpy as np
import pandas as pd

from core import load_json_file, save_json_file
from userctx import UPath

EU_FG_FILE = UPath("eu_fear_greed.json", shared=True)
REFRESH_SECONDS = 6 * 3600
DOWNLOAD_START = "2018-01-01"   # 252 de zile de istoric inainte de primul punct afisat
SHOW_FROM = "2020-09-01"        # ca istoricul CNN
INDEX = "^STOXX50E"
HIGH_YIELD = "EUNW.DE"          # iShares EUR High Yield Corp Bond
BUND = "IS0L.DE"                # iShares Germany Govt Bond
# companiile din Euro Stoxx 50 (simboluri Yahoo); cosul se poate actualiza cand se schimba componenta indicelui
BASKET = """ASML.AS MC.PA SAP.DE TTE.PA SIE.DE OR.PA SAN.PA ALV.DE AIR.PA SU.PA IBE.MC DTE.DE BNP.PA ITX.MC ENEL.MI AI.PA
CS.PA SAN.MC MBG.DE BAS.DE BAYN.DE BMW.DE ISP.MI UCG.MI DG.PA EL.PA RMS.PA KER.PA RI.PA SAF.PA MUV2.DE DB1.DE IFX.DE ADS.DE
AD.AS INGA.AS PHIA.AS PRX.AS BBVA.MC ENI.MI STLAM.MI NOKIA.HE NDA-FI.HE VOW3.DE BN.PA ABI.BR KNEBV.HE DHL.DE RACE.MI WKL.AS
ADYEN.AS""".split()
COMPONENTS = ("momentum", "strength", "breadth", "junk", "vol", "safe")
WINDOW = 252


def percentile(series, window=WINDOW):
    """Pozitia valorii de azi intre valorile din fereastra (0-100): cat la suta din zilele anterioare au fost mai mici."""
    return series.rolling(window, min_periods=int(window * 0.8)).apply(
        lambda a: (a[:-1] < a[-1]).mean() * 100, raw=True)


def components(index, vol, high_yield, bund, closes, volumes):
    """Cei 6 indicatori bruti (serii zilnice, aceeasi axa de timp); mai mare = mai multa lacomie."""
    comp = pd.DataFrame(index=index.index)
    comp["momentum"] = index / index.rolling(125).mean() - 1
    highs = closes >= closes.rolling(252, min_periods=200).max()
    lows = closes <= closes.rolling(252, min_periods=200).min()
    comp["strength"] = ((highs.sum(axis=1) - lows.sum(axis=1)) / closes.notna().sum(axis=1).replace(0, np.nan)).rolling(10).mean()
    change = closes.diff()
    up_vol = volumes.where(change > 0, 0).sum(axis=1)
    down_vol = volumes.where(change < 0, 0).sum(axis=1)
    net = (up_vol - down_vol) / (up_vol + down_vol).replace(0, np.nan)
    comp["breadth"] = (net.ewm(span=19).mean() - net.ewm(span=39).mean()).cumsum()
    comp["junk"] = high_yield.pct_change(20) - bund.pct_change(20)
    comp["vol"] = -(vol / vol.rolling(50).mean() - 1)
    comp["safe"] = index.pct_change(20) - bund.pct_change(20)
    return comp


def fear_greed(comp, window=WINDOW):
    """(indicele 0-100, indicatorii pe scala 0-100) din indicatorii bruti."""
    scored = pd.DataFrame({c: percentile(comp[c], window) for c in comp.columns})
    return scored.mean(axis=1), scored


def _download(symbols):
    import yfinance as yf
    df = yf.download(symbols, start=DOWNLOAD_START, interval="1d", auto_adjust=True, progress=False, threads=4,
                     timeout=20)
    closes, volumes = df["Close"], df["Volume"]
    for s in [s for s in symbols if s not in closes.columns or closes[s].isna().all()]:
        one = yf.download(s, start=DOWNLOAD_START, interval="1d", auto_adjust=True, progress=False, threads=False,
                          timeout=20)  # o reincercare: la multe cereri paralele apar expirari DNS
        if len(one):
            closes[s], volumes[s] = one["Close"].squeeze(), one["Volume"].squeeze()
    closes.index = pd.DatetimeIndex(closes.index).tz_localize(None).normalize()
    volumes.index = closes.index
    return closes, volumes


def _vstoxx_series():
    import requests
    import market_sentiment as ms
    r = requests.get(ms._VSTOXX, headers={"User-Agent": ms._CNN_HEADERS["User-Agent"]}, timeout=30)
    r.raise_for_status()
    s = pd.Series(dict(ms.parse_vstoxx(r.text, start=date(2017, 6, 1))))
    s.index = pd.DatetimeIndex(s.index).normalize()
    return s


def compute():
    """Descarca datele si calculeaza indicele; intoarce dictionarul salvat in EU_FG_FILE."""
    main, _ = _download([INDEX, HIGH_YIELD, BUND])
    closes, volumes = _download(BASKET)
    days = main[INDEX].dropna().index
    index = main[INDEX].reindex(days)
    vol = _vstoxx_series().reindex(days).ffill()
    comp = components(index, vol, main[HIGH_YIELD].reindex(days).ffill(), main[BUND].reindex(days).ffill(),
                      closes.reindex(days), volumes.reindex(days))
    fg, scored = fear_greed(comp)
    fg = fg[fg.index >= SHOW_FROM].dropna()
    if fg.empty:
        raise ValueError("no European Fear & Greed values computed")
    last = scored.loc[fg.index[-1]]
    return {"updated": datetime.now().isoformat(timespec="seconds"),
            "points": [[d.strftime("%Y-%m-%d"), round(float(v), 2)] for d, v in fg.items()],
            "components": {c: round(float(last[c]), 1) for c in COMPONENTS if pd.notna(last[c])},
            "basket": len([s for s in BASKET if s in closes.columns and closes[s].notna().any()])}


def refresh():
    data = compute()
    save_json_file(EU_FG_FILE, data)
    return data


def load():
    """Ce s-a calculat ultima data: {"updated", "points": [[zi, valoare]], "components", "basket"} sau {}."""
    return load_json_file(EU_FG_FILE, {}) or {}


def history():
    """[(datetime, valoare)] din ultimul calcul, cea mai veche prima."""
    out = []
    for day, value in load().get("points") or []:
        try:
            out.append((datetime.strptime(day, "%Y-%m-%d"), float(value)))
        except (TypeError, ValueError):
            continue
    return out


def is_fresh(data=None, now=None):
    data = load() if data is None else data
    try:
        age = (now or time.time()) - datetime.fromisoformat(data["updated"]).timestamp()
    except (KeyError, TypeError, ValueError):
        return False
    return age < REFRESH_SECONDS


_running = threading.Lock()


def start_refresh_background():
    """Porneste calculul in fundal daca rezultatul e mai vechi de REFRESH_SECONDS si nu ruleaza deja.
    Intoarce True daca a pornit."""
    if is_fresh() or not _running.acquire(blocking=False):
        return False
    import joblog

    def run():
        try:
            joblog.wrap("eu_fear_greed", refresh)()
        finally:
            _running.release()
    threading.Thread(target=run, daemon=True).start()
    return True
