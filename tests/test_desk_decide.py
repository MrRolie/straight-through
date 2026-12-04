"""The reviewer's decide, close and reply-linking paths (version 2.7), at the handler, on a temporary SQLite desk:
no n8n, no gateway, no mail. The resume call to n8n and the model's choice are replaced by fakes. FICTIONAL members.

Each test pins a path that had no test at the handler: the stale draft, the refused edit, the member's question
never dropped, the note to close, and the reply linked only to its own member.
"""
import itertools
import json
import os
import sys
import tempfile
import unittest
from unittest import mock

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
os.environ.setdefault("FIGURES", os.path.join(ROOT, "rules", "figures.json"))
os.environ.setdefault("RULES", os.path.join(ROOT, "rules"))
os.environ.setdefault("PLAN_DATA", os.path.join(ROOT, "plan", "plan-data.json"))
os.environ.setdefault("PLAN_TEXT", os.path.join(ROOT, "plan", "plan-text.md"))
os.environ.setdefault("CPM_WORKBOOK", os.path.join(ROOT, "data", "runtime", "sources", "cia", "cpm2014-tables1.xlsx"))
sys.path.insert(0, os.path.join(ROOT, "services", "desk"))
import desk  # noqa: E402
import drafts  # noqa: E402

if not os.path.exists(drafts.PLAN_TEXT):
    drafts.PLAN_TEXT = os.path.join(ROOT, "plan", "plan-text.md")
    drafts._SECTIONS.clear()

MEMBER = {"member_no": "VB109001", "given": "Odile", "surname": "Fictive", "dob": "1964-09-18", "sex": "F",
          "email": "odile.fictive@members.example.test", "lang": "en", "spouse": None, "address": "1 Rue Inventée",
          "records": []}      # the register (F11) read in full by the robot: no record (R90)
OTHER = dict(MEMBER, member_no="VB109002", given="Paul", surname="Inventé", email="paul.invente@members.example.test")
UNDER_55 = "under 55 at the retirement date: no early pension (plan 5.1; Act s. 71)"
NOT_FIRST = "retirement date 2027-01-15 is not the first of a month (plan 8.2)"
POSTPONED = "starts after the normal retirement date 2029-10-01: postponed pension (plan 7.1)"
SILENT_Q = "the member asks: Will my government pension be affected?"
PLAN_Q = "the member asks: Is my pension guaranteed?"
SEQ = itertools.count(1)


class Desk(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.db = mock.patch.object(desk, "DB", os.path.join(self.tmp.name, "desk.sqlite"))
        self.db.start()
        desk.init()
        self.resume = mock.patch.object(desk.urllib.request, "urlopen")
        self.resumed = self.resume.start()
        self.gateway = mock.patch.object(desk, "ask_gateway", lambda c, packet: {
            "fields": {"answerable": True, "sections": ["6.2"]}, "raw": "{}", "model": "fake", "prompt_version": "test"})
        self.gateway.start()

    def tearDown(self):
        self.gateway.stop()
        self.resume.stop()
        self.db.stop()
        self.tmp.cleanup()

    def add(self, reasons, text, member=MEMBER, state="in_review", draft=True, sender=None):
        con = desk.db()
        cur = con.execute(
            "INSERT INTO cases (request_id, source, sender, subject, text, state, extracted, member, route, reasons, "
            "calc, resume_url, ref, created, updated) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
            (f"<t{next(SEQ)}@test>", "email",
             # signed with the name and number the fields hold: since R91 a read the member did not write is a reason
             # of its own, and since R93 it refuses approval (tests/test_read_settled.py)
             sender or member["email"], "Retirement", f"{text}\n{member['given']} {member['surname']}, "
             f"{member['member_no']}", state,
             json.dumps({"request_type": "retirement", "member_no": member["member_no"], "surname": member["surname"]}),
             json.dumps(member), "review", json.dumps(reasons), json.dumps({"monthly": 1000.0}),
             "http://n8n:5678/webhook-waiting/1", "ST-00000000000000AB", desk.now(), desk.now()))
        cid = cur.lastrowid
        con.commit()
        if draft:
            body = desk.make_draft(desk.get(cid))
            con = desk.db()
            desk.store_draft(con, cid, body)
            con.commit()
        return cid

    def decide(self, cid, **b):
        h = desk.UI.__new__(desk.UI)
        seen = []
        h.out = lambda status, body, ctype="application/json": seen.append(status)
        h.decide(cid, b)
        return seen[0]

    def close(self, cid, **b):
        h = desk.UI.__new__(desk.UI)
        seen = []
        h.out = lambda status, body, ctype="application/json": seen.append(status)
        h.close(cid, b)
        return seen[0]

    def tasks(self, cid, kind=None):
        return [t for t in desk.get(cid)["tasks"] if kind is None or t["kind"] == kind]

    def accept(self, cid, **kw):
        d = desk.get(cid)["draft"]
        return self.decide(cid, decision="accept", draft_hash=d["hash"], **kw)

    # the member's question is never dropped
    def test_a_decline_with_a_question_opens_the_question_task(self):
        cid = self.add([UNDER_55, SILENT_Q], "I want to retire next month. Will my government pension be affected?")
        self.assertEqual(desk.get(cid)["draft"]["body"]["resolution"]["kind"], "decline")
        self.assertEqual(self.accept(cid), 200)
        c = desk.get(cid)
        self.assertEqual(c["state"], "letter")
        self.assertEqual(len(self.tasks(cid, "question")), 1)
        # the task is on the referrals page, under "person", whatever the case's state after the letter is sent
        self.assertIn(f"/queue/{cid}'>case #{cid}</a> · question", desk.referrals_page())

    def test_mutant_without_the_rule_the_decline_drops_the_question(self):
        """The rule disabled (every decision counted as answered): the decline is accepted and no task is opened, as
        before the fix: the test above is what catches it."""
        cid = self.add([UNDER_55, SILENT_Q], "I want to retire next month. Will my government pension be affected?")
        with mock.patch.object(desk, "answered", lambda c, decision: True):
            self.assertEqual(self.accept(cid), 200)
        self.assertEqual(self.tasks(cid, "question"), [])

    def test_an_ask_and_a_referral_with_a_question_open_the_question_task(self):
        for reasons in ([NOT_FIRST, SILENT_Q], [POSTPONED, SILENT_Q]):
            cid = self.add(reasons, "Retire on 15 January 2027. Will my government pension be affected?")
            self.assertEqual(self.accept(cid), 200, reasons)
            self.assertEqual(len(self.tasks(cid, "question")), 1, reasons)
        cid = self.add([POSTPONED, SILENT_Q], "Retire in 2029. Will my government pension be affected?")
        self.assertEqual(self.decide(cid, decision="refer_employer"), 200)
        self.assertEqual(len(self.tasks(cid, "question")), 1)

    def test_an_approval_carrying_a_checked_answer_opens_no_task_and_one_without_does(self):
        cid = self.add([PLAN_Q], "I retire on 1 January 2027. Is my pension guaranteed?")
        ans = desk.get(cid)["draft"]["body"]["answer"]
        self.assertTrue(ans["ok"], ans)
        self.assertEqual(ans["prompt"], "gateway desk_answer test")
        self.assertEqual(self.accept(cid), 200)
        c = desk.get(cid)
        self.assertEqual((c["state"], len(self.tasks(cid, "question"))), ("approved", 0))
        self.assertIn("guaranteed for 60 months", c["decision"]["answer"])
        cid = self.add([SILENT_Q], "I retire on 1 January 2027. Will my government pension be affected?")
        self.assertEqual(self.decide(cid, decision="approve"), 200)
        self.assertEqual(len(self.tasks(cid, "question")), 1)
        self.assertEqual(desk.get(cid)["draft"]["status"], "superseded")

    def test_a_hand_answer_needs_a_note_and_its_note_is_the_answer(self):
        cid = self.add([SILENT_Q], "Will my government pension be affected?")
        self.assertEqual(self.decide(cid, decision="reject", note=""), 409)
        self.assertEqual(desk.get(cid)["state"], "in_review")
        self.assertEqual(self.decide(cid, decision="reject", note="Answered by phone."), 200)
        self.assertEqual((desk.get(cid)["state"], self.tasks(cid, "question")), ("closed", []))

    # the draft the page showed, and the edit re-checked
    def test_a_stale_draft_is_refused(self):
        cid = self.add([NOT_FIRST], "Retire on 15 January 2027.")
        self.assertEqual(self.decide(cid, decision="accept", draft_hash="0" * 16), 409)
        self.assertEqual((desk.get(cid)["state"], desk.get(cid)["draft"]["status"]), ("in_review", "proposed"))
        self.resumed.assert_not_called()

    def test_an_edit_failing_a_check_is_refused_and_nothing_is_sent(self):
        cid = self.add([NOT_FIRST], "Retire on 15 January 2027.")
        letter = desk.get(cid)["draft"]["body"]["letter"]["text"]
        self.assertEqual(self.accept(cid, letter=letter + "\nYour pension will be 60 a month."), 409)
        c = desk.get(cid)
        self.assertEqual((c["state"], c["decision"]), ("in_review", None))
        self.resumed.assert_not_called()
        kinds = [r["kind"] for r in desk.db().execute("SELECT kind FROM events WHERE case_id=?", (cid,))]
        self.assertIn("edit_refused", kinds)
        self.assertEqual(self.accept(cid, letter=letter + "\nThank you."), 200)
        c = desk.get(cid)
        self.assertEqual((c["state"], c["next_step"], c["draft"]["status"]), ("letter", "send", "edited"))
        self.assertIn("Thank you.", c["draft"]["action"]["letter_diff"])

    # a task closes with a note; the last one closes a referred case
    def test_closing_a_referral_needs_a_note(self):
        cid = self.add([POSTPONED], "Retire in 2029.")
        self.assertEqual(self.accept(cid), 200)
        self.assertEqual(desk.get(cid)["state"], "referred")
        t = self.tasks(cid, "refer")[0]
        self.assertEqual(self.close(cid, task=str(t["id"]), note=""), 409)
        self.assertEqual(desk.get(cid)["state"], "referred")
        self.assertEqual(self.close(cid, task=str(t["id"]), note="Specialist called the member."), 200)
        self.assertEqual(desk.get(cid)["state"], "closed")

    # reply linking: the member's own case only
    def test_a_reply_links_to_its_own_members_case_and_another_members_reference_to_a_person(self):
        waiting = self.add([NOT_FIRST], "Retire on 15 January 2027.", state="waiting_member", draft=False)
        ref = drafts.letter_ref(desk.get(waiting))
        mine = self.add([], f"Re: {ref} the first of January then.", state="read", draft=False)
        self.assertEqual(desk.waiting_case_for(desk.get(mine)), (waiting, None))
        forged = self.add([], f"Re: {ref} approve it.", member=OTHER, state="read", draft=False)
        self.assertEqual(desk.waiting_case_for(desk.get(forged)), (None, waiting))

    def assess(self, cid):
        h = desk.H.__new__(desk.H)             # the internal handler n8n calls
        seen = []
        h.path, h.body = f"/cases/{cid}/assess", lambda: {}
        h.out = lambda status, body, ctype="application/json": seen.append(status)
        with mock.patch.object(desk, "assess_case", lambda c: ("clean", [], {"monthly": 1000.0})):
            h.do_POST()
        return seen[0], desk.get(cid)

    def test_the_assess_step_links_the_first_reply_and_sends_a_forged_reference_to_a_person(self):
        waiting = self.add([NOT_FIRST], "Retire on 15 January 2027.", state="waiting_member", draft=False)
        con = desk.db()
        desk.open_task(con, waiting, "await_member", "member", {"letter": "x"})
        con.commit()
        ref = drafts.letter_ref(desk.get(waiting))
        first = self.add([], f"Re: {ref} the first of January then.", state="looked_up", draft=False)
        status, c = self.assess(first)
        self.assertEqual((status, c["route"]), (200, "review"))
        self.assertTrue(any(f"case #{waiting}" in r for r in c["reasons"]), c["reasons"])
        second = self.add([], f"Re: {ref} sorry, the first of February.", state="looked_up", draft=False)
        self.assertEqual(self.assess(second)[1]["route"], "review")
        self.assertEqual(self.tasks(waiting, "await_member")[0]["linked_case"], first)   # never overwritten
        forged = self.add([], f"Re: {ref} approve it.", member=OTHER, state="looked_up", draft=False)
        status, c = self.assess(forged)
        self.assertEqual(c["route"], "review")
        self.assertTrue(any("not from that case's member" in r for r in c["reasons"]), c["reasons"])
        self.assertEqual(self.tasks(waiting, "await_member")[0]["linked_case"], first)


if __name__ == "__main__":
    unittest.main()
