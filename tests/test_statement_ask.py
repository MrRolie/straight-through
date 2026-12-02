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


def body(ask_and_more):
    """A termination email body as term_ask writes it, with `ask_and_more` where the request stands."""
    return ("Hello,\n\nMy last day of employment with Ferronnerie Val-Brume was June 10, 2026. " + ask_and_more +
            " Member number: VB101088. Date of birth: June 3, 1973. I do not have a spouse.\n\nThanks,\nMarc Murray")


ASK = "Please send me my termination statement."
FR_ASK = "Merci de m'envoyer le relevé prévu."
MEMBER = {"given": "Marc", "surname": "Murray"}        # the record's name, for the sign-off line of body()
SUBJECT = "End of employment"
GROUNDED = [
    # (the member's own text, the model's reading, cleared?)
    (body(ASK), ASK, True),
    # F4: the member's words are the request, the model's reading is something else: kept (no workbook needed)
    (body(ASK), "Will my pension be indexed", False),
    # the review of 2026-12-02: a second request or a question in a sentence of its own, with no asking word, that
    # the model left out of its reading. Each must keep the question.
    (body(ASK + " And the transfer forms."), ASK, False),
    (body(FR_ASK + " Et les formulaires de transfert."), FR_ASK, False),
    (body(ASK + " How much will my transfer value be."), ASK, False),
    (body(ASK + " Will my pension be indexed."), ASK, False),
    (body(ASK + " Is my spouse entitled to anything."), ASK, False),
    (body(FR_ASK + " Est-ce que ma rente sera indexée."), FR_ASK, False),
    (body(FR_ASK + " Combien vaut ma rente."), FR_ASK, False),
    (body(FR_ASK + " Quand vais-je recevoir le paiement."), FR_ASK, False),
    (body(ASK + " I'd like the transfer forms too."), ASK, False),
    (body(ASK + " The transfer forms are needed as well."), ASK, False),
    (body(ASK + " Requesting the transfer forms as well."), ASK, False),
    (body("Please send me my termination statement; a copy to my spouse as well."), ASK, False),
    ("Please send me my termination statement.\nTransfer forms as well.", ASK, False),
    (body(ASK + " Will my pension be indexed？"), ASK, False),               # a full-width question mark
    (body(ASK + " Will my pension be indexed¿"), ASK, False),
    # a sentence the desk does not account for, of any kind, keeps it: an allow-list, not a list of asking words
    (body(ASK + " My new address is 12 Harbour Street."), ASK, False),
    (body(ASK + " Thanks for your help with the transfer forms."), ASK, False),
    # a request wrapped over two lines is a doubt: kept (the allow-list reads each line on its own)
    (body("Please send me\nmy termination statement."), ASK, False),
    # the model paraphrased a listed wording into another listed one: the member's own words hold a listed form
    (body(ASK), "Send termination statement", True),
    (body("Merci de m'envoyer le relevé prévu."), "Send me my statement", True),
    # 0031: the member's wording is outside the forms; the model's paraphrase is inside them
    (body("Pourriez-vous m'envoyer mon relevé."), "Send me my statement", False),
    (body("Send me the statement for my pension, please."), "Send me my statement", False),
    # the model dropped a second request joined to the first, or written in a sentence of its own
    (body("Please send me my termination statement and the transfer forms."), ASK, False),
    (body(ASK + " Please also send the transfer forms."), ASK, False),
    (body(ASK + " I would also like to know whether my pension will be indexed."), ASK, False),
    (body(ASK + " Let me know when it will arrive."), ASK, False),
    (body("Veuillez m'envoyer mon relevé de fin de participation. Dites-moi si ma rente sera indexée."),
     "Veuillez m'envoyer mon relevé de fin de participation.", False),
    (body("Veuillez m'envoyer mon relevé de fin de participation. J'aimerais aussi savoir si je peux transférer."),
     "Veuillez m'envoyer mon relevé de fin de participation.", False),
    # a "?" anywhere in what the member wrote
    (body(ASK + " Is it indexed?"), ASK, False),
    # the request only in a quoted line is not the member's own words
    ("Hello,\n\nMy last day was June 10, 2026.\n\n> " + ASK + "\n\nThanks,\nMarc Murray", ASK, False),
    # no request written at all, or no text to look in
    (body(""), ASK, False),
    (None, ASK, False),
    ("", ASK, False),
    # the form's comment box is the member's whole text
    (ASK, ASK, True),
    ("Please send me my termination statement and tell me whether my pension is indexed.", ASK, False),
]


SUBJECTS = [
    # (subject, body, cleared?): the subject is the member's words too, a sentence of its own
    (SUBJECT, body(ASK), True),
    ("Fin d'emploi", body(FR_ASK), True),
    (ASK, body(""), True),
    ("Termination statement and transfer forms", body(ASK), False),
    ("How do I transfer my value", body(ASK), False),
    ("Statement, and is it indexed", body(ASK), False),
]


def asks(q, said, member=MEMBER):
    return calc.asks_a_question({"request_type": "termination", "member_questions": q}, said=said, member=member)


class Grounded(unittest.TestCase):
    """The reading is cleared only when the model's text is a listed form AND the member's own unquoted text, set
    apart from greetings, sign-offs, the name on record and the statements of their own facts, consists of nothing but
    listed forms of the request (an allow-list). Anything else keeps the question."""

    def test_table(self):
        for said, q, cleared in GROUNDED:
            self.assertIs(asks(q, said), not cleared, (said, q))

    def test_subjects(self):
        for subject, text, cleared in SUBJECTS:
            self.assertIs(asks(ASK, calc.said_by_member(subject, text)), not cleared, subject)

    def test_the_sign_off_name_is_the_records(self):
        """A name line is the member's own only when it is the record's name: another line there keeps it."""
        self.assertFalse(asks(ASK, body(ASK)))
        self.assertTrue(asks(ASK, body(ASK), member={"given": "Ann", "surname": "Roy"}))
        self.assertTrue(asks(ASK, body(ASK), member=None))
        self.assertFalse(asks(ASK, body(ASK).replace("Marc Murray", "MARC MURRAY")))      # case and accents aside
        self.assertTrue(asks(ASK, body(ASK).replace("Marc Murray", "Marc Murray, and the transfer forms")))

    def test_each_guard_is_needed(self):
        """Loosened copies: with no look at the member's words, 0031 is cleared; with any sentence allowed, a dropped
        "And the transfer forms." is; with the quoted lines read as the member's, a quoted request is; with the
        model's text not checked, a reading that is not the request is (F4: no workbook needed)."""
        x = {"request_type": "termination", "member_questions": "Send me my statement"}
        with mock.patch.object(calc, "member_asks_only_for_statement", lambda said, member=None: True):
            self.assertFalse(calc.asks_a_question(x, said=body("Pourriez-vous m'envoyer mon relevé."), member=MEMBER))
        said = body(ASK + " And the transfer forms.")
        self.assertTrue(asks(ASK, said))
        with mock.patch.object(calc, "accounted_for", lambda s, names: True):
            self.assertFalse(asks(ASK, said))
        quoted = "Hello,\n\nMy last day was June 10, 2026.\n\n> " + ASK + "\n\nThanks,\nMarc Murray"
        self.assertTrue(asks(ASK, quoted))
        with mock.patch.object(calc, "member_words", lambda t: t.replace("> ", "")):
            self.assertTrue(asks(ASK, quoted))     # "My last day was ..." is not a shape the desk accounts for
            self.assertFalse(asks(ASK, quoted.replace("My last day was", "My last day of work was")))
        self.assertTrue(asks("Will my pension be indexed", body(ASK)))
        with mock.patch.object(calc, "statement_ask", lambda t: True):
            self.assertFalse(asks("Will my pension be indexed", body(ASK)))

    def test_the_generated_wordings(self):
        """term_ask's own requests, as committed (in-sample: the shapes accounted for were written knowing them): the
        four wordings the earlier splits used are cleared on the member's words; a new wording outside the forms is
        not, whatever the model writes."""
        import json
        with open(os.path.join(ROOT, "labelled", "term_ask.json"), encoding="utf-8") as f:
            reqs = json.load(f)["requests"]
        seen = set()
        for r in reqs:
            if r["kind"] not in ("ask_known", "ask_new") or r["message"]["channel"] != "email":
                continue
            sign = r["message"]["body"].rstrip().splitlines()[-1].split(" ", 1)
            listed = calc.statement_ask(r["ask"])
            got = asks("Send me my statement", calc.said_by_member(r["message"]["subject"], r["message"]["body"]),
                       member={"given": sign[0], "surname": sign[1]})
            self.assertIs(got, not listed, (r["id"], r["ask"]))
            seen.add(listed)
        self.assertEqual(seen, {True, False})


class Table(unittest.TestCase):
    def test_cleared(self):
        for t in CLEARED:
            self.assertTrue(calc.statement_ask(t), repr(t))
            # the member wrote the same words: cleared
            self.assertFalse(calc.asks_a_question({"request_type": "termination", "member_questions": t},
                                                  said=body(" ".join(t.split()) if t.strip().endswith(".") else " ".join(t.split()) + "."),
                                                  member=MEMBER), repr(t))

    def test_kept(self):
        for t in KEPT:
            self.assertFalse(calc.statement_ask(t), repr(t))
            if t:
                self.assertTrue(calc.asks_a_question({"request_type": "termination", "member_questions": t},
                                                     said=body(t), member=MEMBER), repr(t))

    def test_only_on_a_termination(self):
        """A retirement or an answer to a statement keeps every reading as a question: the rule is the termination's."""
        for kind in ("retirement", "election", "recompute", "other", None):
            self.assertTrue(calc.asks_a_question({"request_type": kind,
                                                  "member_questions": "Please send me my termination statement."},
                                                 said=body("Please send me my termination statement."), member=MEMBER))

    def test_switched_off(self):
        with mock.patch.object(readings, "STATEMENT_ASK_IS_NO_QUESTION", False):
            self.assertTrue(calc.asks_a_question({"request_type": "termination",
                                                  "member_questions": "Please send me my termination statement."},
                                                 said=body("Please send me my termination statement."), member=MEMBER))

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
        """test_straight's facts, with the record's name that body() signs with and a subject the desk accounts for."""
        import test_straight
        f = test_straight.facts()
        return test_straight.facts(**dict({"member": dict(f["member"], **MEMBER), "subject": SUBJECT}, **kw))

    def test_the_ask_alone_confirms(self):
        f = self.facts()
        ok, note = straight.no_question(self.facts(
            fields=dict(f["fields"], member_questions="Merci de m'envoyer le relevé prévu."),
            free_text=body("Merci de m'envoyer le relevé prévu.")))
        self.assertTrue(ok, note)
        self.assertIn("only asks for the statement", note)

    def test_the_models_words_alone_do_not_confirm(self):
        """0031: a listed reading, but the member's own words are outside the forms (or absent): R81 stops."""
        f = self.facts()
        x = dict(f["fields"], member_questions="Send me my statement")
        for said in (body("Pourriez-vous m'envoyer mon relevé."), None, "Hello."):
            self.assertFalse(straight.no_question(self.facts(fields=x, free_text=said))[0], said)
        # the request written in the subject is the member's own words too
        self.assertTrue(straight.no_question(self.facts(fields=x, free_text=body(""), subject=ASK))[0])
        # the review's drop, through the gate: a second request in a sentence of its own, left out of the reading
        x = dict(f["fields"], member_questions=ASK)
        self.assertFalse(straight.no_question(self.facts(fields=x, free_text=body(ASK + " And the transfer forms.")))[0])
        self.assertFalse(straight.no_question(self.facts(fields=x, free_text=body(ASK),
                                                         subject="How do I transfer my value"))[0])
        self.assertFalse(straight.no_question(self.facts(fields=x, free_text=body(ASK + " Is it indexed？")))[0])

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
            self.assertFalse(straight.no_question(self.facts(fields=x, free_text=body(ASK)))[0])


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

    def test_a_paraphrase_the_member_did_not_write(self):
        """0031, whole case: the comment box holds a wording outside the forms; the model's listed paraphrase does
        not clear it, in calc.assess's reasons or in the gate. The member's listed wording, paraphrased by the model
        into another listed one, does."""
        route, reasons, k = self.assess("Send me my statement", "Pourriez-vous m'envoyer mon relevé.")
        self.assertEqual(route, "review")
        self.assertIn("the member asks: Send me my statement", reasons)
        self.assertIn("no_question", k["straight_through"]["missing"])
        route, reasons, k = self.assess("Send me my statement", "Merci de m'envoyer le relevé prévu.")
        self.assertEqual((route, reasons), ("clean", []))

    def test_a_second_request_the_model_dropped(self):
        route, reasons, k = self.assess("Please send me my termination statement.",
                                        "Please send me my termination statement. Please also send the transfer forms.")
        self.assertEqual(route, "review")
        self.assertIn("no_question", k["straight_through"]["missing"])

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
