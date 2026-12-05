"""The desk: the case register and the source of truth for every case's state.

n8n drives each case through its steps; the desk records each step and says what
the next one is, so a run can stop anywhere (an outage, a restart, a reviewer's
wait) and be resumed from the recorded state.

States: received -> read -> looked_up -> assessed -> (in_review -> approved | closed)
        -> entered -> sent.   A failed step sets `failed` and leaves the state at the
        last step that completed; a re-drive clears it and resumes from there.

The statement's leg (version 3.0): the register read again, the mailing's own checks run without mailing (`release`:
a case they send back goes to the reviewer here), then the member's status set in the old system through its screens
and read back (`status`, R92, member_status.py), then the mailing, which refuses a case whose status read back is not the
one due. A case with no benefit file (a confirmation, a reviewer's letter) has no status to set.

A member's answer to a termination statement (an election, docs/termination.md section 12) is a case of its own,
tied to the statement by the reference the statement prints; it is checked by election.assess, from calc.assess.
Every legal date is the Québec calendar date (readings.py, R27).

The year-end recompute of an estimated retirement pension (plan 2.4, R30; recompute.py) is a case of its own too,
opened by /recompute/scan once the estimated years have closed, with the request id "recompute:<statement's
reference>:<years>", so a second scan finds it instead of opening another. Its own states: awaiting_final (no final
figure yet: the next scan looks again) and confirmed (unchanged, recorded only, R32). Its overdue alert (R31) is a
third case, "recompute-overdue:...", so the recompute keeps waiting for the figure whatever the reviewer does.
The desk's "today" can be set for a test run (POST /clock), only when DESK_CLOCK_SETTABLE=1.

The reviewer's drafts (version 2.7, drafts.py): when a case is queued for the reviewer, the desk drafts what to do with
it: the resolution (code, from the reasons), the letter (a code template) and, for a question the plan answers, an
answer the model drafts and the code checks. The reviewer accepts, edits or discards it; nothing is sent without the
reviewer's act. A read the model made that is not written in the request is corrected or confirmed by the reviewer before
approval is offered (R93, version 3.1). With SIGN_OFF_EVERY_CASE on (version 3.1), every case goes to the reviewer: the
plan keeps a final sign-off. Their states after review: letter (an accepted letter, mailed by the statement's leg: mailing, then
waiting_member for an ask or a confirmation, closed for a decline), referred (to the employer, a specialist or the
records, a task of its own), waiting_member (the member's reply, a case of its own, is linked back to it). A case
leaves these only by a person's act with a note. Every draft is kept with its inputs' hash, version, model, raw answer,
checks, the reviewer's action and the edit's diff (table `drafts`).

API (JSON, called by n8n and the harness; the reviewer's pages are HTML):
  POST /intake                      register an arrival; says whether to process it
  GET  /cases/<id>                  the case, with next_step
  POST /cases/<id>/start            n8n's execution id for this pass
  POST /cases/<id>/read             fields read (by the model, or from the form)
  POST /cases/<id>/member           the record read from the old system's screens
  POST /cases/<id>/assess           rule check and calculation
  POST /cases/<id>/queue            park for the reviewer (n8n's resume URL)
  POST /cases/<id>/enter-check      run just before the robot enters the case in the old system: the case when the
                                    desk would accept the entry; else the robot is not called (version 3.1: a final
                                    sign-off kept, a read unsettled, the no-reviewer gate send it back to the reviewer)
  POST /cases/<id>/entered          the old system's case number (the same refusals again, after the robot's write)
  POST /cases/<id>/release          the mailing's checks, run before the status is set; nothing is mailed
  POST /cases/<id>/status           the member's status as the robot set and read it back (R92)
  POST /cases/<id>/cancelled        the status change on the case's file cancelled through the old system's screen 06,
                                    as the robot read it back: a decision other than approval on a case whose status
                                    was (or may have been) written takes effect only then (R92)
  GET  /cases/<id>/mail             what to send, to whom (the address on record)
  POST /cases/<id>/sent
  POST /cases/<id>/redrive          resume a failed or orphaned case
  POST /errors                      n8n's error workflow: marks the case failed
  POST /runs/current                the evaluation run new cases belong to (or none)
  POST /reconcile/mailbox           every desk-mailbox message maps to exactly one case
  POST /reconcile/queue             every case in review has a waiting n8n run, and back (a case queued in the
                                    last QUEUE_SETTLE_SECONDS is listed as settling, and the check waits for it)
  POST /recompute/scan              open (or resume) the year-end recomputes that are due; the ids to process
  POST /reconcile/recompute         every due statement has its recompute, every overdue one its alert
  POST /reconcile/straight-through  every termination sent with no reviewer carries its confirmations and both
                                    calculators' agreement (plan 9.12 as amended 2026-12-02); every other
                                    case sent with no reviewer, the register read in full and empty (R90)
  POST /reconcile/status            every case with a benefit file entered whose status is not where its decision
                                    leaves it (R92) is listed; a status set and not cancelled fails it in every
                                    state but sent; only a case a person holds before any status was set passes
  POST /queue/<id>/read             the reviewer corrects or confirms a read not written in the request (R93); the
                                    case is judged again on it, and approval is offered only once none stands
  GET|POST /clock                   the desk's "today" (set only when DESK_CLOCK_SETTABLE=1)
  GET  /report/cases                every case, for the measurement harness
"""
import base64
import difflib
import hashlib
import hmac
import html
import imaplib
import json
import os
import re
import sqlite3
import threading
import time
import urllib.request
from datetime import date, datetime, timedelta, timezone
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, urlparse

import calc
import drafts
import election
import readings
import recompute
import straight
import member_status                     # R92
import termination
import termination_statement

DB = os.environ.get("DESK_DB", "/data/desk.sqlite")
N8N = os.environ.get("N8N_INTERNAL_URL", "http://n8n:5678").rstrip("/")
PROCESS_HOOK = os.environ.get("PROCESS_HOOK", "/webhook/process-case")
PROCESS_WORKFLOW = os.environ.get("PROCESS_WORKFLOW_ID", "StProcessCase001")
PUBLIC = os.environ.get("DESK_PUBLIC_URL", "")
SELF = os.environ.get("DESK_INTERNAL_URL", "http://desk:8080")
MAIL_HOST, MAIL_PORT = os.environ.get("MAIL_HOST", "mail"), int(os.environ.get("MAIL_IMAP_PORT", "3143"))
DESK_MAILBOX = os.environ.get("DESK_MAILBOX", "desk@valbrume.example.test")
STALL_MINUTES = int(os.environ.get("STALL_MINUTES", "10"))
PG = dict(host=os.environ.get("PG_HOST", "postgres"), dbname="n8n", user="n8n",
          password_file=os.environ.get("PG_PASSWORD_FILE", "/run/secrets/pg_password"))
UI_PORT = int(os.environ.get("UI_PORT", "8090"))
WEBHOOK_TOKEN_FILE = os.environ.get("WEBHOOK_TOKEN_FILE", "/run/secrets/webhook_token")
REVIEWER_USER = "reviewer"
REVIEWER_PASSWORD_FILE = os.environ.get("REVIEWER_PASSWORD_FILE", "/run/secrets/reviewer_password")
LEASE_SECONDS = int(os.environ.get("LEASE_SECONDS", "900"))
CSRF_SECRET = os.urandom(32)
LOCK = threading.RLock()
# Each step may only be recorded from the state it follows (compare-and-set): a second pass over the same
# case, or a late retry, is refused instead of writing over the first.
# Mailing follows the old system's entry for every case, except a confirmation that has nothing to enter (a
# recompute whose amount is unchanged, R32): it is mailed straight from assessed when it went out untouched, or from
# approved after the reviewer (`expected`).
EXPECT = {"read": {"received"}, "member": {"read"}, "assess": {"looked_up"}, "queue": {"assessed"},
          "entered": {"assessed", "approved"}, "mailing": {"entered"}, "sent": {"mailing"},
          # the statement's leg before the mailing (version 3.0): from where the mailing may be recorded (`expected`)
          "release": {"entered"}, "status": {"entered"},
          # a decision other than approval on a case whose status was written: the change is cancelled first (R92)
          "cancelled": {"cancelling"}}
ORDER = ["received", "read", "looked_up", "assessed", "in_review", "approved", "entered", "sent"]
DONE = {"sent", "closed", "confirmed"}
# waiting for a person, for the old system's final figure, in a referral queue, or for the member's reply to a letter
WAITING = {"in_review", "awaiting_final", "referred", "waiting_member"}
GATEWAY = os.environ.get("GATEWAY_URL", "http://gateway:8080").rstrip("/")
ANSWER_TIMEOUT = int(os.environ.get("ANSWER_TIMEOUT", "40"))
CLOCK_SETTABLE = os.environ.get("DESK_CLOCK_SETTABLE") == "1"


def now():
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def arrival_date(instant=None):
    """The day the desk received a request, a legal date on every path (R27: the calendar date in Québec, never the
    UTC date). `instant` is an aware datetime; None is the desk's today (`today()`)."""
    return readings.legal_date(instant) if instant else today()


def today():
    """The desk's day, the one function every legal "today" comes from (R27): the Québec calendar date, unless a test
    run has set the desk's clock (POST /clock, only with DESK_CLOCK_SETTABLE=1). Leases and event times stay on the
    real clock."""
    return test_day() or readings.legal_date(datetime.now(timezone.utc))


def test_day():
    """The day a test run has set (POST /clock), else None."""
    if CLOCK_SETTABLE:
        r = db().execute("SELECT v FROM settings WHERE k='today'").fetchone()
        if r and r["v"]:
            return date.fromisoformat(r["v"])
    return None


# How far a source's clock (the mail server's, n8n's) may run ahead of the desk's before its time is not believed.
ARRIVAL_SKEW_SECONDS = 600
IMAP_ERROR = imaplib.IMAP4.error
MONTHS = {m: i for i, m in enumerate(("Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov",
                                      "Dec"), 1)}


def internaldate(raw):
    """An IMAP INTERNALDATE ("01-Mar-2027 23:50:00 -0500", RFC 3501) as an aware datetime, else None."""
    m = re.match(r"\s*(\d{1,2})-([A-Z][a-z]{2})-(\d{4}) (\d{2}):(\d{2}):(\d{2}) ([+-])(\d{2})(\d{2})\s*$", raw or "")
    if not m or m.group(2) not in MONTHS:
        return None
    off = timedelta(hours=int(m.group(8)), minutes=int(m.group(9))) * (1 if m.group(7) == "+" else -1)
    return datetime(int(m.group(3)), MONTHS[m.group(2)], int(m.group(1)), int(m.group(4)), int(m.group(5)),
                    int(m.group(6)), tzinfo=timezone(off))


def received_line(c):
    """How the case's day of receipt was dated, for the reviewer."""
    how = {"mailbox": f"when the mailbox received it ({c.get('received_at')})",
           "form": f"when the form was submitted ({c.get('received_at')})",
           "registration": f"when the desk registered it ({c.get('received_at')}), a fallback",
           "test clock": "the day a test run set"}.get(c.get("received_from"), "when the desk registered it")
    return f"Received {c['received']} (Québec calendar date), dated {how}" + \
        (f": {c['received_note']}" if c.get("received_note") else "") + "."


def mailbox_facts(uid):
    """One read of the desk mailbox for message `uid`: (UIDVALIDITY or None, the instant the mail server received
    the message (its INTERNALDATE) or None, why not or None). Never raises: intake goes on without them."""
    try:
        m = imaplib.IMAP4(MAIL_HOST, MAIL_PORT)
        try:
            m.login(DESK_MAILBOX, "local-test")
            validity = uidvalidity(m)
            m.select("INBOX", readonly=True)
            _, data = m.uid("fetch", str(int(uid)), "(INTERNALDATE)")
        finally:
            m.logout()
    except (OSError, IMAP_ERROR, ValueError) as e:
        return None, None, f"the mailbox could not be read ({e.__class__.__name__})"
    raw = b" ".join(x if isinstance(x, bytes) else b" ".join(x) for x in data or [] if x)
    found = re.search(rb'INTERNALDATE "([^"]+)"', raw)
    when = internaldate(found.group(1).decode()) if found else None
    return validity, when, None if when else f"the mailbox gave no receipt time for message {uid}"


def arrival(source, mailbox_time, mailbox_note, submitted_at):
    """When a request arrived, as (legal date, instant or None, basis, note) (docs/termination.md 12.3, R27): an email
    on the day the mailbox received it (INTERNALDATE, never the sender's Date header), a form on the day it was
    submitted (n8n's submittedAt); else the day the desk registers it, recorded as such with why. A time later than
    the desk's own clock (beyond ARRIVAL_SKEW_SECONDS) is not believed. A test run that has set the desk's day uses
    that day: a real time would contradict the day it simulates."""
    reg = datetime.now(timezone.utc)
    set_day = test_day()
    if set_day:
        return set_day, None, "test clock", "the desk's day is set for a test run (POST /clock)"
    when, note = None, None
    if source == "email":
        when, note = mailbox_time, mailbox_note or (None if mailbox_time else "no mailbox message number was given")
    else:
        try:
            when = datetime.fromisoformat(submitted_at) if submitted_at else None
            when = when if when and when.tzinfo else None
            note = None if when else ("no submission time was given" if not submitted_at
                                      else f"the submission time could not be read ({submitted_at!r})")
        except (TypeError, ValueError):
            note = f"the submission time could not be read ({submitted_at!r})"
    if when and (when - reg).total_seconds() > ARRIVAL_SKEW_SECONDS:
        when, note = None, f"the {'mailbox' if source == 'email' else 'form'} time {when.isoformat()} is after the " \
                           "desk's own clock"
    if when:
        return (readings.legal_date(when), when.astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
                "mailbox" if source == "email" else "form", None)
    return readings.legal_date(reg), reg.strftime("%Y-%m-%dT%H:%M:%SZ"), "registration", note


def first_event(cid, kind, last=False):
    """The legal date (R27) of a case's first event of this kind, or with last=True its latest, or None. The
    statement's receipt counts from its first 'sent' (R19); the s. 66 notice's 30 days count from its latest
    'mailing', since a mailing re-driven on a later day sends it again."""
    r = db().execute(f"SELECT ts FROM events WHERE case_id=? AND kind=? ORDER BY ts {'DESC' if last else ''} LIMIT 1",
                     (cid, kind)).fetchone()
    return readings.legal_date(r["ts"]) if r else None


def db():
    con = sqlite3.connect(DB, timeout=30)
    con.row_factory = sqlite3.Row
    return con


def init():
    con = db()
    con.executescript("""
    PRAGMA journal_mode=WAL;
    CREATE TABLE IF NOT EXISTS cases (id INTEGER PRIMARY KEY AUTOINCREMENT, request_id TEXT UNIQUE, run_id TEXT,
        source TEXT, sender TEXT, subject TEXT, text TEXT, form_fields TEXT, received TEXT, state TEXT,
        failed INTEGER DEFAULT 0, last_error TEXT, execution_id TEXT, extracted TEXT, member TEXT, route TEXT,
        reasons TEXT, calc TEXT, resume_url TEXT, decision TEXT, legacy_no TEXT, created TEXT, updated TEXT);
    CREATE TABLE IF NOT EXISTS messages (mailbox_uid INTEGER PRIMARY KEY, case_id INTEGER, message_id TEXT, ts TEXT);
    CREATE TABLE IF NOT EXISTS events (case_id INTEGER, ts TEXT, kind TEXT, detail TEXT);
    CREATE TABLE IF NOT EXISTS settings (k TEXT PRIMARY KEY, v TEXT);
    CREATE TABLE IF NOT EXISTS drafts (id INTEGER PRIMARY KEY AUTOINCREMENT, case_id INTEGER, ts TEXT,
        inputs_hash TEXT, version TEXT, body TEXT, status TEXT, action TEXT, action_ts TEXT);
    CREATE TABLE IF NOT EXISTS tasks (id INTEGER PRIMARY KEY AUTOINCREMENT, case_id INTEGER, kind TEXT, queue TEXT,
        state TEXT, opened TEXT, closed TEXT, note TEXT, linked_case INTEGER, detail TEXT);
    """)
    # received_at, received_from, received_note: how `received` was dated (`arrival`). A row from before they existed
    # has them null: it was dated when the desk registered it.
    for table, col in (("cases", "lease_exec TEXT"), ("cases", "lease_until REAL"), ("cases", "ref TEXT"),
                       ("messages", "uidvalidity INTEGER"), ("cases", "received_at TEXT"),
                       ("cases", "received_from TEXT"), ("cases", "received_note TEXT"), ("cases", "status_read TEXT"),
                       ("cases", "status_cancel TEXT"), ("cases", "read_acts TEXT")):
        try:
            con.execute(f"ALTER TABLE {table} ADD COLUMN {col}")
        except sqlite3.OperationalError:
            pass                                  # already there
    for r in con.execute("SELECT id, request_id FROM cases WHERE ref IS NULL").fetchall():
        con.execute("UPDATE cases SET ref=? WHERE id=?", (reference(r["request_id"]), r["id"]))
    con.commit()


def reference(request_id):
    """The case's reference in the old system: derived from the request itself, so it is unique across
    desk resets and never collides with a dossier entered for another request."""
    return "ST-" + hashlib.sha256(request_id.encode()).hexdigest()[:16].upper()


def csrf(cid):
    return hmac.new(CSRF_SECRET, str(cid).encode(), hashlib.sha256).hexdigest()[:32]


def lease_live(c):
    return bool(c.get("lease_exec")) and (c.get("lease_until") or 0) > time.time()


def event(con, cid, kind, detail=""):
    con.execute("INSERT INTO events VALUES (?,?,?,?)",
                (cid, now(), kind, detail if isinstance(detail, str) else json.dumps(detail, ensure_ascii=False)))


def get(cid):
    r = db().execute("SELECT * FROM cases WHERE id=?", (cid,)).fetchone()
    if not r:
        return None
    c = dict(r)
    for k in ("form_fields", "extracted", "member", "reasons", "calc", "decision", "status_read", "status_cancel",
              "read_acts"):
        c[k] = json.loads(c[k]) if c[k] else None
    c["next_step"] = next_step(c)
    # R92: the status change the case makes in the old system (None: none), and whether the robot's read-back confirms it
    c["status_due"] = member_status.due(c, letter_mode(c))
    c["status_confirmed"] = member_status.confirmed(c["status_read"], c["status_due"]) if c["status_due"] else None
    c["draft"] = latest_draft(cid)
    c["tasks"] = [dict(t) for t in db().execute("SELECT * FROM tasks WHERE case_id=? ORDER BY id", (cid,))]
    c["needs_model"] = bool((c["text"] or "").strip())
    c["model_text"] = ((f"Subject: {c['subject']}\n\n" if c["subject"] else "") + (c["text"] or "")).strip()
    # Which reading the gateway applies: an answer to a statement (the election form, or a message quoting a
    # statement reference) is read for its election fields; every other request with the measured prompt.
    c["model_kind"] = "election" if ((c["form_fields"] or {}).get("form") == "election"
                                     or (c["source"] == "email" and election.refs_in(c["model_text"]))) else "request"
    # R93: the reads not written in the request that no person has settled; approval is refused while any stands
    c["reads_standing"] = [list(x) for x in reads_standing(c)]
    if estimated(c):                     # derived from the recompute case, never stored on this one (plan 2.4, R30)
        r = db().execute("SELECT id, state, route, json_extract(calc, '$.changed') AS changed FROM cases WHERE "
                         "request_id=?", (recompute_id(c),)).fetchone()
        c["estimate"] = {"recompute_case": r["id"], "state": r["state"], "route": r["route"],
                         "changed": None if r["changed"] is None else bool(r["changed"])} if r else \
            {"recompute_case": None, "due": recompute.due(c["calc"]["estimated_years"], today())}
    return c


def estimated(c):
    """A sent retirement statement whose pension is an estimate (plan 2.4, R30: `estimated_years`)."""
    k = c.get("calc") or {}
    return c.get("state") == "sent" and not k.get("kind") and bool(k.get("estimated_years"))


def recompute_id(c, purpose="recompute"):
    """The request id of the statement's year-end recompute (or its overdue alert): one per statement and years."""
    return f"{purpose}:{c['ref']}:{'-'.join(map(str, c['calc']['estimated_years']))}"


def expected(c, step):
    """The states `step` may be recorded from for this case. Only a recompute adds states before an entry to
    `mailing`: its confirmation (no_entry) from approved, or from assessed on the untouched "confirm" route; a revised
    statement already entered and sent back to the reviewer (entered_as) from approved."""
    k = c.get("calc") or {}
    if step in ("release", "status"):
        step = "mailing"              # the statement's leg before the mailing starts where the mailing may be recorded
    if step == "mailing" and letter_mode(c):
        return {"letter"}             # the reviewer's letter: nothing is entered in the old system
    if step == "entered" and letter_mode(c):
        return set()
    if step == "mailing" and k.get("kind") == "recompute" and k.get("no_entry"):
        return EXPECT[step] | {"approved"} | ({"assessed"} if c.get("route") == "confirm" else set())
    if step == "mailing" and k.get("entered_as"):
        # a revised recompute, or a termination whose register changed before mailing (both sent back after entry)
        return EXPECT[step] | {"approved"}
    if step == "entered" and k.get("entered_as"):
        return set()                  # already entered in the old system: never entered twice, its number never replaced
    return EXPECT[step]


def shown(c):
    """The case as the reviewer sees it and as its unmailed statement renders: a recompute's payments made at the
    estimate, its adjustment and its offset counted to the desk's day (R33, `recompute.recount`), so the figures on
    the page are the ones an approval today mails. A case being mailed or sent keeps the figures it was mailed with."""
    k = c.get("calc") or {}
    if k.get("kind") != "recompute" or c.get("state") in ("mailing", "sent"):
        return c
    return dict(c, calc=recompute.recount(k, today()))


def letter_mode(c):
    """The case mails the reviewer's accepted letter, not a statement (an ask, a confirmation or a decline)."""
    return bool((c.get("decision") or {}).get("letter"))


def next_step(c):
    s = c["state"]
    if s in DONE:
        return "done"
    if s in WAITING:
        return "wait"
    if s == "mailing":
        return "hold"          # the statement may already be out: a person decides before it is sent again
    if s == "letter":
        return "send"          # the accepted letter goes out by the statement's leg (print, mail, sent)
    if s == "cancelling":
        return "cancel"        # a decision other than approval: the status written on its file is cancelled first
    k = c.get("calc") or {}
    # a confirmation has nothing to enter in the old system; a revised statement sent back to the reviewer after its
    # entry (entered_as) is not entered twice
    no_entry = bool(k.get("no_entry") or k.get("entered_as"))
    return {"received": "read", "read": "lookup", "looked_up": "assess",
            "assessed": {"clean": "enter", "confirm": "send"}.get(c["route"], "queue"),
            "approved": "send" if no_entry else "enter", "entered": "send"}.get(s, "done")


def update(cid, **kw):
    kw["updated"] = now()
    cols = ", ".join(f"{k}=?" for k in kw)
    vals = [json.dumps(v, ensure_ascii=False) if isinstance(v, (dict, list)) else v for v in kw.values()]
    con = db()
    con.execute(f"UPDATE cases SET {cols} WHERE id=?", vals + [cid])
    return con


def address(s):
    m = re.search(r"[\w.+-]+@[\w.-]+", s or "")
    return m.group(0).lower() if m else ""


def fingerprint(source, sender, subject, text):
    blob = "\x1f".join([source, address(sender), (subject or "").strip(), " ".join((text or "").split())])
    return "fp-" + hashlib.sha256(blob.encode()).hexdigest()[:32]


def current_run():
    r = db().execute("SELECT v FROM settings WHERE k='run'").fetchone()
    return (r["v"] if r and r["v"] else None) or "intake-" + datetime.now(timezone.utc).strftime("%Y-%m-%d")


def hook(cid):
    with open(WEBHOOK_TOKEN_FILE) as f:
        token = f.read().strip()
    req = urllib.request.Request(N8N + PROCESS_HOOK, data=json.dumps({"case_id": cid}).encode(),
                                 headers={"Content-Type": "application/json", "X-Desk-Token": token})
    urllib.request.urlopen(req, timeout=30).read()


def form_to_fields(f):
    """The form's fields map straight to the request's fields: no model reads them. Two forms: retirement, and
    termination (marked form = "termination", with the last day of employment). And the answer to a termination
    statement (form = "election", docs/termination.md section 12)."""
    if f.get("form") == "election":
        low = {k: (v or "").strip().lower() for k, v in f.items() if isinstance(v, str)}
        pick = lambda key, table: next((code for code, pre in table if low.get(key, "").startswith(pre)), None)  # noqa: E731
        return {"request_type": "election", "case_ref": (f.get("case_ref") or "").strip() or None,
                "member_no": (f.get("member_no") or "").strip().upper() or None,
                "given_name": f.get("given_name") or None, "surname": f.get("surname") or None,
                "date_of_birth": f.get("date_of_birth") or None,
                "choice": pick("choice", (("transfer", "transfer"), ("deferred", "keep"), ("refund", "refund"))),
                "destination_type": pick("destination_type", (("lira", "lira"), ("lif", "lif"), ("annuity", "annuity"),
                                                              ("plan", "another"), ("vrsp", "vrsp"))),
                "institution": (f.get("institution") or "").strip() or None,
                "account_no": (f.get("account_no") or "").strip() or None,
                "acceptance": pick("acceptance", (("attached", "attached"), ("to follow", "to follow"))),
                "language": "fr" if low.get("language", "").startswith("fr") else "en",
                "member_questions": None, "notes": None}
    spouse = (f.get("spouse") or "").lower()
    term = f.get("form") == "termination"
    return {"request_type": "termination" if term else "retirement",
            "termination_date": (f.get("termination_date") or None) if term else None,
            "member_no": (f.get("member_no") or "").strip().upper() or None,
            "given_name": f.get("given_name") or None, "surname": f.get("surname") or None,
            "date_of_birth": f.get("date_of_birth") or None,
            "requested_retirement_date": f.get("retirement_date") or None,
            "has_spouse": "yes" if spouse.startswith("y") else "no" if spouse.startswith("n") else "unknown",
            "spouse_name": f.get("spouse_name") or None, "spouse_date_of_birth": f.get("spouse_date_of_birth") or None,
            "language": "fr" if (f.get("language") or "").lower().startswith("fr") else "en",
            "member_questions": None, "notes": None}


def recompute_fields(c):
    """A recompute's fields: the original request's own (checked again against the record read now, plan 8.3), its
    questions and notes dropped (they were answered with the statement), with the statement's reference."""
    f = c["form_fields"] or {}
    r = db().execute("SELECT extracted FROM cases WHERE ref=?", (f.get("case_ref"),)).fetchone()
    x = json.loads(r["extracted"]) if r and r["extracted"] else {}
    return dict(x, request_type="recompute", purpose=f.get("purpose"), case_ref=f.get("case_ref"),
                member_questions=None, notes=None)


def election_ctx(cid, x):
    """What the desk holds about the statement an answer names (election.assess): the termination case carrying the
    reference, the day its statement was mailed (R27), and the other elections naming it."""
    ref = election.norm_ref((x or {}).get("case_ref"))
    if not ref:
        return {}
    r = db().execute("SELECT id FROM cases WHERE ref=? AND id != ?", (ref, cid)).fetchone()
    linked = get(r["id"]) if r else None
    rows = db().execute("SELECT id, state, calc FROM cases WHERE id != ? AND json_extract(calc, '$.kind') = 'election' "
                        "AND json_extract(calc, '$.case_ref') = ?", (cid, ref)).fetchall()
    return {"linked": linked, "mailed": first_event(linked["id"], "sent") if linked else None,
            "elections": [{"id": o["id"], "state": o["state"], "choice": json.loads(o["calc"]).get("choice")} for o in rows],
            "desk_texts": desk_texts(linked)}


def desk_texts(linked):
    """The desk's own words a member may paste into an answer without a quote mark (docs/termination.md 12.5): every
    mail the desk sends, in both languages ("§" for a reference or a year), and the statement the answer names, as
    rendered. The election's grounding leaves them out of the member's own words."""
    kinds = [{"ref": "§", "calc": {"kind": "termination"}}, {"calc": {"kind": "election", "choice": "transfer"}},
             {"ref": "§", "calc": {"kind": "election", "choice": "refund"}},
             {"calc": {"kind": "recompute", "changed": True, "years": ["§"]}},
             {"calc": {"kind": "recompute", "changed": False, "years": ["§"]}}, {"calc": {}}]
    out = [mail_text(c, fr) for c in kinds for fr in (False, True)]
    if linked and (linked.get("calc") or {}).get("kind") == "termination":
        try:
            out.append(statement(linked))
        except (KeyError, TypeError, ValueError):          # a statement that cannot be drawn was never mailed
            pass
    return out


def assess_case(c):
    """The rule check of one case, from what the desk holds now: (route, reasons, calc). With SIGN_OFF_EVERY_CASE on,
    every route that could enter or mail goes to the reviewer (`signed_off`)."""
    x = c["extracted"] or {}
    if x.get("request_type") == "election":
        # the answer's own statement is not a duplicate; other answers to it are weighed by election.assess
        others, ctx = [], election_ctx(c["id"], x)
    elif x.get("request_type") == "recompute":
        # the statement it recomputes is not a duplicate of it; the day is the desk's today, not the scan's
        r = db().execute("SELECT id FROM cases WHERE ref=? AND id != ?", (x.get("case_ref"), c["id"])).fetchone()
        orig = get(r["id"]) if r else None
        ctx = {"original": orig, "mailed": first_event(orig["id"], "sent") if orig else None}
        return signed_off(*calc.assess(x, c["member"], today(), c["source"], c["sender"], None, (), None, ctx))
    else:
        others = [h for h in history(c) if h["state"] != "closed"]
        ctx = None
    return signed_off(*calc.assess(c["extracted"], c["member"], date.fromisoformat(c["received"][:10]), c["source"],
                                   c["sender"], read_text(c), others, c["text"], ctx,
                                   receipt={"basis": c.get("received_from"), "clock_settable": CLOCK_SETTABLE},
                                   history=history(c), subject=c.get("subject"), settled=settled(c)))


def read_text(c):
    """The text the model read and the rule check grounds its reads in: an email's subject and body; None for a form
    (its fields are typed by the member) and a recompute."""
    return c["model_text"] if c["source"] == "email" else None


def signed_off(route, reasons, k):
    """SIGN_OFF_EVERY_CASE (readings, version 3.1): on, a case that could be entered or mailed (routed clean, confirm
    or review) goes to the reviewer with the line `drafts.SIGN_OFF_LINE` besides its own reasons; a recompute waiting
    for its final figure, recorded unchanged (R32) or dropped enters and mails nothing and keeps its route. Applied
    after the rule check, so a termination's gate record (plan 9.12 as amended) is the one the rules wrote."""
    if readings.SIGN_OFF_EVERY_CASE and route in ("clean", "confirm", "review"):
        return "review", list(reasons) + ([] if drafts.SIGN_OFF_LINE in reasons else [drafts.SIGN_OFF_LINE]), k
    return route, reasons, k


def settled(c):
    """R93: the reads a person settled on the reviewer's page, field -> the value as settled (the latest act on each
    field: a correction's typed value, or the value confirmed as read)."""
    return {a["field"]: a["value"] for a in c.get("read_acts") or []}


def reads_standing(c):
    """R93: the reads (field, value) the model made that are not written in the request and that no person has
    settled, from the case's facts (`calc.unwritten_reads` on the text the model read and the fields as they stand):
    while one stands, approval is refused. [] with READ_SETTLED_BEFORE_APPROVAL off."""
    if not readings.READ_SETTLED_BEFORE_APPROVAL:
        return []
    return calc.unwritten_reads(c.get("extracted"), read_text(c), settled(c))


def staleness(c):
    """What a rule check read, to tell whether a result computed outside the lock still holds: the case as stored, and
    which other cases the member has (any state counts for R82, so their ids suffice)."""
    return (c["updated"], c["state"], json.dumps(c["member"], sort_keys=True), json.dumps(c["extracted"], sort_keys=True),
            tuple(h["id"] for h in history(c)))


def history(c):
    """The member's other cases on the desk, in any state, closed included (R82: a termination a reviewer rejected to
    answer by hand is closed), by the member number on the record or as read, matched without regard to case or
    spaces. A retirement's duplicate check uses the ones not closed, as before."""
    no = (c["member"] or {}).get("member_no") or (c["extracted"] or {}).get("member_no")
    key = "".join(str(no).split()).upper() if no else ""
    if not key:
        return []
    return [dict(r) for r in db().execute(
        "SELECT id, state FROM cases WHERE id != ? AND "
        "(replace(upper(json_extract(member, '$.member_no')), ' ', '') = ? OR "
        "replace(upper(json_extract(extracted, '$.member_no')), ' ', '') = ?) ORDER BY id", (c["id"], key, key))]


# ---------- the reviewer's drafts (version 2.7, drafts.py) ----------

def latest_draft(cid):
    """The case's latest draft, as stored (its body parsed), with its hash; None when it has none."""
    r = db().execute("SELECT * FROM drafts WHERE case_id=? ORDER BY id DESC LIMIT 1", (cid,)).fetchone()
    if not r:
        return None
    d = dict(r)
    d["body"] = json.loads(d["body"])
    d["action"] = json.loads(d["action"]) if d["action"] else None
    d["hash"] = drafts.hash_of(d["body"])
    return d


def drafts_for(c):
    """Only a retirement or termination request routed to the reviewer is drafted (an election and a recompute are
    not: docs/problem.md, Reviewer drafts, item 8)."""
    k = (c.get("calc") or {}).get("kind")
    return c.get("route") == "review" and k not in ("election", "recompute") and \
        (c.get("extracted") or {}).get("request_type") not in ("election", "recompute")


def ask_gateway(c, packet):
    """One draw of the model's answer, through the gateway and its cost ledger (the case's run). Never raises."""
    req = urllib.request.Request(f"{GATEWAY}/extract", data=json.dumps(
        {"run_id": c.get("run_id"), "case_id": c["id"], "text": packet, "kind": "answer"}).encode(),
        headers={"Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=ANSWER_TIMEOUT) as r:
            out = json.loads(r.read())
        return {"fields": out.get("fields"), "raw": out.get("raw"), "model": out.get("model"), "usd": out.get("usd"),
                "refusal": out.get("refusal"), "prompt_version": out.get("prompt_version")}
    except Exception as e:                            # an outage or a refusal by the caps: a person answers
        return {"fields": None, "error": f"{e.__class__.__name__}: {e}"}


def make_draft(c):
    """The draft for a case routed to the reviewer: the resolution (code), the letter (template), the answer (the
    plan's own words of the sections the model chose, the choice checked by code). Runs outside the desk's lock: it may
    call the model."""
    res = drafts.resolve(c)
    body = {"version": drafts.VERSION, "inputs_hash": drafts.hash_of(drafts.inputs_of(c)), "resolution": res}
    answer_text, answer_secs = None, []
    if res["kind"] != "person" and res.get("question"):
        plan = drafts.question_plan(c)
        ans = {"plan": plan, "draws": [], "prompt": "gateway desk_answer", "ok": False, "text": None,
               "template": drafts.VERSION}
        if plan["ok"]:
            packet = drafts.answer_packet(c, plan)
            ans["packet_hash"] = drafts.hash_of(packet)
            for _ in range(readings.ANSWER_DRAWS):
                d = ask_gateway(c, packet)
                ans["draws"].append(d)
                if not d.get("fields"):
                    break
            ans["model"] = next((d.get("model") for d in ans["draws"] if d.get("model")), None)
            pv = next((d.get("prompt_version") for d in ans["draws"] if d.get("prompt_version")), None)
            ans["prompt"] = f"gateway desk_answer {pv}" if pv else ans["prompt"]
            ok, checks, text = drafts.answer_checks(c, plan, [d.get("fields") for d in ans["draws"]])
            ans.update(ok=ok, checks=checks, text=text)
            if ok:
                answer_text = text
                answer_secs = sorted({str(x) for x in ans["draws"][0]["fields"]["sections"]})
        else:
            ans["checks"] = [{"name": "the code's topic", "ok": False, "note": plan["why"]}]
        ans["cited"] = answer_secs
        body["answer"] = ans
    if res.get("letter"):
        subject, text = drafts.letter(c, res, answer=answer_text)
        cited = [s for a in res.get("asks") or [] for s in drafts.SECTIONS_ASKED.get(a, [])] + answer_secs
        body["letter"] = {"subject": subject, "text": text, "cited": cited, "template": drafts.VERSION,
                          "checks": drafts.letter_checks(text, c, cited)}
    return body


def store_draft(con, cid, body):
    """Keep a draft once: a draft with the same inputs is not made again (a re-driven queue step reuses it)."""
    last = con.execute("SELECT id, inputs_hash, status FROM drafts WHERE case_id=? ORDER BY id DESC LIMIT 1",
                       (cid,)).fetchone()
    if last and last["inputs_hash"] == body["inputs_hash"] and last["status"] == "proposed":
        return last["id"]
    cur = con.execute("INSERT INTO drafts (case_id, ts, inputs_hash, version, body, status) VALUES (?,?,?,?,?,?)",
                      (cid, now(), body["inputs_hash"], body["version"], json.dumps(body, ensure_ascii=False),
                       "proposed"))
    event(con, cid, "drafted", {"draft": cur.lastrowid, "resolution": body["resolution"]["kind"]})
    return cur.lastrowid


def act_on_draft(con, d, status, action):
    """The reviewer's action on a draft, kept with it: accepted, edited (with the edit's diff), discarded or superseded
    by another decision."""
    con.execute("UPDATE drafts SET status=?, action=?, action_ts=? WHERE id=?",
                (status, json.dumps(action, ensure_ascii=False), now(), d["id"]))
    event(con, d["case_id"], "draft_" + status, {"draft": d["id"]})


def edited(posted, drafted_text):
    """The text the reviewer sent back (a browser's textarea gives CRLF line ends), else the draft's own."""
    if posted is None:
        return drafted_text
    return posted.replace("\r\n", "\n").replace("\r", "\n").strip("\n")        # empty: refused by its check


def diff(old, new):
    if (old or "").strip() == (new or "").strip():
        return None
    return "\n".join(difflib.unified_diff((old or "").split("\n"), (new or "").split("\n"), "draft", "sent", lineterm=""))


def answered(c, decision):
    """Whether what the decision mails carries a checked answer to the member's question: the approval's answer, or a
    letter holding the drafted answer's text as checked."""
    if decision.get("answer"):
        return True
    ans = ((c.get("draft") or {}).get("body") or {}).get("answer") or {}
    letter_text = ((decision.get("letter") or {}).get("text") or "")
    return bool(ans.get("ok") and ans.get("text") and ans["text"] in letter_text)


def open_task(con, cid, kind, queue, detail=None):
    con.execute("INSERT INTO tasks (case_id, kind, queue, state, opened, detail) VALUES (?,?,?,?,?,?)",
                (cid, kind, queue, "open", now(), json.dumps(detail, ensure_ascii=False) if detail else None))
    event(con, cid, "task_opened", {"kind": kind, "queue": queue})


def waiting_case_for(c):
    """(case, other): `case`, a case waiting for this member's reply to a letter, of the SAME member: the member number
    on the record (or as read when the record was not found) or the address on record it was mailed to; `other`, a
    waiting case of ANOTHER member whose letter's LT- reference this message quotes (never linked: a person reads it)."""
    no = (c.get("member") or {}).get("member_no") or (c.get("extracted") or {}).get("member_no")
    key = "".join(str(no).split()).upper() if no else ""
    refs = {r.upper() for r in drafts.LT_REF.findall(c.get("model_text") or "")}
    own, other = None, None
    for r in db().execute("SELECT id, member, ref FROM cases WHERE state='waiting_member' AND id != ? ORDER BY id",
                          (c["id"],)):
        m = json.loads(r["member"] or "{}")
        same = (key and "".join(str(m.get("member_no") or "").split()).upper() == key) or \
            (c.get("source") == "email" and c.get("sender") and c["sender"] == (m.get("email") or "").lower())
        if same and own is None:
            own = r["id"]
        elif not same and drafts.letter_ref({"ref": r["ref"], "id": r["id"]}) in refs and other is None:
            other = r["id"]
    return own, other


# ---------- reconciliation ----------

def reconcile_mailbox():
    m = imaplib.IMAP4(MAIL_HOST, MAIL_PORT)
    m.login(DESK_MAILBOX, "local-test")
    validity = uidvalidity(m)
    m.select("INBOX", readonly=True)
    _, data = m.uid("search", None, "ALL")
    uids = {int(u) for u in data[0].split()}
    m.logout()
    con = db()
    # Rows recorded before the desk stored UIDVALIDITY belong to the mailbox as it was then: give them the
    # current value once (the mail server keeps one value until it is recreated).
    con.execute("UPDATE messages SET uidvalidity=? WHERE uidvalidity IS NULL", (validity,))
    con.commit()
    known = {r["mailbox_uid"]: r["case_id"] for r in
             con.execute("SELECT mailbox_uid, case_id FROM messages WHERE uidvalidity=?", (validity,))}
    email_cases = {r["case_id"] for r in con.execute("SELECT DISTINCT case_id FROM messages WHERE uidvalidity=?", (validity,))}
    email_cases |= {r["id"] for r in con.execute(
        "SELECT id FROM cases WHERE source='email' AND id NOT IN (SELECT case_id FROM messages)")}
    missing = sorted(uids - set(known))                         # a message with no case: a request lost
    unknown = sorted(set(known) - uids)                          # a case pointing at no message
    caseless = sorted(email_cases - set(known.values()))         # an email case with no message
    ok = not (missing or unknown or caseless)
    return ok, {"messages": len(uids), "mapped": len(set(known) & uids), "cases": len(email_cases),
                "messages_without_case": missing, "uids_not_in_mailbox": unknown, "email_cases_without_message": caseless}


def uidvalidity(m=None):
    own = m is None
    if own:
        m = imaplib.IMAP4(MAIL_HOST, MAIL_PORT)
        m.login(DESK_MAILBOX, "local-test")
    _, data = m.status("INBOX", "(UIDVALIDITY)")
    if own:
        m.logout()
    return int(re.search(rb"UIDVALIDITY (\d+)", data[0]).group(1))


def reconcile_stalled(minutes):
    """A case that is not done, not failed and not waiting for the reviewer, with no step recorded for
    `minutes`, has stalled somewhere nothing reported: mark it failed so it is seen and can be re-driven."""
    cutoff = datetime.fromtimestamp(time.time() - minutes * 60, timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    with LOCK:
        con = db()
        rows = con.execute("SELECT id, state, lease_exec, lease_until FROM cases WHERE state NOT IN "
                           "('sent','closed','confirmed','in_review','awaiting_final','referred','waiting_member') "
                           "AND failed=0 AND updated < ?", (cutoff,)).fetchall()
        # A pass that holds a live lease is still working (a step can take several slow tries): not stalled.
        rows = [r for r in rows if not lease_live(dict(r))]
        for r in rows:
            con.execute("UPDATE cases SET failed=1, last_error=?, lease_exec=NULL, updated=? WHERE id=?",
                        (f"stalled at '{r['state']}': no step for {minutes} minutes", now(), r["id"]))
            event(con, r["id"], "stalled", r["state"])
        con.commit()
    return not rows, {"stalled": [r["id"] for r in rows]}


# A case the desk recorded as queued this recently may still be on its way into n8n's Wait (the step after the desk's
# queue record, about a second on this stack): the queue reconciliation lists it as settling, neither orphaned (marked
# failed, a person re-drives it) nor passed (version 3.1, seen in the failure drill).
QUEUE_SETTLE_SECONDS = 60


def reconcile_queue():
    """Every case in review has a waiting n8n run, and every waiting run a case in review. A case in review whose run is
    not waiting is orphaned (marked failed, to be re-driven) unless the desk queued it within QUEUE_SETTLE_SECONDS: then
    it is settling, listed, and the reconciliation does not pass until it has settled or been orphaned."""
    import psycopg
    with open(PG["password_file"]) as f:
        pw = f.read().strip()
    with psycopg.connect(host=PG["host"], dbname=PG["dbname"], user=PG["user"], password=pw, connect_timeout=5) as pg:
        rows = pg.execute("SELECT id::text FROM execution_entity WHERE status='waiting' AND \"workflowId\"=%s",
                          (PROCESS_WORKFLOW,)).fetchall()
    waiting = {r[0] for r in rows}
    con = db()
    review = {r["id"]: r["execution_id"] for r in con.execute("SELECT id, execution_id FROM cases WHERE state='in_review'")}
    queued = {r[0]: r[1] for r in con.execute("SELECT case_id, max(ts) FROM events WHERE kind='queued' GROUP BY case_id")}
    recent = datetime.fromtimestamp(time.time() - QUEUE_SETTLE_SECONDS, timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    missing = sorted(cid for cid, ex in review.items() if ex not in waiting)
    settling = [cid for cid in missing if (queued.get(cid) or "") >= recent]
    orphaned = [cid for cid in missing if cid not in settling]
    stray = sorted(waiting - set(review.values()))
    for cid in orphaned:
        con.execute("UPDATE cases SET failed=1, last_error=?, updated=? WHERE id=?",
                    ("in review but no waiting n8n run: re-drive to queue it again", now(), cid))
        event(con, cid, "orphaned_review")
    con.commit()
    return not (orphaned or stray or settling), {"in_review": len(review), "waiting_runs": len(waiting),
                                                 "cases_without_run": orphaned, "runs_without_case": stray,
                                                 "settling": settling}


# ---------- the year-end recompute (plan 2.4, R30; recompute.py) ----------

def estimated_statements():
    return [c for c in (get(r["id"]) for r in db().execute(
        "SELECT id FROM cases WHERE state='sent' AND json_extract(calc, '$.kind') IS NULL ORDER BY id")) if estimated(c)]


def open_case(con, rid, form_fields, day):
    """A case the desk opens itself (no message, no form): source "recompute"."""
    cur = con.execute(
        "INSERT INTO cases (request_id, ref, run_id, source, sender, subject, text, form_fields, received, state, created, "
        "updated) VALUES (?,?,?,?,?,?,?,?,?,?,?,?)",
        (rid, reference(rid), current_run(), "recompute", "", None, None, json.dumps(form_fields), day.isoformat(),
         "received", now(), now()))
    event(con, cur.lastrowid, "received", "recompute")
    return cur.lastrowid


def recompute_scan():
    """Every sent retirement statement whose estimated years have all closed on the desk's day (R31, Québec calendar)
    gets one recompute case, opened once (its request id is derived from the statement). Returns the ids n8n must
    process: the new ones; those waiting for a final figure, set back to look the record up again; a failed one
    (not mid-mailing), resumed as a duplicate arrival resumes it; one stuck at intake for a full lease. A recompute
    still waiting past R31's overdue day also gets its alert case, opened once."""
    d = today()
    out = {"today": d.isoformat(), "process": [], "opened": [], "resumed": [], "rechecked": [], "alerts": [],
           "not_due": []}
    def take(x):
        """An existing recompute or alert case: resumed, looked up again, or left as it is."""
        age = time.time() - datetime.strptime(x["updated"], "%Y-%m-%dT%H:%M:%SZ").replace(
            tzinfo=timezone.utc).timestamp()
        if x["failed"] and x["state"] != "mailing":
            # a case failed while in review has no waiting n8n run: it goes back to assessed and is queued again,
            # as a re-drive does
            state = "assessed" if x["state"] == "in_review" else x["state"]
            con.execute("UPDATE cases SET failed=0, last_error=NULL, state=?, updated=? WHERE id=?",
                        (state, now(), x["id"]))
            event(con, x["id"], "resumed_by_scan", {"state": x["state"]})
            out["resumed"].append(x["id"])
        elif x["state"] == "awaiting_final" and not lease_live(x):
            con.execute("UPDATE cases SET state='read', updated=? WHERE id=?", (now(), x["id"]))
            event(con, x["id"], "recheck_final", d.isoformat())
            out["rechecked"].append(x["id"])
        elif x["state"] == "received" and not lease_live(x) and age > LEASE_SECONDS:
            event(con, x["id"], "resumed_by_scan", {"state": x["state"]})
            out["resumed"].append(x["id"])
        else:
            return                                       # in hand, waiting for the reviewer, or done
        out["process"].append(x["id"])

    with LOCK:
        con = db()
        for c in estimated_statements():
            years = c["calc"]["estimated_years"]
            if not recompute.due(years, d):
                out["not_due"].append(c["id"])
                continue
            r = con.execute("SELECT * FROM cases WHERE request_id=?", (recompute_id(c),)).fetchone()
            if r is None:
                cid = open_case(con, recompute_id(c), {"form": "recompute", "purpose": "recompute",
                                                       "case_ref": c["ref"], "years": years}, d)
                out["process"].append(cid)
                out["opened"].append(cid)
                continue
            r = dict(r)
            k = json.loads(r["calc"] or "{}")
            overdue = r["state"] == "awaiting_final" and k.get("overdue_on") and d >= date.fromisoformat(k["overdue_on"])
            take(r)
            a = con.execute("SELECT * FROM cases WHERE request_id=?", (recompute_id(c, "recompute-overdue"),)).fetchone()
            if a is not None:
                take(dict(a))
            elif overdue:                                # R31: the alert, a case apart, opened once
                aid = open_case(con, recompute_id(c, "recompute-overdue"), {"form": "recompute", "purpose": "overdue",
                                                                            "case_ref": c["ref"], "years": years}, d)
                out["process"].append(aid)
                out["alerts"].append(aid)
        event(con, 0, "recompute_scan", {k: v for k, v in out.items() if k != "not_due"} | {"not_due": len(out["not_due"])})
        con.commit()
    return out


def reconcile_recompute():
    """Every statement whose estimated years have closed has its recompute case, and every recompute waiting past
    R31's overdue day has its alert: a statement the scan never reached, or an alert never raised, is a lost case."""
    d, con = today(), db()
    missing, unalerted, states = [], [], {}
    for c in estimated_statements():
        if not recompute.due(c["calc"]["estimated_years"], d):
            continue
        r = con.execute("SELECT * FROM cases WHERE request_id=?", (recompute_id(c),)).fetchone()
        if not r:
            missing.append(c["id"])
            continue
        states[r["state"]] = states.get(r["state"], 0) + 1
        k = json.loads(r["calc"] or "{}")
        if r["state"] == "awaiting_final" and k.get("overdue_on") and d >= date.fromisoformat(k["overdue_on"]) \
                and not con.execute("SELECT 1 FROM cases WHERE request_id=?",
                                    (recompute_id(c, "recompute-overdue"),)).fetchone():
            unalerted.append(r["id"])
    ok = not (missing or unalerted)
    return ok, {"today": d.isoformat(), "recompute_states": states, "due_without_recompute": missing,
                "overdue_without_alert": unalerted}


def straight_through_holds(c):
    """A case that goes out with no reviewer: a termination whose gate (straight.py) recorded every required
    confirmation and the two calculators' agreement on every figure (plan 9.12 as amended, R77 to R86); any other case
    only with the old system's register (F11) read in full and empty on the record it was decided on (R90, the same
    test as the gate's straight.register_read), apart from the reasons that routed it. With SIGN_OFF_EVERY_CASE on, no
    case: the plan keeps a final sign-off."""
    if readings.SIGN_OFF_EVERY_CASE:
        return False
    k = c.get("calc") or {}
    if k.get("kind") != "termination":
        return register_gate_holds(c)
    gate, rec = k.get("straight_through") or {}, k.get("second_calculator") or {}
    return bool(gate.get("clean")) and not gate.get("missing") and bool(rec.get("ran")) and bool(rec.get("agree")) \
        and not rec.get("differences") and not rec.get("reasons") and bool(rec.get("expected")) \
        and rec.get("compared") == rec.get("expected") \
        and all((gate.get("checks") or {}).get(n, {}).get("ok") for n in straight.REQUIRED)


def register_gate_holds(c):
    """R90 for a case that is not a termination: True only with the register read in full and empty (with R90 off,
    True, as before 2026-12-03)."""
    if not readings.REGISTER_ON_EVERY_CASE:
        return True
    return straight.register_read(c.get("member"))[0]


def register_read_at_mailing(c):
    """The register is read again before the case's mailing: every mailing of every kind (R90), a statement, a
    recompute's confirmation, an answer's notice or a reviewer's letter, as a termination's always was; a termination
    only with R90 off, its letters included, as before 2026-12-03."""
    return readings.REGISTER_ON_EVERY_CASE or (c.get("calc") or {}).get("kind") == "termination"


def register_key(records):
    return None if not isinstance(records, list) else sorted(
        (str(r.get("code")), str(r.get("date")), round(float(r.get("amount") or 0), 2)) for r in records)


def same_member(a, b):
    return bool(a) and str(a).replace(" ", "").upper() == str(b or "").replace(" ", "").upper()


def register_now(c, reg):
    """The register as read again (a list, [] for none), or None: not read, read in part, or not this case's member."""
    body = (reg or {}).get("body") or {}
    if not reg or int(reg.get("status") or 0) != 200 or not isinstance(body.get("records"), list):
        return None
    if not same_member((c.get("member") or {}).get("member_no"), body.get("member_no")):
        return None
    return body["records"]


def register_changed(c, reg):
    """A case's register (F11) read again just before its statement or letter is mailed (R90: every mailing of every kind;
    a termination only with R90 off) (`reg`: the robot's status and
    body, as n8n passes them): None when the read is whole, is of the case's own member, and is the same as the one
    the case was decided on; otherwise the reviewer's reason. A register not read again, read in part, or read for
    another member is a change: "none" is never assumed."""
    before = (c.get("member") or {}).get("records")
    if not reg or int(reg.get("status") or 0) != 200 or not isinstance((reg.get("body") or {}).get("records"), list):
        why = ((reg or {}).get("body") or {}).get("records_note") or ((reg or {}).get("body") or {}).get("error") \
            or f"status {(reg or {}).get('status')}" if reg else "no second read was made"
        return f"the old system's register (F11) could not be read again in full just before mailing ({why}): the " \
            "statement waits for the reviewer (the project's reading)"
    want, got = (c.get("member") or {}).get("member_no"), reg["body"].get("member_no")
    if not same_member(want, got):
        return f"the old system's register (F11) read again just before mailing is another member's " \
            f"({got or 'no member number'}), not the case's {want}: the statement waits for the reviewer"
    now = reg["body"]["records"]
    if register_key(now) == register_key(before):
        return None
    said = ", ".join(f"{r.get('code')} of {r.get('date')}" for r in now) or "none"
    return f"the old system's register (F11), read again just before mailing, differs from the read the case was " \
        f"decided on ({'not read in full' if before is None else len(before)} then, now: {said}): the statement waits " \
        "for the reviewer (the project's reading)"


def entry_refusal(c):
    """Whether the desk refuses the old system's entry of this case now: None, or (kind, why).
    "state": not the next step (a failed case, a step out of order, a flagged case with no decision).
    "sign_off": SIGN_OFF_EVERY_CASE is on and no person has decided the case.
    "gate": no decision, and the case does not hold what going out with no reviewer requires (plan 9.12 as amended,
    R90; `straight_through_holds`).
    "reads": an approval while a read not written in the request stands unsettled (R93).
    The check n8n runs before the robot's entry ("enter-check") and the record of the entry ("entered") both use it."""
    if c["failed"] or c["state"] not in expected(c, "entered"):
        return "state", f"the old system's entry is not the next step of a case {c['state']}" + \
            (" (failed)" if c["failed"] else "")
    if c["state"] == "assessed" and c["route"] != "clean":
        return "state", "a flagged case is entered only after approval"
    if c["state"] == "assessed" and not straight_through_holds(c):
        # plan 9.12 as amended: a termination entered with no reviewer must carry its confirmations and the two
        # calculators' agreement, as assessed; anything else waits for a person (R90: the register; SIGN_OFF_EVERY_CASE:
        # every case)
        if readings.SIGN_OFF_EVERY_CASE:
            return "sign_off", "the plan keeps a final sign-off (SIGN_OFF_EVERY_CASE): a case is entered in the old " \
                "system only after a person's approval"
        return "gate", "a termination without its confirmations and both calculators' agreement is entered only " \
            "after approval"
    if c["state"] == "approved" and reads_standing(c):
        return "reads", "approved with a read not written in the request and not settled by a person (R93): not " \
            "entered"
    return None


GATE_LINE = ("not confirmed to go out with no reviewer at the old system's entry (plan 9.12 as amended for a "
             "termination; R90: the register): the case waits for the reviewer")


def read_lines_standing(c):
    """The reasons naming each read that stands (R93), as the rule check writes them."""
    return [calc.read_line(f, v) for f, v in reads_standing(c)]


def judged_again(c, reg):
    """A case sent back at mailing (register_changed), judged again as at assessment on the register as read now
    (null when not read whole or not the case's member): its reasons (R90's register lines on a retirement), gate,
    separate calculator, draft statement and read-back all come from that read, so the reviewer never sees, nor
    approves, the draft decided before the change. (member, route, reasons, calc); the route is always the
    reviewer's."""
    now = register_now(c, reg)
    body = (reg or {}).get("body") or {}
    member = dict(c.get("member") or {}, records=now,
                  records_note=None if now is not None else
                  (body.get("records_note") or "not read again in full, or not for this member, before mailing"))
    _, reasons, k = assess_case(dict(c, member=member))
    return member, "review", reasons, k or {}


def reconcile_straight_through():
    """Every termination routed clean (no reviewer) carries its confirmations and the agreement, and no reviewer's
    decision; every termination the desk computed carries the separate calculator's record. A case that does not is
    listed: a termination that went out, or would, without what plan 9.12 as amended requires. Since R90 (2026-12-03),
    every other case routed with no reviewer (clean, or a recompute's confirmation) carries the register read in full
    and empty on its record, and no reviewer's decision."""
    bad, unchecked, n_clean, n_terms = [], [], 0, 0
    others, other_bad = 0, []
    for r in db().execute("SELECT id, route, member, calc, decision FROM cases WHERE route IN ('clean', 'confirm', 'confirmed') "
                          "AND (json_extract(calc, '$.kind') IS NULL OR json_extract(calc, '$.kind') != "
                          "'termination')").fetchall():
        others += 1
        if not straight_through_holds({"calc": json.loads(r["calc"] or "{}"), "member": json.loads(r["member"] or "null")}) \
                or r["decision"]:
            other_bad.append(r["id"])
    for r in db().execute("SELECT id, state, route, calc, decision FROM cases WHERE json_extract(calc, '$.kind') = "
                          "'termination'").fetchall():
        k = json.loads(r["calc"] or "{}")
        n_terms += 1
        if "second_calculator" not in k:
            unchecked.append(r["id"])
        if r["route"] == "clean":
            n_clean += 1
            if not straight_through_holds({"calc": k}) or r["decision"]:
                bad.append(r["id"])
    # every case entered in the old system or mailed with no person's decision, whatever its route says (a letter always
    # carries the reviewer's decision): with SIGN_OFF_EVERY_CASE on there must be none
    out = [r["id"] for r in db().execute("SELECT id FROM cases WHERE decision IS NULL AND (state IN ('entered', "
                                         "'mailing', 'sent') OR legacy_no IS NOT NULL) ORDER BY id").fetchall()]
    ok = not (bad or unchecked or other_bad or (readings.SIGN_OFF_EVERY_CASE and out))
    return ok, {"terminations": n_terms, "routed_clean": n_clean, "clean_without_gate": bad,
                "without_second_calculator": unchecked, "other_routed_unreviewed": others,
                "other_unreviewed_without_register": other_bad, "sign_off_every_case": readings.SIGN_OFF_EVERY_CASE,
                "out_with_no_person": len(out), "out_with_no_person_ids": out}


def status_possibly_written(c):
    """Whether the old system's status may rest on this case's file: its read-back is recorded, or a pass has gone
    past the mailing's checks (`released`), after which the robot may have written it before anything was saved."""
    return bool(c.get("status_read")) or first_event(c["id"], "released") is not None


def status_written_reason(c):
    """The reason a case sent back to the reviewer carries when its status was (or may have been) written (R92): a
    re-drive's pass, or a recount, can send back a case whose status an earlier pass set."""
    if not c.get("legacy_no") or not member_status.due(c) or not status_possibly_written(c):
        return []
    row = (c.get("status_read") or {}).get("row") or {}
    if row.get("status"):
        return [f"the old system's status was set to {row['status']} on {row.get('changed') or '?'} (effective "
                f"{row.get('effective')}, monthly {row.get('monthly')}, file {row.get('file')}); deciding otherwise "
                "than approving cancels it (R92)"]
    return [f"the old system's status on file {c['legacy_no']} may have been set by an earlier pass; deciding "
            "otherwise than approving cancels any change resting on it (R92)"]


def cancel_due(c):
    """A decision other than approval on this case cancels the status change on its file first (R92)."""
    return bool(c.get("legacy_no")) and bool(member_status.due(c)) and status_possibly_written(c)


def standing_on_file(history, file):
    """The changes on `file` still standing in a status history as the robot read it: each cancellation (screen 06)
    undoes the latest change."""
    changes = [r for r in history or [] if r.get("file") == file and not r.get("cancels")]
    undone = sum(1 for r in history or [] if r.get("file") == file and r.get("cancels"))
    return changes[:max(len(changes) - undone, 0)]


def reconcile_status():
    """R92: every case with a benefit file entered in the old system whose status is not where its decision leaves it
    is listed, with its state:
    - sent (or mailing) without the status read back as set: never expected (the mailing refuses it);
    - a status written (or possibly written) on a case not sent, and not cancelled, in any state (in review, referred,
      waiting for the member, closed, failed or stalled at the cancellation): fails, even while a person holds it;
    - entered and not yet sent, failed or stalled (the old system refused the change or stayed busy): fails;
    - entered and held by a person before any status was written: listed, and passes.
    A case decided otherwise before its status was ever written (no read-back, never released) is not listed: its
    file is entered and its status rightly untouched. A failing check means the old system's status and the case
    disagree, and a person must see it."""
    listed, entered = [], 0
    for r in db().execute("SELECT id FROM cases WHERE legacy_no IS NOT NULL AND legacy_no != '' ORDER BY id").fetchall():
        c = get(r["id"])
        entered += 1
        if not member_status.due(c):
            continue
        written, cancelled = status_possibly_written(c), bool((c.get("status_cancel") or {}).get("ok"))
        held = c["state"] in WAITING and not c["failed"]
        passes = False
        if c["state"] in ("sent", "mailing") and not letter_mode(c):
            if c["status_confirmed"]:
                continue
            why = "sent without its status read back"
        elif cancelled:
            continue
        elif written:
            why = "status written, not cancelled" + (", held by a person" if held else "")
        elif held:
            why, passes = "entered, held by a person", True
        elif c["state"] in DONE | {"letter"}:
            continue
        else:
            why = "entered, its status not set"
        listed.append({"case_id": c["id"], "file": c["legacy_no"], "state": c["state"], "failed": bool(c["failed"]),
                       "why": why, "held_by_a_person": held, "passes": passes})
    bad = [x["case_id"] for x in listed if not x["passes"]]
    return not bad, {"entered": entered, "entered_without_status": listed, "failing": bad}


def reconcile_queue_at_start():
    for _ in range(60):
        try:
            ok, rep = reconcile_queue()
            if rep["settling"]:                  # queued just before the restart: asked again once they have settled
                time.sleep(QUEUE_SETTLE_SECONDS + 5)
                ok, rep = reconcile_queue()
            ok2, rep2 = reconcile_stalled(STALL_MINUTES)
            con = db()
            event(con, 0, "reconciled_at_start", {"queue": rep, "stalled": rep2})
            con.commit()
            return
        except Exception:
            time.sleep(5)


# ---------- pages ----------

CSS = """<style>
:root{--bg:#f6f5f2;--fg:#1d1d1b;--mut:#6b6a66;--card:#fff;--line:#dedbd3;--warn:#9a3f12;--ok:#2f6b3a;--bad:#a1261c}
@media (prefers-color-scheme: dark){:root{--bg:#191917;--fg:#ecebe6;--mut:#a9a79f;--card:#23231f;--line:#3a3934;--warn:#e7a27c;--ok:#8fc79a;--bad:#f08a80}}
body{font:15px/1.45 system-ui,sans-serif;background:var(--bg);color:var(--fg);margin:0 auto;padding:16px;max-width:1100px}
h1{font-size:20px} table{border-collapse:collapse;width:100%;background:var(--card)} a{color:inherit}
td,th{border-bottom:1px solid var(--line);padding:6px 8px;text-align:left;vertical-align:top}
.tag{display:inline-block;padding:1px 8px;border-radius:9px;font-size:12px;border:1px solid var(--line)}
.review{color:var(--warn)} .clean{color:var(--ok)} .failed{color:var(--bad);font-weight:600}
.card{background:var(--card);border:1px solid var(--line);border-radius:8px;padding:12px 16px;margin:12px 0}
pre{white-space:pre-wrap;border:1px solid var(--line);padding:8px;overflow-x:auto}
button{font:inherit;padding:6px 14px;border-radius:6px;border:1px solid var(--line);cursor:pointer;background:var(--card);color:var(--fg)}
.fict{color:var(--warn);font-size:13px} .wrap{overflow-x:auto}</style>"""


def page(title, body):
    return (f"<!doctype html><html><head><meta charset='utf-8'><meta name='viewport' content='width=device-width,"
            f"initial-scale=1'><title>{html.escape(title)}</title>{CSS}</head><body><p class='fict'>Fictional plan "
            f"and members, for a software demonstration. Not actuarial advice.</p>{body}</body></html>")


money = termination_statement.money      # one money format: the statement read back before mailing is the one mailed


def money4(x):
    return f"{x:,.4f} $"


def drafted(c):
    """Whether the desk has a statement to send: a calculation, and for a termination either a value range (a
    member with a transfer right) or the immediate pension's options (past the cutoff). A value that could not be
    computed, or ends that do not bound it, leave nothing to send (docs/termination.md)."""
    k = c.get("calc")
    if k and k.get("kind") == "election":            # an election with a stop has nothing to send (section 12.4)
        return election.drafted(k)
    if k and k.get("kind") == "recompute":           # an alert or a stop has nothing to send
        return recompute.drafted(k)
    return bool(k) and (k.get("kind") != "termination" or k.get("low") is not None or bool(k.get("immediate")))


def filename(c):
    if letter_mode(c):
        return f"letter-{c['id']}.pdf"
    k = c.get("calc") or {}
    if k.get("kind") == "election":
        return f"{'notice' if k.get('choice') == 'refund' else 'confirmation'}-{c['id']}.pdf"
    if k.get("kind") == "recompute":
        return f"{'revised-statement' if k.get('changed') else 'confirmation'}-{c['id']}.pdf"
    return f"statement-{c['id']}.pdf"


def subject(c, fr):
    if letter_mode(c):
        return c["decision"]["letter"]["subject"]
    k = c.get("calc") or {}
    if k.get("kind") == "recompute":
        return ((("Votre relevé de rente de retraite révisé" if fr else "Your revised retirement pension statement")
                 if k.get("changed") else ("Confirmation de votre rente" if fr else "Confirmation of your pension")))
    if k.get("kind") == "election" and k.get("choice") == "refund":
        return "Avis : votre remboursement, vos instructions" if fr else "Notice: your refund, your instructions"
    if k.get("kind") == "election":
        return "Confirmation de votre choix" if fr else "Confirmation of your election"
    if (c.get("calc") or {}).get("kind") == "termination":
        return "Relevé de fin de participation active" if fr else "Statement on the end of active membership"
    return "Votre relevé de rente de retraite" if fr else "Your retirement pension statement"


def mail_text(c, fr):
    """The mail's text: the statement's covering note, or the reviewer's accepted letter; with the reviewer's accepted
    answer to the member's question after a statement's note."""
    if letter_mode(c):
        return c["decision"]["letter"]["text"]
    answer = (c.get("decision") or {}).get("answer")
    text = covering_note(c, fr)
    if answer:
        foot = "\n\nRégime FICTIF, démonstration logicielle." if fr else "\n\nFICTIONAL plan, software demonstration."
        text = text.replace(foot, "") + "\n\n" + ("Votre question : " if fr else "Your question: ") + answer + foot
    return text


def covering_note(c, fr):
    k = c.get("calc") or {}
    if k.get("kind") == "recompute":
        ys = ", ".join(map(str, k.get("years") or []))
        if k.get("changed"):
            return (f"Bonjour,\n\nLa dernière paie de {ys} est connue : votre rente a été recalculée avec vos gains "
                    "définitifs. Le relevé révisé joint remplace l'estimation de votre relevé.\n\nRégime FICTIF, "
                    "démonstration logicielle." if fr else
                    f"Hello,\n\nThe last pay of {ys} is known: your pension has been recomputed with your final earnings. "
                    "The attached revised statement replaces the estimate in your statement.\n\nFICTIONAL plan, "
                    "software demonstration.")
        return (f"Bonjour,\n\nLa dernière paie de {ys} est connue : vos gains définitifs donnent le même montant, votre "
                "rente estimée est confirmée. Le document joint le confirme.\n\nRégime FICTIF, démonstration logicielle."
                if fr else
                f"Hello,\n\nThe last pay of {ys} is known: your final earnings give the same amount, so your estimated "
                "pension is confirmed. The attached document confirms it.\n\nFICTIONAL plan, software demonstration.")
    if (c.get("calc") or {}).get("kind") == "election" and c["calc"].get("choice") == "refund":
        ref = c.get("ref") or "-"
        return (f"Bonjour,\n\nNous avons bien reçu votre demande de remboursement. L'avis joint vous demande comment le "
                f"remboursement doit être fait : répondez au comité dans les 30 jours en indiquant la référence {ref}."
                "\n\nRégime FICTIF, démonstration logicielle." if fr else
                f"Hello,\n\nWe have received your application for a refund. The attached notice asks how the refund is "
                f"to be made: please reply to the committee within 30 days, quoting the reference {ref}.\n\n"
                "FICTIONAL plan, software demonstration.")
    if (c.get("calc") or {}).get("kind") == "election":
        return ("Bonjour,\n\nNous avons bien reçu votre réponse à votre relevé. Le document joint la confirme.\n\n"
                "Régime FICTIF, démonstration logicielle." if fr else
                "Hello,\n\nWe have received your answer to your statement. The attached document confirms it.\n\n"
                "FICTIONAL plan, software demonstration.")
    if (c.get("calc") or {}).get("kind") == "termination":
        return ("Bonjour,\n\nVous trouverez ci-joint votre relevé de fin de participation active.\n\nRégime FICTIF, démonstration logicielle."
                if fr else "Hello,\n\nYour statement on the end of active membership is attached.\n\nFICTIONAL plan, software demonstration.")
    return ("Bonjour,\n\nVous trouverez ci-joint votre relevé de rente de retraite.\n\nRégime FICTIF, démonstration logicielle."
            if fr else "Hello,\n\nYour retirement pension statement is attached.\n\nFICTIONAL plan, software demonstration.")


def lang_tools(m):
    """The statement's language tools: (fr, t, cur, cur4, n), from the language on record (the model's guess of it
    proved unreliable)."""
    fr = m.get("lang") == "fr"

    def t(f, e):
        return f if fr else e
    cur = termination_statement.french(money) if fr else money       # "64 052,84 $" in French, as on termination
    cur4 = termination_statement.french(money4) if fr else money4

    def n(x, spec):
        return termination_statement.num(x, spec, fr)
    return fr, t, cur, cur4, n


def retirement_rows(m, k, extra=(), waiver=True, member_row=True):
    """The retirement statement's rows for the calculation k. The year-end recompute's revised statement uses them
    too, with its own rows after the form (`extra`), without the member row it prints itself, and without the
    spouse's waiver once the pension's first payment is made: Act s. 88.1 lets the spouse revoke a waiver of the
    s. 87, second paragraph, pension only before the first payment of the member's pension."""
    fr, t, cur, cur4, n = lang_tools(m)
    pct = t(" %", "%")
    form = {"JS60": t("rente réversible à 60 % au conjoint, sans réduction", "joint and survivor, 60% to the spouse, unreduced"),
            "G060": t("rente viagère garantie 60 mois", "life pension guaranteed for 60 months")}[k["form"]]
    rows = [
        (t("Participant", "Member"), f"{html.escape(m['given'])} {html.escape(m['surname'])} ({m['member_no']})"),
        (t("Date de retraite", "Retirement date"), k["retirement_date"]),
        (t("Service crédité (2.2)", "Credited service (2.2)"), f"{k['service_months']} {t('mois', 'months')} = {n(k['service_years'], '.4f')}"),
        (t("Salaire moyen final (2.4)", "Final average earnings (2.4)"), f"{cur(k['fae'])} ({', '.join(map(str, k['fae_years']))})"),
        (t("MGA moyen (2.5)", "Average YMPE (2.5)"), cur(k["avg_ympe"])),
        (t("Rente normale annuelle (4.1)", "Normal annual pension (4.1)"),
         # the desk works in exact fractions and rounds once; parts printed to cents made the line recompute up to
         # 0.35 off, four places keep it within a cent, and the line says the parts are rounded (tests/test_calc.py)
         f"{k['service_months']}/12 × ({cur4(k['accrual_lower'])} + {cur4(k['accrual_upper'])}) = {cur(k['normal_annual'])}"
         + t(" (composantes arrondies à l'affichage ; montant calculé exactement)",
             " (parts rounded for display; the amount is computed exactly)")),
        (t("Réduction (5.2, 5.3)", "Reduction (5.2, 5.3)"), f"{k['reduction_months']} × {n(0.25, '.2f')}{pct} = {n(k['reduction_pct'], '.2f')}{pct}"),
        (t("Rente annuelle", "Annual pension"), cur(k["annual"])),
        (t("Rente mensuelle", "Monthly pension"), f"<b>{cur(k['monthly'])}</b>"),
        (t("Forme (6)", "Form (6)"), form),
    ][0 if member_row else 1:] + list(extra)
    if k.get("estimated_years"):                      # plan 2.4, R30 (the author's choices of 2026-12-01, R36 included)
        after = k.get("estimated_after_year_end") or []
        open_ys = ", ".join(str(y) for y in k["estimated_years"] if y not in after)
        over_ys = ", ".join(map(str, after))
        parts = []
        if open_ys:                                   # the year not over when the request arrived: as it always read
            parts.append(t(f"les gains de {open_ys} sont le salaire de base annuel au dossier, l'année n'étant pas encore "
                           f"entièrement payée : cette rente est une estimation, confirmée après la dernière paie de {open_ys}",
                           f"the earnings for {open_ys} are the annual base salary on record, as the year is not yet fully "
                           f"paid: this pension is an estimate, confirmed after the last pay of {open_ys}"))
        if over_ys:                                   # R36: over, but its final figure is not yet on record
            parts.append(t(f"les gains de {over_ys} sont le salaire de base annuel au dossier, le chiffre définitif de la "
                           f"paie de {over_ys} n'étant pas encore inscrit : cette rente est une estimation, confirmée "
                           "lorsque ce chiffre sera inscrit",
                           f"the earnings for {over_ys} are the annual base salary on record, as the final payroll figure "
                           f"for {over_ys} is not yet on record: this pension is an estimate, confirmed once that figure "
                           "is recorded"))
        rows.append((t("Estimation (2.4)", "Estimate (2.4)"), t(" ; ", "; ").join(parts)))
    if k.get("survivor_annual") is not None:                          # plan 6.1, JS60 only
        rows += [
            (t("Rente du conjoint survivant (6.1 ; Loi, art. 87 ; r. 6, art. 58(4)c.2))",
               "Survivor pension (6.1; Act s. 87; r. 6 s. 58(4)(c.2))"),
             t(f"60 % de la rente : {cur(k['survivor_annual'])} par année ({cur(k['survivor_monthly'])} par mois), "
               "versée à vie au conjoint après votre décès",
               f"60% of the pension: {cur(k['survivor_annual'])} a year ({cur(k['survivor_monthly'])} a month), "
               "paid to your spouse for life after your death")),
            (t("Renonciation du conjoint (Loi, art. 88.1)", "Spouse's waiver (Act s. 88.1)"),
             t("votre conjoint peut renoncer à la rente de conjoint survivant par une déclaration au comité, et révoquer "
               "cette renonciation avant le premier versement de votre rente ; le comité vous indiquera alors la forme versée",
               "your spouse may waive the survivor pension by a statement to the committee, and may revoke the waiver "
               "before the first payment of your pension; the committee will then tell you the form paid")),
        ][:2 if waiver else 1]
    if k.get("s8503"):
        rows.append((t("Règlement de l'impôt sur le revenu, art. 8503(3)c)(ii)", "Income Tax Regulations s. 8503(3)(c)(ii)"),
                     t(f"respecté : plafond {cur(k['s8503']['limit_annual'])} ({k['s8503']['y_months']} mois)",
                       f"met: limit {cur(k['s8503']['limit_annual'])} ({k['s8503']['y_months']} months)")
                     if k["s8503"]["pass"] else t("non respecté", "not met")))
    if k.get("s72"):
        rows.append((t("Loi RCR, art. 72 (valeur de la rente anticipée)", "SPP Act s. 72 (value of the early pension)"),
                     (t("respecté", "met") if k["s72"]["pass"] else t("non respecté", "not met"))
                     + t(f" aux quatre coins des écarts ; taux de {k['s72']['rates_month']} (Statistique Canada, tableau 10-10-0122-01) ; "
                         "mortalité CPM2014, échelle CPM-B (ICA)",
                         f" at the four spread corners; rates of {k['s72']['rates_month']} (Statistics Canada table 10-10-0122-01); "
                         "mortality CPM2014, scale CPM-B (CIA)")))
    rows += termination_statement.member_rows(m, t, termination.plan_data().get("annuity_purchasing_policy"))
    return rows


def gate_card(c):
    """A termination's plan 9.12 record, as amended: who sent it, each confirmation, and both calculators' figures."""
    k = c.get("calc") or {}
    gate, rec = k.get("straight_through") or {}, k.get("second_calculator") or {}
    who = (f"<p><b>Sent by {html.escape(k['sent_by'])}.</b></p>" if c.get("route") == "clean" and k.get("sent_by")
           else "<p><b>Not sent straight through (plan 9.12 as amended): a person decides.</b></p>")
    checks = "".join(f"<li>{'confirmed' if v.get('ok') else '<b>not confirmed</b>'}: {html.escape(n)}, "
                     f"{html.escape(str(v.get('note')))}</li>" for n, v in (gate.get("checks") or {}).items())
    if not rec.get("ran"):
        agree = f"<p>The separate calculator gave no result: {html.escape(str(rec.get('error')))}</p>"
    elif rec.get("differences") or rec.get("reasons"):
        agree = ("<p>The two calculators do not agree:</p><table><tr><th>figure</th><th>desk</th><th>separate "
                 "calculator</th></tr>" + "".join(f"<tr><td>{html.escape(d['figure'])}</td><td>{html.escape(str(d['desk']))}"
                                                  f"</td><td>{html.escape(str(d['second']))}</td></tr>"
                                                  for d in rec.get("differences") or []) + "</table>"
                 + "".join(f"<p>The separate calculator refers it: {html.escape(r)}</p>" for r in rec.get("reasons") or []))
    else:
        agree = f"<p>Both calculators agree on {rec.get('compared')} figures, money to the cent.</p>"
    return f"<div class='card'>{who}<ul>{checks}</ul>{agree}</div>"


def letter_page(c):
    """The reviewer's accepted letter as mailed: its text, escaped, on the desk's page (printed to the PDF mailed)."""
    lt = c["decision"]["letter"]
    return page("Letter", f"<h1>{html.escape(lt['subject'])}</h1><pre style='border:0;font:inherit'>"
                          f"{html.escape(lt['text'])}</pre><p style='font-size:12px'>{html.escape(drafts.letter_ref(c))}"
                          f" · {'Demande' if (c.get('member') or {}).get('lang') == 'fr' else 'Request'} #{c['id']}</p>")


def statement(c):
    if letter_mode(c):
        return letter_page(c)
    m, k = c["member"], c["calc"]
    if k.get("kind") == "election":
        return election.render(c, page, money, first_event(c["id"], "mailing", last=True))
    if k.get("kind") == "termination":
        return termination_statement.render(c, page, money)
    if k.get("kind") == "recompute":                                  # plan 2.4 (R30): a new document
        c = shown(c)                                                  # unmailed: counted to the desk's day (R33)
        return recompute.render(c, page, money, lambda m, k, extra, waiver: retirement_rows(
            m, k, extra=extra, waiver=waiver, member_row=False), lang_tools)
    _, t, _, _, _ = lang_tools(m)
    rows = retirement_rows(m, k)
    body = (f"<h1>{t('Relevé de rente de retraite', 'Retirement pension statement')}</h1>"
            f"<p>{t('Régime de retraite des employés salariés de Ferronnerie Val-Brume inc. (FICTIF)', 'Pension Plan for the Salaried Employees of Ferronnerie Val-Brume inc. (FICTIONAL)')}</p>"
            "<table>" + "".join(f"<tr><th>{a}</th><td>{b}</td></tr>" for a, b in rows) + "</table>"
            f"<p style='font-size:12px'>{t('Les numéros renvoient aux articles du texte du régime. Loi sur les régimes complémentaires de retraite (RLRQ c R-15.1), art. 71, 72, 87, 88.1, 113, 114, et son règlement (r. 6). MGA et plafond : Agence du revenu du Canada.', 'Numbers refer to sections of the plan text. Supplemental Pension Plans Act (CQLR c R-15.1), ss. 71, 72, 87, 88.1, 113, 114, and its regulation (r. 6). YMPE and limit: Canada Revenue Agency.')}</p>"
            f"<p style='font-size:12px'>ENCLUME {html.escape(c.get('legacy_no') or '-')} · {t('Demande', 'Request')} #{c['id']}</p>")
    return page("Statement", body)


# ---------- the reviewer's draft, tasks and queues (version 2.7) ----------

RESOLUTION_TITLE = {"approve": "Approve: enter and send the statement",
                    "ask": "Ask the member, by letter", "confirm": "Ask, at the address on record, to confirm the request",
                    "decline": "Decline, by letter", "refer": "Refer", "person": "No draft: a person decides"}
esc = html.escape


def checks_list(checks):
    return "<ul>" + "".join(f"<li>{'ok' if x['ok'] else '<b class=failed>fails</b>'}: {esc(x['name'])}: {esc(str(x['note']))}"
                            "</li>" for x in checks or []) + "</ul>"


def draft_card(c, closed=False):
    """The draft on the case page: the resolution and why, the letter and the answer with their checks' notes, every
    text escaped (the model's and the member's words alike). In review, the letter and the answer are editable and the
    draft can be accepted (with the edits) or discarded."""
    d = c.get("draft")
    if not d:
        return "" if closed else "<div class='card'><b>Draft</b><p>No draft for this case.</p></div>"
    b, live = d["body"], (not closed and d["status"] == "proposed")
    res = b["resolution"]
    title = RESOLUTION_TITLE.get(res["kind"], res["kind"]) + (f" to the {res['queue']}" if res.get("queue") else "")
    out = [f"<div class='card'><b>Draft ({esc(d['status'])}): {esc(title)}</b>"]
    if res.get("asks"):
        out.append(f"<p>Asks: {esc(', '.join(res['asks']))}</p>")
    note = (c.get("extracted") or {}).get("notes")
    if note:                                   # R-D3: shown, never a stop for the draft
        out.append(f"<p><b>The reading model notes</b> (read it before accepting): {esc(str(note))}</p>")
    out.append("<ul>" + "".join(f"<li>{esc(f)}: {esc('; '.join(rs))}</li>" for f, rs in (res.get("faults") or {}).items())
               + "".join(f"<li>not in the table: {esc(r)}</li>" for r in res.get("unknown") or [])
               + "".join(f"<li>waits for the next assessment: {esc(r)}</li>" for r in res.get("waiting") or []) + "</ul>")
    if res["kind"] == "person":
        out.append(f"<p>{esc('; '.join(res.get('why') or []))}</p>")
    lt = b.get("letter")
    if lt:
        out.append(f"<p><b>Letter</b> ({esc(lt['template'])}): {esc(lt['subject'])}</p>")
        out.append(f"<textarea name='letter' rows='14' cols='90'>{esc(lt['text'])}</textarea>" if live else
                   f"<pre>{esc(lt['text'])}</pre>")
        out.append(checks_list(lt["checks"]))
    a = b.get("answer")
    if a:
        out.append("<p><b>The member's question</b></p><pre>" + esc("\n".join(a["plan"].get("sentences") or [])) + "</pre>")
        if a.get("ok"):
            out.append(f"<p>The answer is the plan's own text of section(s) {esc(', '.join(a['cited']))}, chosen by "
                       f"{esc(str(a.get('model')))}" + (" (in the letter above)." if lt else " (added to the statement's "
                       "mail).") + " <b>What the code checked:</b> the sections are among those it allows for this "
                       "topic and apply to this member's record; two draws chose the same; every word of the question is "
                       "a function word or is found in them (as written, by its first five letters, or through a short "
                       "list of equivalents); no amount, date or record fact. The text is the sections' own, without the "
                       "plan's dated editorial notes. <b>Not checked:</b> whether these sections answer what this member "
                       "asked. Read them before accepting.</p>")
            out.append("<pre>" + esc("\n\n".join(f"{s}: {drafts.provision(s)}" for s in a["cited"])) + "</pre>")
            if not lt:
                out.append(f"<textarea name='answer' rows='5' cols='90'>{esc(a['text'])}</textarea>" if live else
                           f"<pre>{esc(a['text'])}</pre>")
        else:
            out.append("<p><b>A person answers this question</b>: no answer passed the check. Accepting, approving "
                       "or referring opens a question task for a person (on the referrals page); answering by hand needs "
                       "a note, which is the answer.</p>")
        out.append(checks_list(a.get("checks")))
        for i, dr in enumerate(a.get("draws") or []):
            out.append(f"<details><summary>Model draft {i + 1}</summary><pre>{esc(str(dr.get('raw') or dr.get('error')))}"
                       "</pre></details>")
    if d.get("action"):
        out.append(f"<p>Reviewer: {esc(json.dumps(d['action'], ensure_ascii=False))}</p>")
    if live and res["kind"] != "person":
        out.append(f"<p><b>Accept the draft</b> is your decision: it does what the draft says ({esc(title)}). The "
                   "Approve, Refer and Reject buttons further down decide without the draft, which is then marked "
                   "superseded.</p>")
        out.append(f"<input type='hidden' name='draft_hash' value='{esc(d['hash'])}'>"
                   "<button name='decision' value='accept'>Accept the draft</button> "
                   "<button name='decision' value='discard'>Discard the draft</button>")
    elif live:
        out.append("<button name='decision' value='discard'>Mark the draft seen</button>")
    return "".join(out) + "</div>"


READ_LABELS = {"requested_retirement_date": "Retirement date", "termination_date": "Last day of employment",
               "date_of_birth": "Date of birth", "surname": "Surname", "member_no": "Member number"}
DATE_READS = ("requested_retirement_date", "termination_date", "date_of_birth")


def member_lines(c, field):
    """What the member wrote that bears on a read, for the reviewer's eye: the member's own lines (the subject and the
    body less its ">" quoted lines, as the check reads them); for a date or the number, only the lines with a figure."""
    lines = [x.strip() for x in (calc.member_words(read_text(c) or "") or "").split("\n") if x.strip()]
    if field != "surname":
        lines = [x for x in lines if re.search(r"\d", x)] or lines
    return lines[:12]


def reads_card(c):
    """R93: each read the model made that is not written in the request, with what the member wrote and the two acts
    (correct by typing the value, or confirm it as read), each its own form with the case's token; then the acts already
    taken. Empty when none stands and none was settled. Every text escaped."""
    standing, acts = (reads_standing(c) if c.get("state") == "in_review" else []), c.get("read_acts") or []
    if not standing and not acts:
        return ""
    out = ["<div class='card'>"]
    if standing:
        out.append("<b class='failed'>Reads to settle before approval (R93)</b><p>The model read these fields, and the "
                   "request does not write them as read. Approve is refused until each is corrected (type what the "
                   "member wrote) or confirmed as read; the case is then judged again on it.</p>")
    for f, v in standing:
        kind = "date" if f in DATE_READS else "text"
        out.append(f"<div class='card'><p><b>{esc(READ_LABELS[f])}</b>: read <b>{esc(str(v))}</b></p>"
                   "<p>What the member wrote:</p><pre>" + esc("\n".join(member_lines(c, f))) + "</pre>"
                   f"<form method='post' action='/queue/{c['id']}/read'><input type='hidden' name='csrf' "
                   f"value='{csrf(c['id'])}'><input type='hidden' name='field' value='{esc(f)}'>"
                   f"<input type='hidden' name='read' value='{esc(str(v))}'>"
                   f"Correct to <input name='value' type='{kind}' size='20'> "
                   "<button name='act' value='correct'>Correct</button> "
                   f"<button name='act' value='confirm'>Confirm as read ({esc(str(v))})</button></form></div>")
    if acts:
        out.append("<p><b>Reads settled by the reviewer</b></p><ul>" + "".join(
            f"<li>{esc(READ_LABELS.get(a['field'], a['field']))}: {esc(a['act'])}ed by {esc(a['by'])} at {esc(a['at'])}"
            + (f", read {esc(str(a['read']))}, now {esc(str(a['value']))}" if a["act"] == "correct" else
               f", as read: {esc(str(a['value']))}") + "</li>" for a in acts) + "</ul>")
    return "".join(out) + "</div>"


def settle_value(c, field, act, typed, read):
    """R93: the value a reviewer's act settles a read on, or (None, why) when refused. A confirmation keeps the read; a
    correction must be a valid value of its field, differ from the read, and, for the member number, be the number of
    the record the robot read: another number is another member, whose record this case never read."""
    if act == "confirm":
        return read, None
    if act != "correct":
        return None, "unknown act"
    typed = " ".join((typed or "").split())
    if not typed:
        return None, "type the value the member wrote"
    if field in DATE_READS:
        if not calc.d(typed):
            return None, "a date is typed as YYYY-MM-DD"
        typed = calc.d(typed).isoformat()
    elif field == "member_no":
        typed = typed.replace(" ", "").upper()
        held = (c.get("member") or {}).get("member_no")
        if not same_member(typed, held):
            return None, (f"the record on this case is {held or 'none'}'s, read under the number the model read; "
                          f"{typed} is another member, whose record was never read: answer by hand or refer")
    elif not re.search(r"[^\W\d_]", typed) or len(typed) > 80 or any(ord(ch) < 32 for ch in typed):
        return None, "a surname has letters, at most 80 characters"
    if typed == read:
        return None, "the value typed is the value read: confirm it as read instead"
    return typed, None


ENTERED = (("type", lambda k: k.get("entry_type") or "R"), ("date", lambda k: k.get("entry_date") or
                                                                         k.get("retirement_date")),
           ("form", lambda k: k.get("form")), ("monthly", lambda k: k.get("monthly")))


def entered_on_misread(filed, field, read, before, after):
    """R93: the reason on a case corrected after its entry in the old system, when what the robot's entry carries (its
    type, date, form and monthly amount, n8n's "Enter in the old system (screens)") differs between the case's
    calculation before the correction and after it: that file carries the values computed on the misread value, so a
    person corrects it. None when they are the same (a surname, say, is not in the entry)."""
    show = lambda v: "none" if v is None else v
    if not after:                      # the case judged again computes nothing: whatever was entered is in question
        if not before:
            return None
        was, now_ = ", ".join(f"{n} {show(f(before))}" for n, f in ENTERED), "no calculation"
    else:
        before = before or {}
        diff = [(n, f(before), f(after)) for n, f in ENTERED if f(before) != f(after)]
        if not diff:
            return None
        was = ", ".join(f"{n} {show(b)}" for n, b, _ in diff)
        now_ = ", ".join(f"{n} {show(a)}" for n, _, a in diff)
    return (f"the old system's file {filed} was entered while the {dict(calc.GROUNDED_READS)[field]} read {read}; the "
            f"case then gave {was}, and corrected it gives {now_}: a person checks the file in the old system and "
            "corrects it (R93)")


def rejudged(c, acts):
    """R93: the case judged again on its reads as settled (`acts`, the case's read acts with the new one), as at
    assessment: the corrected field written into the fields (so a later recompute reads it too), the rule check and the
    calculation run again, the separate calculator where it runs. The lines the desk added to the reasons outside the
    rule check (a reply linked, a send-back at mailing, a status written, a recount) are kept, and so are a calculation's
    entry in the old system (entered_as) and its send-back (sent_back_by). The route stays the reviewer's.
    (extracted, reasons, calc)."""
    x = dict(c.get("extracted") or {}, **{a["field"]: a["value"] for a in acts})
    _, before, _ = assess_case(c)
    _, after, k = assess_case(dict(c, extracted=x, read_acts=acts))
    kept = [r for r in c.get("reasons") or [] if r not in before and r not in after]
    old = c.get("calc") or {}
    if k is not None:
        k = dict(k, **{f: old[f] for f in ("entered_as", "sent_back_by") if old.get(f)})
    return x, list(after) + kept, k


def tasks_card(c):
    """The case's open and closed tasks (a referral, the member's reply awaited, a question for a person), with the
    form a person closes a task by, a note required."""
    if not c.get("tasks"):
        return ""
    rows = []
    for t in c["tasks"]:
        link = f" · reply: <a href='/queue/{t['linked_case']}'>case #{t['linked_case']}</a>" if t.get("linked_case") else ""
        close = "" if t["state"] != "open" else (
            f"<form method='post' action='/cases/{c['id']}/close' style='display:inline'><input type='hidden' name='csrf'"
            f" value='{csrf(c['id'])}'><input type='hidden' name='task' value='{t['id']}'> note <input name='note' "
            "size='30'> <button>Close</button></form>")
        rows.append(f"<li>{esc(t['kind'])} ({esc(t['queue'])}), {esc(t['state'])} since {esc(t['opened'])}{link}"
                    f"{' · ' + esc(t['note']) if t.get('note') else ''} {close}</li>")
    return "<div class='card'><b>Tasks</b><ul>" + "".join(rows) + "</ul></div>"


def referrals_page():
    rs = db().execute("SELECT t.*, c.sender FROM tasks t JOIN cases c ON c.id=t.case_id WHERE t.state='open' AND "
                      "t.kind IN ('refer','question') ORDER BY t.queue, t.id").fetchall()
    body = "<h1>Referrals</h1><p><a href='/queue'>Reviewer's queue</a> · <a href='/waiting'>Waiting for the member</a></p>"
    for q in list(readings.REFER_ORDER) + ["person"]:
        items = [r for r in rs if r["queue"] == q]
        body += (f"<div class='card'><b>{esc(q)}</b> ({len(items)})<ul>" + "".join(
            f"<li><a href='/queue/{r['case_id']}'>case #{r['case_id']}</a> · {esc(r['kind'])} · {esc(r['sender'] or '')}"
            f" · since {esc(r['opened'])}</li>" for r in items) + "</ul></div>")
    return body


def other_linked(c):
    """Every other case on the desk, not closed, in any state (sent and confirmed included), that is linked to this
    one, as the page finds them now: by member number (`history`, the lookup of the rule check's own duplicate test),
    or by the sender's address (as `address` keeps it at intake), which also reaches a message that states no number
    or was never read. [(case, how)], how naming the link: "same member number", "same address", or both. A case is
    ready to approve only with none (version 3.2). Not linked: a message from another address that states no number."""
    found = {h["id"]: (h, ["same member number"]) for h in history(c) if h["state"] != "closed"}
    key = address(c.get("sender"))
    if key:
        for r in db().execute("SELECT id, state FROM cases WHERE id != ? AND state != 'closed' AND lower(sender) = ? "
                              "ORDER BY id", (c["id"], key)):
            found.setdefault(r["id"], (dict(r), []))[1].append("same address")
    return [(h, " and ".join(how).replace("number and same address", "number and address"))
            for _, (h, how) in sorted(found.items())]


def other_open_lines(c):
    """Display only (version 3.2): a line for each case `other_linked` finds that no reason of the case names, naming the
    link and the state. "another open request from this member (<link>): case #N" while it is open (any state but
    sent, confirmed, closed); "another request from this member (<link>) was already sent (confirmed): case #N" once
    it is finished, only on a case that can be drafted, a retirement or a termination (`drafts_for`: a recompute or an
    election follows a sent statement by nature, and is never ready). When the address is the only link, the other
    case may be another member's (a shared mailbox), so the line does not say "this member": "another open message
    from this address: case #N", "another message from this address was already sent: case #N". So each case kept out
    of "Ready to approve" by another case, that could be ready otherwise, says why."""
    out, reasons = [], c.get("reasons") or []
    for h, how in other_linked(c):
        if any(f"case #{h['id']} " in r for r in reasons):
            continue
        who = "message from this address" if how == "same address" else f"request from this member ({how})"
        if h["state"] not in DONE:          # still open: received, in review, waiting, entered, mailing
            out.append(f"another open {who}: case #{h['id']}")
        elif drafts_for(c):
            out.append(f"another {who} was already {h['state']}: case #{h['id']}")
    return out


def ready_to_approve(c):
    """Version 3.2, display only: a case in the reviewer's queue that only the plan's final sign-off holds
    (SIGN_OFF_EVERY_CASE on). Its one reason is the sign-off line; its live draft, made on the case as it stands, is
    "approve"; a statement is drafted; no read stands that R93 would refuse; and no other case under this member number
    or from this address is on the desk, closed ones apart (`other_linked`, sent ones included: a later message is
    seen though the case was assessed before it). Anything else needs a person.
    It changes no route, state or decision: the reviewer's page and its checks are the same for both sections."""
    if not readings.SIGN_OFF_EVERY_CASE or c.get("state") != "in_review" or c.get("failed"):
        return False
    d = c.get("draft") or {}
    return (c.get("reasons") or []) == [drafts.SIGN_OFF_LINE] and d.get("status") == "proposed" \
        and ((d.get("body") or {}).get("resolution") or {}).get("kind") == "approve" \
        and d.get("inputs_hash") == drafts.hash_of(drafts.inputs_of(c)) and drafted(c) and not reads_standing(c) \
        and not other_linked(c)


def queue_split_page():
    """The reviewer's queue with SIGN_OFF_EVERY_CASE on (version 3.2): "Ready to approve" (`ready_to_approve`, each with
    its monthly amount and form) above "Needs a person" (every other case, with its reasons, as the queue showed them
    before). With the switch off the queue is the one list it always was."""
    cases = [get(r["id"]) for r in db().execute("SELECT id FROM cases WHERE state='in_review' ORDER BY id")]
    ready = [c for c in cases if ready_to_approve(c)]
    rest = [c for c in cases if not ready_to_approve(c)]

    def figures(c):
        """The monthly amount and form the approval would enter and mail; a termination's deferred pension is paid
        from the normal retirement date, as its statement says."""
        k = c.get("calc") or {}
        start = f" from {esc(k['normal_retirement_date'])}" if k.get("kind") == "termination" and \
            k.get("normal_retirement_date") else ""
        return " · ".join(x for x in (f"{money(k['monthly'])} a month{start}" if k.get("monthly") is not None else "",
                                      f"form {esc(k['form'])}" if k.get("form") else "") if x)

    def note(c):                               # R-D3: the reading model's note, as the case page shows it
        n = (c.get("extracted") or {}).get("notes")
        return f"<p>The reading model notes: {esc(str(n))}</p>" if n else ""
    head = ("<h1>Reviewer's queue</h1><p><a href='/'>All cases</a> · <a href='/referrals'>Referrals</a> · "
            "<a href='/waiting'>Waiting for the member</a></p>")
    ready_html = (f"<h2>Ready to approve ({len(ready)})</h2><p>Checked for each: its one reason is the plan's final "
                  "sign-off; its draft is \"approve\" with a statement; no read waits to be settled; no other case under "
                  "this member number or from this address, except closed ones. Open each to approve it.</p>" + ("".join(
                      f"<div class='card'><b><a href='/queue/{c['id']}'>Case #{c['id']}</a></b> · "
                      f"{html.escape(c.get('sender') or '')} · {figures(c)}{note(c)}</div>" for c in ready)
                      or "<p>None.</p>"))
    rest_html = f"<h2>Needs a person ({len(rest)})</h2>" + ("".join(
        f"<div class='card'><b><a href='/queue/{c['id']}'>Case #{c['id']}</a></b> · {html.escape(c.get('sender') or '')}<ul>"
        + "".join(f"<li>{html.escape(x)}</li>" for x in (c.get("reasons") or []) + other_open_lines(c)) + "</ul></div>"
        for c in rest) or "<p>Nothing waits.</p>")
    return head + ready_html + rest_html


def waiting_page():
    rs = db().execute("SELECT t.*, c.sender FROM tasks t JOIN cases c ON c.id=t.case_id WHERE t.state='open' AND "
                      "t.kind='await_member' ORDER BY t.id").fetchall()
    return ("<h1>Waiting for the member</h1><p><a href='/queue'>Reviewer's queue</a> · <a href='/referrals'>Referrals"
            "</a></p><div class='card'><ul>" + "".join(
                f"<li><a href='/queue/{r['case_id']}'>case #{r['case_id']}</a> · {esc(r['sender'] or '')} · letter mailed"
                f" {esc(r['opened'])}" + (f" · <b>reply arrived: <a href='/queue/{r['linked_case']}'>case "
                                        f"#{r['linked_case']}</a></b>" if r["linked_case"] else " · no reply yet")
                + "</li>" for r in rs) + "</ul></div>")


# ---------- HTTP ----------

class H(BaseHTTPRequestHandler):
    def log_message(self, fmt, *args):
        pass

    def out(self, status, body, ctype="application/json"):
        data = (json.dumps(body, ensure_ascii=False) if ctype == "application/json" else body).encode()
        self.send_response(status)
        self.send_header("Content-Type", ctype + "; charset=utf-8")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def html(self, status, title, body):
        self.out(status, page(title, body), "text/html")

    def body(self):
        raw = self.rfile.read(int(self.headers.get("Content-Length") or 0))
        if "json" in (self.headers.get("Content-Type") or ""):
            return json.loads(raw or b"{}")
        return {k: v[0] for k, v in parse_qs(raw.decode(), keep_blank_values=True).items()}

    def do_GET(self):
        p = urlparse(self.path).path.rstrip("/") or "/"
        parts = p.strip("/").split("/")
        if p == "/health":
            return self.out(200, {"ok": True})
        if p == "/clock":
            return self.out(200, {"today": today().isoformat(), "settable": CLOCK_SETTABLE})
        if p == "/report/cases":
            ids = [r["id"] for r in db().execute("SELECT id FROM cases ORDER BY id")]
            return self.out(200, [get(i) for i in ids])
        if p == "/":
            rs = db().execute("SELECT id, source, sender, state, route, failed, legacy_no, run_id, updated FROM cases ORDER BY id DESC LIMIT 300").fetchall()
            body = ("<h1>Desk: all cases</h1><p><a href='/queue'>Reviewer's queue</a></p><div class='wrap'><table><tr><th>#</th>"
                    "<th>source</th><th>from</th><th>state</th><th>route</th><th>old system</th><th>run</th><th>updated</th></tr>")
            for r in rs:
                resend = "<input type='hidden' name='resend' value='1'>" if r["state"] == "mailing" else ""
                st = (f"<span class='failed'>failed at {r['state']}</span> <form method='post' action='/cases/{r['id']}/redrive' "
                      f"style='display:inline'><input type='hidden' name='csrf' value='{csrf(r['id'])}'>{resend}<button>"
                      f"{'re-send statement' if resend else 're-drive'}</button></form>") if r["failed"] else r["state"]
                body += (f"<tr><td><a href='/queue/{r['id']}'>{r['id']}</a></td><td>{r['source']}</td><td>{html.escape(r['sender'] or '')}</td>"
                         f"<td>{st}</td><td><span class='tag {r['route'] or ''}'>{r['route'] or ''}</span></td>"
                         f"<td>{r['legacy_no'] or ''}</td><td>{html.escape(r['run_id'] or '')}</td><td>{r['updated']}</td></tr>")
            return self.html(200, "Desk", body + "</table></div>")
        if p == "/referrals":
            return self.html(200, "Referrals", referrals_page())
        if p == "/waiting":
            return self.html(200, "Waiting for the member", waiting_page())
        if p == "/queue" and readings.SIGN_OFF_EVERY_CASE:
            return self.html(200, "Queue", queue_split_page())  # version 3.2: ready to approve, or needs a person
        if p == "/queue":
            rs = db().execute("SELECT id, sender, reasons FROM cases WHERE state='in_review' ORDER BY id").fetchall()
            body = ("<h1>Reviewer's queue</h1><p><a href='/'>All cases</a> · <a href='/referrals'>Referrals</a> · "
                    "<a href='/waiting'>Waiting for the member</a></p>") + ("".join(
                f"<div class='card'><b><a href='/queue/{r['id']}'>Case #{r['id']}</a></b> · {html.escape(r['sender'] or '')}<ul>"
                + "".join(f"<li>{html.escape(x)}</li>" for x in json.loads(r["reasons"] or "[]")) + "</ul></div>" for r in rs)
                or "<p>Nothing waits.</p>")
            return self.html(200, "Queue", body)
        if len(parts) == 2 and parts[0] == "queue" and parts[1].isdigit():
            c = get(int(parts[1]))
            if not c:
                return self.html(404, "Not found", "<p>No such case.</p>")
            c = shown(c)                                     # a recompute: counted to today, as an approval mails it
            kc = c.get("calc") or {}
            count = (f"<input type='hidden' name='count' value='{int(kc.get('payments_at_estimate') or 0)}'>"
                     if kc.get("kind") == "recompute" else "")
            act = ("<form method='post' action='/queue/{0}/decide'><input type='hidden' name='csrf' "
                   "value='{1}'>".format(c["id"], csrf(c["id"])) + draft_card(c) + count
                   + "<p>Note (required to answer by hand): <input name='note' size='50'></p>"
                   + ("<p><b>Approve is offered once each read above is corrected or confirmed</b> (R93).</p>"
                      if drafted(c) and reads_standing(c) else
                      "<button name='decision' value='approve'>Approve: enter and send</button> " if drafted(c) else
                      "<p>No statement drafted: answer by hand.</p>")
                   + "".join(f"<button name='decision' value='refer_{q}'>Refer to the {q}</button> "
                             for q in readings.REFER_ORDER)
                   + "<button name='decision' value='reject'>Reject: answer by hand</button></form>") \
                if c["state"] == "in_review" else (
                    f"<p>State: {html.escape(c['state'])}{' (failed: ' + html.escape(c['last_error'] or '') + ')' if c['failed'] else ''}</p>"
                    + tasks_card(c) + draft_card(c, closed=True))
            stm = f"<p><a href='/cases/{c['id']}/statement'>Statement as it would be sent</a></p>" if drafted(c) else ""
            k = c.get("calc") or {}
            stops = ""
            if k.get("kind") == "election":                  # docs/termination.md section 12.4
                if k.get("linked_case"):
                    stm += (f"<p>Answers the statement {html.escape(k['case_ref'])}: <a href='/queue/{k['linked_case']}'>"
                            f"termination case #{k['linked_case']}</a> · <a href='/cases/{k['linked_case']}/statement'>"
                            "the statement the member received</a></p>")
                if k.get("stops"):
                    stops = ("<div class='card'><b class='failed'>Approval is impossible</b><ul>"
                             + "".join(f"<li>{html.escape(x)}</li>" for x in k["stops"]) + "</ul></div>")
            if k.get("kind") == "recompute":                 # plan 2.4 (R30): both amounts, and the statement mailed
                if k.get("original_case"):
                    stm += (f"<p>Recomputes the statement {html.escape(k.get('case_ref') or '')}: <a href='/queue/"
                            f"{k['original_case']}'>retirement case #{k['original_case']}</a> · <a href='/cases/"
                            f"{k['original_case']}/statement'>the statement the member received</a></p>")
                if k.get("original") and k.get("monthly") is not None:
                    stm += (f"<p><b>Statement mailed {html.escape(k.get('statement_mailed') or '-')}: "
                            f"{money(k['original']['monthly'])} a month. Recomputed: {money(k['monthly'])} a month.</b> "
                            + ("Approve enters the revised amount in the old system and mails the revised statement."
                               if k.get("changed") and not k.get("entered_as") else
                               f"Entered as {html.escape(k['entered_as'])}; approve mails the revised statement."
                               if k.get("changed") else "Approve confirms the amount"
                               + (" and mails the confirmation." if readings.CONFIRM_UNCHANGED_BY_MAIL else "."))
                            + "</p>")
                if k.get("changed") and k.get("payments_through"):
                    o = k.get("offset")
                    stm += (f"<p><b>Counted to {html.escape(k['payments_through'])} (today): {k['payments_at_estimate']} "
                            f"payment(s) made at the estimate, adjustment {money(k['adjustment'])}"
                            + (f"; offset {money(o['per_payment'])} a payment, {o['payments']} payment(s), the last "
                               f"{money(o['last'])}" if o else "")
                            + ".</b> These are the figures an approval today mails; a payment on the first of a month "
                            "changes them, and an approval from an older page is refused.</p>")
                if k.get("stops"):
                    stops = ("<div class='card'><b class='failed'>Approval is impossible</b><ul>"
                             + "".join(f"<li>{html.escape(x)}</li>" for x in k["stops"]) + "</ul></div>")
            if c.get("estimate"):                            # a statement mailed with an estimate (plan 2.4, R30)
                e = c["estimate"]
                stm += (f"<p>An estimate (plan 2.4): year-end recompute <a href='/queue/{e['recompute_case']}'>case "
                        f"#{e['recompute_case']}</a>, {html.escape(e['state'])}</p>" if e.get("recompute_case") else
                        "<p>An estimate (plan 2.4): no recompute is open; "
                        + ("its years have closed, so the next scan opens it.</p>" if e.get("due") else
                           "its years have not closed yet (R31).</p>"))
            if k.get("kind") == "termination" and k.get("second_calculator"):
                stm += gate_card(c)
            body = (f"<h1>Case #{c['id']}</h1><p><a href='/queue'>Queue</a> · <a href='/'>All cases</a></p>" + stops +
                    "<div class='card'><b>Why it needs a person</b><ul>" + "".join(f"<li>{html.escape(x)}</li>" for x in (c["reasons"] or [])
                                                                                    + (other_open_lines(c) if readings.SIGN_OFF_EVERY_CASE
                                                                                       and c["state"] == "in_review" else [])) + "</ul></div>"
                    f"<div class='card'><b>Request ({c['source']}, {html.escape(c['sender'] or '')})</b>"
                    f"<p>{html.escape(received_line(c))}</p>"
                    f"<pre>{html.escape(c['model_text'] or json.dumps(c['form_fields'], ensure_ascii=False, indent=1))}</pre></div>"
                    f"<div class='card'><b>Fields read</b><pre>{html.escape(json.dumps(c['extracted'], indent=1, ensure_ascii=False))}</pre></div>"
                    f"<div class='card'><b>Record in the old system (read through its screens)</b><pre>{html.escape(json.dumps(c['member'], indent=1, ensure_ascii=False))}</pre></div>"
                    f"<div class='card'><b>Calculation</b>{stm}<pre>{html.escape(json.dumps(c['calc'], indent=1))}</pre></div>"
                    + reads_card(c) + f"<div class='card'>{act}</div>")
            return self.html(200, f"Case {c['id']}", body)
        if len(parts) == 3 and parts[0] == "cases" and parts[2] == "statement":
            c = get(int(parts[1]))
            if not c or not (drafted(c) or letter_mode(c)) or not c["member"]:
                return self.html(404, "Not found", "<p>No statement.</p>")
            return self.out(200, statement(c), "text/html")
        if len(parts) == 3 and parts[0] == "cases" and parts[2] == "mail":
            return self.out(200, self.mail(get(int(parts[1]))))
        if len(parts) == 2 and parts[0] == "cases":
            c = get(int(parts[1]))
            return self.out(200 if c else 404, c or {"error": "not found"})
        self.out(404, {"error": "not found"})

    def do_POST(self):
        p = urlparse(self.path).path.rstrip("/")
        parts = p.strip("/").split("/")
        b = self.body()
        if p == "/intake":
            return self.intake(b)
        if p == "/errors":
            return self.error(b)
        if p == "/runs/current":
            con = db()
            con.execute("INSERT OR REPLACE INTO settings VALUES ('run', ?)", (b.get("run_id") or "",))
            con.commit()
            return self.out(200, {"run_id": current_run()})
        if p == "/reconcile/mailbox":
            ok, rep = reconcile_mailbox()
            return self.out(200 if ok else 409, {"ok": ok, **rep})
        if p == "/reconcile/stalled":
            ok, rep = reconcile_stalled(STALL_MINUTES if b.get("minutes") is None else int(b["minutes"]))
            return self.out(200 if ok else 409, {"ok": ok, **rep})
        if p == "/reconcile/queue":
            ok, rep = reconcile_queue()
            return self.out(200 if ok else 409, {"ok": ok, **rep})
        if p == "/recompute/scan":
            return self.out(200, recompute_scan())
        if p == "/reconcile/recompute":
            ok, rep = reconcile_recompute()
            return self.out(200 if ok else 409, {"ok": ok, **rep})
        if p == "/reconcile/straight-through":
            ok, rep = reconcile_straight_through()
            return self.out(200 if ok else 409, {"ok": ok, **rep})
        if p == "/reconcile/status":
            ok, rep = reconcile_status()
            return self.out(200 if ok else 409, {"ok": ok, **rep})
        if p == "/clock":
            if not CLOCK_SETTABLE:
                return self.out(403, {"error": "the desk's clock is set only when DESK_CLOCK_SETTABLE=1 (a test run)"})
            day = b.get("today")
            if day is not None and not calc.d(day):
                return self.out(400, {"error": "today must be YYYY-MM-DD, or null to follow the real clock"})
            con = db()
            con.execute("INSERT OR REPLACE INTO settings VALUES ('today', ?)", (day or "",))
            event(con, 0, "clock_set", {"today": day})
            con.commit()
            return self.out(200, {"today": today().isoformat(), "set": bool(day)})
        if len(parts) == 3 and parts[0] == "queue" and parts[2] == "decide":
            return self.decide(int(parts[1]), b)
        if len(parts) == 3 and parts[0] == "queue" and parts[2] == "read" and parts[1].isdigit():
            return self.settle(int(parts[1]), b)
        if len(parts) != 3 or parts[0] != "cases" or not parts[1].isdigit():
            return self.out(404, {"error": "not found"})
        cid, step = int(parts[1]), parts[2]
        if step == "redrive":
            c = get(cid)
            return self.redrive(c, force=bool(b.get("resend"))) if c else self.out(404, {"error": "no such case"})
        if step == "close":
            return self.close(cid, b)
        if step == "enter-check":
            return self.enter_check(cid)
        early = None
        if step in ("mailing", "release"):
            # a case whose register changed before its mailing is judged again (R90: every case that mails):
            # outside the lock, as "assess"
            pre = get(cid)
            if pre and pre["state"] in expected(pre, step) and not pre["failed"] and \
                    register_read_at_mailing(pre) and register_changed(pre, b.get("register")):
                early = (staleness(pre), judged_again(pre, b.get("register")))
        if step == "assess":
            # The rule check runs the separate calculator in a process of its own (up to its timeout): outside the
            # lock, so a slow one holds up no other request. It is kept only if nothing it read has changed since:
            # the case itself, and the member's other cases (R82: a case registered meanwhile must be seen).
            pre = get(cid)
            if pre and pre["state"] in expected(pre, step) and not pre["failed"]:
                key = staleness(pre)
                early = (key, assess_case(pre))
        draft = None
        if step == "queue":
            # The reviewer's draft (drafts.py) may call the model: made outside the lock, kept once (store_draft).
            pre = get(cid)
            if pre and pre["state"] == "assessed" and not pre["failed"] and drafts_for(pre):
                d = pre.get("draft")
                same = d and d["status"] == "proposed" and d["inputs_hash"] == drafts.hash_of(drafts.inputs_of(pre))
                if not same:
                    try:
                        draft = make_draft(pre)
                    except Exception as ex:               # a draft that cannot be made: a person decides
                        draft = {"version": drafts.VERSION, "inputs_hash": drafts.hash_of(drafts.inputs_of(pre)),
                                 "resolution": {"kind": "person", "why": [f"the draft could not be made: "
                                                                          f"{ex.__class__.__name__}: {ex}"]}}
        with LOCK:
            c = get(cid)
            if not c:
                return self.out(404, {"error": "no such case"})
            if step == "start":
                return self.start(c, str(b.get("execution_id")))
            if step not in EXPECT:
                return self.out(404, {"error": "unknown step"})
            if c["state"] not in expected(c, step) or c["failed"]:
                con = db()
                event(con, cid, "step_refused", {"step": step, "state": c["state"], "failed": c["failed"]})
                con.commit()
                return self.out(409, {"error": "state", "step": step, "expected": sorted(expected(c, step)),
                                      "found": c["state"], "failed": bool(c["failed"])})
            if step == "read":
                if b.get("fields"):     # the model sometimes writes "null" as a string; a string is not a fact
                    b["fields"] = {k: (None if isinstance(v, str) and v.strip().lower() in ("", "null", "none", "n/a") else v)
                                   for k, v in b["fields"].items()}
                fields = (form_to_fields(c["form_fields"]) if c["source"] == "form" else
                          recompute_fields(c) if c["source"] == "recompute" else b.get("fields"))
                if c["source"] == "form" and b.get("fields"):        # the model read the comment box only
                    fields["member_questions"] = b["fields"].get("member_questions")
                    fields["notes"] = b["fields"].get("notes")
                con = update(cid, extracted=fields, state="read")
                event(con, cid, "read", {"by": "model" if b.get("fields") else "form"})
            elif step == "member":
                status = int(b.get("status") or 0)
                if status not in (200, 404):
                    # The robot could not read the screens (old system down, login refused, busy): that is an
                    # outage, not an answer. Refuse, so n8n retries and then takes the error path.
                    con = db()
                    event(con, cid, "lookup_unavailable", {"status": status, "body": b.get("body")})
                    con.commit()
                    return self.out(503, {"error": "old system unavailable", "robot_status": status})
                member = b.get("body") if status == 200 else None
                con = update(cid, member=member, state="looked_up")
                event(con, cid, "looked_up", {"status": status})
            elif step == "assess":
                if early and early[0] == staleness(c):
                    route, reasons, k = early[1]
                else:                                 # the case moved while it was checked: check it again
                    route, reasons, k = assess_case(c)
                # a recompute may wait for its final figure, be confirmed with nothing to send (R32), or be an alert
                # whose figure has arrived; every other route is assessed, as before
                state = {"wait": "awaiting_final", "confirmed": "confirmed", "dropped": "closed"}.get(route, "assessed")
                waiting, other = waiting_case_for(c) if state == "assessed" else (None, None)
                if waiting:
                    # the member's reply to a letter (version 2.7): a case of its own, linked back to the case that
                    # waits for it, and read by a person with it
                    route, reasons = "review", list(reasons) + [
                        f"replies to the letter of case #{waiting} (waiting for the member): a person reads both"]
                if other:
                    route, reasons = "review", list(reasons) + [
                        f"quotes the letter reference of case #{other}, but is not from that case's member (by number or "
                        "address): a person reads it"]
                con = update(cid, route=route, reasons=reasons, calc=k, state=state,
                             **({"lease_exec": None} if state != "assessed" else {}))
                event(con, cid, "assessed", route)
                if waiting:
                    # the first reply keeps the slot; a later case of the member is in the events only
                    con.execute("UPDATE tasks SET linked_case=? WHERE case_id=? AND kind='await_member' AND state='open' "
                                "AND linked_case IS NULL", (cid, waiting))
                    event(con, waiting, "reply_linked", {"case": cid})
                    event(con, cid, "replies_to", {"case": waiting})
            elif step == "queue":
                if c["route"] != "review":
                    return self.out(409, {"error": "state", "detail": "a clean case is not queued"})
                con = update(cid, resume_url=b["resume_url"], state="in_review", last_error=None, lease_exec=None)
                if draft and drafts_for(c) and draft["inputs_hash"] == drafts.hash_of(drafts.inputs_of(c)):
                    store_draft(con, cid, draft)
                event(con, cid, "queued")
            elif step == "entered":
                # the refusals of the check before the entry (`entry_refusal`, step "enter-check"), here again as a
                # backstop: this step records what the robot already wrote, so a refusal here comes after the write.
                # In the workflow the check runs first and the robot is not called for a case it refuses.
                why = entry_refusal(c)
                if why:                    # the keys main answered with: "reads" (R93), else "state"
                    return self.out(409, {"error": "reads" if why[0] == "reads" else "state", "detail": why[1]})
                con = update(cid, legacy_no=b.get("legacy_no"), state="entered")
                event(con, cid, "entered", b)
            elif step == "status":
                # R92: what the robot set and read back from the old system's screens; kept whatever it says, so a person
                # sees it, and refused (the case fails, nothing is mailed) unless it is the change due
                d = member_status.due(c, letter_mode(c))
                if not d:
                    return self.out(409, {"error": "state", "detail": "no status change is due on this case"})
                read = {"row": b.get("row"), "read_back": b.get("read_back"), "created": b.get("created"), "at": now()}
                con = update(cid, status_read=read)
                ok = member_status.confirmed(read, d)
                event(con, cid, "status_set" if ok else "status_mismatch", {"due": d, "read": read})
                if not ok:
                    con.commit()
                    return self.out(409, {"error": "status", "due": d, "read": read,
                                          "detail": "the status read back from the old system is not the one due (R92)"})
            elif step == "cancelled":
                # R92: the robot cancelled the change on the case's file (screen 06) and read the status back; the
                # reviewer's decision takes effect only when no change stands on the file
                hist = b.get("history")
                standing = standing_on_file(hist, c["legacy_no"])
                ok = isinstance(hist, list) and bool(hist) and not standing and not b.get("standing")
                rec = {"cancelled": b.get("cancelled"), "was_set": b.get("was_set"), "read_back": b.get("read_back"),
                       "standing": standing, "ok": ok, "at": now()}
                if not ok:
                    con = update(cid, status_cancel=rec)
                    event(con, cid, "status_cancel_refused", rec)
                    con.commit()
                    return self.out(409, {"error": "status", "detail": "a status change still stands on the case's "
                                          "file: the decision does not take effect (R92)", "standing": standing})
                then = (c.get("decision") or {}).get("then") or "closed"
                con = update(cid, status_cancel=rec, state=then,
                             **({"lease_exec": None} if then != "letter" else {}))
                event(con, cid, "status_cancelled", rec)
            elif step in ("mailing", "release"):
                kw = {}
                if (c.get("decision") or {}).get("decision") == "approve" and reads_standing(c):
                    # R93: nothing is mailed, and no status set ("release" runs before the robot's status), on a read
                    # the member did not write and no person settled: back to the reviewer as a send-back at mailing,
                    # its entry kept; the error path queues it, not a failure
                    why = "approved while a read not written in the request stands unsettled (R93): nothing is " \
                        "mailed; the reviewer corrects or confirms it"
                    reasons = list(c.get("reasons") or [])
                    reasons += [r for r in read_lines_standing(c) if r not in reasons]
                    k = dict(c.get("calc") or {}, entered_as=c.get("legacy_no") or (c.get("calc") or {}).get(
                        "entered_as"), sent_back_by=c.get("execution_id"))
                    con = update(cid, state="assessed", route="review", calc=k, lease_exec=None,
                                 reasons=reasons + status_written_reason(c))
                    event(con, cid, "reads_standing_at_mailing", {"reason": why, "reads": reads_standing(c)})
                    con.commit()
                    return self.out(409, {"error": "reads", "detail": why})
                if not c.get("decision") and not letter_mode(c) and not straight_through_holds(c):
                    # nothing goes out with no reviewer without what straight_through_holds requires (R90: the register
                    # read in full and empty on every kind; SIGN_OFF_EVERY_CASE: nothing at all), whatever route was
                    # recorded: nothing is mailed, and the case goes to the reviewer judged again on the register as
                    # read now (as a changed register sends it), its entry kept; the error path queues it, not a failure
                    why = ("not confirmed to go out with no reviewer at mailing (SIGN_OFF_EVERY_CASE: the plan keeps a "
                           "final sign-off): the statement waits for the reviewer") if readings.SIGN_OFF_EVERY_CASE \
                        else "not confirmed to go out with no reviewer at mailing (R90: the old system's register " \
                        "(F11) read in full and empty): the statement waits for the reviewer"
                    member, route, reasons, k = judged_again(c, b.get("register"))
                    k = dict(k, entered_as=c.get("legacy_no") or (c.get("calc") or {}).get("entered_as"),
                             sent_back_by=c.get("execution_id"))
                    con = update(cid, state="assessed", route=route, calc=k, member=member, lease_exec=None,
                                 reasons=reasons + [why] + status_written_reason(c))
                    event(con, cid, "unconfirmed_at_mailing", {"reason": why})
                    con.commit()
                    return self.out(409, {"error": "state", "detail": why})
                if register_read_at_mailing(c):
                    why = register_changed(c, b.get("register"))
                    if why:
                        # nothing is mailed: back to the reviewer, judged again on the register as read now (new
                        # reasons, gate, draft and read-back); the entry already made stands (entered_as), and the
                        # error path hands the case to the reviewer's queue
                        member, route, reasons, k = early[1] if early and early[0] == staleness(c) else \
                            judged_again(c, b.get("register"))
                        k = dict(k, entered_as=c.get("legacy_no") or (c.get("calc") or {}).get("entered_as"),
                                 sent_back_by=c.get("execution_id"))
                        con = update(cid, state="assessed", route=route, calc=k, member=member, lease_exec=None,
                                     reasons=reasons + [why] + status_written_reason(c))
                        event(con, cid, "register_changed_before_mailing", {"reason": why})
                        con.commit()
                        return self.out(409, {"error": "register", "detail": why})
                if (c.get("calc") or {}).get("kind") == "recompute":       # R33: counted to the mailing day
                    k = recompute.recount(c["calc"], today())
                    approved = (c.get("decision") or {}).get("decision") == "approve"
                    if approved and k["changed"] and k["monthly_difference"] \
                            and k["payments_at_estimate"] != c["calc"]["payments_at_estimate"]:
                        # a payment was made since the reviewer approved: the approved adjustment is no longer what
                        # would be mailed. Back to the reviewer with the new count; the entry already made stands.
                        k["entered_as"] = c.get("legacy_no") or k.get("entered_as")
                        con = update(cid, state="assessed", route="review", calc=k, lease_exec=None,
                                     reasons=(c.get("reasons") or []) + [
                                         f"counted again on {k['payments_through']}: {k['payments_at_estimate']} payments "
                                         f"made at the estimate since approval counted {c['calc']['payments_at_estimate']}; "
                                         "the revised statement waits for a new approval (R33)"]
                                     + status_written_reason(c))
                        event(con, cid, "recount_changed_since_approval",
                              {"approved": c["calc"]["payments_at_estimate"], "now": k["payments_at_estimate"]})
                        con.commit()
                        return self.out(409, {"error": "recount", "detail": "a payment was made since the approval: "
                                              "the case goes back to the reviewer"})
                    if k != c["calc"]:
                        kw["calc"] = k
                if step == "release":
                    # every check that could send the case back has passed: the status may now be set (R92)
                    con = db()
                    event(con, cid, "released", {"status_due": c.get("status_due")})
                    con.commit()
                    return self.out(200, get(cid))
                d = member_status.due(c, letter_mode(c))
                if d and not member_status.confirmed(c.get("status_read"), d):
                    # R92: nothing is mailed until the old system shows the status due, read back
                    con = db()
                    event(con, cid, "status_not_confirmed", {"due": d, "read": c.get("status_read")})
                    con.commit()
                    return self.out(409, {"error": "status", "due": d, "read": c.get("status_read"),
                                          "detail": "the member's status in the old system is not confirmed (R92): "
                                                    "nothing is mailed"})
                con = update(cid, state="mailing", **kw)
                event(con, cid, "mailing", {"recounted": {f: kw["calc"][f] for f in (
                    "payments_at_estimate", "payments_through", "adjustment")}} if kw else "")
                con.commit()
                return self.out(200, self.mail(get(cid)))
            elif step == "sent":
                if letter_mode(c):
                    # the reviewer's letter is out: an ask or a confirmation waits for the member's reply; a decline
                    # closes the case, the letter being its answer
                    res = c["decision"].get("resolution")
                    state = "closed" if res == "decline" else "waiting_member"
                    con = update(cid, state=state, lease_exec=None)
                    if state == "waiting_member":
                        open_task(con, cid, "await_member", "member", {"letter": drafts.letter_ref(c)})
                    event(con, cid, "letter_sent", dict(b, resolution=res))
                else:
                    con = update(cid, state="sent", lease_exec=None)
                    event(con, cid, "sent", b)
            con.commit()
        return self.out(200, get(cid))

    def mail(self, c):
        fr = c["member"].get("lang") == "fr"
        return {"case_id": c["id"], "to": c["member"]["email"], "filename": filename(c),
                "statement_url": f"{SELF}/cases/{c['id']}/statement",
                "subject": subject(c, fr),
                "text": mail_text(c, fr)}

    def start(self, c, ex):
        """A pass may start only when the case has a step to take and no other pass holds it."""
        con = db()
        if c["next_step"] in ("wait", "done", "hold"):
            event(con, c["id"], "pass_not_needed", {"execution": ex, "next_step": c["next_step"]})
            con.commit()
            return self.out(200, c)
        if c["failed"] or (lease_live(c) and c["lease_exec"] != ex):
            event(con, c["id"], "pass_refused", {"execution": ex, "holder": c["lease_exec"], "failed": c["failed"]})
            con.commit()
            return self.out(200, {**c, "next_step": "busy"})
        con = update(c["id"], execution_id=ex, lease_exec=ex, lease_until=time.time() + LEASE_SECONDS)
        event(con, c["id"], "pass_started", {"execution": ex, "from": c["next_step"]})
        con.commit()
        return self.out(200, get(c["id"]))

    def intake(self, b):
        source = b.get("source") or "email"
        sender = address(b.get("sender"))
        rid = (b.get("message_id") or "").strip() or fingerprint(source, sender, b.get("subject"),
                                                                  b.get("text") or json.dumps(b.get("form_fields"), sort_keys=True))
        uid = b.get("mailbox_uid")
        validity, mailbox_time, mailbox_note = mailbox_facts(uid) if uid is not None else (None, None, None)
        with LOCK:
            con = db()
            r = con.execute("SELECT * FROM cases WHERE request_id=?", (rid,)).fetchone()
            if r:
                c = dict(r)
                cid = c["id"]
                if uid is not None:
                    con.execute("INSERT OR IGNORE INTO messages VALUES (?,?,?,?,?)", (int(uid), cid, rid, now(), validity))
                # A duplicate resumes a case only when it has failed (and is not mid-mailing), or when it is still at
                # intake and nothing has touched it for a full lease. Anything else is in hand: stop.
                age = time.time() - datetime.strptime(c["updated"], "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=timezone.utc).timestamp()
                resume = (c["failed"] and c["state"] != "mailing") or \
                         (c["state"] == "received" and not lease_live(c) and age > LEASE_SECONDS)
                if resume:
                    con.execute("UPDATE cases SET failed=0, last_error=NULL, updated=? WHERE id=?", (now(), cid))
                event(con, cid, "duplicate_received", {"resumed": bool(resume), "uid": uid})
                con.commit()
                return self.out(200, {"case_id": cid, "action": "process" if resume else "stop", "duplicate": True})
            day, at, basis, note = arrival(source, mailbox_time, mailbox_note, b.get("submitted_at"))
            cur = con.execute(
                "INSERT INTO cases (request_id, ref, run_id, source, sender, subject, text, form_fields, received,"
                " received_at, received_from, received_note, state, created, updated)"
                " VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
                (rid, reference(rid), current_run(), source, sender, b.get("subject"), b.get("text"),
                 json.dumps(b.get("form_fields"), ensure_ascii=False) if b.get("form_fields") else None,
                 day.isoformat(), at, basis, note, "received", now(), now()))
            cid = cur.lastrowid
            if uid is not None:
                con.execute("INSERT OR IGNORE INTO messages VALUES (?,?,?,?,?)", (int(uid), cid, rid, now(), validity))
            event(con, cid, "received", {"source": source, "dated_by": basis, "at": at, "note": note})
            con.commit()
        return self.out(201, {"case_id": cid, "action": "process", "duplicate": False})

    def error(self, b):
        ex = str(b.get("execution_id") or "")
        resume = None
        with LOCK:
            con = db()
            r = con.execute("SELECT id FROM cases WHERE (execution_id=? OR lease_exec=?) AND ? != ''", (ex, ex, ex)).fetchone()
            msg = f"{b.get('node')}: {b.get('message')}"
            c = get(r["id"]) if r else None
            if c and c["state"] == "assessed" and c["route"] == "review" and ex and \
                    (c.get("calc") or {}).get("sent_back_by") == ex:
                # the desk itself stopped this mailing (a case's register changed before mailing, or a case not
                # confirmed to go out with no reviewer, R90): not a
                # failure; a new pass takes the case to the reviewer's queue
                k = dict(c["calc"])
                k.pop("sent_back_by")
                con = update(c["id"], calc=k, lease_exec=None, last_error=None)
                event(con, c["id"], "back_to_reviewer", b)
                con.commit()
                resume = c["id"]
            else:
                if r:
                    con.execute("UPDATE cases SET failed=1, last_error=?, lease_exec=NULL, updated=? WHERE id=?",
                                (msg, now(), r["id"]))
                event(con, r["id"] if r else 0, "failed", b)
                con.commit()
        if resume is None:
            return self.out(200, {"case_id": r["id"] if r else None, "marked_failed": bool(r)})
        try:
            hook(resume)                         # outside the lock: the new pass calls the desk back
        except Exception as e:                   # n8n not reached: marked failed, and a person re-drives it
            with LOCK:
                con = update(resume, failed=1, last_error=f"{msg}; the pass to the reviewer could not start ({e})")
                con.commit()
            return self.out(200, {"case_id": resume, "marked_failed": True})
        return self.out(200, {"case_id": resume, "marked_failed": False, "resumed": True})

    def redrive(self, c, force=False):
        with LOCK:
            c = get(c["id"])
            if c["state"] in DONE:
                return self.reply(409, c, f"case {c['id']} is {c['state']}")
            if c["state"] == "in_review" and not c["failed"]:
                return self.reply(409, c, "waiting for the reviewer; nothing to re-drive")
            if not c["failed"] and (c["state"] != "received" or lease_live(c)):
                return self.reply(409, c, "a pass is in hand; only a failed or stalled case is re-driven")
            if c["state"] == "mailing" and not force:
                return self.reply(409, c, "the statement may already have been sent; check the mail and re-drive with resend")
            state = {"in_review": "assessed",
                     "mailing": "letter" if letter_mode(c) else "entered"}.get(c["state"], c["state"])
            con = update(c["id"], failed=0, last_error=None, lease_exec=None, state=state)
            event(con, c["id"], "redriven", {"from": c["state"], "resend": force})
            con.commit()
        hook(c["id"])
        return self.reply(202, c, f"re-driven from '{c['state']}'")

    def reply(self, status, c, text):
        if "json" in (self.headers.get("Accept") or "") or "json" in (self.headers.get("Content-Type") or ""):
            return self.out(status, {"case_id": c["id"], "status": status, "detail": text})
        return self.html(status, "Re-drive", f"<p>Case #{c['id']}: {html.escape(text)}. <a href='/'>All cases</a></p>")

    def decide(self, cid, b):
        """The reviewer's act (version 2.7): accept the draft (its letter or answer as edited), discard it, approve,
        refer, or answer by hand (a note required: no case closes silently). Nothing is sent before this."""
        with LOCK:                                         # one decision per case, even on a double submit
            c = get(cid)
            if not c or c["state"] != "in_review":
                return self.html(409, "Not waiting", f"<p>Case #{cid} is not waiting for a decision.</p>")
            choice, note = b.get("decision"), (b.get("note") or "").strip()
            d = c.get("draft")
            live = bool(d) and d["status"] == "proposed"
            if choice == "discard":
                if not live:
                    return self.html(409, "No draft", f"<p>Case #{cid} has no draft to discard.</p>")
                con = db()
                act_on_draft(con, d, "discarded", {"decision": "discard", "note": note})
                con.commit()
                return self.html(200, "Draft discarded", f"<p>Case #{cid}: draft discarded; the case still waits for "
                                 f"your decision. <a href='/queue/{cid}'>Back to the case</a></p>")
            decision = {"decision": choice, "note": note, "at": now()}
            action, question_task = {"decision": choice, "note": note}, None
            if choice == "accept":
                if not live:
                    return self.html(409, "No draft", f"<p>Case #{cid} has no draft to accept.</p>")
                if b.get("draft_hash") != d["hash"]:
                    return self.html(409, "Draft changed", f"<p>Case #{cid}: the draft is not the one the page showed. "
                                     f"<a href='/queue/{cid}'>Reload it</a> and decide again.</p>")
                res, body = d["body"]["resolution"], d["body"]
                if res["kind"] == "person":
                    return self.html(409, "No draft", "<p>A person decides this case: there is no draft to accept.</p>")
                action["resolution"] = res["kind"]
                lt, ans = body.get("letter"), body.get("answer")
                if res.get("letter"):
                    text = edited(b.get("letter"), lt["text"])
                    checks = drafts.letter_checks(text, c, lt["cited"])
                    action.update(letter_checks=checks, letter_diff=diff(lt["text"], text))
                    if not all(x["ok"] for x in checks):
                        return self.refused_edit(cid, d, action, checks)
                    decision.update(decision="letter", resolution=res["kind"], letter={"subject": lt["subject"],
                                                                                         "text": text})
                    state = "letter"
                elif res["kind"] == "refer":
                    decision.update(decision="refer", queue=res["queue"])
                    state = "referred"
                else:                                      # approve: the drafted statement, and a checked answer
                    if not drafted(c):
                        return self.html(409, "Cannot approve", "<p>The desk drafted no statement for this case.</p>")
                    if ans and ans.get("ok"):
                        text = edited(b.get("answer"), ans["text"])
                        checks = [x for x in drafts.letter_checks(text, c, ans["cited"], answer=True)]
                        action.update(answer_checks=checks, answer_diff=diff(ans["text"], text))
                        if not all(x["ok"] for x in checks):
                            return self.refused_edit(cid, d, action, checks)
                        decision["answer"] = text
                    decision["decision"] = "approve"
                    state = "approved"
                decision.update(via="draft", draft=d["id"])
            elif choice in tuple(f"refer_{q}" for q in readings.REFER_ORDER):
                decision.update(decision="refer", queue=choice[len("refer_"):])
                state = "referred"
            elif choice == "approve":
                if not drafted(c):
                    return self.html(409, "Cannot approve", "<p>The desk drafted no statement for this case; it can only "
                                     "be answered by hand.</p>")
                state = "approved"
            elif choice == "reject":
                if not note:
                    return self.html(409, "A note is needed", f"<p>Case #{cid}: say in the note how it is answered by "
                                     f"hand; no case is closed silently. <a href='/queue/{cid}'>Back</a></p>")
                state = "closed"
            else:
                return self.html(400, "Unknown decision", "<p>Unknown decision.</p>")
            # The member's question is never dropped (an accepted letter or referral once closed it unanswered): on
            # every decision but an answer by
            # hand (whose required note is the answer), a question with no checked answer in what is mailed opens a
            # task for a person, on every resolution: approve, ask, confirm, decline or refer.
            if choice != "reject" and "question" in drafts.faults(c)[0] and not answered(c, decision):
                question_task = drafts.question_sentences(drafts.member_text(c)) or ["(see the request)"]
            approved = state == "approved"
            standing = reads_standing(c) if approved else []
            if standing:
                # R93: a statement computed on a read the member did not write is never approved: the reviewer corrects
                # or confirms each read first, and the case is judged again on it
                return self.html(409, "Correct or confirm first", f"<p>Case #{cid}: approval is refused while a read is "
                                 "not written in the request: " + "; ".join(html.escape(calc.read_line(f, v))
                                                                             for f, v in standing)
                                 + f". Correct it or confirm it as read on <a href='/queue/{cid}'>the case's page</a>; the "
                                 "case is then judged again and approval offered.</p>")
            if approved and (c.get("calc") or {}).get("kind") == "recompute" and c["calc"].get("changed") \
                    and c["calc"].get("monthly_difference"):        # (a change in the annual alone adjusts nothing)
                # R33: what is approved is what is mailed. The page showed the payments counted to the day it was
                # opened; a payment made since (the first of a month passed) changes the adjustment.
                now_n = recompute.recount(c["calc"], today())["payments_at_estimate"]
                if str(b.get("count")) != str(now_n):
                    return self.html(409, "Figures changed", f"<p>Case #{cid}: the payments made at the estimate now "
                                     f"count {now_n}, not what the page showed ({html.escape(str(b.get('count')))}). "
                                     f"<a href='/queue/{cid}'>Reload it</a> and decide again.</p>")
            if approved and (c.get("calc") or {}).get("kind") == "election":
                # The statement named may have changed while this answer waited (another election approved on it):
                # the stops are checked again now, and approval stays impossible if one fires.
                _, _, now_k = assess_case(c)
                if not election.drafted(now_k or {}):
                    return self.html(409, "Cannot approve", "<p>Approval is impossible now:</p><ul>" + "".join(
                        f"<li>{html.escape(x)}</li>" for x in (now_k or {}).get("stops") or ["no choice"]) + "</ul>")
            # Record the decision first, so the resumed run reads it; if the resume fails, the case is marked
            # failed and can be re-driven from the decision (approved -> enter), never left silent. An unchanged
            # recompute approved where R32 only records it has nothing left to do: confirmed.
            k = c.get("calc") or {}
            if approved and k.get("kind") == "recompute" and k.get("no_entry") and not readings.CONFIRM_UNCHANGED_BY_MAIL:
                state = "confirmed"
            kw = {}
            if approved and k.get("kind") == "recompute":       # R33: the payments counted to the approval day
                kw["calc"] = recompute.recount(k, today())
            target = state
            if state not in ("approved", "confirmed") and cancel_due(c):
                # R92: the old system's status was (or may have been) set on this case's file by an earlier pass;
                # any decision but approval cancels it through screen 06 before it takes effect
                decision["then"], state = target, "cancelling"
            con = update(cid, decision=decision, state=state, **kw)
            if target == "referred":
                open_task(con, cid, "refer", decision["queue"])
            if question_task:
                open_task(con, cid, "question", "person", {"sentences": question_task})
            if live:
                status = ("edited" if action.get("letter_diff") or action.get("answer_diff") else "accepted") \
                    if choice == "accept" else "superseded"
                act_on_draft(con, d, status, action)
            event(con, cid, "decided", decision)
            con.commit()
            try:
                path = c["resume_url"].split("/", 3)[3]
                urllib.request.urlopen(urllib.request.Request(f"{N8N}/{path}", data=json.dumps(decision).encode(),
                                                              headers={"Content-Type": "application/json"}), timeout=30).read()
            except Exception as ex:
                con = update(cid, failed=1 if state in ("approved", "letter", "cancelling") else 0,
                             last_error=f"resume failed: {ex}")
                event(con, cid, "resume_failed", str(ex))
                con.commit()
                return self.html(502, "Resume failed", f"<p>Case #{cid}: decision recorded, but n8n did not resume it "
                                 f"({html.escape(str(ex))}). It is marked failed; re-drive it from the desk.</p>")
        return self.html(200, "Decided", f"<p>Case #{cid}: {html.escape(decision['decision'])}. <a href='/queue'>Queue</a></p>")

    def enter_check(self, cid):
        """The check n8n runs just before the robot enters a case in the old system ("Check before the entry"): the
        case (the robot's input) when the desk would accept its entry. Otherwise the robot is not called: a case out of
        order is refused (409, and the error path marks it failed); a case that may not be entered now ("sign_off",
        "gate", "reads", see `entry_refusal`) goes back to the reviewer, as a send-back at mailing does: state assessed,
        route review, its reason added (the sign-off line itself, so its draft is an approval to give), and
        `sent_back_by` set, so the error path starts the pass that queues it instead of marking a failure."""
        with LOCK:
            c = get(cid)
            if not c:
                return self.out(404, {"error": "no such case"})
            why = entry_refusal(c)
            if not why:
                return self.out(200, c)
            if why[0] == "state":
                return self.out(409, {"error": "state", "detail": why[1]})
            add = {"sign_off": [drafts.SIGN_OFF_LINE], "reads": read_lines_standing(c)}.get(why[0], [GATE_LINE])
            reasons = list(c.get("reasons") or [])
            reasons += [r for r in add if r not in reasons]
            k = dict(c.get("calc") or {}, sent_back_by=c.get("execution_id"))
            con = update(cid, state="assessed", route="review", calc=k, lease_exec=None, reasons=reasons)
            event(con, cid, "refused_before_entry", {"kind": why[0], "reason": why[1]})
            con.commit()
        return self.out(409, {"error": why[0], "detail": why[1] + ": back to the reviewer, nothing entered"})

    def actor(self):
        """Who acts through this port: the internal API has no sign-in (the reviewer's port overrides it)."""
        return "the desk's internal API"

    def settle(self, cid, b):
        """R93: the reviewer corrects a read (types the value the member wrote) or confirms it as read. The act is kept
        on the case with who and when; the case is judged again on it (outside the lock, as the rule check: kept only
        if nothing it read has changed since) and its draft made again, so approval is offered only on the reads as
        settled. Nothing is sent: the case stays in the reviewer's queue."""
        field, act, page_read = b.get("field"), b.get("act"), b.get("read")
        pre = get(cid)
        if not pre or pre["state"] != "in_review":
            return self.html(409, "Not waiting", f"<p>Case #{cid} is not waiting for a decision.</p>")
        standing = dict(reads_standing(pre))
        if field not in standing:
            return self.html(409, "Nothing to settle", f"<p>Case #{cid}: no read of that field waits to be corrected "
                             f"or confirmed. <a href='/queue/{cid}'>Back to the case</a></p>")
        read = standing[field]
        if page_read is not None and page_read != str(read):
            return self.html(409, "Read changed", f"<p>Case #{cid}: the read is not the one the page showed. "
                             f"<a href='/queue/{cid}'>Reload it</a>.</p>")
        value, why = settle_value(pre, field, act, b.get("value"), read)
        if why:
            return self.html(409, "Refused", f"<p>Case #{cid}: {html.escape(why)}. <a href='/queue/{cid}'>Back to the "
                             "case</a></p>")
        rec = {"field": field, "act": act, "read": read, "value": value, "by": self.actor(), "at": now()}
        acts = (pre.get("read_acts") or []) + [rec]
        x, reasons, k = rejudged(pre, acts)
        filed = (pre.get("calc") or {}).get("entered_as") or pre.get("legacy_no")
        line = entered_on_misread(filed, field, read, pre.get("calc"), k) if filed and act == "correct" else None
        if line and line not in reasons:
            reasons = reasons + [line]
        new = dict(pre, extracted=x, reasons=reasons, calc=k, route="review", read_acts=acts)
        draft = make_draft(new) if drafts_for(new) else None
        with LOCK:
            c = get(cid)
            if not c or c["state"] != "in_review" or staleness(c) != staleness(pre):
                return self.html(409, "Case changed", f"<p>Case #{cid} changed while it was judged again. "
                                 f"<a href='/queue/{cid}'>Reload it</a> and act again.</p>")
            con = update(cid, extracted=x, reasons=reasons, calc=k, route="review", read_acts=acts)
            d = c.get("draft")
            if d and d["status"] == "proposed":
                act_on_draft(con, d, "superseded", {"decision": "read_" + act, "field": field})
            if draft:
                store_draft(con, cid, draft)
            event(con, cid, "read_corrected" if act == "correct" else "read_confirmed", rec)
            con.commit()
        return self.html(200, "Read settled", f"<p>Case #{cid}: {html.escape(READ_LABELS[field])} "
                         f"{'corrected to' if act == 'correct' else 'confirmed as read:'} {html.escape(str(value))}; "
                         f"the case was judged again. <a href='/queue/{cid}'>Back to the case</a></p>")

    def refused_edit(self, cid, d, action, checks):
        """An accepted letter or answer that fails a check is not sent: the reviewer's edit is recorded, refused."""
        con = db()
        event(con, cid, "edit_refused", {"draft": d["id"], "checks": checks, "action": action})
        con.commit()
        return self.html(409, "Refused", "<p>The text fails a check and is not sent:</p>" + checks_list(
            [x for x in checks if not x["ok"]]) + f"<p><a href='/queue/{cid}'>Back to the case</a></p>")

    def close(self, cid, b):
        """A person closes a task (a referral done, the member's reply dealt with, a question answered), with a note.
        A referred or waiting case whose last open task closes is closed with it."""
        note = (b.get("note") or "").strip()
        with LOCK:
            c = get(cid)
            t = next((t for t in (c or {}).get("tasks") or [] if str(t["id"]) == str(b.get("task"))), None)
            if not c or not t or t["state"] != "open":
                return self.html(409, "Nothing to close", f"<p>Case #{cid}: no such open task.</p>")
            if not note:
                return self.html(409, "A note is needed", f"<p>Case #{cid}: say in the note how it was dealt with. "
                                 f"<a href='/queue/{cid}'>Back</a></p>")
            con = db()
            con.execute("UPDATE tasks SET state='closed', closed=?, note=? WHERE id=?", (now(), note, t["id"]))
            event(con, cid, "task_closed", {"task": t["id"], "kind": t["kind"], "note": note})
            con.commit()
            left = [x for x in get(cid)["tasks"] if x["state"] == "open"]
            if c["state"] in ("referred", "waiting_member") and not left:
                con = update(cid, state="closed")
                event(con, cid, "closed_by_person", {"note": note})
                con.commit()
        return self.html(200, "Closed", f"<p>Case #{cid}: task closed. <a href='/queue/{cid}'>Back to the case</a></p>")


class UI(H):
    """The reviewer's screens, the only part of the desk published outside the internal network. Behind a
    sign-in; read-only pages, plus the reviewer's acts (decide, close a task, re-drive, settle a read), each with a
    per-case token."""
    GETS = (re.compile(r"^/$"), re.compile(r"^/queue$"), re.compile(r"^/queue/\d+$"), re.compile(r"^/cases/\d+/statement$"),
            re.compile(r"^/referrals$"), re.compile(r"^/waiting$"))
    POSTS = (re.compile(r"^/queue/(\d+)/decide$"), re.compile(r"^/cases/(\d+)/redrive$"), re.compile(r"^/cases/(\d+)/close$"),
             re.compile(r"^/queue/(\d+)/read$"))

    def actor(self):
        return REVIEWER_USER                         # signed in as the reviewer (signed_in)

    def signed_in(self):
        """HTTP Basic sign-in as the reviewer, with the local password scripts/up.sh generates. Without it the
        screens answer 401 and show nothing, so a device that can reach the address cannot read or act."""
        try:
            with open(REVIEWER_PASSWORD_FILE) as f:
                want = f.read().strip()
        except OSError:
            want = ""
        got = self.headers.get("Authorization") or ""
        try:
            user, _, pw = base64.b64decode(got[6:]).decode().partition(":") if got.startswith("Basic ") else ("", "", "")
        except ValueError:
            user, pw = "", ""
        ok = bool(want) and hmac.compare_digest(user.encode(), REVIEWER_USER.encode()) \
            & hmac.compare_digest(pw.encode(), want.encode())
        if not ok:
            data = b"<p>Sign in as the reviewer.</p>"
            self.send_response(401)
            self.send_header("WWW-Authenticate", 'Basic realm="desk reviewer", charset="UTF-8"')
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Content-Length", str(len(data)))
            self.end_headers()
            self.wfile.write(data)
        return ok

    def do_GET(self):
        p = urlparse(self.path).path.rstrip("/") or "/"
        if not self.signed_in():
            return
        if not any(g.match(p) for g in self.GETS):
            return self.html(404, "Not found", "<p>Not found.</p>")
        return H.do_GET(self)

    def do_POST(self):
        p = urlparse(self.path).path.rstrip("/")
        if not self.signed_in():
            return
        m = next((x.match(p) for x in self.POSTS if x.match(p)), None)
        if not m:
            return self.html(404, "Not found", "<p>Not found.</p>")
        raw = self.rfile.read(int(self.headers.get("Content-Length") or 0))
        b = {k: v[0] for k, v in parse_qs(raw.decode(), keep_blank_values=True).items()}
        if not hmac.compare_digest(b.get("csrf", ""), csrf(m.group(1))):
            return self.html(403, "Refused", "<p>This form is stale or did not come from the desk's own page.</p>")
        if p.endswith("/decide"):
            return self.decide(int(m.group(1)), b)
        if p.endswith("/read"):
            return self.settle(int(m.group(1)), b)
        if p.endswith("/close"):
            return self.close(int(m.group(1)), b)
        c = get(int(m.group(1)))
        return self.redrive(c, force=b.get("resend") == "1") if c else self.html(404, "Not found", "<p>No such case.</p>")


if __name__ == "__main__":
    init()
    threading.Thread(target=reconcile_queue_at_start, daemon=True).start()
    threading.Thread(target=ThreadingHTTPServer(("0.0.0.0", UI_PORT), UI).serve_forever, daemon=True).start()
    ThreadingHTTPServer(("0.0.0.0", int(os.environ.get("PORT", "8080"))), H).serve_forever()
