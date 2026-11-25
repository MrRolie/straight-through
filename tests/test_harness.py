"""Unit checks of how the harness sorts an amount difference: the open question on plan 5.3 (a part month of
reduction) only when the oracle's own figures with one more month give the desk's amount to the cent AND the
date that ends the reduction is mid-month; everything else is another difference."""
import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "harness"))
import run  # noqa: E402

# 24 000.00 a year, 10 complete months of reduction: one month more gives 24000 * (1 - 0.0025 * 11) / 12 = 1945.00
O = {"normal_annual": "24000.00", "s8504_limit": None, "reduction_months": 10,
     "birthday_62": "2028-03-15", "points_85_date": None}


class Classify(unittest.TestCase):
    def test_part_month_mid_month_is_the_open_question(self):
        self.assertEqual(run.classify(O, "1945.00"), "open_question")

    def test_end_on_the_first_is_another_difference(self):
        # the reduction ends on the 1st: there is no part month, so a one-month gap is not the open question
        self.assertEqual(run.classify({**O, "birthday_62": "2028-03-01"}, "1945.00"), "other")

    def test_earlier_end_date_decides(self):
        # the 85-point date comes first and falls on the 1st: other, whatever the 62nd birthday is
        self.assertEqual(run.classify({**O, "points_85_date": "2027-12-01"}, "1945.00"), "other")
        self.assertEqual(run.classify({**O, "points_85_date": "2027-12-09"}, "1945.00"), "open_question")

    def test_other_amount_is_another_difference(self):
        self.assertEqual(run.classify(O, "1945.01"), "other")
        self.assertEqual(run.classify(O, "1950.00"), "other")     # what 10 months gives, not one more

    def test_cap_applies_before_the_reduction(self):
        # capped at 12 000.00: one month more gives 972.50, and the uncapped figure is not accepted
        capped = {**O, "s8504_limit": "12000.00"}
        self.assertEqual(run.classify(capped, "972.50"), "open_question")
        self.assertEqual(run.classify(capped, "1945.00"), "other")

    def test_no_reduction_figures_is_another_difference(self):
        self.assertEqual(run.classify({**O, "reduction_months": None}, "1945.00"), "other")


if __name__ == "__main__":
    unittest.main()
