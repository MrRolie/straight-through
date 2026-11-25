"""Failure drill steps, run inside the internal network by scripts/drill.sh. Each step exits 1 on failure."""
import json
import smtplib
import sys
import time
import urllib.error
import urllib.request
from email.message import EmailMessage

DESK = "http://desk:8080"


def call(method, url, body=None):
    req = urllib.request.Request(url, data=json.dumps(body).encode() if body is not None else None, method=method,
                                 headers={"Content-Type": "application/json", "Accept": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=60) as r:
            return r.status, json.loads(r.read() or b"null")
    except urllib.error.HTTPError as e:
        raw = e.read().decode()
        try:
            return e.code, json.loads(raw)
        except ValueError:
            return e.code, {"text": raw[:300]}


def case_by_mid(mid):
    for c in call("GET", f"{DESK}/report/cases")[1]:
        if c["request_id"] == mid:
            return c


def wait(mid, pred, secs=240):
    t = time.time()
    while time.time() - t < secs:
        c = case_by_mid(mid)
        if c and pred(c):
            return c
        time.sleep(3)
    return case_by_mid(mid)


def send(mid):
    d = json.load(open("labelled/tune.json"))["requests"]
    r = next(x for x in d if x["kind"] == "clean" and x["message"]["channel"] == "email")
    m = r["message"]
    msg = EmailMessage()
    msg["From"], msg["To"], msg["Subject"], msg["Message-ID"] = m["from"], "desk@valbrume.example.test", m["subject"], mid
    msg.set_content(m["body"])
    with smtplib.SMTP("mail", 3025) as s:
        s.send_message(msg)


def main():
    step, mid = sys.argv[1], sys.argv[2]
    if step == "send":
        send(mid)
        print("sent", mid)
        return 0
    if step == "expect-failed":
        c = wait(mid, lambda c: c["failed"])
        ok = bool(c and c["failed"])
        print("failed case marked:", ok, c and (c["id"], c["state"], c["last_error"]))
        return 0 if ok else 1
    if step == "redrive":
        c = case_by_mid(mid)
        st, body = call("POST", f"{DESK}/cases/{c['id']}/redrive", {})
        c = wait(mid, lambda c: c["state"] == "sent")
        ok = st == 202 and c["state"] == "sent" and not c["failed"]
        print("re-driven to sent:", ok, st, c["state"], c["legacy_no"])
        return 0 if ok else 1
    if step == "duplicate":
        c0 = case_by_mid(mid)
        send(mid)
        time.sleep(20)
        cases = [c for c in call("GET", f"{DESK}/report/cases")[1] if c["request_id"] == mid]
        ok = len(cases) == 1 and cases[0]["state"] == "sent" and cases[0]["legacy_no"] == c0["legacy_no"]
        print("duplicate stopped:", ok, len(cases), cases[0]["state"])
        return 0 if ok else 1
    if step == "approve":
        cs = [c for c in call("GET", f"{DESK}/report/cases")[1] if c["state"] == "in_review" and c["calc"]]
        if not cs:
            print("no reviewable case with a calculation")
            return 1
        c = cs[0]
        req = urllib.request.Request(f"{DESK}/queue/{c['id']}/decide", data=b"decision=approve&note=drill", method="POST")
        urllib.request.urlopen(req, timeout=60).read()
        c = wait(c["request_id"], lambda x: x["state"] == "sent")
        ok = c["state"] == "sent"
        print("approved case sent:", ok, c["id"], c["state"], c["legacy_no"])
        return 0 if ok else 1
    if step == "lost-message":
        # Put a message in the desk mailbox already flagged as read, so the trigger skips it: the
        # reconciliation must refuse. Then mark it unread: the trigger takes it and the check clears.
        import imaplib
        m = imaplib.IMAP4("mail", 3143)
        m.login("desk@valbrume.example.test", "local-test")
        raw = (f"From: drill@members.example.test\r\nTo: desk@valbrume.example.test\r\nSubject: drill\r\n"
               f"Message-ID: {mid}\r\n\r\nA message the trigger did not see.\r\n").encode()
        m.append("INBOX", "(\\Seen)", None, raw)
        st, body = call("POST", f"{DESK}/reconcile/mailbox")
        refused = st == 409 and body
        print("reconciliation refused a message with no case:", bool(refused), st, body and body.get("messages_without_case"))
        m.select("INBOX")
        _, data = m.uid("search", None, "HEADER", "Message-ID", mid)
        for uid in data[0].split():
            m.uid("store", uid, "-FLAGS", "(\\Seen)")
        m.logout()
        t = time.time()
        while time.time() - t < 180:
            st, body = call("POST", f"{DESK}/reconcile/mailbox")
            if st == 200:
                break
            time.sleep(5)
        print("cleared once the trigger took it:", st == 200, st)
        return 0 if refused and st == 200 else 1
    if step == "reconcile":
        a, ma = call("POST", f"{DESK}/reconcile/mailbox")
        b, qu = call("POST", f"{DESK}/reconcile/queue")
        print("mailbox:", a, ma)
        print("queue:", b, qu)
        return 0 if a == 200 and b == 200 else 1
    return 2


if __name__ == "__main__":
    sys.exit(main())
