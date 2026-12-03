"""Hand-worked cases for verify/year_end.py (docs/worked-examples.md, "Year-end recompute"; FICTIONAL plan).
Run: python3 -I -m unittest discover -s verify -p 'test_year_end.py'"""
import os
import sys
import unittest
from datetime import date
from decimal import Decimal

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import year_end as recompute  # noqa: E402  (verify/year_end.py)


class Payments(unittest.TestCase):
    def test_counted_from_the_retirement_date_to_the_day(self):
        start = date(2027, 1, 1)
        self.assertEqual(recompute.payments(start, date(2026, 12, 31)), 0)     # not started
        self.assertEqual(recompute.payments(start, date(2027, 1, 1)), 1)       # the first, that day
        self.assertEqual(recompute.payments(start, date(2027, 1, 20)), 1)
        self.assertEqual(recompute.payments(start, date(2027, 3, 1)), 3)       # January, February, March
        self.assertEqual(recompute.payments(date(2027, 6, 1), date(2027, 1, 20)), 0)


class Offset(unittest.TestCase):
    """Act s. 163.1: the greater of 25% of the payment and 1/12 of the debt, at most 50% of the payment."""

    def test_a_quarter_of_the_payment(self):
        # 1,200 owed, payments of 3,000: max(750, min(100, 1,500)) = 750; 750 + 450
        self.assertEqual(recompute.offset(Decimal("1200"), Decimal("3000")),
                         {"per_payment": "750.00", "payments": 2, "last": "450.00"})

    def test_capped_at_half_the_payment(self):
        # 24,000 owed, payments of 1,000: max(250, min(2,000, 500)) = 500; 48 payments of 500
        self.assertEqual(recompute.offset(Decimal("24000"), Decimal("1000")),
                         {"per_payment": "500.00", "payments": 48, "last": "500.00"})

    def test_a_twelfth_between_the_two(self):
        # 4,800 owed, payments of 1,000: max(250, min(400, 500)) = 400; 12 payments of 400
        self.assertEqual(recompute.offset(Decimal("4800"), Decimal("1000")),
                         {"per_payment": "400.00", "payments": 12, "last": "400.00"})

    def test_a_twelfth_cut_to_the_cent(self):
        # 4,000 owed, payments of 1,000: 1/12 = 333.333...; cut to 333.33; 12 x 333.33 = 3,999.96, a 13th of 0.04
        self.assertEqual(recompute.offset(Decimal("4000"), Decimal("1000")),
                         {"per_payment": "333.33", "payments": 13, "last": "0.04"})

    def test_the_ceiling_is_never_passed(self):
        # payment 2,517.95: 25% = 629.4875, cut to 629.48 (half up, 629.49, would pass the Act's ceiling)
        self.assertEqual(recompute.offset(Decimal("100"), Decimal("2517.95")),
                         {"per_payment": "629.48", "payments": 1, "last": "100.00"})


class ExampleR(unittest.TestCase):
    """Born 1962-01-15, joined 1990-01-01, retiring 2027-01-01: 444 months of service, 64 years 11 months of age
    (unreduced, plan 5.2). Earnings 60,000 (2024), 62,000 (2025), 64,000 on record for 2026, 61,000 paid. Average YMPE
    (68,500 + 71,300 + 74,600) / 3 = 71,466.67 is above both FAEs, so the pension is 37 x 1.3% x FAE:
    37 x 0.013 x 62,000 = 29,822.00 (2,485.1667 a month: 2,485.17); 37 x 0.013 x 61,000 = 29,341.00 (2,445.0833:
    2,445.08). On 2027-01-20 one payment was made: 40.09 overpaid; 25% of 2,445.08 is 611.27, so one reduction."""
    M = {"dob": "1962-01-15", "joined": "1990-01-01", "spouse": None,
         "earnings": {"2024": 60000, "2025": 62000, "2026": 64000}}

    def test_lower(self):
        v = recompute.expected_recompute(self.M, "2027-01-01", {"2026": {"base_paid": 61000, "bonus": 0}}, "2027-01-20")
        self.assertEqual((v["estimate_monthly"], v["estimate_annual"]), ("2485.17", "29822.00"))
        self.assertEqual((v["revised_monthly"], v["revised_annual"]), ("2445.08", "29341.00"))
        self.assertEqual((v["changed"], v["direction"], v["monthly_difference"]), (True, "lower", "-40.09"))
        self.assertEqual((v["payments_at_estimate"], v["adjustment"]), (1, "-40.09"))
        self.assertEqual(v["offset"], {"per_payment": "611.27", "payments": 1, "last": "40.09"})

    def test_counted_again_after_the_first_of_the_month(self):
        """Recomputed on 2027-01-20, counted again on 2027-02-03 (the approval, after the February payment): two
        payments at the estimate, 80.18 overpaid; 25% of 2,445.08 is 611.27, so one reduction."""
        v = recompute.expected_recompute(self.M, "2027-01-01", {"2026": {"base_paid": 61000, "bonus": 0}}, "2027-01-20",
                                         "2027-02-03")
        self.assertEqual((v["payments_at_estimate"], v["adjustment"]), (2, "-80.18"))
        self.assertEqual(v["offset"], {"per_payment": "611.27", "payments": 1, "last": "80.18"})

    def test_a_bonus_is_not_base_salary(self):
        """Paid the 64,000 on record and a 5,000 bonus: plan 2.3 counts base salary only, so nothing changes."""
        v = recompute.expected_recompute(self.M, "2027-01-01", {"2026": {"base_paid": 64000, "bonus": 5000}},
                                         "2027-01-20")
        self.assertEqual((v["changed"], v["revised_monthly"], v["adjustment"], v["offset"]),
                         (False, "2485.17", "0", None))

    def test_higher_three_payments(self):
        """66,000 paid: FAE 62,666.67; 37 x 0.013 x 62,666.67 = 30,142.67 (2,511.89 a month), 26.72 more; on
        2027-03-01 three payments were made: 80.16 owed to the member."""
        v = recompute.expected_recompute(self.M, "2027-01-01", {"2026": {"base_paid": 66000, "bonus": 0}}, "2027-03-01")
        self.assertEqual((v["revised_monthly"], v["direction"], v["monthly_difference"]), ("2511.89", "higher", "26.72"))
        self.assertEqual((v["payments_at_estimate"], v["adjustment"], v["offset"]), (3, "80.16", None))


class OpenYears(unittest.TestCase):
    """Plan 2.4 as chosen on R36 (2026-12-01): a year is an estimate until the old system's year-end screen shows it
    final at the figure on record. Example R's member retiring 2027-01-01: FAE years 2024, 2025, 2026."""
    M = ExampleR.M

    def F(self, y, base=None):
        return {"final": True, "base_paid": self.M["earnings"][y] if base is None else base}

    def test_until_the_mark(self):
        self.assertEqual(recompute.open_years(self.M, "2027-01-01", {"2024": self.F("2024"), "2025": self.F("2025")}),
                         [2026])
        self.assertEqual(recompute.open_years(self.M, "2027-01-01", {y: self.F(y) for y in ("2024", "2025", "2026")}),
                         [])

    def test_a_screen_not_read_shows_nothing_final(self):
        self.assertEqual(recompute.open_years(self.M, "2027-01-01", None), [2024, 2025, 2026])
        self.assertEqual(recompute.open_years(self.M, "2027-01-01", {"2024": {"final": False, "base_paid": 60000},
                                                                     "2025": self.F("2025")}), [2024, 2026])

    def test_only_true_is_final(self):
        for odd in (1, "true", "no"):
            self.assertEqual(recompute.open_years(self.M, "2027-01-01", {y: dict(self.F(y), final=odd)
                                                                         for y in ("2024", "2025", "2026")}),
                             [2024, 2025, 2026], odd)

    def test_a_mark_at_another_figure_is_an_estimate(self):
        """The year-end screen marks 2026 final at 63,500.00 while the earnings screen shows 64,000.00 (the screens
        read at different moments): 2026 stays an estimate. One cent apart is apart; the same figure is final."""
        marks = {"2024": self.F("2024"), "2025": self.F("2025")}
        for base, want in ((63500, [2026]), (63999.99, [2026]), (64000.00, []), (None, [2026])):
            mark = {"final": True, "base_paid": base}
            self.assertEqual(recompute.open_years(self.M, "2027-01-01", dict(marks, **{"2026": mark})), want, base)

    def test_no_earnings_nothing_to_confirm(self):
        m = dict(self.M, earnings={"2025": 62000, "2026": 64000})              # not a member in 2024
        self.assertEqual(recompute.open_years(m, "2027-01-01", {"2025": {"final": True, "base_paid": 62000}}), [2026])


if __name__ == "__main__":
    unittest.main()
