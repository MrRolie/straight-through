"""The reviewer's queue in two sections (version 3.2, display only): with SIGN_OFF_EVERY_CASE on, "Ready to approve"
holds the cases that only the plan's final sign-off holds (their one reason is the sign-off line, their live draft is
"approve", a statement is drafted, no read stands under R93), each with its monthly amount and form; "Needs a person"
holds every other case with its reasons. With the switch off the page is the one list it was, byte for byte.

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
        self.check(dict(c, draft=dict(d, body=dict(d["body"], resolution={"kind": "ask", "why": []}))), "ask")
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


if __name__ == "__main__":
    unittest.main()
