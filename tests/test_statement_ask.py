"""R81 as amended (UNREVIEWED): on a termination, a "question" the reading model filled that only asks to be sent the
statement the desk drafts anyway is not a question (`calc.statement_ask`, `calc.asks_a_question`).

The table holds texts the rule must clear (the whole text is such a request, in one of the fixed forms) and texts it
must keep (anything more, anything else, a "?"). The cleared rows include the model's texts on the spent termination
splits (term_tune, term_heldout, term_heldout2, as recorded on 2026-12-02); the kept rows include their real questions
and requests. Then loosened copies of the rule (mutants), each of which must let a kept row through, and the whole
case: a confirmed termination with only the ask goes straight through, one with anything more goes to a person. All
texts are invented."""
import os
import re
import sys
import unittest
from unittest import mock

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
os.environ.setdefault("FIGURES", os.path.join(ROOT, "rules", "figures.json"))
sys.path.insert(0, os.path.join(ROOT, "services", "desk"))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import calc  # noqa: E402
import readings  # noqa: E402
import straight  # noqa: E402

CLEARED = [
    # the model's texts on the spent splits
    "Please send me my termination statement.",
    "Please send the statement I am entitled to.",
    "send the statement I am entitled to",
    "Send termination statement",
    " Please send the expected statement (relevé)",
    "Veuillez m'envoyer mon relevé de fin de participation.",
    "Merci de m'envoyer le relevé prévu.",
    "envoyez le relevé prévu",
    # the same forms written otherwise
    "PLEASE SEND ME MY TERMINATION STATEMENT",
    "Please  send me\nmy statement.",
    "Please send me the statement I’m entitled to.",
    "Kindly send me my statement, please.",
    "Mail me my termination statement.",
    "Merci de me faire parvenir le relevé auquel j’ai droit.",
    "Envoyez-moi mon relevé de cessation, s'il vous plaît.",
    "veuillez m'envoyer le relevé",
]
KEPT = [
    # real questions and requests the model read on the spent splits (each must stay a question)
    "Will my pension be indexed?",
    "Will my pension be indexed",
    "Puis-je transférer ma valeur au régime de mon nouvel employeur ?",
    "Pouvez-vous transférer ma valeur au régime de mon nouvel employeur",
    "I do not have a spouse. Will my pension be indexed?",
    "update address to 12 Harbour Street, Saint-Héron QC",
    "What are my options for my pension?",
    "Quelles sont mes options pour ma rente",
    "Could you also send me an estimate for retiring at 65?",
    "Veuiller m'envoyer mon relevé de fin de participation.",                 # the model's own typo: a doubt, kept
    # the ask with anything more
    "Please send me my termination statement. Will my pension be indexed?",
    "Please send me my termination statement and tell me whether my pension is indexed.",
    "Please send me my termination statement; I also want to transfer my value to my new employer's plan.",
    "Please send me my termination statement by registered mail.",
    "Please send me my termination statement and my spouse's.",
    "Please send my termination statement to my new address.",
    "Please send me my termination statement?",
    "When will I receive the statement?",
    "When will I receive the statement",
    "Send me my statement and the transfer forms.",
    "Merci de m'envoyer le relevé prévu et de m'appeler.",
    "Veuillez m'envoyer mon relevé de fin de participation à ma nouvelle adresse.",
    "Quand vais-je recevoir le relevé ?",
    # near forms not in the list
    "Please send me my pension statement.",
    "Please send me my options.",
    "Please send what I am entitled to.",
    "Please do not send me my termination statement.",
    "Please send me my termination statement again.",
    "Please send me my termination statement I am entitled to it.",
    "send",
    "statement",
    "",
    None,
]


class Table(unittest.TestCase):
    def test_cleared(self):
        for t in CLEARED:
            self.assertTrue(calc.statement_ask(t), repr(t))
            self.assertFalse(calc.asks_a_question({"request_type": "termination", "member_questions": t}), repr(t))

    def test_kept(self):
        for t in KEPT:
            self.assertFalse(calc.statement_ask(t), repr(t))
            if t:
                self.assertTrue(calc.asks_a_question({"request_type": "termination", "member_questions": t}), repr(t))

    def test_only_on_a_termination(self):
        """A retirement or an answer to a statement keeps every reading as a question: the rule is the termination's."""
        for kind in ("retirement", "election", "recompute", "other", None):
            self.assertTrue(calc.asks_a_question({"request_type": kind,
                                                  "member_questions": "Please send me my termination statement."}))

    def test_switched_off(self):
        with mock.patch.object(readings, "STATEMENT_ASK_IS_NO_QUESTION", False):
            self.assertTrue(calc.asks_a_question({"request_type": "termination",
                                                  "member_questions": "Please send me my termination statement."}))

    def test_no_reading_no_question(self):
        for q in (None, ""):
            self.assertFalse(calc.asks_a_question({"request_type": "termination", "member_questions": q}))


def loosened(pattern=None, search=False, allow_q=False):
    """A copy of calc.statement_ask with one guard loosened."""
    def fn(text):
        if not text or not isinstance(text, str) or ("?" in text and not allow_q):
            return False
        t = text.replace("’", "'").lower()
        t = " ".join(t.split()).rstrip(".?" if allow_q else ".").strip()
        rx = re.compile(pattern) if pattern else calc.STATEMENT_ASK
        return (rx.search(t) if search else rx.fullmatch(t)) is not None
    return fn


MUTANTS = {
    # a substring match: "the ask with anything more" passes
    "search, not the whole text": (loosened(search=True),
                                   "Please send me my termination statement and tell me whether my pension is indexed."),
    # a question mark allowed in the reading
    "a '?' allowed": (loosened(allow_q=True), "Please send me my termination statement?"),
    # anything after the statement allowed
    "a free tail": (loosened(pattern=calc.STATEMENT_ASK.pattern + r".*"),
                    "Please send me my termination statement by registered mail."),
    # any word before "statement"
    "any word before the statement": (loosened(pattern=calc.STATEMENT_ASK.pattern.replace(
        r"(?:(?:termination|expected)\s+)?", r"(?:\w+\s+)?")), "Please send me my pension statement."),
}


class Mutants(unittest.TestCase):
    def test_each_mutant_lets_a_kept_row_through(self):
        for name, (fn, row) in MUTANTS.items():
            self.assertIn(row, KEPT, name)
            self.assertFalse(calc.statement_ask(row), name)
            self.assertTrue(fn(row), name)
            for t in CLEARED:                       # the mutant is a loosening: it clears what the rule clears
                self.assertTrue(fn(t), (name, t))


class Gate(unittest.TestCase):
    """straight.no_question on the facts of test_straight: the ask alone confirms, anything more does not, and a '?' in
    what the member wrote still stops the case whatever the reading."""

    def facts(self, **kw):
        import test_straight
        return test_straight.facts(**kw)

    def test_the_ask_alone_confirms(self):
        f = self.facts()
        ok, note = straight.no_question(self.facts(fields=dict(f["fields"],
                                                               member_questions="Merci de m'envoyer le relevé prévu.")))
        self.assertTrue(ok, note)
        self.assertIn("only asks for the statement", note)

    def test_anything_more_does_not(self):
        f = self.facts()
        for q in ("Please send me my termination statement. Will my pension be indexed",
                  "Please send me my termination statement and tell me whether my pension is indexed."):
            ok, note = straight.no_question(self.facts(fields=dict(f["fields"], member_questions=q)))
            self.assertFalse(ok, q)

    def test_a_question_mark_still_stops(self):
        f = self.facts()
        x = dict(f["fields"], member_questions="Please send me my termination statement.")
        self.assertFalse(straight.no_question(self.facts(fields=x, free_text="Send my statement. Is it indexed?"))[0])
        self.assertFalse(straight.no_question(self.facts(fields=x, subject="My statement?"))[0])

    def test_switched_off(self):
        f = self.facts()
        x = dict(f["fields"], member_questions="Please send me my termination statement.")
        with mock.patch.object(readings, "STATEMENT_ASK_IS_NO_QUESTION", False):
            self.assertFalse(straight.no_question(self.facts(fields=x))[0])


class WholeCase(unittest.TestCase):
    """calc.assess on a confirmed termination (test_straight's member VB100303): the ask alone goes straight through,
    with no "the member asks" reason; the ask with a question written without a "?" goes to a person."""

    def setUp(self):
        import test_straight
        if not test_straight.WORKBOOK:
            self.skipTest("the CIA workbook is absent (CPM_WORKBOOK): the whole-case test is not run")
        self.ts = test_straight

    def assess(self, q, text):
        m = self.ts.record("VB100303")
        x = self.ts.fields(m, member_questions=q)
        return calc.assess(x, m, self.ts.RECEIVED, "form", None, None, (), text,
                           receipt={"basis": "form", "clock_settable": False}, history=[])

    def test_the_ask_alone(self):
        route, reasons, k = self.assess("Please send me my termination statement.",
                                        "Please send me my termination statement.")
        self.assertEqual((route, reasons), ("clean", []))
        self.assertIn("only asks for the statement", k["straight_through"]["checks"]["no_question"]["note"])

    def test_the_ask_and_a_question(self):
        q = "Please send me my termination statement. Will my pension be indexed"
        route, reasons, k = self.assess(q, q)
        self.assertEqual(route, "review")
        self.assertIn("no_question", k["straight_through"]["missing"])
        self.assertIn(f"the member asks: {q}", reasons)

    def test_switched_off(self):
        with mock.patch.object(readings, "STATEMENT_ASK_IS_NO_QUESTION", False):
            route, reasons, k = self.assess("Please send me my termination statement.",
                                            "Please send me my termination statement.")
        self.assertEqual(route, "review")
        self.assertIn("no_question", k["straight_through"]["missing"])


if __name__ == "__main__":
    unittest.main()
