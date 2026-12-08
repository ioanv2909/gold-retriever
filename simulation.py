"""Monthly portfolio projections with annual retirement withdrawals."""

from dataclasses import dataclass
from math import isclose


@dataclass(frozen=True)
class Projection:
    contribution_end: float
    final: float
    contributed: float
    multiple: float | None
    real_final: float
    yearly_values: tuple[float, ...]
    withdrawal_values: tuple[float, ...] = ()
    depletion_year: int | None = None
    contributed_values: tuple[float, ...] = ()

    @property
    def full_values(self) -> tuple[float, ...]:
        return self.yearly_values + self.withdrawal_values[1:]


def monthly_withdrawal_from_percent(ref, percent):
    """Convert an annual percentage to a monthly amount."""
    return ref * percent / 100 / 12 if ref > 0 else None


def annual_percent_from_monthly(ref, monthly):
    """Convert a monthly amount to an annual percentage."""
    return monthly * 12 / ref * 100 if ref > 0 else None


def project(start, monthly, contrib_years, wait_years, annual_return, inflation=0.025,
            index_contributions=False, *, annual_withdrawal=0.0, withdrawal_years=0,
            index_withdrawals=True):
    """Rates are decimals. The nominal annual return is divided by 12.

    Yearly values cover accumulation and waiting, including year zero.
    Indexed deposits rise at the start of each contribution year after the first. Retirement values include the
    opening balance, then each year-end balance. Depletion uses retirement
    years numbered from one, including a withdrawal that exactly empties the account.
    """
    balance = contributed = contribution_end = float(start)
    monthly_rate = annual_return / 12
    annual_values = [balance]
    contributed_values = [contributed]
    total_years = contrib_years + wait_years
    for year in range(total_years):
        deposit = monthly if year < contrib_years else 0.0
        if index_contributions and year < contrib_years:
            deposit *= (1 + inflation) ** year
        for _ in range(12):
            balance += balance * monthly_rate + deposit
            contributed += deposit
        annual_values.append(balance)
        contributed_values.append(contributed)
        if year + 1 == contrib_years:
            contribution_end = balance

    withdrawal_values = [balance] if withdrawal_years else []
    depletion_year = None
    for year in range(withdrawal_years):
        withdrawal = annual_withdrawal * (1 + inflation) ** year if index_withdrawals else annual_withdrawal
        if withdrawal > 0 and (withdrawal >= balance or isclose(withdrawal, balance, rel_tol=1e-12)):
            if depletion_year is None:
                depletion_year = year + 1
            balance = 0.0
        else:
            balance -= withdrawal
        for _ in range(12):
            balance += balance * monthly_rate
        withdrawal_values.append(balance)

    return Projection(
        contribution_end, balance, contributed,
        balance / contributed if contributed else None,
        balance / (1 + inflation) ** (total_years + withdrawal_years),
        tuple(annual_values),
        tuple(withdrawal_values),
        depletion_year,
        tuple(contributed_values) + (contributed,) * withdrawal_years,
    )


def solve_withdrawal(start, monthly, contrib_years, wait_years, annual_return, inflation,
                     index_contributions, withdrawal_years, index_withdrawals, target_end):
    """Return the initial annual withdrawal, or None if the target is unreachable."""
    def run(annual_withdrawal):
        return project(start, monthly, contrib_years, wait_years, annual_return, inflation,
                       index_contributions, annual_withdrawal=annual_withdrawal,
                       withdrawal_years=withdrawal_years, index_withdrawals=index_withdrawals)

    baseline = run(0.0)
    if target_end == baseline.final:
        return 0.0
    if target_end < 0 or target_end > baseline.final or not withdrawal_years:
        return None

    low, high = 0.0, baseline.withdrawal_values[0]
    # Zero is a plateau because project clamps the balance on depletion.
    # Find its lower edge to empty the account in the final year.
    while True:
        mid = low + (high - low) / 2
        if mid == low or mid == high:
            return high
        if run(mid).final > target_end:
            low = mid
        else:
            high = mid
