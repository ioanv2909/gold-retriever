"""Calendar-year returns and shared portfolio history conversion (stdlib only)."""
from bisect import bisect_right
from datetime import date
from itertools import groupby
from math import exp, expm1, fsum, isfinite, prod
from statistics import mean

MIN_AVERAGE_VALUE = 100
MAX_BENCHMARK_AGE_DAYS = 7


def history_records(points, portfolios, display_ccy, *, complete_rates=None, include_cost_basis=False):
    portfolios = list(portfolios or [])
    if not portfolios:
        return []
    out = []
    for p in points:
        entries = p.get("entries") or {}
        if any(x not in entries for x in portfolios):
            continue
        rates = p.get("rates") or {}
        if complete_rates is not None:
            needed = {display_ccy} | {entries[x].get("ccy") for x in portfolios}
            rates = complete_rates(rates, needed)
        if display_ccy not in rates:
            continue
        rd = rates[display_ccy] or 1.0
        val = cost = 0.0
        ok = True
        for label in portfolios:
            e = entries[label]
            rc = rates.get(e["ccy"])
            if rc is None:
                ok = False
                break
            val += e["value"] * rc / rd
            cost += e["cost"] * rc / rd
        if ok:
            record = {"ts": p["ts"], "date": p["ts"][:10], "market_value": round(val, 2), "invested": round(cost, 2)}
            if include_cost_basis:
                record["cost_basis"] = tuple((entries[label]["ccy"], entries[label]["cost"]) for label in portfolios)
            out.append(record)
    return out


def annual_returns(points, portfolios, display_ccy, *, benchmark_prices=(), all_world_prices=()):
    """Calculate annual returns from merged history points and optional benchmark closes.

    Benchmark prices are (ISO date, close) pairs in the display currency.
    """
    return annual_returns_from_records(
        history_records(points, portfolios, display_ccy),
        benchmark_prices=benchmark_prices, all_world_prices=all_world_prices,
    )


def _calendar_returns(benchmark_prices, years):
    prices = {
        date.fromisoformat(day): price
        for day, price in benchmark_prices
        if isfinite(price) and price > 0
    }
    price_days = sorted(prices)

    def close_on(day):
        index = bisect_right(price_days, day) - 1
        if index >= 0 and (day - price_days[index]).days <= MAX_BENCHMARK_AGE_DAYS:
            return price_days[index]
        return None

    returns = {}
    for year in years:
        end_day = date(year, 12, 31)
        if end_day > date.today():
            continue
        base = close_on(date(year - 1, 12, 31))
        end = close_on(end_day)
        if base is not None and end is not None and base < end:
            returns[year] = prices[end] / prices[base] - 1
    return returns


def _xirr(cash_flows):
    """Solve discounted cash flows on an actual/365 basis in log-rate space."""
    origin = min(cash_flows)
    flows = [((day - origin).days / 365, amount) for day, amount in cash_flows.items() if amount]
    if not flows or not all(isfinite(amount) for _, amount in flows):
        return None
    amounts = [amount for _, amount in flows]
    if min(amounts) >= 0 or max(amounts) <= 0 or len(flows) < 2:
        return None
    scale = max(map(abs, amounts))

    def npv(log_rate):
        return fsum((amount / scale) * exp(-log_rate * years) for years, amount in flows)

    tolerance = 1e-12
    if abs(npv(0)) <= tolerance:
        return 0.0
    lo, hi = -32.0, 64.0
    at_lo, at_hi = npv(lo), npv(hi)
    if (at_lo > 0) == (at_hi > 0):
        return None
    for _ in range(60):
        mid = (lo + hi) / 2
        at_mid = npv(mid)
        if abs(at_mid) <= tolerance:
            return expm1(mid)
        if (at_mid > 0) == (at_lo > 0):
            lo = mid
        else:
            hi = mid
    return None


def annual_returns_from_records(records, *, benchmark_prices=(), all_world_prices=()):
    """Use the last observation per history date and attribute steps to their end year."""
    daily = {r["date"]: r for r in sorted(records, key=lambda r: r["ts"])}
    years = {int(day[:4]) for day in daily}
    sp500 = _calendar_returns(benchmark_prices, years)
    all_world = _calendar_returns(all_world_prices, years)
    rows = []
    previous = None
    for year, group in groupby(sorted(daily), key=lambda day: int(day[:4])):
        days = list(group)
        values = [daily[day]["market_value"] for day in days]
        start_value = previous["market_value"] if previous is not None else values[0]
        cash_flows = {date(year, 1, 1): -start_value}
        contribution = 0.0
        factors = []
        for day in days:
            current = daily[day]
            if previous is not None:
                flux = current["invested"] - previous["invested"]
                contribution += flux
                flow_day = date.fromisoformat(day)
                cash_flows[flow_day] = cash_flows.get(flow_day, 0.0) - flux
                if previous["market_value"] > 0:
                    factors.append((current["market_value"] - flux) / previous["market_value"])
            previous = current

        twr = xirr = None
        if factors and mean(values) >= MIN_AVERAGE_VALUE:
            twr = prod(factors) - 1
            end_day = date(year, 12, 31)
            cash_flows[end_day] = cash_flows.get(end_day, 0.0) + values[-1]
            xirr = _xirr(cash_flows)
        rows.append({
            "year": year,
            "twr": twr,
            "xirr": xirr,
            "contribution": contribution,
            "start_value": start_value,
            "end_value": values[-1],
            "sp500": sp500.get(year),
            "all_world": all_world.get(year),
        })
    return rows


def annual_return_series(rows):
    """Return chronological chart points for each annual return series."""
    series = {key: {} for key in ("twr", "xirr", "sp500", "all_world")}
    for row in sorted(rows, key=lambda row: row["year"]):
        if row["twr"] is None and row["xirr"] is None:
            continue
        for key, points in series.items():
            if row[key] is not None:
                points[row["year"]] = row[key]
    return series
