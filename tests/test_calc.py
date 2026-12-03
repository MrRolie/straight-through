"""Unit checks of the desk's grounding rule (dates read must be written in the request) and of the
question-mark rule (a question the model did not read still sends the case to a person), and of plan 5.3 on
the worked examples B and C (docs/worked-examples.md): complete months of reduction, as the author chose."""
import os
import sys
import unittest
from datetime import date
from decimal import Decimal
from fractions import Fraction

os.environ.setdefault("FIGURES", os.path.join(os.path.dirname(__file__), "..", "rules", "figures.json"))
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "services", "desk"))
import calc  # noqa: E402
import termination  # noqa: E402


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


class StatementLineRecomputes(unittest.TestCase):
    """The statement prints plan 4.1 as months/12 × (lower + upper) = normal, the parts to four places. The desk
    rounds once, on exact fractions, so no printed precision recomputes exactly every time; four places keep the
    recomputation within one cent, and the line says the parts are rounded. With the parts rounded to cents a member
    with 234 months and earnings 129,186.04 a year printed 19.5 × (929.07 + 1,154.39) = 40,627.36, which
    recomputes to 40,627.47 (0.11 off); worked example C recomputes to 10,370.66 against 10,370.67."""

    def line_recomputes(self, member, ret):
        k, _ = calc.calculate(member, ret)
        got = Fraction(k["service_months"], 12) * (Fraction(str(k["accrual_lower"])) + Fraction(str(k["accrual_upper"])))
        self.assertLessEqual(abs(termination.cents(got) - termination.cents(Fraction(str(k["normal_annual"])))),
                             Decimal("0.01"), (member["member_no"], k))

    def test_worked_examples(self):
        self.line_recomputes(CompleteMonths.B, date(2027, 3, 1))
        self.line_recomputes(CompleteMonths.C, date(2027, 3, 1))

    def test_the_case_that_showed_the_gap(self):
        self.line_recomputes({"member_no": "T", "dob": "1962-01-15", "joined": "2007-09-01", "spouse": None,
                              "earnings": {"2024": 129186.04, "2025": 129186.04, "2026": 129186.04}}, date(2027, 3, 1))

    def test_a_spread_of_members(self):
        for i in range(300):
            pay = 40000 + i * 397.13
            self.line_recomputes({"member_no": f"S{i}", "dob": "1962-01-15", "joined": f"{1990 + i % 30}-0{1 + i % 9}-01",
                                  "spouse": None, "earnings": {"2024": pay, "2025": pay * 1.03, "2026": pay * 1.05}},
                                 date(2027, 3, 1))


if __name__ == "__main__":
    unittest.main()
