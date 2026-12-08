"""Monthly portfolio projections with end-of-month deposits."""

from dataclasses import dataclass


@dataclass(frozen=True)
class Projection:
    contribution_end: float
    final: float
    contributed: float
    multiple: float | None
    real_final: float
    yearly_values: tuple[float, ...]


def project(start, monthly, contrib_years, wait_years, annual_return, inflation=0.025,
            index_contributions=False):
    """Rates are decimals. The nominal annual return is divided by 12.

    Yearly values include year zero. Indexed deposits rise at the start of
    each contribution year after the first.
    """
    balance = contributed = contribution_end = float(start)
    monthly_rate = annual_return / 12
    annual_values = [balance]
    total_years = contrib_years + wait_years
    for year in range(total_years):
        deposit = monthly if year < contrib_years else 0.0
        if index_contributions and year < contrib_years:
            deposit *= (1 + inflation) ** year
        for _ in range(12):
            balance += balance * monthly_rate + deposit
            contributed += deposit
        annual_values.append(balance)
        if year + 1 == contrib_years:
            contribution_end = balance

    return Projection(
        contribution_end, balance, contributed,
        balance / contributed if contributed else None,
        balance / (1 + inflation) ** total_years,
        tuple(annual_values),
    )
