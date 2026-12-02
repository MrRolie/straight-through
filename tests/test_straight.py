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
         "others": [], "reasons": [],
         "calc": {"fae_years": [2023, 2024, 2025], "fae_months": [12, 12, 12],
                  "second_calculator": {"ran": True, "agree": True, "compared": 40, "differences": [], "reasons": []}}}
    f.update(kw)
    return f


class EachReading(unittest.TestCase):
    """One check at a time: confirmed on the facts above, not confirmed on each change."""

    def check(self, fn, ok, **kw):
        got, note = fn(facts(**kw))
        self.assertIs(got, ok, note)
        return note

    def test_all_confirmed(self):
        rec = straight.decide(facts())
        self.assertTrue(rec["clean"], rec)
        self.assertEqual(rec["missing"], [])
        self.assertEqual(set(rec["checks"]), set(straight.REQUIRED))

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
        note = self.check(straight.no_other_case, False, others=[{"id": 7, "state": "in_review"}])
        self.assertIn("#7", note)

    def test_r83_no_reason(self):
        self.check(straight.no_reason, True)
        self.check(straight.no_reason, False, reasons=["the ITR s. 8517 limit lies inside the value range"])

    def test_r84_calculators_agree(self):
        f = facts()
        rec = f["calc"]["second_calculator"]
        self.check(straight.calculators_agree, True)
        for bad in ({"ran": False}, {"agree": False, "differences": [{"figure": "low"}]},
                    {"agree": False, "reasons": ["inner corner outside"]}):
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
         "cash_above_limit": [0.0, 9372.15], "refund_threshold": 14920.0, "refund": "no"}
    O = {"termination_date": "2026-08-14", "valuation_date": "2026-08-14", "statement_due": "2027-01-31",
         "transfer_right": True, "normal_retirement_date": "2040-04-01", "transfer_cutoff": "2030-04-01",
         "service_months": 200, "fae_years": [2023, 2024, 2025], "fae_cents": "61000.00",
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
        difference named for that figure; removed from the separate calculator's side, likewise."""
        for name, a, b, norm in second.pairs(self.K, self.O):
            got = second.compare(*self.moved(name))
            self.assertFalse(got["agree"], name)
            self.assertIn(name, [d["figure"] for d in got["differences"]], name)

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

    def assess(self, m, x=None, source="form", sender=None, text=None, others=()):
        x = x or fields(m)
        return calc.assess(x, m, RECEIVED, source, sender, text if source == "email" else None, others, text)

    def test_straight_through(self):
        for no in ("VB100303", "VB100387"):                     # with and without a spouse
            m = record(no)
            route, reasons, k = self.assess(m)
            self.assertEqual((route, reasons), ("clean", []), no)
            self.assertTrue(k["second_calculator"]["agree"])
            self.assertEqual(k["second_calculator"]["compared"], 33)          # every printed figure and date
            self.assertIn("both calculators agree", k["sent_by"])
            self.assertTrue(all(v["ok"] for v in k["straight_through"]["checks"].values()))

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
        route, _, self.k = calc.assess(fields(self.m), self.m, RECEIVED, "form", None, None, (), None)
        self.assertEqual(route, "clean")                              # the case is clean before the mutant

    def assess(self):
        return calc.assess(fields(self.m), self.m, RECEIVED, "form", None, None, (), None)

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


if __name__ == "__main__":
    unittest.main()
