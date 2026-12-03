"""Hand-derived cases for the oracle. FICTIONAL plan and members; not actuarial advice.

Every expected value below is a literal worked by hand from plan/plan-text.md and the supplied figures; the
arithmetic is shown in each comment. No expected value is produced by calling the oracle's own helpers.

Shared figures for a 2027 retirement: FAE years 2024-2026; Average YMPE = (68,500 + 71,300 + 74,600) / 3
= 214,400 / 3 = 71,466.666...; defined benefit limit 2027 = 4,043.33.
"""

import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))  # -I drops the script directory

from oracle import UnsupportedYear, expected  # noqa: E402

LOW = {"2024": 60000, "2025": 61000, "2026": 62000}  # FAE 61,000 (below the Average YMPE)
MID = {"2024": 90000, "2025": 93000, "2026": 96000}  # FAE 93,000 (above)
HIGH = {"2024": 150000, "2025": 160000, "2026": 170000}  # FAE 160,000
HUGE = {"2024": 400000, "2025": 400000, "2026": 400000}  # FAE 400,000 (s. 8504 binds)


def m(dob, joined, earnings=LOW, spouse=None):
    return {"dob": dob, "joined": joined, "earnings": earnings, "spouse": spouse}


class Unreduced(unittest.TestCase):
    def test_exactly_62_fae_below_ympe(self):
        # age 1965-03-01 -> 2027-03-01 = 744 months = 62 exactly: unreduced (5.2).
        # service 2012-03-01 -> 2027-03-01 = 180 months = 15 y; points 924 (< 1020, so age decides).
        # 1.3% x 61,000 x 15 = 11,895.00; monthly 991.25.
        r = expected(m("1965-03-01", "2012-03-01"), "2027-03-01")
        self.assertTrue(r["eligible"])
        self.assertEqual(r["age_months"], 744)
        self.assertEqual(r["service_months"], 180)
        self.assertEqual(r["points_months"], 924)
        self.assertEqual(r["reduction_months"], 0)
        self.assertEqual(r["fae"], "61000")
        self.assertEqual(r["normal_annual"], "11895")
        self.assertEqual(r["monthly"], "991.25")
        self.assertEqual(r["form_code"], "G060")
        self.assertEqual(r["normal_retirement_date"], "2030-04-01")  # 65th birthday 2030-03-01, month following
        self.assertFalse(r["s8504_binds"])
        self.assertEqual(r["referrals"], [])

    def test_exactly_85_points_fae_above_ympe_spouse(self):
        # age 1967-03-01 -> 2027-03-01 = 720; service 2002-03-01 -> = 300; points 1020 = 85 x 12: unreduced.
        # per year: 1.3% x 214,400/3 + 2% x (279,000 - 214,400)/3 = (2,787.2 + 1,292)/3 = 4,079.2/3
        # x 25 y = 101,980/3 = 33,993.333...; monthly 101,980/36 = 2,832.777... -> 2,832.78.
        r = expected(m("1967-03-01", "2002-03-01", MID, {"dob": "1968-05-05"}), "2027-03-01")
        self.assertEqual(r["points_months"], 1020)
        self.assertEqual(r["reduction_months"], 0)
        self.assertTrue(r["average_ympe"].startswith("71466.6666"))
        self.assertTrue(r["normal_annual"].startswith("33993.3333"))
        self.assertEqual(r["monthly"], "2832.78")
        self.assertEqual(r["form_code"], "JS60")
        self.assertEqual(r["s8504_limit"], "101083.25")  # 4,043.33 x 25

    def test_retirement_on_normal_retirement_date(self):
        # dob 1962-02-10: 65th birthday 2027-02-10, NRD 2027-03-01 = requested date: not postponed.
        # service 1997-03-01 -> 30 y. per year (2,787.2 + 2% x (480,000 - 214,400))/3 = 8,099.2/3
        # x 30 = 80,992.00; monthly 6,749.333... -> 6,749.33.
        r = expected(m("1962-02-10", "1997-03-01", HIGH), "2027-03-01")
        self.assertEqual(r["normal_retirement_date"], "2027-03-01")
        self.assertEqual(r["age_months"], 780)
        self.assertEqual(r["referrals"], [])
        self.assertEqual(r["monthly"], "6749.33")

    def test_birthday_on_first_nrd_is_next_month(self):
        # dob 1962-03-01: 65th birthday 2027-03-01; "first day of the month following" -> 2027-04-01.
        r = expected(m("1962-03-01", "1997-03-01", HIGH), "2027-04-01")
        self.assertEqual(r["normal_retirement_date"], "2027-04-01")
        self.assertEqual(r["referrals"], [])
        self.assertIsNotNone(r["monthly"])


class Reduced(unittest.TestCase):
    def test_one_month_before_62_birthday_on_first(self):
        # age 1965-04-01 -> 2027-03-01 = 743; 62nd birthday 2027-04-01; points 923, 85-point date far later.
        # 1 complete month -> 0.25%. 11,895 x 0.9975 = 11,865.2625; /12 = 988.771875 -> 988.77.
        r = expected(m("1965-04-01", "2012-03-01"), "2027-03-01")
        self.assertEqual(r["age_months"], 743)
        self.assertEqual(r["birthday_62"], "2027-04-01")
        self.assertEqual(r["reduction_months"], 1)
        self.assertEqual(r["reduction"], "0.0025")
        self.assertEqual(r["monthly"], "988.77")

    def test_84_points_11_months_reaches_85_next_first(self):
        # age 720 + service (2002-04-01 -> 2027-03-01) 299 = 1019. On 2027-04-01: 721 + 300 = 1021.
        # 85-point date 2027-04-01, before 62nd birthday 2029-03-01 -> 1 month, 0.25%.
        # 4,079.2/3 x 299/12 = 1,219,680.8/36 = 33,880.0222...; x 0.9975 /12 = 2,816.2768... -> 2,816.28.
        r = expected(m("1967-03-01", "2002-04-01", MID), "2027-03-01")
        self.assertEqual(r["points_months"], 1019)
        self.assertEqual(r["points_85_date"], "2027-04-01")
        self.assertEqual(r["reduction_months"], 1)
        self.assertEqual(r["monthly"], "2816.28")

    def test_85_points_mid_month_counts_complete_months_to_that_date(self):
        # age 1967-03-15 -> 2027-03-01 = 719; service 300; points 1019. On 2027-03-15 age 720 -> 1020.
        # Complete months 2027-03-01 -> 2027-03-15 = 0: no reduction (reading in README).
        r = expected(m("1967-03-15", "2002-03-01", MID), "2027-03-01")
        self.assertEqual(r["points_months"], 1019)
        self.assertEqual(r["points_85_date"], "2027-03-15")
        self.assertEqual(r["reduction_months"], 0)

    def test_anniversaries_on_different_days(self):
        # dob 1967-03-10, joined 2002-03-20, retire 2027-01-01.
        # age to 2026-12-10 = 717; service to 2026-12-20 = 297; points 1014. Points then rise on the 10th
        # and 20th: Jan 10 1015, Jan 20 1016, Feb 10 1017, Feb 20 1018, Mar 10 1019, Mar 20 1020.
        # 85-point date 2027-03-20 (< 62nd birthday 2029-03-10); complete months Jan 1 -> Mar 20 = 2: 0.5%.
        # 793 x 24.75 = 19,626.75; x 0.995 = 19,528.61625; /12 = 1,627.3846875 -> 1,627.38.
        r = expected(m("1967-03-10", "2002-03-20"), "2027-01-01")
        self.assertEqual(r["age_months"], 717)
        self.assertEqual(r["service_months"], 297)
        self.assertEqual(r["points_85_date"], "2027-03-20")
        self.assertEqual(r["reduction_months"], 2)
        self.assertEqual(r["annual"], "19528.61625")
        self.assertEqual(r["monthly"], "1627.38")

    def test_62nd_birthday_mid_month_retire_first_of_that_month(self):
        # age 1965-03-20 -> 2027-03-01 = 743 (not yet 62); 62nd birthday 2027-03-20; 0 complete months.
        r = expected(m("1965-03-20", "2012-03-01"), "2027-03-01")
        self.assertEqual(r["age_months"], 743)
        self.assertEqual(r["reduction_months"], 0)
        self.assertEqual(r["monthly"], "991.25")

    def test_exactly_55_maximum_reduction(self):
        # age 1972-03-01 -> 2027-03-01 = 660 = 55: eligible. 62nd birthday 2034-03-01; service 120,
        # points 780 grow 2/month, reach 1020 only in 2037 -> 84 months, 21%.
        # 0.013 x 61,000 x 10 = 7,930; x 0.79 = 6,264.70; /12 = 522.0583 -> 522.06.
        r = expected(m("1972-03-01", "2017-03-01"), "2027-03-01")
        self.assertTrue(r["eligible"])
        self.assertEqual(r["reduction_months"], 84)
        self.assertEqual(r["monthly"], "522.06")


class LeapDay(unittest.TestCase):
    def test_leap_birthday_nrd_and_62(self):
        # dob 1964-02-29. Month-end reading: 65th birthday 2029-02-28 -> NRD 2029-03-01;
        # 62nd birthday 2026-02-28; age at 2027-03-01 = 756 (63 y): unreduced.
        r = expected(m("1964-02-29", "2012-03-01"), "2027-03-01")
        self.assertEqual(r["normal_retirement_date"], "2029-03-01")
        self.assertEqual(r["birthday_62"], "2026-02-28")
        self.assertEqual(r["age_months"], 756)
        self.assertEqual(r["reduction_months"], 0)

    def test_leap_birthday_reduction_counts_to_feb_28(self):
        # dob 1968-02-29; age at 2027-03-01 = 708; 62nd birthday 2030-02-28 (month-end reading).
        # service 2017-03-01 -> 120; points 828, 85 reached ~2035. Complete months 2027-03-01 ->
        # 2030-02-28 = 35 (a 1 March birthday would give 36). 7,930 x (1 - 0.0875) = 7,236.125;
        # /12 = 603.0104 -> 603.01.
        r = expected(m("1968-02-29", "2017-03-01"), "2027-03-01")
        self.assertEqual(r["birthday_62"], "2030-02-28")
        self.assertEqual(r["reduction_months"], 35)
        self.assertEqual(r["monthly"], "603.01")


class Rounding(unittest.TestCase):
    def test_monthly_from_unrounded_annual(self):
        # FAE 60,002; 15 y; 1 month reduction. 0.013 x 60,002 = 780.026; x 15 = 11,700.39;
        # x 0.9975 = 11,671.139025; /12 = 972.5949... -> 972.59.
        # (Rounding the annual first: 11,671.14 / 12 = 972.595 -> 972.60.)
        e = {"2024": 60002, "2025": 60002, "2026": 60002}
        r = expected(m("1965-04-01", "2012-03-01", e), "2027-03-01")
        self.assertEqual(r["annual"], "11671.139025")
        self.assertEqual(r["monthly"], "972.59")

    def test_half_cent_rounds_up(self):
        # s. 8504 binds (see Limits); 121,299.90 / 12 = 10,108.325 -> 10,108.33 (half up).
        r = expected(m("1962-02-10", "1997-03-01", HUGE), "2027-03-01")
        self.assertEqual(r["monthly"], "10108.33")


class ExactArithmetic(unittest.TestCase):
    def test_rounding_helpers_are_exact(self):
        # 616,199.22 / 12 = 51,349.935 exactly: half up to 51,349.94 (Decimal division at 40 digits could leave
        # ...934999... and round down).
        from fractions import Fraction
        from oracle import cents, fmt
        self.assertEqual(cents(Fraction(61619922, 1200)), "51349.94")
        self.assertEqual(cents(Fraction(-1, 200)), "-0.01")  # half away from zero
        self.assertEqual(cents(Fraction(1, 3)), "0.33")
        self.assertEqual(fmt(Fraction(1026898125, 25000)), "41075.925")  # terminating: every digit
        self.assertTrue(fmt(Fraction(1, 3)).startswith("0.3333333333"))  # repeating: 40 digits


class MembershipWeightedFae(unittest.TestCase):
    """R18: the author chose "salary paid while a member, averaged over the membership time in the three years"
    (2026-11-26); the month weights, applied to the YMPE too, are the project's drafting, kept as drafted by the
    author's choice of 2026-11-27."""

    def test_joined_mid_window(self):
        # Joined 2025-07-01, start 2027-03-01: weights 2024 0, 2025 6, 2026 12.
        # FAE = (6 x 61,000 + 12 x 62,000)/18 = 1,110,000/18 = 61,666.67; avg YMPE = (6 x 71,300 + 12 x 74,600)/18
        # = 1,323,000/18 = 73,500 (FAE below it). Age 744 (62): unreduced. S = 20 months.
        # 1.3% x 1,110,000/18 x 20/12 = 288,600/216 = 1,336.111...; /12 = 111.3425... -> 111.34.
        r = expected(m("1965-03-01", "2025-07-01"), "2027-03-01", cpm_path=os.devnull + "-absent")
        self.assertEqual(r["fae_months"], {"2024": 0, "2025": 6, "2026": 12})
        self.assertEqual(r["average_ympe"], "73500")
        self.assertEqual(r["service_months"], 20)
        self.assertEqual(r["monthly"], "111.34")

    def test_full_membership_unchanged(self):
        r = expected(m("1965-03-01", "2012-03-01"), "2027-03-01", cpm_path=os.devnull + "-absent")
        self.assertEqual(r["fae_months"], {"2024": 12, "2025": 12, "2026": 12})
        self.assertEqual(r["monthly"], "991.25")

    def test_no_membership_month(self):
        # Joined 2027-01-01, start 2027-03-01: 2024 to 2026 have 0 months: no FAE, no amount.
        r = expected(m("1965-03-01", "2027-01-01"), "2027-03-01", cpm_path=os.devnull + "-absent")
        self.assertIsNone(r["fae"])
        self.assertIsNone(r["monthly"])
        self.assertTrue(any("R18" in x for x in r["referrals"]))


class ExactHalfCent(unittest.TestCase):
    def test_vb100105_dob_changed_to_29_february(self):
        # Generated member VB100105 (FICTIONAL) with only the date of birth changed to 1968-02-29.
        # Start 2027-02-01: age 707 months (58 y 11 m), service 1991-04-01 -> 430 months, points 1137 >= 1020:
        # unreduced. Accrual (1.3% x 214,400 + 2% x (308,201.20 - 214,400))/3 = (2,787.20 + 1,876.024)/3
        # = 4,663.224/3; x 430/12 = 2,005,186.32/36 = 55,699.62 exactly (limit 4,043.33 x 430/12 = 144,885.99).
        # Monthly 55,699.62/12 = 4,641.635 exactly -> 4,641.64 (half up; 40-digit division gave 4,641.63).
        m = {"dob": "1968-02-29", "joined": "1991-04-01", "spouse": None, "sex": "M",
             "earnings": {"2024": 102366.92, "2025": 101894.65, "2026": 103939.63}}
        r = expected(m, "2027-02-01", cpm_path=os.devnull + "-absent")
        self.assertEqual((r["age_months"], r["service_months"], r["points_months"]), (707, 430, 1137))
        self.assertEqual(r["reduction_months"], 0)
        self.assertEqual(r["annual"], "55699.62")
        self.assertEqual(r["monthly"], "4641.64")


class Limits(unittest.TestCase):
    def test_s8504_binds(self):
        # per year (2,787.2 + 2% x (1,200,000 - 214,400))/3 = 22,499.2/3 = 7,499.73 > 4,043.33.
        # limit 4,043.33 x 30 = 121,299.90; annual capped there; referred.
        r = expected(m("1962-02-10", "1997-03-01", HUGE), "2027-03-01")
        self.assertTrue(r["s8504_binds"])
        self.assertEqual(r["s8504_limit"], "121299.9")
        self.assertEqual(r["annual"], "121299.9")
        self.assertEqual(r["referrals"], ["plan 4.2 / ITR s. 8504"])
        self.assertTrue(r["eligible"])


class NoAmount(unittest.TestCase):
    def test_under_55(self):
        # age 1972-04-01 -> 2027-03-01 = 659 < 660.
        r = expected(m("1972-04-01", "2017-03-01"), "2027-03-01")
        self.assertFalse(r["eligible"])
        self.assertEqual(r["referrals"], ["plan 5.1"])
        self.assertIsNone(r["monthly"])

    def test_after_normal_retirement_date(self):
        # dob 1962-02-10: NRD 2027-03-01; 2027-04-01 is postponed.
        r = expected(m("1962-02-10", "1997-03-01", HIGH), "2027-04-01")
        self.assertTrue(r["eligible"])
        self.assertEqual(r["referrals"], ["plan 7.1"])
        self.assertIsNone(r["monthly"])
        self.assertIsNone(r["annual"])

    def test_not_first_of_month(self):
        r = expected(m("1965-03-01", "2012-03-01"), "2027-03-15")
        self.assertFalse(r["eligible"])
        self.assertEqual(r["referrals"], ["plan 8.2"])
        self.assertIsNone(r["monthly"])

    def test_missing_earnings_year(self):
        r = expected(m("1965-03-01", "2012-03-01", {"2025": 61000, "2026": 62000}), "2027-03-01")
        self.assertTrue(r["eligible"])
        self.assertEqual(r["referrals"], ["plan 2.4"])
        self.assertIsNone(r["fae"])
        self.assertIsNone(r["monthly"])

    def test_retirement_before_joining(self):
        r = expected(m("1965-03-01", "2027-06-01"), "2027-03-01")
        self.assertFalse(r["eligible"])
        self.assertIsNone(r["monthly"])


class Figures(unittest.TestCase):
    def test_2025_needs_2022_ympe(self):
        with self.assertRaises(UnsupportedYear):
            expected(m("1963-03-01", "2000-03-01", {"2022": 1, "2023": 1, "2024": 1}), "2025-03-01")

    def test_2026_has_its_figures(self):
        """2026: YMPE 2023-2025 (66,600, 68,500, 71,300) and the 2026 limit are supplied."""
        r = expected(m("1964-03-01", "2000-03-01", {"2023": 60000, "2024": 61000, "2025": 62000}), "2026-03-01")
        self.assertEqual(r["average_ympe"], "68800")

    def test_2028_needs_2028_db_limit(self):
        with self.assertRaises(UnsupportedYear):
            expected(m("1965-03-01", "2000-03-01", {"2025": 1, "2026": 1, "2027": 1}), "2028-03-01")


if __name__ == "__main__":
    unittest.main()
