"""Hand-checkable cases for the termination calculator. FICTIONAL plan and members; not actuarial advice.

Expected values are literals or closed-form sums worked by hand. Tests needing the CIA workbook assert
invariants only and are skipped, with a message, when it is absent.
"""

import json
import os
import sys
import unittest
from datetime import date
from decimal import Decimal as D
from unittest import mock

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))  # -I drops the script directory

import legal  # noqa: E402
import oracle  # noqa: E402
import termination as tm  # noqa: E402

NEEDS_CPM = unittest.skipIf(legal.find_cpm_workbook() is None,
                            "CIA CPM2014 workbook not found locally; termination value tests skipped")
EARN = {"2023": 80000, "2024": 82000, "2025": 84000}


def req(t, record="same", received="same", channel="form"):
    """Received on the last day itself by default, so the R17 options equal the R11 candidates."""
    return {"termination_date": t, "received": t if received == "same" else received,
            "record_last_day": t if record == "same" else record, "channel": channel}


def member(dob, joined, sex="M", spouse=None, earnings=EARN):
    return {"dob": dob, "joined": joined, "earnings": earnings, "spouse": spouse, "sex": sex}


class Figures(unittest.TestCase):
    def test_oracle_tables_agree_with_figures_file(self):
        with open(tm.FIGURES_PATH, encoding="utf-8") as f:
            fig = json.load(f)
        for y, v in oracle.YMPE.items():
            self.assertEqual(D(str(fig["ympe"][str(y)])), v)
        for y, v in oracle.DB_LIMIT.items():
            self.assertEqual(D(str(fig["db_limit"][str(y)])), v)


class Deferred(unittest.TestCase):
    def test_deferred_pension(self):
        # S: 2005-09-01 -> 2026-06-30 = 249 months (2026-06-01 is the last anniversary) = 20.75 y.
        # FAE (80,000 + 82,000 + 84,000)/3 = 82,000; avg YMPE (66,600 + 68,500 + 71,300)/3 = 68,800.
        # P = 20.75 x (1.3% x 68,800 + 2% x 13,200) = 20.75 x 1,158.40 = 24,036.80.
        # Cap 20.75 x 3,932.22 = 81,593.565.
        r = tm.expected_termination(member("1980-05-10", "2005-09-01"), "2026-06-30", req("2026-06-30"),
                                    cpm_path="/absent.xlsx")
        self.assertEqual(r["service_months"], 249)
        self.assertEqual(r["average_ympe"], "68800")
        self.assertEqual(r["deferred_annual"], "24036.8")
        self.assertEqual(r["s8504_limit"], "81593.565")
        self.assertFalse(r["s8504_binds"])
        self.assertEqual(r["normal_retirement_date"], "2045-06-01")
        self.assertEqual(r["transfer_cutoff"], "2035-06-01")

    def test_cutoff_day_and_day_after(self):
        # dob 1971-06-01: 65th birthday 2036-06-01, NRD 2036-07-01, cutoff 2026-07-01.
        m = member("1971-06-01", "2001-01-01")
        r = tm.expected_termination(m, "2026-07-01", req("2026-07-01"), cpm_path="/absent.xlsx")
        self.assertTrue(r["in_scope"])
        r = tm.expected_termination(m, "2026-07-02", req("2026-07-02"), cpm_path="/absent.xlsx")
        self.assertFalse(r["in_scope"])
        self.assertFalse(r["transfer_right"])
        # T15 as revised 2026-12-02: past the cutoff is no reason by itself (the absent workbook is the only one here)
        self.assertFalse(any("s. 99" in x for x in r["review_reasons"]))
        self.assertTrue(r["review_reasons"] and all("workbook" in x for x in r["review_reasons"]))

    def test_no_blanket_referral(self):
        """Plan 9.12 as amended 2026-12-02: no reason refers every case; here only the absent workbook does."""
        r = tm.expected_termination(member("1980-05-10", "2005-09-01"), "2026-06-30", req("2026-06-30"),
                                    cpm_path="/absent.xlsx")
        self.assertFalse(any("9.12" in x for x in r["review_reasons"]))
        self.assertFalse(any("R10" in x for x in r["review_reasons"]))  # the record confirms the date
        self.assertTrue(r["review_reasons"] and all("workbook" in x for x in r["review_reasons"]))


class Request(unittest.TestCase):
    M = member("1980-05-10", "2005-09-01")

    def run_req(self, rq, t="2026-06-30"):
        return tm.expected_termination(self.M, t, rq, cpm_path="/absent.xlsx")

    def test_statement_due_60_days_after_received(self):
        r = self.run_req(req("2026-06-30", received="2026-07-15"))
        self.assertEqual(r["statement_due"], "2026-09-13")  # 16 days of July + 31 of August + 13 of September

    def test_r10_reason_when_record_null_or_different(self):
        r = self.run_req(req("2026-06-30", record=None))
        self.assertTrue(any("no last day" in x for x in r["review_reasons"]))
        r = self.run_req(req("2026-06-30", record="2026-06-29"))
        self.assertTrue(any("differs" in x and "2026-06-29" in x for x in r["review_reasons"]))

    def test_missing_key_raises(self):
        for k in ("termination_date", "received", "record_last_day", "channel"):
            rq = req("2026-06-30")
            del rq[k]
            with self.assertRaises(ValueError):
                self.run_req(rq)

    def test_malformed_dates_raise(self):
        for bad in ("20260630", "2026-6-30", "2026-02-30", None, 20260630):
            with self.assertRaises(ValueError):
                self.run_req(req("2026-06-30", received=bad))
        with self.assertRaises(ValueError):
            self.run_req(req("2026-06-30", record="2026/06/30"))

    def test_channel_and_date_mismatch_raise(self):
        with self.assertRaises(ValueError):
            self.run_req(req("2026-06-30", channel="phone"))
        with self.assertRaises(ValueError):
            self.run_req(req("2026-06-29"), t="2026-06-30")
        with self.assertRaises(ValueError):
            tm.expected_termination(self.M, "2026-06-30", None)


class PastCutoff(unittest.TestCase):
    def test_options(self):
        # dob 1966-03-15: NRD 2031-04-01, cutoff 2021-04-01; last day 2026-07-31 is past it.
        # S: 2016-01-01 -> 2026-07-31 = 126 months = 10.5 y. P = 10.5 x 1,158.40 = 12,163.20.
        # Starts 2026-08-01 .. 2031-04-01: 57. At 2026-08-01 age 724 months, points 850: reduced to the 62nd
        # birthday 2028-03-15 (85 points with S frozen: dob + 894 months, 2040): 19 complete months, 4.75%,
        # 12,163.20 x 0.9525 = 11,585.448. U = 2028-03-01 (0 complete months to 2028-03-15).
        r = tm.expected_termination(member("1966-03-15", "2016-01-01"), "2026-07-31", req("2026-07-31"))
        self.assertFalse(r["in_scope"])
        self.assertFalse(r["transfer_right"])
        self.assertEqual(r["service_months"], 126)
        self.assertEqual(r["deferred_annual"], "12163.2")
        self.assertEqual(r["normal_retirement_date"], "2031-04-01")
        self.assertEqual(len(r["options"]), 57)
        first = r["options"][0]
        self.assertEqual((first["commencement"], first["age_months"], first["points_months"]),
                         ("2026-08-01", 724, 850))
        self.assertEqual((first["reduction_months"], first["reduction"], first["annual"]),
                         (19, "0.0475", "11585.448"))
        self.assertEqual(r["earliest_unreduced"], "2028-03-01")
        before_u = r["options"][[o["commencement"] for o in r["options"]].index("2028-03-01") - 1]
        self.assertEqual(before_u["reduction_months"], 1)
        self.assertEqual(r["options"][-1]["commencement"], "2031-04-01")
        # T16 (the author's choice of 2026-12-02 from the project's proposed options): no blanket referral past the cutoff; the s. 99 line is the
        # statement's, the s. 66 test is run on the value (below, with the workbook)
        self.assertFalse(any("s. 99" in x or "open for the author" in x for x in r["review_reasons"]))
        self.assertIsNone(r["s8517"])
        self.assertIsNone(r["s143"])

    @NEEDS_CPM
    def test_value_and_s66_past_the_cutoff(self):
        """T16: past the cutoff the value is computed on the basis of spec 5 and 6 (at the termination date, on the
        candidates strictly after it, SOP 3530.06, both ends) and the s. 66 test run on it; no s. 8517, no s. 143."""
        r = tm.expected_termination(member("1966-03-15", "2016-01-01"), "2026-07-31", req("2026-07-31"))
        self.assertEqual(r["review_reasons"], [])
        lo, hi = D(r["value"]["low"]), D(r["value"]["high"])
        self.assertLess(lo, hi)
        self.assertEqual(r["rates_month"], "2026-06")
        self.assertEqual(r["forms_valued"], ["G060"])
        self.assertEqual(r["s66"], {"threshold": "14920.00", "right": tm.s66_right(hi, lo, D("14920"))})
        self.assertIsNone(r["s8517"])
        self.assertIsNone(r["s143"])
        # the same member valued in scope (last day a year earlier, with a transfer right) uses the same machinery
        self.assertTrue(all(c["sop_3530_06_applies"] for c in r["corners"]))
        # a short membership past the cutoff: a value under 20% of the MPE, the refund right (no age limit in s. 66)
        low_pay = {"2023": 30000, "2024": 30000, "2025": 30000, "2026": 30000}
        r = tm.expected_termination(member("1966-03-15", "2025-01-01", earnings=low_pay), "2026-07-31",
                                    req("2026-07-31"))
        self.assertLess(D(r["value"]["high"]), D("14920"))
        self.assertEqual(r["s66"]["right"], "yes")
        self.assertEqual(r["review_reasons"], [])

    def test_day_after_cutoff_frozen_85_points(self):
        # dob 1971-06-01, joined 2001-01-01, last day 2026-07-02 (cutoff 2026-07-01). S = 306.
        # Starts 2026-08-01 .. NRD 2036-07-01: 120. 85 points with S frozen: dob + 714 months = 2030-12-01,
        # before the 62nd birthday 2033-06-01: 52 complete months from 2026-08-01; U = 2030-12-01.
        r = tm.expected_termination(member("1971-06-01", "2001-01-01"), "2026-07-02", req("2026-07-02"))
        self.assertFalse(r["in_scope"])
        self.assertEqual(r["service_months"], 306)
        self.assertEqual(len(r["options"]), 120)
        self.assertEqual((r["options"][0]["commencement"], r["options"][0]["reduction_months"]),
                         ("2026-08-01", 52))
        self.assertEqual(r["earliest_unreduced"], "2030-12-01")

    def test_last_day_on_a_first_starts_next_month(self):
        r = tm.expected_termination(member("1966-03-15", "2016-01-01"), "2026-08-01", req("2026-08-01"))
        self.assertEqual(r["options"][0]["commencement"], "2026-09-01")  # R11: strictly after the last day

    def test_on_or_after_normal_retirement_date(self):
        # dob 1961-05-10: NRD 2026-06-01; last day 2026-06-30: no start up to NRD.
        r = tm.expected_termination(member("1961-05-10", "1990-01-01"), "2026-06-30", req("2026-06-30"))
        self.assertEqual(r["options"], [])
        self.assertIsNone(r["earliest_unreduced"])
        self.assertTrue(any("postponed" in x for x in r["review_reasons"]))

    def test_request_contract_applies(self):
        with self.assertRaises(ValueError):
            tm.expected_termination(member("1966-03-15", "2016-01-01"), "2026-07-31",
                                    {"termination_date": "2026-07-31", "received": "2026-08-02"})


class Rulings20261126(unittest.TestCase):
    """R17 and R18. The author chose (2026-11-26) "the first of a month after the day the request is received"
    and "salary paid while a member, averaged over the membership time in the three years"; the details tested
    here (month weights on the YMPE too, no amount when no month, the value on the R11 candidates) are the
    project's drafting, chosen by the author from the project's proposals on 2026-11-27."""
    VB100480 = {"sex": "M", "dob": "1969-02-09", "joined": "2024-12-01", "spouse": {"dob": "1972-01-19"},
                "earnings": {"2023": 121093.68, "2024": 123168.77, "2025": 123581.46}}

    def test_vb100480_joined_mid_window_and_received_after_e(self):
        # Generated member VB100480 (FICTIONAL). Last day 2026-08-13; NRD 2034-03-01, cutoff 2024-03-01: past it.
        # R18 weights for 2023, 2024, 2025: 0, 1, 12 (joined 2024-12-01).
        # FAE = (123,168.77 + 12 x 123,581.46)/13 = 1,606,146.29/13; avg YMPE = (68,500 + 12 x 71,300)/13
        # = 924,100/13. Accrual = (1.3% x 924,100 + 2% x 682,046.29)/13 = (12,013.30 + 13,640.9258)/13
        # = 25,654.2258/13. S = 20 months: P = 20/12 x 25,654.2258/13 = 3,289.00330... -> 3,289.00
        # (limit 20/12 x 3,932.22 = 6,553.70).
        # R17: received 2026-11-26, so starts are strictly after it: E = 2026-12-01 (R11 alone: 2026-09-01).
        # At E: age 693 months, points 713; 50 complete months to the 62nd birthday 2031-02-09: 12.5%,
        # 3,289.0033 x 0.875 = 2,877.8779 -> 2,877.88. Options 2026-12 .. NRD 2034-03: 88.
        t = "2026-08-13"
        r = tm.expected_termination(self.VB100480, t, req(t, received="2026-11-26"), cpm_path="/absent.xlsx")
        self.assertEqual(r["fae_months"], {"2023": 0, "2024": 1, "2025": 12})
        self.assertEqual(r["service_months"], 20)
        self.assertTrue(r["fae"].startswith("123549.7146153846"))
        self.assertTrue(r["average_ympe"].startswith("71084.6153846153"))
        self.assertEqual(r["deferred_annual_cents"], "3289.00")
        self.assertEqual(r["earliest_start"], "2026-12-01")
        self.assertEqual(len(r["options"]), 88)
        first = r["options"][0]
        self.assertEqual((first["commencement"], first["age_months"], first["reduction_months"],
                          first["annual_cents"]), ("2026-12-01", 693, 50, "2877.88"))
        self.assertEqual(r["options"][-1]["commencement"], "2034-03-01")

    def test_received_on_the_last_day_keeps_r11_start(self):
        t = "2026-08-13"
        r = tm.expected_termination(self.VB100480, t, req(t), cpm_path="/absent.xlsx")
        self.assertEqual(r["earliest_start"], "2026-09-01")

    def test_no_membership_month_in_window(self):
        # Joined 2026-01-01, last day 2026-07-31: 2023 to 2025 have 0 months; no FAE, no amount.
        m = member("1966-03-15", "2026-01-01")
        r = tm.expected_termination(m, "2026-07-31", req("2026-07-31"), cpm_path="/absent.xlsx")
        self.assertEqual(r["fae_months"], {"2023": 0, "2024": 0, "2025": 0})
        self.assertNotIn("deferred_annual", r)
        self.assertTrue(any("R18" in x and "no FAE" in x for x in r["review_reasons"]))

    def test_received_on_or_after_nrd_leaves_no_option(self):
        # dob 1971-06-01: NRD 2036-07-01. Received 2036-07-01: no first of a month after it up to NRD.
        m = member("1971-06-01", "2001-01-01")
        r = tm.expected_termination(m, "2026-07-01", req("2026-07-01", received="2036-07-01"),
                                    cpm_path="/absent.xlsx")
        self.assertEqual(r["options"], [])
        self.assertIsNone(r["earliest_start"])
        self.assertEqual(r["earliest_unreduced"], "2030-12-01")  # the value's candidates (R11) are unchanged
        self.assertTrue(any("R17" in x and "postponed" in x for x in r["review_reasons"]))
        r = tm.expected_termination(m, "2026-07-01", req("2026-07-01", received="2036-06-30"),
                                    cpm_path="/absent.xlsx")
        self.assertEqual([o["commencement"] for o in r["options"]], ["2036-07-01"])


class ExactHalfCents(unittest.TestCase):
    """Generated members (members/generate.py --members 500, FICTIONAL) whose amounts are exact half cents: the
    arithmetic is exact, so they round up, never down."""

    def run_case(self, m, t):
        return tm.expected_termination(m, t, req(t), cpm_path="/absent.xlsx")

    def test_vb100308(self):
        # S: 1999-07-01 -> 2026-08-01 = 325. FAE (115,268.17 + 117,977.48 + 123,393.99)/3 = 118,879.88.
        # 894.40 + 2% x 50,079.88 = 1,895.9976; x 325/12 = 616,199.22/12 = 51,349.935 exactly -> 51,349.94.
        m = {"sex": "F", "dob": "1965-12-14", "joined": "1999-07-01", "spouse": {"dob": "1960-05-23"},
             "earnings": {"2023": 115268.17, "2024": 117977.48, "2025": 123393.99}}
        r = self.run_case(m, "2026-08-01")
        self.assertEqual(r["service_months"], 325)
        self.assertEqual(r["deferred_annual"], "51349.935")
        self.assertEqual(r["deferred_annual_cents"], "51349.94")
        self.assertEqual(r["options"][0]["annual_cents"], "51349.94")  # unreduced: past 85 points

    def test_vb100350(self):
        # S: 1989-05-01 -> 2026-11-20 = 450 = 37.5 y. FAE 236,419.70/3. Accrual (2,683.20 + 2% x 30,019.70)/3
        # = 3,283.594/3; x 37.5 = 3,283.594 x 12.5 = 41,044.925 exactly -> 41,044.93.
        m = {"sex": "F", "dob": "1966-12-26", "joined": "1989-05-01", "spouse": None,
             "earnings": {"2023": 77807.47, "2024": 77559.39, "2025": 81052.84}}
        r = self.run_case(m, "2026-11-20")
        self.assertEqual(r["service_months"], 450)
        self.assertEqual(r["deferred_annual"], "41044.925")
        self.assertEqual(r["deferred_annual_cents"], "41044.93")

    def test_vb100209_options(self):
        # S: 2008-01-01 -> 2026-10-31 = 225 = 18.75 y. FAE 317,692/3. Accrual (2,683.20 + 2% x 111,292)/3
        # = 4,909.04/3; x 18.75 = 4,909.04 x 6.25 = 30,681.50.
        # 2027-04-01: age 731 months, 12 complete months to the 62nd birthday 2028-04-02: 3%,
        # 30,681.50 x 0.97 = 29,761.055 -> 29,761.06. 2027-12-01: 4 months, 1%: 30,374.685 -> 30,374.69.
        m = {"sex": "M", "dob": "1966-04-02", "joined": "2008-01-01", "spouse": {"dob": "1963-01-18"},
             "earnings": {"2023": 102255.05, "2024": 105151.49, "2025": 110285.46}}
        r = self.run_case(m, "2026-10-31")
        self.assertEqual(r["deferred_annual"], "30681.5")
        by = {o["commencement"]: o for o in r["options"]}
        self.assertEqual((by["2027-04-01"]["reduction_months"], by["2027-04-01"]["annual"],
                          by["2027-04-01"]["annual_cents"]), (12, "29761.055", "29761.06"))
        self.assertEqual((by["2027-12-01"]["reduction_months"], by["2027-12-01"]["annual"],
                          by["2027-12-01"]["annual_cents"]), (4, "30374.685", "30374.69"))


class Options(unittest.TestCase):
    def test_frozen_85_point_date_and_u_less_than_a_month_before(self):
        # dob 1971-08-20, joined 2001-06-15, T 2026-06-30: S = 300. 85 points with S frozen: dob + 720 months
        # = 2031-08-20; 62nd birthday 2033-08-20. First candidate: 55th birthday 2026-08-20 -> 2026-09-01,
        # reduced by complete months to 2031-08-20 = 59. On 2031-08-01 (719 + 300 = 1019 points) 0 complete
        # months remain, so U = 2031-08-01. Candidates 2026-09 to NRD 2036-09-01: 121.
        opts = tm.options(date(1971, 8, 20), 300, date(2026, 6, 30), date(2036, 9, 1))
        self.assertEqual(len(opts), 121)
        self.assertEqual((opts[0]["commencement"], opts[0]["reduction_months"]), (date(2026, 9, 1), 59))
        u = next(o for o in opts if o["reduction_months"] == 0)
        self.assertEqual((u["commencement"], u["points_months"]), (date(2031, 8, 1), 1019))
        prev = opts[opts.index(u) - 1]
        self.assertEqual(prev["reduction_months"], 1)

    def test_candidates_start_after_the_termination_date(self):
        # 55th birthday 2026-06-01 but the member is active until 2026-06-30: first candidate 2026-07-01.
        opts = tm.options(date(1971, 6, 1), 300, date(2026, 6, 30), date(2036, 7, 1))
        self.assertEqual(opts[0]["commencement"], date(2026, 7, 1))


class Discount(unittest.TestCase):
    def test_day_fraction(self):
        # V = 2026-06-30: V' = 2026-07-01, f = 1/30; to 2035-06-01 is 107 whole months.
        self.assertAlmostEqual(tm.months_from_valuation(date(2026, 6, 30), date(2035, 6, 1)), 107 + 1 / 30)
        self.assertEqual(tm.months_from_valuation(date(2026, 6, 1), date(2026, 7, 1)), 1)
        # V = 2026-06-15: V' - V = 16 days, f = 16/30.
        self.assertAlmostEqual(tm.months_from_valuation(date(2026, 6, 15), date(2026, 7, 1)), 16 / 30)

    def test_crossing_month_120(self):
        self.assertAlmostEqual(tm.discount(121.5, 0.12, 0.0), 1.12 ** -10, places=15)
        self.assertAlmostEqual(tm.discount(130, 0.0, 0.12), 1.12 ** (-10 / 12), places=15)
        self.assertAlmostEqual(tm.discount(6, 0.12, 0.5), 1.12 ** -0.5, places=15)

    def test_strict_rates_month(self):
        held = {"i7": {"2026-10": D("3.7")}, "iL": {"2026-10": D("4.15")}}
        self.assertEqual(tm.rates_month_strict(date(2026, 11, 30), held), "2026-10")
        with self.assertRaises(tm.NotComputable):
            tm.rates_month_strict(date(2026, 12, 1), held)  # 2026-11 not published: no fallback


class Forms(unittest.TestCase):
    def test_guaranteed_beats_joint_when_both_die_at_once(self):
        # Both lives die in the first month after C; zero interest. G060: 60 certain payments = 60.
        # JS60: only k = 0 (member alive) = 1.
        pm = [1.0] + [0.0] * 80
        ps = [1.0] + [0.0] * 80
        vals = tm.value_at(1.0, 0, date(2026, 7, 1), date(2026, 7, 1), pm, ps, 80, 0.0, 0.0)
        self.assertEqual(vals, {"G060": 60.0, "JS60": 1.0})

    def test_survivor_weight(self):
        # Member dies after k = 0; spouse lives to the end (80 payments): JS60 = 1 + 79 x 0.6 = 48.4.
        pm = [1.0] + [0.0] * 80
        ps = [1.0] * 81
        vals = tm.value_at(1.0, 0, date(2026, 7, 1), date(2026, 7, 1), pm, ps, 80, 0.0, 0.0)
        self.assertAlmostEqual(vals["JS60"], 48.4)


class Rules(unittest.TestCase):
    def test_3530_06_fires(self):
        self.assertEqual(tm.sop_3530_06([10.0, 9.0, 8.0], 1), (9.5, True, 0))  # 0.5 x 10 + 0.5 x 9

    def test_3530_06_does_not_fire(self):
        self.assertEqual(tm.sop_3530_06([5.0, 7.0, 8.0], 0), (8.0, False, 2))

    def test_s8517_factor(self):
        with open(tm.ITR8517_PATH, encoding="utf-8") as f:
            t = json.load(f)
        self.assertEqual(tm.s8517_factor(D("45"), t), D("9.0"))
        self.assertEqual(tm.s8517_factor(D("48.9"), t), D("9.0"))
        self.assertEqual(tm.s8517_factor(D("49.5"), t), D("9.2"))  # 9.0 + 0.5 x 0.4
        self.assertEqual(tm.s8517_factor(D("55.25"), t), D("10.45"))  # 10.4 + 0.25 x 0.2
        self.assertEqual(tm.s8517_factor(D("58.5"), t), D("11.15"))  # 11.0 + 0.5 x 0.3
        self.assertEqual(tm.s8517_factor(D("64.5"), t), D("12.4"))  # 64 and 65 both 12.4: no interpolation
        self.assertEqual(tm.s8517_factor(D("65.5"), t), D("12.4"))  # 66 is lower: no interpolation
        self.assertEqual(tm.s8517_factor(D("66"), t), D("12.0"))

    def test_s66_three_outcomes(self):
        th = D("14920")
        self.assertEqual(tm.s66_right(D("14919.99"), D("10000"), th), "yes")
        self.assertEqual(tm.s66_right(D("20000"), D("14920"), th), "no")
        self.assertEqual(tm.s66_right(D("16000"), D("14000"), th), tm.TBD)

    def test_s66_at_exactly_20_percent(self):
        """"less than 20%": a value equal to the threshold gives no right at either end."""
        th = D("14920")
        self.assertEqual(tm.s66_right(th, th, th), "no")
        self.assertEqual(tm.s66_right(th, D("14919.99"), th), tm.TBD)
        self.assertEqual(tm.s66_right(D("14919.99"), D("14919.98"), th), "yes")

    def test_s143(self):
        # 100,000.01 x 0.94 = 94,000.0094 -> 94,000.01; balance 6,000.00.
        self.assertEqual(tm.s143_split(D("100000.01"), D("0.94")), (D("94000.01"), D("6000.00")))
        self.assertEqual(tm.s143_split(D("500"), D("1.07")), (D("500.00"), D("0.00")))


class NotComputable(unittest.TestCase):
    def test_month_absent(self):
        # Valuation 2026-12-15: month 2026-11 is not in the rates held.
        r = tm.expected_termination(member("1980-05-10", "2005-09-01"), "2026-12-15", req("2026-12-15"))
        self.assertIsNone(r["value"])
        self.assertTrue(any("2026-11" in x for x in r["review_reasons"]))

    def test_workbook_absent(self):
        r = tm.expected_termination(member("1980-05-10", "2005-09-01"), "2026-06-30", req("2026-06-30"),
                                    cpm_path="/absent.xlsx")
        self.assertIsNone(r["value"])
        self.assertTrue(any("workbook" in x for x in r["review_reasons"]))

    def test_sex_absent(self):
        m = member("1980-05-10", "2005-09-01")
        del m["sex"]
        r = tm.expected_termination(m, "2026-06-30", req("2026-06-30"))
        self.assertIsNone(r["value"])
        self.assertTrue(any("sex" in x for x in r["review_reasons"]))


@NEEDS_CPM
class WithCiaTable(unittest.TestCase):
    def test_invariants(self):
        r = tm.expected_termination(member("1980-05-10", "2005-09-01"), "2026-06-30", req("2026-06-30"))
        hi, lo = D(r["value"]["high"]), D(r["value"]["low"])
        self.assertGreater(hi, lo)
        self.assertTrue(r["value"]["inner_corners_inside"])
        self.assertEqual(r["rates_month"], "2026-05")
        for c in r["corners"]:
            self.assertTrue(c["sop_3530_06_applies"])  # R2: the plan's reduction is milder than actuarial
            self.assertGreaterEqual(D(c["max_value"]), D(c["value_at_earliest_unreduced"]))
            self.assertGreater(D(c["value_at_earliest_unreduced"]), D(c["value_at_nrd"]))
        s8517 = r["s8517"]
        self.assertEqual(s8517["factor"], "9")  # age 46
        self.assertEqual(D(s8517["cash_excess_high"]), max(hi - D(s8517["limit"]), D(0)))

    def test_harsh_plan_variant_does_not_fire(self):
        # A plan variant: unreduced only from age 65 years 1 month (100 points: out of reach), 2% a month before.
        # dob 1980-05-01: NRD 2045-06-01; every earlier date is reduced, so no early value beats N.
        with mock.patch.multiple("termination", REDUCTION_PER_MONTH=D("0.02"), UNREDUCED_AGE_MONTHS=781,
                                 UNREDUCED_POINTS_MONTHS=1200):
            r = tm.expected_termination(member("1980-05-01", "2005-09-01"), "2026-06-30", req("2026-06-30"))
        self.assertEqual(r["earliest_unreduced"], "2045-06-01")
        for c in r["corners"]:
            self.assertFalse(c["sop_3530_06_applies"])
            self.assertEqual(c["commuted_value"], c["value_at_nrd"])

    def test_spouse_adds_value(self):
        a = tm.expected_termination(member("1980-05-10", "2005-09-01"), "2026-06-30", req("2026-06-30"))
        b = tm.expected_termination(member("1980-05-10", "2005-09-01", spouse={"name": "Fictional",
                                                                                "dob": "1982-01-01"}),
                                    "2026-06-30", req("2026-06-30"))
        self.assertGreater(D(b["value"]["low"]), D(a["value"]["low"]))
        self.assertEqual(b["spouse_table"], "blended 50% male 50% female")


if __name__ == "__main__":
    unittest.main()
