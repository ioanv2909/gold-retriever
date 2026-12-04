"""Episoadele de frica extrema si regula celor trei transe (fara UI).

Un episod: zile consecutive cu Fear & Greed sub THRESHOLD; pauzele de cel mult GAP zile de bursa raman in acelasi
episod; episoadele mai scurte de MIN_LEN zile se ignora. Pentru fiecare episod: durata, ziua in care bursa a atins
minimul (cautat pana la AFTER zile dupa sfarsitul episodului), scaderea de la prima zi pana la minim si cresterea
in 3 luni dupa minim.

Regula celor trei transe (sume egale): transa 1 in prima zi de frica extrema; transa 2 in ziua SECOND (a 6-a zi de
bursa); transa 3 in ziua LONG_THIRD daca episodul tine peste LONG_EPISODE zile, altfel in prima zi dupa iesirea din
frica extrema (dar dupa transa 2). Costul mediu pe unitate = media armonica a celor trei preturi (aceeasi suma la
fiecare pret cumpara mai multe unitati cand e ieftin). Se compara cu "totul in prima zi" si cu minimul episodului."""
import numpy as np
import pandas as pd

THRESHOLD = 25
GAP = 5
MIN_LEN = 3
AFTER = 10
SECOND = 6
LONG_EPISODE = 10
LONG_THIRD = 16
REBOUND_DAYS = 63   # ~3 luni de bursa


def _series(points):
    return pd.Series({pd.Timestamp(p[0]).normalize(): float(p[1]) for p in points}).sort_index()


def find_episodes(fg_points, prices, threshold=THRESHOLD, gap=GAP, min_len=MIN_LEN, after=AFTER):
    """[{"start", "end", "days", "s", "e", "min_day", "drop", "rebound", "fg_min"}] pe zilele comune Fear & Greed /
    pret; s, e = pozitiile in seria de preturi (pentru regula transelor). Cele mai vechi primele."""
    j = pd.concat([_series(fg_points).rename("fg"), _series(prices).rename("px")], axis=1, join="inner").dropna()
    below = (j.fg < threshold).to_numpy()
    out, i, n = [], 0, len(j)
    while i < n:
        if not below[i]:
            i += 1
            continue
        s = e = i
        k = i + 1
        while k < n and k - e <= gap + 1:   # extinde peste pauze scurte
            if below[k]:
                e = k
            k += 1
        if e - s + 1 >= min_len:
            win = j.px.iloc[s:min(n, e + 1 + after)].to_numpy()
            lo = int(np.argmin(win))
            low_pos = s + lo
            rebound = (j.px.iloc[low_pos + REBOUND_DAYS] / win[lo] - 1) if low_pos + REBOUND_DAYS < n else None
            out.append({"start": j.index[s].date(), "end": j.index[e].date(), "days": e - s + 1, "s": s, "e": e,
                        "min_day": lo + 1, "low": float(win[lo]), "drop": float(win[lo] / j.px.iloc[s] - 1),
                        "rebound": None if rebound is None else float(rebound),
                        "fg_min": float(j.fg.iloc[s:e + 1].min())})
        i = e + 1
    return out, j


def tranche_days(days):
    """Pozitiile (0 = prima zi a episodului) celor trei transe, dupa regula."""
    third = LONG_THIRD - 1 if days > LONG_EPISODE else max(days, SECOND)   # ziua de dupa iesire (index = days)
    return 0, SECOND - 1, third


FEAR = 45   # zona de frica (sub 45), mai larga decat frica extrema (THRESHOLD = 25)


def market_level(fg_points):
    """("extreme", episod) daca ultima valoare e sub THRESHOLD, ("fear", episod) daca e sub FEAR, altfel (None, None).
    Episodul de frica incepe la intrarea sub FEAR (cu pauzele obisnuite), cel de frica extrema la intrarea sub 25."""
    cur = current_episode(fg_points, THRESHOLD)
    if cur:
        return "extreme", cur
    cur = current_episode(fg_points, FEAR)
    return ("fear", cur) if cur else (None, None)


def test_rule(fg_points, prices, threshold=THRESHOLD):
    """Regula celor trei transe pe fiecare episod incheiat (cu toate transele in date).
    Intoarce (rows, summary): rows = episoadele cu "first_vs_low", "rule_vs_low", "rule_vs_first" (diferente de cost,
    negativ = mai ieftin); summary = medianele, cat de des regula a fost mai buna si cele mai mari diferente."""
    episodes, j = find_episodes(fg_points, prices, threshold=threshold)
    px = j.px.to_numpy()
    rows = []
    for ep in episodes:
        pos = [ep["s"] + d for d in tranche_days(ep["days"])]
        if pos[-1] >= len(px):
            continue   # episod prea recent: transa 3 inca nu s-a putut cumpara
        cost = 3 / sum(1 / px[p] for p in pos)
        first = px[ep["s"]]
        rows.append({**ep, "first_vs_low": first / ep["low"] - 1, "rule_vs_low": cost / ep["low"] - 1,
                     "rule_vs_first": cost / first - 1})
    if not rows:
        return [], None
    diff = np.array([r["rule_vs_first"] for r in rows])
    rebounds = [r["rebound"] for r in rows if r["rebound"] is not None]
    summary = {"episodes": len(rows), "years": (j.index[-1] - j.index[0]).days / 365.25,
               "median_days": float(np.median([r["days"] for r in rows])),
               "median_min_day": float(np.median([r["min_day"] for r in rows])),
               "median_first_vs_low": float(np.median([r["first_vs_low"] for r in rows])),
               "median_rule_vs_low": float(np.median([r["rule_vs_low"] for r in rows])),
               "median_rule_vs_first": float(np.median(diff)), "mean_rule_vs_first": float(diff.mean()),
               "rule_better": float((diff < 0).mean()), "best": float(diff.min()), "worst": float(diff.max()),
               "median_rebound": float(np.median(rebounds)) if rebounds else None}
    return rows, summary


def current_episode(fg_points, threshold=THRESHOLD, gap=GAP):
    """Episodul de frica extrema in curs, daca ultima valoare e sub prag: {"start", "days", "value", "low", "date"}
    (days = cate zile cu valoare de la inceputul episodului, inclusiv azi; date = ziua ultimei valori); altfel None.
    Pauzele de cel mult `gap` zile peste prag raman in acelasi episod, ca in find_episodes."""
    if not fg_points:
        return None
    pts = sorted(((pd.Timestamp(p[0]).normalize(), float(p[1])) for p in fg_points), key=lambda p: p[0])
    days, vals = [p[0] for p in pts], [p[1] for p in pts]
    if vals[-1] >= threshold:
        return None
    start = len(vals) - 1
    i = start - 1
    while i >= 0:
        if vals[i] < threshold:
            start = i
        elif start - i > gap:
            break
        i -= 1
    return {"start": days[start].date(), "days": len(vals) - start, "value": vals[-1], "low": min(vals[start:]),
            "date": days[-1].date()}


def last_exit(fg_points, threshold=THRESHOLD, gap=GAP):
    """Ultimul episod sub prag, cand ultima valoare a iesit peste prag: {"start", "end", "days", "low", "value", "date",
    "since"} (end = ultima zi sub prag; days = valorile de la start la end; value/date = ultima valoare si ziua ei;
    since = cate valori au venit dupa end: pana la `gap` episodul se mai poate relua, ca in current_episode).
    None daca ultima valoare e inca sub prag sau indicele n-a fost niciodata sub prag."""
    if not fg_points:
        return None
    pts = sorted(((pd.Timestamp(p[0]).normalize(), float(p[1])) for p in fg_points), key=lambda p: p[0])
    days, vals = [p[0] for p in pts], [p[1] for p in pts]
    if vals[-1] < threshold:
        return None
    end = len(vals) - 1
    while end >= 0 and vals[end] >= threshold:
        end -= 1
    if end < 0:
        return None
    start = end
    i = end - 1
    while i >= 0:
        if vals[i] < threshold:
            start = i
        elif start - i > gap:
            break
        i -= 1
    return {"start": days[start].date(), "end": days[end].date(), "days": end - start + 1,
            "low": min(vals[start:end + 1]), "value": vals[-1], "date": days[-1].date(), "since": len(vals) - 1 - end}
