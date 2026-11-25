"""Unit checks of how the harness compares the desk's legal checks with the oracle's: never a match while the
oracle gives no result, and a disagreement on pass/fail or on any value both report is reported as one."""
import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "harness"))
import run  # noqa: E402

DESK = {"s8503": {"pass": True, "y_months": 7, "limit_annual": 10189.18},
        "s72": {"pass": True, "rates_month": "2026-10", "min_margin": 38549.77, "corners": [{"pass": True}]}}


class CompareLegal(unittest.TestCase):
    def test_no_oracle_result_is_not_compared(self):
        self.assertEqual(run.compare_legal(DESK, {"monthly": "797.24"}), {"s8503": "not compared", "s72": "not compared"})

    def test_agreement(self):
        o = {"s8503": {"pass": True, "y_months": 7, "limit_annual": "10189.18"}, "s72": {"pass": True, "rates_month": "2026-10"}}
        self.assertEqual(run.compare_legal(DESK, o), {"s8503": "agree", "s72": "agree"})

    def test_pass_fail_or_value_disagreement(self):
        o = {"s8503": {"pass": True, "y_months": 7, "limit_annual": "10189.19"}, "s72": {"pass": False}}
        self.assertEqual(run.compare_legal(DESK, o), {"s8503": "disagree", "s72": "disagree"})
        o = {"s8503": {"pass": True, "y_months": 8}, "s72": {"pass": True, "rates_month": "2026-09"}}
        self.assertEqual(run.compare_legal(DESK, o), {"s8503": "disagree", "s72": "disagree"})

    def test_desk_without_the_check(self):
        self.assertEqual(run.compare_legal({}, {"s8503": {"pass": True}})["s8503"], "desk did not run it")


if __name__ == "__main__":
    unittest.main()
