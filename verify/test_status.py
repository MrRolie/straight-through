"""Hand-worked rows for verify/status.py (docs/termination.md, Reading R92; FICTIONAL plan), written from R92's
table, not from the desk. Run: python3 -I -m unittest discover -s verify -p 'test_status.py'"""
import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import status  # noqa: E402  (verify/status.py)


class EachRow(unittest.TestCase):
    def test_retirement(self):
        self.assertEqual(status.retirement("2027-03-01", 1234.565, "JS60"),
                         {"status": "RETRAITE", "effective": "2027-03-01", "monthly": "1234.57", "form": "JS60"})
        with self.assertRaises(ValueError):
            status.retirement("2027-03-01", 1234.56, None)

    def test_termination(self):
        self.assertEqual(status.termination("2026-08-15", "512.34"),
                         {"status": "TERMINE", "effective": "2026-08-15", "monthly": "512.34", "form": None})

    def test_answers_from_the_day_received(self):
        """Keep: DIFFERE with the deferred pension; transfer and refund: no pension remains (plan 9.13). Each from
        the day the answer was received, a day that is not the first of a month."""
        self.assertEqual(status.answer("deferred", "2026-12-04", 512.34),
                         {"status": "DIFFERE", "effective": "2026-12-04", "monthly": "512.34", "form": None})
        self.assertEqual(status.answer("transfer", "2026-12-04", 512.34),
                         {"status": "TRANSFERE", "effective": "2026-12-04", "monthly": "0.00", "form": None})
        self.assertEqual(status.answer("refund", "2026-12-04", 20.10),
                         {"status": "REMBOURSE", "effective": "2026-12-04", "monthly": "0.00", "form": None})
        with self.assertRaises(KeyError):
            status.answer("cash", "2026-12-04", 1.0)

    def test_recompute(self):
        """A changed pension: RETRAITE again from the same start date with the revised amount (R30); unchanged:
        no change (R32)."""
        self.assertEqual(status.recompute(True, "2027-03-01", 1240.10, "G060"),
                         {"status": "RETRAITE", "effective": "2027-03-01", "monthly": "1240.10", "form": "G060"})
        self.assertIsNone(status.recompute(False, "2027-03-01", 1240.10, "G060"))

    def test_same(self):
        row = status.answer("refund", "2026-12-04")
        self.assertTrue(status.same(row, {"status": "REMBOURSE", "effective": "2026-12-04", "monthly": 0.0,
                                          "form": None}))
        self.assertFalse(status.same(row, {"status": "REMBOURSE", "effective": "2026-12-04", "monthly": 20.1,
                                           "form": None}))
        self.assertFalse(status.same(row, {"status": "REMBOURSE", "effective": "2026-12-01", "monthly": 0.0,
                                           "form": None}))
        self.assertTrue(status.same(None, None))
        self.assertFalse(status.same(None, {"status": "RETRAITE"}))


if __name__ == "__main__":
    unittest.main()
