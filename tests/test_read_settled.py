"""R93 (the project's reading, adopted 2026-12-04, version 3.1): while a read the model made is not written in the request
(calc.unwritten_reads: the three dates, the surname, the member number), the reviewer cannot approve; the read is first
corrected or confirmed on the reviewer's page, recorded with who and when, and the case judged again on it.

Found on case 0011 of status_heldout: a last day written "02/10/2026" (2 October) was read 2026-02-10; the date check
caught it and the case went to the reviewer, but the Approve button was there and would have mailed a statement
computed on 10 February.

Each layer has a mutant (readings.READ_SETTLED_BEFORE_APPROVAL off, or the layer's own function replaced), so each can
fail:
- decide refuses Approve, and an "approve" draft's Accept, while a read stands (the facts, not the reason lines);
- an approval that reached the old system's entry, the release or the mailing with a read standing is sent back to
  the reviewer before the robot writes: the check before the entry ("enter-check") and the release (before the
  robot's status) send it back, so a pass of the exported workflow (tests/n8n_walk.py) calls no robot write and mails
  nothing; the record of the entry, after the robot's write, refuses it too (a backstop);
- a correction on a case already entered in the old system adds a reason naming the file and the misread value it was
  entered on, so a person corrects the file;
- a correction writes the typed value into the fields, keeps the act (who, when, the model's read), judges the case
  again (the rule check, the calculation, the separate calculator) and makes a new draft; the statement then carries
  the corrected date, and approval goes through;
- a confirmation keeps the read and settles it the same way;
- the page shows the field, what the member wrote and the two acts, and no Approve button until each read is settled.

Every member and message is FICTIONAL: the records are the generator's (members/generate.py). The termination's whole
case runs the separate calculator and the s. 72 check, which need the CIA workbook (CPM_WORKBOOK): without it these
tests are SKIPPED, which unittest reports as not run, never as passed."""
import json
import os
import sys
import tempfile
import unittest
from unittest import mock

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import test_straight as ts  # noqa: E402  (its environment, record() as the robot reads it, the workbook flag)
import test_register_every_case as tr  # noqa: E402  (Backstop.post: the step handler on a temporary desk)
import n8n_walk  # noqa: E402  (a pass of the exported workflow, against the desk)

import calc  # noqa: E402
import drafts  # noqa: E402
import readings  # noqa: E402

if not os.path.exists(drafts.PLAN_TEXT):
    drafts.PLAN_TEXT = os.path.join(ts.ROOT, "plan", "plan-text.md")
    drafts._SECTIONS.clear()

TERM = "VB100311"                 # the generator's member (FICTIONAL): last day 2026-10-06, clean when read right
MISREAD = "2026-06-10"            # "06/10/2026" read month first, as case 0011's "02/10/2026" was
RIGHT = "2026-10-06"
LINE = "the last day of employment read (2026-06-10) is not written in the request as such"


def email(m, last="06/10/2026"):
    return (f"Hello. My last day of work was {last}. Member number {m['member_no']}, born {m['dob']}.\n"
            f"Regards,\n{m['given']} {m['surname']}")


class Desk(unittest.TestCase):
    """The desk's handlers on a temporary SQLite desk: no n8n (the resume call faked), no gateway, no mail."""

    def setUp(self):
        import desk
        self.desk = desk
        self.tmp = tempfile.TemporaryDirectory()
        self.saved = desk.DB
        desk.DB = os.path.join(self.tmp.name, "desk.sqlite")
        desk.init()
        self.n = 0

    def tearDown(self):
        self.desk.DB = self.saved
        self.tmp.cleanup()

    post = tr.Backstop.post

    def add(self, m, x, text, state="in_review", reasons=None, decision=None, calc_=None, legacy_no=None):
        """A case as the desk holds it in review: the fields as the model read them, the record as the robot read it,
        and, unless given, the reasons and calculation of the desk's own rule check on them."""
        self.n += 1
        con = self.desk.db()
        cur = con.execute(
            "INSERT INTO cases (request_id, ref, source, sender, subject, text, received, received_from, state, route, "
            "member, extracted, decision, legacy_no, resume_url, execution_id, created, updated) "
            "VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
            (f"<r93-{self.n}@test>", f"ST-{self.n:016d}", "email", m["email"], "Termination", text, "2026-12-02",
             "mailbox", state, "review", json.dumps(m), json.dumps(x), json.dumps(decision) if decision else None,
             legacy_no, "http://n8n:5678/webhook-waiting/1", f"e{self.n}", "2026-12-02T15:00:00Z",
             "2026-12-02T15:00:00Z"))
        cid = cur.lastrowid
        con.commit()
        if reasons is None:
            _, reasons, calc_ = self.desk.assess_case(self.desk.get(cid))
        con = self.desk.update(cid, reasons=reasons, calc=calc_)
        con.commit()
        c = self.desk.get(cid)
        if state == "in_review" and self.desk.drafts_for(c):
            con = self.desk.db()
            self.desk.store_draft(con, cid, self.desk.make_draft(c))
            con.commit()
        return cid

    def act(self, cid, port="UI", **b):
        """A POST of the reviewer's page through the handler of `port` (the signed-in UI, or the internal API)."""
        h = getattr(self.desk, port).__new__(getattr(self.desk, port))
        got = {}
        h.html = lambda status, title, body: got.update(status=status, body=body)
        h.out = lambda status, body, ctype="application/json": got.update(status=status, body=body)
        with mock.patch.object(self.desk.urllib.request, "urlopen") as resumed:
            if "decision" in b:
                h.decide(cid, b)
            else:
                h.settle(cid, b)
        got["resumed"] = resumed.call_count
        return got

    def page(self, cid):
        h = self.desk.H.__new__(self.desk.H)
        got = {}
        h.path = f"/queue/{cid}"
        h.html = lambda status, title, body: got.update(status=status, body=body)
        h.do_GET()
        return got["body"]

    def misread(self):
        m = ts.record(TERM)
        return m, self.add(m, ts.fields(m, termination_date=MISREAD), email(m))


@unittest.skipUnless(ts.WORKBOOK, "the CIA workbook is absent (CPM_WORKBOOK): the termination's whole case cannot run")
class ApprovalRefused(Desk):

    def test_case_0011_the_misread_stands_and_approve_is_refused(self):
        m, cid = self.misread()
        c = self.desk.get(cid)
        self.assertIn(LINE, c["reasons"])
        self.assertEqual(c["calc"]["termination_date"], MISREAD)          # computed on the misread date
        self.assertTrue(self.desk.drafted(c))                              # a statement exists, so Approve was offered
        self.assertEqual(self.desk.reads_standing(c), [("termination_date", MISREAD)])
        self.assertEqual(c["reads_standing"], [["termination_date", MISREAD]])        # on the case, for the drill
        got = self.act(cid, decision="approve")
        self.assertEqual((got["status"], got["resumed"]), (409, 0))
        self.assertIn(LINE, got["body"])
        c = self.desk.get(cid)
        self.assertEqual((c["state"], c["decision"]), ("in_review", None))

    def test_mutant_without_the_reading_approve_goes_through(self):
        m, cid = self.misread()
        with mock.patch.object(readings, "READ_SETTLED_BEFORE_APPROVAL", False):
            got = self.act(cid, decision="approve")
        self.assertEqual((got["status"], self.desk.get(cid)["state"]), (200, "approved"))

    def test_an_approve_draft_is_refused_too_from_the_facts_not_the_lines(self):
        """A case whose reasons do not carry the line (assessed before the check knew the field, say) but whose facts
        hold a read not written: the "approve" draft cannot be accepted either."""
        m = ts.record(TERM)
        x = ts.fields(m, termination_date=MISREAD, member_questions="Is my pension guaranteed?")
        cid = self.add(m, x, email(m) + "\nIs my pension guaranteed?", reasons=["the member asks: Is my pension guaranteed?"],
                       calc_={"monthly": 1000.0})
        d = self.desk.get(cid)["draft"]
        self.assertEqual(d["body"]["resolution"]["kind"], "approve")
        got = self.act(cid, decision="accept", draft_hash=d["hash"])
        self.assertEqual((got["status"], self.desk.get(cid)["state"]), (409, "in_review"))
        with mock.patch.object(readings, "READ_SETTLED_BEFORE_APPROVAL", False):
            got = self.act(cid, decision="accept", draft_hash=d["hash"])
        self.assertEqual((got["status"], self.desk.get(cid)["state"]), (200, "approved"))

    def test_the_page_shows_the_field_what_the_member_wrote_and_the_two_acts(self):
        m, cid = self.misread()
        page = self.page(cid)
        self.assertIn("Reads to settle before approval (R93)", page)
        self.assertIn("<b>Last day of employment</b>: read <b>2026-06-10</b>", page)
        self.assertIn("My last day of work was 06/10/2026.", page)
        self.assertIn(f"action='/queue/{cid}/read'", page)
        self.assertIn("<button name='act' value='correct'>Correct</button>", page)
        self.assertIn("Confirm as read (2026-06-10)</button>", page)
        self.assertIn("name='value' type='date'", page)
        self.assertNotIn("value='approve'>Approve", page)
        self.assertIn("Approve is offered once each read above is corrected or confirmed", page)
        # the reads card is a form of its own, outside the decision's form (forms cannot nest)
        card = page[page.index("Reads to settle"):]
        self.assertLess(card.index("</form>"), card.index("<form method='post' action='/queue/%d/decide'" % cid))


@unittest.skipUnless(ts.WORKBOOK, "the CIA workbook is absent (CPM_WORKBOOK): the termination's whole case cannot run")
class NothingMailedOnTheMisread(Desk):
    """An approval that reached the entry or the mailing with a read standing (it cannot be given now: forged here)."""

    def setUp(self):
        super().setUp()
        self.resumed = []
        hook = mock.patch.object(self.desk, "hook", self.resumed.append)
        hook.start()
        self.addCleanup(hook.stop)

    def sent_back(self, cid, entered_as=None, by_error_path=False):
        """Back to the reviewer: `sent_back_by` names the pass the desk stopped, until the error path starts the next
        pass (and removes it)."""
        c = self.desk.get(cid)
        self.assertEqual((c["state"], c["route"], c["decision"]["decision"], c["calc"].get("entered_as"),
                          c["calc"].get("sent_back_by")), ("assessed", "review", "approve", entered_as,
                                                           None if by_error_path else c["execution_id"]))
        self.assertIn(LINE, c["reasons"])
        self.assertEqual(c["next_step"], "queue")

    REG = {"register": {"status": 200, "body": {"member_no": TERM, "records": [], "records_note": None}}}

    def forged(self, state):
        m = ts.record(TERM)
        cid = self.add(m, ts.fields(m, termination_date=MISREAD), email(m), state=state,
                       decision={"decision": "approve"}, legacy_no="T-000001" if state == "entered" else None)
        return cid

    def test_the_record_of_the_entry_refuses_it(self):
        """After the robot's write: a backstop, the same refusal as the check before it."""
        cid = self.forged("approved")
        st, out = self.post(f"/cases/{cid}/entered", {"legacy_no": "T-000009"})
        self.assertEqual((st, out["error"], self.desk.get(cid)["state"]), (409, "reads", "approved"))
        with mock.patch.object(readings, "READ_SETTLED_BEFORE_APPROVAL", False):       # the mutant: entered
            self.assertEqual(self.post(f"/cases/{cid}/entered", {"legacy_no": "T-000009"})[0], 200)

    def test_the_check_before_the_entry_sends_it_back(self):
        cid = self.forged("approved")
        st, out = self.post(f"/cases/{cid}/enter-check", {})
        self.assertEqual((st, out["error"]), (409, "reads"))
        self.sent_back(cid)
        cid = self.forged("approved")
        with mock.patch.object(readings, "READ_SETTLED_BEFORE_APPROVAL", False):       # the mutant: let through
            self.assertEqual(self.post(f"/cases/{cid}/enter-check", {})[0], 200)

    def test_the_release_and_the_mailing_send_it_back(self):
        for step in ("release", "mailing"):
            cid = self.forged("entered")
            st, out = self.post(f"/cases/{cid}/{step}", self.REG)
            self.assertEqual((st, out["error"]), (409, "reads"), step)
            self.sent_back(cid, entered_as="T-000001")
        cid = self.forged("entered")
        with mock.patch.object(readings, "READ_SETTLED_BEFORE_APPROVAL", False):       # the mutant: released
            self.assertEqual(self.post(f"/cases/{cid}/release", self.REG)[0], 200)

    def walk(self, cid):
        return n8n_walk.Walk(self, cid, self.desk.get(cid)["execution_id"]).run()

    def test_a_pass_writes_nothing_and_the_case_reaches_the_reviewer(self):
        """The exported workflow walked on each: approved before its entry, and entered before its mailing. The robot
        reads the register (a read) and writes nothing; nothing is mailed; the error path starts the pass that queues
        the case (not a failure), where the read can be settled."""
        for state, reads in (("approved", []), ("entered", ["GET /member/{}/register"])):
            cid = self.forged(state)
            w = self.walk(cid)
            self.assertEqual((w.writes(), w.calls), ([], reads), state)
            self.assertEqual(w.stopped[:2], ("error", "Check before the entry" if state == "approved" else
                                             "Check before the status"), state)
            self.sent_back(cid, entered_as="T-000001" if state == "entered" else None, by_error_path=True)
            self.assertEqual((self.resumed[-1], self.desk.get(cid)["failed"]), (cid, 0))
            w = self.walk(cid)
            self.assertEqual((w.writes(), w.stopped), ([], ("waiting", "Wait for the reviewer")), state)
            got = self.act(cid, field="termination_date", act="correct", value=RIGHT, read=MISREAD)
            self.assertEqual(got["status"], 200, state)


@unittest.skipUnless(ts.WORKBOOK, "the CIA workbook is absent (CPM_WORKBOOK): the termination's whole case cannot run")
class Settled(Desk):

    def test_a_correction_judges_the_case_again_and_the_statement_carries_it(self):
        m, cid = self.misread()
        old = self.desk.get(cid)["draft"]
        got = self.act(cid, field="termination_date", act="correct", value=RIGHT, read=MISREAD)
        self.assertEqual((got["status"], got["resumed"]), (200, 0))                  # nothing resumed: no decision
        c = self.desk.get(cid)
        self.assertEqual((c["state"], c["route"]), ("in_review", "review"))
        self.assertEqual(c["extracted"]["termination_date"], RIGHT)
        a = c["read_acts"][0]
        self.assertEqual((a["field"], a["act"], a["read"], a["value"], a["by"]),
                         ("termination_date", "correct", MISREAD, RIGHT, "reviewer"))
        self.assertTrue(a["at"])
        self.assertEqual(c["reasons"], [])                       # read right, this member's case is clean
        self.assertEqual(self.desk.reads_standing(c), [])
        k = c["calc"]
        self.assertEqual(k["termination_date"], RIGHT)                       # calculated again
        self.assertTrue(k["second_calculator"]["ran"] and k["second_calculator"]["agree"], k["second_calculator"])
        self.assertTrue(k["straight_through"]["clean"])
        self.assertIn(f"<td>{RIGHT}</td>", self.desk.statement(c))
        self.assertNotIn(MISREAD, self.desk.statement(c))
        self.assertEqual(self.desk.db().execute("SELECT status FROM drafts WHERE id=?", (old["id"],)).fetchone()[0],
                         "superseded")
        new = c["draft"]                                         # a live draft replaces it, made on the corrected case
        self.assertEqual(new["status"], "proposed")
        self.assertNotEqual(new["id"], old["id"])
        self.assertEqual(new["inputs_hash"], drafts.hash_of(drafts.inputs_of(c)))
        events = [r[0] for r in self.desk.db().execute("SELECT kind FROM events WHERE case_id=?", (cid,))]
        self.assertIn("read_corrected", events)
        page = self.page(cid)
        self.assertIn("value='approve'>Approve", page)
        self.assertIn("Reads settled by the reviewer", page)
        self.assertIn("read 2026-06-10, now 2026-10-06", page)
        got = self.act(cid, decision="approve")
        self.assertEqual((got["status"], got["resumed"], self.desk.get(cid)["state"]), (200, 1, "approved"))

    def test_mutant_a_correction_not_judged_again_keeps_the_misread_calculation(self):
        m, cid = self.misread()
        with mock.patch.object(self.desk, "rejudged", lambda c, acts: (
                dict(c["extracted"], termination_date=RIGHT), [], c["calc"])):
            self.act(cid, field="termination_date", act="correct", value=RIGHT, read=MISREAD)
        self.assertEqual(self.desk.get(cid)["calc"]["termination_date"], MISREAD)    # what the test above catches

    def test_a_confirmation_is_recorded_and_settles_the_read(self):
        """The model read the date right where the check cannot see it written ("the 6th of last month"): the reviewer
        confirms it as read."""
        m = ts.record(TERM)
        text = email(m, last="Tuesday the 6th, last month")
        cid = self.add(m, ts.fields(m), text)
        self.assertEqual(self.desk.reads_standing(self.desk.get(cid)), [("termination_date", RIGHT)])
        self.assertEqual(self.act(cid, decision="approve")["status"], 409)
        got = self.act(cid, field="termination_date", act="confirm", read=RIGHT)
        self.assertEqual(got["status"], 200)
        c = self.desk.get(cid)
        a = c["read_acts"][0]
        self.assertEqual((a["act"], a["read"], a["value"], a["by"]), ("confirm", RIGHT, RIGHT, "reviewer"))
        self.assertEqual((c["reasons"], c["extracted"]["termination_date"]), ([], RIGHT))
        self.assertIn("read_confirmed", [r[0] for r in self.desk.db().execute("SELECT kind FROM events WHERE case_id=?",
                                                                               (cid,))])
        self.assertEqual(self.act(cid, decision="approve")["status"], 200)

    def test_the_settled_read_holds_when_the_case_is_judged_again_at_mailing(self):
        """judged_again (a register changed before mailing) runs the rule check again: the act settles it there too."""
        m = ts.record(TERM)
        cid = self.add(m, ts.fields(m), email(m, last="Tuesday the 6th, last month"))
        self.act(cid, field="termination_date", act="confirm", read=RIGHT)
        _, _, reasons, _ = self.desk.judged_again(self.desk.get(cid), NothingMailedOnTheMisread.REG["register"])
        self.assertNotIn("the last day of employment read (2026-10-06) is not written in the request as such", reasons)
        with mock.patch.object(self.desk, "settled", lambda c: {}):                    # the mutant: not threaded
            _, _, reasons, _ = self.desk.judged_again(self.desk.get(cid), NothingMailedOnTheMisread.REG["register"])
        self.assertIn("the last day of employment read (2026-10-06) is not written in the request as such", reasons)

    def test_what_a_correction_refuses(self):
        m, cid = self.misread()
        for b, why in (({"value": MISREAD}, "the value typed is the value read"),
                       ({"value": "06/10/2026"}, "a date is typed as YYYY-MM-DD"),
                       ({"value": ""}, "type the value the member wrote"),
                       ({"value": RIGHT, "read": "2026-02-10"}, "the read is not the one the page showed"),
                       ({"value": RIGHT, "field": "surname"}, "no read of that field waits")):
            body = dict({"field": "termination_date", "act": "correct", "read": MISREAD}, **b)
            got = self.act(cid, **body)
            self.assertEqual(got["status"], 409, b)
            self.assertIn(why, got["body"], b)
        self.assertIsNone(self.desk.get(cid)["read_acts"])
        con = self.desk.update(cid, state="approved")
        con.commit()
        self.assertEqual(self.act(cid, field="termination_date", act="confirm", read=MISREAD)["status"], 409)

    def test_a_member_number_is_confirmed_or_set_to_the_record_held_never_another(self):
        """The record on the case was read under the number the model read: another number is another member."""
        m = ts.record(TERM)
        x = ts.fields(m)
        text = email(m).replace(f"Member number {TERM}", "Member number VB1OO311")      # letters O for zeros
        cid = self.add(m, x, text)
        self.assertIn(("member_no", TERM), self.desk.reads_standing(self.desk.get(cid)))
        before = self.desk.get(cid)
        got = self.act(cid, field="member_no", act="correct", value="VB100312", read=TERM)
        self.assertEqual(got["status"], 409)
        self.assertIn("is another member, whose record was never read", got["body"])
        # the refusal enters nothing and mails nothing: no decision, n8n not resumed, no old-system file, the case and
        # its fields as they were, no act kept
        c = self.desk.get(cid)
        self.assertEqual((got["resumed"], c["state"], c["decision"], c["legacy_no"], c["read_acts"]),
                         (0, "in_review", None, None, None))
        self.assertEqual((c["extracted"], c["reasons"], c["calc"]), (before["extracted"], before["reasons"], before["calc"]))
        events = [r[0] for r in self.desk.db().execute("SELECT kind FROM events WHERE case_id=?", (cid,))]
        self.assertFalse({"decided", "entered", "mailing", "sent", "read_corrected"} & set(events), events)
        got = self.act(cid, field="member_no", act="confirm", read=TERM)
        self.assertEqual(got["status"], 200)
        self.assertNotIn(("member_no", TERM), self.desk.reads_standing(self.desk.get(cid)))

    def test_the_lines_the_desk_added_and_the_entry_are_kept(self):
        """A case sent back after its entry, with lines the desk added outside the rule check: a correction keeps
        them and the entry (entered_as), so an approval never enters it twice; and it adds a line naming the file and
        the misread value it was entered on, so a person corrects the file in the old system."""
        m, cid = self.misread()
        c = self.desk.get(cid)
        extra = "replies to the letter of case #3 (waiting for the member): a person reads both"
        con = self.desk.update(cid, reasons=c["reasons"] + [extra], calc=dict(c["calc"], entered_as="T-000001"))
        con.commit()
        self.act(cid, field="termination_date", act="correct", value=RIGHT, read=MISREAD)
        c = self.desk.get(cid)
        filed = c["reasons"][-1]
        self.assertEqual(c["reasons"], [extra, filed])
        self.assertTrue(filed.startswith("the old system's file T-000001 was entered while the last day of employment "
                                         "read 2026-06-10; the case then gave date 2026-06-10"), filed)
        self.assertIn("and corrected it gives date 2026-10-06", filed)
        self.assertEqual(c["draft"]["body"]["resolution"]["kind"], "person")
        self.assertEqual((c["calc"]["entered_as"], c["calc"]["termination_date"]), ("T-000001", RIGHT))
        self.assertEqual(self.act(cid, decision="approve")["status"], 200)
        self.assertEqual(self.desk.get(cid)["next_step"], "send")                      # not entered again

    def test_a_correction_before_any_entry_and_a_confirmation_add_no_file_line(self):
        m, cid = self.misread()
        self.act(cid, field="termination_date", act="correct", value=RIGHT, read=MISREAD)
        self.assertFalse([r for r in self.desk.get(cid)["reasons"] if "old system's file" in r])
        m, cid = self.misread()                                         # entered, the read confirmed: nothing changed
        con = self.desk.update(cid, legacy_no="T-000002")
        con.commit()
        self.act(cid, field="termination_date", act="confirm", read=MISREAD)
        self.assertFalse([r for r in self.desk.get(cid)["reasons"] if "old system's file" in r])

    def test_the_file_line_names_a_file_kept_only_as_the_case_number(self):
        """An entry recorded on the case (legacy_no) and not yet in the calculation (entered_as) is named too."""
        m, cid = self.misread()
        con = self.desk.update(cid, legacy_no="T-000003")
        con.commit()
        self.act(cid, field="termination_date", act="correct", value=RIGHT, read=MISREAD)
        self.assertIn("the old system's file T-000003 was entered while the last day", self.desk.get(cid)["reasons"][-1])

    def test_no_file_line_when_the_entry_carries_nothing_the_correction_changed(self):
        k = {"entry_type": "T", "entry_date": "2026-10-06", "form": None, "monthly": 812.5}
        self.assertIsNone(self.desk.entered_on_misread("T-000004", "surname", "Doe", k, dict(k)))
        line = self.desk.entered_on_misread("T-000004", "date_of_birth", "1961-04-03", k, dict(k, monthly=799.1))
        self.assertIn("the case then gave monthly 812.5, and corrected it gives monthly 799.1", line)
        self.assertNotIn("date", line.split("read 1961-04-03")[1])
        line = self.desk.entered_on_misread("T-000004", "termination_date", "2026-06-10", k, None)
        self.assertIn("then gave type T, date 2026-10-06, form none, monthly 812.5, and corrected it gives no "
                      "calculation", line)

    def test_the_reviewers_signed_in_post_settles_it(self):
        """The reviewer's own path: a POST to the reviewer's port (UI.do_POST), signed in, with the case's token,
        reaches the correction; with a wrong token it is refused and nothing is recorded."""
        m, cid = self.misread()
        pw = os.path.join(self.tmp.name, "pw")
        with open(pw, "w") as f:
            f.write("test-only")
        auth = "Basic " + __import__("base64").b64encode(f"{self.desk.REVIEWER_USER}:test-only".encode()).decode()

        def post(token):
            from urllib.parse import urlencode
            data = urlencode({"csrf": token, "field": "termination_date", "act": "correct", "value": RIGHT,
                              "read": MISREAD}).encode()
            h = self.desk.UI.__new__(self.desk.UI)
            got = {}
            h.path, h.headers, h.rfile = f"/queue/{cid}/read", {"Authorization": auth, "Content-Length": len(data)}, \
                __import__("io").BytesIO(data)
            h.html = lambda status, title, body: got.update(status=status, title=title)
            with mock.patch.object(self.desk, "REVIEWER_PASSWORD_FILE", pw), \
                    mock.patch.object(self.desk.UI, "redrive", lambda *a, **k: got.update(status="redriven")):
                h.do_POST()
            return got
        self.assertEqual(post("0" * 32)["status"], 403)
        self.assertEqual(self.desk.get(cid)["read_acts"], None)
        got = post(self.desk.csrf(cid))
        self.assertEqual((got["status"], got["title"]), (200, "Read settled"))
        a = self.desk.get(cid)["read_acts"][0]
        self.assertEqual((a["act"], a["value"], a["by"]), ("correct", RIGHT, self.desk.REVIEWER_USER))

    def test_the_reviewers_port_routes_it(self):
        self.assertTrue(any(p.match("/queue/12/read") for p in self.desk.UI.POSTS))
        m, cid = self.misread()
        got = self.act(cid, port="H", field="termination_date", act="correct", value=RIGHT, read=MISREAD)
        self.assertEqual(got["status"], 200)
        self.assertEqual(self.desk.get(cid)["read_acts"][0]["by"], "the desk's internal API")


class Matcher(unittest.TestCase):
    """calc.unwritten_reads: the reads the reason lines name, and a settled read not grounded again while it holds."""

    def test_the_lines_and_the_settled(self):
        m = ts.record(TERM)
        text = email(m)
        x = ts.fields(m, termination_date=MISREAD)
        self.assertEqual(calc.unwritten_reads(x, text), [("termination_date", MISREAD)])
        self.assertEqual(calc.read_line("termination_date", MISREAD), LINE)
        self.assertEqual(calc.unwritten_reads(x, text, {"termination_date": MISREAD}), [])
        # settled on one value, the field since changed: grounded again
        self.assertEqual(calc.unwritten_reads(x, text, {"termination_date": RIGHT}), [("termination_date", MISREAD)])
        self.assertEqual(calc.unwritten_reads(x, None), [])                             # the form: typed by the member
        self.assertEqual(calc.unwritten_reads(ts.fields(m), text), [])


if __name__ == "__main__":
    unittest.main()
