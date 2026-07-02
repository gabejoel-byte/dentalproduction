import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from services import calculations as calc


class TestIsraelEntry(unittest.TestCase):
    def test_net_production_removes_vat(self):
        self.assertAlmostEqual(calc.net_production(1080.0, 1.18), 915.2542373, places=5)

    def test_net_production_none_gross(self):
        self.assertEqual(calc.net_production(None, 1.18), 0.0)

    def test_wage_is_net_times_percentage(self):
        net = calc.net_production(1080.0, 1.18)
        wage = calc.israel_wage(net, 0.40)
        self.assertAlmostEqual(wage, 366.1016949, places=5)

    def test_shift_hours(self):
        self.assertEqual(calc.shift_hours("08:00", "14:00"), 6.0)
        self.assertEqual(calc.shift_hours("09:00", "16:00"), 7.0)

    def test_shift_hours_missing(self):
        self.assertIsNone(calc.shift_hours(None, "14:00"))
        self.assertIsNone(calc.shift_hours("08:00", None))

    def test_hourly_wage(self):
        self.assertAlmostEqual(calc.hourly_wage(366.1016949, 6.0), 61.01694915, places=4)

    def test_hourly_wage_zero_hours(self):
        self.assertIsNone(calc.hourly_wage(100, 0))
        self.assertIsNone(calc.hourly_wage(100, None))

    def test_kochava_gets_nonzero_wage_with_50_percent(self):
        # regression test for the source spreadsheet's bug where Dana Dental
        # Kochava fell through to an implicit 0% and always earned nothing
        computed = calc.israel_entry_computed(2000.0, 0.50, "09:00", "16:00", 1.18)
        self.assertGreater(computed["wage"], 0)
        self.assertAlmostEqual(computed["wage"], (2000.0 / 1.18) * 0.5, places=5)

    def test_full_entry_matches_known_source_row(self):
        # source row: gross=1080, clinic=Shen Barama (40%), shift 08:00-14:00
        computed = calc.israel_entry_computed(1080.0, 0.40, "08:00", "14:00", 1.18)
        self.assertAlmostEqual(computed["net_production"], 915.2542373, places=4)
        self.assertAlmostEqual(computed["wage"], 366.1016949, places=4)
        self.assertEqual(computed["total_hours"], 6.0)
        self.assertAlmostEqual(computed["hourly_wage"], 61.01694915, places=4)


    def test_wage_override_bypasses_computed_wage(self):
        computed = calc.israel_entry_computed(
            None, 0.50, None, None, 1.18, wage_override=170.0
        )
        self.assertEqual(computed["wage"], 170.0)
        self.assertIsNone(computed["hourly_wage"])


class TestUsaTrip(unittest.TestCase):
    def test_total_sums_all_line_items(self):
        trip = {
            "house_reimbursement": 614.955, "house_cost": -1229.91,
            "health_insurance": 0, "gas_reimbursement": 0, "gas_cost": 0,
            "flight": 0, "bag_fee": 0, "lab": 0, "adjustments": 319.09,
            "check1": 5000, "check2": 5000, "check3": 3000,
        }
        total = calc.usa_trip_total(trip)
        self.assertAlmostEqual(total, sum(trip.values()), places=5)

    def test_total_treats_missing_fields_as_zero(self):
        self.assertEqual(calc.usa_trip_total({}), 0)

    def test_wage_is_half_of_production(self):
        self.assertEqual(calc.usa_trip_wage(10000, 0.5), 5000)

    def test_daily_average(self):
        self.assertEqual(calc.usa_daily_average(1000, 5), 200)
        self.assertIsNone(calc.usa_daily_average(1000, 0))
        self.assertIsNone(calc.usa_daily_average(1000, None))


class TestOpportunityCost(unittest.TestCase):
    def test_basic_model(self):
        result = calc.opportunity_cost_for_month(
            usa_total_usd=13307.615,
            exchange_rate=3.1,
            israel_avg_hourly_wage=259.4923902,
            missed_hours_per_day=7,
            days_away=7,
            max_monthly_hours=140,
            actual_israel_hours=98,
        )
        self.assertAlmostEqual(result["usa_income_nis"], 13307.615 * 3.1, places=3)
        self.assertEqual(result["missed_hours"], 49)
        self.assertAlmostEqual(result["opportunity_cost"], 49 * 259.4923902, places=3)
        self.assertAlmostEqual(
            result["actual_profit_after_opp_cost"],
            result["usa_income_nis"] - result["opportunity_cost"],
            places=3,
        )
        self.assertEqual(result["difference_vs_max"], 42)

    def test_handles_missing_rate_gracefully(self):
        result = calc.opportunity_cost_for_month(
            usa_total_usd=1000,
            exchange_rate=None,
            israel_avg_hourly_wage=None,
            missed_hours_per_day=7,
            days_away=7,
            max_monthly_hours=140,
            actual_israel_hours=0,
        )
        self.assertEqual(result["usa_income_nis"], 0)
        self.assertIsNone(result["total_theoretical_profit_usd"])


if __name__ == "__main__":
    unittest.main()
