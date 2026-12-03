"""Hand-worked windows of the member's election (docs/termination.md section 12.2, the project's, chosen by the author
from its proposals on 2026-12-01), counted on a calendar, against verify/election.py. FICTIONAL members."""
import os
import sys
import unittest
from datetime import date

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import election  # noqa: E402

D = date.fromisoformat


def spans(ws):
    return [(w["kind"], w["start"], w["end"]) for w in ws]


class Windows(unittest.TestCase):
    def test_cutoff_before_the_first_anniversary(self):
        """Born 1974-03-20: NRD 2039-04-01, cutoff 2029-04-01. Last day 2026-11-05, statement mailed 2026-12-01.
        Day 90 after 1 December: 30 days to 31 December, 31 to 31 January, 28 to 28 February, 1 to 1 March."""
        self.assertEqual(spans(election.windows("transfer", D("1974-03-20"), D("2026-11-05"), D("2026-12-01"))), [
            ("first", "2026-12-01", "2027-03-01"), ("cutoff", "2029-04-01", "2029-06-30")])

    def test_day_90_in_day_91_out(self):
        args = ("transfer", D("1974-03-20"), D("2026-11-05"), D("2026-12-01"))
        self.assertEqual(election.classify(*args, D("2027-03-01"))["basis"], "a")
        late = election.classify(*args, D("2027-03-02"))
        self.assertFalse(late["open"])
        self.assertEqual(late["later"], [{"kind": "cutoff", "start": "2029-04-01", "end": "2029-06-30"}])
        self.assertFalse(election.classify(*args, D("2026-11-30"))["open"])      # before the statement was received

    def test_refund_runs_to_nrd(self):
        """The same member's refund windows: no cutoff window; fifth anniversaries 2031-11-05 and 2036-11-05 (2041 is
        after NRD 2039-04-01). 5 November + 90 days: 25 to 30 November, 31, 31, 3 to 3 February."""
        self.assertEqual(spans(election.windows("refund", D("1974-03-20"), D("2026-11-05"), D("2026-12-01"))), [
            ("first", "2026-12-01", "2027-03-01"), ("fifth-1", "2031-11-05", "2032-02-03"),
            ("fifth-2", "2036-11-05", "2037-02-03")])

    def test_far_cutoff(self):
        """Born 1985-06-10: NRD 2050-07-01, cutoff 2040-07-01. Last day 2026-07-17: anniversaries 2031 and 2036 open
        windows, 2041 is after the cutoff. 17 July + 90: 14, 31, 30, 15 -> 15 October; 1 July + 90 -> 29 September."""
        ws = election.windows("transfer", D("1985-06-10"), D("2026-07-17"), D("2026-08-10"))
        self.assertEqual(spans(ws)[1:], [("fifth-1", "2031-07-17", "2031-10-15"), ("fifth-2", "2036-07-17", "2036-10-15"),
                                         ("cutoff", "2040-07-01", "2040-09-29")])
        hit = election.classify("transfer", D("1985-06-10"), D("2026-07-17"), D("2026-08-10"), D("2031-10-15"))
        self.assertEqual((hit["window"]["kind"], hit["basis"]), ("fifth-1", "b"))

    def test_anniversary_on_the_cutoff_opens(self):
        """Born 1975-06-10 (cutoff 2030-07-01), last day 2025-07-01: the fifth anniversary IS the cutoff, so it is not
        after it and opens a window, which coincides with the cutoff window."""
        ws = spans(election.windows("transfer", D("1975-06-10"), D("2025-07-01"), D("2025-08-01")))
        self.assertEqual(ws[1:], [("cutoff", "2030-07-01", "2030-09-29"), ("fifth-1", "2030-07-01", "2030-09-29")])

    def test_overlap_the_first_window_wins(self):
        """Born 1974-03-20 (cutoff 2029-04-01), last day 2029-03-15, statement mailed 2029-04-10: the cutoff window,
        1 April + 90 days = 30 June, starts before the first, 10 April + 90 days (20, 31, 30, 9) = 9 July. An answer on
        20 April is in both: the first window's value applies (s. 98(2)(a), section 12.2)."""
        args = ("transfer", D("1974-03-20"), D("2029-03-15"), D("2029-04-10"))
        r = election.classify(*args, D("2029-04-20"))
        self.assertEqual((r["window"], r["basis"]), ({"kind": "first", "start": "2029-04-10", "end": "2029-07-09"}, "a"))
        early = election.classify(*args, D("2029-04-05"))
        self.assertEqual((early["window"]["kind"], early["basis"]), ("cutoff", "b"))
        self.assertEqual(election.classify(*args, D("2029-07-09"))["basis"], "a")

    def test_29_february(self):
        ws = election.windows("refund", D("1980-01-15"), D("2028-02-29"), D("2028-03-15"))
        self.assertEqual(ws[1]["start"], "2033-02-28")

    def test_no_transfer_right_past_the_cutoff(self):
        """Born 1966-05-02: cutoff 2021-06-01; a last day in 2026 has no transfer window, a refund still has some."""
        self.assertEqual(election.windows("transfer", D("1966-05-02"), D("2026-09-30"), D("2026-10-15")), [])
        self.assertEqual(election.windows("refund", D("1966-05-02"), D("2026-09-30"), D("2026-10-15"))[0]["start"],
                         "2026-10-15")

    def test_nrd_in_december(self):
        self.assertEqual(election.normal_retirement_date(D("1980-12-03")), D("2046-01-01"))
        self.assertEqual(election.transfer_cutoff(D("1980-12-03")), D("2036-01-01"))


if __name__ == "__main__":
    unittest.main()
