import unittest
from datetime import date

from annual_returns import annual_return_series, annual_returns, history_records


def point(ts, value, cost):
    return {
        "ts": ts,
        "entries": {"Trading 212": {"value": value, "cost": cost, "ccy": "EUR"}},
        "rates": {"EUR": 1.0, "USD": 0.8},
    }


class AnnualReturnsTests(unittest.TestCase):
    def test_chart_series_keep_available_values_in_year_order(self):
        series = annual_return_series([
            {"year": 2025, "twr": -0.10, "xirr": None, "sp500": None, "all_world": 0.05},
            {"year": 2023, "twr": None, "xirr": None, "sp500": 0.10, "all_world": 0.08},
            {"year": 2024, "twr": 0.0, "xirr": 0.05, "sp500": 0.20, "all_world": None},
        ])
        self.assertEqual(series, {
            "twr": {2024: 0.0, 2025: -0.10},
            "xirr": {2024: 0.05},
            "sp500": {2024: 0.20},
            "all_world": {2025: 0.05},
        })
        self.assertEqual(list(series["twr"]), [2024, 2025])

    def calculate(self, points, **kwargs):
        return annual_returns(points, ["Trading 212"], "EUR", **kwargs)

    def test_without_contributions_twr_and_xirr_are_value_growth(self):
        row, = self.calculate([
            point("2024-01-02", 200, 200),
            point("2024-12-31", 250, 200),
        ])
        self.assertAlmostEqual(row["xirr"], 0.25)
        self.assertAlmostEqual(row["twr"], row["xirr"])
        self.assertEqual(set(row), {
            "year", "twr", "xirr", "contribution", "start_value", "end_value", "sp500", "all_world",
        })

    def test_contribution_timing_changes_xirr_relative_to_twr(self):
        early, = self.calculate([
            point("2024-01-01", 200, 200),
            point("2024-02-01", 300, 300),
            point("2024-10-01", 360, 300),
            point("2024-12-31", 360, 300),
        ])
        late, = self.calculate([
            point("2024-01-01", 200, 200),
            point("2024-10-01", 240, 200),
            point("2024-12-01", 340, 300),
            point("2024-12-31", 340, 300),
        ])
        self.assertAlmostEqual(early["twr"], 0.20)
        self.assertAlmostEqual(late["twr"], early["twr"])
        self.assertGreater(early["xirr"], early["twr"])
        self.assertLess(late["xirr"], late["twr"])

    def test_contribution_is_neutralized_before_compounding(self):
        row, = self.calculate([
            point("2024-01-02", 200, 200),
            point("2024-06-03", 320, 300),
            point("2024-12-31", 352, 300),
        ])
        self.assertAlmostEqual(row["twr"], 0.21)
        self.assertEqual(row["contribution"], 100)

    def test_sale_counts_as_negative_contribution(self):
        row, = self.calculate([
            point("2024-01-02", 200, 200),
            point("2024-06-03", 170, 150),
        ])
        self.assertAlmostEqual(row["twr"], 0.10)
        self.assertEqual(row["contribution"], -50)
        days = (date(2024, 6, 3) - date(2024, 1, 1)).days
        growth = 1 + row["xirr"]
        self.assertAlmostEqual(-200 + 50 / growth ** (days / 365) + 170 / growth, 0)

    def test_xirr_returns_none_without_a_bracketed_root(self):
        row, = self.calculate([
            point("2024-01-01", 200, 200),
            point("2024-07-02", 150, 150),
            point("2024-12-31", 0, 250),
        ])
        self.assertIsNotNone(row["twr"])
        self.assertIsNone(row["xirr"])

    def test_small_year_is_marked_insufficient(self):
        row, = self.calculate([
            point("2023-01-02", 20, 20),
            point("2023-12-29", 40, 20),
        ])
        self.assertIsNone(row["twr"])
        self.assertIsNone(row["xirr"])
        self.assertEqual(row["end_value"], 40)

    def test_zero_previous_value_counts_contribution_but_no_factor(self):
        row, = self.calculate([
            point("2024-01-02", 0, 0),
            point("2024-01-03", 300, 300),
            point("2024-01-04", 330, 300),
        ])
        self.assertAlmostEqual(row["twr"], 0.10)
        self.assertEqual(row["contribution"], 300)

    def test_first_observation_alone_has_no_return_or_observed_flow(self):
        row, = self.calculate([point("2024-01-02", 200, 200)])
        self.assertIsNone(row["twr"])
        self.assertEqual(row["contribution"], 0)

    def test_selected_accounts_use_each_dates_rates_for_value_and_cost(self):
        first = point("2024-01-02", 200, 200)
        first["entries"]["XTB"] = {"value": 100, "cost": 100, "ccy": "USD"}
        last = point("2024-12-31", 220, 200)
        last["rates"]["USD"] = 1.0
        last["entries"]["XTB"] = {"value": 120, "cost": 110, "ccy": "USD"}
        row, = annual_returns([first, last], ["Trading 212", "XTB"], "USD")
        self.assertEqual(row["start_value"], 350)
        self.assertEqual(row["end_value"], 340)
        self.assertEqual(row["contribution"], -40)
        self.assertAlmostEqual(row["twr"], 380 / 350 - 1)
        xtb_only, = annual_returns([first, last], ["XTB"], "USD")
        self.assertAlmostEqual(xtb_only["twr"], 0.10)
        self.assertEqual(xtb_only["contribution"], 10)

    def test_shared_conversion_preserves_optional_cost_basis(self):
        observation = point("2024-01-02", 200, 190)

        def complete_rates(rates, needed):
            self.assertEqual(needed, {"EUR", "RON"})
            return {**rates, "RON": 0.2}

        record, = history_records(
            [observation], ["Trading 212"], "RON",
            complete_rates=complete_rates, include_cost_basis=True,
        )
        self.assertEqual(record["market_value"], 1000)
        self.assertEqual(record["invested"], 950)
        self.assertEqual(record["cost_basis"], (("EUR", 190),))
        self.assertNotIn("RON", observation["rates"])
        self.assertEqual(annual_returns([observation], ["XTB"], "EUR"), [])

    def test_daily_deduplication_and_year_boundary_in_chronological_order(self):
        first, second = self.calculate([
            point("2024-01-03T22:00:00", 363, 300),
            point("2023-12-29T22:00:00", 200, 200),
            point("2024-01-02T22:00:00", 330, 300),
            point("2024-01-02T10:00:00", 500, 300),
        ])
        self.assertEqual([first["year"], second["year"]], [2023, 2024])
        self.assertEqual(second["start_value"], 200)
        self.assertEqual(second["end_value"], 363)
        self.assertEqual(second["contribution"], 100)
        self.assertAlmostEqual(second["twr"], 1.15 * 1.10 - 1)

    def test_xirr_combines_opening_and_closing_values_with_same_day_flows(self):
        _, row = self.calculate([
            point("2023-12-31", 200, 200),
            point("2024-01-01", 300, 300),
            point("2024-12-31", 280, 250),
        ])
        self.assertAlmostEqual(row["xirr"], (280 + 50) / (200 + 100) - 1)

    def test_benchmarks_use_calendar_bounds_even_for_partial_portfolio_history(self):
        _, row = self.calculate(
            [point("2023-12-31", 200, 200), point("2024-01-06", 220, 200)],
            benchmark_prices=[("2023-12-29", 400), ("2024-01-05", 420),
                              ("2024-12-31", 500), ("2025-01-02", 520)],
            all_world_prices=[("2023-12-29", 100), ("2024-12-30", 110)],
        )
        self.assertAlmostEqual(row["sp500"], 0.25)
        self.assertAlmostEqual(row["all_world"], 0.10)

    def test_benchmark_with_incomplete_coverage_is_unavailable(self):
        points = [point("2024-01-02", 200, 200), point("2024-12-31", 220, 200)]
        for prices in (
            [("2024-01-03", 400), ("2024-12-31", 450)],
            [("2023-12-29", 400), ("2024-06-30", 450)],
        ):
            with self.subTest(prices=prices):
                row, = self.calculate(
                    points, benchmark_prices=prices,
                    all_world_prices=[("2023-12-29", 100), ("2024-12-30", 120)],
                )
                self.assertIsNone(row["sp500"])
                self.assertAlmostEqual(row["all_world"], 0.20)
                self.assertAlmostEqual(row["twr"], 0.10)


if __name__ == "__main__":
    unittest.main()
