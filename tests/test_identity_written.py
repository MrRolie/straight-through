"""R91 (the project's reading, adopted 2026-12-03): on a request with free text, the surname and the member number the
model read must be written in the member's own lines (services/desk/readings.py, R91; calc.name_written,
calc.number_written).

Found on a filmed take: a signature "Oullet" (the record: Ouellet) was read "Ouillet", and the reviewer's line quoted
the model's spelling. The outcome was right (a person decided); the converse is the defect this pins: a model that
"corrects" a misspelt signature to the record's spelling makes plan 8.3's match pass, and the request goes out with no
person.

Each layer has a mutant (readings.IDENTITY_READ_WRITTEN off), so each test can fail:
- the matchers, by table: what counts as written (accents and case set aside, whole words, spaces in a number) and
  what does not (another spelling, part of a word, a quote, an email address, a figure the text does not hold);
- the route (calc.assess): the corrected typo never goes straight through, on a retirement and on a termination; a
  clean email and the form are unchanged;
- the drafts (drafts.resolve): the new line is known by no row, so a person decides; a typo read as written still
  drafts "approve" (R37).
R91b (readings.NEAR_SURNAME_STOPS, the project's reading, adopted 2026-12-03 after the review of R91): a word near the
record's surname in the member's own lines stops the case whatever the model read. The review's probes (a forwarded
letter to the record's spelling under a misspelt signature, a spouse of the same name, a surname that is a common word)
each reach a person with it and go out with no person without it; a clean email signed with the record's spelling stays
clean. The drafts read its line as the typo row (R37).

Every member, name and message here is FICTIONAL: the records are the generator's, the surname "Ouellet" is set on one
for the take's spelling. The route and draft tests run the s. 8503 and s. 72 checks, which need the CIA workbook
(CPM_WORKBOOK): without it they are SKIPPED, which unittest reports as not run, never as passed."""
import os
import sys
import unittest
from datetime import date
from unittest import mock

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import test_straight as ts  # noqa: E402  (its environment, record() as the robot reads it, the workbook flag)

import calc  # noqa: E402
import drafts  # noqa: E402
import readings  # noqa: E402

if not os.path.exists(drafts.PLAN_TEXT):
    drafts.PLAN_TEXT = os.path.join(ts.ROOT, "plan", "plan-text.md")
    drafts._SECTIONS.clear()

SURNAME_LINE = "the surname read ({}) is not written in the request as such"
NEAR_LINE = "a name close to the surname on record is written in the request ({}): a person confirms (plan 8.3)"
NUMBER_LINE = "the member number read ({}) is not written in the request as such"

# (text, the surname read): written
NAME_WRITTEN = [
    ("Regards,\nKevin Ouellet", "Ouellet"),
    ("Regards,\nKevin Ouellet", "OUELLET"),                  # case set aside
    ("Regards,\nKEVIN OUELLET", "Ouellet"),
    ("Regards,\nKevin Ouéllet", "Ouellet"),                  # accents set aside both ways (name_key)
    ("Regards,\nKevin Ouellet", "Ouéllet"),
    ("Merci,\nÉmilie Bélanger", "Belanger"),
    ("Thanks, Kevin Ouellet.", "Ouellet"),                   # punctuation next to it
    ("Thanks,\nAnne Gagné-Roy", "Gagné-Roy"),
    ("Thanks,\nAnne Gagné-Roy", "Gagné Roy"),                # a hyphen is a space (name_key)
    ("Thanks,\nAnne D'Amours", "D'Amours"),
    ("Thanks,\nAnne D’Amours", "D'Amours"),                  # a curly apostrophe in the text splits the word too
    ("Subject: Retirement - Ouellet\n\nPlease start my pension.", "Ouellet"),   # the subject is the member's
    ("Regards,\nKevin Ouellet<kevin@elsewhere.example.test>", "Ouellet"),   # an address glued to the name
    ("Regards,\nOuellet,kevin@elsewhere.example.test", "Ouellet"),
]

# (text, the surname read): not written
NAME_NOT_WRITTEN = [
    ("Regards,\nKevin Oullet", "Ouillet"),                   # the filmed take
    ("Regards,\nKevin Ouelet", "Ouellet"),                   # a misspelt signature "corrected" to the record
    ("Regards,\nKevin Oullet", "Ouellet"),
    ("Regards,\nKevin", "Ouellet"),                          # no surname at all
    ("Regards,\nAnne Royal", "Roy"),                         # part of a word
    ("Regards,\nAnne Leroy", "Roy"),
    ("Thanks,\nAnne Gagné", "Gagné-Roy"),                    # one word of two
    ("Thanks,\nAnne Roy Gagné", "Gagné-Roy"),                # both words, not as a run
    ("Hello.\n> From: Kevin Ouellet\n> Regards", "Ouellet"),  # only in a quoted line
    ("Regards,\nKevin Ouelet\nkevin.ouellet@elsewhere.example.test", "Ouellet"),   # only inside an address
    ("Regards,\nKevin Ouellet", "Ouellet 2"),                # more than the text holds
]

# (text, the number read): written
NUMBER_WRITTEN = [
    ("Member number: VB100270.", "VB100270"),
    ("Member number: vb100270.", "VB100270"),                # case set aside
    ("Member number: VB 100270.", "VB100270"),               # a space within it
    ("Member number: VB100270.", "VB 100270"),
    ("No de participant : VB100270.", "vb100270"),
    ("(VB100270)", "VB100270"),
]

# (text, the number read): not written
NUMBER_NOT_WRITTEN = [
    ("Member number: VB100271.", "VB100270"),                # a figure the text does not hold
    ("Member number: VB100270.", "VB10027"),                 # part of a longer number
    ("Member number: VB1002701.", "VB100270"),
    ("Member number: XVB100270.", "VB100270"),
    ("Member number: VB-100270.", "VB100270"),               # another character in it
    ("Member number: VB\n100270.", "VB100270"),              # a line break in it
    ("Hello.\n> Member number: VB100270.", "VB100270"),      # only in a quoted line
    ("Write to vb100270@elsewhere.example.test.", "VB100270"),  # only inside an address
    ("Member number: 100270.", "VB100270"),                  # the prefix supplied by the model
]


class Matchers(unittest.TestCase):
    """The tables through calc.member_words, as assess reads them."""

    def test_names_written(self):
        for text, read in NAME_WRITTEN:
            self.assertTrue(calc.name_written(calc.member_words(text), read), (text, read))

    def test_names_not_written(self):
        for text, read in NAME_NOT_WRITTEN:
            self.assertFalse(calc.name_written(calc.member_words(text), read), (text, read))

    def test_numbers_written(self):
        for text, read in NUMBER_WRITTEN:
            self.assertTrue(calc.number_written(calc.member_words(text), read), (text, read))

    def test_numbers_not_written(self):
        for text, read in NUMBER_NOT_WRITTEN:
            self.assertFalse(calc.number_written(calc.member_words(text), read), (text, read))

    def test_nothing_read_or_no_text_is_never_written(self):
        for f in (calc.name_written, calc.number_written):
            self.assertFalse(f("Kevin Ouellet VB100270", ""))
            self.assertFalse(f("Kevin Ouellet VB100270", None))
            self.assertFalse(f("", "Ouellet"))
            self.assertFalse(f(None, "VB100270"))


class DateCheckHarness(unittest.TestCase):
    """harness/date_check.py re-routes a run with the date lines taken out: R91's lines use the same words and must
    stay among the case's other reasons, or a case held by R91 would be re-routed clean."""

    def test_only_the_three_dates_are_date_lines(self):
        sys.path.insert(0, os.path.join(ts.ROOT, "harness"))
        import date_check
        for what in ("retirement date", "last day of employment", "date of birth"):
            self.assertTrue(date_check.date_line(f"the {what} read (2027-03-01) is not written in the request as such"))
        self.assertFalse(date_check.date_line(SURNAME_LINE.format("Ouellet")))
        self.assertFalse(date_check.date_line(NUMBER_LINE.format("VB100270")))


RECEIVED = date(2026, 11, 25)
TAKE ="VB100270"                     # the generator's member (FICTIONAL), its register read in full and empty below


def retiree(surname="Ouellet"):
    return dict(ts.record(TAKE), surname=surname, records=[])


def retirement(m, **kw):
    x = {"request_type": "retirement", "member_no": m["member_no"], "surname": m["surname"], "date_of_birth": m["dob"],
         "requested_retirement_date": "2027-03-01", "has_spouse": "yes" if m.get("spouse") else "no",
         "spouse_date_of_birth": (m.get("spouse") or {}).get("dob"), "member_questions": None, "notes": None,
         "language": "en"}
    x.update(kw)
    return x


def retirement_email(m, signed=None, number=None):
    return (f"Hello,\nI would like to retire on 2027-03-01. Member number: {number or m['member_no']}. "
            f"Date of birth: {m['dob']}.\nRegards,\n{m['given']} {signed or m['surname']}")


def assess_email(m, x, text):
    route, reasons, k = calc.assess(x, m, RECEIVED, "email", m["email"], text, (), text)
    return {"id": 9, "ref": "ST-0000000000000R91", "source": "email", "sender": m["email"], "subject": None,
            "text": text, "extracted": x, "member": m, "route": route, "reasons": reasons, "calc": k}


@unittest.skipUnless(ts.WORKBOOK, "the CIA workbook is absent (CPM_WORKBOOK): calc.assess cannot run the s. 72 check")
class Retirement(unittest.TestCase):

    def test_a_clean_email_is_unchanged(self):
        m = retiree()
        c = assess_email(m, retirement(m), retirement_email(m))
        self.assertEqual((c["route"], c["reasons"]), ("clean", []))

    def test_the_corrected_typo_never_goes_straight_through(self):
        """Signed "Ouelet", read as the record's "Ouellet": the match with the record passes, the line does not."""
        m = retiree()
        c = assess_email(m, retirement(m), retirement_email(m, signed="Ouelet"))
        self.assertEqual(c["route"], "review")
        self.assertEqual(c["reasons"], [SURNAME_LINE.format("Ouellet"), NEAR_LINE.format("'Ouelet'")])
        r = drafts.resolve(c)
        self.assertEqual(r["kind"], "person")
        self.assertEqual(r["unknown"], [SURNAME_LINE.format("Ouellet")])

    def test_mutant_without_the_reading_the_corrected_typo_goes_out_with_no_person(self):
        """R91 off: R91b alone holds it (the typo row); both off: out with no person."""
        m = retiree()
        with mock.patch.object(readings, "IDENTITY_READ_WRITTEN", False):
            c = assess_email(m, retirement(m), retirement_email(m, signed="Ouelet"))
            self.assertEqual((c["route"], c["reasons"]), ("review", [NEAR_LINE.format("'Ouelet'")]))
            with mock.patch.object(readings, "NEAR_SURNAME_STOPS", False):
                c = assess_email(m, retirement(m), retirement_email(m, signed="Ouelet"))
        self.assertEqual((c["route"], c["reasons"]), ("clean", []))

    def test_the_filmed_take_quotes_both_and_drafts_nothing(self):
        """Signed "Oullet", read "Ouillet": the R91 line and the record's mismatch; the drafts know no row for the
        first, so a person decides (never the typo row's "approve")."""
        m = retiree()
        c = assess_email(m, retirement(m, surname="Ouillet"), retirement_email(m, signed="Oullet"))
        self.assertEqual(c["route"], "review")
        self.assertEqual(c["reasons"], [SURNAME_LINE.format("Ouillet"),
                                        "surname 'Ouillet' does not match the record (plan 8.3)",
                                        NEAR_LINE.format("'Oullet'")])
        r = drafts.resolve(c)
        self.assertEqual(r["kind"], "person")
        self.assertIn(SURNAME_LINE.format("Ouillet"), r["unknown"])

    def test_a_typo_read_as_written_keeps_its_row(self):
        """Signed "Oullet", read "Oullet": written, so no R91 line; the record's mismatch and R91b's line are both the
        typo row, which approves (R37)."""
        m = retiree()
        c = assess_email(m, retirement(m, surname="Oullet"), retirement_email(m, signed="Oullet"))
        self.assertEqual(c["reasons"], ["surname 'Oullet' does not match the record (plan 8.3)",
                                        NEAR_LINE.format("'Oullet'")])
        r = drafts.resolve(c)
        self.assertEqual((r["kind"], list(r["faults"])), ("approve", ["surname_typo"]))

    def test_a_surname_the_text_does_not_hold_goes_to_a_person(self):
        m = retiree()
        text = retirement_email(m).replace(f"\n{m['given']} {m['surname']}", f"\n{m['given']}")
        c = assess_email(m, retirement(m), text)
        self.assertEqual((c["route"], c["reasons"]), ("review", [SURNAME_LINE.format("Ouellet")]))
        self.assertEqual(drafts.resolve(c)["kind"], "person")

    def test_a_surname_only_in_a_quoted_line_goes_to_a_person(self):
        """The record's surname in a ">" line (a quote of the plan's letter), the member signing with the first name
        only: not the member's own words (calc.member_words)."""
        m = retiree()
        text = (retirement_email(m).replace(f"\n{m['given']} {m['surname']}", f"\n{m['given']}")
                + f"\n\n> Dear {m['given']} {m['surname']},\n> your statement is attached.")
        c = assess_email(m, retirement(m), text)
        self.assertEqual((c["route"], c["reasons"]), ("review", [SURNAME_LINE.format("Ouellet")]))

    def test_accents_and_case_are_set_aside(self):
        """Signed "OUÉLLET", read "Ouellet": written (name_key), and the record matches (norm): clean."""
        m = retiree()
        c = assess_email(m, retirement(m), retirement_email(m, signed="OUÉLLET"))
        self.assertEqual((c["route"], c["reasons"]), ("clean", []))

    def test_a_member_number_with_a_figure_the_text_does_not_hold_goes_to_a_person(self):
        """Written VB100271 (a member who mistyped), read as the record's VB100270: the record is found by the model's
        number, so every other check passes; the line stops it."""
        m = retiree()
        c = assess_email(m, retirement(m), retirement_email(m, number="VB100271"))
        self.assertEqual((c["route"], c["reasons"]), ("review", [NUMBER_LINE.format("VB100270")]))
        self.assertEqual(drafts.resolve(c)["kind"], "person")
        with mock.patch.object(readings, "IDENTITY_READ_WRITTEN", False):
            c = assess_email(m, retirement(m), retirement_email(m, number="VB100271"))
        self.assertEqual(c["route"], "clean")

    def test_the_form_is_unchanged(self):
        """The form's fields are typed by the member: no text, no R91 line, whatever the surname field holds."""
        m = retiree()
        route, reasons, _ = calc.assess(retirement(m), m, RECEIVED, "form", m["email"], None, (), None)
        self.assertEqual((route, reasons), ("clean", []))
        route, reasons, _ = calc.assess(retirement(m, surname="Ouelet"), m, RECEIVED, "form", m["email"], None, (),
                                        "comment box text")
        self.assertEqual(reasons, ["surname 'Ouelet' does not match the record (plan 8.3)"])


@unittest.skipUnless(ts.WORKBOOK, "the CIA workbook is absent: whole cases not run")
class Termination(unittest.TestCase):
    """A termination by email goes straight through only when the gate holds (plan 9.12 as amended): the R91 line is a
    desk reason, so the gate's R83 check holds it."""

    def assess(self, m, x, text):
        return calc.assess(x, m, ts.RECEIVED, "email", m["email"], text, (), text,
                           receipt={"basis": "mailbox", "clock_settable": False}, history=[], subject="Termination")

    def email(self, m, signed):
        return (f"Hello. My last day of employment was {m['employment_last_day']}. Member number {m['member_no']}, "
                f"born {m['dob']}.\nRegards,\n{m['given']} {signed}")

    def test_a_clean_email_goes_straight_through(self):
        m = ts.record("VB100303")
        route, reasons, k = self.assess(m, ts.fields(m), self.email(m, m["surname"]))
        self.assertEqual((route, reasons), ("clean", []))
        self.assertTrue(k["straight_through"]["clean"])

    def test_the_corrected_typo_never_goes_straight_through(self):
        m = ts.record("VB100303")
        signed = m["surname"][:-1]                                  # its last letter dropped
        route, reasons, k = self.assess(m, ts.fields(m), self.email(m, signed))
        self.assertEqual(route, "review")
        self.assertEqual(reasons, [SURNAME_LINE.format(m["surname"]), NEAR_LINE.format(f"'{signed}'")])
        self.assertFalse(k["straight_through"]["clean"])
        self.assertEqual(k["straight_through"]["missing"], ["no_reason"])
        with mock.patch.object(readings, "IDENTITY_READ_WRITTEN", False), \
                mock.patch.object(readings, "NEAR_SURNAME_STOPS", False):    # the mutant: out with no person
            route, reasons, k = self.assess(m, ts.fields(m), self.email(m, signed))
        self.assertEqual((route, reasons), ("clean", []))
        self.assertTrue(k["straight_through"]["clean"])


# (text, the record's surname, the near words R91b finds), through calc.member_words as assess reads them
NEAR = [
    ("Regards,\nKevin Ouelet", "Ouellet", ["Ouelet"]),
    ("Regards,\nKevin Ouellet", "Ouellet", []),                        # the record's spelling is not near, it is it
    ("Regards,\nKEVIN OUÉLLET", "Ouellet", []),                        # equal through name_key
    ("Regards,\nKevin Oeulelt", "Ouellet", ["Oeulelt"]),               # two swaps: 2 letters (osa)
    ("Regards,\nKevin Ouel", "Ouellet", []),                           # 3 letters off: not near
    ("Regards,\nAnne Morni", "Morin", ["Morni"]),                      # 1 letter off a 5-letter surname
    ("Regards,\nAnne Mroni", "Morin", []),                             # 2 letters off it: a known limit
    ("Date of birth: 1964-03-01.\nJean Côté", "Côté", []),            # "date" is 2 letters from "cote"
    ("Regards,\nAnne Royy", "Roy", ["Royy"]),                         # a 3-letter surname, a 4-letter misspelling
    ("De mon côté tout est prêt.\nJean Cotté", "Côté", ["Cotté"]),
    ("Je suis marié(e) à Robert Bélanger.\nJosée Bléanger", "Bélanger", ["Bléanger"]),
    ("Thanks,\nAnne Gagné-Roi", "Gagné-Roy", ["Gagné-Roi"]),           # a compound, whole
    ("Thanks,\nAnne Gagné-Roi-Lee", "Gagné-Roy-Lee", ["Gagné-Roi-Lee"]),   # three parts: only the whole is near
    ("Thanks,\nAnne Roi", "Roy", []),                                  # under 4 letters: never near
    ("Hello.\n> Regards,\n> Kevin Ouelet", "Ouellet", []),             # only in a quoted line
    ("Write to ouelet@elsewhere.example.test.", "Ouellet", []),        # only inside an address
    # R2-2: a compound or two joined pieces, one part of which IS the record's spelling, writes the surname
    ("Regards,\nKevin Ouellet's wife", "Ouellet", []),                 # a possessive
    ("Le dossier d'Ouellet est complet.", "Ouellet", []),             # an elision
    ("Regards,\nM. Ouellet", "Ouellet", []),                          # an initial before it
    # ordinary words near a short surname, held for nothing (README, Limits)
    ("Note: my address is unchanged.\nJean Côté", "Côté", ["Note"]),
    ("Postal code H2X 1Y4.\nJean Côté", "Côté", ["code"]),
    ("I live in Troy.\nAnne Roy", "Roy", ["Troy"]),
    ("Quelles sont les étapes?\nKevin Ouellet", "Ouellet", ["Quelles"]),
    # known limits (README, Limits): a figure leaves 3 letters; a name broken into three pieces
    ("Regards,\nJean C0té", "Côté", []),
    ("My spouse is Isabelle Ouellet.\nRegards,\nKevin Ou el let", "Ouellet", []),
    ("Regards,\nKevin Ouell1et", "Ouellet", []),                      # a figure added: dropped, the record's spelling
    ("Regards,\nKevin Ouelet-Ouellet", "Ouellet", []),                # glued to the surname: the compound is skipped
    # L2: a gap of three characters still joins; a misspelt part of a compound with another surname is near
    ("Regards,\nKevin Ouel - let", "Ouellet", ["Ouel - let"]),
    ("Regards,\nAnne Ouelet-Tremblay", "Ouellet", ["Ouelet"]),
    # known over-holds: ordinary French words near longer surnames (README, Limits)
    ("Je prends la voie rapide.\nAnne Lavoie", "Lavoie", ["voie", "la voie"]),
    ("Le blanc du formulaire.\nAlain Leblanc", "Leblanc", ["blanc", "Le blanc"]),
    ("On gagne du temps.\nMarc Gagnon", "Gagnon", ["gagne"]),
    ("Un fort désir.\nLuc Fortin", "Fortin", ["fort"]),
    ("Je ne sais pas ou elle viendra.\nKevin Ouellet", "Ouellet", ["ou elle"]),
]

# R2-1: a signature broken by a space, a mark, a figure or a zero-width space, the record's spelling written elsewhere
# (the spouse). Each is found by joining two neighbouring pieces, or by a figure inside a word (dropped).
BROKEN = [
    ("My spouse is Isabelle Ouellet.\nRegards,\nKevin Ouel let", "Ouellet", "Ouel let"),
    ("My spouse is Isabelle Ouellet.\nRegards,\nKevin Ouel1et", "Ouellet", "Ouel1et"),
    ("My spouse is Isabelle Ouellet.\nRegards,\nKevin Ouel.let", "Ouellet", "Ouel.let"),
    ("My spouse is Isabelle Ouellet.\nRegards,\nKevin Ouel\u200blet", "Ouellet", "Ouel\u200blet"),
    ("My spouse is Paul Gagné-Roy.\nThanks,\nAnne Gagné Roi", "Gagné-Roy", "Gagné Roi"),
]


class NearMatcher(unittest.TestCase):

    def test_the_table(self):
        for text, record, want in NEAR:
            self.assertEqual(calc.near_surnames(calc.member_words(text), record), want, (text, record))

    def test_a_broken_signature_is_seen_whole(self):
        for text, record, found in BROKEN:
            with self.subTest(found=found):
                self.assertIn(found, calc.near_surnames(calc.member_words(text), record))

    def test_figures_are_dropped_inside_a_word(self):
        """The choice pinned: a figure inside a word is dropped, not read as its look-alike letter ("Ouel1et" is
        "ouelet", 1 letter from Ouellet; read as "Ouellet" it would equal the record and pass)."""
        self.assertEqual(calc.near_key("Ouel1et"), "ouelet")
        self.assertEqual(calc.near_key("0uellet"), "uellet")

    def test_nothing_on_record_or_no_text_finds_nothing(self):
        self.assertEqual(calc.near_surnames("Kevin Ouelet", ""), [])
        self.assertEqual(calc.near_surnames("", "Ouellet"), [])


@unittest.skipUnless(ts.WORKBOOK, "the CIA workbook is absent (CPM_WORKBOOK): calc.assess cannot run the s. 72 check")
class NearMissProbes(unittest.TestCase):
    """The review's probes, the model's reading set by hand to the record's spelling as a correcting model would give
    it (no model was seen doing so). Each reaches a person with R91b, and goes out with no person without it (R91
    finds the record's spelling elsewhere in the member's lines)."""

    def both_ways(self, m, x, text, near):
        c = assess_email(m, x, text)
        self.assertEqual((c["route"], c["reasons"]), ("review", [NEAR_LINE.format(near)]))
        r = drafts.resolve(c)
        self.assertEqual((r["kind"], list(r["faults"])), ("approve", ["surname_typo"]))   # R37, the reviewer's act
        with mock.patch.object(readings, "NEAR_SURNAME_STOPS", False):
            c = assess_email(m, x, text)
        self.assertEqual((c["route"], c["reasons"]), ("clean", []))

    def test_a_spouse_of_the_same_name(self):
        """Probe A: signed "Ouelet", the spouse "Isabelle Ouellet" named in the body."""
        m = retiree()
        text = retirement_email(m, signed="Ouelet").replace("Regards,", "My spouse is Isabelle Ouellet.\nRegards,")
        self.both_ways(m, retirement(m), text, "'Ouelet'")

    def test_a_surname_that_is_a_common_word(self):
        """Probe G: the record Côté, signed "Cotté", the body "de mon côté tout est prêt"."""
        m = retiree("Côté")
        text = (f"Bonjour,\nJe souhaite prendre ma retraite le 2027-03-01. No de participant : {m['member_no']}. "
                f"Naissance : {m['dob']}.\nDe mon côté tout est prêt.\nMerci,\n{m['given']} Cotté")
        self.both_ways(m, retirement(m), text, "'Cotté'")

    def test_a_spouse_of_the_same_name_under_a_swapped_signature(self):
        """heldout 0031's shape: signed "Bléanger", "marié(e) à Robert Bélanger" in the body."""
        m = retiree("Bélanger")
        text = retirement_email(m, signed="Bléanger").replace("Regards,",
                                                               "Je suis marié(e) à Robert Bélanger.\nRegards,")
        self.both_ways(m, retirement(m), text, "'Bléanger'")

    def test_a_forwarded_letter_on_a_termination(self):
        """Probe C: a termination signed with the record's surname less its last letter, HR's letter to the record's
        spelling forwarded below it. With R91b the gate holds; without it the gate passed (plan 9.12)."""
        m = ts.record("VB100303")
        signed = m["surname"][:-1]
        text = (f"Hello. My last day of employment was {m['employment_last_day']}. Member number {m['member_no']}, "
                f"born {m['dob']}.\nRegards,\n{m['given']} {signed}\n\n---------- Forwarded message ---------\n"
                f"Dear {m['given']} {m['surname']},\nThis confirms the end of your employment.")
        t = Termination()
        route, reasons, k = t.assess(m, ts.fields(m), text)
        self.assertEqual((route, reasons), ("review", [NEAR_LINE.format(f"'{signed}'")]))
        self.assertFalse(k["straight_through"]["clean"])
        with mock.patch.object(readings, "NEAR_SURNAME_STOPS", False):
            route, reasons, k = t.assess(m, ts.fields(m), text)
        self.assertEqual((route, reasons), ("clean", []))
        self.assertTrue(k["straight_through"]["clean"])

    def test_a_clean_email_signed_with_the_records_spelling_stays_clean(self):
        for surname in ("Ouellet", "Bélanger", "Gagné-Roy"):
            m = retiree(surname)
            c = assess_email(m, retirement(m), retirement_email(m))
            self.assertEqual((c["route"], c["reasons"]), ("clean", []), surname)

    def test_a_signature_broken_by_a_stray_space_reaches_a_person(self):
        """Probe N: signed "Ouel let", the spouse "Isabelle Ouellet" in the body, read as the record's spelling."""
        m = retiree()
        text = (retirement_email(m, signed="Ouel let")
                .replace("Regards,", "My spouse is Isabelle Ouellet.\nRegards,"))
        self.both_ways(m, retirement(m), text, "'Ouel let'")

    def test_a_near_spelling_only_in_a_quoted_line_is_not_the_members(self):
        """A signature with the record's spelling, a misspelling only in a ">" line someone else wrote: clean."""
        m = retiree()
        c = assess_email(m, retirement(m), retirement_email(m) + "\n\n> Hello Kevin Ouelet,\n> thank you.")
        self.assertEqual((c["route"], c["reasons"]), ("clean", []))

    def test_the_measured_over_hold_on_a_short_surname(self):
        """A clean English email from a member named Côté writes "Date of birth": "date" is 2 letters from "cote".
        Within 2 letters for every surname it is held for that word; within 1 letter for a surname of 5 letters or
        fewer it is clean (readings.NEAR_SURNAME_SHORT_LETTERS; harness/identity_check.py measures both)."""
        self.assertEqual(readings.NEAR_SURNAME_SHORT_LETTERS, 5)                      # the chosen threshold
        m = retiree("Côté")
        c = assess_email(m, retirement(m), retirement_email(m))
        self.assertEqual((c["route"], c["reasons"]), ("clean", []))
        c = assess_email(m, retirement(m), retirement_email(m, signed="Cotté"))          # 1 letter: still held
        self.assertEqual((c["route"], c["reasons"]),
                         ("review", [SURNAME_LINE.format("Côté"), NEAR_LINE.format("'Cotté'")]))
        with mock.patch.object(readings, "NEAR_SURNAME_SHORT_LETTERS", 0):              # 2 letters for every surname
            c = assess_email(m, retirement(m), retirement_email(m))
        self.assertEqual((c["route"], c["reasons"]), ("review", [NEAR_LINE.format("'Date'")]))

    def test_known_limit_a_two_letter_typo_of_a_short_surname(self):
        """KNOWN LIMIT (the chosen threshold): Morin signed "Mroni" (2 letters off a 5-letter surname), the record's
        spelling written for the spouse, the model reading "Morin": R91 finds "Morin", R91b allows 1 letter, and the
        request goes out with no person. Within 2 letters for every surname it is held. A change that closes this gap
        fails here on purpose: update the README's Limits with it."""
        m = retiree("Morin")
        text = retirement_email(m, signed="Mroni").replace("Regards,", "My spouse is Paul Morin.\nRegards,")
        c = assess_email(m, retirement(m), text)
        self.assertEqual((c["route"], c["reasons"]), ("clean", []))
        with mock.patch.object(readings, "NEAR_SURNAME_SHORT_LETTERS", 0):
            c = assess_email(m, retirement(m), text)
        self.assertEqual((c["route"], c["reasons"]), ("review", [NEAR_LINE.format("'Mroni'")]))


if __name__ == "__main__":
    unittest.main()
