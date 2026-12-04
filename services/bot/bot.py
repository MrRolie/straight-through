"""The screen robot: operates ENCLUME (the old system) through its screens.

- GET  /member/<no>   log in, read the member screen, the year-end screen (the years whose earnings are final,
                      read first), the earnings screen, the employment screen and the register of benefit
                      records (F11: early benefits, seizures, transfers and partitions, transfers in, purchases of
                      service; `records` is null unless the whole register was read)
- POST /case          enter a benefit case; first searches by external reference,
                      so a rerun returns the existing case instead of entering twice
- GET  /member/<no>/status   the member's current status and its history (screen 01)
- POST /status        set the member's status (screen 05), resting on a benefit file: reads the status first, so a
                      change on the same file already there is never made twice; then reads it back
- POST /status/cancel cancel the change resting on a benefit file (screen 06), back to the status it replaced: reads
                      first, so a file with no change standing is left as it is; then reads it back
- POST /pdf           print a statement page to PDF

One robot, one browser session: requests are served one at a time.
"""
import json
import os
import re
import time
from datetime import date
from http.server import BaseHTTPRequestHandler, HTTPServer

from playwright.sync_api import sync_playwright

LEGACY = os.environ.get("LEGACY_URL", "http://legacy:8080").rstrip("/")
USER = os.environ.get("LEGACY_USER", "DESKBOT")
PASSWORD = os.environ.get("LEGACY_PASSWORD", "local-test")
SHOTS = os.environ.get("SHOTS_DIR", "/shots")
TRIES = 4

pw = sync_playwright().start()
browser = pw.chromium.launch()
ctx = browser.new_context()
page = ctx.new_page()


class Busy(Exception):
    pass


def iso(ddmmyyyy):
    return f"{ddmmyyyy[4:8]}-{ddmmyyyy[2:4]}-{ddmmyyyy[0:2]}" if ddmmyyyy else None


def money(s):
    """The old system's amount text, '88 100,00', as a number."""
    return float(s.replace("\u00a0", "").replace(" ", "").replace(",", "."))


def goto(url):
    """Load one screen: a GET, which changes nothing on the old system. A "system busy" answer is this screen's own,
    so the same screen is loaded again after the back-off (0.5, 1, 2 s), up to TRIES loads, before the operation is
    given up as busy (Busy, then `retrying` starts it again from its first screen). Restarting the whole read on any
    busy screen, as before version 2.12, gave up on 55 lookups in 20,000 at the old system's 5%; this, on none
    (docs/measurements/robot-busy-20261203.md). A POST (the entry's submit and confirm) is never sent here, so it is
    never sent again on a busy answer."""
    for i in range(TRIES):
        if i:
            time.sleep(0.5 * 2 ** (i - 1))
        page.goto(url)
        if "/login" in page.url:
            page.fill("input[name=USERID]", USER)
            page.fill("input[name=PASSWD]", PASSWORD)
            page.click("input[type=submit]")
            if "ERR 001" in page.content():
                raise RuntimeError("old system refused the robot's login")
            page.goto(url)
        if "SYS-503" not in page.content():
            return
    raise Busy()


def retrying(fn, *a):
    for i in range(TRIES):
        try:
            return fn(*a)
        except Busy:
            time.sleep(0.5 * 2 ** i)
    raise RuntimeError(f"old system busy after {TRIES} tries")


def screen_table(sel):
    return [[c.inner_text().strip() for c in r.query_selector_all("td")] for r in page.query_selector_all(f"{sel} tr")]


def read_member(no):
    goto(f"{LEGACY}/mbr?MBRNO={no}")
    if "ERR 004" in page.content():
        return None
    f = {k: v for k, v in screen_table("#mbr")}
    # F10: the years whose earnings are final (plan 2.4, R30 as chosen on R36: a year is an estimate until this mark;
    # the payroll's year-end file posted, or a year closed before the record begins, with no last-pay date: "-"). A
    # bonus is shown apart: it is not base salary (plan 2.3), so it is carried, never added. Read BEFORE the earnings
    # screen: a year posted between the two reads then shows its final figure on F8 without a mark (an estimate the
    # recompute confirms), never a mark over an older figure; the desk also checks the two figures agree.
    goto(f"{LEGACY}/mbr/cloture?MBRNO={no}")
    year_end = {}
    for row in screen_table("#cloture")[1:]:
        if len(row) != 5 or row[4] != "DEFINITIF":
            raise RuntimeError(f"the year-end screen shows an unexpected row: {row}")
        year_end[row[0]] = {"base_paid": money(row[1]), "bonus": money(row[2]),
                            "last_pay": None if row[3] == "-" else iso(row[3]), "final": True}
    goto(f"{LEGACY}/mbr/gains?MBRNO={no}")
    earnings = {}
    for y, amt in screen_table("#gains")[1:]:
        earnings[y] = money(amt)
    spouse = None if f["CONJOINT"] == "*AUCUN*" else {"name": f["CONJOINT"].title(), "dob": iso(f["DATE NAISS CONJ"])}
    goto(f"{LEGACY}/mbr/emploi?MBRNO={no}")
    e = {k: v for k, v in screen_table("#emploi")}
    if e.get("STATUT") not in ("ACTIF", "TERMINE") or (e["STATUT"] == "TERMINE") != bool(e.get("DERNIER JOUR EMPLOI (JJMMAAAA)")):
        raise RuntimeError(f"the employment screen shows an unexpected record: {e}")
    last_day = iso(e["DERNIER JOUR EMPLOI (JJMMAAAA)"]) if e["STATUT"] == "TERMINE" else None
    records, note = read_register_screen(no)
    return {"member_no": f["NO PARTICIPANT"], "given": f["PRENOM"].title(), "surname": f["NOM"].title(),
            "sex": f["SEXE"], "dob": iso(f["DATE NAISS (JJMMAAAA)"]), "joined": iso(f["DATE ADHESION (JJMMAAAA)"]),
            "lang": f["LANGUE"].lower(), "email": f["COURRIEL"], "spouse": spouse, "earnings": earnings,
            "employment_last_day": last_day, "year_end": year_end, "records": records, "records_note": note}


# F11's codes and their labels, as the old system shows them (r. 6 s. 58(5)(b), (g); FICTIONAL).
REGISTER = {"PA": "PRESTATION ANTICIPEE", "SA": "SAISIE DE DROITS", "CE": "CESSION DE DROITS ENTRE CONJOINTS",
            "PT": "PARTAGE DE DROITS ENTRE CONJOINTS", "TR": "TRANSFERT RECU AU REGIME", "RS": "RACHAT DE SERVICE PASSE"}
REGISTER_HEAD = ["CODE", "LIBELLE", "DATE (JJMMAAAA)", "MONTANT ($)"]


def read_register_screen(no):
    """F11 for member `no`, read now: (records, None) or (None, why). Read with the record (read_member) and again
    just before a case's statement is mailed (GET /member/<no>/register; R90: every kind since 2026-12-03)."""
    goto(f"{LEGACY}/mbr/inscr?MBRNO={no}")
    if "ERR 004" in page.content():
        return None, f"the old system knows no member {no} (ERR 004)"
    return read_register(screen_table("#inscr"), page.content(), no)


def read_register(rows, content, no):
    """F11, the register of benefit records (the author's choice of 2026-12-02 from the project's proposed options): (records, None) when the whole
    register was read, [] meaning none; (None, why) otherwise. "None" is only ever the register's own total of 0 with
    its AUCUNE INSCRIPTION line, on the screen of the member asked for: a screen not loaded, another member's screen,
    a table missing, a total that does not count the rows read, or a row the robot cannot read is not "none".
    "In full" means as far as the old system's own total says: the count catches the robot's misreading of the screen,
    not a register the old system itself holds incompletely, and a register spread over pages would need its own
    reading before a real system is connected (docs/termination.md section 11.1)."""
    if "ERR 060" in content:
        return None, "the register is not loaded on the old system (ERR 060)"
    shown = re.search(r'id="inscrmbr">NO PARTICIPANT ([A-Z0-9]+)<', content)
    if not shown or shown.group(1) != no:
        return None, f"the register screen does not show member {no} ({shown.group(1) if shown else 'no member number'})"
    if not rows or rows[0] != REGISTER_HEAD:
        return None, "the register screen shows no register table"
    total = rows[-1] if len(rows) >= 2 else None
    if not total or len(total) != 4 or total[0] != "TOTAL" or not total[1].isdigit():
        return None, "the register screen shows no total line"
    body = rows[1:-1]
    if int(total[1]) != len(body):
        return None, f"the register's total says {total[1]}, the robot read {len(body)} entries"
    if not body and "AUCUNE INSCRIPTION" not in content:
        return None, "the register shows a total of 0 without its AUCUNE INSCRIPTION line"
    out = []
    for r in body:
        if len(r) != 4 or REGISTER.get(r[0]) != r[1] or len(r[2]) != 8 or not r[2].isdigit():
            return None, f"a register entry the robot cannot read: {r}"
        try:
            date(int(r[2][4:]), int(r[2][2:4]), int(r[2][:2]))
            amount = money(r[3])
        except ValueError:
            return None, f"a register entry the robot cannot read: {r}"
        out.append({"code": r[0], "label": r[1], "date": iso(r[2]), "amount": amount})
    return out, None


def find_case(ref):
    """The dossier entered under this reference, as the search screen shows it: (number, screen text)."""
    goto(f"{LEGACY}/dos/find?REF={ref}")
    el = page.query_selector("#dosno")
    if not el:
        return None, None
    return el.inner_text().strip(), page.query_selector("#result").inner_text()


STATUS_HEAD = ["SEQ", "STATUT", "DATE EFFET (JJMMAAAA)", "RENTE MENSUELLE ($)", "FORME", "DOSSIER",
               "DATE CHANGEMENT (JJMMAAAA)", "USAGER", "ANNULATION"]


def status_rows(rows):
    """A status table of screen 01 (current or history) as rows, or ValueError for a table the robot cannot read."""
    if not rows or rows[0] != STATUS_HEAD:
        raise RuntimeError("the member screen shows no status table")
    out = []
    for r in rows[1:]:
        if len(r) != 9 or not r[0].isdigit() or len(r[2]) != 8 or not r[2].isdigit() or r[8] not in ("O", "-"):
            raise RuntimeError(f"a status row the robot cannot read: {r}")
        out.append({"seq": int(r[0]), "status": r[1], "effective": iso(r[2]), "monthly": money(r[3]),
                    "form": None if r[4] == "-" else r[4], "file": None if r[5] == "-" else r[5],
                    "changed": iso(r[6]), "user": r[7], "cancels": r[8] == "O"})
    return out


def read_status(no):
    """Screen 01's status for member `no`: {"current": row, "history": [rows]}, or None for no such member. The
    current row must be the history's last, or the screen is not trusted."""
    goto(f"{LEGACY}/mbr?MBRNO={no}")
    if "ERR 004" in page.content():
        return None
    shown = {k: v for k, v in screen_table("#mbr")}.get("NO PARTICIPANT")
    if shown != no:
        raise RuntimeError(f"the member screen shows {shown}, not {no}")
    current, history = status_rows(screen_table("#statut")), status_rows(screen_table("#histo"))
    if len(current) != 1 or not history or current[0] != history[-1]:
        raise RuntimeError("the member screen's current status is not its history's last row")
    return {"member_no": no, "current": current[0], "history": history}


def status_matches(row, s):
    """A status row as read against the change asked: status, effective date, amount to the cent, form and file."""
    return (row["status"] == s["status"] and row["effective"] == s["effective"]
            and round(row["monthly"] * 100) == round(float(s["monthly"]) * 100)
            and (row["form"] or None) == (s.get("form") or None) and row["file"] == s["file"])


def on_file(history, file):
    """The changes resting on a benefit file that still stand: each cancellation (screen 06) undoes the latest one."""
    changes = [r for r in history if r["file"] == file and not r["cancels"]]
    undone = sum(1 for r in history if r["file"] == file and r["cancels"])
    return changes[:max(len(changes) - undone, 0)]


def update_status(s):
    """Screen 05: set member s["member_no"]'s status to s["status"] from s["effective"], with s["monthly"] and
    s["form"], resting on benefit file s["file"]. Idempotent by the file: the status is read first, and a change
    already resting on this file (a re-drive, or a confirm whose answer was lost after the write) is never entered
    again; one resting on it with other values is not ours to overwrite (ValueError). After a confirm the status is
    read back: the answer carries the row on the file and the current status, as the old system shows them now."""
    before = read_status(s["member_no"])
    if before is None:
        raise ValueError(f"the old system knows no member {s['member_no']} (ERR 004)")
    mine = on_file(before["history"], s["file"])
    if mine:
        if len(mine) > 1 or not status_matches(mine[0], s):
            raise ValueError(f"the status history already holds {len(mine)} change(s) on file {s['file']}, "
                             f"not the one asked: {mine}")
        return {"created": False, "row": mine[0], "read_back": before["current"], "history": before["history"]}
    y, m, d = s["effective"].split("-")
    goto(f"{LEGACY}/statut/new")
    for k, v in (("F21", s["member_no"]), ("F22", s["status"]), ("F23", f"{d}{m}{y}"),
                 ("F24", amount_text(float(s["monthly"]))), ("F25", s.get("form") or ""), ("F26", s["file"])):
        page.fill(f"input[name={k}]", v)
    page.click("input[type=submit]")
    errs = [e.inner_text() for e in page.query_selector_all(".err")]
    if errs:
        raise ValueError("; ".join(errs))
    page.fill("input[name=CONF]", "O")
    page.click("input[type=submit]")
    if "SYS-503" in page.content():
        raise Busy()                  # never sent again here: `retrying` starts over from the read above
    errs = [e.inner_text() for e in page.query_selector_all(".err")]
    if errs:
        raise ValueError("; ".join(errs))
    if not page.query_selector("#statno"):
        raise RuntimeError("no status number on the confirmation screen")
    after = read_status(s["member_no"])
    mine = on_file(after["history"], s["file"])
    if len(mine) != 1:
        raise RuntimeError(f"after the confirm the history holds {len(mine)} change(s) on file {s['file']}")
    return {"created": True, "row": mine[0], "read_back": after["current"], "history": after["history"]}


def cancel_status(s):
    """Screen 06: cancel the status change resting on benefit file s["file"] of member s["member_no"], back to the
    status it replaced (a case decided otherwise than approved, after its status was written: R92). Idempotent by the
    file: the status is read first, and a file with no change standing (never set, or already cancelled) is left as
    it is. A busy confirm is never sent again (`retrying` starts over from the read). Read back after the confirm:
    the answer carries the current status and the history, which must show no change standing on the file."""
    before = read_status(s["member_no"])
    if before is None:
        raise ValueError(f"the old system knows no member {s['member_no']} (ERR 004)")
    if not on_file(before["history"], s["file"]):
        return {"cancelled": False, "was_set": any(r["file"] == s["file"] for r in before["history"]),
                "standing": [], "read_back": before["current"], "history": before["history"]}
    goto(f"{LEGACY}/statut/annul")
    page.fill("input[name=F31]", s["member_no"])
    page.fill("input[name=F32]", s["file"])
    page.click("input[type=submit]")
    errs = [e.inner_text() for e in page.query_selector_all(".err")]
    if errs:
        raise ValueError("; ".join(errs))
    page.fill("input[name=CONF]", "O")
    page.click("input[type=submit]")
    if "SYS-503" in page.content():
        raise Busy()                  # never sent again here: `retrying` starts over from the read above
    errs = [e.inner_text() for e in page.query_selector_all(".err")]
    if errs:
        raise ValueError("; ".join(errs))
    if not page.query_selector("#statno"):
        raise RuntimeError("no status number on the cancellation's confirmation screen")
    after = read_status(s["member_no"])
    standing = on_file(after["history"], s["file"])
    if standing:
        raise RuntimeError(f"after the cancellation a change still stands on file {s['file']}: {standing}")
    return {"cancelled": True, "was_set": True, "standing": [], "read_back": after["current"],
            "history": after["history"]}


def amount_text(x):
    return f"{x:,.2f}".replace(",", " ").replace(".", ",")


def enter_case(c):
    amount = amount_text(c["monthly"])
    y, m, d = c["retirement_date"].split("-")
    existing, shown = find_case(c["ref"])
    if existing:
        # A rerun finds its own earlier entry. A dossier under this reference for another member, type, date or
        # amount is not ours: stop, never report it as entered.
        flat = " ".join(shown.split())
        ours = (existing.startswith(f"{c.get('type', 'R')}-") and f"PARTICIPANT {c['member_no']}" in flat
                and f"DATE {d}{m}{y}" in flat and f"RENTE {amount}" in flat)
        if not ours:
            raise ValueError(f"dossier {existing} already carries reference {c['ref']} but shows '{shown.strip()}'")
        return {"legacy_no": existing, "created": False}
    goto(f"{LEGACY}/dos/new")
    for k, v in (("F01", c["member_no"]), ("F02", c.get("type", "R")), ("F03", f"{d}{m}{y}"),
                 ("F04", c["form"]), ("F05", amount), ("F06", c["ref"])):
        page.fill(f"input[name={k}]", v)
    page.click("input[type=submit]")
    errs = [e.inner_text() for e in page.query_selector_all(".err")]
    if errs:
        raise ValueError("; ".join(errs))
    page.fill("input[name=CONF]", "O")
    page.click("input[type=submit]")
    if "SYS-503" in page.content():
        raise Busy()
    el = page.query_selector("#dosno")
    if not el:
        raise RuntimeError("no case number on the confirmation screen")
    no = el.inner_text().strip()
    os.makedirs(SHOTS, exist_ok=True)
    page.screenshot(path=os.path.join(SHOTS, f"{re.sub(r'[^A-Za-z0-9_-]', '_', c['ref'])}.png"))
    return {"legacy_no": no, "created": True}


class H(BaseHTTPRequestHandler):
    def log_message(self, fmt, *args):
        pass

    def out(self, status, obj):
        data = json.dumps(obj, ensure_ascii=False).encode()
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def do_GET(self):
        if self.path == "/health":
            return self.out(200, {"ok": True})
        st = re.fullmatch(r"/member/([A-Za-z0-9]+)/status", self.path)
        if st:                          # the status and its history, as screen 01 shows them now
            try:
                r = retrying(read_status, st.group(1).upper())
            except Exception as e:
                return self.out(502, {"error": str(e)})
            return self.out(200 if r else 404, r or {"error": "member not found", "member_no": st.group(1)})
        reg = re.fullmatch(r"/member/([A-Za-z0-9]+)/register", self.path)
        if reg:                         # F11 read again, just before a case's statement is mailed (R90)
            no = reg.group(1).upper()
            try:
                records, note = retrying(read_register_screen, no)
            except Exception as e:
                return self.out(502, {"error": str(e)})
            return self.out(200, {"member_no": no, "records": records, "records_note": note})
        m = re.fullmatch(r"/member/([A-Za-z0-9]+)", self.path)
        if not m:
            return self.out(404, {"error": "not found"})
        try:
            r = retrying(read_member, m.group(1).upper())
        except Exception as e:  # the workflow's retry and error path take it from here
            return self.out(502, {"error": str(e)})
        return self.out(200 if r else 404, r or {"error": "member not found", "member_no": m.group(1)})

    def do_POST(self):
        n = int(self.headers.get("Content-Length") or 0)
        b = json.loads(self.rfile.read(n) or b"{}")
        try:
            if self.path == "/case":
                return self.out(200, retrying(enter_case, b))
            if self.path == "/status":
                return self.out(200, retrying(update_status, b))
            if self.path == "/status/cancel":
                return self.out(200, retrying(cancel_status, b))
            if self.path == "/pdf":
                p = ctx.new_page()
                p.goto(b["url"])
                pdf = p.pdf(format="Letter", print_background=True)
                p.close()
                self.send_response(200)
                self.send_header("Content-Type", "application/pdf")
                self.send_header("Content-Disposition", f"attachment; filename=\"{b.get('filename', 'statement.pdf')}\"")
                self.send_header("Content-Length", str(len(pdf)))
                self.end_headers()
                self.wfile.write(pdf)
                return
        except ValueError as e:
            return self.out(422, {"error": str(e)})
        except Exception as e:
            return self.out(502, {"error": str(e)})
        self.out(404, {"error": "not found"})


if __name__ == "__main__":
    HTTPServer(("0.0.0.0", int(os.environ.get("PORT", "8080"))), H).serve_forever()
