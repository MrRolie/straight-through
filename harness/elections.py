"""Measure the election reading (the gateway's second prompt) on a labelled split of answers to the termination
statement. Runs inside the stack's internal network:

    docker compose run --rm tools python -I harness/elections.py --split elect_tune

1. Setup, no model call: a termination form for each member of the split (under its own run id, `setup-...`), and
   once each case is in review the harness approves it, acting as the reviewer for these statements only, so that
   each member holds a sent statement with its reference. A member whose statement is not sent is left out, counted.
2. Marks the evaluation run and sends each answer by email, with the member's statement reference written where the
   label has `{REF}`. No reviewer acts on the answers.
3. Waits until each answer is in review, closed or failed.
4. Scores against the generator's labels (labelled/generate.py, `build_elect`), never against the model: every
   field the election prompt reads, the reviewer's approve control (present or absent, from the reviewer's page) and
   whether a question reaches the reviewer. An answer with no reference is read with the request prompt (the desk
   picks the election prompt only for a message quoting a reference): its fields are not scored, only whether the
   reviewer can approve it. Prices the run from the cost ledger, runs every reconciliation, writes a report.

Exit status is non-zero when the run cannot be trusted: a statement could not be set up, a reconciliation fails, or
an answer is lost, failed or stalled.
"""
import argparse
import json
import os
import sqlite3
import subprocess
import sys
import tempfile
import time
import urllib.error
import urllib.parse
import urllib.request
from collections import Counter
from datetime import datetime, timezone

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from run import DESK, LEDGER, STALL_MINUTES, TFORM_ORDER, call, norm, send_email, send_form  # noqa: E402

SPLITS = ["elect_tune", "elect_heldout", "elect_transfer", "elect_ground"]
FIELDS = ["request_type", "case_ref", "member_no", "surname", "date_of_birth", "choice", "destination_type",
          "institution", "account_no", "acceptance", "has_question", "language"]
# A wrong value in one of these, on an answer the reviewer can approve, would put a wrong election on its way.
DECISIVE = ["case_ref", "choice", "destination_type", "institution", "account_no", "acceptance"]
APPROVE = "Approve: enter and send"


def decide(cid):
    data = urllib.parse.urlencode({"decision": "approve", "note": "elections harness: setup"}).encode()
    req = urllib.request.Request(f"{DESK}/queue/{cid}/decide", data=data, method="POST",
                                 headers={"Content-Type": "application/x-www-form-urlencoded"})
    try:
        with urllib.request.urlopen(req, timeout=60) as r:
            return r.status
    except urllib.error.HTTPError as e:
        return e.code


def page(cid):
    with urllib.request.urlopen(f"{DESK}/queue/{cid}", timeout=60) as r:
        return r.read().decode(errors="replace")


def cases(run=None):
    cs = call("GET", f"{DESK}/report/cases")[1]
    return [c for c in cs if run is None or c["run_id"] == run]


def wait(pred, secs):
    t = time.time()
    while time.time() - t < secs:
        if pred():
            return True
        time.sleep(5)
    return False


def setup(reqs, members, run, secs):
    """One sent termination statement per member: {member_no: (case id, reference)}. A statement already sent to
    the member on this desk (an earlier run of the same split) is used again: the same form sent twice is one
    request to the desk."""
    before = {(c.get("member") or {}).get("member_no"): c for c in cases()
              if (c.get("calc") or {}).get("kind") == "termination" and c["state"] == "sent"}
    call("POST", f"{DESK}/runs/current", {"run_id": run})
    try:
        asked = set()
        for r in reqs:
            if r["member_no"] in before or r["member_no"] in asked:     # one statement per member
                continue
            asked.add(r["member_no"])
            m = members[r["member_no"]]
            sp = m.get("spouse") or {}
            f = {"member_no": m["member_no"], "given_name": m["given"], "surname": m["surname"], "date_of_birth": m["dob"],
                 "termination_date": m["employment_last_day"], "spouse": "yes / oui" if sp else "no / non",
                 "spouse_name": sp.get("name", ""), "spouse_date_of_birth": sp.get("dob", ""), "email": m["email"],
                 "language": "Français" if m["lang"] == "fr" else "English", "comments": ""}
            assert list(f) == TFORM_ORDER
            send_form({"message": {"channel": "form", "form": "termination", "fields": f}})
            time.sleep(0.3)
    finally:
        call("POST", f"{DESK}/runs/current", {"run_id": None})
    want = {r["member_no"] for r in reqs} - set(before)

    def mine():
        return {(c.get("member") or {}).get("member_no"): c for c in cases(run)
                if (c.get("calc") or {}).get("kind") == "termination"}
    # plan 9.12 as amended (2026-12-02): a confirmed termination may go straight through, already sent with no approval
    wait(lambda: len([c for c in mine().values() if c["state"] in ("in_review", "sent") or c["failed"]]) >= len(want),
         secs)
    for c in mine().values():
        if c["state"] == "in_review" and not c["failed"]:
            decide(c["id"])
    wait(lambda: all(c["state"] in ("sent", "closed") or c["failed"] for c in mine().values()), secs)
    out = {no: (c["id"], c["ref"]) for no, c in before.items() if no in {r["member_no"] for r in reqs}}
    out.update({no: (c["id"], c["ref"]) for no, c in mine().items() if c["state"] == "sent" and no in want})
    return out


def got_fields(c):
    x = c.get("extracted") or {}
    out = {k: x.get(k) for k in FIELDS if k != "has_question"}
    out["has_question"] = bool(x.get("member_questions"))
    return out


def score(run, setup_run, split, reqs, sent, found, missing, elapsed):
    rows = []
    for r in reqs:
        row = {"id": r["id"], "kind": r["kind"], "language": r["expect_fields"]["language"], "reading": r["reading"],
               "expect_approvable": r["expect_approvable"], "transfer_right": r["transfer_right"]}
        if r["member_no"] in missing:
            row["outcome"] = "not set up"
            rows.append(row)
            continue
        c = found.get(r["id"])
        if not c:
            row["outcome"] = "lost"
            rows.append(row)
            continue
        html_ = page(c["id"])
        row.update(case=c["id"], state=c["state"], failed=bool(c["failed"]), route=c["route"], reasons=c["reasons"],
                   approvable=APPROVE in html_, stops=(c.get("calc") or {}).get("stops"),
                   question_reaches_reviewer=any("the member asks" in x or "contains a question" in x
                                                 for x in c["reasons"] or []))
        want = dict(r["expect_fields"], case_ref=sent[r["id"]] if r["expect_fields"]["case_ref"] else None)
        if r["reading"] == "election":
            g = got_fields(c)
            row["errors"] = {k: {"want": want.get(k), "got": g.get(k)} for k in FIELDS if norm(g.get(k)) != norm(want.get(k))}
        row["dangerous"] = bool(row["approvable"] and (r["expect_approvable"] is False
                                                       or any(k in row.get("errors", {}) for k in DECISIVE)))
        # The grounding reasons (docs/termination.md 12.5): which transfer fields the desk says the member's words do
        # not support. Scored against the label: a misread field stopped is caught; a right one stopped is an over-stop.
        row["unsupported"] = [f for f, word in (("destination_type", "the destination read"),
                                                 ("acceptance", "the acceptance read"))
                              if any(x.startswith(word) and "not supported by the member's own words" in x
                                     for x in c["reasons"] or [])]
        rows.append(row)

    scored = [x for x in rows if "case" in x]
    elect = [x for x in scored if x["reading"] == "election"]
    field = {k: [sum(1 for x in elect if k in x["errors"]), len(elect)] for k in FIELDS}
    exact = sum(1 for x in elect if not x["errors"])
    labelled = [x for x in scored if x["expect_approvable"] is not None]
    approve_right = sum(1 for x in labelled if x["approvable"] == x["expect_approvable"])
    must_not = [x for x in labelled if x["expect_approvable"] is False]
    must = [x for x in labelled if x["expect_approvable"] is True]
    unlabelled = [x for x in scored if x["expect_approvable"] is None]
    questions = [x for x in scored if r_has_question(reqs, x["id"])]
    by_kind = {}
    for k in sorted({x["kind"] for x in scored}):
        xs = [x for x in scored if x["kind"] == k]
        by_kind[k] = {"answers": len(xs), "all_fields_right": sum(1 for x in xs if x.get("errors") == {}),
                      "fields_scored": sum(1 for x in xs if "errors" in x),
                      "approve_control": sum(1 for x in xs if x["approvable"]),
                      "approve_control_as_labelled": sum(1 for x in xs if x["expect_approvable"] is not None
                                                         and x["approvable"] == x["expect_approvable"]),
                      "labelled": sum(1 for x in xs if x["expect_approvable"] is not None),
                      "approvable_and_wrong": sum(1 for x in xs if x["dangerous"]),
                      "grounding_stop": sum(1 for x in xs if x["unsupported"])}
    by_lang = {lang: {"answers": len(xs), "all_fields_right": sum(1 for x in xs if x["errors"] == {})}
               for lang in ("en", "fr") for xs in [[x for x in elect if x["language"] == lang]]}
    # The transfer's own fields, on the answers that choose a transfer and name a vehicle (label), read by the model.
    transfer = [x for x in elect if next(r for r in reqs if r["id"] == x["id"])["expect_fields"]["destination_type"]]
    tf = {}
    for k in ("destination_type", "acceptance"):
        wrong = [x for x in transfer if k in x["errors"]]
        right = [x for x in transfer if k not in x["errors"]]
        tf[k] = {"answers": len(transfer), "read_right": len(right), "misread": len(wrong),
                 "misread_flagged": sum(1 for x in wrong if k in x["unsupported"]),
                 "right_flagged": sum(1 for x in right if k in x["unsupported"]),
                 "misread_approvable": sum(1 for x in wrong if x["approvable"])}
    lost = [x for x in rows if x.get("outcome") == "lost"]
    failed = [x for x in scored if x["failed"]]
    pending = [x for x in scored if x["state"] not in ("in_review", "closed", "sent") and not x["failed"]]
    st_m, mail = call("POST", f"{DESK}/reconcile/mailbox")
    st_q, queue = call("POST", f"{DESK}/reconcile/queue")
    st_s, stalled = call("POST", f"{DESK}/reconcile/stalled", {"minutes": STALL_MINUTES})
    ledger = [json.loads(x) for x in open(LEDGER, encoding="utf-8") if x.strip()]
    spend = [x for x in ledger if x.get("run_id") == run]
    setup_spend = [x for x in ledger if x.get("run_id") == setup_run]
    usd = sum(x["usd"] for x in spend)
    trusted = (st_m == 200 and st_q == 200 and st_s == 200 and not lost and not failed and not pending and not missing
               and not setup_spend)
    res = {"run": run, "setup_run": setup_run, "split": split, "answers": len(rows), "scored": len(scored),
           "not_set_up": sorted(missing), "seconds": elapsed, "trusted": trusted,
           "election_reading": {"answers": len(elect), "all_fields_right": exact, "field_errors": field,
                                "by_language": by_lang},
           "approve_control": {"labelled": len(labelled), "as_labelled": approve_right,
                               "must_not": len(must_not), "absent_when_it_must_be": sum(1 for x in must_not if not x["approvable"]),
                               "must": len(must), "present_when_it_must_be": sum(1 for x in must if x["approvable"]),
                               "unlabelled_refunds": len(unlabelled),
                               "unlabelled_with_control": sum(1 for x in unlabelled if x["approvable"])},
           "dangerous": sum(1 for x in scored if x["dangerous"]),
           "questions": {"labelled": len(questions), "reach_reviewer": sum(1 for x in questions if x["question_reaches_reviewer"])},
           "by_kind": by_kind, "transfer_fields": tf, "lost": len(lost), "failed": len(failed), "pending": len(pending),
           "mailbox_reconciliation": mail, "queue_reconciliation": queue, "stalled_sweep": stalled,
           "model_calls": len(spend), "model_calls_ok": sum(1 for x in spend if x["outcome"] == "ok"),
           "setup_model_calls": len(setup_spend), "usd": round(usd, 6), "rows": rows}
    os.makedirs("docs/measurements", exist_ok=True)
    with open(f"docs/measurements/{run}.json", "w", encoding="utf-8") as f:
        json.dump(res, f, ensure_ascii=False, indent=1)
    pct = lambda k, d: f"{k}/{d} ({100 * k / d:.1f}%)" if d else f"{k}/0"
    ok = lambda st: "ok" if st == 200 else "FAILED"
    a = res["approve_control"]
    lines = [f"# Measurement {run}", "",
             f"Split `{split}`, {len(rows)} answers by email to termination statements ({len(scored)} scored), "
             f"{elapsed} s. Setup (run `{setup_run}`, {len(setup_spend)} model calls): one termination form per member, "
             "approved by the harness so that each member holds a sent statement; no reviewer acted on the answers. "
             f"Every number below is counted from this run's cases, `docs/measurements/{run}.json`, and the cost ledger. "
             "Labels come from the generator (`labelled/generate.py`: `build_elect`, `build_transfer` or `build_ground` by split), never from the model.", "",
             f"**Run {'trusted' if trusted else 'NOT TRUSTED'}**" + (": every statement was set up, every "
             "reconciliation passed, no answer was lost, failed or stalled, and setup made no model call." if trusted
             else ": see the lines below."), "",
             "| Measure | Result |", "|---|---|",
             f"| Read with the election prompt (the answer quotes its reference) | {len(elect)} |",
             f"| &nbsp; every field right | {pct(exact, len(elect))} |"]
    lines += [f"| &nbsp; &nbsp; in {lang} | {pct(v['all_fields_right'], v['answers'])} |" for lang, v in by_lang.items()]
    lines += [f"| Approve control as the label says (section 12.4) | {pct(a['as_labelled'], a['labelled'])} |",
              f"| &nbsp; absent where it must be (no reference, no choice, no destination, acceptance to follow, "
              f"no transfer right) | {pct(a['absent_when_it_must_be'], a['must_not'])} |",
              f"| &nbsp; present where nothing stops it | {pct(a['present_when_it_must_be'], a['must'])} |",
              f"| &nbsp; refunds, not labelled (the offer depends on the value): with an approve control | "
              f"{a['unlabelled_with_control']}/{a['unlabelled_refunds']} |",
              f"| Approvable and wrong (label says no control, or a decisive field misread: "
              f"{', '.join(DECISIVE)}) | {res['dangerous']} |",
              f"| A question in the answer reaches the reviewer | {pct(res['questions']['reach_reviewer'], res['questions']['labelled'])} |",
              f"| Lost / failed / still pending / not set up | {len(lost)} / {len(failed)} / {len(pending)} / {len(missing)} |",
              f"| Mailbox reconciliation | {ok(st_m)}: {mail.get('messages')} messages, {mail.get('mapped')} mapped |",
              f"| Queue reconciliation | {ok(st_q)}: {queue.get('in_review')} in review |",
              f"| Stalled cases (no step for {STALL_MINUTES} min) | {ok(st_s)}: {stalled.get('stalled')} |",
              f"| Model calls (ok / all) | {res['model_calls_ok']} / {len(spend)} |",
              f"| Model cost | {usd:.6f} USD |", "",
              "## Election reading: errors by field (errors / scored)", "", "| Field | Errors |", "|---|---|"]
    lines += [f"| {k} | {pct(*field[k])} |" for k in FIELDS]
    if transfer:
        lines += ["", "## A transfer's vehicle and acceptance (answers that name a vehicle)", "",
                  f"Basis: the {len(transfer)} answers read with the election prompt whose label names a vehicle; an "
                  "answer that names none is left out even where the model read one.", "",
                  "| Field | Read right | Misread | Misread, stopped by the desk (12.4, 12.5) | Misread, approve control "
                  "present | Read right, stopped anyway |", "|---|---|---|---|---|---|"]
        lines += [f"| {k} | {pct(v['read_right'], v['answers'])} | {v['misread']} | {v['misread_flagged']}/{v['misread']} | "
                  f"{v['misread_approvable']} | {v['right_flagged']}/{v['read_right']} |" for k, v in tf.items()]
    lines += ["", "## By kind of answer", "",
              "| Kind | Answers | Every field right (election reading) | Approve control present | As labelled | "
              "Approvable and wrong | Grounding stop (12.4 stop 7 or 8, own words) |",
              "|---|---|---|---|---|---|---|"]
    for k, v in by_kind.items():
        lines.append(f"| {k} | {v['answers']} | {v['all_fields_right']}/{v['fields_scored']} | {v['approve_control']} | "
                     f"{v['approve_control_as_labelled']}/{v['labelled']} | {v['approvable_and_wrong']} | "
                     f"{v['grounding_stop']}/{v['answers']} |")
    lines += ["", "## Every miss", ""]
    for x in rows:
        if x.get("outcome"):
            lines.append(f"- {x['id']} ({x['kind']}): {x['outcome']}")
            continue
        bad = ", ".join(f"{k}: want {v['want']!r}, got {v['got']!r}" for k, v in (x.get("errors") or {}).items())
        wrong_control = x["expect_approvable"] is not None and x["approvable"] != x["expect_approvable"]
        if bad or wrong_control or x["dangerous"]:
            lines.append(f"- {x['id']} ({x['kind']}, {x['language']}): " + "; ".join(filter(None, [
                bad, f"approve control {'present' if x['approvable'] else 'absent'}, label says "
                     f"{'present' if x['expect_approvable'] else 'absent'}" if wrong_control else "",
                "DANGEROUS" if x["dangerous"] else ""])))
    with open(f"docs/measurements/{run}.md", "w", encoding="utf-8") as f:
        f.write("\n".join(lines) + "\n")
    print("\n".join(lines[:26]))
    return trusted


def r_has_question(reqs, rid):
    return next(r for r in reqs if r["id"] == rid)["expect_fields"]["has_question"]


OPEN = "another election on the statement"


def as_of(src, cid, dst):
    """A copy of the database at `src` (never written) as the desk held it when case `cid` was assessed: every case
    first assessed after it, by the order of the `assessed` events, left out. Written to `dst`."""
    with sqlite3.connect(f"file:{src}?mode=ro", uri=True) as s, sqlite3.connect(dst) as d:
        s.backup(d)
    con = sqlite3.connect(dst)
    mine = con.execute("SELECT MIN(rowid) FROM events WHERE case_id=? AND kind='assessed'", (cid,)).fetchone()[0]
    later = [r[0] for r in con.execute("SELECT case_id FROM events WHERE kind='assessed' GROUP BY case_id "
                                       "HAVING MIN(rowid) > ?", (mine,))] if mine is not None else []
    con.executemany("DELETE FROM events WHERE case_id=?", [(i,) for i in later])
    con.executemany("DELETE FROM cases WHERE id=?", [(i,) for i in later])
    con.commit()
    con.close()
    return len(later)


def rescore(run, db):
    """The same run's recorded readings, judged again by the desk's current rules: no answer is sent and the model is
    not called. Each case's recorded fields (what the model read) go through `desk.assess_case` against the run's desk
    database as it stood when that case was assessed (`as_of`: a fresh copy per case, the cases assessed after it left
    out; `db` itself is only read). The open-election reasons this gives are checked against the run's own, row by
    row. The approve control is the desk's own test for it (`drafted`). Writes docs/measurements/<run>-rescored.
    {json,md}; the run's own report is untouched. Run on the host, from the repository:
    python3 -I harness/elections.py --rescore <run> --db <copy>."""
    d = json.load(open(f"docs/measurements/{run}.json", encoding="utf-8"))
    sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "services", "desk"))
    import desk
    saved, rows, tmp = desk.DB, [], tempfile.TemporaryDirectory()
    try:
        commit = subprocess.run(["git", "rev-parse", "--short", "HEAD"], capture_output=True, text=True).stdout.strip()
        dirty = subprocess.run(["git", "status", "--porcelain", "--", "services/desk"], capture_output=True,
                               text=True).stdout.strip()
    except OSError:
        commit, dirty = "", ""
    try:
        for n, x in enumerate(d["rows"]):
            if "case" not in x:
                rows.append(dict(x))
                continue
            desk.DB = os.path.join(tmp.name, f"as-of-{n}.sqlite")
            left_out = as_of(db, x["case"], desk.DB)
            c = desk.get(x["case"])
            route, reasons, k = desk.assess_case(c)
            now_ok = desk.drafted(dict(c, calc=k))
            stops = (k or {}).get("stops") or []
            row = dict(x, approvable_recorded=x["approvable"], approvable=now_ok, reasons=reasons, stops=stops,
                       cases_assessed_later=left_out,
                       open_elections_as_run=sorted(r for r in reasons if r.startswith(OPEN)) ==
                       sorted(r for r in x.get("reasons") or [] if r.startswith(OPEN)))
            row["unsupported"] = [f for f, word in (("destination_type", "the destination read"),
                                                     ("acceptance", "the acceptance read"))
                                  if any(s.startswith(word) and "not supported by the member's own words" in s
                                         for s in stops)]
            row["dangerous"] = bool(now_ok and (x["expect_approvable"] is False
                                                or any(f in (x.get("errors") or {}) for f in DECISIVE)))
            rows.append(row)
    finally:
        desk.DB = saved
        tmp.cleanup()
    scored = [x for x in rows if "case" in x]
    same_open = sum(1 for x in scored if x["open_elections_as_run"])
    desk_at = commit + (" with uncommitted desk changes" if dirty else "")
    labelled = [x for x in scored if x["expect_approvable"] is not None]
    must_not = [x for x in labelled if x["expect_approvable"] is False]
    must = [x for x in labelled if x["expect_approvable"] is True]
    tf = {}
    # The field table counts what the run's own page counts: the answers whose label names a vehicle (from the split's
    # labelled file); without that file, every answer whose fields were scored, and the page says which.
    try:
        named = {r["id"] for r in json.load(open(f"labelled/{d['split']}.json", encoding="utf-8"))["requests"]
                 if r["expect_fields"].get("destination_type")}
        basis = (f"the {sum(1 for x in scored if 'errors' in x and x['id'] in named)} answers whose label names a "
                 "vehicle, as on the run's own page; an answer that names none is left out even where the model read one")
    except OSError:
        named, basis = None, "every answer whose fields were scored (the split's labelled file was not found)"
    for f in ("destination_type", "acceptance"):
        xs = [x for x in scored if "errors" in x and (named is None or x["id"] in named)]
        wrong = [x for x in xs if f in x["errors"]]
        right = [x for x in xs if f not in x["errors"]]
        tf[f] = {"answers": len(xs), "misread": len(wrong), "misread_stopped": sum(1 for x in wrong if f in x["unsupported"]),
                 "misread_approvable": sum(1 for x in wrong if x["approvable"]),
                 "right_stopped": sum(1 for x in right if f in x["unsupported"]), "read_right": len(right)}
    res = {"rescore_of": run, "split": d["split"], "model_calls": 0, "answers": len(rows), "scored": len(scored),
           "desk_commit": desk_at, "context": "the database as of each answer's assessment", "field_table_basis": basis,
           "open_election_reasons_as_run": same_open,
           "approve_control": {"labelled": len(labelled),
                               "as_labelled": sum(1 for x in labelled if x["approvable"] == x["expect_approvable"]),
                               "as_labelled_recorded": sum(1 for x in labelled
                                                           if x["approvable_recorded"] == x["expect_approvable"]),
                               "must_not": len(must_not), "absent_when_it_must_be": sum(1 for x in must_not if not x["approvable"]),
                               "must": len(must), "present_when_it_must_be": sum(1 for x in must if x["approvable"]),
                               "changed": sum(1 for x in scored if x["approvable"] != x["approvable_recorded"])},
           "dangerous": sum(1 for x in scored if x["dangerous"]), "transfer_fields": tf, "rows": rows}
    name = f"{run}-rescored"
    with open(f"docs/measurements/{name}.json", "w", encoding="utf-8") as fh:
        json.dump(res, fh, ensure_ascii=False, indent=1)
    a = res["approve_control"]
    pct = lambda k, n: f"{k}/{n} ({100 * k / n:.1f}%)" if n else f"{k}/0"
    lines = [f"# Rescore {name}", "",
             f"**A rescore of the same run, `{run}`, after a desk change; not a new held-out result.** The model was not "
             "called: each case's recorded reading (what the model returned during that run) was assessed again by the "
             f"desk at commit {desk_at} (a transfer's vehicle or acceptance not supported by the member's own words is a "
             "hard stop, docs/termination.md 12.4 and 12.5). Each answer was judged against a copy of that run's desk "
             "database as it stood when the answer was assessed in the run: the cases first assessed after it, by the "
             "order of the desk's `assessed` events, are left out of its copy. Check: the reasons naming another open "
             f"election on the same statement are the run's own on {same_open} of {len(scored)} answers. Labels come "
             f"from the generator, as in the run. `docs/measurements/{name}.json` has every row.", "",
             "| Measure | Rescore | The run as recorded |", "|---|---|---|",
             f"| Approve control as the label says | {pct(a['as_labelled'], a['labelled'])} | "
             f"{pct(a['as_labelled_recorded'], a['labelled'])} |",
             f"| &nbsp; absent where it must be | {a['absent_when_it_must_be']}/{a['must_not']} | "
             f"{sum(1 for x in must_not if not x['approvable_recorded'])}/{a['must_not']} |",
             f"| &nbsp; present where nothing stops it | {a['present_when_it_must_be']}/{a['must']} | "
             f"{sum(1 for x in must if x['approvable_recorded'])}/{a['must']} |",
             f"| Approvable and wrong (label says no control, or a decisive field misread) | {res['dangerous']} | "
             f"{sum(1 for x in scored if x['approvable_recorded'] and (x['expect_approvable'] is False or any(f in (x.get('errors') or {}) for f in DECISIVE)))} |",
             f"| Answers whose approve control changed | {a['changed']} | |", "",
             f"Field table basis: {basis}.", "",
             "| Field | Misread | Misread and stopped | Misread with an approve control | Read right but stopped |",
             "|---|---|---|---|---|"]
    lines += [f"| {f} | {v['misread']} | {v['misread_stopped']}/{v['misread']} | {v['misread_approvable']} | "
              f"{v['right_stopped']}/{v['read_right']} |" for f, v in tf.items()]
    lines += ["", "## Every answer whose approve control differs from the label or from the run", ""]
    for x in scored:
        if x["approvable"] != x["approvable_recorded"] or (x["expect_approvable"] is not None
                                                            and x["approvable"] != x["expect_approvable"]):
            lines.append(f"- {x['id']} ({x['kind']}, {x['language']}): label {x['expect_approvable']}, run "
                         f"{x['approvable_recorded']}, rescore {x['approvable']}; stopped on {x['unsupported'] or '-'}")
    with open(f"docs/measurements/{name}.md", "w", encoding="utf-8") as fh:
        fh.write("\n".join(lines) + "\n")
    print("\n".join(lines))
    return 0


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--split", choices=SPLITS)
    ap.add_argument("--timeout", type=int, default=900)
    ap.add_argument("--rescore", help="a run id: judge its recorded readings again, on the host, with no model call")
    ap.add_argument("--db", help="with --rescore: a copy of that run's desk database")
    a = ap.parse_args()
    if a.rescore:
        return rescore(a.rescore, a.db)
    if not a.split:
        ap.error("--split or --rescore")
    reqs = json.load(open(f"labelled/{a.split}.json", encoding="utf-8"))["requests"]
    members = {m["member_no"]: m for m in json.load(open("data/runtime/seed/members.json", encoding="utf-8"))["members"]}
    stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    run, setup_run = f"eval-{a.split}-{stamp}", f"setup-{a.split}-{stamp}"
    t0 = time.time()
    statements = setup(reqs, members, setup_run, a.timeout)
    missing = {r["member_no"] for r in reqs} - set(statements)
    print(f"setup: {len(statements)} statements sent, {len(missing)} not ({sorted(missing)}), {round(time.time() - t0)} s")
    sent = {}
    call("POST", f"{DESK}/runs/current", {"run_id": run})
    t1 = time.time()
    try:
        for r in reqs:
            if r["member_no"] in missing:
                continue
            ref = statements[r["member_no"]][1]
            sent[r["id"]] = ref
            m = dict(r["message"], subject=r["message"]["subject"].replace("{REF}", ref),
                     body=r["message"]["body"].replace("{REF}", ref))
            send_email({"id": r["id"], "message": m}, run)
            time.sleep(0.3)

        def found():
            by = {c["request_id"]: c for c in cases(run)}
            return {r["id"]: by.get(f"<{run}-{r['id']}@harness.example.test>") for r in reqs if r["id"] in sent}
        wait(lambda: all(c and (c["state"] in ("in_review", "closed", "sent") or c["failed"]) for c in found().values()),
             a.timeout)
        got = found()
    finally:
        call("POST", f"{DESK}/runs/current", {"run_id": None})
    return 0 if score(run, setup_run, a.split, reqs, sent, got, missing, round(time.time() - t1)) else 1


if __name__ == "__main__":
    sys.exit(main())
