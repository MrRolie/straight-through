"""Plan 9.12 as amended 2026-12-02: a termination goes straight through only when every fact is confirmed on the old
system and the two calculators agree to the cent (readings R77 to R84, UNREVIEWED; services/desk/straight.py and
second.py).

Each reading's check alone, on facts made here; then whole cases through calc.assess, which run the separate
calculator (verify/termination.py) in its own process; then mutants: a one-cent change in either calculator, and each
confirmation check dropped, must each send the case to the reviewer.

The whole-case tests need the CIA workbook (CPM_WORKBOOK, or data/runtime/sources/cia/cpm2014-tables1.xlsx): without
it they are SKIPPED, which unittest reports as not run, never as passed."""
import copy
import json
import os
import shutil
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
os.environ.setdefault("CPM_WORKBOOK", os.path.join(ROOT, "data", "runtime", "sources", "cia", "cpm2014-tables1.xlsx"))
sys.path.insert(0, os.path.join(ROOT, "services", "desk"))
import calc  # noqa: E402
import readings  # noqa: E402
import second  # noqa: E402
import straight  # noqa: E402
import termination  # noqa: E402

WORKBOOK = os.path.exists(os.environ["CPM_WORKBOOK"])
RECEIVED = date(2026, 12, 2)
FORM = {"basis": "form", "clock_settable": False}           # the day received, dated by the form's submission time
_MEMBERS = {}


def members():
    if not _MEMBERS:
        with tempfile.TemporaryDirectory() as d:
            out = os.path.join(d, "m.json")
            subprocess.run([sys.executable, "-I", os.path.join(ROOT, "members", "generate.py"), "--out", out], check=True)
            with open(out, encoding="utf-8") as f:
                _MEMBERS.update({m["member_no"]: m for m in json.load(f)["members"]})
    return _MEMBERS


def record(no):
    """A record as the robot reads it: the years before 2026 marked final on F10 at the earnings screen's figure."""
    m = copy.deepcopy(members()[no])
    m["year_end"] = {y: {"base_paid": a, "bonus": 0.0, "last_pay": None, "final": True}
                     for y, a in m["earnings"].items() if int(y) < 2026}
    return m


def fields(m, **kw):
    x = {"request_type": "termination", "member_no": m["member_no"], "surname": m["surname"], "date_of_birth": m["dob"],
         "termination_date": m["employment_last_day"], "has_spouse": "yes" if m["spouse"] else "no",
         "member_questions": None}
    x.update(kw)
    return x


def facts(**kw):
    """The facts straight.decide reads, for a confirmed case; each test changes one."""
    m = {"member_no": "VB1", "surname": "Roy", "dob": "1975-03-10", "email": "a@b.test", "spouse": None,
         "employment_last_day": "2026-08-14", "earnings": {"2023": 60000.0, "2024": 61000.0, "2025": 62000.0},
         "year_end": {y: {"base_paid": a, "final": True} for y, a in
                      {"2023": 60000.0, "2024": 61000.0, "2025": 62000.0}.items()}}
    f = {"member": m, "fields": {"member_no": "VB1", "surname": "Roy", "date_of_birth": "1975-03-10", "has_spouse": "no"},
         "stated": date(2026, 8, 14), "received": RECEIVED, "source": "email", "sender": "a@b.test", "free_text": "Hello.",
         "subject": "Termination", "receipt": {"basis": "mailbox", "clock_settable": False},
         "others": [], "history": [], "reasons": [],
         "calc": {"fae_years": [2023, 2024, 2025], "fae_months": [12, 12, 12],
                  "second_calculator": {"ran": True, "agree": True, "compared": 35, "expected": 35, "differences": [],
                                        "reasons": []}}}
    f.update(kw)
    return f


def stub_mailed():
    """straight.CHECKS with the statement-as-mailed check standing in as confirmed: the facts above carry no full
    calculation to render (the whole-case tests below render real ones)."""
    def statement_as_mailed(f):
        return True, "stub"
    return mock.patch.object(straight, "CHECKS", tuple(statement_as_mailed if c.__name__ == "statement_as_mailed" else c
                                                      for c in straight.CHECKS))


REQUIRED = ("last_day", "identity", "receipt_dated", "final_earnings", "no_question", "no_note", "no_other_case",
            "no_reason", "calculators_agree", "statement_as_mailed")


class EachReading(unittest.TestCase):
    """One check at a time: confirmed on the facts above, not confirmed on each change."""

    def check(self, fn, ok, **kw):
        got, note = fn(facts(**kw))
        self.assertIs(got, ok, note)
        return note

    def test_all_confirmed(self):
        with stub_mailed():
            rec = straight.decide(facts())
        self.assertTrue(rec["clean"], rec)
        self.assertEqual(rec["missing"], [])
        self.assertEqual(set(rec["checks"]), set(straight.REQUIRED))

    def test_required_is_pinned(self):
        """The gate's confirmations, as a literal: removing one from REQUIRED and CHECKS together (which leaves every
        other test of a single check green) fails here."""
        self.assertEqual(straight.REQUIRED, REQUIRED)
        self.assertEqual(tuple(c.__name__ for c in straight.CHECKS), REQUIRED)

    def test_r85_receipt_dated(self):
        """The day received dated by the mailbox or the form, never by the desk's registration fallback; a test clock
        only where the desk allows one."""
        for basis, settable, ok in (("mailbox", False, True), ("form", False, True), ("registration", False, False),
                                    (None, False, False), ("test clock", False, False), ("test clock", True, True),
                                    ("registration", True, False)):
            self.check(straight.receipt_dated, ok, receipt={"basis": basis, "clock_settable": settable})
        self.check(straight.receipt_dated, False, receipt=None)

    def test_r86_no_note(self):
        f = facts()
        self.check(straight.no_note, True)
        self.check(straight.no_note, True, fields=dict(f["fields"], notes=None))
        self.check(straight.no_note, True, fields=dict(f["fields"], notes="  "))
        self.check(straight.no_note, False, fields=dict(f["fields"], notes="the member contests the dismissal"))
        self.check(straight.no_note, False, fields=dict(f["fields"], notes="corrects the last day from 30 to 31 July"))

    def test_r81_subject(self):
        self.check(straight.no_question, False, subject="Is my pension indexed?")
        self.check(straight.no_question, True, subject=None)

    def test_r78_last_day(self):
        f = facts()
        self.check(straight.last_day, True)
        self.check(straight.last_day, False, member=dict(f["member"], employment_last_day=None))
        self.check(straight.last_day, False, member=dict(f["member"], employment_last_day="2026-08-15"))
        self.check(straight.last_day, False, stated=None)
        self.check(straight.last_day, False, member=dict(f["member"], employment_last_day="2026-12-03"),
                   stated=date(2026, 12, 3))                               # after the day received

    def test_r79_identity(self):
        f = facts()
        self.check(straight.identity, True)
        self.check(straight.identity, False, member=None)
        for k, v in (("surname", "Roi"), ("date_of_birth", "1975-03-11"), ("member_no", "VB2"), ("surname", None),
                     ("date_of_birth", None)):
            self.check(straight.identity, False, fields=dict(f["fields"], **{k: v}))
        self.check(straight.identity, False, sender="other@b.test")
        self.check(straight.identity, True, sender="other@b.test", source="form")        # a form carries no sender check
        self.check(straight.identity, False, fields=dict(f["fields"], has_spouse="yes"))  # the record shows none
        self.check(straight.identity, True, fields=dict(f["fields"], has_spouse="unknown"))  # the record sets the form
        with_spouse = dict(f["member"], spouse={"name": "A B", "dob": "1976-01-01"})
        self.check(straight.identity, False, member=with_spouse,
                   fields=dict(f["fields"], has_spouse="yes", spouse_date_of_birth="1976-01-02"))
        self.check(straight.identity, False, source="recompute")

    def test_r80_final_earnings(self):
        f = facts()
        self.check(straight.final_earnings, True)
        self.check(straight.final_earnings, False, member=dict(f["member"], year_end=None))       # F10 not read
        open_2025 = dict(f["member"]["year_end"])
        del open_2025["2025"]
        self.check(straight.final_earnings, False, member=dict(f["member"], year_end=open_2025))
        off = dict(f["member"]["year_end"], **{"2024": {"base_paid": 61000.01, "final": True}})
        self.check(straight.final_earnings, False, member=dict(f["member"], year_end=off))         # mark disagrees
        no_2023 = dict(f["member"]["earnings"])
        del no_2023["2023"]
        self.check(straight.final_earnings, False, member=dict(f["member"], earnings=no_2023))
        # a year with no month of membership is not read: its mark does not matter
        self.check(straight.final_earnings, True, member=dict(f["member"], year_end=open_2025),
                   calc=dict(f["calc"], fae_months=[12, 12, 0]))
        self.check(straight.final_earnings, False, calc=dict(f["calc"], fae_months=[0, 0, 0]))

    def test_r81_no_question(self):
        f = facts()
        self.check(straight.no_question, True)
        self.check(straight.no_question, False, fields=dict(f["fields"], member_questions="Is it indexed"))
        self.check(straight.no_question, False, free_text="Is it indexed?")
        self.check(straight.no_question, True, free_text=None)

    def test_r82_no_other_case(self):
        self.check(straight.no_other_case, True)
        note = self.check(straight.no_other_case, False, history=[{"id": 7, "state": "in_review"}])
        self.assertIn("#7", note)

    def test_r82_a_closed_case_counts(self):
        """A termination a reviewer rejected to answer by hand is closed: the member's next request still goes to a
        person."""
        note = self.check(straight.no_other_case, False, history=[{"id": 4, "state": "closed"}])
        self.assertIn("#4", note)
        self.check(straight.no_other_case, False, history=[{"id": 5, "state": "sent"}])
        self.check(straight.no_other_case, False, history=None)          # not looked up: not confirmed

    def test_r83_no_reason(self):
        self.check(straight.no_reason, True)
        self.check(straight.no_reason, False, reasons=["the ITR s. 8517 limit lies inside the value range"])

    def test_r84_calculators_agree(self):
        f = facts()
        rec = f["calc"]["second_calculator"]
        self.check(straight.calculators_agree, True)
        for bad in ({"ran": False}, {"agree": False, "differences": [{"figure": "low"}]},
                    {"agree": False, "reasons": ["inner corner outside"]},
                    {"compared": 34}, {"compared": 0, "expected": 0}, {"expected": None}):
            self.check(straight.calculators_agree, False, calc=dict(f["calc"], second_calculator=dict(rec, **bad)))
        self.check(straight.calculators_agree, False, calc=dict(f["calc"], second_calculator=None))

    def test_r77_off(self):
        with mock.patch.object(readings, "TERMINATION_STRAIGHT_THROUGH", False):
            rec = straight.decide(facts())
        self.assertFalse(rec["clean"])
        self.assertIn("R77 off", straight.reason_lines(rec)[0])

    def test_a_check_that_raises_never_confirms(self):
        rec = straight.decide(facts(fields=None))                   # identity cannot read the fields: it raises
        self.assertFalse(rec["checks"]["identity"]["ok"])
        self.assertIn("could not run", rec["checks"]["identity"]["note"])
        self.assertFalse(rec["clean"])


class Agreement(unittest.TestCase):
    """second.compare on figures made here: each printed figure is compared, and a cent, a day or a missing figure on
    either side is a difference."""

    K = {"termination_date": "2026-08-14", "valuation_date": "2026-08-14", "statement_due": "2027-01-31",
         "transfer_right": True, "normal_retirement_date": "2040-04-01", "transfer_cutoff": "2030-04-01",
         "service_months": 200, "fae_years": [2023, 2024, 2025], "fae": 61000.0, "deferred_annual": 12345.67,
         "deferred_monthly": 1028.81, "earliest_start": "2030-04-01", "earliest_unreduced": "2037-03-01",
         "unreduced_offered": "2037-03-01", "rates_month": "2026-07",
         "ends": [{"rate_10y": 0.045, "rate_after": 0.05}, {"rate_10y": 0.06, "rate_after": 0.065}],
         "low": 100000.0, "high": 130000.55, "degree_of_solvency": 0.94, "first_payment": [94000.0, 122200.52],
         "balance": [6000.0, 7800.03], "age_8517": 51.4277, "factor_8517": 9.7711, "limit_8517": 120628.4,
         "cash_above_limit": [0.0, 9372.15], "refund_threshold": 14920.0, "refund": "no",
         "service_years": 200 / 12, "form": "G060"}
    O = {"termination_date": "2026-08-14", "valuation_date": "2026-08-14", "statement_due": "2027-01-31",
         "transfer_right": True, "normal_retirement_date": "2040-04-01", "transfer_cutoff": "2030-04-01",
         "service_months": 200, "fae_years": [2023, 2024, 2025], "fae_cents": "61000.00", "forms_valued": ["G060"],
         "deferred_annual_cents": "12345.67", "deferred_monthly_cents": "1028.81", "earliest_start": "2030-04-01",
         "earliest_unreduced": "2037-03-01", "unreduced_offered": "2037-03-01", "in_scope": True, "rates_month": "2026-07",
         "corners": [{"r1": "0.045", "r2": "0.05"}, {"r1": "0.06", "r2": "0.065"}],
         "value": {"low": "100000.00", "high": "130000.55"},
         "s143": {"degree": "0.94", "first_payment_low": "94000.00", "first_payment_high": "122200.52",
                  "balance_low": "6000.00", "balance_high": "7800.03"},
         "s8517": {"age": "51.42770491803278688524590163934426229508", "factor": "9.771108", "limit": "120628.40",
                   "cash_excess_low": "0.00", "cash_excess_high": "9372.15"},
         "s66": {"threshold": "14920.00", "right": "no"}, "review_reasons": []}

    def test_equal(self):
        rec = second.compare(self.K, self.O)
        self.assertTrue(rec["agree"], rec["differences"])
        self.assertEqual(rec["compared"], len(second.pairs(self.K, self.O)))

    def test_every_figure_can_differ(self):
        """Each of the compared figures, moved by a cent (money), a day (dates) or one unit, on the desk's side, is a
        difference named for that figure."""
        for name, a, b, norm in second.pairs(self.K, self.O):
            got = second.compare(*self.moved(name))
            self.assertFalse(got["agree"], name)
            self.assertIn(name, [d["figure"] for d in got["differences"]], name)

    # where each compared figure sits in the separate calculator's result
    WHERE = {"fae": ("fae_cents",), "deferred_annual": ("deferred_annual_cents",),
             "deferred_monthly": ("deferred_monthly_cents",), "service_years": ("service_months",),
             "form": ("forms_valued",), "rate_10y at 0%": ("corners", 0, "r1"), "rate_after at 0%": ("corners", 0, "r2"),
             "rate_10y at 1.5%": ("corners", 1, "r1"), "rate_after at 1.5%": ("corners", 1, "r2"),
             "low": ("value", "low"), "high": ("value", "high"), "degree_of_solvency": ("s143", "degree"),
             "first_payment low": ("s143", "first_payment_low"), "first_payment high": ("s143", "first_payment_high"),
             "balance low": ("s143", "balance_low"), "balance high": ("s143", "balance_high"),
             "age_8517": ("s8517", "age"), "factor_8517": ("s8517", "factor"), "limit_8517": ("s8517", "limit"),
             "cash_above_limit low": ("s8517", "cash_excess_low"), "cash_above_limit high": ("s8517", "cash_excess_high"),
             "refund_threshold": ("s66", "threshold"), "refund": ("s66", "right")}

    def test_every_figure_missing_on_either_side(self):
        """Each compared figure removed from the separate calculator's side, or from the desk's, is a difference named
        for it (a figure only one side has is never agreement)."""
        for name, a, b, norm in second.pairs(self.K, self.O):
            o = copy.deepcopy(self.O)
            path = self.WHERE.get(name, (name,))
            d = o
            for p in path[:-1]:
                d = d[p]
            d[path[-1]] = None
            got = second.compare(self.K, o)
            self.assertFalse(got["agree"], name)
            self.assertIn(name, [x["figure"] for x in got["differences"]], f"{name}: separate side")
            k = copy.deepcopy(self.K)
            key, _, end = name.partition(" ")
            idx = {"low": 0, "high": 1, "at 0%": 0, "at 1.5%": -1}.get(end)
            if key.startswith("rate_"):
                k["ends"][idx][key] = None
            elif idx is not None and isinstance(k.get(key), list):
                k[key][idx] = None
            else:
                k[key] = None
            got = second.compare(k, self.O)
            self.assertFalse(got["agree"], name)
            self.assertIn(name, [x["figure"] for x in got["differences"]], f"{name}: desk side")

    def test_every_figure_must_be_there(self):
        """A figure neither side gives is not compared, and then the two do not agree: the gate requires every figure
        of the case's kind (a date both sides lost would print "None")."""
        k, o = copy.deepcopy(self.K), copy.deepcopy(self.O)
        k["earliest_start"], o["earliest_start"] = None, None
        got = second.compare(k, o)
        self.assertEqual(got["differences"], [])
        self.assertLess(got["compared"], got["expected"])
        self.assertFalse(got["agree"])
        full = second.compare(self.K, self.O)
        self.assertEqual(full["compared"], full["expected"])
        self.assertEqual(full["expected"], 35)

    def moved(self, name):
        k = copy.deepcopy(self.K)
        key, _, end = name.partition(" ")
        idx = {"low": 0, "high": 1, "at 0%": 0, "at 1.5%": -1}.get(end)
        if key.startswith("rate_"):
            k["ends"][idx][key] += 0.001
        elif isinstance(k.get(key), list) and idx is not None:
            k[key][idx] = round(k[key][idx] + 0.01, 2)
        elif key in ("age_8517", "factor_8517"):
            k[key] = round(k[key] + 0.0001, 4)
        elif isinstance(k[key], bool):
            k[key] = not k[key]
        elif isinstance(k[key], float):
            k[key] = round(k[key] + 0.01, 2)
        elif isinstance(k[key], int):
            k[key] += 1
        elif isinstance(k[key], list):
            k[key] = k[key][1:]
        elif key == "refund":
            k[key] = "yes"
        elif key == "form":
            k[key] = "JS60"
        else:
            d = date.fromisoformat(k[key]) if key != "rates_month" else None
            k[key] = (d.replace(day=d.day % 28 + 1).isoformat()) if d else "2026-06"
        return k, self.O

    def test_one_side_only(self):
        o = copy.deepcopy(self.O)
        o["value"] = None
        rec = second.compare(self.K, o)
        self.assertEqual({d["figure"] for d in rec["differences"]}, {"low", "high"})
        self.assertFalse(second.compare(self.K, None, "timeout")["agree"])

    def test_a_reason_of_its_own(self):
        o = dict(self.O, review_reasons=["spec 6: an inner spread corner falls outside the two ends"])
        rec = second.compare(self.K, o)
        self.assertFalse(rec["agree"])
        self.assertIn("inner spread corner", second.reason_lines(rec)[0])


@unittest.skipUnless(WORKBOOK, "the CIA workbook is absent: whole cases not run")
class WholeCases(unittest.TestCase):
    """calc.assess on generated members, the separate calculator in its own process."""

    def assess(self, m, x=None, source="form", sender=None, text=None, others=(), receipt=None, history=(),
               subject=None):
        x = x or fields(m)
        return calc.assess(x, m, RECEIVED, source, sender, text if source == "email" else None, others, text,
                           receipt=receipt or {"basis": "mailbox" if source == "email" else "form",
                                               "clock_settable": False},
                           history=list(history), subject=subject)

    def test_straight_through(self):
        for no in ("VB100303", "VB100387"):                     # with and without a spouse
            for lang in ("fr", "en"):
                m = dict(record(no), lang=lang)
                route, reasons, k = self.assess(m)
                self.assertEqual((route, reasons), ("clean", []), (no, lang))
                self.assertTrue(k["second_calculator"]["agree"])
                self.assertEqual(k["second_calculator"]["compared"], 35)      # every printed figure and date
                self.assertEqual(k["second_calculator"]["expected"], 35)
                self.assertIn("both calculators agree", k["sent_by"])
                self.assertTrue(all(v["ok"] for v in k["straight_through"]["checks"].values()))
                self.assertEqual(list(k["straight_through"]["checks"]), list(REQUIRED))

    def test_the_old_system_entry_is_the_statements(self):
        """N4: what the robot writes to the old system (a type T entry: the last day in the date field, the deferred
        monthly pension as the amount, the form) is what the statement prints, as the separate calculator gives it."""
        for no in ("VB100303", "VB100387"):
            route, _, k = self.assess(record(no))
            self.assertEqual(route, "clean")
            fig = k["second_calculator"]["figures"]
            self.assertEqual(k["entry_type"], "T")
            self.assertEqual(k["entry_date"], fig["termination_date"])
            self.assertEqual(second.cents(k["monthly"]), second.cents(fig["deferred_monthly"]))
            self.assertEqual(k["form"], fig["form"])

    def test_the_receipt_dated_by_registration_goes_to_the_reviewer(self):
        """H1 of the 2026-12-02 review: a 55th birthday after the last day and before the receipt, so the day received
        moves the printed earliest start; dated by the desk's registration fallback, the case goes to a person."""
        m = dict(record("VB100303"), dob="1971-10-15")
        route, _, k = self.assess(m, fields(m))
        self.assertEqual(route, "clean")                            # dated by the form: confirmed
        for receipt in ({"basis": "registration", "clock_settable": False}, {"basis": None, "clock_settable": False},
                        {"basis": "test clock", "clock_settable": False}):
            route, reasons, k = self.assess(m, fields(m), receipt=receipt)
            self.assertEqual(route, "review", receipt)
            self.assertEqual(k["straight_through"]["missing"], ["receipt_dated"], receipt)
            self.assertTrue(any("R85" in r for r in reasons), reasons)
        route, _, k = calc.assess(fields(m), m, RECEIVED, "form", None, None, (), None)      # no basis given at all
        self.assertEqual(route, "review")
        self.assertIn("receipt_dated", k["straight_through"]["missing"])

    def test_any_earlier_case_goes_to_the_reviewer(self):
        """M1: a case on the member in any state, closed included (a termination rejected to answer by hand)."""
        m = record("VB100303")
        for state in ("closed", "sent", "in_review"):
            route, reasons, k = self.assess(m, history=[{"id": 4, "state": state}])
            self.assertEqual(route, "review", state)
            self.assertEqual(k["straight_through"]["missing"], ["no_other_case"], state)

    def test_a_model_note_goes_to_the_reviewer(self):
        """M2: the model's note of a contradiction or a correction stops the case; so does a '?' in the subject."""
        m = record("VB100303")
        route, _, k = self.assess(m, fields(m, notes="the member contests the dismissal; hold any transfer"))
        self.assertEqual((route, k["straight_through"]["missing"]), ("review", ["no_note"]))
        route, _, k = self.assess(m, subject="Statement?")
        self.assertEqual(route, "review")
        self.assertIn("no_question", k["straight_through"]["missing"])

    def test_generated_questions_without_a_question_mark(self):
        """M2: term_heldout3's question faults, each written with a '?', rewritten without one. The '?' fallback then
        cannot stop them: read by the model as a question or as a note, the case goes to a person; read as neither, it
        would go out (the limit README states; no held-out fault was written that way)."""
        with open(os.path.join(ROOT, "labelled", "term_heldout3.json"), encoding="utf-8") as f:
            qs = [r for r in json.load(f)["requests"] if r["kind"] == "term_question"]
        self.assertEqual(len(qs), 4)
        for r in qs:
            m = record(r["member_no"])
            body = r["message"]["body"].replace(" ?", ".").replace("?", ".")
            self.assertNotIn("?", body)
            asked = next(line for line in r["message"]["body"].splitlines() if "?" in line).replace("?", ".").strip()
            x = fields(m, termination_date=r["request"]["termination_date"])
            for how in ({"member_questions": asked}, {"notes": "the member asks: " + asked}):
                route, reasons, k = self.assess(m, dict(x, **how), source=r["message"]["channel"],
                                                sender=r["message"].get("from"), text=body)
                self.assertEqual(route, "review", (r["id"], how))
            _, _, k = self.assess(m, x, source=r["message"]["channel"], sender=r["message"].get("from"), text=body)
            self.assertTrue(k is None or k["straight_through"]["checks"]["no_question"]["ok"], r["id"])

    def test_the_statement_as_mailed_is_checked(self):
        """M3: the statement rendered from the stored calculation, by the code that mails it, is read back line by line
        against the separate calculator: a statement whose rows are swapped, or a form not the record's, stops."""
        import termination_statement
        m = record("VB100303")
        real = termination_statement.render

        def swapped(c, page, money):
            k = dict(c["calc"], first_payment=c["calc"]["balance"], balance=c["calc"]["first_payment"])
            return real(dict(c, calc=k), page, money)

        def limit_for_pension(c, page, money):
            return real(dict(c, calc=dict(c["calc"], deferred_annual=c["calc"]["limit_8517"])), page, money)
        for what, fn in (("first payment and balance swapped", swapped),
                         ("the s. 8517 limit printed as the pension", limit_for_pension)):
            with mock.patch.object(termination_statement, "render", fn):
                route, reasons, k = self.assess(m)
            self.assertEqual(route, "review", what)
            self.assertEqual(k["straight_through"]["missing"], ["statement_as_mailed"], what)
        real_assess = termination.assess

        def other_form(*a, **kw):
            k, r = real_assess(*a, **kw)
            k["form"] = "G060" if k["form"] == "JS60" else "JS60"
            return k, r
        with mock.patch.object(termination, "assess", other_form):
            route, reasons, k = self.assess(m)
        self.assertEqual(route, "review")
        self.assertIn("form", [d["figure"] for d in k["second_calculator"]["differences"]])

    def test_each_confirmation_holds_by_itself(self):
        """L1: with R83 off (no double cover from the desk's own reasons), each fact missing still sends the case to
        a person, named by its own check."""
        m = record("VB100303")
        email = "Hello. My last day of employment was 2026-06-02. Member number VB100303, born 1974-07-15."
        cases = {"last_day": dict(x=fields(m, termination_date="2026-06-03")),
                 "no_question": dict(x=fields(m, member_questions="Is it indexed")),
                 "no_other_case": dict(history=[{"id": 3, "state": "closed"}]),
                 "identity": dict(x=fields(m), source="email", sender="x@elsewhere.test", text=email)}
        with mock.patch.object(readings, "NO_DESK_REASON", False):
            for name, kw in cases.items():
                route, _, k = self.assess(m, **kw)
                self.assertEqual(route, "review", name)
                self.assertIn(name, k["straight_through"]["missing"], name)

    def test_each_missing_fact_goes_to_the_reviewer(self):
        m = record("VB100303")
        email = "Hello. My last day of employment was 2026-06-02. Member number VB100303, born 1974-07-15."
        cases = {
            "no record": (dict(m, employment_last_day=None), None, "form", None, None),
            "another last day": (m, fields(m, termination_date="2026-06-03"), "form", None, None),
            "surname": (m, fields(m, surname="Roi"), "form", None, None),
            "date of birth": (m, fields(m, date_of_birth="1974-07-16"), "form", None, None),
            "sender": (m, fields(m), "email", "x@elsewhere.test", email),
            "spouse": (m, fields(m, has_spouse="no"), "form", None, None),
            "earnings open": (dict(m, year_end={y: v for y, v in m["year_end"].items() if y != "2025"}), None, "form",
                              None, None),
            "year-end not read": (dict(m, year_end=None), None, "form", None, None),
            "question": (m, fields(m, member_questions="Is it indexed?"), "form", None, None),
            "question mark": (m, None, "form", None, "Is it indexed?"),
        }
        for what, (mm, x, source, sender, text) in cases.items():
            route, reasons, k = self.assess(mm, x, source, sender or (mm.get("email") if source == "email" else None),
                                            text)
            self.assertEqual(route, "review", what)
            self.assertTrue(reasons, what)
        route, reasons, _ = self.assess(m, others=[{"id": 9, "state": "in_review"}])
        self.assertEqual(route, "review")
        self.assertTrue(any("#9" in r for r in reasons))

    def test_a_reason_of_the_termination_path(self):
        route, reasons, k = self.assess(record("VB100313"))           # s. 8517 limit inside the range
        self.assertEqual(route, "review")
        self.assertTrue(any("8517" in r for r in reasons))
        self.assertTrue(k["second_calculator"]["agree"])            # the calculators agree; the reason alone stops it

    def test_past_the_cutoff(self):
        def past(x):
            nrd = termination.normal_retirement_date(date.fromisoformat(x["dob"]))
            last = date.fromisoformat(x["employment_last_day"])
            return termination.transfer_cutoff(nrd) < last and termination.shift(last, 12) < nrd
        m = next(record(n) for n, x in sorted(members().items())
                 if x.get("employment_last_day") and int(n[2:]) > 100300 and past(x))
        route, reasons, k = self.assess(m)
        self.assertEqual(route, "review")
        self.assertTrue(k.get("immediate"))
        self.assertEqual(k["second_calculator"]["differences"], [])  # every option equal; the reasons stop it
        self.assertTrue(any("58(5)(g)" in r for r in reasons))


@unittest.skipUnless(WORKBOOK, "the CIA workbook is absent: mutants not run")
class Mutants(unittest.TestCase):
    """Each mutant must send a case that goes straight through to the reviewer."""

    def setUp(self):
        self.m = record("VB100303")
        route, _, self.k = calc.assess(fields(self.m), self.m, RECEIVED, "form", None, None, (), None, receipt=FORM,
                                       history=[])
        self.assertEqual(route, "clean")                              # the case is clean before the mutant

    def assess(self):
        return calc.assess(fields(self.m), self.m, RECEIVED, "form", None, None, (), None, receipt=FORM, history=[])

    def test_one_cent_in_the_desk(self):
        real = termination.assess
        for figure in ("low", "high", "deferred_monthly", "limit_8517"):
            def cent_more(*a, **kw):
                k, r = real(*a, **kw)
                k[figure] = round(k[figure] + 0.01, 2)
                return k, r
            with mock.patch.object(termination, "assess", cent_more):
                route, reasons, k = self.assess()
            self.assertEqual(route, "review", figure)
            self.assertIn(figure, [d["figure"] for d in k["second_calculator"]["differences"]])
            self.assertTrue(any(f"differ on {figure}" in r for r in reasons), figure)

    def test_one_cent_in_the_separate_calculator(self):
        """A copy of verify/ whose termination.py adds a cent to one printed figure (its own code, run in its own
        process as at run time)."""
        for figure, path in (("high", ("value", "high")), ("deferred_annual", ("deferred_annual_cents",)),
                             ("balance low", ("s143", "balance_low"))):
            with tempfile.TemporaryDirectory() as d:
                vd = os.path.join(d, "verify")
                shutil.copytree(os.path.join(ROOT, "verify"), vd, ignore=shutil.ignore_patterns("__pycache__", "test_*"))
                for sub in ("rules", "plan"):
                    shutil.copytree(os.path.join(ROOT, sub), os.path.join(d, sub))
                with open(os.path.join(vd, "termination.py"), "a", encoding="utf-8") as f:
                    f.write("\n\n_real = expected_termination\n\n\ndef expected_termination(*a, **kw):\n"
                            "    out = _real(*a, **kw)\n    d = out\n"
                            f"    for p in {list(path[:-1])!r}:\n        d = d[p]\n"
                            f"    d[{path[-1]!r}] = str(Decimal(d[{path[-1]!r}]) + Decimal('0.01'))\n    return out\n")
                with mock.patch.object(second, "VERIFY_DIR", vd):
                    route, reasons, k = self.assess()
            self.assertEqual(route, "review", figure)
            self.assertEqual([x["figure"] for x in k["second_calculator"]["differences"]], [figure])

    def test_each_check_dropped(self):
        for fn in straight.CHECKS:
            with mock.patch.object(straight, "CHECKS", tuple(c for c in straight.CHECKS if c is not fn)):
                route, reasons, k = self.assess()
            self.assertEqual(route, "review", fn.__name__)
            self.assertEqual(k["straight_through"]["missing"], [fn.__name__])

    def test_the_separate_calculator_absent(self):
        with mock.patch.object(second, "VERIFY_DIR", "/nonexistent-verify"):
            route, reasons, k = self.assess()
        self.assertEqual(route, "review")
        self.assertFalse(k["second_calculator"]["ran"])

    def test_the_desk_is_not_importable_there(self):
        """In the separate calculator's process, the desk's modules cannot be imported: a stand-in calculator tries."""
        with tempfile.TemporaryDirectory() as d:
            with open(os.path.join(d, "termination.py"), "w", encoding="utf-8") as f:
                f.write("def expected_termination(*a, **kw):\n    out = {}\n"
                        "    for name in ('calc', 'desk', 'straight', 'second', 'statutes'):\n"
                        "        try:\n            __import__(name)\n            out[name] = True\n"
                        "        except ImportError:\n            out[name] = False\n    return out\n")
            with mock.patch.object(second, "VERIFY_DIR", d):
                o, err = second.run(self.m, date(2026, 6, 2), RECEIVED, "form")
        self.assertIsNone(err)
        self.assertEqual(o, {"calc": False, "desk": False, "straight": False, "second": False, "statutes": False})


class DeskGate(unittest.TestCase):
    """The desk around the gate: the entry refusal, the reconciliation behind a trusted run, the member's earlier
    cases (any state, the number matched without regard to case or spaces), the receipt's basis passed to the gate, and
    the separate calculator run outside the desk's lock."""

    def setUp(self):
        import desk
        self.desk = desk
        self.tmp = tempfile.TemporaryDirectory()
        self.saved = desk.DB
        desk.DB = os.path.join(self.tmp.name, "desk.sqlite")
        desk.init()

    def tearDown(self):
        self.desk.DB = self.saved
        self.tmp.cleanup()

    def post(self, path, body=None):
        h = self.desk.H.__new__(self.desk.H)
        data = json.dumps(body or {}).encode()
        h.path, h.headers, h.rfile, h.got = path, {"Content-Type": "application/json", "Content-Length": len(data)}, \
            __import__("io").BytesIO(data), {}
        h.out = lambda status, b, ctype="application/json": h.got.update(status=status, body=b)
        h.html = lambda status, title, b: h.got.update(status=status, body=b)
        h.do_POST()
        return h.got["status"], h.got["body"]

    NO_RECORD = object()            # a case whose lookup found no record: its member column is empty

    def case(self, state, route, k, member_no="VB100303", extracted_no=None, received_from="form", member=None,
             extracted=None, subject=None):
        con = self.desk.db()
        n = con.execute("SELECT count(*) FROM cases").fetchone()[0]
        cur = con.execute(
            "INSERT INTO cases (request_id, ref, source, sender, subject, text, received, received_from, state, route, "
            "member, extracted, calc, created, updated) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
            (f"r-{n}", f"ST-{n:016d}", "form", None, subject, "", "2026-12-02", received_from, state, route,
             None if member is self.NO_RECORD else json.dumps(member or {"member_no": member_no}),
             json.dumps(extracted or {"request_type": "termination", "member_no": extracted_no or member_no}),
             json.dumps(k), "2026-12-02T15:00:00Z", "2026-12-02T15:00:00Z"))
        con.commit()
        return cur.lastrowid

    def fresh(self):
        """A new, empty desk database: no earlier case on anyone."""
        self.n_fresh = getattr(self, "n_fresh", 0) + 1
        self.desk.DB = os.path.join(self.tmp.name, f"fresh-{self.n_fresh}.sqlite")
        self.desk.init()

    GOOD = {"kind": "termination",
            "straight_through": {"clean": True, "missing": [], "checks": {n: {"ok": True} for n in REQUIRED}},
            "second_calculator": {"ran": True, "agree": True, "compared": 35, "expected": 35, "differences": [],
                                  "reasons": []}}

    def test_entry_refused_without_the_gate(self):
        for k in ({"kind": "termination"},
                  dict(self.GOOD, straight_through=dict(self.GOOD["straight_through"], missing=["no_note"])),
                  dict(self.GOOD, second_calculator=dict(self.GOOD["second_calculator"], compared=34)),
                  dict(self.GOOD, straight_through={"clean": True, "missing": [],
                                                    "checks": {n: {"ok": True} for n in REQUIRED[:-1]}})):
            cid = self.case("assessed", "clean", k)
            status, body = self.post(f"/cases/{cid}/entered", {"legacy_no": "T-000001"})
            self.assertEqual(status, 409, k)
        cid = self.case("assessed", "clean", self.GOOD)
        status, body = self.post(f"/cases/{cid}/entered", {"legacy_no": "T-000002"})
        self.assertEqual(status, 200, body)

    def test_reconciliation_lists_a_termination_without_its_gate(self):
        good = self.case("sent", "clean", self.GOOD)
        ok, rep = self.desk.reconcile_straight_through()
        self.assertTrue(ok, rep)
        bad = self.case("sent", "clean", dict(self.GOOD, straight_through={"clean": True, "missing": [], "checks": {}}))
        unchecked = self.case("in_review", "review", {"kind": "termination"})
        ok, rep = self.desk.reconcile_straight_through()
        self.assertFalse(ok)
        self.assertEqual(rep["clean_without_gate"], [bad])
        self.assertEqual(rep["without_second_calculator"], [unchecked])
        self.assertNotIn(good, rep["clean_without_gate"])

    def test_the_members_earlier_cases_in_any_state(self):
        # the closed case's lookup found no record: only the number the model read, "vb 100303", ties it to the member
        closed = self.case("closed", "review", {"kind": "termination"}, extracted_no="vb 100303", member=self.NO_RECORD)
        spaced = self.case("in_review", "review", {"kind": "termination"}, member={"member_no": " Vb100303"},
                           extracted_no="VB 100 303")
        sent = self.case("sent", "clean", {"kind": "election"}, member_no="VB100303")
        other = self.case("sent", "clean", {"kind": "termination"}, member_no="VB100999")
        new = self.case("looked_up", None, {}, member_no="VB100303")
        hist = self.desk.history(self.desk.get(new))
        self.assertEqual(sorted(h["id"] for h in hist), sorted([closed, spaced, sent]))
        self.assertNotIn(other, [h["id"] for h in hist])
        # the new case's own number read in lower case with a space finds them too
        self.desk.update(new, member=None, extracted={"request_type": "termination", "member_no": "vb 100303"}).commit()
        self.assertEqual(sorted(h["id"] for h in self.desk.history(self.desk.get(new))), sorted([closed, spaced, sent]))

    @unittest.skipUnless(WORKBOOK, "the CIA workbook is absent")
    def test_the_desk_passes_the_receipt_basis_and_the_subject(self):
        m = record("VB100303")
        x = dict(fields(m), language="en")
        seen = {}
        real = straight.decide

        def spy(f):
            seen.update(receipt=f["receipt"], history=f["history"], subject=f["subject"])
            return real(f)
        for basis, subject, route, missing in (("form", "Termination", "clean", []),
                                               ("registration", "Termination", "review", ["receipt_dated"]),
                                               ("form", "My statement?", "review", ["no_question"])):
            self.fresh()                                   # no earlier case on the member
            cid = self.case("looked_up", None, None, received_from=basis, member=m, extracted=x, subject=subject)
            with mock.patch.object(straight, "decide", spy):
                got = self.desk.assess_case(self.desk.get(cid))
            self.assertEqual((seen["receipt"]["basis"], seen["subject"], seen["history"]), (basis, subject, []))
            self.assertEqual((got[0], got[2]["straight_through"]["missing"]), (route, missing), (basis, subject))

    @unittest.skipUnless(WORKBOOK, "the CIA workbook is absent")
    def test_a_case_registered_during_the_check_is_seen(self):
        """N3: the check runs outside the lock; a case on the same member registered while the separate calculator
        runs must still stop this one (the result is checked again under the lock)."""
        m = record("VB100303")
        cid = self.case("looked_up", None, None, member=m, extracted=dict(fields(m), language="en"))
        calls, real = [], second.run

        def meanwhile(*a, **kw):
            calls.append(1)
            if len(calls) == 1:
                self.case("read", None, {}, member=self.NO_RECORD, extracted_no="VB100303")
            return real(*a, **kw)
        with mock.patch.object(second, "run", meanwhile):
            status, body = self.post(f"/cases/{cid}/assess", {})
        self.assertEqual(status, 200, body)
        self.assertEqual(len(calls), 2)                             # checked again under the lock
        c = self.desk.get(cid)
        self.assertEqual(c["route"], "review")
        self.assertIn("no_other_case", c["calc"]["straight_through"]["missing"])   # (and a "possible duplicate" reason)

    @unittest.skipUnless(WORKBOOK, "the CIA workbook is absent")
    def test_a_case_changed_during_the_check_is_checked_again(self):
        m = record("VB100303")
        cid = self.case("looked_up", None, None, member=m, extracted=dict(fields(m), language="en"))
        calls, real = [], second.run

        def meanwhile(*a, **kw):
            calls.append(1)
            if len(calls) == 1:                                     # the case is written while it is checked
                con = self.desk.db()
                con.execute("UPDATE cases SET updated='2026-12-02T15:00:09Z' WHERE id=?", (cid,))
                con.commit()
            return real(*a, **kw)
        with mock.patch.object(second, "run", meanwhile):
            status, body = self.post(f"/cases/{cid}/assess", {})
        self.assertEqual(status, 200, body)
        self.assertEqual(len(calls), 2)
        self.assertEqual(self.desk.get(cid)["route"], "clean")

    @unittest.skipUnless(WORKBOOK, "the CIA workbook is absent")
    def test_the_separate_calculator_runs_outside_the_lock(self):
        """L6: a hung separate calculator must not hold the desk's lock (every request waits on it)."""
        m = record("VB100303")
        cid = self.case("looked_up", None, None, member=m, extracted=dict(fields(m), language="en"))
        held = []
        real = second.run

        def spy(*a, **kw):
            held.append(self.desk.LOCK._is_owned())
            return real(*a, **kw)
        with mock.patch.object(second, "run", spy):
            status, body = self.post(f"/cases/{cid}/assess", {})
        self.assertEqual(status, 200, body)
        self.assertEqual(held, [False])
        self.assertEqual(self.desk.get(cid)["route"], "clean")


@unittest.skipUnless(WORKBOOK, "the CIA workbook is absent: the golden statements not checked")
class GoldenTerminationStatement(unittest.TestCase):
    """The termination statement as mailed, byte for byte (tests/golden/termination-statement-*.html, written by this
    branch's desk code on 2026-12-02 for VB100303 and pinned here), and each of its printed figures read back against the
    separate calculator's figures for the same case, stored beside it (printed.check)."""

    def test_golden(self):
        import desk
        import printed
        for lang in ("fr", "en"):
            with open(os.path.join(ROOT, "tests", "golden", f"termination-statement-{lang}.json"), encoding="utf-8") as f:
                c = json.load(f)
            with open(os.path.join(ROOT, "tests", "golden", f"termination-statement-{lang}.html"), encoding="utf-8") as f:
                want = f.read()
            self.assertEqual(desk.statement(copy.deepcopy(c)), want, lang)
            problems = printed.check(want, c["calc"]["second_calculator"]["figures"], c["member"],
                                     termination.plan_data())
            self.assertEqual(problems, [], lang)
            # a printed figure moved by a cent in the mailed text is found
            import termination_statement
            fmt = termination_statement.french(desk.money) if lang == "fr" else desk.money
            low = float(c["calc"]["second_calculator"]["figures"]["first_payment low"])
            moved = want.replace(fmt(low), fmt(round(low + 0.01, 2)), 1)
            self.assertNotEqual(moved, want)
            self.assertTrue(printed.check(moved, c["calc"]["second_calculator"]["figures"], c["member"],
                                          termination.plan_data()), lang)


if __name__ == "__main__":
    unittest.main()
