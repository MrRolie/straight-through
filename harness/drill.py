"""Failure drill steps, run inside the internal network by scripts/drill.sh. Each step prints what it saw
and exits 1 when what it guards does not hold. Requests come from the tuning split, from members with no
case on the desk yet, so a step never collides with an earlier one."""
import base64
import imaplib
import json
import os
import smtplib
import sys
import time
import urllib.error
import urllib.request
import uuid
from email.message import EmailMessage

DESK, DESK_UI, N8N, BOT = "http://desk:8080", "http://desk:8090", "http://n8n:5678", "http://bot:8080"
LEDGER = os.environ.get("LEDGER", "/ledger/ledger.jsonl")
STATE = "data/runtime/drill-state.json"


def call(method, url, body=None, form=None, headers=None):
    h = {"Content-Type": "application/json", "Accept": "application/json", **(headers or {})}
    data = json.dumps(body).encode() if body is not None else None
    if form is not None:
        data, h["Content-Type"] = form.encode(), "application/x-www-form-urlencoded"
    req = urllib.request.Request(url, data=data, method=method, headers=h)
    try:
        with urllib.request.urlopen(req, timeout=60) as r:
            raw = r.read()
            return r.status, (json.loads(raw) if raw[:1] in (b"{", b"[") else raw.decode(errors="replace"))
    except urllib.error.HTTPError as e:
        raw = e.read()
        try:
            return e.code, json.loads(raw)
        except ValueError:
            return e.code, raw.decode(errors="replace")[:300]


def reviewer():
    """The reviewer's sign-in header, from the local password the stack was started with."""
    with open("/run/secrets/reviewer_password") as f:
        pw = f.read().strip()
    return {"Authorization": "Basic " + base64.b64encode(f"reviewer:{pw}".encode()).decode()}


def cases():
    return call("GET", f"{DESK}/report/cases")[1]


def by_rid(rid):
    return next((c for c in cases() if c["request_id"] == rid), None)


def wait(rid, pred, secs=240):
    t = time.time()
    while time.time() - t < secs:
        c = by_rid(rid)
        if c and pred(c):
            return c
        time.sleep(3)
    return by_rid(rid)


def state():
    return json.load(open(STATE)) if os.path.exists(STATE) else {}


def save(**kw):
    s = state()
    s.update(kw)
    json.dump(s, open(STATE, "w"))


def fresh_request():
    """A clean emailed request from the tuning split whose member has no case on the desk, and no record on the old
    system's register (since version 2.9 a record sends a retirement to the reviewer, R90; the tune labels predate
    the register)."""
    taken = {(c.get("member") or {}).get("member_no") or (c.get("extracted") or {}).get("member_no") for c in cases()}
    taken |= set(state().get("used", []))
    with open("data/runtime/seed/members.json", encoding="utf-8") as f:
        taken |= set((json.load(f).get("benefit_records") or {}).get("members") or {})
    for r in json.load(open("labelled/tune.json"))["requests"]:
        if r["kind"] == "clean" and r["message"]["channel"] == "email" and r["member_no"] not in taken:
            save(used=state().get("used", []) + [r["member_no"]])
            return r
    raise SystemExit("no unused clean request left in the tuning split")


def send(r, mid):
    m = r["message"]
    msg = EmailMessage()
    msg["From"], msg["To"], msg["Subject"], msg["Message-ID"] = m["from"], "desk@valbrume.example.test", m["subject"], mid
    msg.set_content(m["body"])
    with smtplib.SMTP("mail", 3025) as s:
        s.send_message(msg)


def statements_to(addr):
    m = imaplib.IMAP4("mail", 3143)
    m.login(addr, "x")
    m.select("INBOX", readonly=True)
    _, data = m.search(None, "ALL")
    n = 0
    for num in data[0].split():
        _, d = m.fetch(num, "(BODY.PEEK[HEADER.FIELDS (SUBJECT)])")
        if b"relev" in d[0][1].lower() or b"statement" in d[0][1].lower():
            n += 1
    m.logout()
    return n


def model_calls(case_id):
    run = state()["run"]
    return sum(1 for x in open(LEDGER) if x.strip() and json.loads(x).get("case_id") == case_id
               and json.loads(x).get("run_id") == run)


def old_status(no):
    """The member's status history as the old system's screen 01 shows it now (the robot's read)."""
    st, body = call("GET", f"{BOT}/member/{no}/status")
    return body.get("history") if st == 200 else None


def check(ok, *what):
    print(("  held: " if ok else "  DID NOT HOLD: ") + " ".join(str(w) for w in what))
    return 0 if ok else 1


def main():
    step = sys.argv[1]
    if step == "begin":                       # the drill's cases carry their own run id in the cost ledger
        run = time.strftime("drill-%Y%m%dT%H%M%SZ", time.gmtime())
        json.dump({"run": run}, open(STATE, "w"))
        st, _ = call("POST", f"{DESK}/runs/current", {"run_id": run})
        return check(st == 200, "run", run)
    if step == "end":
        st, _ = call("POST", f"{DESK}/runs/current", {"run_id": None})
        return check(st == 200, "run closed")
    if step == "outage-send":                 # robot or old system is down: the case must fail, by its own id
        r = fresh_request()
        mid = f"<drill-{sys.argv[2]}-{uuid.uuid4().hex[:8]}@harness.example.test>"
        send(r, mid)
        save(**{sys.argv[2]: mid})
        c = wait(mid, lambda c: c["failed"])
        return check(bool(c and c["failed"]), "case marked failed:", c and (c["id"], c["state"], c["last_error"]))
    if step == "outage-redrive":
        mid = state()[sys.argv[2]]
        c = by_rid(mid)
        st, _ = call("POST", f"{DESK}/cases/{c['id']}/redrive", {})
        c = wait(mid, lambda c: c["state"] == "sent")
        return check(st == 202 and c["state"] == "sent" and not c["failed"], "re-driven to sent:", st, c["state"], c["legacy_no"])
    if step == "same-second":                 # the same message twice within a second: one pass, one call, one statement
        r = fresh_request()
        mid = f"<drill-twice-{uuid.uuid4().hex[:8]}@harness.example.test>"
        before = statements_to(r["message"]["from"])
        send(r, mid)
        send(r, mid)
        c = wait(mid, lambda c: c["state"] in ("sent", "in_review") or c["failed"])
        time.sleep(20)                        # let any second pass show itself
        same = [x for x in cases() if x["request_id"] == mid]
        calls = model_calls(c["id"])
        stm = statements_to(r["message"]["from"]) - before
        save(sent_case=c["id"], sent_rid=mid, sent_request=r["id"])
        return check(len(same) == 1 and calls == 1 and stm == 1 and c["state"] == "sent",
                     f"cases {len(same)}, model calls {calls}, statements {stm}, state {c['state']}")
    if step == "duplicate-finished":          # the same message again after the case is sent: stopped
        mid = state()["sent_rid"]
        c0 = by_rid(mid)
        r = next(x for x in json.load(open("labelled/tune.json"))["requests"] if x["id"] == state()["sent_request"])
        send(r, mid)
        time.sleep(20)
        same = [x for x in cases() if x["request_id"] == mid]
        return check(len(same) == 1 and same[0]["state"] == "sent" and same[0]["legacy_no"] == c0["legacy_no"],
                     f"cases {len(same)}, state {same[0]['state']}")
    if step == "resend-new-id":               # the member sends the request again (new Message-ID): to review, not entered
        r = next(x for x in json.load(open("labelled/tune.json"))["requests"] if x["id"] == state()["sent_request"])
        mid = f"<drill-resend-{uuid.uuid4().hex[:8]}@harness.example.test>"
        send(r, mid)
        c = wait(mid, lambda c: c["state"] in ("sent", "in_review") or c["failed"])
        dup = any("possible duplicate" in x for x in (c["reasons"] or []))
        return check(c["state"] == "in_review" and dup and not c["legacy_no"], "state", c["state"], c["reasons"])
    if step == "foreign-ref":                 # a dossier with our reference but another member's: the robot refuses
        sent = call("GET", f"{DESK}/cases/{state()['sent_case']}")[1]
        st, body = call("POST", f"{BOT}/case", {"member_no": "VB100001" if sent["member"]["member_no"] != "VB100001" else "VB100002",
                                                "type": "R", "retirement_date": sent["calc"]["retirement_date"], "form": "G060",
                                                "monthly": 1.0, "ref": sent["ref"]})
        return check(st == 422, "robot answered", st, body)
    if step == "lease":                       # a second pass over a held case is refused; a step out of order is refused
        st, body = call("POST", f"{DESK}/intake", {"source": "form", "sender": "nobody@members.example.test",
                                                    "form_fields": {"drill": "lease", "nonce": uuid.uuid4().hex}})
        cid = body["case_id"]
        _, a = call("POST", f"{DESK}/cases/{cid}/start", {"execution_id": "drill-a"})
        _, b = call("POST", f"{DESK}/cases/{cid}/start", {"execution_id": "drill-b"})
        st_e, _ = call("POST", f"{DESK}/cases/{cid}/entered", {"legacy_no": "R-DRILL"})
        st_r, _ = call("POST", f"{DESK}/cases/{state()['sent_case']}/read", {"fields": {}})
        c = call("GET", f"{DESK}/cases/{cid}")[1]
        ok = a.get("lease_exec") == "drill-a" and b.get("next_step") == "busy" and st_e == 409 and st_r == 409 \
            and c["state"] == "received" and not c["legacy_no"]
        save(lease_case=cid)
        return check(ok, f"first pass holds {a.get('lease_exec')}, second pass {b.get('next_step')}; entered from "
                         f"'received' {st_e}; read on a sent case {st_r}; case {cid} still {c['state']}")
    if step == "stalled":                     # a case nothing moves on is found and marked failed
        st, body = call("POST", f"{DESK}/intake", {"source": "form", "sender": "nobody@members.example.test",
                                                    "form_fields": {"drill": "a case no workflow picks up", "nonce": uuid.uuid4().hex}})
        cid = body["case_id"]
        time.sleep(2)
        st2, sweep = call("POST", f"{DESK}/reconcile/stalled", {"minutes": 0})
        c = call("GET", f"{DESK}/cases/{cid}")[1]
        held = state().get("lease_case")          # held by a live lease since the lease step: never swept
        ok = st2 == 409 and cid in sweep.get("stalled", []) and c["failed"] and held not in sweep.get("stalled", []) \
            and not call("GET", f"{DESK}/cases/{held}")[1]["failed"]
        call("POST", f"{DESK}/reconcile/stalled", {"minutes": 60})      # leaves nothing else touched
        save(stalled_case=cid)
        return check(ok, "sweep", st2, sweep, "case failed:", c["failed"], c["last_error"], "leased case", held, "not swept")
    if step == "guards":                      # what is published refuses what it must
        st0, _ = call("GET", f"{DESK_UI}/queue")
        st0b, _ = call("GET", f"{DESK_UI}/queue", headers={"Authorization": "Basic " + base64.b64encode(b"reviewer:wrong").decode()})
        st0c, _ = call("POST", f"{DESK_UI}/queue/1/decide", form="decision=approve")
        st0d, _ = call("GET", f"{DESK_UI}/queue", headers=reviewer())
        st1, _ = call("POST", f"{DESK_UI}/queue/1/decide", form="decision=approve", headers=reviewer())
        st2, _ = call("GET", f"{DESK_UI}/report/cases", headers=reviewer())
        st3, _ = call("POST", f"{DESK_UI}/runs/current", {"run_id": "x"}, headers=reviewer())
        st4, _ = call("POST", f"{N8N}/webhook/process-case", {"case_id": 1})
        st5, _ = call("POST", f"{N8N}/webhook/process-case", {"case_id": 1}, headers={"X-Desk-Token": "wrong"})
        return check(st0 == 401 and st0b == 401 and st0c == 401 and st0d == 200 and st1 == 403 and st2 == 404
                     and st3 == 404 and st4 in (401, 403) and st5 in (401, 403),
                     f"screens without sign-in / wrong password / approve unsigned {st0}/{st0b}/{st0c}, signed in {st0d}; "
                     f"approve without token {st1}, API on the UI port {st2}/{st3}, webhook without/with wrong token {st4}/{st5}")
    if step == "approve":                     # a reviewer approves: n8n resumes and the statement is sent
        # a case the reviewer can approve: one with a drafted statement (a value range, or past the transfer cutoff
        # the start options of the r. 6 s. 58(5) statement); a 58(5) case first when there is one
        cs = [c for c in cases() if c["state"] == "in_review" and c["calc"] and not c["failed"]
              and (c["calc"].get("kind") != "termination" or c["calc"].get("low") is not None
                   or c["calc"].get("immediate"))
              and not any("possible duplicate" in x for x in c["reasons"] or [])]
        if not cs:
            return check(False, "no reviewable case with a calculation")
        c = sorted(cs, key=lambda c: not c["calc"].get("immediate"))[0]
        addr = (c.get("member") or {}).get("email")
        before = statements_to(addr) if addr else None
        st, _ = call("POST", f"{DESK}/queue/{c['id']}/decide", form="decision=approve&note=drill")
        st2, _ = call("POST", f"{DESK}/queue/{c['id']}/decide", form="decision=approve&note=again")
        c = wait(c["request_id"], lambda x: x["state"] == "sent")
        got = statements_to(addr) - before if addr else None
        kind = "58(5)" if c["calc"].get("immediate") else c["calc"].get("kind", "retirement")
        return check(st == 200 and st2 == 409 and c["state"] == "sent" and got == 1,
                     f"approved {st}, second submit {st2}, case {c['id']} ({kind}) {c['state']} {c['legacy_no']}, "
                     f"statements to the member {got}")
    if step == "status-lost":                 # R92: the status confirm writes, then answers busy (the drill's knob)
        r = fresh_request()
        mid = f"<drill-status-lost-{uuid.uuid4().hex[:8]}@harness.example.test>"
        before = statements_to(r["message"]["from"])
        send(r, mid)
        c = wait(mid, lambda c: c["state"] in ("sent", "in_review") or c["failed"])
        hist = old_status(r["member_no"]) or []
        mine = [h for h in hist if h["file"] == c["legacy_no"]]
        got = statements_to(r["message"]["from"]) - before
        read = c.get("status_read") or {}
        return check(c["state"] == "sent" and len(mine) == 1 and len(hist) == 2 and c.get("status_confirmed")
                     and read.get("created") is False and got == 1,
                     f"case {c['id']} {c['state']}, file {c['legacy_no']}: {len(mine)} change on it, {len(hist)} rows in "
                     f"the history ({[h['status'] for h in hist]}), the robot's last try found it written "
                     f"(created {read.get('created')}), statements {got}")
    if step == "status-busy-send":            # R92: every status confirm busy before its write: the case fails there
        r = fresh_request()
        mid = f"<drill-status-busy-{uuid.uuid4().hex[:8]}@harness.example.test>"
        save(status_busy=mid, status_busy_member=r["member_no"], status_busy_from=r["message"]["from"],
             status_busy_before=statements_to(r["message"]["from"]))
        send(r, mid)
        c = wait(mid, lambda c: c["failed"] or c["state"] in ("sent", "in_review"), secs=420)
        hist = old_status(r["member_no"]) or []
        got = statements_to(r["message"]["from"]) - state()["status_busy_before"]
        return check(c["failed"] and c["state"] == "entered" and bool(c["legacy_no"]) and len(hist) == 1
                     and hist[0]["status"] == "ACTIF" and got == 0 and not c.get("status_confirmed"),
                     f"case {c['id']} failed {bool(c['failed'])} at '{c['state']}', file {c['legacy_no']}, status "
                     f"{[h['status'] for h in hist]}, statements {got}; {c['last_error']}")
    if step == "status-busy-redrive":         # the old system answers again: re-driven, one change, one statement
        mid = state()["status_busy"]
        c = by_rid(mid)
        st, _ = call("POST", f"{DESK}/cases/{c['id']}/redrive", {})
        c = wait(mid, lambda c: c["state"] == "sent" or c["failed"])
        hist = old_status(state()["status_busy_member"]) or []
        mine = [h for h in hist if h["file"] == c["legacy_no"]]
        got = statements_to(state()["status_busy_from"]) - state()["status_busy_before"]
        return check(st == 202 and c["state"] == "sent" and len(mine) == 1 and len(hist) == 2
                     and c.get("status_confirmed") and got == 1,
                     f"re-driven {st}: case {c['id']} {c['state']}, file {c['legacy_no']}: {len(mine)} change on it, "
                     f"history {[h['status'] for h in hist]}, statements {got}")
    if step == "lost-message":                # a message the trigger skipped: the reconciliation refuses until it is taken
        mid = f"<drill-lost-{uuid.uuid4().hex[:8]}@harness.example.test>"
        m = imaplib.IMAP4("mail", 3143)
        m.login("desk@valbrume.example.test", "local-test")
        raw = (f"From: drill@members.example.test\r\nTo: desk@valbrume.example.test\r\nSubject: drill\r\n"
               f"Message-ID: {mid}\r\n\r\nA message the trigger did not see.\r\n").encode()
        m.append("INBOX", "(\\Seen)", None, raw)
        st, body = call("POST", f"{DESK}/reconcile/mailbox")
        refused = st == 409 and bool(body.get("messages_without_case"))
        m.select("INBOX")
        _, data = m.uid("search", None, "HEADER", "Message-ID", mid)
        for uid in data[0].split():
            m.uid("store", uid, "-FLAGS", "(\\Seen)")
        m.logout()
        # The trigger fetches unseen mail when new mail arrives; clearing a flag is not an arrival. One new
        # message makes it fetch again, and it then takes the skipped one too (a second case, to review).
        nudge = EmailMessage()
        nudge["From"], nudge["To"], nudge["Subject"] = "drill@members.example.test", "desk@valbrume.example.test", "drill"
        nudge["Message-ID"] = f"<drill-nudge-{uuid.uuid4().hex[:8]}@harness.example.test>"
        nudge.set_content("A new message, so the mailbox is read again.")
        with smtplib.SMTP("mail", 3025) as smtp:
            smtp.send_message(nudge)
        t = time.time()
        while time.time() - t < 180:
            st, body = call("POST", f"{DESK}/reconcile/mailbox")
            if st == 200:
                break
            time.sleep(5)
        return check(refused and st == 200, "refused while skipped:", refused, "cleared once taken:", st)
    if step == "reconcile":
        a, ma = call("POST", f"{DESK}/reconcile/mailbox")
        b, qu = call("POST", f"{DESK}/reconcile/queue")
        c, sr = call("POST", f"{DESK}/reconcile/status")
        return check(a == 200 and b == 200 and c == 200, "mailbox", a, ma, "queue", b, qu, "status", c, sr)
    print("unknown step", step)
    return 2


if __name__ == "__main__":
    sys.exit(main())
