"""The year-end recompute of an estimated retirement pension (plan 2.4, R30; readings R31 to R36, UNREVIEWED;
docs/worked-examples.md, "Year-end recompute").

- The generator: members 1 to 500 exactly as before, and the payroll's year-end file (FICTIONAL).
- The desk against the separate calculator (verify/recompute.py) on a spread of generated cases, and the same
  comparison failing on two mutants of the desk.
- The desk's case: opened once, waiting for the final figure, confirmed, sent to the reviewer, the alert, the
  reconciliation, the clock; each reading changed in its one place.
- The old system's year-end screens.
Needs no CIA workbook: the spread leaves the legal checks out (they are tested in test_statutes.py and run in the
desk's own flow tests below, which skip their outcome when the workbook is absent)."""
import hashlib
import http.cookiejar
import io
import json
import os
import subprocess
import sys
import tempfile
import threading
import unittest
import urllib.parse
import urllib.request
from datetime import date, datetime, timezone
from decimal import Decimal
from unittest import mock

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
os.environ.setdefault("FIGURES", os.path.join(ROOT, "rules", "figures.json"))
os.environ.setdefault("RULES", os.path.join(ROOT, "rules"))
os.environ.setdefault("PLAN_DATA", os.path.join(ROOT, "plan", "plan-data.json"))
sys.path.insert(0, os.path.join(ROOT, "services", "desk"))
sys.path.append(os.path.join(ROOT, "verify"))      # last: verify/ has a termination.py and a recompute.py too
import calc  # noqa: E402
import readings  # noqa: E402
import recompute as desk_recompute  # noqa: E402
import importlib.util  # noqa: E402

_spec = importlib.util.spec_from_file_location("verify_recompute", os.path.join(ROOT, "verify", "recompute.py"))
verify = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(verify)

# sha256 of members/generate.py's output at 86e79c9 (before the year-end file), seed 20261125, 500 members
MEMBERS_SHA256 = "e4a99c6135588ad4684861f40e7031a52f70f3ec1e9ef550462de20fe2a6bcd0"
_GEN = {}


def generated():
    if not _GEN:
        with tempfile.TemporaryDirectory() as d:
            out = os.path.join(d, "m.json")
            subprocess.run([sys.executable, "-I", os.path.join(ROOT, "members", "generate.py"), "--out", out], check=True)
            with open(out, encoding="utf-8") as f:
                _GEN["raw"] = json.load(f)
    return _GEN["raw"]


def members():
    return {m["member_no"]: m for m in generated()["members"]}


def payroll():
    return generated()["payroll_year_end"]["members"]


class Generator(unittest.TestCase):
    def test_members_unchanged(self):
        """Members 1 to 500 are byte-for-byte what the generator gave before the year-end file was added."""
        g = dict(generated())
        g.pop("payroll_year_end")
        blob = json.dumps(g, ensure_ascii=False, indent=1).encode()
        self.assertEqual(hashlib.sha256(blob).hexdigest(), MEMBERS_SHA256)

    def test_year_end_file(self):
        """Every kind is there: paid the rate, more (a raise paid back), less (unpaid leave), a bonus beside an
        unchanged base salary, and members missing from the file."""
        p, ms = generated()["payroll_year_end"], members()
        self.assertTrue(p["_fictional"].startswith("FICTIONAL"))
        self.assertEqual((p["year"], p["last_pay"]), (2026, "2026-12-24"))
        kinds = {"same": 0, "higher": 0, "lower": 0, "bonus": 0, "missing": 0}
        for no, m in ms.items():
            r = p["members"].get(no)
            if r is None:
                kinds["missing"] += 1
                continue
            d = Decimal(str(r["base_paid"])) - Decimal(str(m["earnings"]["2026"]))
            kinds["same" if d == 0 else "higher" if d > 0 else "lower"] += 1
            if r["bonus"]:
                kinds["bonus"] += 1
                self.assertEqual(d, 0, f"{no}: a bonus is paid outside base salary (plan 2.3)")
        self.assertTrue(all(kinds.values()), kinds)


# ---------- the desk's recompute, called as the desk calls it ----------

def original(m, ret, received=date(2026, 11, 20)):
    """A sent retirement case for member m: its calculation as the desk made it, with the estimated years."""
    k, _ = calc.calculate(m, ret)
    k["estimated_years"] = [y for y in k["fae_years"] if y >= received.year]
    return {"id": 1, "state": "sent", "member": m, "calc": k, "legacy_no": "R-000001", "ref": "ST-0000000000000001"}


def now_member(m, final, bonus=0.0, mark=True):
    """The record read at the recompute: the year closed in the old system (F8 shows the base salary paid; F10 the
    final mark, the bonus apart)."""
    if final is None:
        return dict(m, year_end={})
    return dict(m, earnings=dict(m["earnings"], **{"2026": final}),
                year_end={"2026": {"base_paid": final, "bonus": bonus, "last_pay": "2026-12-24", "final": True}}
                if mark else {})


def desk_side(m, ret, entry, day):
    """recompute.assess as the desk calls it, the legal checks left out (they do not change the amounts)."""
    orig = original(m, ret)
    x = {"request_type": "recompute", "purpose": "recompute", "case_ref": orig["ref"]}
    ctx = {"original": orig, "mailed": date(2026, 11, 20)}
    with mock.patch.object(calc, "legal_checks", lambda *a: []):
        return desk_recompute.assess(x, now_member(m, entry["base_paid"], entry["bonus"]), day, [], ctx)


RETS, DAYS = (date(2027, 1, 1), date(2027, 6, 1)), (date(2027, 1, 20), date(2027, 8, 31))


def compare(limit=None):
    """Desk and separate calculator on every generated member in the payroll file, two retirement dates and two
    recompute days. Returns (cases, differences, counts)."""
    cases, diffs, counts = 0, [], {"changed": 0, "lower": 0, "higher": 0, "unchanged": 0, "arrears": 0, "offset": 0,
                                   "before_start": 0}
    for no, m in list(members().items())[:limit]:
        entry = payroll().get(no)
        if entry is None:
            continue
        for ret in RETS:
            for day in DAYS:
                v = verify.expected_recompute(m, ret.isoformat(), {"2026": entry}, day.isoformat())
                if not v["eligible"]:
                    continue
                cases += 1
                route, reasons, k = desk_side(m, ret, entry, day)
                got = {"estimate_monthly": k["original"]["monthly"], "revised_monthly": k["monthly"],
                       "revised_annual": k["annual"], "changed": k["changed"], "direction": k["direction"],
                       "monthly_difference": k["monthly_difference"], "payments_at_estimate": k["payments_at_estimate"],
                       "adjustment": k["adjustment"], "offset": k["offset"]}
                want = {"estimate_monthly": float(v["estimate_monthly"]), "revised_monthly": float(v["revised_monthly"]),
                        "revised_annual": float(v["revised_annual"]), "changed": v["changed"],
                        "direction": v["direction"], "monthly_difference": float(v["monthly_difference"]),
                        "payments_at_estimate": v["payments_at_estimate"], "adjustment": float(v["adjustment"]),
                        "offset": None if v["offset"] is None else {"per_payment": float(v["offset"]["per_payment"]),
                                                                   "payments": v["offset"]["payments"],
                                                                   "last": float(v["offset"]["last"])}}
                if got != want:
                    diffs.append((no, ret, day, {f: (got[f], want[f]) for f in got if got[f] != want[f]}))
                counts["changed" if v["changed"] else "unchanged"] += 1
                if v["changed"]:
                    counts[v["direction"]] += 1
                    counts["arrears" if Decimal(v["adjustment"]) > 0 else "offset" if v["offset"] else
                           "before_start"] += 1
    return cases, diffs, counts


class AgreesWithTheSeparateCalculator(unittest.TestCase):
    def test_agree(self):
        cases, diffs, counts = compare()
        print(f"\nrecompute agreement: {cases} cases, {len(diffs)} differences, {counts}", file=sys.stderr)
        self.assertEqual(diffs[:5], [])
        self.assertGreater(cases, 1000)
        for k in ("lower", "higher", "unchanged", "arrears", "offset", "before_start"):
            self.assertGreater(counts[k], 20, k)

    def test_a_desk_that_keeps_the_estimate_disagrees(self):
        """Mutant: the desk recomputes with the 2026 salary on record (the estimate), never the final figure."""
        real, ms = calc.calculate, members()

        def mutant(member, ret):
            rate = ms[member["member_no"]]["earnings"]["2026"]
            return real(dict(member, earnings=dict(member["earnings"], **{"2026": rate})), ret)
        with mock.patch.object(calc, "calculate", mutant):
            cases, diffs, _ = compare(limit=120)
        self.assertGreater(len(diffs), 10, "the comparison must fail on this mutant")

    def test_a_desk_that_counts_the_bonus_disagrees(self):
        """Mutant: the desk adds the bonus to the base salary paid (plan 2.3 says it does not count)."""
        real = desk_recompute.finals_of

        def mutant(member, years):
            out, missing = real(member, years)
            return {y: dict(f, base_paid=f["base_paid"] + (f.get("bonus") or 0)) for y, f in out.items()}, missing
        with mock.patch.object(desk_recompute, "finals_of", mutant):
            cases, diffs, _ = compare(limit=120)
        self.assertGreater(len(diffs), 10, "the comparison must fail on this mutant")

    def test_a_calculator_that_counts_from_the_next_month_disagrees(self):
        """Mutant on the calculator's side: payments counted from the month after the retirement date."""
        real = verify.payments
        with mock.patch.object(verify, "payments", lambda start, day: max(0, real(start, day) - 1)):
            cases, diffs, _ = compare(limit=120)
        self.assertGreater(len(diffs), 10)


class HandWorked(unittest.TestCase):
    """docs/worked-examples.md, "Year-end recompute", example R: an invented member, born 1962-01-15, joined
    1990-01-01, retiring 2027-01-01 (444 months, 64 years 11 months: unreduced), earnings 60,000 (2024), 62,000
    (2025) and the 2026 salary on record 64,000; the year-end file says 61,000 paid. FAE 62,000 -> 61,000, both below
    the Average YMPE 71,466.67, so 444/12 x 1.3% x FAE: 29,822.00 -> 29,341.00 a year, 2,485.17 -> 2,445.08 a month.
    Recomputed on 2027-01-20, one payment was made at the estimate: 40.09 overpaid, recovered within s. 163.1 by one
    reduction of 40.09 (the limit, 25% of 2,445.08, is 611.27)."""
    M = {"member_no": "VB1", "surname": "Roy", "dob": "1962-01-15", "joined": "1990-01-01", "sex": "F", "spouse": None,
         "email": "a@b.test", "lang": "en", "given": "Annie",
         "earnings": {"2024": 60000.0, "2025": 62000.0, "2026": 64000.0}}

    def test_desk(self):
        route, reasons, k = desk_side(self.M, date(2027, 1, 1), {"base_paid": 61000.0, "bonus": 0.0}, date(2027, 1, 20))
        self.assertEqual((k["original"]["monthly"], k["original"]["annual"]), (2485.17, 29822.0))
        self.assertEqual((k["monthly"], k["annual"]), (2445.08, 29341.0))
        self.assertEqual((k["changed"], k["direction"], k["monthly_difference"]), (True, "lower", -40.09))
        self.assertEqual((k["payments_at_estimate"], k["adjustment"]), (1, -40.09))
        self.assertEqual(k["offset"], {"per_payment": 611.27, "payments": 1, "last": 40.09})
        self.assertEqual(route, "review")                                    # R34: a lower amount
        self.assertTrue(any("lower amount" in r and "2,445.08" in r and "2,485.17" in r for r in reasons), reasons)

    def test_calculator(self):
        v = verify.expected_recompute(self.M, "2027-01-01", {"2026": {"base_paid": 61000.0, "bonus": 0.0}}, "2027-01-20")
        self.assertEqual((v["estimate_monthly"], v["revised_monthly"], v["adjustment"]), ("2485.17", "2445.08", "-40.09"))
        self.assertEqual(v["offset"], {"per_payment": "611.27", "payments": 1, "last": "40.09"})


class Readings(unittest.TestCase):
    """Each reading is one setting in readings.py; changing it changes the outcome."""
    M = HandWorked.M

    def run_case(self, final, day=date(2027, 1, 20), bonus=0.0, mark=True, ret=date(2027, 1, 1)):
        orig = original(self.M, ret)
        x = {"request_type": "recompute", "purpose": "recompute", "case_ref": orig["ref"]}
        with mock.patch.object(calc, "legal_checks", lambda *a: []):
            return desk_recompute.assess(x, now_member(self.M, final, bonus, mark), day, [],
                                         {"original": orig, "mailed": date(2026, 11, 20)})

    def test_r31_waits_for_the_final_mark(self):
        route, _, k = self.run_case(61000.0, mark=False)
        self.assertEqual((route, k["waiting_for"], k["overdue_on"]), ("wait", [2026], "2027-02-15"))

    def test_r31_fixed_date(self):
        with mock.patch.object(readings, "YEAR_CLOSED_BY", "fixed_date"):
            self.assertFalse(desk_recompute.due([2026], date(2027, 1, 30)))
            self.assertTrue(desk_recompute.due([2026], date(2027, 1, 31)))
            route, _, k = self.run_case(61000.0, mark=False, day=date(2027, 2, 1))   # the figure on record, no mark
        self.assertEqual((route, k["monthly"]), ("review", 2445.08))

    def test_r32_unchanged(self):
        self.assertEqual(self.run_case(64000.0)[0], "confirm")
        with mock.patch.object(readings, "CONFIRM_UNCHANGED_BY_MAIL", False):
            self.assertEqual(self.run_case(64000.0)[0], "confirmed")

    def test_r33_next_payment(self):
        with mock.patch.object(readings, "ADJUST_FROM", "next_payment"):
            _, _, k = self.run_case(61000.0)
        self.assertEqual((k["payments_at_estimate"], k["adjustment"], k["offset"]), (0, 0.0, None))

    def test_r33_recovery_left_to_the_reviewer(self):
        with mock.patch.object(readings, "OVERPAYMENT_RECOVERY", "reviewer"):
            _, _, k = self.run_case(61000.0)
        self.assertEqual((k["adjustment"], k["offset"]), (-40.09, None))

    def test_r33_arrears_and_before_the_start(self):
        _, _, k = self.run_case(66000.0, day=date(2027, 3, 1))              # three payments: January to March
        self.assertEqual((k["payments_at_estimate"], k["monthly_difference"], k["adjustment"]), (3, 26.72, 80.16))
        _, _, k = self.run_case(66000.0, day=date(2027, 1, 20), ret=date(2027, 6, 1))
        self.assertEqual((k["payments_at_estimate"], k["adjustment"]), (0, 0.0))

    def test_r34(self):
        self.assertEqual(self.run_case(66000.0)[0], "review")
        with mock.patch.object(readings, "REVIEW_HIGHER", False):
            self.assertEqual(self.run_case(66000.0)[0], "clean")
            self.assertEqual(self.run_case(61000.0)[0], "review")            # lower still goes
        with mock.patch.object(readings, "REVIEW_LOWER", False):
            self.assertEqual(self.run_case(61000.0)[0], "clean")

    def test_r35_a_moved_fae_with_the_same_amounts_is_unchanged(self):
        route, _, k = self.run_case(64000.03)                                  # FAE moves by a cent
        self.assertEqual((route, k["changed"]), ("confirm", False))
        with mock.patch.object(readings, "UNCHANGED_COMPARES", ("monthly", "annual", "fae")):
            self.assertTrue(self.run_case(64000.03)[2]["changed"])

    def test_a_bonus_does_not_count(self):
        route, _, k = self.run_case(64000.0, bonus=5000.0)
        self.assertEqual((route, k["changed"], k["finals"]["2026"]["bonus"]), ("confirm", False, 5000.0))

    def test_record_changes_are_reasons_not_amounts(self):
        orig = original(self.M, date(2027, 1, 1))
        now = dict(now_member(self.M, 64000.0), earnings=dict(self.M["earnings"], **{"2025": 70000.0, "2026": 64000.0}))
        with mock.patch.object(calc, "legal_checks", lambda *a: []):
            route, reasons, k = desk_recompute.assess({"request_type": "recompute", "case_ref": orig["ref"]}, now,
                                                      date(2027, 1, 20), [], {"original": orig, "mailed": date(2026, 11, 20)})
        self.assertEqual((route, k["monthly"]), ("review", 2485.17))           # the statement's 2025, not the new one
        self.assertTrue(any("earnings for 2025 changed" in r for r in reasons), reasons)

    def test_screens_that_disagree_are_a_reason(self):
        now = now_member(self.M, 61000.0)
        now["earnings"]["2026"] = 64000.0                                      # F8 not updated, F10 final
        orig = original(self.M, date(2027, 1, 1))
        with mock.patch.object(calc, "legal_checks", lambda *a: []):
            route, reasons, k = desk_recompute.assess({"request_type": "recompute", "case_ref": orig["ref"]}, now,
                                                      date(2027, 1, 20), [], {"original": orig, "mailed": date(2026, 11, 20)})
        self.assertEqual((route, k["monthly"]), ("review", 2445.08))
        self.assertTrue(any("year-end screen" in r for r in reasons), reasons)


# ---------- the desk's case, step by step as n8n drives it ----------

class DeskFlow(unittest.TestCase):
    M = dict(HandWorked.M, member_no="VB100999", email="annie.roy.999@members.example.test")

    def setUp(self):
        import desk
        self.desk = desk
        self.tmp = tempfile.TemporaryDirectory()
        self.saved = desk.DB, desk.CLOCK_SETTABLE
        desk.DB = os.path.join(self.tmp.name, "desk.sqlite")
        desk.CLOCK_SETTABLE = True
        desk.init()
        self.legal = mock.patch.object(calc, "legal_checks", lambda *a: [])
        self.legal.start()

    def tearDown(self):
        self.legal.stop()
        self.desk.DB, self.desk.CLOCK_SETTABLE = self.saved
        self.tmp.cleanup()

    def post(self, path, body=None):
        h = self.desk.H.__new__(self.desk.H)
        data = json.dumps(body or {}).encode()
        h.path, h.headers, h.rfile, h.got = path, {"Content-Type": "application/json", "Content-Length": len(data)}, \
            io.BytesIO(data), {}
        h.out = lambda status, b, ctype="application/json": h.got.update(status=status, body=b)
        h.html = lambda status, title, b: h.got.update(status=status, body=b)
        h.do_POST()
        return h.got["status"], h.got["body"]

    def sent_retirement(self, member, ref="ST-00000000000000AA"):
        o = original(member, date(2027, 1, 1))
        x = {"request_type": "retirement", "member_no": member["member_no"], "surname": member["surname"],
             "date_of_birth": member["dob"], "requested_retirement_date": "2027-01-01", "has_spouse": "no",
             "member_questions": "a question answered with the statement", "language": "en"}
        con = self.desk.db()
        cur = con.execute("INSERT INTO cases (request_id, ref, source, sender, text, received, state, route, member, "
                          "extracted, calc, legacy_no, created, updated) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
                          (f"r-{ref}", ref, "form", member["email"], "", "2026-11-20", "sent", "clean",
                           json.dumps(member), json.dumps(x), json.dumps(o["calc"]), "R-000001",
                           "2026-11-20T15:00:00Z", "2026-11-20T15:00:00Z"))
        con.execute("INSERT INTO events VALUES (?,?,?,?)", (cur.lastrowid, "2026-11-20T15:00:00Z", "sent", ""))
        con.commit()
        return cur.lastrowid

    def drive(self, cid, member_now, ex="e1"):
        """start, read, look up, assess: as process-case does. Returns the case."""
        status, c = self.post(f"/cases/{cid}/start", {"execution_id": ex})
        if c["next_step"] == "read":
            self.assertEqual(self.post(f"/cases/{cid}/read", {})[0], 200)
        self.assertEqual(self.post(f"/cases/{cid}/member", {"status": 200, "body": member_now})[0], 200)
        status, c = self.post(f"/cases/{cid}/assess", {})
        self.assertEqual(status, 200)
        return c

    def test_unchanged_confirmed_and_mailed(self):
        oid = self.sent_retirement(self.M)
        before = self.desk.statement(self.desk.get(oid))
        self.post("/clock", {"today": "2026-12-31"})
        self.assertEqual(self.post("/recompute/scan")[1]["opened"], [])           # 2026 not over in Québec
        self.post("/clock", {"today": "2027-01-20"})
        ok, rep = self.desk.reconcile_recompute()
        self.assertEqual((ok, rep["due_without_recompute"]), (False, [oid]))      # due, and the scan has not run
        scan = self.post("/recompute/scan")[1]
        self.assertEqual(len(scan["opened"]), 1)
        rid = scan["opened"][0]
        self.assertEqual(self.post("/recompute/scan")[1]["process"], [])          # opened once
        self.assertTrue(self.desk.reconcile_recompute()[0])
        c = self.drive(rid, now_member(self.M, None))                             # no final mark yet
        self.assertEqual((c["state"], c["next_step"]), ("awaiting_final", "wait"))
        self.assertTrue(self.desk.reconcile_stalled(0)[0])                        # waiting is not stalled
        self.assertEqual(self.post("/recompute/scan")[1]["rechecked"], [rid])
        c = self.drive(rid, now_member(self.M, 64000.0, bonus=2500.0), ex="e2")
        self.assertEqual((c["state"], c["route"], c["next_step"], c["reasons"]), ("assessed", "confirm", "send", []))
        self.assertIsNone(c["extracted"]["member_questions"])                     # answered with the statement
        status, mail = self.post(f"/cases/{rid}/mailing", {})
        self.assertEqual((status, mail["subject"], mail["filename"]), (200, "Confirmation of your pension",
                                                                       f"confirmation-{rid}.pdf"))
        doc = self.desk.statement(self.desk.get(rid))
        for s in ("Confirmation of your pension", "2,485.17 $ a month", "the estimate is confirmed",
                  "a bonus of 2,500.00 $ was paid outside base salary: it does not count (2.3)"):
            self.assertIn(s, doc)
        self.assertEqual(self.post(f"/cases/{rid}/sent", {"to": self.M["email"]})[0], 200)
        e = self.desk.get(oid)["estimate"]
        self.assertEqual((e["recompute_case"], e["state"], e["changed"]), (rid, "sent", False))
        self.assertEqual(self.desk.statement(self.desk.get(oid)), before)         # the mailed statement is untouched

    def test_changed_to_the_reviewer_then_entered_and_mailed(self):
        oid = self.sent_retirement(self.M)
        self.post("/clock", {"today": "2027-01-20"})
        rid = self.post("/recompute/scan")[1]["opened"][0]
        c = self.drive(rid, now_member(self.M, 61000.0))
        self.assertEqual((c["route"], c["next_step"]), ("review", "queue"))
        self.assertTrue(self.desk.drafted(c))
        doc = self.desk.statement(c)
        for s in ("Revised retirement pension statement", "monthly pension 2,485.17 $ → <b>2,445.08 $</b>",
                  "1 monthly payment made at the estimate to 2027-01-20: 40.09 $ was paid to you in excess",
                  "it is deducted from your next payment (Act s. 163.1: at most 611.27 $ a payment",
                  "the statement used 64,000.00 $", "base salary paid 61,000.00 $"):
            self.assertIn(s, doc)
        self.assertNotIn("Spouse's waiver", doc)
        # several payments to recover: the schedule (an invented overpayment of 1,500.00 on payments of 2,445.08)
        many = dict(c, calc=dict(c["calc"], payments_at_estimate=3, adjustment=-1500.0,
                                 offset={"per_payment": 611.27, "payments": 3, "last": 277.46}))
        self.assertIn("reducing your next 3 payments by 611.27 $, the last by 277.46 $ (Act s. 163.1)",
                      self.desk.statement(many))
        higher = dict(c, calc=dict(c["calc"], adjustment=40.09, monthly_difference=40.09, offset=None))
        self.assertNotIn("163.1", self.desk.statement(higher))
        self.assertEqual(self.post(f"/cases/{rid}/queue", {"resume_url": "http://n8n:5678/webhook-waiting/1"})[0], 200)
        h = self.desk.H.__new__(self.desk.H)
        h.html = lambda status, title, b: setattr(h, "status", status)
        with mock.patch.object(self.desk.urllib.request, "urlopen"):
            h.decide(rid, {"decision": "approve"})
        c = self.desk.get(rid)
        self.assertEqual((h.status, c["state"], c["next_step"]), (200, "approved", "enter"))
        self.assertEqual((c["calc"]["entry_type"], c["calc"]["entry_date"], c["calc"]["monthly"]), ("M", "2027-01-01", 2445.08))
        self.assertEqual(self.post(f"/cases/{rid}/entered", {"legacy_no": "M-000002"})[0], 200)
        status, mail = self.post(f"/cases/{rid}/mailing", {})
        self.assertEqual((status, mail["subject"]), (200, "Your revised retirement pension statement"))

    def test_record_only_confirmation(self):
        self.sent_retirement(self.M)
        self.post("/clock", {"today": "2027-01-20"})
        rid = self.post("/recompute/scan")[1]["opened"][0]
        with mock.patch.object(readings, "CONFIRM_UNCHANGED_BY_MAIL", False):
            c = self.drive(rid, now_member(self.M, 64000.0))
        self.assertEqual((c["state"], c["next_step"]), ("confirmed", "done"))
        self.assertEqual(self.post(f"/cases/{rid}/mailing", {})[0], 409)

    def test_overdue_alert_apart_and_the_recompute_still_runs(self):
        self.sent_retirement(self.M)
        self.post("/clock", {"today": "2027-01-20"})
        rid = self.post("/recompute/scan")[1]["opened"][0]
        self.drive(rid, now_member(self.M, None))
        self.post("/clock", {"today": "2027-02-14"})
        self.assertEqual(self.post("/recompute/scan")[1]["alerts"], [])           # not yet overdue
        self.drive(rid, now_member(self.M, None), ex="e2")
        self.post("/clock", {"today": "2027-02-15"})
        self.assertFalse(self.desk.reconcile_recompute()[0])                      # overdue, no alert yet
        scan = self.post("/recompute/scan")[1]
        self.assertEqual(len(scan["alerts"]), 1)
        aid = scan["alerts"][0]
        self.assertTrue(self.desk.reconcile_recompute()[0])
        a = self.drive(aid, now_member(self.M, None), ex="a1")
        self.assertEqual((a["route"], a["next_step"]), ("review", "queue"))
        self.assertFalse(self.desk.drafted(a))
        self.assertTrue(any("45 days after the year closed" in s for s in a["calc"]["stops"]))
        self.assertEqual(self.post(f"/cases/{aid}/queue", {"resume_url": "http://n8n:5678/webhook-waiting/2"})[0], 200)
        h = self.desk.H.__new__(self.desk.H)
        h.html = lambda status, title, b: setattr(h, "status", status)
        h.decide(aid, {"decision": "approve"})
        self.assertEqual(h.status, 409)                                           # nothing to approve: by hand
        self.drive(rid, now_member(self.M, None), ex="e3")                        # still waiting, re-checked
        scan = self.post("/recompute/scan")[1]
        self.assertEqual((scan["alerts"], scan["rechecked"]), ([], [rid]))        # one alert, never a second
        c = self.drive(rid, now_member(self.M, 64000.0), ex="e4")                 # the figure arrives late
        self.assertEqual(c["route"], "confirm")

    def test_an_alert_whose_figure_arrived_is_dropped(self):
        self.sent_retirement(self.M)
        self.post("/clock", {"today": "2027-01-20"})
        rid = self.post("/recompute/scan")[1]["opened"][0]
        self.drive(rid, now_member(self.M, None))
        self.post("/clock", {"today": "2027-03-01"})
        aid = self.post("/recompute/scan")[1]["alerts"][0]
        a = self.drive(aid, now_member(self.M, 64000.0), ex="a1")
        self.assertEqual((a["state"], a["next_step"]), ("closed", "done"))

    def test_a_failed_recompute_is_resumed_by_the_next_scan(self):
        self.sent_retirement(self.M)
        self.post("/clock", {"today": "2027-01-20"})
        rid = self.post("/recompute/scan")[1]["opened"][0]
        self.post(f"/cases/{rid}/start", {"execution_id": "e1"})
        self.post("/errors", {"execution_id": "e1", "node": "Read the record (screens)", "message": "busy"})
        self.assertTrue(self.desk.get(rid)["failed"])
        self.assertEqual(self.post("/recompute/scan")[1]["resumed"], [rid])
        self.assertFalse(self.desk.get(rid)["failed"])

    def test_statements_without_an_estimate_are_left_alone(self):
        m = dict(self.M, member_no="VB100998")
        oid = self.sent_retirement(m, ref="ST-00000000000000BB")
        con = self.desk.db()
        k = self.desk.get(oid)["calc"]
        k["estimated_years"] = []
        con.execute("UPDATE cases SET calc=? WHERE id=?", (json.dumps(k), oid))
        con.commit()
        self.post("/clock", {"today": "2027-06-01"})
        self.assertEqual(self.post("/recompute/scan")[1]["opened"], [])

    def test_the_clock(self):
        self.desk.CLOCK_SETTABLE = False
        self.assertEqual(self.post("/clock", {"today": "2027-01-20"})[0], 403)
        self.desk.CLOCK_SETTABLE = True
        self.assertEqual(self.post("/clock", {"today": "2027-13-01"})[0], 400)
        self.assertEqual(self.post("/clock", {"today": "2027-01-20"})[1]["today"], "2027-01-20")
        self.assertEqual(self.desk.today(), date(2027, 1, 20))
        self.assertEqual(self.desk.arrival_date(), date(2027, 1, 20))             # new requests take the desk's day
        self.post("/clock", {"today": None})
        self.assertEqual(self.desk.today(), readings.legal_date(datetime.now(timezone.utc)))

    def test_the_year_closes_at_midnight_in_quebec(self):
        """R27, R31: 2027-01-01 04:30 UTC is 23:30 on 31 December in Québec: 2026 is not over; at 05:00 UTC it is."""
        late = readings.legal_date(datetime(2027, 1, 1, 4, 30, tzinfo=timezone.utc))
        self.assertEqual(late, date(2026, 12, 31))
        self.assertFalse(desk_recompute.due([2026], late))
        self.assertTrue(desk_recompute.due([2026], readings.legal_date(datetime(2027, 1, 1, 5, 0, tzinfo=timezone.utc))))


# ---------- n8n and the old system ----------

class Workflows(unittest.TestCase):
    def load(self, fn):
        with open(os.path.join(ROOT, "n8n", "workflows", fn), encoding="utf-8") as f:
            return json.load(f)

    def test_the_desk_decides_where_a_case_goes(self):
        wf = self.load("process-case.json")
        names = {n["name"]: n for n in wf["nodes"]}
        self.assertNotIn("Clean?", names)
        route = [r["outputKey"] for r in names["Route"]["parameters"]["rules"]["values"]]
        self.assertEqual(route, ["enter", "queue", "send"])
        outs = [[e["node"] for e in o] for o in wf["connections"]["Route"]["main"]]
        self.assertEqual(outs, [["Enter in the old system (screens)"], ["Queue for the reviewer"], ["Prepare mail"]])
        outs = [[e["node"] for e in o] for o in wf["connections"]["After review"]["main"]]
        self.assertEqual(outs, [["Enter in the old system (screens)"], ["Prepare mail"]])

    def test_recompute_workflow(self):
        wf = self.load("recompute.json")
        names = {n["name"]: n for n in wf["nodes"]}
        self.assertEqual(names["Every morning"]["type"], "n8n-nodes-base.scheduleTrigger")
        self.assertEqual(names["Scan now (tests)"]["parameters"]["authentication"], "headerAuth")
        self.assertEqual(names["Start processing"]["credentials"]["httpHeaderAuth"]["id"], "StLocalHook00001")
        self.assertEqual(wf["settings"]["errorWorkflow"], "StDeskErrors0001")
        with open(os.path.join(ROOT, "scripts", "up.sh"), encoding="utf-8") as f:
            self.assertIn("StDeskRecompute1", f.read())


class OldSystemYearEnd(unittest.TestCase):
    """The old system's screen 04 posts the payroll's year-end file once; F8 then shows the base salary paid and
    F10 the final mark, the bonus apart."""

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        seed = os.path.join(self.tmp.name, "members.json")
        raw = generated()
        with open(seed, "w", encoding="utf-8") as f:
            json.dump({"members": raw["members"][:40], "payroll_year_end": raw["payroll_year_end"]}, f)
        env = {"LEGACY_DB": os.path.join(self.tmp.name, "legacy.sqlite"), "LEGACY_SEED": seed, "LEGACY_BUSY_RATE": "0"}
        with mock.patch.dict(os.environ, env):
            spec = importlib.util.spec_from_file_location("legacy_ye", os.path.join(ROOT, "services", "legacy", "legacy.py"))
            self.legacy = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(self.legacy)
        self.legacy.init()
        from http.server import ThreadingHTTPServer
        self.srv = ThreadingHTTPServer(("127.0.0.1", 0), self.legacy.H)
        threading.Thread(target=self.srv.serve_forever, daemon=True).start()
        self.base = f"http://127.0.0.1:{self.srv.server_address[1]}"
        self.web = urllib.request.build_opener(urllib.request.HTTPCookieProcessor(http.cookiejar.CookieJar()))
        self.web.open(self.base + "/login", urllib.parse.urlencode({"USERID": "DESKBOT", "PASSWD": "local-test"}).encode())

    def tearDown(self):
        self.srv.shutdown()
        self.srv.server_close()
        self.tmp.cleanup()

    def get(self, path):
        return self.web.open(self.base + path).read().decode("latin-1")

    def post(self, path, form):
        import re
        page = self.get(path if path != "/paie/confirm" else "/paie/cloture")
        token = re.search(r'name="TKN" value="([0-9a-f]+)"', page).group(1)
        return self.web.open(self.base + path, urllib.parse.urlencode(dict(form, TKN=token)).encode()).read().decode("latin-1")

    def close(self, year):
        import re
        page = self.post("/paie/cloture", {"ANNEE": year})
        m = re.search(r'name="TKN" value="([0-9a-f]+)"', page)
        if not m:
            return page
        return self.web.open(self.base + "/paie/confirm", urllib.parse.urlencode(
            {"TKN": m.group(1), "ANNEE": year, "CONF": "O"}).encode()).read().decode("latin-1")

    def test_close_the_year(self):
        p, ms = payroll(), members()
        bonus = next(no for no in list(ms)[:40] if p.get(no, {}).get("bonus"))
        moved = next(no for no in list(ms)[:40] if p.get(no) and p[no]["base_paid"] != ms[no]["earnings"]["2026"])
        self.assertNotIn("<td>2026</td>", self.get(f"/mbr/cloture?MBRNO={moved}"))     # nothing final before
        self.assertIn(self.legacy.money(ms[moved]["earnings"]["2026"]), self.get(f"/mbr/gains?MBRNO={moved}"))
        self.assertIn("ERR 051", self.close("2025"))                                    # no payroll file for 2025
        done = self.close("2026")
        self.assertIn("GAINS 2026 CLOTURES", done)
        self.assertIn(self.legacy.money(p[moved]["base_paid"]), self.get(f"/mbr/gains?MBRNO={moved}"))
        f10 = self.get(f"/mbr/cloture?MBRNO={bonus}")
        self.assertIn(f"<td>2026</td><td>{self.legacy.money(p[bonus]['base_paid'])}</td><td>"
                      f"{self.legacy.money(p[bonus]['bonus'])}</td><td>24122026</td><td>DEFINITIF</td>", f10)
        self.assertIn("ERR 052", self.close("2026"))                                    # once only


if __name__ == "__main__":
    unittest.main()
