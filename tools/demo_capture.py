"""The demo capture in docs/demo/: (a) a retirement by form, straight through to its statement and the mailed PDF;
(b) a termination by form, the reviewer's queue, the approval and the statement. Invented members only.

It runs in the robot's image (Chromium and Playwright) on the stack's internal network, on a stack started empty,
and writes the stills, the two videos (Playwright's own recording), the two PDFs (taken from the local mail
catcher) and a log into /out:

    docker compose run --rm --no-deps --user "$(id -u):$(id -g)" -e HOME=/tmp \
      -v "$PWD/tools:/demo:ro" -v "$PWD/data/runtime/demo:/out" \
      -v "$ST_CONFIG/reviewer_password:/run/reviewer_password:ro" bot python3 -u /demo/demo_capture.py

The two forms carry no comment, so they make no model call.
"""
import email, imaplib, os, sys, time
from playwright.sync_api import sync_playwright

OUT = "/out"
N8N, DESK = "http://n8n:5678", "http://desk:8090"
PW = open("/run/reviewer_password").read().strip()
SIZE = {"width": 1280, "height": 800}
RET = ["VB100034", "Alain", "Leblanc", "1964-09-18", "2027-01-01", "no / non", "", "", "alain.leblanc.34@members.example.test", "Français", ""]
TERM = ["VB100003", "Luc", "Gagné", "1975-02-04", "2026-11-20", "yes / oui", "Isabelle Ouellet", "1970-05-28",
        "luc.gagne.3@members.example.test", "English", ""]
log = []


def note(s):
    log.append(f"{time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime())} {s}")
    print(log[-1], flush=True)


def fill(page, path, values, shot):
    for _ in range(20):                       # the form is served once n8n has registered it
        page.goto(f"{N8N}/form/{path}", wait_until="domcontentloaded")
        if page.locator("#field-0").count():
            break
        page.wait_for_timeout(3000)
    page.wait_for_selector("#field-0")
    for i, v in enumerate(values):
        if not v:
            continue
        el = page.locator(f"#field-{i}")
        if el.evaluate("e => e.tagName") == "SELECT":
            el.select_option(v)
        elif el.get_attribute("type") == "date":
            el.fill(v)
        else:
            el.click(); el.type(v, delay=25)
    page.wait_for_timeout(600)
    if shot:
        page.screenshot(path=f"{OUT}/{shot}", full_page=True)
    page.locator("#submit-btn").click()
    page.wait_for_timeout(2500)


def wait_state(page, cid, want, timeout=180):
    t0 = time.time()
    while time.time() - t0 < timeout:
        page.goto(f"{DESK}/")
        row = page.locator(f"tr:has(td:first-child a[href='/queue/{cid}'])")
        if row.count() and want in row.inner_text():
            return row.inner_text()
        page.wait_for_timeout(3000)
    sys.exit(f"case {cid} did not reach {want}")


def pdf_for(addr, name):
    m = imaplib.IMAP4("mail", 3143); m.login(addr, "local-test"); m.select("INBOX")
    _, ids = m.search(None, "ALL")
    for i in reversed(ids[0].split()):
        _, d = m.fetch(i, "(RFC822)")
        for part in email.message_from_bytes(d[0][1]).walk():
            if part.get_content_type() == "application/pdf":
                open(f"{OUT}/{name}", "wb").write(part.get_payload(decode=True)); m.logout(); return True
    m.logout(); return False


with sync_playwright() as p:
    b = p.chromium.launch(slow_mo=120)
    # (a) retirement
    ctx = b.new_context(viewport=SIZE, record_video_dir=f"{OUT}/video-a", record_video_size=SIZE,
                        http_credentials={"username": "reviewer", "password": PW})
    pg = ctx.new_page(); note("a: retirement form")
    fill(pg, "retirement-request", RET, "1-retirement-form.png")
    note("a: submitted; waiting for sent"); row = wait_state(pg, 1, "sent"); note(f"a: {row.split()[:6]}")
    pg.wait_for_timeout(800); pg.screenshot(path=f"{OUT}/2-desk-retirement-sent.png", full_page=True)
    pg.goto(f"{DESK}/cases/1/statement"); pg.wait_for_timeout(1500)
    pg.screenshot(path=f"{OUT}/3-retirement-statement.png", full_page=True); pg.wait_for_timeout(1500)
    ctx.close(); note("a: video closed")
    # (b) termination
    ctx = b.new_context(viewport=SIZE, record_video_dir=f"{OUT}/video-b", record_video_size=SIZE,
                        http_credentials={"username": "reviewer", "password": PW})
    pg = ctx.new_page(); note("b: termination form")
    fill(pg, "termination-request", TERM, None)
    note("b: submitted; waiting for review"); wait_state(pg, 2, "in_review")
    pg.goto(f"{DESK}/queue"); pg.wait_for_timeout(1200); pg.screenshot(path=f"{OUT}/4-reviewer-queue.png", full_page=True)
    pg.goto(f"{DESK}/queue/2"); pg.wait_for_timeout(1500)
    pg.locator("input[name=note]").type("Demo: checked against the record.", delay=25)
    pg.locator("button[value=approve]").scroll_into_view_if_needed(); pg.wait_for_timeout(800)
    pg.screenshot(path=f"{OUT}/5-reviewer-approve.png")
    pg.locator("button[value=approve]").click(); note("b: approved"); pg.wait_for_timeout(2000)
    row = wait_state(pg, 2, "sent"); note(f"b: {row.split()[:6]}")
    pg.goto(f"{DESK}/cases/2/statement"); pg.wait_for_timeout(1500)
    pg.screenshot(path=f"{OUT}/6-termination-statement.png", full_page=True); pg.wait_for_timeout(1500)
    ctx.close(); note("b: video closed")
    b.close()
time.sleep(5)
note(f"pdf a: {pdf_for(RET[8], 'statement-retirement.pdf')}")
note(f"pdf b: {pdf_for(TERM[8], 'statement-termination.pdf')}")
open(f"{OUT}/capture-log.txt", "w").write("\n".join(log) + "\n")
