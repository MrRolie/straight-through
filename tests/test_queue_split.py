"""The reviewer's queue in two sections (version 3.2, display only): with SIGN_OFF_EVERY_CASE on, "Ready to approve"
holds the cases that only the plan's final sign-off holds (their one reason is the sign-off line, their live draft is
"approve", a statement is drafted, no read stands under R93, and no other case under its member number or from its address but closed ones), each with its
monthly amount and form; "Needs a person" holds every other case with its reasons, and a line for each other case of
the member that is not closed and that no reason names (the case's page shows it too): "another open request" while
it is open, "was already sent" (or confirmed) once finished, the latter only on a retirement or a termination. With the switch off the page is the one list it was, byte for byte.

What can fail here:
- each condition of desk.ready_to_approve, one at a time, on a case that is otherwise ready (a case with any other
  reason is never ready);
- the page with the switch off against main's rendering of the same cases, written out here apart from the desk;
- display only: rendering the page writes nothing (the database's dump is the same), the reconciliations answer the
  same, and approving a ready case runs the path it ran before.

Every member is FICTIONAL (members/generate.py). Whole cases run the s. 8503 and s. 72 checks and the separate
calculator, which need the CIA workbook (CPM_WORKBOOK): without it they are SKIPPED, which unittest reports as not run,
never as passed."""
import html
import json
import os
import sys
import unittest
from unittest import mock

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import test_sign_off as tso  # noqa: E402  (Flow: the desk's handlers on a temporary desk; the switch; the line)
import test_straight as ts  # noqa: E402
import test_register_every_case as tr  # noqa: E402
import test_recompute as trc  # noqa: E402  (DeskFlow: a sent statement and its year-end recompute)

import drafts  # noqa: E402

ON, LINE = tso.ON, tso.LINE


def main_queue(rows):
    """The queue as main (version 3.1) renders it, for the rows (id, sender, reasons) in review: copied from its code,
    so the desk's page with the switch off is compared with what main printed, not with itself."""
    return ("<h1>Reviewer's queue</h1><p><a href='/'>All cases</a> · <a href='/referrals'>Referrals</a> · "
            "<a href='/waiting'>Waiting for the member</a></p>") + ("".join(
        f"<div class='card'><b><a href='/queue/{r['id']}'>Case #{r['id']}</a></b> · {html.escape(r['sender'] or '')}<ul>"
        + "".join(f"<li>{html.escape(x)}</li>" for x in json.loads(r["reasons"] or "[]")) + "</ul></div>" for r in rows)
        or "<p>Nothing waits.</p>")


@unittest.skipUnless(ts.WORKBOOK, "the CIA workbook is absent (CPM_WORKBOOK): whole cases not run")
class Queue(tso.Flow):

    def page(self):
        h = self.desk.H.__new__(self.desk.H)
        got = {}
        h.path = "/queue"
        h.html = lambda status, title, body: got.update(status=status, title=title, body=body)
        h.do_GET()
        self.assertEqual((got["status"], got["title"]), (200, "Queue"))
        return got["body"]

    def flagged(self):
        """Another member than retirement()'s, so neither case is the other's second case on a member (R82)."""
        m = tr.member("VB100303", records=[])
        return self.looked_up(m, tr.request(m, requested_retirement_date="2027-03-15"))

    def three(self):
        """A clean retirement and a clean termination (ready with the switch on), and a retirement whose date is not
        the first of a month (its own reason: needs a person)."""
        ids = [self.retirement(), self.termination(), self.flagged()]
        for cid in ids:
            self.assess_and_queue(cid)
        return ids

    def case_page(self, cid):
        h = self.desk.H.__new__(self.desk.H)
        got = {}
        h.path = f"/queue/{cid}"
        h.html = lambda status, title, body: got.update(body=body)
        h.do_GET()
        return got["body"]

    def sections(self):
        ready, rest = self.page().split("<h2>Needs a person")
        return ready, rest

    def dump(self):
        return list(self.desk.db().iterdump())

    def test_off_the_page_is_mains_byte_for_byte(self):
        self.assertEqual(self.page(), main_queue([]))                             # nothing waits
        self.three()
        rows = self.desk.db().execute("SELECT id, sender, reasons FROM cases WHERE state='in_review' ORDER BY id").fetchall()
        self.assertEqual(len(rows), 1)                                            # off: the clean ones went through
        self.assertEqual(self.page(), main_queue(rows))
        self.assertNotIn("Ready to approve", self.page())

    def test_off_with_cases_routed_under_the_switch_still_mains(self):
        with ON:
            self.three()
        rows = self.desk.db().execute("SELECT id, sender, reasons FROM cases WHERE state='in_review' ORDER BY id").fetchall()
        self.assertEqual(len(rows), 3)
        self.assertEqual(self.page(), main_queue(rows))                           # the switch turned off again

    def test_on_ready_and_needs_a_person(self):
        with ON:
            ret, term, flag = self.three()
            page = self.page()
        ready, rest = page.split("<h2>Needs a person")
        self.assertIn("<h2>Ready to approve (2)</h2>", ready)
        self.assertIn("(1)</h2>", rest[:10])
        for cid in (ret, term):
            c = self.desk.get(cid)
            self.assertIn(f"<a href='/queue/{cid}'>Case #{cid}</a>", ready)
            self.assertNotIn(f"Case #{cid}<", rest)
            self.assertIn(f"{self.desk.money(c['calc']['monthly'])} a month", ready)
            if c["calc"].get("form"):
                self.assertIn(f"form {c['calc']['form']}", ready)
        self.assertNotIn(f"Case #{flag}<", ready)
        self.assertIn(f"<a href='/queue/{flag}'>Case #{flag}</a>", rest)
        self.assertIn("<li>retirement date 2027-03-15 is not the first of a month (plan 8.2)</li>", rest)
        self.assertIn(f"<li>{html.escape(LINE)}</li>", rest)
        # the sentence says what was checked, nothing more
        self.assertIn("Checked for each: its one reason is the plan's final sign-off; its draft is \"approve\" with a "
                      "statement; no read waits to be settled; no other case under this member number or from this address, "
                      "except closed ones.", ready)
        self.assertNotIn("nothing else was found", page)
        # a termination's deferred pension is paid from the normal retirement date
        k = self.desk.get(term)["calc"]
        self.assertIn(f"{self.desk.money(k['monthly'])} a month from {k['normal_retirement_date']}", ready)
        self.assertNotIn(" a month from ", ready.split(f"Case #{term}<")[0])     # the retirement's row has no date

    def test_a_later_request_from_the_member_takes_a_ready_case_out(self):
        """Case A ready; then B, the same member's second request, arrives. A leaves "Ready to
        approve" for "Needs a person", with a line naming B, on the queue and on A's own page; nothing about A changes
        (display only). B is closed: A is ready again."""
        with ON:
            a = self.retirement()
            self.assess_and_queue(a)
            self.assertTrue(self.desk.ready_to_approve(self.desk.get(a)))
            keep = ("state", "route", "reasons", "decision", "calc", "failed")
            before = {k: self.desk.get(a)[k] for k in keep}
            b = self.retirement()                                     # the same generated member
            self.assess_and_queue(b)
            ready, rest = self.sections()
            self.assertNotIn(f"Case #{a}<", ready)
            self.assertIn("Ready to approve (0)", ready)
            line = f"another open request from this member (same member number and address): case #{b}"
            card_a = rest.split(f"Case #{a}<")[1].split("</div>")[0]
            self.assertIn(f"<li>{line}</li>", card_a)
            card_b = rest.split(f"Case #{b}<")[1].split("</div>")[0]
            self.assertIn(f"possible duplicate of case #{a} (in_review) for the same member", card_b)
            self.assertNotIn("another open request", card_b)            # its own reason already names A
            self.assertIn(f"<li>{line}</li>", self.case_page(a))
            self.assertEqual({k: self.desk.get(a)[k] for k in keep}, before)
            con = self.desk.update(b, state="closed")
            con.commit()
            self.assertIn(f"Case #{a}<", self.sections()[0])
        con = self.desk.update(b, state="in_review")
        con.commit()
        self.assertNotIn("another open request", self.case_page(a))      # off: the case page is main's

    def test_another_case_keeps_it_out_until_closed_and_says_why(self):
        """Ready needs no other case of the member but closed ones, in any state, sent and confirmed included (the rule
        check's duplicate test). Each state that keeps the case out names the other case on its row and its page:
        "another open request" while that case is still open, "was already sent" or "already confirmed" once it is
        finished. A closed one neither keeps it out nor is named."""
        with ON:
            a = self.retirement()
            self.assess_and_queue(a)
            other = self.retirement()                                   # the same member, its state set below
            for state, line in (("in_review", f"another open request from this member (same member number and address): case #{other}"),
                                ("entered", f"another open request from this member (same member number and address): case #{other}"),
                                ("mailing", f"another open request from this member (same member number and address): case #{other}"),
                                ("waiting_member", f"another open request from this member (same member number and address): case #{other}"),
                                ("sent", f"another request from this member (same member number and address) was already sent: case #{other}"),
                                ("confirmed", f"another request from this member (same member number and address) was already confirmed: case #{other}"),
                                ("closed", None)):
                con = self.desk.update(other, state=state)
                con.commit()
                c = self.desk.get(a)
                self.assertEqual(self.desk.ready_to_approve(c), line is None, state)
                ready, rest = self.sections()
                self.assertEqual(f"Case #{a}<" in ready, line is None, state)
                card = rest.split(f"Case #{a}<")[1].split("</div>")[0] if f"Case #{a}<" in rest else ""
                page = self.case_page(a)
                if line:
                    self.assertIn(f"<li>{line}</li>", card, state)
                    self.assertIn(f"<li>{line}</li>", page, state)
                else:
                    self.assertNotIn("another ", card + page.split("Why it needs a person")[1].split("</div>")[0])

    def message(self, sender, state="in_review", failed=0, extracted=None, reasons=None):
        """A message on the desk with no member to match by number: none stated, or never read."""
        con = self.desk.db()
        cur = con.execute(
            "INSERT INTO cases (request_id, ref, source, sender, subject, text, received, received_from, state, route, "
            "member, extracted, failed, created, updated) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
            (f"r-msg-{sender}-{state}", "ST-MSG", "email", sender, "Re: retirement",
             "Please withdraw my retirement request; I will keep working.", "2026-12-02", "mailbox", state,
             "review" if state == "in_review" else None, None, json.dumps(extracted) if extracted else None, failed,
             "2026-12-02T15:00:00Z", "2026-12-02T15:00:00Z"))
        if reasons:
            con.execute("UPDATE cases SET reasons=? WHERE id=?", (json.dumps(reasons), cur.lastrowid))
        con.commit()
        return cur.lastrowid

    def linked_out(self, a, b, how):
        c = self.desk.get(a)
        self.assertFalse(self.desk.ready_to_approve(c))
        self.assertEqual([(h["id"], k) for h, k in self.desk.other_linked(c)], [(b, how)])
        ready, rest = self.sections()
        self.assertNotIn(f"Case #{a}<", ready)
        line = f"<li>another open request from this member ({how}): case #{b}</li>" if how != "same address" else \
            f"<li>another open message from this address: case #{b}</li>"
        self.assertIn(line, rest.split(f"Case #{a}<")[1].split("</div>")[0])
        self.assertIn(line, self.case_page(a))

    def test_a_later_message_with_no_member_number_from_the_same_address(self):
        """Linked by address: the member writes again from the same address, stating no number (read as "other"). The
        first case leaves "Ready to approve" and names the message."""
        with ON:
            a = self.retirement()
            self.assess_and_queue(a)
            sender = self.desk.get(a)["sender"]
            self.assertTrue(self.desk.ready_to_approve(self.desk.get(a)))
            b = self.message(sender.upper(), extracted={"request_type": "other", "member_no": None},
                             reasons=["neither a retirement nor a termination request (read as 'other')",
                                      "no member number stated (plan 8.3)", LINE])
            self.linked_out(a, b, "same address")

    def test_a_later_message_never_read_from_the_same_address(self):
        """Linked by address: the later message's read failed (received, failed, no fields). It is on no queue, yet the
        first case leaves "Ready to approve" and names it."""
        with ON:
            a = self.retirement()
            self.assess_and_queue(a)
            b = self.message(self.desk.get(a)["sender"], state="received", failed=1)
            self.linked_out(a, b, "same address")

    def test_a_shared_address_names_no_member(self):
        """Another member writes from the same mailbox (a household): linked by address alone, so the line does not
        call the other case this member's, open or once sent."""
        with ON:
            a = self.retirement()
            self.assess_and_queue(a)
            b = self.message(self.desk.get(a)["sender"], extracted={"request_type": "retirement", "member_no": "VB100303"},
                             reasons=[LINE])
            self.linked_out(a, b, "same address")
            self.assertNotIn("from this member", self.case_page(a))
            con = self.desk.update(b, state="sent")
            con.commit()
            line = f"<li>another message from this address was already sent: case #{b}</li>"
            ready, rest = self.sections()
            self.assertNotIn(f"Case #{a}<", ready)
            self.assertIn(line, rest.split(f"Case #{a}<")[1].split("</div>")[0])
            self.assertIn(line, self.case_page(a))

    def test_another_address_with_no_number_cannot_be_linked(self):
        """The residual the README states: a message from another address that states no number is linked to nothing;
        it waits under "Needs a person", and the first case stays ready."""
        with ON:
            a = self.retirement()
            self.assess_and_queue(a)
            b = self.message("someone.else@members.example.test", extracted={"request_type": "other", "member_no": None},
                             reasons=["no member number stated (plan 8.3)", LINE])
            self.assertTrue(self.desk.ready_to_approve(self.desk.get(a)))
            ready, rest = self.sections()
        self.assertIn(f"Case #{a}<", ready)
        self.assertIn(f"Case #{b}<", rest)

    def test_linked_by_number_alone(self):
        """The same member number from another address (a member writing from a new address): linked by number."""
        with ON:
            a = self.retirement()
            self.assess_and_queue(a)
            b = self.retirement()
            con = self.desk.update(b, sender="new.address@members.example.test")
            con.commit()
            self.assess_and_queue(b)
            self.linked_out(a, b, "same member number")

    def test_a_closed_message_from_the_address_is_not_linked(self):
        with ON:
            a = self.retirement()
            self.assess_and_queue(a)
            self.message(self.desk.get(a)["sender"], state="closed")
            self.assertTrue(self.desk.ready_to_approve(self.desk.get(a)))

    def test_a_later_request_sent_keeps_the_first_out(self):
        """A ready; B, the same member's later request, arrives; the reviewer approves B and it runs to sent. A stays
        under "Needs a person", naming B as already sent, on its row and its page; it is never listed as ready. Only a
        person's act on A's own page approves it, as before."""
        with ON:
            a = self.retirement()
            self.assess_and_queue(a)
            self.assertTrue(self.desk.ready_to_approve(self.desk.get(a)))
            b = self.retirement()
            self.assess_and_queue(b)
            self.assertEqual(self.decide(b, decision="approve"), 200)
            self.out_the_same_path(b)
            self.assertEqual(self.desk.get(b)["state"], "sent")
            c = self.desk.get(a)
            self.assertEqual((c["state"], c["reasons"]), ("in_review", [LINE]))   # nothing about A changed
            self.assertFalse(self.desk.ready_to_approve(c))
            ready, rest = self.sections()
            self.assertNotIn(f"Case #{a}<", ready)
            line = f"<li>another request from this member (same member number and address) was already sent: case #{b}</li>"
            self.assertIn(line, rest.split(f"Case #{a}<")[1].split("</div>")[0])
            self.assertIn(line, self.case_page(a))
            self.assertEqual(self.decide(a, decision="accept", draft_hash=c["draft"]["hash"]), 200)   # a person may
            self.assertEqual(self.desk.get(a)["state"], "approved")

    def test_an_election_after_a_sent_statement_shows_no_line(self):
        """An answer to a termination statement already sent: the statement's case is finished, not another open
        request. The answer is not drafted (an election never is: desk.drafts_for), so it stays under "Needs a
        person", with its own reasons only."""
        with ON:
            m = ts.record(tso.TERM)
            base = self.looked_up(m, ts.fields(m), "email", "Subject: Termination\n\nHello.", "Termination")
            con = self.desk.update(base, state="sent", route="clean")
            con.commit()
            ans = self.looked_up(m, dict(ts.fields(m), request_type="election", choice="deferred"))
            con = self.desk.update(ans, state="in_review", route="review", reasons=[LINE],
                                   calc={"kind": "election", "choice": "deferred"})
            con.commit()
            c = self.desk.get(ans)
            self.assertEqual(self.desk.other_open_lines(c), [])
            self.assertFalse(self.desk.drafts_for(c))
            self.assertFalse(self.desk.ready_to_approve(c))
            rest = self.sections()[1]
            card = rest.split(f"Case #{ans}<")[1].split("</div>")[0]
            self.assertNotIn("another request", card)
            self.assertNotIn("another open request", card)
            self.assertNotIn("another request", self.case_page(ans))
            self.assertNotIn("another open request", self.case_page(ans))

    def test_the_model_note_shows_on_the_ready_row(self):
        with ON:
            m = tr.member(records=[])
            cid = self.looked_up(m, tr.request(m, notes="the member also writes that the date may change to 2027-06-01"))
            self.assess_and_queue(cid)
            self.assertTrue(self.desk.ready_to_approve(self.desk.get(cid)))
            ready = self.sections()[0]
        self.assertIn("The reading model notes: the member also writes that the date may change to 2027-06-01", ready)

    def test_a_failed_case_is_under_needs_a_person(self):
        with ON:
            cid = self.retirement()
            self.assess_and_queue(cid)
            con = self.desk.update(cid, failed=1)
            con.commit()
            ready, rest = self.sections()
        self.assertNotIn(f"Case #{cid}<", ready)
        self.assertIn(f"<a href='/queue/{cid}'>Case #{cid}</a>", rest)

    def test_the_sender_is_escaped_on_a_ready_row(self):
        with ON:
            cid = self.retirement()
            self.assess_and_queue(cid)
            con = self.desk.update(cid, sender="Eve <script>x</script>@members.example.test")
            con.commit()
            self.assertTrue(self.desk.ready_to_approve(self.desk.get(cid)))
            ready = self.sections()[0]
        self.assertIn("Eve &lt;script&gt;x&lt;/script&gt;@members.example.test", ready)
        self.assertNotIn("<script>", ready)

    def test_on_nothing_ready(self):
        with ON:
            self.assess_and_queue(self.flagged())
            page = self.page()
        self.assertIn("<h2>Ready to approve (0)</h2>", page)
        self.assertIn("<p>None.</p>", page)

    def test_display_only(self):
        """Rendering the page writes nothing, the reconciliations answer the same, and approving a ready case runs the
        path it ran before 3.2 (approved, then the entry: test_sign_off's path)."""
        with ON:
            ret, term, flag = self.three()
            before = (self.dump(), self.desk.reconcile_straight_through(), self.desk.reconcile_status())
            self.page()
            self.page()
            after = (self.dump(), self.desk.reconcile_straight_through(), self.desk.reconcile_status())
            self.assertEqual(before, after)
            c = self.desk.get(ret)
            self.assertEqual(self.decide(ret, decision="accept", draft_hash=c["draft"]["hash"]), 200)
            self.out_the_same_path(ret)
            self.assertEqual(self.decide(flag, decision="approve"), 200)         # a flagged case: the same choice as ever
            self.assertEqual(self.desk.get(flag)["state"], "approved")
            page = self.page()                                                    # only cases in review are listed
            for cid in (ret, flag):
                self.assertNotIn(f"Case #{cid}<", page)
            self.assertIn(f"Case #{term}<", page)

    # each condition, one at a time, on a case otherwise ready
    def ready_case(self):
        with ON:
            cid = self.retirement()
            self.assess_and_queue(cid)
            c = self.desk.get(cid)
            self.assertTrue(self.desk.ready_to_approve(c))
        return c

    def check(self, c, why):
        stored = (c.get("draft") or {}).get("inputs_hash")
        with ON, mock.patch.object(drafts, "hash_of", lambda x: stored):   # the condition alone, not the draft's hash
            self.assertFalse(self.desk.ready_to_approve(c), why)

    def test_any_other_reason_is_never_ready(self):
        c = self.ready_case()
        for extra in ("the member asks: Is my pension guaranteed?", "does not say whether there is a spouse (plan 6; "
                      "Act s. 87)", "possible duplicate of case #1 (sent) for the same member"):
            self.check(dict(c, reasons=[LINE, extra]), extra)
            self.check(dict(c, reasons=[extra, LINE]), extra)
            self.check(dict(c, reasons=[extra]), extra)
        self.check(dict(c, reasons=[]), "no reason at all")

    def test_each_other_condition(self):
        c = self.ready_case()
        d = c["draft"]
        self.check(dict(c, draft=dict(d, body=dict(d["body"], resolution={"kind": "person", "why": []}))), "person")
        for kind in ("ask", "refer", "confirm", "decline"):
            self.check(dict(c, draft=dict(d, body=dict(d["body"], resolution={"kind": kind, "why": []}))), kind)
        self.check(dict(c, draft=dict(d, status="superseded")), "superseded")
        self.check(dict(c, draft=None), "no draft")
        self.check(dict(c, state="approved"), "not in review")
        self.check(dict(c, failed=1), "failed")
        with mock.patch.object(self.desk, "drafted", lambda c: False):
            self.check(c, "no statement drafted")
        with mock.patch.object(self.desk, "reads_standing", lambda c: [("termination_date", "2026-06-10")]):
            self.check(c, "a read standing")
        with ON:
            self.assertFalse(self.desk.ready_to_approve(dict(c, draft=dict(d, inputs_hash="0" * 64))), "stale draft")
        self.assertFalse(self.desk.ready_to_approve(c), "switch off")


class AfterASentStatement(unittest.TestCase):
    """A year-end recompute in review whose statement was sent (test_recompute.DeskFlow, the s. 8503 and s. 72 checks
    stubbed as there): the sent statement is not another open request, so the recompute's row and page carry no such
    line. A recompute is never drafted (desk.drafts_for), so it is under "Needs a person"."""

    setUp, tearDown, post, drive, sent_retirement = (trc.DeskFlow.setUp, trc.DeskFlow.tearDown, trc.DeskFlow.post,
                                                     trc.DeskFlow.drive, trc.DeskFlow.sent_retirement)
    M = trc.DeskFlow.M
    page, case_page = Queue.page, Queue.case_page

    def test_a_recompute_names_no_sent_statement(self):
        oid = self.sent_retirement(self.M)
        self.post("/clock", {"today": "2027-01-20"})
        rid = self.post("/recompute/scan")[1]["opened"][0]
        with ON:
            c = self.drive(rid, trc.now_member(self.M, 64000.0, bonus=2500.0))
            self.assertEqual((c["route"], c["reasons"]), ("review", [LINE]))
            self.assertEqual(self.post(f"/cases/{rid}/queue", {"resume_url": "http://n8n:5678/webhook-waiting/2"})[0], 200)
            c = self.desk.get(rid)
            self.assertEqual(self.desk.get(oid)["state"], "sent")
            self.assertEqual(self.desk.other_open_lines(c), [])
            self.assertFalse(self.desk.drafts_for(c))
            self.assertFalse(self.desk.ready_to_approve(c))
            ready, rest = self.page().split("<h2>Needs a person")
            self.assertNotIn(f"Case #{rid}<", ready)
            card = rest.split(f"Case #{rid}<")[1].split("</div>")[0]
            self.assertNotIn("another request", card)
            self.assertNotIn("another open request", card)
            self.assertNotIn("another request", self.case_page(rid))
            self.assertNotIn("another open request", self.case_page(rid))
            con = self.desk.update(oid, state="mailing")              # the statement not yet out: it is open
            con.commit()
            self.assertIn(f"another open request from this member (same member number): case #{oid}", self.page())


if __name__ == "__main__":
    unittest.main()
