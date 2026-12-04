"""R90 (the project's reading, adopted 2026-12-03): the old system's register (F11) on every case that could go out with
no person or be drafted "approve", not only on terminations (services/desk/readings.py, R90).

Found on a filmed retirement: member VB100270 (FICTIONAL, the generator's member; the register holds an early benefit,
PA of 2025-05-10, 38,400.00) wrote with a surname typo. The desk raised only the surname, the draft said "approve"
(R37), and the statement was mailed with the early benefit unread.

One test per layer, each with a mutant that restricts the register to terminations again, so each can fail:
- the route (calc.assess, calc.REGISTER_KINDS): a record, or a register not read in full, sends a retirement to the
  reviewer; an empty register read in full still lets a clean retirement go straight through;
- the drafts (drafts.resolve): a record refers to the specialist (R-D4), never "approve", even from the old desk's
  reasons alone; a register not read in full is for a person; a typo alone on an empty register still approves;
- the desk's backstop (desk.straight_through_holds): a retirement routed clean with a record is never entered nor mailed
  with no reviewer, and the reconciliation behind a trusted run lists it.
The whole setting off (readings.REGISTER_ON_EVERY_CASE False) reproduces the filmed retirement: "approve", and a clean route.

The route and draft tests run the s. 8503 and s. 72 checks, which need the CIA workbook (CPM_WORKBOOK): without it they
are SKIPPED, which unittest reports as not run, never as passed."""
import copy
import io
import json
import os
import sys
import tempfile
import types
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

RECEIVED = date(2026, 11, 25)
PA = [{"code": "PA", "label": "PRESTATION ANTICIPEE", "date": "2025-05-10", "amount": 38400.0}]
FILMED = "VB100270"


def member(no=FILMED, **kw):
    return dict(ts.record(no), **kw)


def request(m, **kw):
    """A retirement request by the form (no free text): the member's own facts, to start on 2027-03-01."""
    x = {"request_type": "retirement", "member_no": m["member_no"], "surname": m["surname"], "date_of_birth": m["dob"],
         "requested_retirement_date": "2027-03-01", "has_spouse": "yes" if m.get("spouse") else "no",
         "spouse_date_of_birth": (m.get("spouse") or {}).get("dob"), "member_questions": None, "notes": None,
         "language": m.get("lang")}
    x.update(kw)
    return x


def case(m, x):
    """A case as the desk holds it after the rule check."""
    route, reasons, k = calc.assess(x, m, RECEIVED, "form", m["email"], None, (), None)
    return {"id": 9, "ref": "ST-0000000000000R90", "source": "form", "sender": m["email"], "subject": None, "text": "",
            "extracted": x, "member": m, "route": route, "reasons": reasons, "calc": k}


def typo(m):
    return m["surname"][:-2] + m["surname"][-1] + m["surname"][-2]      # its last two letters swapped: Gauthier -> Gauthire


@unittest.skipUnless(ts.WORKBOOK, "the CIA workbook is absent (CPM_WORKBOOK): calc.assess cannot run the s. 72 check")
class Route(unittest.TestCase):

    def test_the_generated_member_carries_the_record(self):
        self.assertEqual(ts.record(FILMED)["records"], [{"code": "PA", "date": "2025-05-10", "amount": 38400.0}])

    def test_a_clean_retirement_with_an_empty_register_goes_straight_through(self):
        m = member(records=[])
        c = case(m, request(m))
        self.assertEqual((c["route"], c["reasons"]), ("clean", []))
        self.assertIsNotNone(c["calc"]["monthly"])

    def test_a_clean_retirement_with_a_record_goes_to_the_reviewer(self):
        m = member(records=PA)
        c = case(m, request(m))
        self.assertEqual(c["route"], "review")
        self.assertEqual(c["reasons"], ["the old system's register (F11) records an early benefit on 2025-05-10 "
                                        "(38,400.00): a specialist sets its effect on the pension (R90)"])
        r = drafts.resolve(c)
        self.assertEqual((r["kind"], r.get("queue"), r.get("letter"), list(r["faults"])),
                         ("refer", "specialist", False, ["benefit_record"]))

    def test_the_filmed_retirement_refers_to_the_specialist_never_approve(self):
        """VB100270 with its surname two letters off and its register as generated (the early benefit)."""
        m = member()
        c = case(m, request(m, surname=typo(m)))
        self.assertEqual(c["route"], "review")
        self.assertEqual(len(c["reasons"]), 2, c["reasons"])
        self.assertTrue(c["reasons"][0].startswith(f"surname '{typo(m)}' does not match the record"))
        self.assertIn("records an early benefit on 2025-05-10 (38,400.00)", c["reasons"][1])
        r = drafts.resolve(c)
        self.assertEqual((r["kind"], r["queue"], r["letter"]), ("refer", "specialist", False))
        self.assertEqual(sorted(r["faults"]), ["benefit_record", "surname_typo"])

    def test_a_typo_alone_on_an_empty_register_still_approves(self):
        """A one-letter typo alone, nothing on the register, every other check clean: approve (R37)."""
        m = member(records=[])
        c = case(m, request(m, surname=m["surname"][:-1]))
        self.assertEqual(c["route"], "review")
        r = drafts.resolve(c)
        self.assertEqual((r["kind"], list(r["faults"])), ("approve", ["surname_typo"]))

    def test_a_register_not_read_in_full_is_for_a_person(self):
        base = member()
        for what, m in (("null", dict(base, records=None, records_note="the register shows no total line")),
                        ("absent", {k: v for k, v in base.items() if k not in ("records", "records_note")}),
                        ("another shape", dict(base, records={"PA": 1}))):
            for x in (request(m), request(m, surname=typo(m))):
                c = case(m, x)
                self.assertEqual(c["route"], "review", what)
                self.assertTrue(any("(F11) was not read in full" in y and "a person confirms none applies (R90)" in y
                                    for y in c["reasons"]), (what, c["reasons"]))
                r = drafts.resolve(c)
                self.assertEqual(r["kind"], "person", what)

    def test_an_answer_to_a_statement_names_the_record(self):
        """An answer to a termination statement on a member with a record carries the register's line among its
        reasons (it goes to the reviewer anyway), whatever its other stops; restricted to the other kinds (the mutant),
        it carries none."""
        m = member()
        x = {"request_type": "election", "member_no": m["member_no"], "surname": m["surname"], "date_of_birth": m["dob"],
             "case_ref": "ST-0000000000000000", "choice": "deferred", "member_questions": None, "notes": None}
        line = "the old system's register (F11) records an early benefit on 2025-05-10 (38,400.00)"
        _, reasons, _ = calc.assess(x, m, RECEIVED, "form", m["email"], None, (), None, {})
        self.assertTrue(any(line in y for y in reasons), reasons)
        with mock.patch.object(calc, "REGISTER_KINDS", ("retirement", "recompute")):
            _, reasons, _ = calc.assess(x, m, RECEIVED, "form", m["email"], None, (), None, {})
        self.assertFalse(any(line in y for y in reasons), reasons)

    def test_the_pool_count_printed_in_the_readme(self):
        """The README's "49 of the pool's 400": the members file's record carriers among members 2401-2800."""
        ts.members()
        pool = {f"VB{100000 + n:06d}" for n in range(2401, 2801)}
        self.assertEqual(len(pool & set(ts.members())), 400)
        self.assertEqual(sum(1 for no in pool if ts._REGISTER.get(no)), 49)

    def test_mutant_the_route_restricted_to_terminations(self):
        """calc.REGISTER_KINDS emptied (a termination reads the register by its own path, as before 2026-12-03): the
        clean retirement with a record goes clean, so the route tests above fail."""
        m = member(records=PA)
        with mock.patch.object(calc, "REGISTER_KINDS", ()):
            c = case(m, request(m))
        self.assertEqual((c["route"], c["reasons"]), ("clean", []))
        m = member(records=None)
        with mock.patch.object(calc, "REGISTER_KINDS", ()):
            self.assertEqual(case(m, request(m))["route"], "clean")

    def test_the_setting_off_reproduces_the_filmed_retirement(self):
        """R90 off (only a termination reads the register, as from 2026-12-02 to 2026-12-03): the filmed retirement's draft is
        "approve", and the clean request with a record goes straight through."""
        m = member()
        with mock.patch.object(readings, "REGISTER_ON_EVERY_CASE", False):
            c = case(m, request(m, surname=typo(m)))
            self.assertEqual([y for y in c["reasons"] if "register" in y], [])
            r = drafts.resolve(c)
            self.assertEqual((r["kind"], list(r["faults"])), ("approve", ["surname_typo"]))
            self.assertEqual(case(m, request(m))["route"], "clean")


@unittest.skipUnless(ts.WORKBOOK, "the CIA workbook is absent (CPM_WORKBOOK): calc.assess cannot run the s. 72 check")
class Drafts(unittest.TestCase):
    """The drafts' own layer: from the reasons the old desk wrote (the surname alone), the register as the robot read it
    still decides."""

    def old_desk_case(self, m):
        with mock.patch.object(calc, "REGISTER_KINDS", ()):
            return case(m, request(m, surname=typo(m)))

    def test_from_the_old_desks_reasons_a_record_still_refers(self):
        c = self.old_desk_case(member())
        self.assertEqual(len(c["reasons"]), 1)
        r = drafts.resolve(c)
        self.assertEqual((r["kind"], r["queue"], r["letter"]), ("refer", "specialist", False))
        self.assertIn("the old system's register (F11) holds PA of 2025-05-10", r["faults"]["benefit_record"][0])

    def test_from_the_old_desks_reasons_a_register_not_read_is_for_a_person(self):
        r = drafts.resolve(self.old_desk_case(member(records=None)))
        self.assertEqual(r["kind"], "person")
        self.assertIn("no approve (R90)", " ".join(r["why"]))

    def test_mutant_the_drafts_restricted_to_terminations(self):
        """The drafts' register rule off (their own readings, R90 False; the route untouched): "approve", as filmed."""
        off = types.SimpleNamespace(**dict(vars(readings), REGISTER_ON_EVERY_CASE=False))
        with mock.patch.object(drafts, "readings", off):
            for m in (member(), member(records=None)):
                r = drafts.resolve(self.old_desk_case(m))
                self.assertEqual((r["kind"], list(r["faults"])), ("approve", ["surname_typo"]))

    def test_an_address_change_keeps_its_row(self):
        """A request of a kind that does not read the register (an address change, never drafted "approve") keeps
        R46's referral to the records team, a record on file or not."""
        m = member()
        x = request(m, request_type="other", requested_retirement_date=None)
        c = {"id": 10, "ref": "ST-0000000000000R91", "source": "email", "sender": m["email"], "subject": "Address",
             "text": "Please update my address to 12 Harbour Street, Saint-Héron QC.", "extracted": x, "member": m,
             "route": "review", "reasons": ["neither a retirement nor a termination request (read as 'other')"],
             "calc": None}
        r = drafts.resolve(c)
        self.assertEqual((r["kind"], r["queue"], list(r["faults"])), ("refer", "records", ["address_change"]))

    def test_every_approve_row_is_held_by_a_record(self):
        """R44 (a question only) is the other "approve" row: a record refers it too."""
        m = member()
        x = request(m, member_questions="Will my pension be indexed?")
        r = drafts.resolve(case(m, x))
        self.assertEqual((r["kind"], r["queue"]), ("refer", "specialist"))
        r = drafts.resolve(case(dict(m, records=[]), x))
        self.assertEqual(r["kind"], "approve")


@unittest.skipUnless(ts.WORKBOOK, "the CIA workbook is absent (CPM_WORKBOOK): the separate calculator cannot run")
class Termination(unittest.TestCase):
    """R90 holds for a termination whatever R87 (RECORDS_ON_EVERY_TERMINATION) and CONFIRM_NO_BENEFIT_RECORD say: with
    both off, a confirmed termination with a transfer right and a record still goes to the reviewer, its gate's register
    check failing, and its draft refers it to the specialist. With R90 off too (the mutant), it goes clean."""

    def assess(self, m):
        x = ts.fields(m)
        return calc.assess(x, m, ts.RECEIVED, "form", None, None, (), "", receipt=ts.FORM, history=[])

    def test_both_settings_off(self):
        m = ts.record("VB100303")
        self.assertEqual(self.assess(m)[0], "clean")                 # the confirmed case, its register empty
        with mock.patch.object(readings, "RECORDS_ON_EVERY_TERMINATION", False), \
                mock.patch.object(readings, "CONFIRM_NO_BENEFIT_RECORD", False):
            for records in (PA, None):
                route, reasons, k = self.assess(dict(m, records=records))
                self.assertTrue(k["transfer_right"])
                self.assertEqual(route, "review", records)
                self.assertIn("no_benefit_record", k["straight_through"]["missing"], records)
                c = {"id": 11, "ref": "ST-0000000000000R92", "source": "form", "sender": m["email"], "subject": None,
                     "text": "", "extracted": ts.fields(m), "member": dict(m, records=records), "route": route,
                     "reasons": reasons, "calc": k}
                r = drafts.resolve(c)
                self.assertEqual((r["kind"], r.get("queue")) if records else r["kind"],
                                 ("refer", "specialist") if records else "person", records)
            with mock.patch.object(readings, "REGISTER_ON_EVERY_CASE", False):
                self.assertEqual(self.assess(dict(m, records=PA))[0], "clean")


class Backstop(unittest.TestCase):
    """The desk's own check, apart from the reasons that routed the case: straight_through_holds at the entry, at a
    mailing with no reviewer's decision, and in the reconciliation behind a trusted run."""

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
            io.BytesIO(data), {}
        h.out = lambda status, b, ctype="application/json": h.got.update(status=status, body=b)
        h.html = lambda status, title, b: h.got.update(status=status, body=b)
        h.do_POST()
        return h.got["status"], h.got["body"]

    def add(self, state, records, route="clean", decision=None):
        """A retirement routed `route` (forged clean here: the route's own reasons are not what is tested)."""
        m = copy.deepcopy(member(records=records))
        con = self.desk.db()
        n = con.execute("SELECT count(*) FROM cases").fetchone()[0]
        cur = con.execute(
            "INSERT INTO cases (request_id, ref, source, sender, subject, text, received, received_from, state, route, "
            "member, extracted, calc, decision, legacy_no, execution_id, lease_exec, created, updated) "
            "VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
            (f"r-{n}", f"ST-{n:016d}", "form", m["email"], None, "", "2026-12-02", "form", state, route, json.dumps(m),
             json.dumps(request(m)), json.dumps({"monthly": 1000.0, "retirement_date": "2027-03-01"}),
             json.dumps(decision) if decision else None, "R-000001" if state == "entered" else None, f"e{n}", f"e{n}",
             "2026-12-02T15:00:00Z", "2026-12-02T15:00:00Z"))
        con.commit()
        return cur.lastrowid

    def test_straight_through_holds(self):
        self.assertTrue(self.desk.straight_through_holds({"calc": {}, "member": member(records=[])}))
        for records in (PA, None):
            self.assertFalse(self.desk.straight_through_holds({"calc": {}, "member": member(records=records)}), records)
        self.assertFalse(self.desk.straight_through_holds({"calc": None, "member": None}))

    def test_entry_refused_with_a_record_or_an_unread_register(self):
        for records in (PA, None):
            cid = self.add("assessed", records)
            self.assertEqual(self.post(f"/cases/{cid}/entered", {"legacy_no": "R-000009"})[0], 409, records)
            self.assertEqual(self.desk.get(cid)["state"], "assessed")
        cid = self.add("assessed", [])
        self.assertEqual(self.post(f"/cases/{cid}/entered", {"legacy_no": "R-000010"})[0], 200)

    def test_mailing_refused_with_no_decision_and_a_record(self):
        """A case with no reviewer's decision that does not hold at mailing (a record, or a register never read: a case
        entered before R90) is not mailed: it goes to the reviewer judged again on the register as read now, its entry
        kept, and the error path queues it; it is not marked failed."""
        whole = {"register": {"status": 200, "body": {"member_no": FILMED, "records": PA, "records_note": None}}}
        for records, body in ((PA, whole), (None, whole), (None, {})):
            cid = self.add("entered", records)
            status, out = self.post(f"/cases/{cid}/mailing", body)
            self.assertEqual(status, 409, records)
            c = self.desk.get(cid)
            self.assertEqual((c["state"], c["route"], c["next_step"], c["calc"]["entered_as"]),
                             ("assessed", "review", "queue", "R-000001"), records)
            self.assertIn("not confirmed to go out with no reviewer at mailing (R90", c["reasons"][-1])
            self.assertTrue(any("(F11) records an early benefit on 2025-05-10" in y or "(F11) was not read in full" in y
                                for y in c["reasons"][:-1]), c["reasons"])
            with mock.patch.object(self.desk, "hook") as hook:
                st, b = self.post("/errors", {"execution_id": c["execution_id"], "node": "Prepare mail",
                                             "message": "409"})
            hook.assert_called_once_with(cid)
            self.assertEqual((b["marked_failed"], self.desk.get(cid)["failed"]), (False, 0), records)
            # never entered twice: approved, it is mailed without a second entry
            self.assertEqual(self.post(f"/cases/{cid}/entered", {"legacy_no": "R-000099"})[0], 409)
        # approved by a person, the same register read again: mailed
        cid = self.add("entered", PA, route="review", decision={"decision": "approve"})
        with mock.patch.object(self.desk.H, "mail", lambda h, c: {"case_id": c["id"]}, create=True):
            # R92 (version 3.0): not before the member's status is read back from the old system as due
            self.assertEqual(self.post(f"/cases/{cid}/mailing", whole)[0], 409)
            due = self.desk.get(cid)["status_due"]
            row = dict(due, seq=2, changed="2026-12-04", user="DESKBOT")
            self.assertEqual(self.post(f"/cases/{cid}/status", {"row": row, "read_back": row, "created": True})[0], 200)
            self.assertEqual(self.post(f"/cases/{cid}/mailing", whole)[0], 200)

    def test_a_letter_is_held_by_a_changed_register(self):
        """Every mailing reads the register again (R90), a reviewer's letter included, as a termination's letter always
        was: a record since the decision sends it back to the reviewer, judged again; the same read mails it. With R90
        off, a retirement's letter is mailed with no read, and a termination's is still read (as before 2026-12-03)."""
        letter = {"decision": "letter", "resolution": "ask", "letter": {"subject": "s", "text": "t"}}
        whole = lambda records: {"register": {"status": 200, "body": {  # noqa: E731
            "member_no": FILMED, "records": records, "records_note": None}}}
        with mock.patch.object(self.desk.H, "mail", lambda h, c: {"case_id": c["id"]}, create=True):
            cid = self.add("letter", [], route="review", decision=letter)
            self.assertEqual(self.post(f"/cases/{cid}/mailing", whole([]))[0], 200)
            cid = self.add("letter", [], route="review", decision=letter)
            self.assertEqual(self.post(f"/cases/{cid}/mailing", whole(PA))[0], 409)
            c = self.desk.get(cid)
            self.assertEqual((c["state"], c["route"], c["next_step"]), ("assessed", "review", "queue"))
            self.assertIn("records an early benefit on 2025-05-10", " ".join(c["reasons"]))
            with mock.patch.object(readings, "REGISTER_ON_EVERY_CASE", False):
                cid = self.add("letter", [], route="review", decision=letter)
                self.assertEqual(self.post(f"/cases/{cid}/mailing", {})[0], 200)
                cid = self.add("letter", [], route="review", decision=letter)
                self.desk.update(cid, calc={"kind": "termination"}).commit()
                self.assertEqual(self.post(f"/cases/{cid}/mailing", {})[0], 409)

    def test_the_reconciliation_lists_a_retirement_routed_clean_with_a_record(self):
        good = self.add("sent", [])
        ok, rep = self.desk.reconcile_straight_through()
        self.assertTrue(ok, rep)
        self.assertEqual(rep["other_routed_unreviewed"], 1)
        bad, unread = self.add("sent", PA), self.add("entered", None)
        reviewed = self.add("sent", PA, route="review", decision={"decision": "approve"})
        ok, rep = self.desk.reconcile_straight_through()
        self.assertFalse(ok)
        self.assertEqual(rep["other_unreviewed_without_register"], [bad, unread])
        self.assertNotIn(good, rep["other_unreviewed_without_register"])
        self.assertNotIn(reviewed, rep["other_unreviewed_without_register"])

    def test_the_reconciliation_lists_a_confirmation_and_a_decided_clean_route(self):
        """Every route that sends with no reviewer (clean, a recompute's confirm or confirmed) is listed when its register
        does not hold; a decision on such a route is listed too, whatever the register says."""
        for route in ("confirm", "confirmed"):
            self.add("sent", [], route=route)
            self.assertTrue(self.desk.reconcile_straight_through()[0], route)
            bad = self.add("sent", PA, route=route)
            ok, rep = self.desk.reconcile_straight_through()
            self.assertFalse(ok, route)
            self.assertEqual(rep["other_unreviewed_without_register"], [bad], route)
            self.desk.update(bad, route="review").commit()
        decided = self.add("sent", [], decision={"decision": "approve"})
        ok, rep = self.desk.reconcile_straight_through()
        self.assertFalse(ok)
        self.assertEqual(rep["other_unreviewed_without_register"], [decided])

    def test_mutant_the_backstop_restricted_to_terminations(self):
        """straight_through_holds true for every case but a termination, as before 2026-12-03: the forged clean route
        with a record is entered, and the reconciliation passes."""
        with mock.patch.object(self.desk, "register_gate_holds", lambda c: True):
            cid = self.add("assessed", PA)
            self.assertEqual(self.post(f"/cases/{cid}/entered", {"legacy_no": "R-000011"})[0], 200)
            self.add("sent", PA)
            self.assertTrue(self.desk.reconcile_straight_through()[0])

    def test_the_page_says_which_button_decides(self):
        """From the filmed retirement: accepting the draft is the decision; the separate buttons decide without it."""
        cid = self.add("in_review", PA, route="review")
        c = self.desk.get(cid)
        c["reasons"] = ["the old system's register (F11) records an early benefit on 2025-05-10 (38,400.00): a "
                        "specialist sets its effect on the pension (R90)"]
        con = self.desk.db()
        self.desk.store_draft(con, cid, self.desk.make_draft(c))
        con.commit()
        page = self.desk.draft_card(self.desk.get(cid))
        self.assertIn("Refer to the specialist", page)
        self.assertIn("<b>Accept the draft</b> is your decision: it does what the draft says (Refer to the specialist)",
                      page)
        self.assertIn("decide without the draft, which is then marked superseded", page)


if __name__ == "__main__":
    unittest.main()
