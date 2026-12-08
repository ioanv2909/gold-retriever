import unittest

from simulation import annual_percent_from_monthly, monthly_withdrawal_from_percent, project, solve_withdrawal


class SolveWithdrawalTests(unittest.TestCase):
    def test_zero_target_depletes_at_the_end(self):
        args = (12_000, 0, 0, 0, 0.0, 0.1, False)
        annual = solve_withdrawal(*args, 3, True, 0)
        self.assertAlmostEqual(annual, 12_000 / (1 + 1.1 + 1.21), places=7)
        result = project(*args, annual_withdrawal=annual, withdrawal_years=3)
        self.assertEqual(result.final, 0)
        self.assertEqual(result.depletion_year, 3)
        self.assertGreater(result.withdrawal_values[-2], 0)

    def test_inflation_adjusted_contributed_target(self):
        args = (10_000, 100, 2, 3, 0.08, 0.025, True)
        contributed = 10_000 + 12 * 100 + 12 * 100 * 1.025
        target = contributed * 1.025 ** (2 + 3 + 10)
        annual = solve_withdrawal(*args, 10, True, target)
        self.assertGreater(annual, 0)
        result = project(*args, annual_withdrawal=annual, withdrawal_years=10)
        self.assertAlmostEqual(result.final, target, places=7)
        self.assertIsNone(result.depletion_year)

    def test_higher_target_requires_lower_withdrawal(self):
        args = (12_000, 0, 0, 0, 0.05, 0.025, False)
        large_withdrawal = solve_withdrawal(*args, 4, False, 2_000)
        small_withdrawal = solve_withdrawal(*args, 4, False, 5_000)
        self.assertGreater(large_withdrawal, small_withdrawal)
        result = project(*args, annual_withdrawal=small_withdrawal, withdrawal_years=4, index_withdrawals=False)
        self.assertAlmostEqual(result.final, 5_000, places=7)

    def test_unreachable_target_and_target_reached_without_withdrawals(self):
        args = (12_000, 0, 0, 0, 0.0, 0.025, False)
        self.assertIsNone(solve_withdrawal(*args, 3, False, 13_000))
        self.assertEqual(solve_withdrawal(*args, 3, False, 12_000), 0)
        self.assertIsNone(solve_withdrawal(*args, 0, False, 0))


class WithdrawalConversionTests(unittest.TestCase):
    def test_annual_percentage_to_monthly_amount(self):
        self.assertAlmostEqual(monthly_withdrawal_from_percent(294736, 4), 982.45, places=2)

    def test_monthly_amount_to_annual_percentage(self):
        self.assertAlmostEqual(annual_percent_from_monthly(294736, 982.45), 4.0, places=4)

    def test_zero_reference_balance(self):
        self.assertIsNone(monthly_withdrawal_from_percent(0, 4))
        self.assertIsNone(annual_percent_from_monthly(0, 982.45))

    def test_monthly_amount_preserves_annual_projection(self):
        args = (294736, 0, 0, 0, 0.07)
        annual = 11789.4
        monthly = annual / 12
        self.assertEqual(project(*args, annual_withdrawal=monthly * 12, withdrawal_years=25),
                         project(*args, annual_withdrawal=annual, withdrawal_years=25))


class ProjectionTests(unittest.TestCase):
    def test_without_waiting_matches_monthly_annuity(self):
        result = project(10000, 300, 3, 0, 0.06)
        monthly_rate = 0.06 / 12
        growth = (1 + monthly_rate) ** 36
        expected = 10000 * growth + 300 * (growth - 1) / monthly_rate
        self.assertAlmostEqual(result.contribution_end, expected)
        self.assertAlmostEqual(result.final, expected)
        self.assertEqual(len(result.yearly_values), 4)
        self.assertEqual(result.full_values, result.yearly_values)

    def test_waiting_compounds_without_deposits(self):
        result = project(2500, 100, 2, 4, 0.08)
        expected = result.contribution_end * (1 + 0.08 / 12) ** 48
        self.assertAlmostEqual(result.final, expected)
        self.assertEqual(result.yearly_values[0], 2500)
        self.assertEqual(result.yearly_values[2], result.contribution_end)
        self.assertEqual(result.yearly_values[6], result.final)

    def test_total_contributed_and_multiple(self):
        result = project(3000, 250, 4, 7, 0.07)
        self.assertEqual(result.contributed, 3000 + 250 * 48)
        self.assertAlmostEqual(result.multiple, result.final / result.contributed)

    def test_inflation_adjusts_final_value_over_both_phases(self):
        result = project(3000, 500, 2, 3, 0.05, inflation=0.025)
        self.assertAlmostEqual(result.real_final, result.final / 1.025 ** 5)
        self.assertLess(result.real_final, result.final)

    def test_indexed_deposits_increase_each_contribution_year(self):
        result = project(1000, 100, 3, 1, 0, inflation=0.10, index_contributions=True)
        for actual, expected in zip(result.yearly_values, (1000, 2200, 3520, 4972, 4972)):
            self.assertAlmostEqual(actual, expected)
        self.assertAlmostEqual(result.contributed, 4972)

    def test_zero_return_keeps_every_deposit_at_face_value(self):
        result = project(10000, 200, 3, 5, 0)
        self.assertEqual(result.final, result.contributed)
        self.assertEqual(result.multiple, 1)

    def test_known_projection(self):
        result = project(42852, 1200, 5, 10, 0.07)
        self.assertAlmostEqual(result.final, 294736.05, places=2)

    def test_without_contribution_years_only_start_grows(self):
        result = project(1000, 200, 0, 1, -0.06)
        self.assertEqual(result.contribution_end, 1000)
        self.assertEqual(result.contributed, 1000)
        self.assertAlmostEqual(result.final, 1000 * (1 - 0.06 / 12) ** 12)

    def test_no_capital_or_horizon(self):
        result = project(0, 100, 0, 0, 0.07)
        self.assertEqual(result.yearly_values, (0,))
        self.assertEqual(result.final, result.real_final)
        self.assertIsNone(result.multiple)

    def test_withdrawals_can_increase_with_inflation(self):
        fixed = project(1000, 0, 0, 0, 0, inflation=0.10,
                        annual_withdrawal=100, withdrawal_years=3, index_withdrawals=False)
        indexed = project(1000, 0, 0, 0, 0, inflation=0.10,
                          annual_withdrawal=100, withdrawal_years=3)
        self.assertEqual(fixed.withdrawal_values, (1000, 900, 800, 700))
        for actual, expected in zip(indexed.withdrawal_values, (1000, 900, 790, 669), strict=True):
            self.assertAlmostEqual(actual, expected)
        self.assertAlmostEqual(indexed.final, 669)
        self.assertAlmostEqual(indexed.real_final, 669 / 1.10 ** 3)
        self.assertIsNone(indexed.depletion_year)

    def test_depletion_year_is_relative_to_retirement_and_balance_stays_zero(self):
        for start in (200, 250):
            with self.subTest(start=start):
                result = project(start, 0, 1, 2, 0, annual_withdrawal=100,
                                 withdrawal_years=4, index_withdrawals=False)
                expected_year = 2 if start == 200 else 3
                self.assertEqual(result.depletion_year, expected_year)
                self.assertEqual(result.withdrawal_values[expected_year:], (0,) * (5 - expected_year))
                self.assertEqual(result.final, 0)

    def test_chart_series_continues_through_withdrawals_without_repeating_opening(self):
        args = (100, 10, 1, 2, 0)
        before_retirement = project(*args)
        result = project(*args, annual_withdrawal=100, withdrawal_years=4, index_withdrawals=False)

        retirement_start = 3
        self.assertEqual(len(result.full_values), retirement_start + 4 + 1)
        self.assertEqual(result.yearly_values, before_retirement.yearly_values)
        self.assertEqual(result.yearly_values[-1], result.withdrawal_values[0])
        self.assertEqual(result.full_values[retirement_start:], (220, 120, 20, 0, 0))
        self.assertEqual(result.full_values[retirement_start + result.depletion_year], 0)

    def test_contributed_values_stay_flat_during_waiting_and_withdrawals(self):
        for indexed, second_year_total in ((False, 3400), (True, 3520)):
            with self.subTest(indexed=indexed):
                result = project(1000, 100, 2, 1, 0.06, inflation=0.10,
                                 index_contributions=indexed, annual_withdrawal=5000,
                                 withdrawal_years=2)
                expected = (1000, 2200) + (second_year_total,) * 4
                self.assertEqual(len(result.contributed_values), len(result.full_values))
                for actual, total in zip(result.contributed_values, expected, strict=True):
                    self.assertAlmostEqual(actual, total)
                self.assertEqual(result.contributed_values[-1], result.contributed)
                self.assertEqual(result.final, 0)

    def test_zero_withdrawals_are_equivalent_to_extra_waiting(self):
        previous = project(1500, 200, 2, 7, 0.07)
        result = project(1500, 200, 2, 3, 0.07, annual_withdrawal=0, withdrawal_years=4)
        self.assertEqual(result.full_values, previous.full_values)
        self.assertEqual(result.withdrawal_values, previous.yearly_values[5:])
        self.assertEqual(result.final, previous.final)
        self.assertEqual(result.real_final, previous.real_final)
        self.assertEqual(result.contributed, previous.contributed)
        self.assertIsNone(result.depletion_year)

    def test_withdrawal_amount_is_ignored_when_phase_is_disabled(self):
        previous = project(1000, 100, 2, 3, 0.07)
        result = project(1000, 100, 2, 3, 0.07, annual_withdrawal=500)
        self.assertEqual(result, previous)
        self.assertEqual(result.withdrawal_values, ())

    def test_known_balance_with_withdrawals_before_growth_and_no_more_deposits(self):
        growth = (1 + 0.12 / 12) ** 12
        result = project(1000, 200, 0, 1, 0.12, annual_withdrawal=100,
                         withdrawal_years=2, index_withdrawals=False)
        opening = 1000 * growth
        first_end = (opening - 100) * growth
        final = (first_end - 100) * growth
        for actual, expected in zip(result.withdrawal_values, (opening, first_end, final), strict=True):
            self.assertAlmostEqual(actual, expected)
        self.assertAlmostEqual(result.final, final)
        self.assertEqual(result.contributed, 1000)
        self.assertEqual(result.full_values[1:], result.withdrawal_values)
