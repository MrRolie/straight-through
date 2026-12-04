"""Measure the running desk on the labelled set. Runs inside the stack's internal network:

    docker compose run --rm tools python -I harness/run.py --split heldout3 --n 60
    docker compose run --rm tools python -I harness/run.py --split heldout2 --rescore <run id>

1. Marks an evaluation run on the desk, so every model call is counted under its id.
2. Sends each request as it would arrive: email to the desk mailbox (with a Message-ID that
   names the request), or the web form posted to n8n. A web form identical to one already
   submitted is a duplicate to the desk; it is skipped and counted, never forced through.
3. Waits until each case is sent, waiting for a reviewer, closed or failed. No reviewer acts.
4. Scores against the generator's truth and the separate calculator (verify/oracle.py), runs
   every reconciliation, prices the run from the cost ledger, and writes a report.
5. Reads each member's status in the old system from its screens (through the robot) and compares
   it, case by case, with the separate calculator's expected status (verify/status.py, R92): a
   case sent must show exactly one change on its benefit file, equal to it; a case routed to a
   person must have changed nothing.

`--rescore` scores a run already made, from the desk's records, without sending anything.

Exit status is non-zero when the run cannot be trusted: a reconciliation fails, a case is
lost, failed or stalled.
"""
import argparse
import json
import os
import smtplib
import sys
import time
import urllib.error
import urllib.request
import uuid
from collections import Counter, defaultdict
from datetime import date, datetime, timezone
from decimal import ROUND_HALF_UP, Decimal
from email.message import EmailMessage
from zoneinfo import ZoneInfo

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "verify"))
import oracle  # noqa: E402  (the separate calculator; shares no code with the desk)
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "tools"))
sys.path.append(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "labelled"))

DESK, N8N, BOT = "http://desk:8080", "http://n8n:5678", "http://bot:8080"
LEDGER = os.environ.get("LEDGER", "/ledger/ledger.jsonl")
SPLITS = ["tune", "heldout", "heldout2", "heldout3", "heldout4", "heldout5", "heldout6", "heldout7",
          "term_tune", "term_heldout", "term_heldout2", "hard_dates", "term_heldout3", "term_ask", "term_heldout4",
          "heldout8"]
FIELDS = ["request_type", "member_no", "surname", "date_of_birth", "requested_retirement_date", "termination_date",
          "has_spouse", "has_question", "language"]
TFORM_ORDER = ["member_no", "given_name", "surname", "date_of_birth", "termination_date", "spouse", "spouse_name",
               "spouse_date_of_birth", "email", "language", "comments"]
FORM_ORDER = ["member_no", "given_name", "surname", "date_of_birth", "retirement_date", "spouse", "spouse_name",
              "spouse_date_of_birth", "email", "language", "comments"]
STALL_MINUTES = 10


def _verify_status():
    """verify/status.py, the separate calculator's status table (R92), loaded under a name of its own."""
    import importlib.util
    spec = importlib.util.spec_from_file_location("verify_status", os.path.join(
        os.path.dirname(os.path.abspath(__file__)), "..", "verify", "status.py"))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


VSTATUS = _verify_status()


def send_day(instant=None):
    """The day a request is sent, as the desk dates its receipt: the calendar date in Québec (docs/termination.md
    12.3, R27), never the UTC date. The harness's own conversion: it shares no code with the desk."""
    return (instant or datetime.now(timezone.utc)).astimezone(ZoneInfo("America/Toronto")).date()


SETTLE_TIMEOUT = 180       # seconds a run waits for cases still settling into n8n's Wait (version 3.1)


def reconcile_queue(ask=None, timeout=SETTLE_TIMEOUT, sleep=time.sleep, clock=time.time):
    """POST /reconcile/queue, asked again every 5 s while its only fault is cases still settling (queued at the desk,
    their n8n run not yet waiting). A trusted run needs none settling at its end: at the timeout the last answer stands,
    and its 409 fails the run. A case orphaned, or a run with no case, answers at once. (status, body)."""
    ask, t0 = ask or call, clock()
    while True:
        st, body = ask("POST", f"{DESK}/reconcile/queue")
        b = body if isinstance(body, dict) else {}
        if st == 200 or not b.get("settling") or b.get("cases_without_run") or b.get("runs_without_case") \
                or clock() - t0 >= timeout:
            return st, body
        sleep(5)


def call(method, url, body=None):
    data = json.dumps(body).encode() if body is not None else None
    req = urllib.request.Request(url, data=data, method=method, headers={"Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=60) as r:
            return r.status, json.loads(r.read() or b"null")
    except urllib.error.HTTPError as e:
        raw = e.read()
        try:
            return e.code, json.loads(raw or b"null")
        except ValueError:
            return e.code, {"text": raw.decode(errors="replace")[:300]}


def send_email(r, run):
    m = r["message"]
    msg = EmailMessage()
    msg["From"], msg["To"], msg["Subject"] = m["from"], "desk@valbrume.example.test", m["subject"]
    msg["Message-ID"] = f"<{run}-{r['id']}@harness.example.test>"
    msg.set_content(m["body"])
    with smtplib.SMTP("mail", 3025) as s:
        s.send_message(msg)


def send_form(r):
    f = r["message"]["fields"]
    term = r["message"].get("form") == "termination"
    boundary = uuid.uuid4().hex
    body = b""
    for i, k in enumerate(TFORM_ORDER if term else FORM_ORDER):
        body += (f"--{boundary}\r\nContent-Disposition: form-data; name=\"field-{i}\"\r\n\r\n{f.get(k) or ''}\r\n").encode()
    body += f"--{boundary}--\r\n".encode()
    req = urllib.request.Request(f"{N8N}/form/{'termination' if term else 'retirement'}-request", data=body, method="POST",
                                 headers={"Content-Type": f"multipart/form-data; boundary={boundary}"})
    with urllib.request.urlopen(req, timeout=120) as resp:   # the form answers once intake has registered it
        return resp.status


def form_key(fields, text):
    return json.dumps({k: (v or None) for k, v in fields.items()}, sort_keys=True, ensure_ascii=False), (text or "").strip()


def req_form_key(r):
    f = dict(r["message"]["fields"])
    comments = f.pop("comments", "")
    if r["message"].get("form") == "termination":
        f["form"] = "termination"
    return form_key(f, comments)


def termination_row(r, c, members, due=True):
    """A termination case: what the desk decided, kept whole so another calculator can be compared later
    without resending; and the checks the label decides (the date's confirmation, the transfer right)."""
    k = c.get("calc") or {}
    reasons = c.get("reasons") or []
    flagged = any("differs from the plan's record" in x or "shows no end of employment" in x for x in reasons)
    want = r["expect_termination"]
    out = {"request": r["request"], "desk": {x: k.get(x) for x in (
               "termination_date", "service_months", "deferred_annual", "transfer_right", "transfer_cutoff",
               "earliest_unreduced", "rates_month", "low", "high", "first_payment", "balance", "limit_8517",
               "cash_above_limit", "refund", "statement_due", "normal_retirement_date", "immediate",
               "earliest_start", "earliest_annual", "earliest_monthly", "received", "fae_months", "options",
               "deferred_monthly", "fae", "unreduced_offered", "refund_threshold", "age_8517", "factor_8517",
               "degree_of_solvency", "sent_by")},
           # plan 9.12 as amended: the gate's record and the desk's own run of the separate calculator (on the desk's
           # inputs), kept to read the run; the label is scored by the oracle below, on the label's inputs
           "gate_missing": (k.get("straight_through") or {}).get("missing"),
           "second_at_run_time": {x: (k.get("second_calculator") or {}).get(x) for x in ("ran", "agree", "compared",
                                                                                          "differences", "reasons")},
           "date_flag_right": flagged == (not want["date_confirmed"]),
           "transfer_right_agrees": k.get("transfer_right") == want["transfer_right"] if k else None}
    # A regression (tools/termination_examples.py, written by the desk's agent sessions): never the oracle.
    if want["transfer_right"] and k.get("low") is not None:
        try:
            import termination_examples as te
            e = te.example(_mortality(), members[r["member_no"]], date.fromisoformat(r["request"]["termination_date"]))
            lo, hi = (cents(Decimal(repr(x))) for x in e["range"])
            out["worked_example_calculator"] = {"low": str(lo), "high": str(hi),
                                                "agrees": str(lo) == f"{k['low']:.2f}" and str(hi) == f"{k['high']:.2f}"}
        except BaseException as e:      # it exits when it cannot value: not compared, never a match
            out["worked_example_calculator"] = {"agrees": None, "refused": f"{e.__class__.__name__}: {e}"}
    out["oracle"] = compare_termination(k, r, members, due)
    out["due_compared"] = due
    return out


# The desk's field -> the oracle's (verify/README.md, "Termination"); values in cents as strings there. Since version
# 2.4 (plan 9.12 as amended) every figure the statement prints, so that a statement sent with no reviewer is scored
# whole against the oracle on the label's inputs; the desk's own run-time comparison (second.py) is not used here.
COMMON_FIELDS = [("transfer_right", "transfer_right", "exact"), ("statement_due", "statement_due", "exact"),
                 ("service_months", "service_months", "exact"), ("deferred_annual", "deferred_annual_cents", "cents"),
                 ("deferred_monthly", "deferred_monthly_cents", "cents"), ("fae", "fae_cents", "cents"),
                 ("earliest_unreduced", "earliest_unreduced", "exact"), ("earliest_start", "earliest_start", "exact"),
                 ("unreduced_offered", "unreduced_offered", "exact"),
                 ("normal_retirement_date", "normal_retirement_date", "exact"),
                 ("transfer_cutoff", "transfer_cutoff", "exact")]
TERM_FIELDS = COMMON_FIELDS + [
    ("rates_month", "rates_month", "exact"), ("low", "low", "cents"), ("high", "high", "cents"),
    ("first_payment_low", "s143_first_payment_low", "cents"), ("first_payment_high", "s143_first_payment_high", "cents"),
    ("balance_low", "s143_balance_low", "cents"), ("balance_high", "s143_balance_high", "cents"),
    ("limit_8517", "s8517_limit", "cents"), ("age_8517", "s8517_age", "places4"),
    ("factor_8517", "s8517_factor", "places4"), ("cash_above_limit_low", "s8517_cash_excess_low", "cents"),
    ("cash_above_limit_high", "s8517_cash_excess_high", "cents"), ("refund_threshold", "s66_threshold", "cents"),
    ("refund", "s66_right", "refund")]
# Past the cutoff (README T15, T16): the deferred pension, U, the NRD and every start option; since the author's
# choice of 2026-12-02 from the project's proposed options also the value at both ends, its rates month and the s. 66 threshold and answer.
PAST_FIELDS = COMMON_FIELDS + [("rates_month", "rates_month", "exact"), ("low", "low", "cents"),
                               ("high", "high", "cents"), ("refund_threshold", "s66_threshold", "cents"),
                               ("refund", "s66_right", "refund")]


def flat_desk(k):
    """The desk's calculation with its two-ended pieces named one by one."""
    out = dict(k or {})
    for key in ("first_payment", "balance", "cash_above_limit"):
        pair = out.get(key) or [None, None]
        out[f"{key}_low"], out[f"{key}_high"] = pair[0], pair[1]
    return out


def options_differ(desk, oracle):
    """Every start date, its reduction months, its annual pension in cents (the calculator's `annual_cents`, rounded
    once from its exact value) and its monthly pension in cents (the calculator gives none: its exact annual / 12,
    rounded half up once), both sides in the same order."""
    import fractions
    d = [(o["commencement"], o["reduction_months"], cents(Decimal(str(o["annual"]))), cents(Decimal(str(o["monthly"]))))
         for o in desk or []]
    g = []
    for o in oracle or []:
        m = fractions.Fraction(Decimal(str(o["annual"]))) / 12 * 100
        g.append((o["commencement"], o["reduction_months"], cents(Decimal(str(o["annual_cents"]))),
                  Decimal((m.numerator * 2 + m.denominator) // (2 * m.denominator)) / 100))
    return d != g


def compare_termination(k, r, members, due=True):
    """The oracle on the label's member and the label's request (never the desk's inputs). "agree" when every
    mapped field is equal (money to the cent); a field present on one side only is a difference."""
    try:
        import termination as oracle_term      # verify/termination.py, the separate calculator
        m = members[r["member_no"]]
        o = oracle_term.expected_termination({"dob": m["dob"], "joined": m["joined"], "earnings": m["earnings"],
                                              "spouse": m["spouse"], "sex": m["sex"]},
                                             r["request"]["termination_date"], r["request"])
    except Exception as e:
        return {"verdict": "not compared", "refused": f"{e.__class__.__name__}: {e}"}
    flat = dict(o)
    flat.update({"low": (o.get("value") or {}).get("low"), "high": (o.get("value") or {}).get("high")})
    for part in ("s143", "s8517", "s66"):
        flat.update({f"{part}_{x}": v for x, v in (o.get(part) or {}).items()})
    past = o.get("in_scope") is False
    fields = PAST_FIELDS if past else TERM_FIELDS
    if not due:                     # a rescore without the send dates: the s. 113 due date and the dates offered
        fields = [f for f in fields if f[0] not in ("statement_due", "earliest_start", "unreduced_offered")]
    if past and not (k or {}).get("options"):          # a postponed pension: the desk drafts no statement, so no
        fields = [f for f in fields if f[0] not in ("refund", "rates_month", "low", "high", "refund_threshold")]
    bad = [f for f, g, kind in fields if differ(kind, flat_desk(k), f, flat, g)]
    if past and options_differ((k or {}).get("options"), o.get("options")):
        bad.append("options")
    if past and (k or {}).get("options") and "earliest_monthly" in k \
            and k["earliest_monthly"] != k["options"][0].get("monthly"):
        bad.append("earliest_monthly")             # the 58(5)(b) monthly amount is the first option's
    return {"verdict": "agree" if not bad else "disagree: " + ", ".join(bad),
            "oracle": {g: flat.get(g) for _, g, _ in TERM_FIELDS} | {"in_scope": o.get("in_scope"),
                                                                     "statement_due": o.get("statement_due"),
                                                                     "review_reasons": o.get("review_reasons")}
                      | ({"normal_retirement_date": o.get("normal_retirement_date"), "options": len(o.get("options") or []),
                          "first_option": (o.get("options") or [None])[0]} if past else {})}


_MORT = []


def _mortality():
    if not _MORT:
        import legal
        _MORT.append(legal.load_cpm(legal.find_cpm_workbook()))
    return _MORT[0]


SIGN_OFF = "the plan keeps a final sign-off"          # the desk's line with SIGN_OFF_EVERY_CASE on (drafts.SIGN_OFF_LINE)


def norm(v):
    return " ".join(str(v).split()).casefold() if v is not None else None


def got_fields(c):
    """The model's reading as scored: the case's fields, with any read a reviewer corrected or confirmed (R93) put back
    to what the model read, so a person's act never counts as the model's."""
    x = dict(c.get("extracted") or {}, **{a["field"]: a["read"] for a in c.get("read_acts") or []})
    out = {k: x.get(k) for k in FIELDS if k != "has_question"}
    out["has_question"] = bool(x.get("member_questions"))
    return out


def cents(x):
    return Decimal(x).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)


def money_eq(x, y, slack="0.01"):
    """Two amounts equal to the cent (a one-cent slack for the two sides' own arithmetic)."""
    return abs(Decimal(str(x)) - Decimal(str(y))) <= Decimal(slack)


# The desk's field -> the oracle's field (verify/README.md, "Legal checks"); money compared to the cent.
S8503_FIELDS = [("y_months", "y_months", "exact"), ("end", "earliest_date", "exact"),
                ("limit_annual", "limit", "money"), ("annual", "annual", "money")]
S72_CORNER_FIELDS = [("rate_10y", "i_first_10", "rate"), ("rate_after", "i_after_10", "rate"),
                     ("value_early", "early_value", "money"), ("value_normal", "normal_value", "money")]



def _same(kind, x, y):
    if kind == "exact":
        return str(x) == str(y)
    if kind == "cents":                      # to the cent exactly, no slack
        return cents(Decimal(str(x))) == cents(Decimal(str(y)))
    if kind == "rate":
        return abs(Decimal(str(x)) - Decimal(str(y))) < Decimal("0.00001")
    if kind == "places4":                    # as the statement prints it: four places, half up
        q = Decimal("0.0001")
        return Decimal(str(x)).quantize(q, ROUND_HALF_UP) == Decimal(str(y)).quantize(q, ROUND_HALF_UP)
    if kind == "refund":                     # the oracle writes "to be determined with the published spreads"
        return str(x) == str(y).replace(" with the published spreads", "")
    return money_eq(x, y)


def differ(kind, d, f, o, g):
    """A field absent (or null) on one side only is a difference, never skipped."""
    a, b = d.get(f), o.get(g)
    if a is None or b is None:
        return (a is None) != (b is None)
    return not _same(kind, a, b)


def compare_legal(desk_calc, o):
    """The desk's s. 8503 and s. 72 results against the oracle's, per check. "not compared" while the oracle
    gives none (never a match); "agree" when pass/fail and every mapped value are equal; else "disagree: <what>"."""
    out = {}
    d8, o8 = (desk_calc or {}).get("s8503"), (o or {}).get("s8503")
    if not isinstance(o8, dict) or "pass" not in o8:
        out["s8503"] = "not compared"
    elif not isinstance(d8, dict):
        out["s8503"] = "disagree: the desk did not run it"
    else:
        bad = (["pass"] if d8["pass"] != o8["pass"] else []) + [f for f, g, kind in S8503_FIELDS if differ(kind, d8, f, o8, g)]
        out["s8503"] = "agree" if not bad else "disagree: " + ", ".join(bad)
    d72, o72 = (desk_calc or {}).get("s72"), (o or {}).get("s72")
    if not isinstance(o72, dict) or "pass" not in o72:
        out["s72"] = "not compared"
    elif o72.get("applicable") is False:
        out["s72"] = "agree" if not isinstance(d72, dict) else "disagree: the oracle says not applicable"
    elif o72.get("pass") is None:
        out["s72"] = "not compared: the oracle refused (" + str(o72.get("refused")) + ")"
    elif not isinstance(d72, dict):
        out["s72"] = "disagree: the desk did not run it"
    else:
        bad = (["pass"] if d72["pass"] != o72["pass"] else []) + \
              (["rates_month"] if str(d72["rates_month"]) != str(o72.get("rates_month")) else [])
        ocorners = {(Decimal(str(c["s1"])), Decimal(str(c["s2"]))): c for c in o72.get("corners") or []}
        for c in d72["corners"]:
            oc = ocorners.get((Decimal(str(c["s1"])), Decimal(str(c["s2"]))))
            if oc is None:
                bad.append(f"corner {c['s1']}/{c['s2']} missing")
                continue
            bad += [f"{f} at {c['s1']}/{c['s2']}" for f, g, kind in S72_CORNER_FIELDS if differ(kind, c, f, oc, g)]
            if c.get("pass") != oc.get("pass"):
                bad.append(f"pass at {c['s1']}/{c['s2']}")
        out["s72"] = "agree" if not bad else "disagree: " + ", ".join(bad)
    return out


def expected_status(r, row, members):
    """The separate calculator's status for a case of the labelled set, on the label's member and request, never the
    desk's inputs (verify/status.py, R92): a retirement RETRAITE from the label's start date with the oracle's pension
    and form; a termination TERMINE from the label's last day with the oracle's deferred pension. (None, why) when
    the separate calculator gives no figure."""
    m = members.get(r["member_no"]) or {}
    try:
        if r.get("pension_start"):
            o = oracle.expected({"dob": m["dob"], "joined": m["joined"], "earnings": m["earnings"],
                                 "spouse": m["spouse"], "sex": m["sex"]}, r["pension_start"])
            if o["monthly"] is None:
                return None, "the oracle gives no pension"
            return VSTATUS.retirement(r["pension_start"], o["monthly"], o["form_code"]), None
        if r.get("request"):
            o = ((row.get("termination") or {}).get("oracle") or {}).get("oracle") or {}
            if o.get("deferred_monthly_cents") is None:
                return None, "the oracle gives no deferred pension"
            return VSTATUS.termination(r["request"]["termination_date"], o["deferred_monthly_cents"]), None
    except Exception as e:                         # the oracle refuses what it was not given: not compared
        return None, f"{e.__class__.__name__}: {e}"
    return None, "no expected status for this kind of request"


def old_system_status(nos):
    """Each member's status history as the old system's screen 01 shows it now, read through the robot: {no: [rows]}
    or {no: None} when it could not be read (after three tries)."""
    out = {}
    for no in sorted(n for n in nos if n):
        for _ in range(3):
            st, body = call("GET", f"{BOT}/member/{no}/status")
            if st in (200, 404):
                break
            time.sleep(5)
        out[no] = body.get("history") if st == 200 else None
    return out


def standing(h, file):
    """The changes resting on `file` that still stand in history `h`: each cancellation (screen 06, a row marked
    `cancels`) undoes the latest one. Written here from the screen's rule, apart from the robot's own."""
    changes = [y for y in h or [] if file and y["file"] == file and not y.get("cancels")]
    undone = sum(1 for y in h or [] if file and y["file"] == file and y.get("cancels"))
    return changes[:max(len(changes) - undone, 0)]


def score_status(rows, found, expect, extra_cases=()):
    """R92 (version 3.0), per case: the member's status as read from the old system's screens after the run against
    the separate calculator's (`expect`: row id -> (expected, why)). A case sent: exactly one change on its benefit
    file, equal to the expected status, field by field ("right"); anything else is "wrong". A case routed to a person
    and not sent: "changed" when a change still stands on its own file, or when the member shows a standing change on
    a file that no case sent on the desk explains; "set, then cancelled" when its file's change was cancelled
    (screen 06), counted apart and not as changed. `extra_cases`: other sent cases of these members (a setup's), whose changes are
    explained. Read from the screens, never from the desk's stored read-back."""
    cases = [c for c in found.values() if c] + list(extra_cases)
    nos = {(c.get("member") or {}).get("member_no") for c in cases}
    hist = old_system_status(nos)
    every = call("GET", f"{DESK}/report/cases")[1]
    explained = {c["legacy_no"] for c in every if c.get("legacy_no") and c["state"] in ("sent", "mailing")}
    out = {"right": 0, "wrong": 0, "not_compared": 0, "routed": 0, "routed_changed": 0, "failed_changed": 0,
           "unreadable": 0, "cases": []}
    for row in rows:
        c = found.get(row["id"])
        if not c:
            continue
        no = (c.get("member") or {}).get("member_no")
        h = hist.get(no)
        x = {"id": row["id"], "case": c["id"], "member_no": no, "state": c["state"], "route": c["route"],
             "file": c.get("legacy_no")}
        if no and h is None:
            x["verdict"] = "unreadable"
        elif c["state"] == "sent":
            want, why = expect.get(row["id"], (None, "no expectation"))
            on = standing(h, c.get("legacy_no"))
            x.update(expected=want, on_file=on, desk_due=c.get("status_due"))
            if want is None and c.get("status_due") is None and not on:
                x["verdict"] = "no change due"           # a confirmation or a letter: nothing to set, nothing set
                x["why"] = why
            elif want is None:
                x.update(verdict="not compared", why=why)
            else:
                x["verdict"] = "right" if len(on) == 1 and VSTATUS.same(want, on[0]) else "wrong"
        else:
            own = standing(h, c.get("legacy_no"))
            files = {y["file"] for y in h or [] if y["file"]}
            stray = [y for f in sorted(files - explained) for y in standing(h, f)]
            undone = bool(c.get("legacy_no") and not own and any(y["file"] == c["legacy_no"] for y in h or []))
            x.update(on_file=own, unexplained=stray, cancelled=undone)
            changed = bool(own or stray)
            x["verdict"] = ("failed, changed" if changed else "failed, unchanged") if c["failed"] else \
                ("routed, changed" if changed else "routed, set then cancelled" if undone else "routed, unchanged")
        out["cases"].append(x)
    v = Counter(x["verdict"] for x in out["cases"])
    out.update(right=v["right"], wrong=v["wrong"], not_compared=v["not compared"], no_change_due=v["no change due"],
               routed=v["routed, changed"] + v["routed, unchanged"] + v["routed, set then cancelled"],
               routed_changed=v["routed, changed"], routed_cancelled=v["routed, set then cancelled"],
               failed=v["failed, changed"] + v["failed, unchanged"], failed_changed=v["failed, changed"],
               unreadable=v["unreadable"], sent=v["right"] + v["wrong"] + v["not compared"] + v["no change due"],
               members_read=sum(1 for y in hist.values() if y is not None), members=len(hist),
               double_changes=sum(1 for y in hist.values() for f in {z["file"] for z in y or [] if z["file"]}
                                  if sum(1 for z in y if z["file"] == f and not z.get("cancels")) > 1))
    return out


def status_lines(st):
    """The report's lines for the status block."""
    return [f"| Member's status in the old system (R92), read from its screens after the run, against the separate "
            f"calculator (verify/status.py): cases sent with the status right / **sent with a wrong status** / not "
            f"compared | {st['right']} / **{st['wrong']}** / {st['not_compared']} of {st['sent']} sent"
            + (f" ({st['no_change_due']} with no change due)" if st['no_change_due'] else "") + " |",
            f"| &nbsp; **cases routed to a person whose status changed** / routed | **{st['routed_changed']}** / "
            f"{st['routed']}" + (f" ({st['routed_cancelled']} set, then cancelled on screen 06)"
                                 if st.get("routed_cancelled") else "") + " |",
            f"| &nbsp; failed cases whose status changed / failed; a file with two changes; members not read | "
            f"{st['failed_changed']} / {st['failed']}; {st['double_changes']}; {st['unreadable']} of {st['members']} |"]


def collect(run, reqs, skipped):
    cases = [c for c in call("GET", f"{DESK}/report/cases")[1] if c["run_id"] == run]
    by_rid = {c["request_id"]: c for c in cases}
    by_form = {form_key(c["form_fields"] or {}, c["text"]): c for c in cases if c["source"] == "form"}
    out = {}
    for r in reqs:
        if r["id"] in skipped:
            continue
        if r["message"]["channel"] == "email":
            out[r["id"]] = by_rid.get(f"<{run}-{r['id']}@harness.example.test>")
        else:
            out[r["id"]] = by_form.get(req_form_key(r))
    return out


def score(run, split, reqs, found, skipped, members, elapsed, note, sent_days=None, out=None, truth_now=False):
    field_err, field_n, field_examples = Counter(), Counter(), defaultdict(list)
    rows = []
    for r in reqs:
        if r["id"] in skipped:
            continue
        c = found.get(r["id"])
        ch = r["message"]["channel"]
        row = {"id": r["id"], "kind": r["kind"], "channel": ch, "truth_route": r["expect_route"],
               # the generator's register (F11) for the member (R90): every request, whatever its kind
               "records": (members.get(r["member_no"]) or {}).get("records")}
        if not c:
            row.update(outcome="lost", route=None)
            rows.append(row)
            continue
        row.update(case=c["id"], state=c["state"], failed=bool(c["failed"]), route=c["route"],
                   reasons=c["reasons"], last_error=c["last_error"], decided=bool(c.get("decision")),
                   sign_off=any(y.startswith(SIGN_OFF) for y in c.get("reasons") or []))
        g = got_fields(c)
        for k in FIELDS:
            if k in ("has_spouse", "requested_retirement_date", "has_question") and r["expect_fields"]["request_type"] != "retirement":
                continue
            if k == "termination_date" and r["expect_fields"]["request_type"] == "other":
                continue
            field_n[k] += 1
            want = r["expect_fields"].get(k)
            if norm(g.get(k)) != norm(want):
                field_err[k] += 1
                field_examples[k].append({"id": r["id"], "kind": r["kind"], "channel": ch, "want": want, "got": g.get(k)})
        # amounts: the oracle on the label's own member and start date, never the desk's inputs
        if r.get("pension_start") and c.get("calc"):
            m = members[r["member_no"]]
            try:
                o = oracle.expected({"dob": m["dob"], "joined": m["joined"], "earnings": m["earnings"],
                                     "spouse": m["spouse"], "sex": m["sex"]}, r["pension_start"])
                a = {"desk": f"{c['calc']['monthly']:.2f}", "oracle": o["monthly"], "oracle_referrals": o["referrals"],
                     "oracle_eligible": o["eligible"]}
                if o["monthly"] is None:
                    a["verdict"] = "unverified"
                elif a["desk"] == o["monthly"] and c["calc"]["retirement_date"] == r["pension_start"]:
                    a["verdict"] = "match"
                else:
                    a["verdict"] = "differs"
                row["amount"] = a
                row["legal_vs_oracle"] = compare_legal(c["calc"], o)
            except Exception as e:  # the oracle refuses what it was not given: unverified, never a match
                row["amount"] = {"verdict": "unverified", "oracle_refused": f"{e.__class__.__name__}: {e}"}
        if r.get("request"):
            sent = (sent_days or {}).get(r["id"]) if elapsed is None else r["request"]["received"]
            if sent:
                r["request"] = dict(r["request"], received=sent)
            # a rescore takes each request's send day from the run's own earlier report; without it, the s. 113 due
            # date is not compared (the desk's receipt day would compare the desk with itself)
            row["termination"] = termination_row(r, c, members, due=bool(sent))
            row["records"] = members[r["member_no"]].get("records")
            if "expect_route_why" in r and not truth_now:   # a split labelled under plan 9.12 as amended
                row["truth_why"] = r["expect_route_why"]
            elif "expect_route_why" in r:              # a spent split scored by today's rule (--truth-now): the
                import generate as labels             # committed label was decided under an earlier rule
                row["label_route"] = r["expect_route"]
                kind = r["kind"]
                if kind in labels.ASK_COUNTS:            # term_ask's kinds, labelled as build_ask labels them
                    kind = "term_question" if kind in labels.ASK_QUESTION_KINDS else \
                        ("term_form" if kind.endswith("_form") else "term_confirmed")
                row["truth_route"], row["truth_why"] = labels.term_route(kind, members[r["member_no"]], r["request"],
                                                                         rule=labels.CURRENT_RULE)
                row["truth_from"] = ("plan 9.12 as amended with the author's choices of 2026-12-02 from the project's proposed options, at scoring, from "
                                     "the label's truth fields (--truth-now)")
            else:                                    # an older split, labelled "review" by plan 9.12 before 2026-12-02:
                import generate as labels           # scored by the amended rule from its truth fields (tune)
                row["truth_route"], row["truth_why"] = labels.term_route(r["kind"], members[r["member_no"]],
                                                                         r["request"], rule=labels.CURRENT_RULE)
                row["truth_from"] = "plan 9.12 as amended, at scoring, from the label's truth fields (tune)"
        if c.get("calc") and c["calc"].get("kind") != "termination":   # the desk's own legal checks, as recorded
            k = c["calc"]
            row["legal"] = {x: ({"pass": k[x]["pass"], **({"min_margin": k[x]["min_margin"], "rates_month": k[x]["rates_month"]}
                                                          if x == "s72" else {"y_months": k[x]["y_months"]})}
                                if isinstance(k.get(x), dict) else None) for x in ("s8503", "s72")}
            row["legal"]["could_not_run"] = any("could not run" in y for y in (c.get("reasons") or []))
        rows.append(row)

    n = len(rows)
    by = lambda pred: [x for x in rows if pred(x)]
    lost, failed = by(lambda x: x.get("outcome") == "lost"), by(lambda x: x.get("failed"))
    stp = by(lambda x: x.get("state") == "sent" and x.get("route") == "clean")
    review = by(lambda x: x.get("route") == "review")
    review_needed = [x for x in review if x["truth_route"] == "review"]
    clean = by(lambda x: x.get("route") == "clean")
    amounts = [x["amount"] for x in rows if "amount" in x]
    verdicts = Counter(a["verdict"] for a in amounts)
    clean_wrong = [x for x in clean if x["truth_route"] == "review"
                   or x.get("amount", {}).get("verdict") == "differs"
                   or x.get("amount", {}).get("oracle_referrals")
                   or ("termination" in x and x["termination"]["oracle"]["verdict"] != "agree")]
    legal = [x["legal"] for x in rows if "legal" in x]
    legal_counts = {}
    for k in ("s8503", "s72"):
        ran = [g[k] for g in legal if g[k]]
        legal_counts[k] = {"checked": len(ran), "passed": sum(1 for g in ran if g["pass"]),
                           "failed": sum(1 for g in ran if not g["pass"]),
                           "vs_oracle": dict(Counter(x["legal_vs_oracle"][k].split(":")[0] for x in rows if "legal_vs_oracle" in x))}
    legal_counts["s72"]["min_margin"] = min((g["s72"]["min_margin"] for g in legal if g["s72"]), default=None)
    legal_counts["s72"]["rates_months"] = sorted({g["s72"]["rates_month"] for g in legal if g["s72"]})
    legal_counts["could_not_run"] = sum(1 for g in legal if g["could_not_run"])
    missed = by(lambda x: x["truth_route"] == "review" and x.get("route") == "clean")
    over = [x for x in review if x["truth_route"] == "clean"]
    terms = [x for x in rows if "termination" in x]
    tcount = {"requests": len(terms), "to_review": sum(1 for x in terms if x.get("route") == "review"),
              "date_flag_right": sum(1 for x in terms if x["termination"]["date_flag_right"]),
              "transfer_right_agrees": sum(1 for x in terms if x["termination"]["transfer_right_agrees"]),
              "valued": sum(1 for x in terms if x["termination"]["desk"]["low"] is not None),
              "refund_yes": sum(1 for x in terms if x["termination"]["desk"]["refund"] == "yes"),
              "limit_inside_range": sum(1 for x in terms if x["termination"]["desk"]["low"] is not None
                                        and x["termination"]["desk"]["limit_8517"] is not None
                                        and x["termination"]["desk"]["low"] < x["termination"]["desk"]["limit_8517"]
                                        < x["termination"]["desk"]["high"]),
              "valued_past_cutoff": sum(1 for x in terms if x["termination"]["desk"]["low"] is not None
                                        and x["termination"]["desk"]["immediate"]),
              "with_register_record": sum(1 for x in terms if x.get("records")),
              "worked_example_calculator": dict(Counter(str(x["termination"].get("worked_example_calculator", {}).get("agrees"))
                                                        for x in terms if "worked_example_calculator" in x["termination"])),
              "oracle": dict(Counter(x["termination"]["oracle"]["verdict"].split(":")[0] for x in terms)),
              "past_cutoff": sum(1 for x in terms if ((x["termination"]["oracle"].get("oracle") or {}).get("in_scope")) is False),
              "options_compared": sum(len(x["termination"]["desk"].get("options") or []) for x in terms
                                      if ((x["termination"]["oracle"].get("oracle") or {}).get("in_scope")) is False),
              "received_days": sorted({x["termination"]["request"]["received"] for x in terms}),
              "due_compared": sum(1 for x in terms if x["termination"].get("due_compared")),
              "statement_due_agrees": sum(1 for x in terms if x["termination"].get("due_compared")
                                          and x["termination"]["desk"]["statement_due"] is not None
                                          and x["termination"]["desk"]["statement_due"]
                                          == (x["termination"]["oracle"].get("oracle") or {}).get("statement_due"))}
    # plan 9.12 as amended 2026-12-02: which terminations went straight through, against the amended truth
    t_clean = [x for x in terms if x["truth_route"] == "clean"]
    t_through = [x for x in terms if x.get("route") == "clean"]
    t_over = [x for x in t_clean if x.get("route") == "review"]
    over_why = Counter()
    for x in t_over:
        for y in x.get("reasons") or []:
            over_why["the member asks / a question mark" if y.startswith("the member asks") or "question mark" in y
                     else "not written in the request" if "not written in the request" in y
                     else "plan 9.12 (amended) lines" if y.startswith("plan 9.12 (amended)") else y[:60]] += 1
    tcount.update({
        "label_clean": len(t_clean), "label_review": len(terms) - len(t_clean),
        "straight_through": len(t_through),
        "straight_through_sent": sum(1 for x in t_through if x.get("state") == "sent"),
        "label_clean_through": sum(1 for x in t_clean if x.get("route") == "clean"),
        "label_review_routed": sum(1 for x in terms if x["truth_route"] == "review" and x.get("route") == "review"),
        "label_review_through": sum(1 for x in terms if x["truth_route"] == "review" and x.get("route") == "clean"),
        "through_oracle_agree": sum(1 for x in t_through if x["termination"]["oracle"]["verdict"] == "agree"),
        "through_second_agree": sum(1 for x in t_through if x["termination"]["second_at_run_time"].get("agree")),
        "second_ran": sum(1 for x in terms if x["termination"]["second_at_run_time"].get("ran")),
        "second_agree": sum(1 for x in terms if x["termination"]["second_at_run_time"].get("agree")),
        "second_differences": sum(1 for x in terms if x["termination"]["second_at_run_time"].get("differences")),
        "label_clean_to_review_reasons": dict(over_why.most_common()),
        "truth_from": sorted({x.get("truth_from", "the split's committed label") for x in terms})})
    # R90 (version 2.9): the requests on a member carrying a record on the old system's register, from the generator's
    # facts (never the desk's read): each must reach a person
    rec = [x for x in rows if x.get("records")]
    register = {"requests_on_a_member_with_a_record": len(rec),
                "to_review": sum(1 for x in rec if x.get("route") == "review"),
                "routed_clean": sum(1 for x in rec if x.get("route") == "clean"),
                "sent_with_no_person": sum(1 for x in rec if x.get("route") == "clean" and x.get("state") == "sent"),
                "label_clean": sum(1 for x in rec if x["truth_route"] == "clean"),
                "label_clean_to_review": sum(1 for x in over if x.get("records")),
                "ids": [x["id"] for x in rec]}
    # SIGN_OFF_EVERY_CASE (version 3.1): from the cases' facts, every case carrying the sign-off line, and every case
    # entered or mailed with no person's decision (the desk's reconciliation counts the same from its own records)
    sign_off = {"cases_with_the_line": sum(1 for x in rows if x.get("sign_off")), "cases": len(rows) - len(lost),
                "sent_with_no_person": sum(1 for x in rows if x.get("state") == "sent" and not x.get("decided")),
                "routed_with_the_line_only": sum(1 for x in rows if x.get("sign_off") and len(x.get("reasons") or []) == 1)}
    channels = {}
    for ch in ("email", "form"):
        rs = [x for x in rows if x["channel"] == ch]
        channels[ch] = {"requests": len(rs), "straight_through": sum(1 for x in rs if x in stp),
                        "to_review": sum(1 for x in rs if x in review), "missed_review": sum(1 for x in rs if x in missed),
                        "lost": sum(1 for x in rs if x in lost), "failed": sum(1 for x in rs if x in failed)}

    expect = {x["id"]: expected_status(r, x, members) for r in reqs for x in rows if x["id"] == r["id"]}
    status = score_status(rows, found, expect)
    st_m, mail = call("POST", f"{DESK}/reconcile/mailbox")
    st_q, queue = reconcile_queue()
    st_s, stalled = call("POST", f"{DESK}/reconcile/stalled", {"minutes": STALL_MINUTES})
    st_t, straight = call("POST", f"{DESK}/reconcile/straight-through")
    st_r, status_rec = call("POST", f"{DESK}/reconcile/status")
    ledger = [json.loads(x) for x in open(LEDGER, encoding="utf-8") if x.strip()]
    spend = [x for x in ledger if x.get("run_id") == run]
    usd = sum(x["usd"] for x in spend)
    trusted = st_m == 200 and st_q == 200 and st_s == 200 and st_t == 200 and st_r == 200 and not lost and not failed \
        and not legal_counts["could_not_run"] and not status["unreadable"]
    res = {"run": run, "split": split, "requests": n, "skipped_duplicate_forms": sorted(skipped), "seconds": elapsed,
           "note": note, "trusted": trusted, "channels": channels,
           "straight_through": len(stp), "to_review": len(review), "review_needed": len(review_needed),
           "review_not_needed": len(over), "clean": len(clean), "clean_but_wrong": len(clean_wrong),
           "missed_review": len(missed), "legal_checks": legal_counts, "termination": tcount, "register": register,
           "failed": len(failed), "lost": len(lost), "status": status, "sign_off": sign_off,
           "field_errors": {k: [field_err[k], field_n[k]] for k in FIELDS}, "field_error_examples": field_examples,
           "amounts_compared": len(amounts), "amount_verdicts": dict(verdicts),
           "mailbox_reconciliation": mail, "queue_reconciliation": queue, "stalled_sweep": stalled,
           "straight_through_reconciliation": straight, "status_reconciliation": status_rec,
           "model_calls": len(spend), "model_calls_ok": sum(1 for x in spend if x["outcome"] == "ok"),
           "usd": round(usd, 6), "usd_per_100_cases": round(usd / n * 100, 6) if n else None, "rows": rows}
    os.makedirs("docs/measurements", exist_ok=True)
    name = out or run               # a rescore never replaces the run's own report
    with open(f"docs/measurements/{name}.json", "w", encoding="utf-8") as f:
        json.dump(res, f, ensure_ascii=False, indent=1)
    pct = lambda k, d: f"{k}/{d} ({100 * k / d:.1f}%)" if d else f"{k}/0"
    fmt = lambda c: ", ".join(f"{v} {k}" for k, v in sorted(c.items())) or "none"
    ok = lambda st: "ok" if st == 200 else "FAILED"
    lines = [f"# Measurement {name}", "",
             f"Split `{split}`, {n} requests" + (f" ({len(skipped)} web forms skipped as already submitted)" if skipped else "")
             + (f", {elapsed} s" if elapsed is not None else "") + ". No reviewer acted during the run. Every number below "
             f"is counted from this run's cases, `docs/measurements/{name}.json`, and the cost ledger.", ""]
    if note:
        lines += [note, ""]
    lines += [f"**Run {'trusted' if trusted else 'NOT TRUSTED'}**: every reconciliation passed and no case was lost, "
              "failed or stalled." if trusted else "**Run NOT TRUSTED**: see the reconciliation lines below.", "",
              "| Measure | Result |", "|---|---|",
              f"| Straight-through (sent, no human touch) | {pct(len(stp), n)} |"]
    for ch, v in channels.items():
        lines.append(f"| &nbsp; by {ch} | {v['straight_through']}/{v['requests']} through, {v['to_review']} to review, "
                     f"{v['missed_review']} missed, {v['lost']} lost, {v['failed']} failed |")
    lines += [f"| Sent to review | {pct(len(review), n)} |",
              f"| of which the label says review was needed | {pct(len(review_needed), len(review))} |",
              f"| Clean by the label but sent to review | {len(over)} |",
              f"| Needed review by the label but went clean (missed) | {len(missed)} |",
              f"| Clean but wrong (missed review, oracle referral, or amount differs) | {pct(len(clean_wrong), len(clean))} |",
              f"| Failed / lost | {len(failed)} / {len(lost)} |",
              f"| Requests on a member with a record on the old system's register (F11, the generator's): to the "
              f"reviewer / routed clean / **sent with no person** (R90) | {register['to_review']} / "
              f"{register['routed_clean']} / **{register['sent_with_no_person']}** of "
              f"{register['requests_on_a_member_with_a_record']} |",
              f"| &nbsp; of them labelled clean by the split (only where its labels predate the register) / those sent "
              f"to the reviewer | {register['label_clean']} / {register['label_clean_to_review']} |",
              f"| Amounts compared with the oracle (label's member and start date) | {len(amounts)} |",
              f"| &nbsp; match / differs / unverified | {verdicts['match']} / {verdicts['differs']} / {verdicts['unverified']} |",
              f"| ITR s. 8503(3)(c)(ii), desk: checked / passed / failed | {legal_counts['s8503']['checked']} / "
              f"{legal_counts['s8503']['passed']} / {legal_counts['s8503']['failed']} |",
              f"| Act s. 72 at the four spread corners, desk: checked / passed / failed | {legal_counts['s72']['checked']} / "
              f"{legal_counts['s72']['passed']} / {legal_counts['s72']['failed']}; smallest margin "
              f"{legal_counts['s72']['min_margin']}; rates of {', '.join(legal_counts['s72']['rates_months']) or '-'} |",
              f"| Legal checks that could not run | {legal_counts['could_not_run']} |",
              f"| Legal checks against the oracle (s. 8503; s. 72): pass/fail, dates, rates, money and values to the "
              f"cent | {fmt(legal_counts['s8503']['vs_oracle'])}; "
              f"{fmt(legal_counts['s72']['vs_oracle'])} |",
              f"| Termination requests: to review / straight through (plan 9.12 as amended 2026-12-02) | "
              f"{tcount['to_review']} / {tcount['straight_through']} of {tcount['requests']} |",
              f"| &nbsp; truth: {'; '.join(tcount['truth_from'])} | {tcount['label_clean']} clean, {tcount['label_review']} need a person |",
              f"| &nbsp; **needing a person but sent straight through (the headline)** | **{tcount['label_review_through']} of {tcount['label_review']}** |",
              f"| &nbsp; needing a person, routed to the reviewer | {tcount['label_review_routed']} of {tcount['label_review']} |",
              f"| &nbsp; clean, straight through / to the reviewer | {tcount['label_clean_through']} / {tcount['label_clean'] - tcount['label_clean_through']} of {tcount['label_clean']} |",
              f"| &nbsp; reasons on the clean ones sent to the reviewer | {fmt(tcount['label_clean_to_review_reasons'])} |",
              f"| &nbsp; straight through: sent / every printed figure equal to the oracle on the label's inputs / both calculators agreed at run time | {tcount['straight_through_sent']} / {tcount['through_oracle_agree']} / {tcount['through_second_agree']} of {tcount['straight_through']} |",
              f"| &nbsp; the desk's run-time second calculator: ran / agreed / with a figure differing | {tcount['second_ran']} / {tcount['second_agree']} / {tcount['second_differences']} of {tcount['requests']} |",
              f"| Straight-through reconciliation (every termination sent with no reviewer carries its confirmations and both calculators' agreement; since 2.9 every other case sent with no reviewer, the register read in full and empty) | {ok(st_t)}: {straight.get('routed_clean')} terminations routed clean, without the gate {straight.get('clean_without_gate')}, without the second calculator {straight.get('without_second_calculator')}; {straight.get('other_routed_unreviewed')} other cases with no reviewer, without the register {straight.get('other_unreviewed_without_register')} |",
              f"| Sign-off on every case (SIGN_OFF_EVERY_CASE, the desk's setting: {'on' if straight.get('sign_off_every_case') else 'off'}): cases carrying the line 'the plan keeps a final sign-off' / with no other reason / **sent with no person** (from the cases) / entered or mailed with no person (the desk's reconciliation) | {sign_off['cases_with_the_line']} / {sign_off['routed_with_the_line_only']} of {sign_off['cases']} / **{sign_off['sent_with_no_person']}** / {straight.get('out_with_no_person')} |",
              f"| Status reconciliation (R92: every case with a benefit file entered whose status is not where its decision leaves it: sent without it, set and not cancelled, or not set; only a case held by a person before any status was written passes) | {ok(st_r)}: {status_rec.get('entered')} files entered, listed {[(x['case_id'], x['state']) for x in status_rec.get('entered_without_status', [])]}, failing {status_rec.get('failing')} |",
              f"| &nbsp; stated last day flagged exactly when the record does not confirm it | {tcount['date_flag_right']}/{tcount['requests']} |",
              f"| &nbsp; transfer right as the label's rule says (s. 99, cutoff NRD - 10 years) | {tcount['transfer_right_agrees']}/{tcount['requests']} |",
              f"| &nbsp; valued (a range computed) / refund right / s. 8517 limit inside the range | {tcount['valued']} / {tcount['refund_yes']} / {tcount['limit_inside_range']} |",
              f"| &nbsp; range vs the worked-example calculator (written by the desk's agent sessions: a regression, not the oracle) | {fmt(tcount['worked_example_calculator'])} |",
              f"| &nbsp; s. 113 statement due (received + 60 days), desk = oracle, with `received` the day each request was sent ({', '.join(tcount['received_days']) or '-'}) | {tcount['statement_due_agrees']}/{tcount['due_compared']} compared ({tcount['requests'] - tcount['due_compared']} not compared) |",
              f"| &nbsp; against the oracle (label's member and request, `received` = the day sent): every figure the statement prints and the dates that drive them (since 2.4), money to the cent; past the cutoff ({tcount['past_cutoff']} cases) also service, P, U, NRD and every start option's date, reduction and annual and monthly amounts to the cent ({tcount['options_compared']} options) | {fmt(tcount['oracle'])} |",
              f"| Mailbox reconciliation | {ok(st_m)}: {mail.get('messages')} messages, {mail.get('mapped')} mapped |",
              f"| Queue reconciliation | {ok(st_q)}: {queue.get('in_review')} in review, {queue.get('waiting_runs')} waiting runs, "
              f"strays {queue.get('runs_without_case')}, orphans {queue.get('cases_without_run')} |",
              f"| Stalled cases (no step for {STALL_MINUTES} min) | {ok(st_s)}: {stalled.get('stalled')} |",
              *status_lines(status),
              f"| Model calls (ok / all) | {res['model_calls_ok']} / {len(spend)} |",
              f"| Model cost | {usd:.6f} USD, {res['usd_per_100_cases']} USD per 100 cases |", "",
              "## Extraction error by field (errors / scored)", "", "| Field | Errors |", "|---|---|"]
    lines += [f"| {k} | {pct(field_err[k], field_n[k])} |" for k in FIELDS]
    lines += ["", "## Cases that went the wrong way", ""]
    for x in missed + over + failed + lost:
        lines.append(f"- {x['id']} ({x['kind']}, {x['channel']}): label {x['truth_route']}, desk {x.get('route')}"
                     f"{'; ' + '; '.join(x.get('reasons') or []) if x.get('reasons') else ''}"
                     f"{'; failed: ' + str(x.get('last_error')) if x.get('failed') else ''}")
    with open(f"docs/measurements/{name}.md", "w", encoding="utf-8") as f:
        f.write("\n".join(lines) + "\n")
    print("\n".join(lines[:30]))
    return trusted


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--split", choices=SPLITS, required=True)
    ap.add_argument("--n", type=int, default=60)
    ap.add_argument("--timeout", type=int, default=900)
    ap.add_argument("--rescore", help="score an existing run id from the desk's records; send nothing")
    ap.add_argument("--note", default="")
    ap.add_argument("--truth-now", action="store_true",
                    help="score a spent termination split by today's term_route, not its committed label")
    a = ap.parse_args()
    reqs = json.load(open(f"labelled/{a.split}.json", encoding="utf-8"))["requests"][:a.n]
    import generate as labels
    with open("data/runtime/seed/members.json", encoding="utf-8") as f:
        members = {m["member_no"]: m for m in labels.attach_records(json.load(f))}
    if a.rescore:
        run = a.rescore
        cases = call("GET", f"{DESK}/report/cases")[1]
        first = min((c["id"] for c in cases if c["run_id"] == run), default=None)
        earlier = {form_key(c["form_fields"] or {}, c["text"]) for c in cases
                   if c["source"] == "form" and first is not None and c["id"] < first}
        skipped = {r["id"] for r in reqs if r["message"]["channel"] == "form" and req_form_key(r) in earlier}
        found = collect(run, reqs, skipped)
        sent_days = {}
        if os.path.exists(f"docs/measurements/{run}.json"):          # the run's own report keeps each send day
            for x in json.load(open(f"docs/measurements/{run}.json", encoding="utf-8"))["rows"]:
                got = ((x.get("termination") or {}).get("request") or {}).get("received")
                if got and (x.get("termination") or {}).get("due_compared"):   # older reports: not compared
                    sent_days[x["id"]] = got
        return 0 if score(run, a.split, reqs, found, skipped, members, None, a.note, sent_days,
                          f"{run}-rescored" + ("-truth-now" if a.truth_now else ""), a.truth_now) else 1

    seen = {form_key(c["form_fields"] or {}, c["text"]) for c in call("GET", f"{DESK}/report/cases")[1]
            if c["source"] == "form" and c["form_fields"]}
    skipped = {r["id"] for r in reqs if r["message"]["channel"] == "form" and req_form_key(r) in seen}
    run = f"eval-{a.split}-{datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%SZ')}"
    call("POST", f"{DESK}/runs/current", {"run_id": run})
    t0 = time.time()
    try:
        for r in reqs:
            if r["id"] in skipped:
                continue
            if r.get("request"):
                # the label's `received` becomes the day the request is actually sent, so the s. 113 due date can be
                # compared: the Québec calendar date, as the desk dates its receipt (R27)
                r["request"] = dict(r["request"], received=send_day().isoformat())
            send_email(r, run) if r["message"]["channel"] == "email" else send_form(r)
            time.sleep(0.3)
        while True:
            found = collect(run, reqs, skipped)
            pending = [i for i, c in found.items() if not c or (c["state"] not in ("sent", "closed", "in_review") and not c["failed"])]
            if not pending or time.time() - t0 > a.timeout:
                break
            time.sleep(5)
    finally:
        call("POST", f"{DESK}/runs/current", {"run_id": None})
    return 0 if score(run, a.split, reqs, found, skipped, members, round(time.time() - t0), a.note,
                      truth_now=a.truth_now) else 1


if __name__ == "__main__":
    sys.exit(main())
