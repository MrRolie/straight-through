"""One pass through the reviewer's screens with the drafts (version 2.7), to the local mail catcher. Runs in the
stack's network, after a draft_tune run (harness/drafts.py) left its cases waiting for the reviewer:

    docker compose run --rm tools python -I harness/drafts_e2e.py --run drafts-draft_tune-<start>

Every act goes through the reviewer's signed-in screens (port 8090 inside the network) with the page's own form
token, as a reviewer's browser would send it. Each step prints PASS or FAIL with what it saw; exit status 1 on any
FAIL. Steps:
 1. a case page escapes the member's markup (a request carrying <script> is sent for it);
 2. an "ask" letter: an edit adding an amount is refused and nothing is sent; the letter accepted with a sentence
    added is mailed to the catcher with the edit, the case waits for the member, the edit's diff is on the record;
 3. the member's reply quoting the letter's reference becomes a case linked to it, shown on the waiting page;
 4. a referral accepted shows on the referrals page; its task closed with a note closes the case;
 5. a decline letter accepted is mailed and closes the case;
 6. an approval with a checked answer mails the statement with the answer;
 7. a discard keeps the case waiting; an answer by hand without a note is refused.
"""
import argparse
import base64
import email
import imaplib
import json
import os
import re
import sys
import time
import urllib.parse
import urllib.request
from email.message import EmailMessage
import smtplib

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import run as base  # noqa: E402

DESK, UI = base.DESK, "http://desk:8090"
RESULTS = []


def auth():
    with open("/run/secrets/reviewer_password") as f:
        pw = f.read().strip()
    return {"Authorization": "Basic " + base64.b64encode(f"reviewer:{pw}".encode()).decode()}


def ui(method, path, form=None):
    data = urllib.parse.urlencode(form).encode() if form is not None else None
    h = dict(auth(), **({"Content-Type": "application/x-www-form-urlencoded"} if form is not None else {}))
    req = urllib.request.Request(UI + path, data=data, method=method, headers=h)
    try:
        with urllib.request.urlopen(req, timeout=60) as r:
            return r.status, r.read().decode("utf-8", "replace")
    except urllib.error.HTTPError as e:
        return e.code, e.read().decode("utf-8", "replace")


def check(name, ok, seen):
    RESULTS.append((name, bool(ok), seen))
    print(f"{'PASS' if ok else 'FAIL'}: {name}: {seen}")
    return ok


def cases(run=None):
    out = base.call("GET", f"{DESK}/report/cases")[1]
    return [c for c in out if run is None or c["run_id"] == run]


def case(cid):
    return next(c for c in cases() if c["id"] == cid)


def wait(cid, states, secs=180):
    t = time.time()
    while time.time() - t < secs:
        c = case(cid)
        if c["state"] in states or c["failed"]:
            return c
        time.sleep(3)
    return case(cid)


def form_of(page):
    """The decide form's hidden fields and text areas, as the page shows them."""
    f = {k: v for k, v in re.findall(r"<input type='hidden' name='(\w+)' value='([^']*)'>", page)}
    for k, v in re.findall(r"<textarea name='(\w+)'[^>]*>(.*?)</textarea>", page, re.S):
        f[k] = html_unescape(v)
    return f


def html_unescape(s):
    import html
    return html.unescape(s)


def mail_for(addr):
    m = imaplib.IMAP4("mail", 3143)
    m.login(addr, "local-test")
    m.select("INBOX")
    out = []
    for n in m.search(None, "ALL")[1][0].split():
        msg = email.message_from_bytes(m.fetch(n, "(RFC822)")[1][0][1])
        body = ""
        for part in msg.walk():
            if part.get_content_type() == "text/plain" and not part.get_filename():
                body += part.get_payload(decode=True).decode(part.get_content_charset() or "utf-8", "replace")
        out.append({"subject": str(email.header.make_header(email.header.decode_header(msg["Subject"]))), "body": body,
                    "files": [p.get_filename() for p in msg.walk() if p.get_filename()]})
    m.logout()
    return out


def pick(cs, kind, letter=None, answer=None):
    for c in cs:
        d = (c.get("draft") or {})
        b = d.get("body") or {}
        if c["state"] != "in_review" or d.get("status") != "proposed" or b.get("resolution", {}).get("kind") != kind:
            continue
        if letter is not None and bool(b.get("letter")) != letter:
            continue
        if answer is not None and bool((b.get("answer") or {}).get("ok")) != answer:
            continue
        return c
    return None


def send(addr, subject, body, mid):
    msg = EmailMessage()
    msg["From"], msg["To"], msg["Subject"], msg["Message-ID"] = addr, "desk@valbrume.example.test", subject, mid
    msg.set_content(body)
    with smtplib.SMTP("mail", 3025) as s:
        s.send_message(msg)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--run", required=True, help="the draft_tune run whose cases wait for the reviewer")
    a = ap.parse_args()
    e2e = f"e2e-{time.strftime('%Y%m%dT%H%M%SZ', time.gmtime())}"
    cs = cases(a.run)
    members = {m["member_no"]: m for m in json.load(open("data/runtime/seed/members.json", encoding="utf-8"))["members"]}

    # 1. markup in the member's words is shown as text
    q = next(c for c in cs if c["source"] == "email" and "the member asks" in " ".join(c.get("reasons") or []))
    mark = "<script>alert('x')</script><b>bold</b>"
    base.call("POST", f"{DESK}/runs/current", {"run_id": e2e})
    try:
        send(q["sender"] if q.get("sender") else q["member"]["email"], "A question",
             f"Hello,\n\nMember number: {q['member']['member_no']}. Will my pension be indexed? {mark}\n\nThanks",
             f"<{e2e}-markup@harness.example.test>")
        t = time.time()
        mc = None
        while time.time() - t < 180 and not mc:
            mc = next((c for c in cases(e2e) if c["state"] in ("in_review", "sent", "closed") or c["failed"]), None)
            time.sleep(3)
    finally:
        base.call("POST", f"{DESK}/runs/current", {"run_id": None})
    if check("a request with markup reaches the desk", mc and mc["state"] == "in_review", mc and (mc["state"], mc["route"])):
        st, page = ui("GET", f"/queue/{mc['id']}")
        check("its case page shows the markup as text", st == 200 and "<script>alert" not in page and
              "&lt;script&gt;alert" in page, f"status {st}; raw <script> {'present' if '<script>alert' in page else 'absent'}")

    # 2. an ask letter: a refused edit, then accepted with an edit, mailed, waiting for the member
    ask = pick(cs, "ask", letter=True)
    st, page = ui("GET", f"/queue/{ask['id']}")
    f = form_of(page)
    check("the ask case page carries the draft's letter and its token", st == 200 and f.get("letter") and f.get("draft_hash"),
          f"status {st}; fields {sorted(f)}")
    bad = dict(f, decision="accept", letter=f["letter"] + "\nYour pension will be $1,234.56 a month.")
    st, page2 = ui("POST", f"/queue/{ask['id']}/decide", bad)
    check("an edit adding an amount is refused, nothing sent", st == 409 and case(ask["id"])["state"] == "in_review",
          f"status {st}; state {case(ask['id'])['state']}")
    added = "Thank you for your patience."
    st, _ = ui("POST", f"/queue/{ask['id']}/decide", dict(f, decision="accept", letter=f["letter"] + "\n" + added))
    c = wait(ask["id"], ("waiting_member",))
    check("the accepted letter is sent and the case waits for the member", st == 200 and c["state"] == "waiting_member",
          f"status {st}; state {c['state']}; failed {c['failed']}")
    addr = members[ask["member"]["member_no"]]["email"]
    mails = mail_for(addr)
    lt = re.search(r"LT-[0-9A-F]{12}", " ".join(m["subject"] + m["body"] for m in mails))
    check("the letter is in the mail catcher with the edit and its LT reference, no ST reference",
          any(added in m["body"] for m in mails) and lt and not re.search(r"ST-[0-9A-F]", " ".join(m["body"] for m in mails)),
          f"{len(mails)} mail(s) to {addr}; subjects {[m['subject'] for m in mails]}; files {[m['files'] for m in mails]}")
    d = case(ask["id"])["draft"]
    check("the audit trail holds the edit's diff and the reviewer's action", d["status"] == "edited" and
          added in json.dumps(d.get("action") or {}), f"draft status {d['status']}; action keys {sorted(d.get('action') or {})}")

    # 3. the member's reply, linked back
    base.call("POST", f"{DESK}/runs/current", {"run_id": e2e})
    try:
        m = members[ask["member"]["member_no"]]
        send(addr, f"Re: {mails[-1]['subject'] if mails else 'your letter'}",
             f"Hello,\n\nIn answer to your letter {lt.group(0) if lt else ''}: my date of birth is {m['dob']}.\n\n"
             f"{m['given']} {m['surname']}", f"<{e2e}-reply@harness.example.test>")
        t, rc = time.time(), None
        while time.time() - t < 180 and not rc:
            rc = next((c for c in cases(e2e) if c["request_id"] == f"<{e2e}-reply@harness.example.test>" and (
                c["state"] in ("in_review", "sent", "closed") or c["failed"])), None)
            time.sleep(3)
    finally:
        base.call("POST", f"{DESK}/runs/current", {"run_id": None})
    linked = [t for t in case(ask["id"]).get("tasks") or [] if t.get("linked_case")]
    check("the member's reply is a case routed to the reviewer and linked to the letter's case",
          rc and rc["state"] == "in_review" and any(f"case #{ask['id']}" in r for r in rc.get("reasons") or [])
          and linked and linked[0]["linked_case"] == rc["id"],
          rc and (rc["state"], [r for r in rc.get("reasons") or [] if "letter" in r], linked))
    st, page = ui("GET", "/waiting")
    check("the waiting page lists the case and its reply", st == 200 and f"/queue/{ask['id']}" in page and
          (rc is None or f"/queue/{rc['id']}" in page), f"status {st}")

    # 4. a referral accepted, listed, closed with a note
    ref = pick(cs, "refer")
    st, page = ui("GET", f"/queue/{ref['id']}")
    st, _ = ui("POST", f"/queue/{ref['id']}/decide", dict(form_of(page), decision="accept"))
    c = case(ref["id"])
    q = ref["draft"]["body"]["resolution"]["queue"]
    st2, page = ui("GET", "/referrals")
    check("an accepted referral is on the referrals page under its queue", st == 200 and c["state"] == "referred" and
          f"/queue/{ref['id']}" in page and q in page, f"status {st}; state {c['state']}; queue {q}")
    task = next(t for t in c["tasks"] if t["state"] == "open")
    st, page = ui("GET", f"/queue/{ref['id']}")
    tok = re.search(r"action='/cases/\d+/close'.*?name='csrf' value='([^']*)'", page, re.S).group(1)
    st0, _ = ui("POST", f"/cases/{ref['id']}/close", {"csrf": tok, "task": task["id"], "note": ""})
    st, _ = ui("POST", f"/cases/{ref['id']}/close", {"csrf": tok, "task": task["id"], "note": "Employer confirmed; done."})
    check("closing the referral needs a note, then closes the case", st0 == 409 and st == 200 and
          case(ref["id"])["state"] == "closed", f"without a note {st0}; with one {st}; state {case(ref['id'])['state']}")

    # 5. a decline letter
    dec = pick(cs, "decline")
    st, page = ui("GET", f"/queue/{dec['id']}")
    st, _ = ui("POST", f"/queue/{dec['id']}/decide", dict(form_of(page), decision="accept"))
    c = wait(dec["id"], ("closed",))
    mails = mail_for(members[dec["member"]["member_no"]]["email"])
    check("an accepted decline letter is mailed and the case closes", st == 200 and c["state"] == "closed" and mails,
          f"status {st}; state {c['state']}; {len(mails)} mail(s): {[m['subject'] for m in mails]}")

    # 6. an approval with a checked answer: the statement's mail carries it
    app = pick(cs, "approve", answer=True)
    if check("a case drafted for approval with a checked answer exists", app, app and app["id"]):
        st, page = ui("GET", f"/queue/{app['id']}")
        f = form_of(page)
        st, _ = ui("POST", f"/queue/{app['id']}/decide", dict(f, decision="accept"))
        c = wait(app["id"], ("sent",), 240)
        mails = mail_for(members[app["member"]["member_no"]]["email"])
        check("the statement is mailed with the answer", st == 200 and c["state"] == "sent" and any(
            f["answer"][:40] in m["body"] for m in mails) and any(m["files"] for m in mails),
            f"status {st}; state {c['state']}; {len(mails)} mail(s); files {[m['files'] for m in mails]}")

    # 7. discard keeps the case; a hand answer needs a note
    other = pick(cases(a.run), "ask", letter=True)
    st, page = ui("GET", f"/queue/{other['id']}")
    st, _ = ui("POST", f"/queue/{other['id']}/decide", dict(form_of(page), decision="discard"))
    c = case(other["id"])
    check("a discarded draft leaves the case waiting for the reviewer", st == 200 and c["state"] == "in_review" and
          c["draft"]["status"] == "discarded", f"status {st}; state {c['state']}; draft {c['draft']['status']}")
    st, page = ui("GET", f"/queue/{other['id']}")
    st, _ = ui("POST", f"/queue/{other['id']}/decide", dict(form_of(page), decision="reject", note=""))
    check("an answer by hand without a note is refused", st == 409 and case(other["id"])["state"] == "in_review", f"status {st}")

    st, _ = ui("GET", "/queue")
    out = {"run": a.run, "e2e": e2e, "steps": [{"step": n, "pass": ok, "seen": str(s)} for n, ok, s in RESULTS]}
    os.makedirs("docs/measurements", exist_ok=True)
    with open(f"docs/measurements/drafts-{e2e}.json", "w", encoding="utf-8") as fh:
        json.dump(out, fh, ensure_ascii=False, indent=1)
    bad = [n for n, ok, _ in RESULTS if not ok]
    print(f"{len(RESULTS) - len(bad)} of {len(RESULTS)} steps pass")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
