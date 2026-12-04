"""SIGN_OFF_EVERY_CASE (version 3.1; services/desk/readings.py): a plan that keeps a final sign-off. On, nothing is
entered in the old system or mailed without a person's approval: every case the desk assesses goes to the reviewer with
the line "the plan keeps a final sign-off" besides its own reasons; one that would have gone straight through is drafted
"approve" with its statement ready, and the approval runs the same path as before (the entry, the status, its read-back,
the mail). Off: unchanged (the existing suites run with it off).

Each layer has a mutant, so each can fail:
- the route (desk.signed_off, applied after the rule check): a clean retirement, a clean termination and a recompute's
  confirmation all wait for the reviewer; the termination's gate record is the rules' own;
- the draft (drafts.FAULT_PATTERNS, the row "sign_off"): the line alone drafts "approve", any other fault keeps its row;
- the desk's check before the robot writes (desk.entry_refusal, the step "enter-check" the workflow calls before
  the robot's entry; "release" before the robot's status; "mailing" before the mail): walked through the exported
  workflow (tests/n8n_walk.py), no robot write and no mail happens with no decision while it is on, including on a
  case assessed clean before it was turned on; a workflow that calls the robot before the check is caught;
- the desk's backstop at each step it records (desk.straight_through_holds): the record of an entry, a status, a
  mailing is refused with no decision while it is on (after the robot's write, for the entry: a backstop only);
- the reconciliation behind a trusted run counts, from the cases, every case entered or mailed with no person's
  decision, and fails on one while it is on.

Every member is FICTIONAL (members/generate.py). The whole cases run the s. 8503 and s. 72 checks and the separate
calculator, which need the CIA workbook (CPM_WORKBOOK): without it they are SKIPPED, which unittest reports as not run,
never as passed."""
import copy
import json
import os
import sys
import tempfile
import unittest
from unittest import mock

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import test_straight as ts  # noqa: E402  (its environment, record() as the robot reads it, the workbook flag)
import test_register_every_case as tr  # noqa: E402
import test_recompute as trc  # noqa: E402
import n8n_walk  # noqa: E402  (a pass of the exported workflow, against the desk)

import drafts  # noqa: E402
import readings  # noqa: E402

if not os.path.exists(drafts.PLAN_TEXT):
    drafts.PLAN_TEXT = os.path.join(ts.ROOT, "plan", "plan-text.md")
    drafts._SECTIONS.clear()

LINE = drafts.SIGN_OFF_LINE
ON = mock.patch.object(readings, "SIGN_OFF_EVERY_CASE", True)
TERM = "VB100311"                 # the generator's member (FICTIONAL): a termination clean by email


class TheSwitch(unittest.TestCase):
    def test_read_strictly(self):
        for v, want in (("1", True), ("0", False), ("", False), (" 1 ", True)):
            with mock.patch.dict(os.environ, {"SIGN_OFF_EVERY_CASE": v}):
                self.assertEqual(readings._switch("SIGN_OFF_EVERY_CASE"), want, v)
        for v in ("true", "yes", "on", "2", "O"):           # never read as off: the desk does not start
            with mock.patch.dict(os.environ, {"SIGN_OFF_EVERY_CASE": v}), self.assertRaises(ValueError):
                readings._switch("SIGN_OFF_EVERY_CASE")
        with mock.patch.dict(os.environ, {}, clear=True):
            self.assertFalse(readings._switch("SIGN_OFF_EVERY_CASE"))
        self.assertFalse(readings.SIGN_OFF_EVERY_CASE)                                 # the default, as the tests run


class Drafts(unittest.TestCase):
    def resolve(self, reasons, m=None):
        m = m or tr.member(records=[])
        return drafts.resolve({"extracted": tr.request(m), "member": m, "reasons": reasons, "calc": {"monthly": 1000.0},
                               "source": "form", "text": ""})

    def test_the_line_alone_drafts_approve_and_any_other_fault_keeps_its_row(self):
        self.assertEqual(self.resolve([LINE])["kind"], "approve")
        self.assertEqual(self.resolve([LINE, "under 55 at the retirement date: no early pension (plan 5.1; Act s. 71)"])
                         ["kind"], "decline")
        self.assertEqual(self.resolve([LINE, "a line the table does not know"])["kind"], "person")
        self.assertEqual(self.resolve([LINE], tr.member(records=tr.PA))["kind"], "refer")       # R-D4 still applies

    def test_mutant_without_the_row_the_line_is_for_a_person(self):
        rx = [(r, n) for r, n in drafts._FAULT_RE if n != "sign_off"]
        with mock.patch.object(drafts, "_FAULT_RE", rx):
            self.assertEqual(self.resolve([LINE])["kind"], "person")


class Flow(unittest.TestCase):
    """The desk's handlers on a temporary SQLite desk: the steps n8n calls, the reviewer's decision (n8n's resume faked)."""

    def setUp(self):
        import desk
        self.desk = desk
        self.tmp = tempfile.TemporaryDirectory()
        self.saved = desk.DB
        desk.DB = os.path.join(self.tmp.name, "desk.sqlite")
        desk.init()
        self.n = 0
        mail = mock.patch.object(desk.H, "mail", lambda h, c: {"case_id": c["id"]}, create=True)
        mail.start()
        self.addCleanup(mail.stop)

    def tearDown(self):
        self.desk.DB = self.saved
        self.tmp.cleanup()

    post = tr.Backstop.post

    def looked_up(self, m, x, source="form", text="", subject=None):
        """A case read and looked up, as n8n leaves it before the rule check."""
        self.n += 1
        con = self.desk.db()
        cur = con.execute(
            "INSERT INTO cases (request_id, ref, source, sender, subject, text, received, received_from, state, member, "
            "extracted, execution_id, lease_exec, lease_until, created, updated) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
            (f"r-{self.n}", f"ST-{self.n:016d}", source, m["email"], subject, text, "2026-12-02",
             "mailbox" if source == "email" else "form", "looked_up", json.dumps(m), json.dumps(x), f"e{self.n}",
             f"e{self.n}", 9e12, "2026-12-02T15:00:00Z", "2026-12-02T15:00:00Z"))
        con.commit()
        return cur.lastrowid

    def assess_and_queue(self, cid):
        st, c = self.post(f"/cases/{cid}/assess", {})
        self.assertEqual(st, 200)
        if c["route"] == "review":
            self.assertEqual(self.post(f"/cases/{cid}/queue", {"resume_url": "http://n8n:5678/webhook-waiting/1"})[0], 200)
        return self.desk.get(cid)

    def decide(self, cid, **b):
        h = self.desk.UI.__new__(self.desk.UI)
        got = {}
        h.html = lambda status, title, body: got.update(status=status)
        with mock.patch.object(self.desk.urllib.request, "urlopen"):
            h.decide(cid, b)
        return got["status"]

    def register(self, cid):
        m = self.desk.get(cid)["member"]
        return {"register": {"status": 200, "body": {"member_no": m["member_no"], "records": m["records"],
                                                    "records_note": None}}}

    def out_the_same_path(self, cid):
        """After the approval: the entry, the release, the status read back, the mailing and the sent, as n8n drives
        them (status_due: the change the case makes in the old system)."""
        self.assertEqual(self.desk.get(cid)["next_step"], "enter")
        self.assertEqual(self.post(f"/cases/{cid}/entered", {"legacy_no": "R-000042"})[0], 200)
        self.assertEqual(self.post(f"/cases/{cid}/release", self.register(cid))[0], 200)
        due = self.desk.get(cid)["status_due"]
        row = dict(due, seq=2, changed="2026-12-04", user="DESKBOT")
        self.assertEqual(self.post(f"/cases/{cid}/status", {"row": row, "read_back": row, "created": True})[0], 200)
        self.assertEqual(self.post(f"/cases/{cid}/mailing", self.register(cid))[0], 200)
        self.assertEqual(self.post(f"/cases/{cid}/sent", {"to": "x"})[0], 200)
        self.assertEqual(self.desk.get(cid)["state"], "sent")

    def retirement(self):
        m = tr.member(records=[])
        return self.looked_up(m, tr.request(m))

    def termination(self):
        m = ts.record(TERM)
        text = (f"Hello. My last day of work was 06/10/2026. Member number {TERM}, born {m['dob']}.\n"
                f"Regards,\n{m['given']} {m['surname']}")
        return self.looked_up(m, ts.fields(m), "email", f"Subject: Termination\n\n{text}", "Termination")


@unittest.skipUnless(ts.WORKBOOK, "the CIA workbook is absent (CPM_WORKBOOK): whole cases not run")
class Route(Flow):

    def test_off_the_clean_cases_go_straight_through(self):
        for cid in (self.retirement(), self.termination()):
            c = self.assess_and_queue(cid)
            self.assertEqual((c["route"], c["reasons"], c["next_step"]), ("clean", [], "enter"))
        ok, rep = self.desk.reconcile_straight_through()
        self.assertEqual((ok, rep["sign_off_every_case"]), (True, False))

    def test_on_a_clean_retirement_waits_drafted_approve_and_approval_runs_the_same_path(self):
        with ON:
            cid = self.retirement()
            c = self.assess_and_queue(cid)
            self.assertEqual((c["state"], c["route"], c["reasons"]), ("in_review", "review", [LINE]))
            self.assertEqual(c["draft"]["body"]["resolution"]["kind"], "approve")
            self.assertTrue(self.desk.drafted(c))
            self.assertEqual(self.decide(cid, decision="accept", draft_hash=c["draft"]["hash"]), 200)
            self.out_the_same_path(cid)
            self.assertEqual(self.desk.get(cid)["status_read"]["row"]["status"], "RETRAITE")
            ok, rep = self.desk.reconcile_straight_through()
            self.assertEqual((ok, rep["out_with_no_person"]), (True, 0))

    def test_on_a_clean_termination_waits_with_the_rules_own_gate(self):
        with ON:
            cid = self.termination()
            c = self.assess_and_queue(cid)
            self.assertEqual((c["route"], c["reasons"]), ("review", [LINE]))
            gate = c["calc"]["straight_through"]
            self.assertEqual((gate["clean"], gate["missing"]), (True, []))          # the rules' record, unchanged
            self.assertEqual(c["draft"]["body"]["resolution"]["kind"], "approve")
            self.assertEqual(self.decide(cid, decision="approve"), 200)
            self.out_the_same_path(cid)
            self.assertEqual(self.desk.get(cid)["status_read"]["row"]["status"], "TERMINE")

    def test_on_a_case_with_its_own_reasons_keeps_them_and_its_row(self):
        with ON:
            m = tr.member(records=[])
            cid = self.looked_up(m, tr.request(m, requested_retirement_date="2027-03-15"))
            c = self.assess_and_queue(cid)
            self.assertEqual(c["reasons"], ["retirement date 2027-03-15 is not the first of a month (plan 8.2)", LINE])
            self.assertEqual(c["draft"]["body"]["resolution"]["kind"], "ask")

    def test_on_no_path_enters_or_mails_without_a_reviewers_act(self):
        """The desk's own records, called directly in any order, on a clean retirement and a clean termination with the
        switch on and no decision: the check before the entry, and the records of an entry, a release, a status, a
        mailing and a sent, are each refused (409), before and after the queue; the reconciliation counts zero cases out
        with no person. Then a reviewer's approval lets the entry through. (The record of an entry follows the robot's
        write in the workflow; that the robot is not called is the walk's test, Walked below.)"""
        with ON:
            for cid in (self.retirement(), self.termination()):
                st, c = self.post(f"/cases/{cid}/assess", {})
                self.assertEqual((st, c["route"], c["next_step"]), (200, "review", "queue"))
                for queued in (False, True):
                    if queued:
                        self.post(f"/cases/{cid}/queue", {"resume_url": "http://n8n:5678/webhook-waiting/1"})
                    for step in ("enter-check", "entered", "release", "status", "mailing", "sent"):
                        body = dict(self.register(cid), legacy_no="R-000077", row={}, read_back={})
                        self.assertEqual(self.post(f"/cases/{cid}/{step}", body)[0], 409, (cid, queued, step))
                    c = self.desk.get(cid)
                    self.assertEqual((c["state"], c["legacy_no"], c["decision"]),
                                     ("in_review" if queued else "assessed", None, None), (cid, queued))
            ok, rep = self.desk.reconcile_straight_through()
            self.assertEqual((ok, rep["out_with_no_person"], rep["sign_off_every_case"]), (True, 0, True))
            cid = self.retirement()
            self.assess_and_queue(cid)
            self.assertEqual(self.decide(cid, decision="approve"), 200)
            self.assertEqual(self.post(f"/cases/{cid}/entered", {"legacy_no": "R-000078"})[0], 200)

    def test_mutant_without_the_route_a_clean_case_goes_straight_through(self):
        with ON, mock.patch.object(self.desk, "signed_off", lambda route, reasons, k: (route, reasons, k)):
            c = self.assess_and_queue(self.retirement())
        self.assertEqual((c["route"], c["next_step"]), ("clean", "enter"))


@unittest.skipUnless(ts.WORKBOOK, "the CIA workbook is absent (CPM_WORKBOOK): whole cases not run")
class Walked(Flow):
    """A pass of the exported workflow (tests/n8n_walk.py) against this desk: the robot's writes and the mail are what
    the walk records. With the switch on and no person's decision, there are none."""

    def setUp(self):
        super().setUp()
        self.resumed = []
        hook = mock.patch.object(self.desk, "hook", self.resumed.append)
        hook.start()
        self.addCleanup(hook.stop)

    def walk(self, cid, graph=None):
        c = self.desk.get(cid)
        return n8n_walk.Walk(self, cid, c["lease_exec"] or f"x{len(self.resumed)}-{cid}", graph).run()

    def test_off_a_clean_retirement_is_entered_set_and_mailed_with_no_person(self):
        w = self.walk(self.retirement())
        self.assertEqual(w.writes(), ["POST /case", "POST /status", "MAIL"])
        self.assertEqual(w.stopped, ("end", "Save sent"))

    def test_on_a_whole_pass_writes_nothing_and_waits_for_the_reviewer(self):
        with ON:
            for cid in (self.retirement(), self.termination()):
                w = self.walk(cid)
                self.assertEqual((w.writes(), w.stopped), ([], ("waiting", "Wait for the reviewer")), cid)
                self.assertNotIn("Check before the entry", w.trail)
                self.assertEqual(self.desk.get(cid)["state"], "in_review")
            ok, rep = self.desk.reconcile_straight_through()
            self.assertEqual((ok, rep["out_with_no_person"]), (True, 0))

    def test_on_after_a_clean_assessment_the_robot_is_never_called(self):
        """A retirement assessed clean with the switch off, its entry failed (the old system busy); the switch is
        turned on and the case re-driven. The pass reaches the check before the entry, which sends
        it back to the reviewer: the robot is not called, the error path starts the pass that queues it (not a
        failure), and the reviewer's approval then runs the same path as before."""
        cid = self.retirement()
        self.assertEqual(self.post(f"/cases/{cid}/assess", {})[1]["next_step"], "enter")   # off: clean
        self.post("/errors", {"execution_id": self.desk.get(cid)["execution_id"], "node": "Enter in the old system "
                              "(screens)", "message": "the old system is busy"})
        self.assertEqual(self.desk.get(cid)["failed"], 1)
        with ON:
            self.post(f"/cases/{cid}/redrive", {})
            self.assertEqual(self.resumed, [cid])
            w = self.walk(cid)
            self.assertEqual(w.writes(), [])
            self.assertEqual(w.stopped[:3], ("error", "Check before the entry", 409))
            c = self.desk.get(cid)
            self.assertEqual((c["state"], c["route"], c["failed"], c["legacy_no"], c["next_step"]),
                             ("assessed", "review", 0, None, "queue"))
            self.assertEqual(c["reasons"], [LINE])
            self.assertEqual(self.resumed, [cid, cid])                     # the error path started the next pass
            w = self.walk(cid)
            self.assertEqual((w.writes(), w.stopped), ([], ("waiting", "Wait for the reviewer")))
            c = self.desk.get(cid)
            self.assertEqual((c["state"], c["draft"]["body"]["resolution"]["kind"]), ("in_review", "approve"))
            ok, rep = self.desk.reconcile_straight_through()
            self.assertEqual((ok, rep["out_with_no_person"]), (True, 0))
            self.assertEqual(self.decide(cid, decision="approve"), 200)
            w.resume()
            self.assertEqual(w.writes(), ["POST /case", "POST /status", "MAIL"])
            self.assertEqual(self.desk.get(cid)["state"], "sent")
        self.assertEqual(self.desk.get(cid)["status_read"]["row"]["status"], "RETRAITE")

    def test_on_a_case_entered_before_it_sets_no_status_and_mails_nothing(self):
        """A retirement entered with no person before the switch was turned on, its mailing failed. Walked with the
        switch on, the robot reads the register and writes nothing: the release, before the robot's status, sends it
        back to the reviewer, its entry kept; nothing is mailed. (A recompute's confirmation assessed before the switch:
        Recompute below.)"""
        cid = self.retirement()
        self.post(f"/cases/{cid}/assess", {})
        con = self.desk.update(cid, state="entered", legacy_no="R-000031")
        con.commit()
        with ON:
            w = self.walk(cid)
        self.assertEqual((w.writes(), w.calls), ([], ["GET /member/{}/register"]))
        self.assertEqual(w.stopped[:3], ("error", "Check before the status", 409))
        c = self.desk.get(cid)
        self.assertEqual((c["state"], c["route"], c["failed"], c["next_step"]), ("assessed", "review", 0, "queue"))
        self.assertIn(LINE, c["reasons"])
        self.assertEqual(c["calc"]["entered_as"], "R-000031")
        with ON:
            w = self.walk(cid)
        self.assertEqual((w.writes(), w.stopped), ([], ("waiting", "Wait for the reviewer")))

    def test_on_mid_run_no_case_assessed_clean_before_is_entered_or_mailed(self):
        """docs/running.md, turning the switch on for a running stack: passes in flight whose cases were assessed clean
        with it off. Each pass goes on from the step it had reached once the desk is recreated with the switch on: two
        cases just past their assessment (a retirement, a termination) reach the check before the entry; one already
        entered reaches the release. None is entered or mailed; each goes back to the reviewer with the sign-off line.
        The two not entered are drafted "approve"; the entered one keeps its file, and its draft is for a person (its
        release added that it was not confirmed to go out, besides the sign-off line: it was entered with no person)."""
        flying = []
        for cid in (self.retirement(), self.termination()):
            st, c = self.post(f"/cases/{cid}/assess", {})
            self.assertEqual((st, c["next_step"]), (200, "enter"))
            flying.append((cid, c, "Route"))
        cid = self.retirement()
        self.post(f"/cases/{cid}/assess", {})
        con = self.desk.update(cid, state="entered", legacy_no="R-000032")
        con.commit()
        flying.append((cid, self.desk.get(cid), "Read the register again (screens)"))
        with ON:
            for cid, c, at in flying:
                w = n8n_walk.Walk(self, cid, c["execution_id"])
                w.json = c                                   # the pass's data as n8n holds it at that node
                w.go(at)
                self.assertEqual(w.writes(), [], cid)
                c = self.desk.get(cid)
                self.assertEqual((c["state"], c["route"], c["failed"], c["next_step"]),
                                 ("assessed", "review", 0, "queue"), cid)
                self.assertIn(LINE, c["reasons"])
                w = self.walk(cid)                           # the pass the error path started
                self.assertEqual((w.writes(), w.stopped), ([], ("waiting", "Wait for the reviewer")), cid)
                self.assertEqual(self.desk.get(cid)["draft"]["body"]["resolution"]["kind"],
                                 "person" if at.startswith("Read the register") else "approve", cid)
            self.assertEqual(self.desk.get(flying[2][0])["calc"]["entered_as"], "R-000032")
            # the one entered with no person before the switch was turned on is counted, and only it: nothing after
            ok, rep = self.desk.reconcile_straight_through()
            self.assertEqual((ok, rep["out_with_no_person_ids"]), (False, [flying[2][0]]))
        self.assertEqual(sorted(self.resumed), sorted(x[0] for x in flying))

    def test_off_the_same_case_is_entered_when_re_driven(self):
        cid = self.retirement()
        self.post(f"/cases/{cid}/assess", {})
        self.post("/errors", {"execution_id": self.desk.get(cid)["execution_id"], "node": "x", "message": "busy"})
        self.post(f"/cases/{cid}/redrive", {})
        self.assertEqual(self.walk(cid).writes(), ["POST /case", "POST /status", "MAIL"])

    def post_hoc(self):
        """The workflow as it was before version 3.1's fix: every edge into the check before the entry goes straight to
        the robot's entry, the desk's refusal left to the record of the entry, after the write."""
        nodes, edges = n8n_walk.load()
        edges = {a: [[("Enter in the old system (screens)" if t == "Check before the entry" else t) for t in br]
                     for br in out] for a, out in edges.items()}
        return nodes, edges

    def test_mutant_the_robot_before_the_check_is_caught(self):
        cid = self.retirement()
        self.post(f"/cases/{cid}/assess", {})
        with ON:
            w = self.walk(cid, self.post_hoc())
        self.assertEqual(w.writes(), ["POST /case"])                       # written, then refused at its record
        self.assertEqual(w.stopped[:2], ("error", "Save entry"))

    def test_mutant_a_check_that_lets_everything_through_is_caught(self):
        cid = self.retirement()
        self.post(f"/cases/{cid}/assess", {})
        with ON, mock.patch.object(self.desk, "entry_refusal", lambda c: None):
            w = self.walk(cid)
        self.assertEqual(w.writes()[:1], ["POST /case"])


class Backstop(Flow):
    """A case with no reviewer's decision: never entered, never mailed while the switch is on, whatever its route says
    (one assessed clean before the switch was turned on, forged here)."""

    def forged(self, state):
        m = tr.member(records=[])
        cid = self.looked_up(m, tr.request(m))
        con = self.desk.update(cid, state=state, route="clean", calc={"monthly": 1000.0, "retirement_date": "2027-03-01",
                                                                      "form": "JS60"},
                               legacy_no="R-000001" if state == "entered" else None)
        con.commit()
        return cid

    def test_the_entry_refuses_it(self):
        """The record of the entry, after the robot's write: a backstop, the same refusal as the check before it."""
        cid = self.forged("assessed")
        with ON:
            st, out = self.post(f"/cases/{cid}/entered", {"legacy_no": "R-000009"})
            self.assertEqual((st, out["error"]), (409, "state"))
            self.assertIn("the plan keeps a final sign-off", out["detail"])
            self.assertEqual(self.desk.get(cid)["state"], "assessed")
        self.assertEqual(self.post(f"/cases/{cid}/entered", {"legacy_no": "R-000009"})[0], 200)        # off

    def test_off_a_case_the_gate_refuses_goes_back_before_the_entry(self):
        """With the switch off: a termination recorded clean whose gate record no longer holds (the confirmations and
        the two calculators' agreement) goes back to the reviewer at the check before the entry, with a neutral reason,
        not entered; the record of the entry refuses it with the text it had before version 3.1."""
        cid = self.forged("assessed")
        con = self.desk.update(cid, calc={"kind": "termination", "monthly": 900.0, "entry_type": "T",
                                          "entry_date": "2026-10-06"})
        con.commit()
        self.assertFalse(self.desk.straight_through_holds(self.desk.get(cid)))
        st, out = self.post(f"/cases/{cid}/entered", {"legacy_no": "T-000009"})
        self.assertEqual((st, out["error"], out["detail"]), (409, "state", "a termination without its confirmations "
                                                             "and both calculators' agreement is entered only after "
                                                             "approval"))
        st, out = self.post(f"/cases/{cid}/enter-check", {})
        self.assertEqual((st, out["error"]), (409, "gate"))
        c = self.desk.get(cid)
        self.assertEqual((c["state"], c["route"], c["reasons"], c["legacy_no"]),
                         ("assessed", "review", [self.desk.GATE_LINE], None))

    def test_the_check_before_the_entry_sends_it_to_the_reviewer(self):
        cid = self.forged("assessed")
        with ON:
            st, out = self.post(f"/cases/{cid}/enter-check", {})
            self.assertEqual((st, out["error"]), (409, "sign_off"))
            c = self.desk.get(cid)
            self.assertEqual((c["state"], c["route"], c["reasons"], c["next_step"], c["calc"]["sent_back_by"]),
                             ("assessed", "review", [LINE], "queue", c["execution_id"]))
            st, out = self.post(f"/cases/{cid}/enter-check", {})                       # n8n's retry: no change
            self.assertEqual((st, out["error"]), (409, "state"))
            self.assertEqual(self.desk.get(cid)["reasons"], [LINE])
        cid = self.forged("assessed")
        st, c = self.post(f"/cases/{cid}/enter-check", {})                              # off
        self.assertEqual((st, c["id"], c["member"]["member_no"], c["next_step"]), (200, cid, c["member"]["member_no"],
                                                                                    "enter"))

    def test_the_mailing_sends_it_to_the_reviewer(self):
        cid = self.forged("entered")
        with ON, mock.patch.object(calc_legal(), "legal_checks", lambda *a: []):
            st, out = self.post(f"/cases/{cid}/release", self.register(cid))
            self.assertEqual(st, 409)
            c = self.desk.get(cid)
            self.assertEqual((c["state"], c["route"], c["calc"]["entered_as"]), ("assessed", "review", "R-000001"))
            self.assertIn(LINE, c["reasons"])
            self.assertIn("SIGN_OFF_EVERY_CASE: the plan keeps a final sign-off", c["reasons"][-1])

    def test_mutant_the_backstop_ignores_the_switch(self):
        cid = self.forged("assessed")
        real = self.desk.straight_through_holds
        with ON, mock.patch.object(self.desk, "straight_through_holds",
                                   lambda c: real(dict(c)) if not readings.SIGN_OFF_EVERY_CASE else
                                   self.desk.register_gate_holds(c)):
            self.assertEqual(self.post(f"/cases/{cid}/entered", {"legacy_no": "R-000009"})[0], 200)

    def test_the_reconciliation_counts_a_case_out_with_no_person(self):
        """From the facts, not the route: a case sent with no decision whose route says "review" is missed by the
        count of cases routed with no reviewer (it passes vacuously while every route is the reviewer's), and caught by
        the count of cases entered or mailed with no person's decision."""
        sent = self.forged("sent")
        con = self.desk.update(sent, route="review")
        con.commit()
        approved = self.forged("sent")
        con = self.desk.update(approved, decision={"decision": "approve"}, route="review")
        con.commit()
        ok, rep = self.desk.reconcile_straight_through()
        self.assertEqual((ok, rep["out_with_no_person"], rep["out_with_no_person_ids"]), (True, 1, [sent]))   # off
        with ON:
            ok, rep = self.desk.reconcile_straight_through()
        self.assertEqual((ok, rep["out_with_no_person"], rep["out_with_no_person_ids"]), (False, 1, [sent]))
        self.assertEqual((rep["other_routed_unreviewed"], rep["other_unreviewed_without_register"]), (0, []))
        con = self.desk.update(sent, decision={"decision": "approve"}, route="review")
        con.commit()
        with ON:
            ok, rep = self.desk.reconcile_straight_through()
        self.assertEqual((ok, rep["out_with_no_person"]), (True, 0))

    def test_the_count_sees_every_case_written_or_mailing(self):
        """Out with no person: entered, mailing (the statement may be out) and sent, and a case sent back to the
        reviewer after its entry (assessed, its file number kept). Each with no decision is counted."""
        ids = {}
        for state in ("entered", "mailing", "sent", "assessed"):
            ids[state] = self.forged(state)
            con = self.desk.update(ids[state], route="review", legacy_no=f"R-00010{len(ids)}")
            con.commit()
        quiet = self.forged("assessed")                                                 # nothing written: not out
        con = self.desk.update(quiet, route="review")
        con.commit()
        with ON:
            ok, rep = self.desk.reconcile_straight_through()
        self.assertEqual((ok, sorted(rep["out_with_no_person_ids"])), (False, sorted(ids.values())))


    def test_known_limit_a_recorded_confirmation_fails_the_reconciliation(self):
        """Pinned as a known limit (README, Limits): with CONFIRM_UNCHANGED_BY_MAIL off, an unchanged recompute is
        recorded `confirmed`, entering and mailing nothing; with the switch on, the reconciliation still lists it as
        routed with no reviewer. Nothing went out: the count of cases out with no person is 0."""
        cid = self.forged("assessed")
        con = self.desk.update(cid, state="confirmed", route="confirmed",
                               calc={"kind": "recompute", "no_entry": True, "monthly": 1000.0})
        con.commit()
        self.assertTrue(self.desk.reconcile_straight_through()[0])
        with ON:
            ok, rep = self.desk.reconcile_straight_through()
        self.assertEqual((ok, rep["other_unreviewed_without_register"], rep["out_with_no_person"]), (False, [cid], 0))


def calc_legal():
    import calc
    return calc


class Recompute(unittest.TestCase):
    """A year-end recompute whose amount is unchanged is confirmed by mail with no reviewer (R32): with the switch on,
    it waits for the reviewer, and the approval mails the confirmation, with nothing entered (test_recompute.DeskFlow's
    helpers, the s. 8503 and s. 72 checks stubbed as there)."""

    setUp, tearDown, post, drive, sent_retirement = (trc.DeskFlow.setUp, trc.DeskFlow.tearDown, trc.DeskFlow.post,
                                                     trc.DeskFlow.drive, trc.DeskFlow.sent_retirement)
    M = trc.DeskFlow.M

    def test_the_confirmation_waits_then_is_mailed_on_approval(self):
        oid = self.sent_retirement(self.M)
        self.post("/clock", {"today": "2027-01-20"})
        rid = self.post("/recompute/scan")[1]["opened"][0]
        with ON:
            c = self.drive(rid, trc.now_member(self.M, 64000.0, bonus=2500.0))
            self.assertEqual((c["state"], c["route"], c["reasons"], c["next_step"]),
                             ("assessed", "review", [LINE], "queue"))
            self.assertEqual(self.post(f"/cases/{rid}/mailing", {})[0], 409)                 # nothing mailed
            self.assertEqual(self.post(f"/cases/{rid}/queue", {"resume_url": "http://n8n:5678/webhook-waiting/2"})[0], 200)
            h = self.desk.UI.__new__(self.desk.UI)
            h.html = lambda status, title, body: None
            with mock.patch.object(self.desk.urllib.request, "urlopen"):
                h.decide(rid, {"decision": "approve", "count": "0"})
            c = self.desk.get(rid)
            self.assertEqual((c["state"], c["next_step"]), ("approved", "send"))             # no entry: a confirmation
            self.assertEqual(self.post(f"/cases/{rid}/mailing", {})[0], 200)
            self.assertEqual(self.post(f"/cases/{rid}/sent", {"to": "x"})[0], 200)
            # the recompute went out on approval; the statement it recomputes was sent with no person before the switch
            # was turned on, and the reconciliation lists it (README: set the switch before a desk starts)
            ok, rep = self.desk.reconcile_straight_through()
            self.assertEqual((ok, rep["out_with_no_person_ids"]), (False, [oid]))

    def test_a_confirmation_assessed_before_the_switch_mails_nothing(self):
        """Assessed with the switch off (route "confirm", nothing to enter), then walked with it on: the robot reads the
        register and writes nothing, and the release sends the confirmation back to the reviewer, not mailed."""
        self.sent_retirement(self.M)
        self.post("/clock", {"today": "2027-01-20"})
        rid = self.post("/recompute/scan")[1]["opened"][0]
        c = self.drive(rid, trc.now_member(self.M, 64000.0, bonus=2500.0))
        self.assertEqual((c["route"], c["next_step"]), ("confirm", "send"))
        resumed = []
        with ON, mock.patch.object(self.desk, "hook", resumed.append):
            w = n8n_walk.Walk(self, rid, c["lease_exec"] or "x-confirm").run()
            self.assertEqual((w.writes(), w.stopped[:2]), ([], ("error", "Check before the status")))
            c = self.desk.get(rid)
            self.assertEqual((c["state"], c["route"], c["failed"], c["next_step"], resumed),
                             ("assessed", "review", 0, "queue", [rid]))
            self.assertIn(LINE, c["reasons"])

    def test_off_it_is_mailed_with_no_reviewer(self):
        self.sent_retirement(self.M)
        self.post("/clock", {"today": "2027-01-20"})
        rid = self.post("/recompute/scan")[1]["opened"][0]
        c = self.drive(rid, trc.now_member(self.M, 64000.0, bonus=2500.0))
        self.assertEqual((c["route"], c["next_step"]), ("confirm", "send"))

    def test_waiting_for_the_final_figure_is_not_routed(self):
        self.sent_retirement(self.M)
        self.post("/clock", {"today": "2027-01-20"})
        rid = self.post("/recompute/scan")[1]["opened"][0]
        with ON:
            c = self.drive(rid, trc.now_member(self.M, None))
        self.assertEqual((c["state"], c["route"], c["reasons"]), ("awaiting_final", "wait", []))


if __name__ == "__main__":
    unittest.main()
