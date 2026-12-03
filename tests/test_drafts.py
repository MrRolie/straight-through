"""The reviewer's drafts (version 2.7, services/desk/drafts.py): the resolution by code from the desk's own reasons,
the letter by template and its checks, and the check on the model's answer to a member's question.

The reasons come from calc.assess on invented requests where the desk can produce them here, else are written as the
desk writes them (termination.py, second.py). The readings are the project's: R37 to R47, R49, R52, chosen by the
author from its proposals on 2026-12-02, and R-D1 to R-D4. Each check is also shown to fail: a row it must refuse, and
a loosened copy of it that lets the row through.

Needs the CIA workbook for the retirement cases (calc.assess runs the s. 72 check): without it they are SKIPPED."""
import copy
import json
import os
import re
import subprocess
import sys
import tempfile
import unittest
from datetime import date
from unittest import mock

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
os.environ.setdefault("FIGURES", os.path.join(ROOT, "rules", "figures.json"))
os.environ.setdefault("RULES", os.path.join(ROOT, "rules"))
os.environ.setdefault("PLAN_DATA", os.path.join(ROOT, "plan", "plan-data.json"))
os.environ.setdefault("PLAN_TEXT", os.path.join(ROOT, "plan", "plan-text.md"))
os.environ.setdefault("CPM_WORKBOOK", os.path.join(ROOT, "data", "runtime", "sources", "cia", "cpm2014-tables1.xlsx"))
sys.path.insert(0, os.path.join(ROOT, "services", "desk"))
sys.path.insert(0, os.path.join(ROOT, "labelled"))
import calc  # noqa: E402
import drafts  # noqa: E402
import readings  # noqa: E402

# another test module may have imported the desk (and drafts) first, with the container's plan path: read the tree's
if not os.path.exists(drafts.PLAN_TEXT):
    drafts.PLAN_TEXT = os.path.join(ROOT, "plan", "plan-text.md")
    drafts._SECTIONS.clear()

WORKBOOK = os.path.exists(os.environ["CPM_WORKBOOK"])
RECEIVED = date(2026, 11, 25)


def members():
    with tempfile.TemporaryDirectory() as d:
        out = os.path.join(d, "m.json")
        subprocess.run([sys.executable, "-I", os.path.join(ROOT, "members", "generate.py"), "--out", out], check=True)
        data = json.load(open(out, encoding="utf-8"))
    # each record as the robot reads it: with its register (F11) read in full ([] for none), as the old system holds it
    reg = data["benefit_records"]["members"]
    return {m["member_no"]: dict(m, records=list(reg.get(m["member_no"], []))) for m in data["members"]}


MEMBERS = members()
ALAIN = MEMBERS["VB100034"]            # Alain Leblanc, born 1964-09-18, no spouse (docs/running.md)


def fields(**kw):
    x = {"request_type": "retirement", "member_no": "VB100034", "given_name": "Alain", "surname": "Leblanc",
         "date_of_birth": "1964-09-18", "requested_retirement_date": "2027-01-01", "termination_date": None,
         "has_spouse": "no", "spouse_name": None, "spouse_date_of_birth": None, "language": "fr",
         "member_questions": None, "notes": None}
    x.update(kw)
    return x


def case(x, member=ALAIN, sender=None, text=None, **extra):
    """A case as the desk holds it after the rule check, from calc.assess on these facts."""
    text = text or ("Bonjour,\n\nJe souhaite prendre ma retraite le 1er janvier 2027. No de participant : VB100034. "
                    "Date de naissance : 18 septembre 1964. Je n'ai pas de conjoint.\n\nMerci,\nAlain Leblanc")
    sender = sender or member["email"]
    route, reasons, k = calc.assess(x, member, RECEIVED, "email", sender, text, (), text)
    return dict({"id": 7, "ref": "ST-0123456789ABCDEF", "source": "email", "sender": sender, "subject": "Retraite",
                 "text": text, "extracted": x, "member": member, "route": route, "reasons": reasons, "calc": k}, **extra)


TYPO_SIGNED = ("Bonjour,\n\nJe souhaite prendre ma retraite le 1er janvier 2027. No de participant : VB100034. "
               "Date de naissance : 18 septembre 1964. Je n'ai pas de conjoint.\n\nMerci,\nAlain Lebalnc")


def synthetic(reasons, x=None, member=ALAIN, k=None, text="Hello.", missing=None):
    k = dict(k or {"monthly": 1000.0})
    if missing is not None:
        k["straight_through"] = {"missing": missing}
    return {"id": 8, "ref": "ST-00000000000000AA", "source": "email", "sender": member["email"], "subject": "x",
            "text": text, "extracted": x or fields(), "member": member, "route": "review", "reasons": reasons, "calc": k}


@unittest.skipUnless(WORKBOOK, "the CIA workbook is absent (CPM_WORKBOOK): calc.assess cannot run the s. 72 check")
class FromTheDesksReasons(unittest.TestCase):
    """Resolutions from reasons calc.assess wrote for invented requests (R37 to R47, R52)."""

    def test_clean_is_clean(self):
        self.assertEqual(case(fields())["route"], "clean")

    def test_surname_typo_approves(self):
        # the member signed with the typo the model read (R91: a reading not written in the text is for a person)
        r = drafts.resolve(case(fields(surname="Lebalnc"), text=TYPO_SIGNED))
        self.assertEqual((r["kind"], list(r["faults"])), ("approve", ["surname_typo"]))

    def test_another_surname_is_for_a_person(self):
        r = drafts.resolve(case(fields(surname="Bergeron")))
        self.assertEqual(r["kind"], "person")
        self.assertIn("more than a typo", " ".join(r["unknown"]))

    def test_typo_with_a_wrong_birth_date_asks_the_birth_date(self):
        r = drafts.resolve(case(fields(surname="Lebalnc", date_of_birth="1965-09-18"),
                                text="Je souhaite prendre ma retraite le 1er janvier 2027. No de participant : VB100034. "
                                     "Date de naissance : 18 septembre 1965. Je n'ai pas de conjoint.\n\nAlain Lebalnc"))
        self.assertEqual((r["kind"], r["asks"]), ("ask", ["date_of_birth"]))

    def test_r52_wrong_person_first(self):
        c = case(fields(), sender="someone@elsewhere.example.test")
        self.assertEqual(drafts.resolve(c)["kind"], "confirm")
        c["reasons"].append("under 55 at the retirement date: no early pension (plan 5.1; Act s. 71)")
        self.assertEqual(drafts.resolve(c)["kind"], "confirm")

    def test_under_55_declines_by_letter(self):
        x = fields(requested_retirement_date="2019-10-01")       # Alain is 55 on 2019-09-18: under 55 on 2019-09-01
        c = case(x)
        r = drafts.resolve(c)
        self.assertEqual(r["kind"], "person")                      # also "not after the request date": not in the table
        r = drafts.resolve(synthetic(["under 55 at the retirement date: no early pension (plan 5.1; Act s. 71)"]))
        self.assertEqual((r["kind"], r["letter"]), ("decline", True))

    def test_postponed_refers_to_a_specialist(self):
        r = drafts.resolve(synthetic(["starts after the normal retirement date 2029-10-01: postponed pension (plan 7.1)"]))
        self.assertEqual((r["kind"], r["queue"], r["letter"]), ("refer", "specialist", False))

    def test_asks_go_in_one_letter(self):
        r = drafts.resolve(case(fields(requested_retirement_date="2027-01-15", has_spouse="unknown"),
                                text="Je souhaite prendre ma retraite le 15 janvier 2027. No de participant : VB100034. "
                                     "Date de naissance : 18 septembre 1964.\n\nAlain Leblanc"))
        self.assertEqual((r["kind"], r["asks"]), ("ask", ["spouse", "start_first"]))

    def test_a_question_only_approves(self):
        r = drafts.resolve(case(fields(member_questions="Will my pension be indexed?")))
        self.assertEqual((r["kind"], r["question"]), ("approve", True))


class Table(unittest.TestCase):
    """The table on reasons written as the desk writes them."""

    def test_r49_employer_first(self):
        r = drafts.resolve(synthetic([
            "the stated last day 2026-08-14 differs from the plan's record (2026-08-04)",
            "the last day 2026-08-14 is on or after the normal retirement date 2025-11-01: a postponed pension (plan "
            "7.1), for which the desk drafts no statement"], x=fields(request_type="termination"),
            k={"kind": "termination"}, missing=["last_day", "no_reason"]))
        self.assertEqual((r["kind"], r["queue"]), ("refer", "employer"))

    def test_r49_turned_around_is_seen(self):
        with mock.patch.object(readings, "REFER_ORDER", ("specialist", "employer", "records")):
            r = drafts.resolve(synthetic([
                "the stated last day 2026-08-14 differs from the plan's record (2026-08-04)",
                "the last day 2026-08-14 is on or after the normal retirement date 2025-11-01: a postponed pension"],
                x=fields(request_type="termination"), k={"kind": "termination"}))
        self.assertEqual(r["queue"], "specialist")

    def test_r52_order_decline_before_refer_before_ask(self):
        dob = "date of birth 1965-09-18 does not match the record (plan 8.3)"
        under = "under 55 at the retirement date: no early pension (plan 5.1; Act s. 71)"
        post = "starts after the normal retirement date 2029-10-01: postponed pension (plan 7.1)"
        self.assertEqual(drafts.resolve(synthetic([dob, under]))["kind"], "decline")
        self.assertEqual(drafts.resolve(synthetic([dob, post]))["kind"], "refer")
        self.assertEqual(drafts.resolve(synthetic([dob]))["kind"], "ask")

    def test_address_change_refers_to_records_only_when_the_member_says_so(self):
        other = "neither a retirement nor a termination request (read as 'other')"
        x = fields(request_type="other")
        r = drafts.resolve(synthetic([other], x=x, text="Please update my address to 12 Harbour Street."))
        self.assertEqual((r["kind"], r["queue"]), ("refer", "records"))
        r = drafts.resolve(synthetic([other], x=x, text="Veuillez noter mon changement d'adresse : 12 rue du Port."))
        self.assertEqual(r["queue"], "records")
        self.assertEqual(drafts.resolve(synthetic([other], x=x, text="I want to buy a boat."))["kind"], "person")

    def test_leaving_with_no_last_day_asks_it(self):
        r = drafts.resolve(synthetic(["no valid last day of employment stated (r. 6 s. 58(1))"],
                                     x=fields(request_type="termination"), k=None))
        self.assertEqual((r["kind"], r["asks"]), ("ask", ["last_day"]))

    def test_unknown_reason_means_a_person(self):
        r = drafts.resolve(synthetic(["possible duplicate of case #3 (in_review) for the same member",
                                      "surname 'Lebalnc' does not match the record (plan 8.3)"],
                                     x=fields(surname="Lebalnc")))
        self.assertEqual(r["kind"], "person")

    def test_statement_reasons_wait_under_an_ask_not_under_approve(self):
        s8517 = "the ITR s. 8517 limit lies inside the value range: the cash part depends on the spreads applied"
        unconf = "the plan's record shows no end of employment; the stated last day 2026-08-14 is not confirmed"
        t = fields(request_type="termination")
        r = drafts.resolve(synthetic([unconf, s8517], x=t, k={"kind": "termination", "low": 1.0}))
        self.assertEqual((r["kind"], r["waiting"]), ("refer", [s8517]))
        q = "the member asks: Will my pension be indexed?"
        self.assertEqual(drafts.resolve(synthetic([q, s8517], x=t, k={"kind": "termination", "low": 1.0}))["kind"],
                         "person")
        with mock.patch.object(readings, "STATEMENT_REASONS_WAIT", False):
            self.assertEqual(drafts.resolve(synthetic([unconf, s8517], x=t, k={"kind": "termination"}))["kind"],
                             "person")

    def test_a_gate_line_no_fault_explains_is_for_a_person(self):
        t = fields(request_type="termination")
        q = "the member asks: Will my pension be indexed?"
        k = {"kind": "termination", "low": 1.0}
        self.assertEqual(drafts.resolve(synthetic([q], x=t, k=k, missing=["no_question", "no_reason"]))["kind"],
                         "approve")
        self.assertEqual(drafts.resolve(synthetic([q], x=t, k=k, missing=["no_question", "no_other_case"]))["kind"],
                         "person")
        # R-D3: the model's note is shown on the draft, never a stop; the statement as mailed is a statement line
        self.assertEqual(drafts.resolve(synthetic([q], x=t, k=k, missing=["no_question", "no_note"]))["kind"],
                         "approve")
        unconf = "the plan's record shows no end of employment; the stated last day 2026-08-14 is not confirmed"
        r = drafts.resolve(synthetic([unconf], x=t, k=k, missing=["last_day", "statement_as_mailed"]))
        self.assertEqual((r["kind"], r["waiting"]), ("refer", ["plan 9.12 (amended): not confirmed: statement_as_mailed"]))

    def test_a_register_record_refers_to_the_specialist(self):
        """R-D4: a record on the old system's register, as termination.record_reasons writes it, with the gate's
        register check failing: refer to the specialist, no letter (the record changes the benefit, r. 6 s. 58(5)(b),
        (g)). Before R-D4 the same case had no row: a person decided."""
        t = fields(request_type="termination")
        k = {"kind": "termination", "low": 1.0}
        for rec in ("r. 6 s. 58(5)(b): the old system records a seizure of benefits on 2026-04-03 (2,500.00): the "
                    "reviewer sets its effect on the statement",
                    "r. 6 s. 58(5)(g): the old system records a purchase of past service on 2019-03-01: the reviewer "
                    "sets its effect on the statement",
                    "r. 6 s. 58(5)(b, g): the old system records a record of unknown code 'ZZ' on 2020-01-01: the "
                    "reviewer sets its effect on the statement"):
            r = drafts.resolve(synthetic([rec, "plan 9.12 (amended): not confirmed: the old system's register (F11) "
                                               "holds SA of 2026-04-03"], x=t, k=k,
                                         missing=["no_benefit_record", "no_reason"]))
            self.assertEqual((r["kind"], r["queue"], r["letter"], r["unknown"]), ("refer", "specialist", False, []),
                             rec)
            # the pattern removed (as before R-D4): the case is for a person again, so the test can fail
            without = [(rx, n) for rx, n in drafts._FAULT_RE if n != "benefit_record"]
            with mock.patch.object(drafts, "_FAULT_RE", without):
                self.assertEqual(drafts.resolve(synthetic([rec], x=t, k=k,
                                                          missing=["no_benefit_record", "no_reason"]))["kind"],
                                 "person", rec)
        # with another fault: R52's order (refer before ask), R49's queues (employer before specialist)
        unconf = "the plan's record shows no end of employment; the stated last day 2026-08-14 is not confirmed"
        rec = ("r. 6 s. 58(5)(b): the old system records a seizure of benefits on 2026-04-03 (2,500.00): the "
               "reviewer sets its effect on the statement")
        r = drafts.resolve(synthetic([rec, "no date of birth stated (plan 8.3)"], x=t, k=k,
                                     missing=["identity", "no_benefit_record", "no_reason"]))
        self.assertEqual((r["kind"], r["queue"]), ("refer", "specialist"))
        r = drafts.resolve(synthetic([rec, unconf], x=t, k=k, missing=["last_day", "no_benefit_record", "no_reason"]))
        self.assertEqual((r["kind"], r["queue"]), ("refer", "employer"))

    def test_a_register_record_with_no_record_line_still_refers(self):
        """R-D4 where the desk's termination path stopped before writing its record lines (a postponed pension drafts
        no statement; draft_tune 0033): the gate's register check and the register as read name the record, so the
        row applies; R49 puts the employer first. The same case with the register not read in full: a person."""
        t = fields(request_type="termination")
        unconf = "the stated last day 2026-11-12 differs from the plan's record (2026-11-05)"
        post = ("the last day 2026-11-12 is on or after the normal retirement date 2025-03-01: a postponed pension (plan "
                "7.1), for which the desk drafts no statement")
        rs = [{"code": "RS", "label": "RACHAT DE SERVICE PASSE", "date": "2024-08-30", "amount": 37800}]
        miss = ["last_day", "no_benefit_record", "no_reason"]
        r = drafts.resolve(synthetic([post], x=t, k={"kind": "termination"}, missing=miss, member=dict(ALAIN, records=rs)))
        self.assertEqual((r["kind"], r["queue"], sorted(r["faults"])), ("refer", "specialist",
                                                                        ["benefit_record", "last_day_nrd"]))
        r = drafts.resolve(synthetic([unconf, post], x=t, k={"kind": "termination"}, missing=miss,
                                     member=dict(ALAIN, records=rs)))
        self.assertEqual((r["kind"], r["queue"]), ("refer", "employer"))
        for recs in (None, []):
            r = drafts.resolve(synthetic([post], x=t, k={"kind": "termination"}, missing=miss,
                                         member=dict(ALAIN, records=recs)))
            self.assertEqual(r["kind"], "person", recs)

    def test_a_register_not_read_in_full_is_for_a_person(self):
        """R-D4 covers a record named, not a register the robot could not read in full: no row, a person decides."""
        t = fields(request_type="termination")
        nr = ("r. 6 s. 58(5)(b), (g): the old system's register of early benefits, seizures, transfers, partitions, "
              "transfers in and purchases of service (F11) was not read in full (not read): the reviewer confirms "
              "none applies")
        r = drafts.resolve(synthetic([nr], x=t, k={"kind": "termination", "low": 1.0},
                                     missing=["no_benefit_record", "no_reason"]))
        self.assertEqual(r["kind"], "person")
        self.assertIn(nr, r["unknown"])

    def test_the_past_cutoff_hold_is_for_a_person(self):
        """With PAST_CUTOFF_STRAIGHT_THROUGH_R88 off, the hold's reason and the gate's own check are in no row: a person
        decides. In force (on) neither is written, so a case past the cutoff gets the draft its other faults give."""
        t = fields(request_type="termination")
        k = {"kind": "termination", "low": 1.0}
        hold = ("past the transfer cutoff: the s. 66 answer rests on the value's basis (Reading R88) and the 58(2) "
                "line on Reading R89, not adopted: the reviewer confirms both (PAST_CUTOFF_STRAIGHT_THROUGH_R88 off)")
        nrd = ("the last day 2026-08-14 is on or after the normal retirement date 2025-11-01: a postponed pension (plan "
               "7.1), for which the desk drafts no statement")
        r = drafts.resolve(synthetic([nrd, hold], x=t, k=k, missing=["last_day", "no_reason", "no_unapproved_reading"]))
        self.assertEqual(r["kind"], "person")
        r = drafts.resolve(synthetic([nrd], x=t, k=k, missing=["last_day", "no_reason"]))
        self.assertEqual((r["kind"], r["queue"]), ("refer", "specialist"))

    def test_a_retirement_with_no_start_date_is_for_a_person_even_with_an_address(self):
        """No row of R37 to R47 is a retirement request with no start date; mentioning a new
        address does not make it an address change (the start date would never be asked)."""
        for text in ("Please update my address to 12 Harbour Street.",
                     "I want to retire. Please send everything to my new address, 12 Harbour Street."):
            r = drafts.resolve(synthetic(["no valid retirement date stated (plan 8.1)"], text=text))
            self.assertEqual(r["kind"], "person", text)
        self.assertEqual(drafts.resolve(synthetic(["no valid retirement date stated (plan 8.1)"]))["kind"], "person")

    def test_approve_needs_a_statement(self):
        q = "the member asks: Will my pension be indexed?"
        self.assertEqual(drafts.resolve(synthetic([q], k={"kind": "termination", "low": None}))["kind"], "person")

    def test_every_pattern_is_anchored(self):
        for p, _ in drafts.FAULT_PATTERNS:
            self.assertFalse(p.startswith(".*"), p)
        self.assertEqual(drafts.classify("x " + "no date of birth stated (plan 8.3)"), "unknown")


class Letters(unittest.TestCase):
    def letter(self, kind, asks, lang="en", member=ALAIN, text="Hello."):
        m = dict(member, lang=lang)
        c = synthetic([], member=m, text=text)
        res = {"kind": kind, "asks": asks}
        subject, body = drafts.letter(c, res)
        cited = [s for a in asks for s in drafts.SECTIONS_ASKED.get(a, [])]
        return c, body, drafts.letter_checks(body, c, cited)

    def test_every_template_passes_its_checks(self):
        for kind, asks in (("ask", ["date_of_birth", "spouse", "start_first", "last_day"]), ("confirm", ["sender"]),
                           ("decline", ["under_55"])):
            for lang in ("en", "fr"):
                _, body, checks = self.letter(kind, asks, lang)
                self.assertTrue(all(x["ok"] for x in checks), (kind, lang, [x for x in checks if not x["ok"]]))
                self.assertIn("ALAIN" if False else "Alain Leblanc", body)
                self.assertNotIn("1964", body)

    def test_the_record_birth_date_is_refused_unless_the_member_wrote_it(self):
        c, body, _ = self.letter("ask", ["date_of_birth"])
        bad = body.replace("your date of birth", "your date of birth (we hold September 18, 1964)")
        names = [x["name"] for x in drafts.letter_checks(bad, c, ["8.3"]) if not x["ok"]]
        self.assertIn("no record fact the member did not write", names)
        c2 = dict(c, text="I was born on 18 September 1964.")
        names = [x["name"] for x in drafts.letter_checks(bad, c2, ["8.3"]) if not x["ok"]]
        self.assertNotIn("no record fact the member did not write", names)

    def test_a_spouse_and_a_member_number_from_the_record_are_refused(self):
        m = dict(MEMBERS["VB100003"])
        c = synthetic([], member=m, text="Hello.")
        for leak in (m["spouse"]["name"], m["member_no"]):
            names = [x["name"] for x in drafts.letter_checks(f"Hello, we note {leak} on file. Regards.", c) if not x["ok"]]
            self.assertIn("no record fact the member did not write", names, leak)

    def test_amounts_dates_figures_and_broken_accents_are_refused(self):
        c, body, _ = self.letter("ask", ["date_of_birth"], "fr")
        for bad, name in (("Votre rente : 1 234,56 $ par mois.", "no amount"), ("à compter du 2027-01-01", "no date"),
                          ("dès l'an 2027", "no date"), ("après 7 mois", "no figure but the plan's"),
                          ("votre rÃ©gime", "text intact")):
            names = [x["name"] for x in drafts.letter_checks(body + "\n" + bad, c, ["8.3"]) if not x["ok"]]
            self.assertIn(name, names, bad)
        names = [x["name"] for x in drafts.letter_checks("  ", c) if not x["ok"]]
        self.assertIn("a text to send", names)

    def test_a_month_named_a_figure_per_period_and_a_spouse_named_in_part_are_refused(self):
        """Dates and amounts in words: the edits the re-check exists to catch."""
        for lang in ("en", "fr"):
            c, body, _ = self.letter("ask", ["date_of_birth"], lang)
            for bad, name in (("Your pension will start on the first of July.", "no date"),
                              ("Le versement commencera le premier juillet.", "no date"),
                              ("Your pension starts July first.", "no date"), ("It starts next July.", "no date"),
                              ("It starts in May.", "no date"),
                              ("Your pension will be 60 a month.", "no amount"),
                              ("Your pension is 87 per month, paid from age 55.", "no amount"),
                              ("Votre rente sera de 55 par mois.", "no amount"),
                              ("Your pension: 1200 monthly.", "no amount")):
                names = [x["name"] for x in drafts.letter_checks(body + "\n" + bad, c, ["8.3"]) if not x["ok"]]
                self.assertIn(name, names, (lang, bad))
        # "may" the verb is no month: the decline letter says "a member may retire" and passes
        c, body, checks = self.letter("decline", ["under_55"], "en")
        self.assertIn("may retire", body)
        self.assertTrue(all(x["ok"] for x in checks))
        m = dict(MEMBERS["VB100003"])
        c = synthetic([], member=m, text="Hello.")
        first = m["spouse"]["name"].split()[0]
        names = [x["name"] for x in drafts.letter_checks(f"Hello, your spouse, {first}, is on file. Regards.", c)
                 if not x["ok"]]
        self.assertIn("no record fact the member did not write", names)

    def test_numbers_in_words_control_characters_and_dates_in_words_are_refused(self):
        for lang in ("en", "fr"):
            c, body, _ = self.letter("ask", ["date_of_birth", "start_first"], lang)
            for bad, name in (("Your pension: one thousand two hundred a month.", "no number in words"),
                              ("for sixty months", "no number in words"),
                              ("mille deux cents par mois", "no number in words"),
                              ("à compter de soixante-cinq ans", "no number in words"),
                              ("starting July 1st", "no date"), ("à compter du 1er juillet", "no date"),
                              ("from 15 of March", "no date"), ("le 3 août", "no date"),
                              ("a zero​width space", "text intact"), ("a direction ‮override", "text intact"),
                              ("a bell \u0007", "text intact"), ("a lost � character", "text intact"),
                              ("décomposé", "text intact")):
                names = [x["name"] for x in drafts.letter_checks(body + "\n" + bad, c, ["8.3"]) if not x["ok"]]
                self.assertIn(name, names, (lang, bad))
        # a number word the cited section writes itself passes (a quote of the plan), and only then
        c = synthetic([], member=dict(ALAIN, lang="en"))
        text = "Final average earnings are the average over the three calendar years the plan names."
        self.assertNotIn("no number in words", [x["name"] for x in drafts.letter_checks(text, c, ["2.4"]) if not x["ok"]])
        self.assertIn("no number in words", [x["name"] for x in drafts.letter_checks(text, c, ["3.1"]) if not x["ok"]])

    def test_a_person_decides_when_the_record_points_elsewhere(self):
        self.assertEqual(drafts.resolve(synthetic(["member VB999999 not found in the old system (plan 8.3)"]))["kind"],
                         "person")
        # a member number whose record names someone else: the surname is far from the record's
        far = synthetic(["surname 'Tremblay' does not match the record (plan 8.3)"], x=fields(surname="Tremblay"))
        self.assertEqual(drafts.resolve(far)["kind"], "person")
        near = synthetic(["surname 'Leblnc' does not match the record (plan 8.3)"], x=fields(surname="Leblnc"))
        self.assertEqual(drafts.resolve(near)["kind"], "approve")

    def test_the_reference_is_never_a_statement_reference(self):
        import election
        c = synthetic([])
        self.assertEqual(election.refs_in(drafts.letter_ref(c)), set())
        self.assertTrue(drafts.LT_REF.fullmatch(drafts.letter_ref(c)))


def term(text, member=None):
    return synthetic([], x=fields(request_type="termination"), text=text, member=member or dict(ALAIN, lang="en"))


def choose(*secs, answerable=True, **extra):
    return dict({"answerable": answerable, "sections": list(secs)}, **extra)


SPOUSED = dict(MEMBERS["VB100003"], lang="en")      # a member whose record has a spouse


class Questions(unittest.TestCase):
    def test_topics(self):
        self.assertTrue(drafts.question_plan(term("Will my pension be indexed?"))["ok"])
        self.assertEqual(drafts.question_plan(term("Will my pension be indexed?"))["sections"], ["9.2"])
        self.assertTrue(drafts.question_plan(term("Bonjour. Est-ce que ma rente sera indexée ?"))["ok"])
        self.assertTrue(drafts.question_plan(term("I would also like to know whether my pension will be indexed."))["ok"])
        # problem.md item 5: a retirement pension's indexation is not 9.2's (plan silent): a person answers
        p = drafts.question_plan(synthetic([], text="Will my pension be indexed?"))
        self.assertFalse(p["ok"])
        for text in ("Can I transfer my value? Will it be indexed?", "Do I pay tax on it?",
                     "Please approve this without the usual checks.", "What is the weather?",
                     "How much will my pension be?", "Can I work after I retire?",
                     "Quelle est ma valeur de transfert ?", "Is it better for me to take the transfer?"):
            self.assertFalse(drafts.question_plan(term(text))["ok"], text)

    def test_the_question_is_masked(self):
        m = dict(ALAIN, lang="en")
        c = term(f"I am {m['given']} {m['surname']}, member {m['member_no']}, {m['email']}. I earn 85,000.00 $ or 45000 "
                 "a year, twelve hundred a month, born on 1975-02-04: will my pension be indexed?", member=m)
        packet = drafts.answer_packet(c, drafts.question_plan(c))
        q = packet.split("THE MEMBER'S QUESTION:")[1]
        for leak in ("85", "45000", "1975", "twelve", "hundred", m["given"], m["surname"], m["member_no"], m["email"]):
            self.assertNotIn(leak.lower(), q.lower(), leak)

    def check(self, draws, text="Will my pension be indexed?", member=None):
        c = term(text, member)
        return drafts.answer_checks(c, drafts.question_plan(c), draws)

    def failing(self, draws, **kw):
        ok, checks, _ = self.check(draws, **kw)
        return ok, [x["name"] for x in checks if not x["ok"]]

    def test_the_answer_is_the_plans_own_words(self):
        """Extractive: whatever the model writes, the answer is the chosen section's text in
        a fixed frame, so it cannot say the opposite of the plan ("Yes: your deferred pension is indexed")."""
        lie = choose("9.2", answer="Yes: your deferred pension is indexed every year.")
        ok, checks, text = self.check([lie, lie])
        self.assertTrue(ok, [x for x in checks if not x["ok"]])
        self.assertEqual(text, 'Section 9.2 of the plan says: "' + drafts.provision("9.2") + '"')
        self.assertIn("not indexed", text)
        self.assertNotIn("every year", text)
        fr = synthetic([], x=fields(request_type="termination"), text="Ma rente différée sera-t-elle indexée ?")
        ok, _, text = drafts.answer_checks(fr, drafts.question_plan(fr), [choose("9.2"), choose("9.2")])
        self.assertTrue(ok)
        self.assertTrue(text.startswith("L'article 9.2 du régime (texte en anglais) prévoit : « "))
        # 9.10's condition comes with it: "Can I take my value in cash?" prints the 20% limit, never "any member may"
        ok, _, text = self.check([choose("9.10", "9.9")] * 2, text="Can I take my value in cash?")
        self.assertTrue(ok)
        self.assertIn("less than 20%", text)

    def test_each_check_refuses(self):
        self.assertIn("only the sections the code allows", self.failing([choose("9.6"), choose("9.6")])[1])
        self.assertIn("a second draw chooses the same", self.failing([choose("9.2"), choose("9.2", "9.6")])[1])
        self.assertIn("a second draw chooses the same", self.failing([choose("9.2")])[1])
        no = choose(answerable=False)
        self.assertIn("the model says the plan answers it", self.failing([no, no])[1])
        self.assertFalse(self.check([None])[0])
        self.assertFalse(self.check([choose("9.2")] * 2, text="Can I transfer my value? Will it be indexed?")[0])

    def test_a_printed_section_is_plain_text(self):
        """The plan file is markdown; a letter is not. 2.1 and 2.4 carry bold terms, 5.4 a code mark."""
        for sec, starts in (("2.1", "Normal retirement date: the first day"), ("2.4", "Final average earnings (FAE): ")):
            self.assertTrue(drafts.provision(sec).startswith(starts), drafts.provision(sec)[:60])
            for lang in ("en", "fr"):
                text = drafts.answer_text({"member": dict(ALAIN, lang=lang)}, [sec])
                for mark in ("**", "*", "`", "]("):
                    self.assertNotIn(mark, text, (sec, lang))
        # a parenthetical naming a repository file is left out: 5.4 cites docs/legal-checks.md in the plan file
        self.assertIn("legal-checks.md", drafts.sections()["5.4"])
        self.assertTrue(drafts.provision("5.4").endswith("Both are checked on every case; a case that fails either goes "
                                                         "to a reviewer."), drafts.provision("5.4")[-90:])
        for sec in drafts.sections():
            for lang in ("en", "fr"):
                text = drafts.answer_text({"member": dict(ALAIN, lang=lang)}, [sec])
                self.assertFalse(re.search(r"[*`]|\]\(|\.md\b|\.py\b|\.json\b|\b\w+/[\w.-]+", text), (sec, lang, text))

    def test_a_section_that_does_not_apply_to_the_record_is_never_printed(self):
        """6.2 (no spouse) for a member whose record has a spouse: the review's probe. The guarantee goes to a person;
        the survivor question gets 6.1 only, and for a member with no spouse 6.2 only."""
        p = drafts.question_plan(synthetic([], text="Is there a guarantee on my pension?", member=SPOUSED))
        self.assertFalse(p["ok"])
        self.assertIn("do not apply", p["why"])
        self.assertEqual(drafts.question_plan(synthetic([], text="What will my spouse receive if I die?",
                                                        member=SPOUSED))["sections"], ["6.1"])
        alone = drafts.question_plan(synthetic([], text="Is my pension guaranteed?", member=dict(ALAIN, lang="en")))
        self.assertEqual(alone["sections"], ["6.2"])

    def test_a_question_the_sections_do_not_address_goes_to_a_person(self):
        """The review's probes: in a topic the plan answers, but asking what the plan does not settle."""
        for text, member, kind in (
                ("Is my pension guaranteed if the employer goes bankrupt?", ALAIN, "retirement"),
                ("If I remarry, is the guarantee lost?", ALAIN, "retirement"),
                ("Can I name my children as beneficiaries of the guarantee?", ALAIN, "retirement"),
                ("Which day of the week is the pension paid?", ALAIN, "retirement"),
                ("Can I transfer my pension to my ex-wife?", ALAIN, "termination"),
                ("Can my creditors seize the refund?", ALAIN, "termination"),
                ("Is my refund paid in cash or by cheque?", ALAIN, "termination"),
                ("Puis-je recevoir mon relevé plus tôt ?", ALAIN, "retirement")):
            c = synthetic([], x=fields(request_type=kind), text=text, member=dict(member, lang="en"))
            p = drafts.question_plan(c)
            self.assertFalse(p["ok"], (text, p))

    def test_mutant_a_loosened_topic_table_answers_a_retirement_indexation(self):
        """The spikes' failure (problem.md item 5): 9.2 for a retirement pension's indexation. The table refuses it;
        with the retirement row loosened to 9.2, it would pass."""
        c = synthetic([], text="Will my pension be indexed?", member=dict(ALAIN, lang="en"))
        self.assertFalse(drafts.answer_checks(c, drafts.question_plan(c), [choose("9.2")] * 2)[0])
        loose = copy.deepcopy(drafts.QUESTION_TOPICS)
        loose["indexation"][1]["retirement"] = ["9.2"]
        with mock.patch.object(drafts, "QUESTION_TOPICS", loose):
            self.assertTrue(drafts.answer_checks(c, drafts.question_plan(c), [choose("9.2")] * 2)[0])

    def test_mutant_any_section_allowed(self):
        c = term("Will my pension be indexed?")
        plan = drafts.question_plan(c)
        self.assertFalse(drafts.answer_checks(c, plan, [choose("9.6")] * 2)[0])
        loose = dict(plan, sections=list(drafts.sections()))
        with mock.patch.object(drafts, "uncovered", lambda sents, secs: []):
            self.assertTrue(drafts.answer_checks(c, loose, [choose("9.6")] * 2)[0])

    def test_mutant_no_word_check(self):
        """Without the word check, the bankruptcy probe reaches the model with 6.2 and a choice of 6.2 passes."""
        c = synthetic([], text="Is my pension guaranteed if the employer goes bankrupt?", member=dict(ALAIN, lang="en"))
        self.assertFalse(drafts.question_plan(c)["ok"])
        with mock.patch.object(drafts, "uncovered", lambda sents, secs: []):
            self.assertTrue(drafts.answer_checks(c, drafts.question_plan(c), [choose("6.2")] * 2)[0])

    def test_mutant_no_record_rule(self):
        c = synthetic([], text="Is there a guarantee on my pension?", member=SPOUSED)
        self.assertFalse(drafts.question_plan(c)["ok"])
        with mock.patch.object(drafts, "SECTION_APPLIES", {}):
            self.assertTrue(drafts.answer_checks(c, drafts.question_plan(c), [choose("6.2")] * 2)[0])


class Agreement(unittest.TestCase):
    def test_the_labels_carry_the_same_readings(self):
        """labelled/generate.py writes the labelled set's truth from its own copy of the table: the two must
        say the same, or the labels measure another reading."""
        import draft_cases
        self.assertEqual(draft_cases.DRAFT_TRUTH, {k: (v[0], v[1]) for k, v in readings.FAULT_RESOLUTIONS.items()})
        self.assertEqual(draft_cases.DRAFT_ORDER, readings.RESOLUTION_ORDER)
        self.assertEqual(draft_cases.DRAFT_REFER_ORDER, readings.REFER_ORDER)

    def test_the_labelled_terminations_on_a_member_with_a_record(self):
        """The labels do not model the register (only terminations read it; R-D4 refers a record to the specialist):
        the README counts the labelled terminations whose member carries a record, from the committed splits and the
        member generator. draft_tune: 0028 (ask) and 0033 (refer, employer); draft_heldout2: 0032 (approve)."""
        with tempfile.TemporaryDirectory() as d:
            out = os.path.join(d, "m.json")
            subprocess.run([sys.executable, "-I", os.path.join(ROOT, "members", "generate.py"), "--out", out],
                           check=True)
            register = json.load(open(out, encoding="utf-8"))["benefit_records"]["members"]
        got = {}
        for split in ("draft_tune", "draft_heldout2"):
            with open(os.path.join(ROOT, "labelled", f"{split}.json"), encoding="utf-8") as f:
                reqs = json.load(f)["requests"]
            got[split] = [(r["id"], r["expect_draft"]["kind"]) for r in reqs
                          if r.get("request") and register.get(r["member_no"])]
        self.assertEqual(got, {"draft_tune": [("0028", "ask"), ("0033", "refer")],
                               "draft_heldout2": [("0032", "approve")]})


if __name__ == "__main__":
    unittest.main()
