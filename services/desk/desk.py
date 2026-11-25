"""The desk: the case register and the source of truth for every case's state.

n8n drives each case through its steps; the desk records each step and says what
the next one is, so a run can stop anywhere (an outage, a restart, a reviewer's
wait) and be resumed from the recorded state.

States: received -> read -> looked_up -> assessed -> (in_review -> approved | closed)
        -> entered -> sent.   A failed step sets `failed` and leaves the state at the
        last step that completed; a re-drive clears it and resumes from there.

API (JSON, called by n8n and the harness; the reviewer's pages are HTML):
  POST /intake                      register an arrival; says whether to process it
  GET  /cases/<id>                  the case, with next_step
  POST /cases/<id>/start            n8n's execution id for this pass
  POST /cases/<id>/read             fields read (by the model, or from the form)
  POST /cases/<id>/member           the record read from the old system's screens
  POST /cases/<id>/assess           rule check and calculation
  POST /cases/<id>/queue            park for the reviewer (n8n's resume URL)
  POST /cases/<id>/entered          the old system's case number
  GET  /cases/<id>/mail             what to send, to whom (the address on record)
  POST /cases/<id>/sent
  POST /cases/<id>/redrive          resume a failed or orphaned case
  POST /errors                      n8n's error workflow: marks the case failed
  POST /runs/current                the evaluation run new cases belong to (or none)
  POST /reconcile/mailbox           every desk-mailbox message maps to exactly one case
  POST /reconcile/queue             every case in review has a waiting n8n run, and back
  GET  /report/cases                every case, for the measurement harness
"""
import hashlib
import html
import imaplib
import json
import os
import re
import sqlite3
import threading
import time
import urllib.request
from datetime import date, datetime, timezone
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, urlparse

import calc

DB = os.environ.get("DESK_DB", "/data/desk.sqlite")
N8N = os.environ.get("N8N_INTERNAL_URL", "http://n8n:5678").rstrip("/")
PROCESS_HOOK = os.environ.get("PROCESS_HOOK", "/webhook/process-case")
PROCESS_WORKFLOW = os.environ.get("PROCESS_WORKFLOW_ID", "StProcessCase001")
PUBLIC = os.environ.get("DESK_PUBLIC_URL", "")
SELF = os.environ.get("DESK_INTERNAL_URL", "http://desk:8080")
MAIL_HOST, MAIL_PORT = os.environ.get("MAIL_HOST", "mail"), int(os.environ.get("MAIL_IMAP_PORT", "3143"))
DESK_MAILBOX = os.environ.get("DESK_MAILBOX", "desk@valbrume.example.test")
PG = dict(host=os.environ.get("PG_HOST", "postgres"), dbname="n8n", user="n8n",
          password_file=os.environ.get("PG_PASSWORD_FILE", "/run/secrets/pg_password"))
LOCK = threading.RLock()
ORDER = ["received", "read", "looked_up", "assessed", "in_review", "approved", "entered", "sent"]
DONE = {"sent", "closed"}


def now():
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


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
    """)
    con.commit()


def event(con, cid, kind, detail=""):
    con.execute("INSERT INTO events VALUES (?,?,?,?)",
                (cid, now(), kind, detail if isinstance(detail, str) else json.dumps(detail, ensure_ascii=False)))


def get(cid):
    r = db().execute("SELECT * FROM cases WHERE id=?", (cid,)).fetchone()
    if not r:
        return None
    c = dict(r)
    for k in ("form_fields", "extracted", "member", "reasons", "calc", "decision"):
        c[k] = json.loads(c[k]) if c[k] else None
    c["next_step"] = next_step(c)
    c["needs_model"] = bool((c["text"] or "").strip())
    c["model_text"] = ((f"Subject: {c['subject']}\n\n" if c["subject"] else "") + (c["text"] or "")).strip()
    return c


def next_step(c):
    s = c["state"]
    if s in DONE:
        return "done"
    if s == "in_review":
        return "wait"
    return {"received": "read", "read": "lookup", "looked_up": "assess",
            "assessed": "enter" if c["route"] == "clean" else "queue",
            "approved": "enter", "entered": "send"}.get(s, "done")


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
    req = urllib.request.Request(N8N + PROCESS_HOOK, data=json.dumps({"case_id": cid}).encode(),
                                 headers={"Content-Type": "application/json"})
    urllib.request.urlopen(req, timeout=30).read()


def form_to_fields(f):
    """The form's fields map straight to the request's fields: no model reads them."""
    spouse = (f.get("spouse") or "").lower()
    return {"request_type": "retirement", "member_no": (f.get("member_no") or "").strip().upper() or None,
            "given_name": f.get("given_name") or None, "surname": f.get("surname") or None,
            "date_of_birth": f.get("date_of_birth") or None,
            "requested_retirement_date": f.get("retirement_date") or None,
            "has_spouse": "yes" if spouse.startswith("y") else "no" if spouse.startswith("n") else "unknown",
            "spouse_name": f.get("spouse_name") or None, "spouse_date_of_birth": f.get("spouse_date_of_birth") or None,
            "language": "fr" if (f.get("language") or "").lower().startswith("fr") else "en",
            "member_questions": None, "notes": None}


# ---------- reconciliation ----------

def reconcile_mailbox():
    m = imaplib.IMAP4(MAIL_HOST, MAIL_PORT)
    m.login(DESK_MAILBOX, "local-test")
    m.select("INBOX", readonly=True)
    _, data = m.uid("search", None, "ALL")
    uids = {int(u) for u in data[0].split()}
    m.logout()
    con = db()
    known = {r["mailbox_uid"]: r["case_id"] for r in con.execute("SELECT mailbox_uid, case_id FROM messages")}
    email_cases = {r["id"] for r in con.execute("SELECT id FROM cases WHERE source='email'")}
    missing = sorted(uids - set(known))                         # a message with no case: a request lost
    unknown = sorted(set(known) - uids)                          # a case pointing at no message
    caseless = sorted(email_cases - set(known.values()))         # an email case with no message
    ok = not (missing or unknown or caseless)
    return ok, {"messages": len(uids), "mapped": len(set(known) & uids), "cases": len(email_cases),
                "messages_without_case": missing, "uids_not_in_mailbox": unknown, "email_cases_without_message": caseless}


def reconcile_queue():
    import psycopg
    with open(PG["password_file"]) as f:
        pw = f.read().strip()
    with psycopg.connect(host=PG["host"], dbname=PG["dbname"], user=PG["user"], password=pw, connect_timeout=5) as pg:
        rows = pg.execute("SELECT id::text FROM execution_entity WHERE status='waiting' AND \"workflowId\"=%s",
                          (PROCESS_WORKFLOW,)).fetchall()
    waiting = {r[0] for r in rows}
    con = db()
    review = {r["id"]: r["execution_id"] for r in con.execute("SELECT id, execution_id FROM cases WHERE state='in_review'")}
    orphaned = sorted(cid for cid, ex in review.items() if ex not in waiting)
    stray = sorted(waiting - set(review.values()))
    for cid in orphaned:
        con.execute("UPDATE cases SET failed=1, last_error=?, updated=? WHERE id=?",
                    ("in review but no waiting n8n run: re-drive to queue it again", now(), cid))
        event(con, cid, "orphaned_review")
    con.commit()
    return not (orphaned or stray), {"in_review": len(review), "waiting_runs": len(waiting),
                                     "cases_without_run": orphaned, "runs_without_case": stray}


def reconcile_queue_at_start():
    for _ in range(60):
        try:
            ok, rep = reconcile_queue()
            con = db()
            event(con, 0, "queue_reconciled_at_start", rep)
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


def money(x):
    return f"{x:,.2f} $"


def statement(c):
    m, k = c["member"], c["calc"]
    fr = m.get("lang") == "fr"          # the language on record; the model's guess of it proved unreliable

    def t(f, e):
        return f if fr else e
    form = {"JS60": t("rente réversible à 60 % au conjoint, sans réduction", "joint and survivor, 60% to the spouse, unreduced"),
            "G060": t("rente viagère garantie 60 mois", "life pension guaranteed for 60 months")}[k["form"]]
    rows = [
        (t("Participant", "Member"), f"{html.escape(m['given'])} {html.escape(m['surname'])} ({m['member_no']})"),
        (t("Date de retraite", "Retirement date"), k["retirement_date"]),
        (t("Service crédité (2.2)", "Credited service (2.2)"), f"{k['service_months']} {t('mois', 'months')} = {k['service_years']:.4f}"),
        (t("Salaire moyen final (2.4)", "Final average earnings (2.4)"), f"{money(k['fae'])} ({', '.join(map(str, k['fae_years']))})"),
        (t("MGA moyen (2.5)", "Average YMPE (2.5)"), money(k["avg_ympe"])),
        (t("Rente normale annuelle (4.1)", "Normal annual pension (4.1)"),
         f"{k['service_years']:.4f} × ({money(k['accrual_lower'])} + {money(k['accrual_upper'])}) = {money(k['normal_annual'])}"),
        (t("Réduction (5.2, 5.3)", "Reduction (5.2, 5.3)"), f"{k['reduction_months']} × 0,25 % = {k['reduction_pct']:.2f} %"),
        (t("Rente annuelle", "Annual pension"), money(k["annual"])),
        (t("Rente mensuelle", "Monthly pension"), f"<b>{money(k['monthly'])}</b>"),
        (t("Forme (6)", "Form (6)"), form),
    ]
    body = (f"<h1>{t('Relevé de rente de retraite', 'Retirement pension statement')}</h1>"
            f"<p>{t('Régime de retraite des employés salariés de Ferronnerie Val-Brume inc. (FICTIF)', 'Pension Plan for the Salaried Employees of Ferronnerie Val-Brume inc. (FICTIONAL)')}</p>"
            "<table>" + "".join(f"<tr><th>{a}</th><td>{b}</td></tr>" for a, b in rows) + "</table>"
            f"<p style='font-size:12px'>{t('Les numéros renvoient aux articles du texte du régime. Loi sur les régimes complémentaires de retraite (RLRQ c R-15.1), art. 71, 72, 87. MGA et plafond : Agence du revenu du Canada.', 'Numbers refer to sections of the plan text. Supplemental Pension Plans Act (CQLR c R-15.1), ss. 71, 72, 87. YMPE and limit: Canada Revenue Agency.')}</p>"
            f"<p style='font-size:12px'>SAGIR-R {html.escape(c.get('legacy_no') or '-')} · {t('Demande', 'Request')} #{c['id']}</p>")
    return page("Statement", body)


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
        return {k: v[0] for k, v in parse_qs(raw.decode()).items()}

    def do_GET(self):
        p = urlparse(self.path).path.rstrip("/") or "/"
        parts = p.strip("/").split("/")
        if p == "/health":
            return self.out(200, {"ok": True})
        if p == "/report/cases":
            ids = [r["id"] for r in db().execute("SELECT id FROM cases ORDER BY id")]
            return self.out(200, [get(i) for i in ids])
        if p == "/":
            rs = db().execute("SELECT id, source, sender, state, route, failed, legacy_no, run_id, updated FROM cases ORDER BY id DESC LIMIT 300").fetchall()
            body = ("<h1>Desk: all cases</h1><p><a href='/queue'>Reviewer's queue</a></p><div class='wrap'><table><tr><th>#</th>"
                    "<th>source</th><th>from</th><th>state</th><th>route</th><th>old system</th><th>run</th><th>updated</th></tr>")
            for r in rs:
                st = f"<span class='failed'>failed at {r['state']}</span> <form method='post' action='/cases/{r['id']}/redrive' style='display:inline'><button>re-drive</button></form>" if r["failed"] else r["state"]
                body += (f"<tr><td><a href='/queue/{r['id']}'>{r['id']}</a></td><td>{r['source']}</td><td>{html.escape(r['sender'] or '')}</td>"
                         f"<td>{st}</td><td><span class='tag {r['route'] or ''}'>{r['route'] or ''}</span></td>"
                         f"<td>{r['legacy_no'] or ''}</td><td>{html.escape(r['run_id'] or '')}</td><td>{r['updated']}</td></tr>")
            return self.html(200, "Desk", body + "</table></div>")
        if p == "/queue":
            rs = db().execute("SELECT id, sender, reasons FROM cases WHERE state='in_review' ORDER BY id").fetchall()
            body = "<h1>Reviewer's queue</h1><p><a href='/'>All cases</a></p>" + ("".join(
                f"<div class='card'><b><a href='/queue/{r['id']}'>Case #{r['id']}</a></b> · {html.escape(r['sender'] or '')}<ul>"
                + "".join(f"<li>{html.escape(x)}</li>" for x in json.loads(r["reasons"] or "[]")) + "</ul></div>" for r in rs)
                or "<p>Nothing waits.</p>")
            return self.html(200, "Queue", body)
        if len(parts) == 2 and parts[0] == "queue" and parts[1].isdigit():
            c = get(int(parts[1]))
            if not c:
                return self.html(404, "Not found", "<p>No such case.</p>")
            act = ("<form method='post' action='/queue/{0}/decide'><p>Note: <input name='note' size='50'></p>"
                   "<button name='decision' value='approve'>Approve: enter and send</button> "
                   "<button name='decision' value='reject'>Reject: answer by hand</button></form>").format(c["id"]) \
                if c["state"] == "in_review" else f"<p>State: {c['state']}{' (failed: ' + html.escape(c['last_error'] or '') + ')' if c['failed'] else ''}</p>"
            stm = f"<p><a href='/cases/{c['id']}/statement'>Statement as it would be sent</a></p>" if c["calc"] else ""
            body = (f"<h1>Case #{c['id']}</h1><p><a href='/queue'>Queue</a> · <a href='/'>All cases</a></p>"
                    "<div class='card'><b>Why it needs a person</b><ul>" + "".join(f"<li>{html.escape(x)}</li>" for x in c["reasons"] or []) + "</ul></div>"
                    f"<div class='card'><b>Request ({c['source']}, {html.escape(c['sender'] or '')})</b><pre>{html.escape(c['model_text'] or json.dumps(c['form_fields'], ensure_ascii=False, indent=1))}</pre></div>"
                    f"<div class='card'><b>Fields read</b><pre>{html.escape(json.dumps(c['extracted'], indent=1, ensure_ascii=False))}</pre></div>"
                    f"<div class='card'><b>Record in the old system (read through its screens)</b><pre>{html.escape(json.dumps(c['member'], indent=1, ensure_ascii=False))}</pre></div>"
                    f"<div class='card'><b>Calculation</b>{stm}<pre>{html.escape(json.dumps(c['calc'], indent=1))}</pre></div><div class='card'>{act}</div>")
            return self.html(200, f"Case {c['id']}", body)
        if len(parts) == 3 and parts[0] == "cases" and parts[2] == "statement":
            c = get(int(parts[1]))
            if not c or not c["calc"] or not c["member"]:
                return self.html(404, "Not found", "<p>No statement.</p>")
            return self.out(200, statement(c), "text/html")
        if len(parts) == 3 and parts[0] == "cases" and parts[2] == "mail":
            c = get(int(parts[1]))
            fr = c["member"].get("lang") == "fr"
            return self.out(200, {
                "case_id": c["id"], "to": c["member"]["email"], "filename": f"statement-{c['id']}.pdf",
                "statement_url": f"{SELF}/cases/{c['id']}/statement",
                "subject": "Votre relevé de rente de retraite" if fr else "Your retirement pension statement",
                "text": ("Bonjour,\n\nVous trouverez ci-joint votre relevé de rente de retraite.\n\nRégime FICTIF, démonstration logicielle."
                         if fr else "Hello,\n\nYour retirement pension statement is attached.\n\nFICTIONAL plan, software demonstration.")})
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
        if p == "/reconcile/queue":
            ok, rep = reconcile_queue()
            return self.out(200 if ok else 409, {"ok": ok, **rep})
        if len(parts) == 3 and parts[0] == "queue" and parts[2] == "decide":
            return self.decide(int(parts[1]), b)
        if len(parts) != 3 or parts[0] != "cases" or not parts[1].isdigit():
            return self.out(404, {"error": "not found"})
        cid, step = int(parts[1]), parts[2]
        c = get(cid)
        if not c:
            return self.out(404, {"error": "no such case"})
        with LOCK:
            if step == "start":
                con = update(cid, execution_id=str(b.get("execution_id")))
                event(con, cid, "pass_started", {"execution": b.get("execution_id"), "from": c["next_step"]})
            elif step == "read":
                if b.get("fields"):     # the model sometimes writes "null" as a string; a string is not a fact
                    b["fields"] = {k: (None if isinstance(v, str) and v.strip().lower() in ("", "null", "none", "n/a") else v)
                                   for k, v in b["fields"].items()}
                fields = form_to_fields(c["form_fields"]) if c["source"] == "form" else b.get("fields")
                if c["source"] == "form" and b.get("fields"):        # the model read the comment box only
                    fields["member_questions"] = b["fields"].get("member_questions")
                    fields["notes"] = b["fields"].get("notes")
                con = update(cid, extracted=fields, state="read", failed=0)
                event(con, cid, "read", {"by": "model" if b.get("fields") else "form"})
            elif step == "member":
                member = b.get("body") if int(b.get("status") or 0) == 200 else None
                con = update(cid, member=member, state="looked_up", failed=0)
                event(con, cid, "looked_up", {"status": b.get("status")})
            elif step == "assess":
                route, reasons, k = calc.assess(c["extracted"], c["member"], date.fromisoformat(c["received"][:10]),
                                                c["source"], c["sender"],
                                                c["model_text"] if c["source"] == "email" else None)
                con = update(cid, route=route, reasons=reasons, calc=k, state="assessed", failed=0)
                event(con, cid, "assessed", route)
            elif step == "queue":
                con = update(cid, resume_url=b["resume_url"], state="in_review", failed=0, last_error=None)
                event(con, cid, "queued")
            elif step == "entered":
                con = update(cid, legacy_no=b.get("legacy_no"), state="entered", failed=0)
                event(con, cid, "entered", b)
            elif step == "sent":
                con = update(cid, state="sent", failed=0)
                event(con, cid, "sent", b)
            elif step == "redrive":
                return self.redrive(c)
            else:
                return self.out(404, {"error": "unknown step"})
            con.commit()
        return self.out(200, get(cid))

    def intake(self, b):
        source = b.get("source") or "email"
        sender = address(b.get("sender"))
        rid = (b.get("message_id") or "").strip() or fingerprint(source, sender, b.get("subject"),
                                                                  b.get("text") or json.dumps(b.get("form_fields"), sort_keys=True))
        uid = b.get("mailbox_uid")
        with LOCK:
            con = db()
            r = con.execute("SELECT id, state, failed FROM cases WHERE request_id=?", (rid,)).fetchone()
            if r:
                cid = r["id"]
                if uid is not None:
                    con.execute("INSERT OR IGNORE INTO messages VALUES (?,?,?,?)", (int(uid), cid, rid, now()))
                # A duplicate stops only a case that is past intake and not failed; a stalled one is resumed.
                stalled = r["state"] == "received" or r["failed"]
                event(con, cid, "duplicate_received", {"resumed": bool(stalled), "uid": uid})
                con.commit()
                return self.out(200, {"case_id": cid, "action": "process" if stalled else "stop", "duplicate": True})
            cur = con.execute(
                "INSERT INTO cases (request_id, run_id, source, sender, subject, text, form_fields, received, state, created, updated)"
                " VALUES (?,?,?,?,?,?,?,?,?,?,?)",
                (rid, current_run(), source, sender, b.get("subject"), b.get("text"),
                 json.dumps(b.get("form_fields"), ensure_ascii=False) if b.get("form_fields") else None,
                 date.today().isoformat(), "received", now(), now()))
            cid = cur.lastrowid
            if uid is not None:
                con.execute("INSERT OR IGNORE INTO messages VALUES (?,?,?,?)", (int(uid), cid, rid, now()))
            event(con, cid, "received", source)
            con.commit()
        return self.out(201, {"case_id": cid, "action": "process", "duplicate": False})

    def error(self, b):
        ex = str(b.get("execution_id") or "")
        with LOCK:
            con = db()
            r = con.execute("SELECT id FROM cases WHERE execution_id=? AND execution_id != ''", (ex,)).fetchone()
            msg = f"{b.get('node')}: {b.get('message')}"
            if r:
                con.execute("UPDATE cases SET failed=1, last_error=?, updated=? WHERE id=?", (msg, now(), r["id"]))
            event(con, r["id"] if r else 0, "failed", b)
            con.commit()
        return self.out(200, {"case_id": r["id"] if r else None, "marked_failed": bool(r)})

    def redrive(self, c):
        if c["state"] in DONE:
            return self.out(409, {"error": f"case {c['id']} is {c['state']}"})
        if c["state"] == "in_review" and not c["failed"]:
            return self.out(409, {"error": "waiting for the reviewer; nothing to re-drive"})
        con = update(c["id"], failed=0, last_error=None,
                     state="assessed" if c["state"] == "in_review" else c["state"])   # an orphaned review is queued again
        event(con, c["id"], "redriven", {"from": c["state"]})
        con.commit()
        hook(c["id"])
        if "json" in (self.headers.get("Accept") or "") or "json" in (self.headers.get("Content-Type") or ""):
            return self.out(202, {"case_id": c["id"], "redriven": True})
        return self.html(200, "Re-driven", f"<p>Case #{c['id']} re-driven from '{c['state']}'. <a href='/'>All cases</a></p>")

    def decide(self, cid, b):
        c = get(cid)
        if not c or c["state"] != "in_review":
            return self.html(409, "Not waiting", f"<p>Case #{cid} is not waiting for a decision.</p>")
        decision = {"decision": b.get("decision"), "note": b.get("note", ""), "at": now()}
        approved = decision["decision"] == "approve"
        if approved and not c["calc"]:
            return self.html(409, "Cannot approve", "<p>This case has no calculation; it can only be answered by hand.</p>")
        con = update(cid, decision=decision, state="approved" if approved else "closed")
        event(con, cid, "decided", decision)
        con.commit()
        path = c["resume_url"].split("/", 3)[3]
        urllib.request.urlopen(urllib.request.Request(f"{N8N}/{path}", data=json.dumps(decision).encode(),
                                                      headers={"Content-Type": "application/json"}), timeout=30).read()
        return self.html(200, "Decided", f"<p>Case #{cid}: {html.escape(decision['decision'])}. <a href='/queue'>Queue</a></p>")


if __name__ == "__main__":
    init()
    threading.Thread(target=reconcile_queue_at_start, daemon=True).start()
    ThreadingHTTPServer(("0.0.0.0", int(os.environ.get("PORT", "8080"))), H).serve_forever()
