"""Unit checks of the desk's grounding rule (dates read must be written in the request) and of the
question-mark rule (a question the model did not read still sends the case to a person), and of plan 5.3 on
the worked examples B and C (docs/worked-examples.md): complete months of reduction, as the author ruled."""
import os
import sys
import unittest
from datetime import date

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


class QuestionMark(unittest.TestCase):
    F = {"request_type": "retirement", "member_questions": None}

    def test_question_mark_the_model_missed_is_a_reason(self):
        _, reasons, _ = calc.assess(dict(self.F), None, None, "form", None, None, (), "Can I start in May?")
        self.assertTrue(any("question mark" in r for r in reasons), reasons)

    def test_no_question_mark_no_reason(self):
        _, reasons, _ = calc.assess(dict(self.F), None, None, "form", None, None, (), "Please start in May.")
        self.assertFalse(any("question" in r for r in reasons), reasons)


class CompleteMonths(unittest.TestCase):
    B = {"member_no": "VB100014", "dob": "1968-01-12", "joined": "2002-05-01", "spouse": None,
         "earnings": {"2024": 145621.22, "2025": 154954.24, "2026": 153900.8}}
    C = {"member_no": "VB100049", "dob": "1967-10-17", "joined": "2012-01-01", "spouse": None,
         "earnings": {"2024": 50537.12, "2025": 52980.38, "2026": 54277.91}}

    def test_b_to_the_85_point_date(self):
        k, _ = calc.calculate(self.B, date(2027, 3, 1))
        self.assertEqual((k["reduction_months"], k["monthly"]), (6, 5156.29))

    def test_c_to_the_62nd_birthday(self):
        k, _ = calc.calculate(self.C, date(2027, 3, 1))
        self.assertEqual((k["reduction_months"], k["monthly"]), (31, 797.24))


if __name__ == "__main__":
    unittest.main()
