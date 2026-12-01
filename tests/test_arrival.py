"""When a request arrived (docs/termination.md 12.3, R27): an email on the day the mailbox received it, a form on the
day it was submitted, both as Québec calendar dates; the desk's own registration time only as a recorded fallback.

The mail server is faked here (a stand-in for imaplib.IMAP4); the live stack's mailbox is read in the end-to-end run.
Every member and case is FICTIONAL."""
import os
import sys
import tempfile
import unittest
from datetime import date, datetime, timezone

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from test_election import K, MEMBER, REF, answer  # noqa: E402

import desk  # noqa: E402  (test_election put services/desk on the path)


class FakeMailbox:
    """The desk mailbox as imaplib.IMAP4 shows it: {uid: INTERNALDATE as the server writes it}."""
    box = {}
    down = False

    def __init__(self, host, port):
        if FakeMailbox.down:
            raise OSError("connection refused (fake)")

    def login(self, user, password):
        return "OK", [b"logged in"]

    def logout(self):
        return "BYE", [b""]

    def status(self, mailbox, what):
        return "OK", [b"INBOX (UIDVALIDITY 42)"]

    def select(self, mailbox, readonly=False):
        return "OK", [str(len(self.box)).encode()]

    def uid(self, command, *args):
        if command.lower() == "search":
            return "OK", [b" ".join(str(u).encode() for u in sorted(self.box))]
        if command.lower() == "fetch":
            u = int(args[0])
            if u not in self.box:
                return "OK", [None]
            return "OK", [f'1 (UID {u} INTERNALDATE "{self.box[u]}")'.encode()]
        raise AssertionError(f"unexpected IMAP command {command}")


def clock(instant):
    class Fixed(datetime):
        @classmethod
        def now(cls, tz=None):
            return instant.astimezone(tz) if tz else instant.replace(tzinfo=None)
    return Fixed


class Arrival(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.saved = desk.DB, desk.datetime, desk.imaplib.IMAP4, desk.CLOCK_SETTABLE
        desk.DB = os.path.join(self.tmp.name, "desk.sqlite")
        desk.imaplib.IMAP4 = FakeMailbox
        desk.CLOCK_SETTABLE = False
        FakeMailbox.box, FakeMailbox.down = {}, False
        desk.init()

    def tearDown(self):
        desk.DB, desk.datetime, desk.imaplib.IMAP4, desk.CLOCK_SETTABLE = self.saved
        self.tmp.cleanup()

    def intake(self, body, now):
        desk.datetime = clock(now)
        h = desk.H.__new__(desk.H)
        got = {}
        h.out = lambda status, b, ctype="application/json": got.update(status=status, body=b)
        h.intake(body)
        self.assertEqual(got["status"], 201, got)
        return desk.db().execute("SELECT * FROM cases WHERE id=?", (got["body"]["case_id"],)).fetchone()

    def email(self, uid, text="Answer", mid="<a1@members.example.test>"):
        return {"source": "email", "sender": MEMBER["email"], "message_id": mid, "mailbox_uid": uid,
                "subject": "My answer", "text": text}

    def test_day_90_email_at_23_50_registered_after_midnight(self):
        """The statement went out on 1 December 2026 (day 0), so day 90 is 1 March 2027. The answer reached the
        mailbox at 23:50 that night in Québec; the trigger registered it at 00:10 on 2 March. It is a day-90 answer,
        and the window holds it."""
        con = desk.db()
        cur = con.execute("INSERT INTO cases (request_id, ref, source, sender, text, received, state, member, extracted,"
                          " calc, created, updated) VALUES ('t1',?,'form',?,'', '2026-11-10','sent',?,?,?,'t','t')",
                          (REF, MEMBER["email"], desk.json.dumps(MEMBER), desk.json.dumps({"request_type": "termination"}),
                           desk.json.dumps(K)))
        con.execute("INSERT INTO events VALUES (?,?,?,?)", (cur.lastrowid, "2026-12-01T18:00:00Z", "sent", ""))
        con.commit()
        FakeMailbox.box = {7: "01-Mar-2027 23:50:00 -0500"}
        # The vehicle and the acceptance are in the member's words, or the desk stops on them (12.4, stops 7 and 8).
        row = self.intake(self.email(7, f"I transfer my value to a LIRA; the institution's acceptance is attached. "
                                        f"Reference {REF}."),
                          datetime(2027, 3, 2, 5, 10, tzinfo=timezone.utc))
        self.assertEqual(row["received"], "2027-03-01")
        c = desk.update(row["id"], state="looked_up", member=MEMBER, extracted=answer())
        c.commit()
        route, reasons, k = desk.assess_case(desk.get(row["id"]))
        self.assertEqual(k["stops"], [], reasons)
        self.assertEqual((k["window"]["kind"], k["window"]["end"], k["received"]), ("first", "2027-03-01", "2027-03-01"))

    def test_a_late_pickup_keeps_its_mailbox_date(self):
        """A message the trigger skipped on 1 December is taken by a later fetch on 4 December (the mailbox
        reconciliation refuses until it is): its day is 1 December, and the reconciliation then passes."""
        FakeMailbox.box = {3: "01-Dec-2026 10:15:00 -0500"}
        row = self.intake(self.email(3), datetime(2026, 12, 4, 15, 0, tzinfo=timezone.utc))
        self.assertEqual(row["received"], "2026-12-01")
        ok, detail = desk.reconcile_mailbox()
        self.assertTrue(ok, detail)

    def test_form_dated_by_its_submission(self):
        """Submitted at 23:59:40 on 30 November in Québec (n8n's submittedAt), registered at 00:00:20 on 1 December."""
        body = {"source": "form", "sender": MEMBER["email"], "form_fields": {"form": "termination"},
                "submitted_at": "2026-11-30T23:59:40.123-05:00"}
        row = self.intake(body, datetime(2026, 12, 1, 5, 0, 20, tzinfo=timezone.utc))
        self.assertEqual(row["received"], "2026-11-30")
        self.assertEqual(row["received_from"], "form")

    def test_the_submission_time_is_not_part_of_the_form(self):
        """The same form submitted twice is one request (its fingerprint): the submission time is beside the
        fields, never one of them."""
        body = {"source": "form", "sender": MEMBER["email"], "form_fields": {"form": "termination", "member_no": "VB1"}}
        first = self.intake(dict(body, submitted_at="2026-12-01T10:00:00-05:00"),
                            datetime(2026, 12, 1, 15, 0, 1, tzinfo=timezone.utc))
        desk.datetime = clock(datetime(2026, 12, 1, 15, 5, tzinfo=timezone.utc))
        h = desk.H.__new__(desk.H)
        got = {}
        h.out = lambda status, b, ctype="application/json": got.update(status=status, body=b)
        h.intake(dict(body, submitted_at="2026-12-01T10:05:00-05:00"))
        self.assertEqual((got["body"]["case_id"], got["body"]["duplicate"]), (first["id"], True))

    def test_mailbox_unreadable_falls_back_to_registration_and_says_so(self):
        FakeMailbox.down = True
        row = self.intake(self.email(9), datetime(2026, 12, 2, 4, 30, tzinfo=timezone.utc))
        self.assertEqual((row["received"], row["received_from"]), ("2026-12-01", "registration"))
        c = desk.get(row["id"])
        self.assertIn("mailbox", (c["received_note"] or ""))
        line = desk.received_line(c)              # what the reviewer's page says
        self.assertIn("Received 2026-12-01", line)
        self.assertIn("when the desk registered it (2026-12-02T04:30:00Z), a fallback: the mailbox could not be read",
                      line)

    def test_a_mailbox_time_after_registration_is_not_believed(self):
        FakeMailbox.box = {4: "05-Dec-2026 10:00:00 -0500"}
        row = self.intake(self.email(4), datetime(2026, 12, 2, 15, 0, tzinfo=timezone.utc))
        self.assertEqual((row["received"], row["received_from"]), ("2026-12-02", "registration"))

    def test_the_form_time_is_checked_too(self):
        body = {"source": "form", "sender": MEMBER["email"], "form_fields": {"form": "termination"},
                "submitted_at": "not a time"}
        row = self.intake(body, datetime(2026, 12, 2, 15, 0, tzinfo=timezone.utc))
        self.assertEqual((row["received"], row["received_from"]), ("2026-12-02", "registration"))

    def test_a_set_test_clock_dates_every_arrival(self):
        """A test run that has set the desk's day (POST /clock) simulates that day: a real mailbox time would
        contradict it, so the set day is used and recorded as such."""
        desk.CLOCK_SETTABLE = True
        desk.db().execute("INSERT INTO settings VALUES ('today', '2027-01-20')").connection.commit()
        FakeMailbox.box = {5: "02-Dec-2026 10:00:00 -0500"}
        row = self.intake(self.email(5), datetime(2026, 12, 2, 15, 30, tzinfo=timezone.utc))
        self.assertEqual((row["received"], row["received_from"]), ("2027-01-20", "test clock"))

    def test_the_basis_is_on_the_report(self):
        FakeMailbox.box = {6: "01-Dec-2026 10:15:00 -0500"}
        row = self.intake(self.email(6), datetime(2026, 12, 1, 15, 20, tzinfo=timezone.utc))
        c = desk.get(row["id"])
        self.assertEqual((c["received_from"], c["received_at"]), ("mailbox", "2026-12-01T15:15:00Z"))
        self.assertIn("dated when the mailbox received it (2026-12-01T15:15:00Z).", desk.received_line(c))
        old = dict(c, received_from=None, received_at=None)            # a case from before the rule
        self.assertTrue(desk.received_line(old).endswith("dated when the desk registered it."))


if __name__ == "__main__":
    unittest.main()
