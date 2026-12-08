import unittest

from simulation import project


class ProjectionTests(unittest.TestCase):
    def test_without_waiting_matches_monthly_annuity(self):
        result = project(10000, 300, 3, 0, 0.06)
        monthly_rate = 0.06 / 12
        growth = (1 + monthly_rate) ** 36
        expected = 10000 * growth + 300 * (growth - 1) / monthly_rate
        self.assertAlmostEqual(result.contribution_end, expected)
        self.assertAlmostEqual(result.final, expected)
        self.assertEqual(len(result.yearly_values), 4)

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
