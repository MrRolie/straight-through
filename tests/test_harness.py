"""Unit checks of how the harness compares the desk's legal checks with the oracle's (fields as verify/README.md
names them): never a match while the oracle gives no result or refuses, and a difference in pass/fail or in any
mapped value is reported as a disagreement."""
import copy
import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "harness"))
import run  # noqa: E402

CORNERS = [{"s1": a, "s2": b, "rate_10y": 0.037, "rate_after": 0.044, "value_early": 1000.0, "value_normal": 900.0,
            "pass": True} for a in (0.0, 0.015) for b in (0.0, 0.015)]
DESK = {"s8503": {"pass": True, "y_months": 7, "end": "2027-10-17", "limit_annual": 10189.18, "annual": 9566.94},
        "s72": {"pass": True, "rates_month": "2026-10", "corners": CORNERS}}
ORACLE = {"s8503": {"pass": True, "y_months": 7, "earliest_date": "2027-10-17", "limit": "10189.1834", "annual": "9566.94"},
          "s72": {"applicable": True, "pass": True, "rates_month": "2026-10",
                  "corners": [{"member_table": "M", "s1": str(c["s1"]), "s2": str(c["s2"]), "i_first_10": "0.037",
                               "i_after_10": "0.044", "early_value": "1000.004", "normal_value": "899.996", "pass": True}
                              for c in CORNERS]}}


class CompareLegal(unittest.TestCase):
    def test_no_oracle_result_is_not_compared(self):
        self.assertEqual(run.compare_legal(DESK, {"monthly": "797.24"}), {"s8503": "not compared", "s72": "not compared"})

    def test_oracle_refusal_is_not_compared(self):
        o = copy.deepcopy(ORACLE)
        o["s72"].update(**{"pass": None, "refused": "workbook absent"})
        self.assertTrue(run.compare_legal(DESK, o)["s72"].startswith("not compared"))

    def test_agreement(self):
        self.assertEqual(run.compare_legal(DESK, ORACLE), {"s8503": "agree", "s72": "agree"})

    def test_disagreements(self):
        o = copy.deepcopy(ORACLE)
        o["s8503"]["limit"] = "10189.21"
        o["s72"]["corners"][2]["normal_value"] = "900.50"        # 5.6e-4 relative: a real difference
        r = run.compare_legal(DESK, o)
        self.assertEqual(r["s8503"], "disagree: limit_annual")
        self.assertEqual(r["s72"], "disagree: value_normal at 0.015/0.0")
        o = copy.deepcopy(ORACLE)
        o["s8503"]["pass"], o["s72"]["rates_month"] = False, "2026-09"
        r = run.compare_legal(DESK, o)
        self.assertTrue(r["s8503"].startswith("disagree: pass") and r["s72"].startswith("disagree: rates_month"))

    def test_a_field_absent_on_one_side_is_a_difference(self):
        d = copy.deepcopy(DESK)
        del d["s8503"]["limit_annual"]
        self.assertEqual(run.compare_legal(d, ORACLE)["s8503"], "disagree: limit_annual")
        o = copy.deepcopy(ORACLE)
        del o["s8503"]["earliest_date"]
        self.assertEqual(run.compare_legal(DESK, o)["s8503"], "disagree: end")
        o = copy.deepcopy(ORACLE)
        del o["s72"]["corners"][0]["normal_value"]
        self.assertTrue(run.compare_legal(DESK, o)["s72"].startswith("disagree: value_normal"))

    def test_desk_without_the_check(self):
        self.assertTrue(run.compare_legal({}, ORACLE)["s8503"].startswith("disagree"))
        o = copy.deepcopy(ORACLE)
        o["s72"]["applicable"] = False
        self.assertEqual(run.compare_legal({"s8503": DESK["s8503"]}, o)["s72"], "agree")


if __name__ == "__main__":
    unittest.main()


class CompareStartOptions(unittest.TestCase):
    """Past the transfer cutoff: every start option's date, reduction, annual and monthly amounts. The calculator
    gives no monthly amount: its exact annual / 12, rounded half up once (README fields `annual`, `annual_cents`)."""
    DESK = [{"commencement": "2026-12-01", "reduction_months": 82, "annual": 25174.81, "monthly": 2097.90}]
    ORACLE = [{"commencement": "2026-12-01", "reduction_months": 82, "annual": "25174.807398",
               "annual_cents": "25174.81"}]

    def test_agreement(self):
        self.assertFalse(run.options_differ(self.DESK, self.ORACLE))

    def test_a_monthly_amount_a_cent_off(self):
        desk = [dict(self.DESK[0], monthly=2097.91)]
        self.assertTrue(run.options_differ(desk, self.ORACLE))

    def test_an_annual_amount_a_cent_off(self):
        desk = [dict(self.DESK[0], annual=25174.80)]
        self.assertTrue(run.options_differ(desk, self.ORACLE))


class SendDay(unittest.TestCase):
    """The label's `received` is the day the desk dates the receipt: the Québec calendar date (R27)."""

    def test_evening_on_the_last_day_of_a_month(self):
        from datetime import date, datetime, timezone
        self.assertEqual(run.send_day(datetime(2026, 12, 1, 1, 48, tzinfo=timezone.utc)), date(2026, 11, 30))
        self.assertEqual(run.send_day(datetime(2026, 12, 1, 5, 0, tzinfo=timezone.utc)), date(2026, 12, 1))
