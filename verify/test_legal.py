"""Hand-checkable cases for the s. 8503(3)(c)(ii) and s. 72 checks. FICTIONAL plan and members; not actuarial
advice.

Expected values are literals or closed-form sums worked by hand; synthetic mortality tables stand in for the CIA
table wherever a number is asserted. Tests that need the CIA workbook assert verdicts and invariants only, and are
skipped with a message when the workbook is absent.
"""

import os
import sys
import unittest
from datetime import date
from unittest import mock
from decimal import Decimal as D

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))  # -I drops the script directory

import legal  # noqa: E402
from oracle import expected  # noqa: E402

CPM = legal.find_cpm_workbook()
NEEDS_CPM = unittest.skipIf(CPM is None, "CIA CPM2014 workbook not found locally (CPM2014_XLSX or the cache "
                                         "under data/runtime/sources/cia/); s. 72 table tests skipped")
LOW = {"2024": 60000, "2025": 61000, "2026": 62000}


def synthetic(qs: dict, last_age: int = 115, scale_rate: float = 0.0) -> legal.Mortality:
    """Same q for both sexes; q = 0 for ages not listed, q = 1 at last_age."""
    base = {age: qs.get(age, 0.0) for age in range(18, last_age)}
    base[last_age] = 1.0
    scale = {y: {age: scale_rate for age in base} for y in range(2015, 2031)}
    return legal.Mortality({"male": dict(base), "female": dict(base)},
                           {"male": scale, "female": scale})


class S8503(unittest.TestCase):
    def test_clause_a_age_60(self):
        # dob 1967-06-01: 60 on 2027-06-01. Start 2027-03-01: Y = 3. Service 10 y, age 59.75: C far off.
        r = legal.s8503_check(D("10000"), D("10000"), date(2027, 3, 1), date(1967, 6, 1), date(2017, 3, 1))
        self.assertEqual((r["clause"], r["earliest_date"], r["y_months"]), ("A", "2027-06-01", 3))
        self.assertEqual(r["limit"], "9925")  # 10,000 x (1 - 0.0075)
        self.assertFalse(r["pass"])  # unreduced 10,000 > 9,925

    def test_start_exactly_at_60_unreduced_passes(self):
        # dob 1967-03-01: 60 on the start date. Y = 0, limit = X, unreduced pension equals it: pass.
        r = legal.s8503_check(D("10000"), D("10000"), date(2027, 3, 1), date(1967, 3, 1), date(2017, 3, 1))
        self.assertEqual((r["clause"], r["y_months"], r["limit"]), ("A", 0, "10000"))
        self.assertTrue(r["pass"])

    def test_clause_b_30_years(self):
        # Synthetic member (age 45, joined at 15): 30 years on 2027-06-01; age + service 74.75 < 80.
        r = legal.s8503_check(D("10000"), D("9925"), date(2027, 3, 1), date(1982, 3, 1), date(1997, 6, 1))
        self.assertEqual((r["clause"], r["earliest_date"], r["y_months"]), ("B", "2027-06-01", 3))
        self.assertTrue(r["pass"])  # 9,925 <= 9,925

    def test_clause_c_80_points_fractional_age(self):
        # dob 1972-03-01, joined 2003-02-15, start 2027-03-01: age 55, service 288 months = 24.
        # Service reaches 294 months = 24.5 on 2027-08-15. Age 55.5 needs 183 of the 366 days from
        # 2027-03-01 to 2028-03-01: day 183 is 2027-08-31. 55.5 + 24.5 = 80 exactly on 2027-08-31.
        # Complete months 2027-03-01 -> 2027-08-31 = 5.
        r = legal.s8503_check(D("10000"), D("9875"), date(2027, 3, 1), date(1972, 3, 1), date(2003, 2, 15))
        self.assertEqual(r["dates"]["C"], "2027-08-31")
        self.assertEqual((r["clause"], r["y_months"], r["limit"]), ("C", 5, "9875"))
        self.assertTrue(r["pass"])

    def test_fractional_age(self):
        self.assertEqual(legal.age_exact(date(1972, 3, 1), date(2027, 8, 31)), legal.Fraction(111, 2))

    def test_unreduced_at_55_with_few_years_fails(self):
        # dob 1972-03-01 (55 on 2027-03-01), 10 years: A on 2032-03-01, Y = 60, limit 7,930 x 0.85 = 6,740.50.
        r = legal.s8503_check(D("7930"), D("7930"), date(2027, 3, 1), date(1972, 3, 1), date(2017, 3, 1))
        self.assertEqual((r["clause"], r["y_months"], r["limit"]), ("A", 60, "6740.5"))
        self.assertFalse(r["pass"])

    def test_unreduced_plan_variant_is_referred(self):
        # A plan variant with no early reduction: 55 with 10 years gets 7,930 > 6,740.50.
        m = {"dob": "1972-03-01", "joined": "2017-03-01", "earnings": LOW, "spouse": None}
        with mock.patch("oracle.REDUCTION_PER_MONTH", D(0)):
            r = expected(m, "2027-03-01", cpm_path=os.devnull + "-absent")
        self.assertEqual(r["annual"], "7930")
        self.assertFalse(r["s8503"]["pass"])
        self.assertIn(legal.S8503_REFERRAL, r["referrals"])
        self.assertNotIn(legal.S72_REFERRAL, r["referrals"])

    def test_plan_reduction_passes_in_oracle(self):
        # Same member under the plan: 84 months x 0.25% = 21%, 7,930 x 0.79 = 6,264.70 <= 6,740.50.
        m = {"dob": "1972-03-01", "joined": "2017-03-01", "earnings": LOW, "spouse": None}
        r = expected(m, "2027-03-01", cpm_path=os.devnull + "-absent")
        self.assertEqual(r["s8503"]["limit"], "6740.5")
        self.assertTrue(r["s8503"]["pass"])
        self.assertNotIn(legal.S8503_REFERRAL, r["referrals"])


class Rates(unittest.TestCase):
    HELD = {"i7": {"2026-09": D("3.77"), "2026-10": D("3.70")},
            "iL": {"2026-09": D("4.30"), "2026-10": D("4.15")}}

    def test_annualize(self):
        self.assertEqual(legal.annualize(D("3.70")), D("0.03734225"))  # 1.0185^2 - 1
        self.assertEqual(legal.annualize(D("4.15")), D("0.0419305625"))  # 1.02075^2 - 1

    def test_corners_october_2026(self):
        # i7 = 0.03734225; iL + (iL - i7)/2 = 0.0419305625 + 0.00229415625 = 0.04422471875.
        i7, il = D("0.03734225"), D("0.0419305625")
        self.assertEqual(legal.corner_rates(i7, il, D(0), D(0)), (D("0.037"), D("0.044")))
        self.assertEqual(legal.corner_rates(i7, il, D("0.015"), D(0)), (D("0.052"), D("0.044")))
        self.assertEqual(legal.corner_rates(i7, il, D(0), D("0.015")), (D("0.037"), D("0.059")))
        self.assertEqual(legal.corner_rates(i7, il, D("0.015"), D("0.015")), (D("0.052"), D("0.059")))

    def test_floor_at_zero(self):
        # after = -0.02 + (-0.02 + 0.01)/2 = -0.025 -> 0
        self.assertEqual(legal.corner_rates(D("-0.01"), D("-0.02"), D(0), D(0)), (D(0), D(0)))

    def test_month_selection(self):
        self.assertEqual(legal.rates_month(date(2026, 10, 1), self.HELD), "2026-09")  # preceding month held
        self.assertEqual(legal.rates_month(date(2027, 3, 1), self.HELD), "2026-10")  # not yet published: latest
        with self.assertRaises(legal.CheckRefused):
            legal.rates_month(date(2026, 9, 1), self.HELD)  # 2026-08 older than the series held


class Valuation(unittest.TestCase):
    def test_no_mortality_no_interest_payment_counts(self):
        # Age 55.0 on 2027-03-01, q = 0 to 114, q(115) = 1. Alive at payments k = 0..720 (age 115 reached at
        # k = 720, dies during that month): 721 payments. Normal from d = 121 (NRD 2037-04-01): 600 payments.
        mort = synthetic({})
        pm = legal.survival(mort, "male", date(1972, 3, 1), date(2027, 3, 1), 800)
        self.assertEqual(sum(pm), 721)
        v = legal.discounts(0.0, 0.0, 800)
        self.assertEqual(legal.value_early(1.0, "G060", pm, None, v), 721)
        self.assertEqual(legal.value_normal(1.0, 121, "G060", pm, None, v), 600)
        # Passes iff 721 E >= 600 N: E/N = 0.832 fails (599.87), 0.833 passes (600.59).
        self.assertLess(legal.value_early(0.832, "G060", pm, None, v), 600)
        self.assertGreater(legal.value_early(0.833, "G060", pm, None, v), 600)

    def test_near_115_with_mortality_and_interest(self):
        # Age 113.0 on 2027-03-01; q(113) = q(114) = 0.5, q(115) = 1; i = 10% throughout.
        # p[k] = 0.5^(k/12) for k = 0..24, then 0. Life-only value (JS60 with the spouse already dead):
        # sum_{k=0..24} r^k with r = (0.5/1.1)^(1/12) = (1 - r^25)/(1 - r).
        mort = synthetic({113: 0.5, 114: 0.5})
        pm = legal.survival(mort, "male", date(1914, 3, 1), date(2027, 3, 1), 80)
        self.assertAlmostEqual(pm[24], 0.25, places=12)
        self.assertEqual(pm[25], 0.0)
        v = legal.discounts(0.10, 0.10, 80)
        r = (0.5 / 1.1) ** (1 / 12)
        self.assertAlmostEqual(legal.value_early(1.0, "JS60", pm, [0.0] * 81, v), (1 - r ** 25) / (1 - r),
                               places=10)
        # G060: the first 60 payments are certain, none after: sum_{k=0..59} 1.1^(-k/12).
        w = 1.1 ** (-1 / 12)
        self.assertAlmostEqual(legal.value_early(1.0, "G060", pm, None, v), (1 - w ** 60) / (1 - w), places=10)

    def test_rate_switch_at_month_120(self):
        v = legal.discounts(0.12, 0.0, 130)
        self.assertAlmostEqual(v[119], 1.12 ** (-119 / 12), places=15)
        self.assertAlmostEqual(v[120], 1.12 ** -10, places=15)
        self.assertAlmostEqual(v[125], 1.12 ** -10, places=15)  # after 10 years at 0%
        v = legal.discounts(0.0, 0.12, 130)
        self.assertAlmostEqual(v[132 - 12], 1.0, places=15)
        self.assertAlmostEqual(v[130], 1.12 ** (-10 / 12), places=15)

    def test_guarantee_from_normal_retirement_date(self):
        # d = 2; survival to d is taken as certain (bounding reading): payments k = 2..61 are certain, then
        # survival from d: k = 62: 0.3 / 0.8 = 0.375, k = 63: 0.1 / 0.8 = 0.125. Total 60.5.
        pm = [1, 0.9, 0.8] + [0.7] * 59 + [0.3, 0.1]  # k = 0..63
        v = [1.0] * 64
        self.assertAlmostEqual(legal.value_normal(1.0, 2, "G060", pm, None, v), 60.5)

    def test_survivor_term(self):
        pm, ps, v = [1, 0.5, 0], [1, 1, 0.5], [1.0, 1.0, 1.0]
        # early: 1 + (0.5 + 0.6 x 0.5 x 1) + (0 + 0.6 x 1 x 0.5) = 2.1
        self.assertAlmostEqual(legal.value_early(1.0, "JS60", pm, ps, v), 2.1)
        # normal from d = 1, both lives certain to d: member from d 1, 0; spouse from d 1, 0.5.
        # k = 1: 1 + 0 = 1; k = 2: 0 + 0.6 x (1 - 0) x 0.5 = 0.3. Total 1.3.
        self.assertAlmostEqual(legal.value_normal(1.0, 1, "JS60", pm, ps, v), 1.3)

    def test_interest_only_before_normal_retirement_date(self):
        # Heavy mortality before d changes nothing: only interest discounts to d. d = 12, i = 10%,
        # q = 0 after d: G060 value = sum_{k=12..} 1.1^(-k/12) over the 60 certain + life payments.
        pm = [0.5 ** k for k in range(13)] + [0.5 ** 12] * 48  # dies heavily before d, none after
        v = legal.discounts(0.10, 0.10, 60)
        w = 1.1 ** (-1 / 12)
        expected_value = sum(w ** k for k in range(12, 61))
        self.assertAlmostEqual(legal.value_normal(1.0, 12, "G060", pm, None, v), expected_value, places=12)

    def test_generational_factor_past_2030(self):
        mort = synthetic({60: 0.01}, scale_rate=0.01)
        self.assertAlmostEqual(mort.q("male", 60, 2014), 0.01, places=15)
        self.assertAlmostEqual(mort.q("male", 60, 2030), 0.01 * 0.99 ** 16, places=15)
        self.assertAlmostEqual(mort.q("male", 60, 2032), 0.01 * 0.99 ** 18, places=15)  # 2031, 2032 reuse 2030
        self.assertAlmostEqual(mort.q("blended", 60, 2014), 0.01, places=15)

    def test_member_sex_parsing(self):
        self.assertEqual(legal.parse_sex(), ["male", "female"])  # key absent
        self.assertEqual(legal.parse_sex("F"), ["female"])
        self.assertEqual(legal.parse_sex("M"), ["male"])
        for bad in ("unknown", None, "f", "male", ""):
            with self.assertRaises(ValueError):
                legal.parse_sex(bad)

    def test_null_sex_raises_in_oracle(self):
        m = {"dob": "1972-03-01", "joined": "2017-03-01", "earnings": LOW, "spouse": None, "sex": None}
        with self.assertRaises(ValueError):
            expected(m, "2027-03-01")


class S72Refusal(unittest.TestCase):
    def test_workbook_absent_is_not_a_pass(self):
        m = {"dob": "1972-03-01", "joined": "2017-03-01", "earnings": LOW, "spouse": None}
        r = expected(m, "2027-03-01", cpm_path=os.devnull + "-absent")
        self.assertIsNone(r["s72"]["pass"])
        self.assertIn("workbook", r["s72"]["refused"])
        self.assertNotIn(legal.S72_REFERRAL, r["referrals"])

    def test_spouse_without_dob_refused(self):
        m = {"dob": "1972-03-01", "joined": "2017-03-01", "earnings": LOW, "spouse": {}}
        r = expected(m, "2027-03-01")
        self.assertIsNone(r["s72"]["pass"])

    def test_on_normal_retirement_date_not_applicable(self):
        m = {"dob": "1962-02-10", "joined": "1997-03-01", "earnings": LOW, "spouse": None}
        r = expected(m, "2027-03-01", cpm_path=os.devnull + "-absent")  # NRD 2027-03-01
        self.assertEqual(r["s72"], {"applicable": False, "pass": True, "corners": []})


@NEEDS_CPM
class S72WithCiaTable(unittest.TestCase):
    def setUp(self):
        self.mort = legal.mortality()
        self.rates = legal.load_rates()

    def test_table_loads_and_validates(self):
        for sex in ("male", "female"):
            self.assertEqual(self.mort.q(sex, 115, 2027), 1.0)
            q60 = self.mort.q(sex, 60, 2027)
            self.assertTrue(0 < q60 < self.mort.q(sex, 60, 2014))  # improvement lowers the rate
            self.assertTrue(q60 < self.mort.q(sex, 80, 2027))  # rates rise with age

    def test_harsh_reduction_fails_everywhere(self):
        # Early pension at 55 cut to 25% of the normal pension: far below any actuarial reduction.
        r = legal.s72_check(D("2500"), D("10000"), date(2027, 3, 1), date(2037, 4, 1), date(1972, 3, 1),
                            ["male", "female"], "G060", None, self.mort, Rates.HELD)
        self.assertEqual(r["rates_month"], "2026-10")
        self.assertEqual(len(r["corners"]), 8)
        self.assertFalse(any(c["pass"] for c in r["corners"]))
        self.assertFalse(r["pass"])

    def test_unreduced_early_pension_beats_deferred(self):
        r = legal.s72_check(D("10000"), D("10000"), date(2027, 3, 1), date(2029, 4, 1), date(1964, 3, 1),
                            ["female"], "JS60", date(1966, 1, 1), self.mort, self.rates)
        self.assertTrue(all(float(c["ratio"]) > 1 for c in r["corners"]))
        self.assertTrue(r["pass"])

    def test_plan_reduction_passes_and_sex_absent_runs_both(self):
        m = {"dob": "1972-03-01", "joined": "2017-03-01", "earnings": LOW, "spouse": None}
        r = expected(m, "2027-03-01")
        self.assertEqual({c["member_table"] for c in r["s72"]["corners"]}, {"male", "female"})
        self.assertEqual(r["s72"]["member_sex"], "absent from the record: both tables run")
        self.assertTrue(r["s72"]["pass"])
        self.assertEqual(r["referrals"], [])

    def test_harsh_plan_variant_is_referred(self):
        # A plan variant reducing 1% a month: 84 months -> 84%, 7,930 x 0.16 = 1,268.80. s. 8503 still passes.
        m = {"dob": "1972-03-01", "joined": "2017-03-01", "earnings": LOW, "spouse": None}
        with mock.patch("oracle.REDUCTION_PER_MONTH", D("0.01")):
            r = expected(m, "2027-03-01")
        self.assertEqual(r["annual"], "1268.8")
        self.assertTrue(r["s8503"]["pass"])
        self.assertFalse(r["s72"]["pass"])
        self.assertEqual(r["referrals"], [legal.S72_REFERRAL])

    def test_spouse_valued_with_blended_table(self):
        m = {"dob": "1972-03-01", "joined": "2017-03-01", "earnings": LOW, "spouse": {"dob": "1975-05-05"},
             "sex": "M"}
        r = expected(m, "2027-03-01")
        self.assertEqual(r["s72"]["spouse_table"], "blended 50% male 50% female")
        self.assertEqual(len(r["s72"]["corners"]), 4)
        self.assertEqual({c["member_table"] for c in r["s72"]["corners"]}, {"male"})
        self.assertEqual(r["s72"]["member_sex"], "M")
        self.assertTrue(r["s72"]["pass"])


class WorkbookIdentity(unittest.TestCase):
    def test_a_workbook_other_than_the_recorded_one_is_refused(self):
        import tempfile
        with tempfile.NamedTemporaryFile(suffix=".xlsx") as f:
            f.write(b"not the CIA's workbook")
            f.flush()
            with self.assertRaises(legal.CheckRefused):
                legal.load_cpm(f.name)


if __name__ == "__main__":
    unittest.main()
