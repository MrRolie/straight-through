"""The desk's termination figures against the four worked examples the author accepted (docs/termination-examples.md,
with the Rounding rule of docs/termination.md). The figures below are copied from that page, not computed here.

Needs the CIA workbook (CPM_WORKBOOK, or data/runtime/sources/cia/cpm2014-tables1.xlsx): without it the value tests
are SKIPPED, which unittest reports as not run, never as passed."""
import json
import os
import subprocess
import sys
import tempfile
import unittest
from datetime import date

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
os.environ.setdefault("FIGURES", os.path.join(ROOT, "rules", "figures.json"))
os.environ.setdefault("RULES", os.path.join(ROOT, "rules"))
os.environ.setdefault("PLAN_DATA", os.path.join(ROOT, "plan", "plan-data.json"))
os.environ.setdefault("CPM_WORKBOOK", os.path.join(ROOT, "data", "runtime", "sources", "cia", "cpm2014-tables1.xlsx"))
sys.path.insert(0, os.path.join(ROOT, "services", "desk"))
import calc  # noqa: E402
import termination  # noqa: E402

# member, last day: deferred annual, earliest unreduced, low, high, first payment (low, high), balance (low, high),
# s. 8517 limit, cash above it (low, high), refund
EXAMPLES = {
    ("VB100003", "2026-11-01"): (66416.24, "2033-12-01", 714036.90, 915552.74, (671194.69, 860619.58),
                                 (42842.21, 54933.16), 647421.87, (66615.03, 268130.87), "no"),
    ("VB100018", "2026-10-15"): (64060.49, "2027-01-01", 962722.92, 1156544.99, (904959.54, 1087152.29),
                                 (57763.38, 69392.70), 664403.76, (298319.16, 492141.23), "no"),
    ("VB100020", "2026-09-30"): (16645.18, "2037-05-01", 151474.28, 198236.91, (142385.82, 186342.70),
                                 (9088.46, 11894.21), 161170.95, (0.00, 37065.96), "no"),
    ("VB100129", "2026-08-21"): (25597.32, "2038-12-01", 206661.08, 274978.89, (194261.42, 258480.16),
                                 (12399.66, 16498.73), 237753.55, (0.00, 37225.34), "no"),
}


def members():
    with tempfile.TemporaryDirectory() as d:
        out = os.path.join(d, "m.json")
        subprocess.run([sys.executable, "-I", os.path.join(ROOT, "members", "generate.py"), "--out", out], check=True)
        return {m["member_no"]: m for m in json.load(open(out, encoding="utf-8"))["members"]}


class Dates(unittest.TestCase):
    def test_frozen_points(self):
        dob = date(1975, 5, 2)
        self.assertEqual(termination.reduction_months(dob, 269, date(2030, 6, 1)), 83)
        self.assertEqual(termination.reduction_months(dob, 269, date(2037, 5, 1)), 0)    # less than a month before 62

    def test_rates_without_fallback(self):
        with self.assertRaises(termination.statutes.Unavailable):
            termination.published_rates(date(2026, 12, 10))

    def test_8517_interpolates_from_49(self):
        self.assertAlmostEqual(termination.factor_8517(49.5), 9.2)
        self.assertEqual(termination.factor_8517(45.2), 9.0)
        self.assertEqual(termination.factor_8517(65.5), 12.4)        # falls after 65: no interpolation


@unittest.skipUnless(os.path.exists(os.environ["CPM_WORKBOOK"]), "the CIA workbook is absent: values NOT RUN")
class WorkedExamples(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        termination.statutes.WORKBOOK = os.environ["CPM_WORKBOOK"]     # another test module may have imported it first
        cls.members = members()

    def test_the_four_examples(self):
        for (no, day), exp in EXAMPLES.items():
            m = dict(self.members[no], employment_last_day=day)
            route, reasons, k = calc.assess(
                {"request_type": "termination", "member_no": no, "surname": m["surname"], "date_of_birth": m["dob"],
                 "termination_date": day, "has_spouse": "yes" if m["spouse"] else "no"},
                m, date(2026, 11, 25), "form", None)
            with self.subTest(no=no):
                self.assertEqual(route, "review")
                got = (k["deferred_annual"], k["earliest_unreduced"], k["low"], k["high"], tuple(k["first_payment"]),
                       tuple(k["balance"]), k["limit_8517"], tuple(k["cash_above_limit"]), k["refund"])
                self.assertEqual(got, exp)

    def test_no_start_on_the_last_day(self):
        """R11: a last day on the first of a month at the transfer cutoff. VB100003's record with its date of birth
        moved to 1971-07-15 (cutoff 2026-08-01). The figures are the separate calculator's (verify/termination.py,
        run 2026-11-26 on this member and request), not the desk's."""
        m = dict(self.members["VB100003"], dob="1971-07-15", employment_last_day="2026-08-01")
        _, _, k = calc.assess({"request_type": "termination", "member_no": "VB100003", "surname": m["surname"],
                               "date_of_birth": m["dob"], "termination_date": "2026-08-01", "has_spouse": "yes"},
                              m, date(2026, 11, 25), "form", None)
        self.assertTrue(k["transfer_right"])
        self.assertEqual(k["earliest_start"], "2026-09-01")
        self.assertEqual((k["low"], k["high"]), (863826.37, 1063027.43))

    def test_unconfirmed_and_past_cutoff(self):
        m = dict(self.members["VB100003"], employment_last_day="2026-10-31")
        _, reasons, _ = calc.assess({"request_type": "termination", "member_no": "VB100003", "surname": m["surname"],
                                     "date_of_birth": m["dob"], "termination_date": "2026-11-01", "has_spouse": "yes"},
                                    m, date(2026, 11, 25), "form", None)
        self.assertTrue(any("differs from the plan's record" in r for r in reasons))
        m = dict(self.members["VB100139"], employment_last_day="2026-11-02")
        _, reasons, k = calc.assess({"request_type": "termination", "member_no": "VB100139", "surname": m["surname"],
                                     "date_of_birth": m["dob"], "termination_date": "2026-11-02", "has_spouse": "yes"},
                                    m, date(2026, 11, 25), "form", None)
        self.assertTrue(any("58(5)" in r for r in reasons))
        self.assertNotIn("low", k)


class RetirementOfADeferredMember(unittest.TestCase):
    def test_goes_to_review(self):
        m = {"member_no": "VB1", "surname": "Roy", "dob": "1965-03-10", "joined": "1995-01-01", "sex": "M",
             "email": "a@b.test", "spouse": None, "employment_last_day": "2026-06-30",
             "earnings": {str(y): 60000.0 for y in range(2018, 2027)}}
        route, reasons, _ = calc.assess({"request_type": "retirement", "member_no": "VB1", "surname": "Roy",
                                         "date_of_birth": "1965-03-10", "requested_retirement_date": "2027-04-01",
                                         "has_spouse": "no"}, m, date(2026, 11, 25), "form", None)
        self.assertEqual(route, "review")
        self.assertTrue(any("employment ended" in r for r in reasons))


if __name__ == "__main__":
    unittest.main()
