"""Measure the running desk on the labelled set. Runs inside the stack's internal network:

    docker compose run --rm tools python -I harness/run.py --split heldout --n 30

1. Marks an evaluation run on the desk, so every model call is counted under its id.
2. Sends each request as it would arrive: email to the desk mailbox (with a Message-ID that
   names the request), or the web form posted to n8n.
3. Waits until each case is sent, waiting for a reviewer, closed or failed. No reviewer acts:
   a case in review is a case a person would have had to touch.
4. Scores against the truth from the generator and amounts from verify/oracle.py, checks the
   mailbox reconciliation, prices the run from the cost ledger, and writes a report.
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
from datetime import datetime, timezone
from email.message import EmailMessage

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "verify"))
import oracle  # noqa: E402  (the separate calculator; shares no code with the desk)

DESK, N8N = "http://desk:8080", "http://n8n:5678"
FIELDS = ["request_type", "member_no", "surname", "date_of_birth", "requested_retirement_date", "has_spouse",
          "has_question", "language"]
FORM_ORDER = ["member_no", "given_name", "surname", "date_of_birth", "retirement_date", "spouse", "spouse_name",
              "spouse_date_of_birth", "email", "language", "comments"]


def call(method, url, body=None):
    data = json.dumps(body).encode() if body is not None else None
    req = urllib.request.Request(url, data=data, method=method, headers={"Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=60) as r:
            return r.status, json.loads(r.read() or b"null")
    except urllib.error.HTTPError as e:
        return e.code, json.loads(e.read() or b"null")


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
    boundary = uuid.uuid4().hex
    body = b""
    for i, k in enumerate(FORM_ORDER):
        body += (f"--{boundary}\r\nContent-Disposition: form-data; name=\"field-{i}\"\r\n\r\n{f.get(k) or ''}\r\n").encode()
    body += f"--{boundary}--\r\n".encode()
    req = urllib.request.Request(f"{N8N}/form/retirement-request", data=body, method="POST",
                                 headers={"Content-Type": f"multipart/form-data; boundary={boundary}"})
    urllib.request.urlopen(req, timeout=60).read()


def norm(v):
    return " ".join(str(v).split()).casefold() if v is not None else None


def got_fields(c):
    x = c.get("extracted") or {}
    out = {k: x.get(k) for k in FIELDS if k != "has_question"}
    out["has_question"] = bool(x.get("member_questions"))
    return out


def mid_month(o):
    """Is the reduction's end date (62nd birthday or 85-point date) part-way through a month?"""
    ends = [o.get("birthday_62"), o.get("points_85_date")]
    return any(e and not e.endswith("-01") for e in ends)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--split", choices=["tune", "heldout", "heldout2"], required=True)
    ap.add_argument("--n", type=int, default=30)
    ap.add_argument("--timeout", type=int, default=900)
    a = ap.parse_args()
    data = json.load(open(f"labelled/{a.split}.json", encoding="utf-8"))
    reqs = data["requests"][:a.n]
    members = {m["member_no"]: m for m in json.load(open("data/runtime/seed/members.json", encoding="utf-8"))["members"]}
    run = f"eval-{a.split}-{datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%SZ')}"
    # A web form identical to one submitted in an earlier run is, rightly, a duplicate to the desk: it
    # would create no case. Such requests are skipped and counted, never forced through.
    def form_key(fields, text):
        return json.dumps({k: (v or None) for k, v in fields.items()}, sort_keys=True, ensure_ascii=False), (text or "").strip()
    seen_forms = {form_key(c["form_fields"], c["text"]) for c in call("GET", f"{DESK}/report/cases")[1]
                  if c["source"] == "form" and c["form_fields"]}
    skipped = []
    keep = []
    for r in reqs:
        if r["message"]["channel"] == "form":
            f = dict(r["message"]["fields"])
            comments = f.pop("comments", "")
            if form_key(f, comments) in seen_forms:
                skipped.append(r["id"])
                continue
        keep.append(r)
    reqs = keep
    call("POST", f"{DESK}/runs/current", {"run_id": run})
    t0 = time.time()
    try:
        for r in reqs:
            send_email(r, run) if r["message"]["channel"] == "email" else send_form(r)
            time.sleep(0.3)
        # map each request to its case
        def find():
            cases = [c for c in call("GET", f"{DESK}/report/cases")[1] if c["run_id"] == run]
            by_rid = {c["request_id"]: c for c in cases}
            by_form = {((c["form_fields"] or {}).get("member_no"), (c["form_fields"] or {}).get("email")): c
                       for c in cases if c["source"] == "form"}
            out = {}
            for r in reqs:
                if r["message"]["channel"] == "email":
                    out[r["id"]] = by_rid.get(f"<{run}-{r['id']}@harness.example.test>")
                else:
                    f = r["message"]["fields"]
                    out[r["id"]] = by_form.get((f["member_no"], f["email"]))
            return out
        settled = {"sent", "closed", "in_review"}
        while True:
            found = find()
            pending = [i for i, c in found.items() if not c or (c["state"] not in settled and not c["failed"])]
            if not pending or time.time() - t0 > a.timeout:
                break
            time.sleep(5)
    finally:
        call("POST", f"{DESK}/runs/current", {"run_id": None})
    elapsed = time.time() - t0

    # ---------- score ----------
    field_err = Counter()
    field_n = Counter()
    field_examples = defaultdict(list)
    rows = []
    for r in reqs:
        c = found.get(r["id"])
        row = {"id": r["id"], "kind": r["kind"], "truth_route": r["expect_route"]}
        if not c:
            row.update(outcome="lost", route=None)
            rows.append(row)
            continue
        row.update(case=c["id"], state=c["state"], failed=bool(c["failed"]), route=c["route"],
                   reasons=c["reasons"], last_error=c["last_error"])
        g = got_fields(c)
        for k in FIELDS:
            want = r["expect_fields"].get(k)
            if k in ("has_spouse", "requested_retirement_date", "has_question") and r["expect_fields"]["request_type"] != "retirement":
                continue                    # not scored on a request that is not for a pension
            field_n[k] += 1
            if norm(g.get(k)) != norm(want):
                field_err[k] += 1
                field_examples[k].append({"id": r["id"], "kind": r["kind"], "want": want, "got": g.get(k)})
        # amounts: the oracle on the record and the date the desk used
        if c.get("calc") and c.get("member"):
            m = members[c["member"]["member_no"]]
            try:
                o = oracle.expected({"dob": m["dob"], "joined": m["joined"], "earnings": m["earnings"],
                                     "spouse": m["spouse"]}, c["calc"]["retirement_date"])
                if o.get("monthly") is not None:
                    row["amount"] = {"desk": f"{c['calc']['monthly']:.2f}", "oracle": o["monthly"],
                                     "match": f"{c['calc']['monthly']:.2f}" == o["monthly"], "mid_month": mid_month(o),
                                     "desk_reduction_months": c["calc"]["reduction_months"],
                                     "oracle_reduction_months": o["reduction_months"]}
            except Exception as e:  # the oracle refuses what it was not given; report it, never fill it
                row["amount"] = {"oracle_refused": f"{e.__class__.__name__}: {e}"}
        rows.append(row)

    n = len(reqs)
    lost = [x for x in rows if x.get("outcome") == "lost"]
    failed = [x for x in rows if x.get("failed")]
    stp = [x for x in rows if x.get("state") == "sent" and x.get("route") == "clean"]
    review = [x for x in rows if x.get("route") == "review"]
    review_needed = [x for x in review if x["truth_route"] == "review"]
    clean = [x for x in rows if x.get("route") == "clean"]
    amounts = [x["amount"] for x in rows if "amount" in x and "match" in x["amount"]]
    mism = [x for x in amounts if not x["match"]]
    clean_wrong = [x for x in clean if x["truth_route"] == "review" or ("amount" in x and x["amount"].get("match") is False)]
    missed_review = [x for x in rows if x["truth_route"] == "review" and x.get("route") == "clean"]
    over_review = [x for x in review if x["truth_route"] == "clean"]

    ok_mail, mail = call("POST", f"{DESK}/reconcile/mailbox")
    ok_queue, queue = call("POST", f"{DESK}/reconcile/queue")
    ledger = [json.loads(x) for x in open("data/costs/ledger.jsonl", encoding="utf-8") if x.strip()]
    spend = [x for x in ledger if x.get("run_id") == run]
    usd = sum(x["usd"] for x in spend)
    calls_ok = sum(1 for x in spend if x["outcome"] == "ok")

    res = {"run": run, "split": a.split, "requests": n, "skipped_duplicate_forms": skipped, "seconds": round(elapsed),
           "straight_through": len(stp), "to_review": len(review), "review_needed": len(review_needed),
           "review_not_needed": len(over_review), "clean": len(clean), "clean_but_wrong": len(clean_wrong),
           "missed_review": len(missed_review), "failed": len(failed), "lost": len(lost),
           "field_errors": {k: [field_err[k], field_n[k]] for k in FIELDS}, "field_error_examples": field_examples,
           "amounts_compared": len(amounts), "amount_mismatches": len(mism),
           "amount_mismatches_mid_month": sum(1 for x in mism if x["mid_month"]),
           "amount_mismatches_other": sum(1 for x in mism if not x["mid_month"]),
           "mailbox_reconciliation": mail, "queue_reconciliation": queue,
           "model_calls": len(spend), "model_calls_ok": calls_ok, "usd": round(usd, 6),
           "usd_per_100_cases": round(usd / n * 100, 6) if n else None, "rows": rows}
    os.makedirs("docs/measurements", exist_ok=True)
    with open(f"docs/measurements/{run}.json", "w", encoding="utf-8") as f:
        json.dump(res, f, ensure_ascii=False, indent=1)
    pct = lambda k, d: f"{k}/{d} ({100 * k / d:.1f}%)" if d else f"{k}/0"
    lines = [f"# Measurement {run}", "",
             f"Split `{a.split}`, {n} requests (first {a.n} of `labelled/{a.split}.json`"
             f"{', less ' + str(len(skipped)) + ' web forms already submitted in an earlier run' if skipped else ''}), {round(elapsed)} s. "
             "No reviewer acted during the run. Every number below is counted from this run's cases, "
             f"`docs/measurements/{run}.json`, and the cost ledger.", "",
             "| Measure | Result |", "|---|---|",
             f"| Straight-through (sent, no human touch) | {pct(len(stp), n)} |",
             f"| Sent to review | {pct(len(review), n)} |",
             f"| of which the label says review was needed | {pct(len(review_needed), len(review))} |",
             f"| Clean by the label but sent to review | {len(over_review)} |",
             f"| Needed review by the label but went clean (missed) | {len(missed_review)} |",
             f"| Clean but wrong (missed review, or amount differs from the oracle) | {pct(len(clean_wrong), len(clean))} |",
             f"| Failed (error path) / lost (no case) | {len(failed)} / {len(lost)} |",
             f"| Amounts compared with the oracle | {len(amounts)} |",
             f"| Amount mismatches: reduction end date mid-month / other | {res['amount_mismatches_mid_month']} / {res['amount_mismatches_other']} |",
             f"| Mailbox reconciliation | {'ok' if ok_mail == 200 else 'FAILED'}: {mail.get('messages')} messages, {mail.get('mapped')} mapped |",
             f"| Model calls (ok / all) | {calls_ok} / {len(spend)} |",
             f"| Model cost | {usd:.6f} USD, {res['usd_per_100_cases']} USD per 100 cases |", "",
             "## Extraction error by field (errors / scored)", "", "| Field | Errors |", "|---|---|"]
    lines += [f"| {k} | {pct(field_err[k], field_n[k])} |" for k in FIELDS]
    lines += ["", "## Cases that went the wrong way", ""]
    for x in missed_review + over_review + failed + lost:
        lines.append(f"- {x['id']} ({x['kind']}): label {x['truth_route']}, desk {x.get('route')} "
                     f"{'; ' + '; '.join(x.get('reasons') or []) if x.get('reasons') else ''}"
                     f"{'; failed: ' + str(x.get('last_error')) if x.get('failed') else ''}")
    lines += ["", "Amount mismatches split by the open question on the reduction's end date (worked examples, question 1): "
              "the desk counts a part month, the oracle complete months. Neither side is changed until the author rules."]
    with open(f"docs/measurements/{run}.md", "w", encoding="utf-8") as f:
        f.write("\n".join(lines) + "\n")
    print("\n".join(lines[:22]))


if __name__ == "__main__":
    main()
