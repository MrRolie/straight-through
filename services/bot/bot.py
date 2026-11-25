"""The screen robot: operates SAGIR-R (the old system) through its screens.

- GET  /member/<no>   log in, read the member screen and the earnings screen
- POST /case          enter a benefit case; first searches by external reference,
                      so a rerun returns the existing case instead of entering twice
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


def goto(url):
    page.goto(url)
    if "/login" in page.url:
        page.fill("input[name=USERID]", USER)
        page.fill("input[name=PASSWD]", PASSWORD)
        page.click("input[type=submit]")
        if "ERR 001" in page.content():
            raise RuntimeError("old system refused the robot's login")
        page.goto(url)
    if "SYS-503" in page.content():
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
    goto(f"{LEGACY}/mbr/gains?MBRNO={no}")
    earnings = {}
    for y, amt in screen_table("#gains")[1:]:
        earnings[y] = float(amt.replace(" ", "").replace(" ", "").replace(",", "."))
    spouse = None if f["CONJOINT"] == "*AUCUN*" else {"name": f["CONJOINT"].title(), "dob": iso(f["DATE NAISS CONJ"])}
    return {"member_no": f["NO PARTICIPANT"], "given": f["PRENOM"].title(), "surname": f["NOM"].title(),
            "sex": f["SEXE"], "dob": iso(f["DATE NAISS (JJMMAAAA)"]), "joined": iso(f["DATE ADHESION (JJMMAAAA)"]),
            "lang": f["LANGUE"].lower(), "email": f["COURRIEL"], "spouse": spouse, "earnings": earnings}


def find_case(ref):
    goto(f"{LEGACY}/dos/find?REF={ref}")
    el = page.query_selector("#dosno")
    return el.inner_text().strip() if el else None


def enter_case(c):
    existing = find_case(c["ref"])
    if existing:
        return {"legacy_no": existing, "created": False}
    goto(f"{LEGACY}/dos/new")
    y, m, d = c["retirement_date"].split("-")
    amount = f"{c['monthly']:,.2f}".replace(",", " ").replace(".", ",")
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
