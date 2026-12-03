"""Testul planului de cumparare propus ca strategie completa, fata de investitia lunara simpla (fara UI).

Investitia lunara simpla: contributia intreaga in prima zi de bursa a fiecarei luni.
Planul: (1 - reserve_share) din contributie in prima zi a lunii; reserve_share merge in rezerva (cu dobanda
cash_rate pe an). Rezerva se investeste in 4 pasi de cate 25% din rezerva de la inceputul episodului de frica:
prima zi in frica (sub 45), prima zi in frica extrema (sub 25), ziua 6 de frica extrema, ziua 16 daca frica extrema
tine peste 10 zile altfel prima zi dupa iesire. Banii din rezerva mai vechi de 12 luni se investesc la inceputul
lunii. La final: unitati x ultimul pret + rezerva ramasa. Randamentul anual pe banii depusi: XIRR."""
from datetime import date

import pandas as pd

import fear_episodes as fe


def _xirr(flows):
    """Randamentul anual (XIRR) pentru [(data, suma)]: depunerile negative, valoarea finala pozitiva."""
    def npv(rate):
        t0 = flows[0][0]
        return sum(a / (1 + rate) ** ((d - t0).days / 365.25) for d, a in flows)
    lo, hi = -0.99, 5.0
    for _ in range(200):
        mid = (lo + hi) / 2
        if npv(mid) > 0:
            lo = mid
        else:
            hi = mid
    return (lo + hi) / 2


def plan_buy_days(fg_points, prices):
    """{pozitie in seria de preturi: (pas, cheia episodului de frica)} pentru pasii planului."""
    fear_eps, j = fe.find_episodes(fg_points, prices, threshold=fe.FEAR)
    ext_eps, _ = fe.find_episodes(fg_points, prices, threshold=fe.THRESHOLD)
    days = {}
    for ep in fear_eps:
        days.setdefault(ep["s"], (1, ep["s"]))
    for ep in ext_eps:
        parent = next((f["s"] for f in fear_eps if f["s"] <= ep["s"] <= f["e"] + fe.GAP), ep["s"])
        for step, offset in zip((2, 3, 4), fe.tranche_days(ep["days"])):
            pos = ep["s"] + offset
            if pos < len(j):
                days.setdefault(pos, (step, parent))
    return days, j


def run(fg_points, prices, monthly=1000.0, reserve_share=0.2, cash_rate=0.0, start=None):
    """Rezultatele celor doua strategii: {"dca": {...}, "plan": {...}, "steps": n}."""
    steps, j = plan_buy_days(fg_points, prices)
    px = j.px
    if start is not None:
        keep = px.index >= pd.Timestamp(start)
        offset = int((~keep).sum())
        px = px[keep]
        steps = {p - offset: v for p, v in steps.items() if p >= offset}
    dates = list(px.index)
    month_first = {i for i, d in enumerate(dates) if i == 0 or d.month != dates[i - 1].month}
    units_dca = units_plan = 0.0
    lots = []          # rezerva: [(data depunerii, suma)]
    snapshot = {}      # rezerva la inceputul fiecarui episod de frica
    flows, deployed, n_steps = [], 0.0, 0
    daily_rate = (1 + cash_rate) ** (1 / 365.25) - 1
    for i, d in enumerate(dates):
        price = float(px.iloc[i])
        if i:
            gap = (d - dates[i - 1]).days
            lots = [(ld, a * (1 + daily_rate) ** gap) for ld, a in lots]
        if i in month_first:
            flows.append((d.date(), -monthly))
            units_dca += monthly / price
            units_plan += monthly * (1 - reserve_share) / price
            lots.append((d, monthly * reserve_share))
            old = sum(a for ld, a in lots if (d - ld).days > 365)
            if old:
                units_plan += old / price
                deployed += old
                lots = [(ld, a) for ld, a in lots if (d - ld).days <= 365]
        if i in steps:
            step, parent = steps[i]
            reserve = sum(a for _ld, a in lots)
            base = snapshot.setdefault(parent, reserve)
            amount = min(reserve, 0.25 * base)
            if amount > 0:
                n_steps += 1
                units_plan += amount / price
                deployed += amount
                rest = amount
                new = []
                for ld, a in lots:          # se cheltuie intai banii cei mai vechi
                    take = min(a, rest)
                    rest -= take
                    if a - take > 1e-9:
                        new.append((ld, a - take))
                lots = new
    last = float(px.iloc[-1])
    end = dates[-1].date()
    reserve_left = sum(a for _ld, a in lots)
    out = {"steps": n_steps, "months": len(month_first), "first": dates[0].date(), "last": end,
           "deposited": monthly * len(month_first)}
    for name, value in (("dca", units_dca * last), ("plan", units_plan * last + reserve_left)):
        out[name] = {"value": value, "xirr": _xirr(flows + [(end, value)])}
    out["plan"]["reserve_left"] = reserve_left
    out["plan"]["from_reserve"] = deployed
    return out


def bonus_test(fg_points, prices, horizon=504, rate=0.03, spreads=(3, 6, 12)):
    """Un bonus primit in prima zi de bursa a fiecarei luni: totul deodata fata de esalonat pe k luni (parti egale,
    restul la dobanda `rate`), valoarea dupa `horizon` zile de bursa. Intoarce {"months", "first", "last",
    "spreads": [{"months", "lump_better", "mean_gain"}], "zones": [{"zone", "n", "lump_better"}]} sau None.
    mean_gain = cat aduce in plus investitia deodata, la o suma de 1 (fata de esalonarea pe k luni)."""
    import market_sentiment as ms
    px = pd.Series({pd.Timestamp(d).normalize(): float(v) for d, v in prices}).sort_index()
    fg = pd.Series({pd.Timestamp(p[0]).normalize(): float(p[1]) for p in fg_points}).sort_index()
    if px.empty or fg.empty:
        return None
    dates = list(px.index)
    firsts = [i for i in range(len(dates)) if (i == 0 or dates[i].month != dates[i - 1].month)
              and dates[i] >= fg.index[0]]
    rows = []
    for i in firsts:
        end = i + horizon
        if end >= len(dates):
            break
        rec = {"fg": fg.get(dates[i]), "lump": px.iloc[end] / px.iloc[i]}
        for k in spreads:
            parts = [j for j in firsts if j >= i][:k]
            rec[k] = sum((1 / k) * (1 + rate) ** ((dates[j] - dates[i]).days / 365.25) * px.iloc[end] / px.iloc[j]
                         for j in parts)
        rows.append(rec)
    if not rows:
        return None
    d = pd.DataFrame(rows)
    out = {"months": len(d), "first": dates[firsts[0]].date(), "last": dates[firsts[len(d) - 1]].date(),
           "spreads": [{"months": k, "lump_better": float((d.lump > d[k]).mean()), "mean_gain": float((d.lump - d[k]).mean())}
                       for k in spreads], "zones": []}
    mid = spreads[len(spreads) // 2]
    for lo, hi, _c, zone in ms._ZONES:
        s = d[(d.fg >= lo) & ((d.fg < hi) if hi < 100 else (d.fg <= hi))]
        if len(s):
            out["zones"].append({"zone": zone, "n": int(len(s)), "lump_better": float((s.lump > s[mid]).mean()),
                                 "vs": mid})
    return out
