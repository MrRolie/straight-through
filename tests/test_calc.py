"""Unit checks of the desk's grounding rule (dates read must be written in the request)."""
import os
import sys
import unittest

os.environ.setdefault("FIGURES", os.path.join(os.path.dirname(__file__), "..", "rules", "figures.json"))
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "services", "desk"))
import calc  # noqa: E402


class Written(unittest.TestCase):
    def test_forms_found(self):
        for text, iso in [("retire on 2027-03-01", "2027-03-01"), ("le 1er mars 2027", "2027-03-01"),
                          ("from March 1, 2027.", "2027-03-01"), ("en juillet 2027", "2027-07-01"),
                          ("born 04/10/1970", "1970-10-04"), ("né le 13 février 1966", "1966-02-13")]:
            self.assertTrue(calc.written(text, iso), (text, iso))

    def test_invented_date_refused(self):
        self.assertFalse(calc.written("Please start paying my pension from 2027-07-15.", "2027-07-01"))
        self.assertFalse(calc.written("in July 2027", "2027-07-15"))


if __name__ == "__main__":
    unittest.main()
