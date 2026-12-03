"""The desk's termination figures against the four worked examples the author chose to keep as drafted (docs/termination-examples.md,
with the Rounding rule of docs/termination.md). The figures below are copied from that page, not computed here.

Needs the CIA workbook (CPM_WORKBOOK, or data/runtime/sources/cia/cpm2014-tables1.xlsx): without it the value tests
are SKIPPED, which unittest reports as not run, never as passed."""
import json
import os
import subprocess
import sys
import tempfile
import unittest
from decimal import Decimal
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

    def test_29_february(self):
        """Reading R16 (chosen by the author from the project's proposals, 2026-11-25): a 29 February birthday falls on 28 February in a common year, and a
        month whose start day does not exist ends on the month's last day."""
        dob = date(1972, 2, 29)
        nrd = termination.normal_retirement_date(dob)
        self.assertEqual(nrd, date(2037, 3, 1))
        self.assertEqual(termination.start_dates(dob, date(2026, 11, 20), nrd)[0], date(2027, 3, 1))
        self.assertEqual(termination.reduction_months(dob, 200, date(2034, 2, 1)), 0)    # 62 on 28 February 2034
        self.assertEqual(calc.birthday(dob, 62), date(2034, 2, 28))
        self.assertEqual(calc.months_between(dob, date(2034, 2, 28)), 744)
        self.assertEqual(calc.months_between(dob, date(2034, 2, 27)), 743)

    def test_a_true_half_cent_rounds_up(self):
        """Rounding: VB100308, last day 2026-08-01. FAE (115,268.17 + 117,977.48 + 123,393.99) / 3 = 118,879.88;
        average YMPE 68,800; 325 months. P = 325/12 x (1.3% x 68,800 + 2.0% x 50,079.88) = 325/12 x 1,895.9976
        = 51,349.935 exactly, so 51,349.94. Binary floats put it below the half cent."""
        m = members()["VB100308"]
        exact = calc.exact_pension(m, date(2026, 8, 1), 325)
        self.assertEqual(exact * 1000, 51349935)
        self.assertEqual(str(termination.cents(exact)), "51349.94")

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
        self.assertEqual((k["low"], k["high"]), (863826.37, 1063027.43))     # valued from 2026-09-01 (R11)
        self.assertEqual(k["earliest_start"], "2026-12-01")                    # offered after 2026-11-25 (plan 9.3)

    def test_born_29_february(self):
        """VB100003's record with its date of birth moved to 1972-02-29, last day 2026-11-20. The figures are the
        separate calculator's (verify/termination.py, run 2026-11-26), not the desk's. This case does not tell the
        readings of R16 apart (85 points end the reduction, not the 62nd birthday); test_29_february does."""
        m = dict(self.members["VB100003"], dob="1972-02-29", employment_last_day="2026-11-20")
        _, _, k = calc.assess({"request_type": "termination", "member_no": "VB100003", "surname": m["surname"],
                               "date_of_birth": m["dob"], "termination_date": "2026-11-20", "has_spouse": "yes"},
                              m, date(2026, 11, 25), "form", None)
        self.assertEqual((k["earliest_start"], k["earliest_unreduced"], k["normal_retirement_date"]),
                         ("2027-03-01", "2030-12-01", "2037-03-01"))
        self.assertEqual((k["low"], k["high"]), (849730.64, 1046285.21))

    def test_the_transfer_statement_starts_after_receipt(self):
        """Plan 9.3 as chosen 2026-11-26 (R17) on the transfer statement: born 1971-07-15, last day 2026-07-25,
        received 2026-11-25. The early-start line offers the first of a month after both, 2026-12-01; the value is
        still computed from the termination date's candidates."""
        import desk
        m = dict(self.members["VB100003"], dob="1971-07-15", employment_last_day="2026-07-25", lang="en")
        _, _, k = calc.assess({"request_type": "termination", "member_no": "VB100003", "surname": m["surname"],
                               "date_of_birth": m["dob"], "termination_date": "2026-07-25", "has_spouse": "yes"},
                              m, date(2026, 11, 25), "form", None)
        self.assertIsNotNone(k["low"])
        self.assertEqual(k["earliest_start"], "2026-12-01")
        html = desk.statement({"member": m, "calc": k, "id": 1})
        self.assertIn("the first day of any month from 2026-12-01", html)
        self.assertIn("the pension does not start by itself", html)            # plan 8.1 (card 2026-11-30)
        self.assertIn("Your rights (Act ss. 113, 114)", html)

    def test_ends_that_do_not_bound(self):
        """Section 6: a 3530.06 branch that differs between the ends, or a high end above the low end's value,
        leaves no range and nothing to send."""
        import desk
        real = termination.commuted_value
        m = dict(self.members["VB100003"], employment_last_day="2026-11-01")
        req = {"request_type": "termination", "member_no": "VB100003", "surname": m["surname"], "date_of_birth": m["dob"],
               "termination_date": "2026-11-01", "has_spouse": "yes"}
        def branches(flags):
            return lambda *a: (100.0, {"sop_3530_06": flags.pop(0)})

        def values(cvs):
            return lambda *a: (cvs.pop(0), {"sop_3530_06": True})
        for fake, words in ((branches([True, False]), "applies at one end"),
                            (values([100.0, 200.0]), "exceeds the value at zero")):
            termination.commuted_value = fake
            try:
                _, reasons, k = calc.assess(req, m, date(2026, 11, 25), "form", None)
            finally:
                termination.commuted_value = real
            with self.subTest(words=words):
                self.assertNotIn("low", k)
                self.assertTrue(any(words in r for r in reasons))
                self.assertFalse(desk.drafted({"calc": k}))


class WithoutTheWorkbook(unittest.TestCase):
    """Cases that need no mortality table: past the transfer cutoff (no value is computed), and reasons and flags
    set before any value is. They run under the README's test command, with or without the CIA workbook."""
    @classmethod
    def setUpClass(cls):
        termination.statutes.WORKBOOK = os.environ["CPM_WORKBOOK"]     # another test module may have imported it first
        cls.members = members()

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
        self.assertTrue(k["immediate"])
        # the record was not read through the old system's register (no `records`): not "none" (the author's choice
        # of 2026-12-02), and the s. 99 line is the statement's, not a reason (R83's count)
        self.assertTrue(any("58(5)(b), (g)" in r and "not read in full" in r for r in reasons))
        self.assertFalse(any("Act s. 99" in r for r in reasons))

    def test_past_the_cutoff_options(self):
        """Section 11. VB100139 (born 1971-10-17), last day 2026-11-02. The figures are the separate calculator's
        (verify/termination.py, run 2026-11-26 on this member and request), not the desk's."""
        import desk
        m = dict(self.members["VB100139"], employment_last_day="2026-11-02")
        _, reasons, k = calc.assess({"request_type": "termination", "member_no": "VB100139", "surname": m["surname"],
                                     "date_of_birth": m["dob"], "termination_date": "2026-11-02", "has_spouse": "yes"},
                                    m, date(2026, 11, 25), "form", None)
        self.assertFalse(k["transfer_right"])
        self.assertTrue(k["immediate"])
        self.assertEqual((k["deferred_annual"], k["earliest_unreduced"], k["normal_retirement_date"]),
                         (31666.42, "2033-10-01", "2036-11-01"))
        self.assertEqual(len(k["options"]), 120)
        self.assertEqual([(o["commencement"], o["reduction_months"], o["annual"]) for o in k["options"][:2]],
                         [("2026-12-01", 82, 25174.81), ("2027-01-01", 81, 25253.97)])
        # R14 as the author chose it on 2026-12-02 from the project's proposed options: the value is computed and the s. 66 test run past the cutoff; without
        # the workbook the value cannot be, and the reviewer gets that reason
        self.assertFalse(any("R14" in r for r in reasons))
        if os.path.exists(os.environ["CPM_WORKBOOK"]):
            self.assertIn(k["refund"], ("yes", "no", "to be determined"))
            self.assertIsNotNone(k["low"])
            self.assertEqual(k["refund_threshold"], 14920.0)
        else:
            self.assertEqual(k["refund"], "not computed")
            self.assertTrue(any("value cannot be computed" in r for r in reasons))
        self.assertTrue(desk.drafted({"calc": k}))

    def test_the_month_before_nrd(self):
        """Reading R15: a last day in the month before NRD leaves NRD itself, unreduced. VB100139's record with its
        date of birth moved to 1961-11-10 (NRD 2026-12-01); the separate calculator (verify/termination.py, run
        2026-11-26) also returns the one option 2026-12-01."""
        m = dict(self.members["VB100139"], dob="1961-11-10", employment_last_day="2026-11-20")
        _, _, k = calc.assess({"request_type": "termination", "member_no": "VB100139", "surname": m["surname"],
                               "date_of_birth": m["dob"], "termination_date": "2026-11-20", "has_spouse": "yes"},
                              m, date(2026, 11, 25), "form", None)
        self.assertEqual([(o["commencement"], o["reduction_months"]) for o in k["options"]], [("2026-12-01", 0)])

    def test_born_29_february_past_the_cutoff(self):
        """R16, where the 62nd birthday ends the reduction. VB100401's record with its date of birth moved to
        1968-02-29, last day 2026-09-10, received 2026-11-25 (so the options start 2026-12-01, plan 9.3). The figures
        are the separate calculator's (verify/termination.py at the choices of 2026-11-26, run on this member and
        request), not the desk's."""
        m = dict(self.members["VB100401"], dob="1968-02-29", employment_last_day="2026-09-10")
        _, _, k = calc.assess({"request_type": "termination", "member_no": "VB100401", "surname": m["surname"],
                               "date_of_birth": m["dob"], "termination_date": "2026-09-10",
                               "has_spouse": "yes" if m["spouse"] else "no"}, m, date(2026, 11, 25), "form", None)
        self.assertFalse(k["transfer_right"])
        self.assertEqual((k["earliest_unreduced"], k["normal_retirement_date"], len(k["options"])),
                         ("2030-02-01", "2033-03-01", 76))
        got = {o["commencement"]: (o["reduction_months"], o["annual"]) for o in k["options"]}
        self.assertEqual(got["2026-12-01"], (38, 46493.96))
        self.assertEqual(got["2030-01-01"], (1, 51246.11))
        self.assertEqual(got["2030-02-01"], (0, 51374.55))
        # every option, against the separate calculator run now on the same record and request
        oracle = separate_calculator()
        o = oracle.expected_termination({x: m[x] for x in ("dob", "joined", "earnings", "spouse", "sex")}, "2026-09-10",
                                        {"termination_date": "2026-09-10", "received": "2026-11-25",
                                         "record_last_day": "2026-09-10", "channel": "form"})
        self.assertEqual([(x["commencement"], x["reduction_months"], f"{x['annual']:.2f}") for x in k["options"]],
                         [(x["commencement"], x["reduction_months"], f"{float(x['annual_cents']):.2f}") for x in o["options"]])

    def test_section11_examples(self):
        """The four section 11 examples of docs/termination-examples.md (figures from the separate calculator,
        kept as drafted 2026-11-26 and computed again under the choices): P, E, the pension at E yearly and monthly, the
        earliest unreduced start offered, the number of options."""
        cases = {("VB100480", "2026-08-13", "2026-11-26"): (3289.00, "2026-12-01", 2877.88, 239.82, "2031-02-01", 88),
                 ("VB100139", "2026-11-02", "2026-11-25"): (31666.42, "2026-12-01", 25174.81, 2097.90, "2033-10-01", 120),
                 ("VB100477", "2026-11-16", "2026-11-20"): (38264.90, "2026-12-01", 38264.90, 3188.74, "2026-12-01", 36),
                 ("VB100074", "2026-11-13", "2026-11-20"): (26600.59, "2026-12-01", 26600.59, 2216.72, "2026-12-01", 1)}
        for (no, last, received), exp in cases.items():
            m = dict(self.members[no], employment_last_day=last)
            _, _, k = calc.assess({"request_type": "termination", "member_no": no, "surname": m["surname"],
                                   "date_of_birth": m["dob"], "termination_date": last,
                                   "has_spouse": "yes" if m["spouse"] else "no"},
                                  m, date.fromisoformat(received), "email", None)
            with self.subTest(no=no):
                self.assertEqual((k["deferred_annual"], k["earliest_start"], k["earliest_annual"], k["earliest_monthly"],
                                  k["unreduced_offered"], len(k["options"])), exp)

    def test_starts_after_receipt(self):
        """Plan 9.3 as chosen 2026-11-26 (R17): the drill's case shape (term_heldout2 row 0005), VB100480, last day
        2026-08-13. Received 2026-11-26, the earliest start is 2026-12-01, not 2026-09-01; received 2026-08-20, it is
        2026-09-01. No past-start note can arise."""
        import desk
        m = dict(self.members["VB100480"], employment_last_day="2026-08-13")
        req = {"request_type": "termination", "member_no": "VB100480", "surname": m["surname"], "date_of_birth": m["dob"],
               "termination_date": "2026-08-13", "has_spouse": "yes" if m["spouse"] else "no"}
        _, reasons, k = calc.assess(req, m, date(2026, 11, 26), "email", None)
        self.assertEqual((k["earliest_start"], k["options"][0]["commencement"]), ("2026-12-01", "2026-12-01"))
        self.assertTrue(all(o["commencement"] > "2026-11-26" for o in k["options"]))
        html = desk.statement({"member": m, "calc": k, "id": 1})
        self.assertNotIn("already past", html)
        fr = desk.statement({"member": dict(m, lang="fr"), "calc": k, "id": 1})
        self.assertIn(" %", fr)
        self.assertRegex(fr, r"\d\u202f\d{3},\d{2} \$")                       # French money
        _, _, k = calc.assess(req, m, date(2026, 8, 20), "email", None)
        self.assertEqual(k["earliest_start"], "2026-09-01")

    def test_received_on_or_after_nrd(self):
        """Plan 9.3 and 7.1: a request received on or after NRD leaves no start to offer: review, no statement.
        VB100139's record with its date of birth moved to 1961-11-10 (NRD 2026-12-01), last day 2026-11-20, the
        request received 2026-12-01."""
        import desk
        m = dict(self.members["VB100139"], dob="1961-11-10", employment_last_day="2026-11-20")
        _, reasons, k = calc.assess({"request_type": "termination", "member_no": "VB100139", "surname": m["surname"],
                                     "date_of_birth": m["dob"], "termination_date": "2026-11-20", "has_spouse": "yes"},
                                    m, date(2026, 12, 1), "form", None)
        self.assertNotIn("options", k)
        self.assertTrue(any("postponed" in r for r in reasons))
        self.assertFalse(desk.drafted({"calc": k}))

    def test_the_r3_window(self):
        """Reading R3's window: born 1971-07-15 (55 on 2026-07-15, cutoff 2026-08-01), last day 2026-07-25: a transfer
        right, and a reason that the 58(5)(a) and (b) lines are not on the transfer statement."""
        m = dict(self.members["VB100003"], dob="1971-07-15", employment_last_day="2026-07-25")
        _, reasons, k = calc.assess({"request_type": "termination", "member_no": "VB100003", "surname": m["surname"],
                                     "date_of_birth": m["dob"], "termination_date": "2026-07-25", "has_spouse": "yes"},
                                    m, date(2026, 11, 25), "form", None)
        self.assertTrue(k["transfer_right"])
        self.assertTrue(any("58(5)(a) and (b)" in r for r in reasons))
        self.assertEqual(k["earliest_start"], "2026-12-01")                    # plan 9.3: after the received day

    def test_annuity_policy_from_plan_data(self):
        """The 58(5) statement reads r. 6 s. 58(11) from the plan data, as the transfer statement does."""
        import desk
        m = dict(self.members["VB100139"], employment_last_day="2026-11-02")
        req = {"request_type": "termination", "member_no": "VB100139", "surname": m["surname"], "date_of_birth": m["dob"],
               "termination_date": "2026-11-02", "has_spouse": "yes"}
        plan = json.load(open(os.environ["PLAN_DATA"], encoding="utf-8"))
        with tempfile.TemporaryDirectory() as d:
            path = os.path.join(d, "plan.json")
            json.dump(dict(plan, annuity_purchasing_policy=True), open(path, "w", encoding="utf-8"))
            old, os.environ["PLAN_DATA"] = os.environ["PLAN_DATA"], path
            try:
                _, _, k = calc.assess(req, m, date(2026, 11, 25), "form", None)
            finally:
                os.environ["PLAN_DATA"] = old
        self.assertTrue(k["annuity_purchasing_policy"])
        html = desk.statement({"member": m, "calc": k, "id": 1})
        self.assertTrue("the plan has one" in html or "le régime en a une" in html)


def separate_calculator():
    """verify/termination.py, loaded under its own name (the desk's module is also called termination)."""
    import importlib.util
    sys.path.insert(1, os.path.join(ROOT, "verify"))
    spec = importlib.util.spec_from_file_location("verify_termination", os.path.join(ROOT, "verify", "termination.py"))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


class EarningsWhileAMember(unittest.TestCase):
    """Plan 2.4 (R18, the author's choice of 2026-11-26: only salary paid while a member counts), as the project
    drafted it, kept as drafted by the author's choice of 2026-11-27: salary taken as paid evenly over the year, so each FAE year weighs its months
    of membership; YMPE takes the same weights. Retirement and termination."""
    @classmethod
    def setUpClass(cls):
        cls.members = members()
        cls.ympe = json.load(open(os.environ["FIGURES"], encoding="utf-8"))["ympe"]

    def test_months_of_membership(self):
        self.assertEqual(calc.fae_months(date(2024, 12, 1), [2023, 2024, 2025]), [0, 1, 12])
        self.assertEqual(calc.fae_months(date(1999, 7, 1), [2023, 2024, 2025]), [12, 12, 12])
        self.assertEqual(calc.fae_months(date(2025, 7, 1), [2024, 2025, 2026]), [0, 6, 12])

    def test_a_recent_joiner(self):
        """VB100480 joined 2024-12-01; last day 2026-08-13: FAE = (1 x 2024 + 12 x 2025) / 13, by hand."""
        from fractions import Fraction as F
        m = self.members["VB100480"]
        x = calc.accrual(m, date(2026, 8, 13), 20)
        e, y = m["earnings"], self.ympe
        self.assertEqual(x["fae"], (F(str(e["2024"])) + 12 * F(str(e["2025"]))) / 13)
        self.assertEqual(x["avg_ympe"], (F(str(y["2024"])) + 12 * F(str(y["2025"]))) / 13)

    def test_full_membership_is_unchanged(self):
        """Three full years: each weight is 1/3, so FAE is the plain average (VB100308, joined 1999-07-01)."""
        from fractions import Fraction as F
        m = self.members["VB100308"]
        x = calc.accrual(m, date(2026, 8, 1), 325)
        self.assertEqual(x["fae"], sum(F(str(m["earnings"][y])) for y in ("2023", "2024", "2025")) / 3)

    def test_no_month_of_membership(self):
        """Joined 2026-02-01, last day 2026-10-15: no FAE year has a month of membership: no amount, review."""
        m = dict(self.members["VB100480"], joined="2026-02-01", employment_last_day="2026-10-15")
        route, reasons, k = calc.assess({"request_type": "termination", "member_no": "VB100480", "surname": m["surname"],
                                         "date_of_birth": m["dob"], "termination_date": "2026-10-15",
                                         "has_spouse": "yes" if m["spouse"] else "no"}, m, date(2026, 11, 25), "form", None)
        self.assertEqual(route, "review")
        self.assertIsNone(k)
        self.assertTrue(any("no month of membership" in r for r in reasons))

    def test_salary_only_from_joining(self):
        """A year with no month of membership is not read, so a record that holds salary only from joining is
        computed: VB100480's record with joined 2025-07-01 and only the 2025 and 2026 salaries, last day 2026-08-13,
        received 2026-11-26. Months 0, 0, 6; P 2,136.91; E 2026-12-01; every option equal to the separate
        calculator run now on the same record and request."""
        m = self.members["VB100480"]
        m = dict(m, joined="2025-07-01", employment_last_day="2026-08-13",
                 earnings={y: v for y, v in m["earnings"].items() if y >= "2025"})
        _, reasons, k = calc.assess({"request_type": "termination", "member_no": "VB100480", "surname": m["surname"],
                                     "date_of_birth": m["dob"], "termination_date": "2026-08-13",
                                     "has_spouse": "yes" if m["spouse"] else "no"}, m, date(2026, 11, 26), "email", None)
        self.assertFalse(any("missing" in r for r in reasons), reasons)
        self.assertEqual((k["fae_months"], k["deferred_annual"], k["earliest_start"]),
                         ([0, 0, 6], 2136.91, "2026-12-01"))
        o = separate_calculator().expected_termination(
            {x: m[x] for x in ("dob", "joined", "earnings", "spouse", "sex")}, "2026-08-13",
            {"termination_date": "2026-08-13", "received": "2026-11-26", "record_last_day": "2026-08-13",
             "channel": "email"})
        self.assertEqual(f"{float(o['deferred_annual_cents']):.2f}", "2136.91")
        self.assertEqual([(x["commencement"], x["reduction_months"], f"{x['annual']:.2f}") for x in k["options"]],
                         [(x["commencement"], x["reduction_months"], f"{float(x['annual_cents']):.2f}") for x in o["options"]])

    def test_retirement_too(self):
        """VB100473 joined 2025-07-01 and retires 2027-05-01 (term_heldout2 0002): months 0, 6, 12."""
        r, _ = calc.calculate(self.members["VB100473"], date(2027, 5, 1))
        self.assertEqual(r["fae_months"], [0, 6, 12])


class RetirementRounding(unittest.TestCase):
    def test_a_true_half_cent_in_the_retirement_annual(self):
        """The retirement annual rounds half up exactly: VB100467 retiring 2027-12-01, 300 months, unreduced: the exact annual is 4,838,087 / 200 =
        24,190.435, so 24,190.44 (binary floats gave 24,190.43)."""
        m = members()["VB100467"]
        r, _ = calc.calculate(m, date(2027, 12, 1))
        self.assertEqual(calc.accrual(m, date(2027, 12, 1), 300)["capped"] * 200, 4838087)
        self.assertEqual(r["annual"], 24190.44)


class RetirementStatementLanguage(unittest.TestCase):
    def test_french_numbers(self):
        """The retirement statement writes numbers as the termination statement does: in French "64 052,84 $",
        "40,0833", "0,25 %"; in English "64,052.84 $", "40.0833", "0.25%". VB100034 retiring 2027-01-01 (FAE
        64,052.84, 481 months), its language on record French."""
        import desk
        m = members()["VB100034"]
        k, _ = calc.calculate(m, date(2027, 1, 1))
        fr = desk.statement({"member": dict(m, lang="fr"), "calc": k, "id": 1})
        self.assertIn("64 052,84 $", fr)
        self.assertIn("= 40,0833", fr)
        self.assertIn("0,25 %", fr)
        self.assertNotRegex(fr, r"\d,\d{3}\.\d{2}")                     # no English money left
        en = desk.statement({"member": dict(m, lang="en"), "calc": k, "id": 1})
        self.assertIn("64,052.84 $", en)
        self.assertIn("= 40.0833", en)
        self.assertIn("0.25%", en)
        self.assertNotIn("0,25", en)


class RetirementStatementContents(unittest.TestCase):
    """r. 6 s. 58(4)(c.2), (10), (11) and Act ss. 88.1, 113, 114 on the retirement statement (the author's choice,
    2026-11-30): the survivor amount is 60% of the annual pension (plan 6.1), the waiver line only where there is a
    spouse, and the information used, the policy and the rights lines on every statement."""

    def statement(self, member_no, ret):
        import desk
        m = dict(members()[member_no], lang="en")
        k, _ = calc.calculate(m, ret)
        return m, k, desk.statement({"member": m, "calc": k, "id": 1})

    def test_with_a_spouse(self):
        m = next(v for v in members().values() if v.get("spouse") and v["dob"] < "1965")
        m, k, en = self.statement(m["member_no"], date(2027, 3, 1))
        annual = Decimal(str(k["annual"]))
        self.assertLessEqual(abs(Decimal(str(k["survivor_annual"])) - annual * Decimal("0.6")), Decimal("0.01"))
        self.assertIn(f"60% of the pension: {k['survivor_annual']:,.2f} $ a year", en)
        self.assertIn("Spouse's waiver (Act s. 88.1)", en)
        self.assertIn(f"spouse born {m['spouse']['dob']}", en)
        for line in ("Information used (r. 6 s. 58(10))", "the plan has none", "Your rights (Act ss. 113, 114)"):
            self.assertIn(line, en)

    def test_without_a_spouse(self):
        m = next(v for v in members().values() if not v.get("spouse") and v["dob"] < "1965")
        _, k, en = self.statement(m["member_no"], date(2027, 3, 1))
        self.assertIsNone(k["survivor_annual"])
        self.assertNotIn("Survivor pension", en)
        self.assertNotIn("88.1", en.split("Numbers refer")[0])
        self.assertIn("spouse none", en)
        self.assertIn("Your rights (Act ss. 113, 114)", en)


class OpenYearIsAnEstimate(unittest.TestCase):
    """Plan 2.4, R30 (the author's choice of 2026-12-01, "Estimate, confirm later"; R36 chosen the same day, "Estimate until
    the final mark (Recommended)"): a final-average-earnings year counts at the salary on record, and the statement
    says the pension is an estimate, until the old system marks it final (its year-end screen, read by the robot).
    VB100264 retiring 2027-03-01: 2026 not marked, an estimate; marked, none is. Tests/test_recompute.py,
    EstimateUntilTheFinalMark, holds the January cases."""

    def run_case(self, received, final_2026=False):
        import desk
        m = dict(members()["VB100264"], lang="en")
        m["year_end"] = {y: {"base_paid": a, "bonus": 0.0, "last_pay": None, "final": True}
                         for y, a in m["earnings"].items() if int(y) < 2026 or (final_2026 and y == "2026")}
        req = {"request_type": "retirement", "member_no": m["member_no"], "surname": m["surname"],
               "date_of_birth": m["dob"], "requested_retirement_date": "2027-03-01", "has_spouse": "no"}
        route, reasons, k = calc.assess(req, m, received, "form", None)
        return route, k, desk.statement({"member": m, "calc": k, "id": 1})

    def test_open_year_is_flagged_and_stated(self):
        _, k, en = self.run_case(date(2026, 11, 25))            # the route needs the CIA workbook (s. 72): not asserted
        self.assertEqual((k["estimated_years"], k["monthly"]), ([2026], 3063.98))
        self.assertIn("this pension is an estimate, confirmed after the last pay of 2026", en)

    def test_closed_years_carry_no_note(self):
        _, k, en = self.run_case(date(2027, 1, 15), final_2026=True)
        self.assertEqual(k["estimated_years"], [])
        self.assertNotIn("Estimate (2.4)", en)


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
