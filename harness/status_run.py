"""Measure the member-status update (version 3.0, docs/termination.md R92) on a status split: retirements,
terminations and members' answers to a termination statement. Runs inside the stack's internal network, in phases,
each under ten minutes (the run's facts are kept in data/runtime/status-run-<split>.json between them):

    docker compose run --rm tools python -I harness/status_run.py --split status_heldout --phase setup
    docker compose run --rm tools python -I harness/status_run.py --split status_heldout --phase send
    docker compose run --rm tools python -I harness/status_run.py --split status_heldout --phase approve
    docker compose run --rm tools python -I harness/status_run.py --split status_heldout --phase score

1. setup, with no model call: a termination form for each member who answers, under a run id of its own (`setup-...`),
   and where the desk routes one to a person a scripted approval stands in for the reviewer (no person decides; as
   harness/elections.py does), so each answering member holds a sent statement and its reference. The page counts
   these setup statements apart from the split.
   send: the evaluation run: every request sent as it would arrive (run.py's email and web form; an answer by email
   with its statement's reference written where the label has {REF}). No reviewer acts. Waits until each case is
   sent, waiting for a reviewer, closed or failed, then reads every member's status from the old system's screens:
   the no-reviewer snapshot.
2. approve: every answer goes to a person (EVERY_ELECTION_TO_REVIEW). A scripted approval stands in for the
   reviewer; no person decides: the harness approves each answer whose reviewer's page shows the approve control, and
   nothing else, and waits until each is sent or failed. These cases are counted apart, never in the no-person counts.
4. render (no stack): `--report docs/measurements/status-<run>.json [--note ...]` writes the page again from a saved
   run's JSON.
3. score: run.py's score on the retirements and terminations (its report, with its own status block), and the status
   of every case of the split and of every setup statement, read from the old system's screens through the robot,
   against the separate calculator's (verify/status.py) on the label's member and request: a case sent must show one
   change on its benefit file equal to it; a case routed to a person and not approved must have changed nothing.

Exit status is non-zero when the run cannot be trusted: a statement could not be set up, a case is lost, failed or
stalled, a reconciliation fails, or a member's status could not be read.
"""
import argparse
import json
import os
import sys
import time
from collections import Counter
from datetime import datetime, timezone

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import elections  # noqa: E402
import run  # noqa: E402
from run import DESK, LEDGER, call, send_email, send_form  # noqa: E402

SPLITS = ["status_tune", "status_heldout"]
VSTATUS = run.VSTATUS


def state_file(split):
    return f"data/runtime/status-run-{split}.json"


def load(split):
    with open(state_file(split), encoding="utf-8") as f:
        return json.load(f)


def save(split, st):
    with open(state_file(split), "w", encoding="utf-8") as f:
        json.dump(st, f, indent=1)


def cases_of(run_id):
    return [c for c in call("GET", f"{DESK}/report/cases")[1] if c["run_id"] == run_id]


def collect(run_id, reqs):
    """Every request's case: emails by their Message-ID, forms by their fields (run.collect)."""
    return run.collect(run_id, reqs, set())


def phase_setup(a, reqs, members):
    answers = [r for r in reqs if r["family"] == "answer"]
    stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    run_id, setup_run = f"eval-{a.split}-{stamp}", f"setup-{a.split}-{stamp}"
    t0 = time.time()
    statements = elections.setup(answers, members, setup_run, a.timeout) if answers else {}
    missing = sorted({r["member_no"] for r in answers} - set(statements))
    st = {"split": a.split, "run": run_id, "setup_run": setup_run, "statements": statements, "missing": missing,
          "setup_seconds": round(time.time() - t0)}
    save(a.split, st)
    print(json.dumps({k: st[k] for k in ("run", "setup_run", "missing", "setup_seconds")}, indent=1),
          f"\n{len(statements)} statements set up")
    return 0 if not missing else 1


def phase_send(a, reqs, members):
    st = load(a.split)
    if "sent_days" in st:
        raise SystemExit(f"{a.split}: run {st['run']} was already sent; a split is sent once")
    run_id, setup_run, statements, missing = st["run"], st["setup_run"], st["statements"], st["missing"]
    seen = {run.form_key(c["form_fields"] or {}, c["text"]) for c in call("GET", f"{DESK}/report/cases")[1]
            if c["source"] == "form" and c["form_fields"]}
    skipped = sorted(r["id"] for r in reqs if r["message"]["channel"] == "form" and run.req_form_key(r) in seen)
    sent_days, refs = {}, {}
    call("POST", f"{DESK}/runs/current", {"run_id": run_id})
    t1 = time.time()
    try:
        for r in reqs:
            if r["id"] in skipped or (r["family"] == "answer" and r["member_no"] in missing):
                continue
            day = run.send_day().isoformat()
            if r.get("request"):
                r["request"] = dict(r["request"], received=day)
            if r["family"] == "answer":
                ref = statements[r["member_no"]][1]
                refs[r["id"]] = ref
                m = dict(r["message"], subject=r["message"]["subject"].replace("{REF}", ref),
                         body=r["message"]["body"].replace("{REF}", ref))
                send_email({"id": r["id"], "message": m}, run_id)
            elif r["message"]["channel"] == "email":
                send_email(r, run_id)
            else:
                send_form(r)
            sent_days[r["id"]] = day
            time.sleep(0.3)
        while True:
            found = collect(run_id, [r for r in reqs if r["id"] in sent_days])
            pending = [i for i, c in found.items()
                       if not c or (c["state"] not in ("sent", "closed", "in_review") and not c["failed"])]
            if not pending or time.time() - t1 > a.timeout:
                break
            time.sleep(5)
    finally:
        call("POST", f"{DESK}/runs/current", {"run_id": None})
    found = collect(run_id, [r for r in reqs if r["id"] in sent_days])
    setup_cases = [c for c in cases_of(setup_run) if c["state"] == "sent"]
    snapshot = score(reqs, found, members, sent_days, statements, setup_cases)
    st.update(skipped=skipped, sent_days=sent_days, refs=refs, send_seconds=round(time.time() - t1),
              pending_at_end=pending, no_reviewer=snapshot)
    save(a.split, st)
    print(json.dumps({k: st[k] for k in ("run", "setup_run", "missing", "skipped", "setup_seconds", "send_seconds",
                                         "pending_at_end")}, indent=1))
    print(json.dumps(summary(snapshot), indent=1))
    return 0 if not missing and not pending else 1


def phase_approve(a, reqs, members):
    st = load(a.split)
    answers = [r for r in reqs if r["family"] == "answer" and r["id"] in st["sent_days"]]
    found = collect(st["run"], answers)
    approved, shown = [], {}
    for r in answers:
        c = found.get(r["id"])
        if not c or c["state"] != "in_review" or c["failed"]:
            continue
        shown[r["id"]] = elections.APPROVE in elections.page(c["id"])
        if shown[r["id"]]:
            status = elections.decide(c["id"])
            approved.append({"id": r["id"], "case": c["id"], "status": status})
    ids = {x["id"] for x in approved}
    t = time.time()
    while time.time() - t < a.timeout:
        found = collect(st["run"], answers)
        if all(found[i] and (found[i]["state"] == "sent" or found[i]["failed"]) for i in ids):
            break
        time.sleep(5)
    st.update(approved=approved, approve_control=shown, approve_seconds=round(time.time() - t))
    save(a.split, st)
    print(json.dumps({"approved": len(approved), "with the control": sum(shown.values()), "answers in review": len(shown),
                      "sent": sum(1 for i in ids if found[i] and found[i]["state"] == "sent"),
                      "failed": sum(1 for i in ids if found[i] and found[i]["failed"])}, indent=1))
    return 0 if all(found[i] and found[i]["state"] == "sent" for i in ids) else 1


def expected(r, members, sent_days):
    """The separate calculator's status for the case of request `r` (verify/status.py), on the label's member and
    request: (expected, why), expected None when it gives no figure or the case changes no status."""
    m = members[r["member_no"]]
    if r["family"] == "retirement":
        return run.expected_status(r, {}, members)
    if r["family"] == "termination":
        return term_status(m, r["request"]["termination_date"], r["request"])
    choice = r["expect_fields"].get("choice")
    if not choice:
        return None, "no election in the answer"
    last = m["employment_last_day"]
    deferred, why = deferred_monthly(m, last)
    if deferred is None and choice == "deferred":
        return None, why
    return VSTATUS.answer(choice, sent_days[r["id"]], deferred), None


def deferred_monthly(m, last, request=None):
    import termination as oracle_term                     # verify/termination.py, the separate calculator
    req = request or {"termination_date": last, "received": last, "record_last_day": m.get("employment_last_day"),
                      "channel": "form"}
    try:
        o = oracle_term.expected_termination({"dob": m["dob"], "joined": m["joined"], "earnings": m["earnings"],
                                              "spouse": m["spouse"], "sex": m["sex"]}, last, req)
    except Exception as e:
        return None, f"{e.__class__.__name__}: {e}"
    return o.get("deferred_monthly_cents"), None if o.get("deferred_monthly_cents") is not None else "no deferred pension"


def term_status(m, last, request=None):
    cents, why = deferred_monthly(m, last, request)
    return (VSTATUS.termination(last, cents), None) if cents is not None else (None, why)


def score(reqs, found, members, sent_days, statements, setup_cases):
    """The status block (run.score_status) of the split's cases, per family, and of the setup statements."""
    rows = [{"id": r["id"]} for r in reqs if r["id"] in found]
    expect = {r["id"]: expected(r, members, sent_days) for r in reqs if r["id"] in found}
    by_member = {(c.get("member") or {}).get("member_no"): c for c in setup_cases}
    setup = {f"setup-{no}": c for no, c in by_member.items() if no in statements}
    for key, c in setup.items():
        m = members[key[6:]]
        expect[key] = term_status(m, m["employment_last_day"])
        rows.append({"id": key})
    allfound = dict(found, **setup)
    st = run.score_status(rows, allfound, expect)
    family = {r["id"]: r["family"] for r in reqs}
    family.update({k: "setup statement" for k in setup})
    for x in st["cases"]:
        x["family"] = family.get(x["id"])
    st["by_family"] = {f: dict(Counter(x["verdict"] for x in st["cases"] if x["family"] == f))
                       for f in ("retirement", "termination", "answer", "setup statement")}
    return st


def summary(st):
    return {k: st[k] for k in ("right", "wrong", "not_compared", "no_change_due", "sent", "routed", "routed_changed",
                               "failed", "failed_changed", "double_changes", "unreadable", "members")} | \
        {"by_family": st["by_family"]}


def phase_score(a, reqs, members):
    st = load(a.split)
    sent = [r for r in reqs if r["id"] in st["sent_days"]]
    found = collect(st["run"], sent)
    setup_cases = [c for c in cases_of(st["setup_run"]) if c["state"] == "sent"]
    final = score(reqs, found, members, st["sent_days"], st["statements"], setup_cases)
    # the retirements and terminations through run.py's own scoring (its report, with its own status block)
    others = [r for r in sent if r["family"] != "answer"]
    sent_days = {r["id"]: st["sent_days"][r["id"]] for r in others if r.get("request")}
    note = (f"The retirements and terminations of `{a.split}` (run `{st['run']}`); the answers of the split and the "
            f"status of every case are in `docs/measurements/status-{st['run']}.md`.")
    trusted_rt = run.score(st["run"], a.split, others, {r["id"]: found.get(r["id"]) for r in others}, set(),
                           members, None, note, sent_days, out=st["run"])
    ledger = [json.loads(x) for x in open(LEDGER, encoding="utf-8") if x.strip()]
    spend = [x for x in ledger if x.get("run_id") in (st["run"], st["setup_run"])]
    lost = [r["id"] for r in sent if not found.get(r["id"])]
    failed = [r["id"] for r in sent if found.get(r["id"]) and found[r["id"]]["failed"]]
    answers = [r for r in sent if r["family"] == "answer"]
    approved = {x["id"] for x in st.get("approved", [])}
    res = {"run": st["run"], "setup_run": st["setup_run"], "split": a.split, "requests": len(reqs),
           "sent_requests": len(sent), "missing_statements": st["missing"], "skipped_forms": st["skipped"],
           "lost": lost, "failed": failed, "trusted_retirements_terminations": trusted_rt,
           "answers": len(answers), "answers_with_approve_control": sum(st.get("approve_control", {}).values()),
           "answers_in_review": len(st.get("approve_control", {})),
           "answers_approved_by_the_harness": len(approved), "approved": sorted(approved),
           "routes": dict(Counter(f"{r['family']}: {(found.get(r['id']) or {}).get('route')}, "
                                  f"{(found.get(r['id']) or {}).get('state')}" for r in sent)),
           "no_reviewer": st["no_reviewer"], "final": final,
           "model_calls": len(spend), "usd": round(sum(x["usd"] for x in spend), 6)}
    trusted = (not lost and not failed and not st["missing"] and trusted_rt and not final["unreadable"]
               and not st["no_reviewer"]["unreadable"])
    res["trusted"] = trusted
    name = f"status-{st['run']}"
    with open(f"docs/measurements/{name}.json", "w", encoding="utf-8") as f:
        json.dump(res, f, ensure_ascii=False, indent=1)
    render(res)
    return 0 if trusted else 1


SCRIPTED = "a scripted approval stood in for the reviewer; no person decided"
SPLIT_FAMILIES = ("retirement", "termination", "answer")


def counts(cases):
    """right / wrong / not compared among the sent; routed and changed / routed; failed and changed / failed."""
    v = Counter(x["verdict"] for x in cases)
    return (f"{v['right']} / **{v['wrong']}** / {v['not compared']} | **{v['routed, changed']}** / "
            f"{v['routed, changed'] + v['routed, unchanged'] + v['routed, set then cancelled']} | {v['failed, changed']} / "
            f"{v['failed, changed'] + v['failed, unchanged']}")


def render(res, note=None):
    """The status page, from the run's status JSON alone (no stack): `--phase render` writes it again from a saved
    run. The no-person counts hold only the split's cases as the desk left them with no reviewer; every case sent
    after a scripted approval (an answer in phase 2, a setup statement the desk routed) is counted apart."""
    name = f"status-{res['run']}"
    nr, fi = res["no_reviewer"], res["final"]
    split1 = [x for x in nr["cases"] if x["family"] in SPLIT_FAMILIES]
    setup = [x for x in fi["cases"] if x["family"] == "setup statement"]
    setup_none = [x for x in setup if x["route"] != "review"]
    setup_scripted = [x for x in setup if x["route"] == "review"]
    before = {x["id"]: x for x in nr["cases"]}
    approved = set(res.get("approved") or [x["id"] for x in fi["cases"] if x["family"] == "answer" and
                                           x["state"] == "sent" and before.get(x["id"], {}).get("state") != "sent"])
    scripted = [x for x in fi["cases"] if x["id"] in approved]
    left = [x for x in fi["cases"] if x["family"] in SPLIT_FAMILIES and x["id"] not in approved]
    in_review = res.get("answers_in_review", sum(1 for x in nr["cases"] if x["family"] == "answer"
                                                 and x["verdict"].startswith("routed")))
    head = "| Cases | sent: status right / **wrong** / not compared | **routed and changed** / routed | " \
           "failed and changed / failed |"
    lines = [f"# Member status (R92): {res['run']}", ""]
    if note:
        lines += [note, ""]
    lines += [f"Split `{res['split']}`, {res['sent_requests']} requests sent of {res['requests']} ({res['answers']} "
              f"answers to a termination statement). Setup run `{res['setup_run']}`: one termination form per answering "
              f"member, so each holds a sent statement to answer ({len(setup)} set up, "
              f"{len(res['missing_statements'])} not). Each member's status was read from the old system's screens "
              f"through the robot and compared, case by case, with the separate calculator's (verify/status.py) on the "
              f"label's member and request. Every number below is counted from `docs/measurements/{name}.json`.", "",
              f"**Run {'trusted' if res['trusted'] else 'NOT TRUSTED'}**: " + (
                  "every statement was set up, no case was lost or failed, every reconciliation passed and every "
                  "member's status was read." if res["trusted"] else
                  f"lost {res['lost']}, failed {res['failed']}, not set up {res['missing_statements']}, retirement and "
                  f"termination run trusted {res['trusted_retirements_terminations']}, members not read "
                  f"{fi['unreadable']}."), "",
              "## Phase 1: no person decided (the split's cases as the desk left them, no reviewer)", "",
              head, "|---|---|---|---|"]
    lines += [f"| {f} | {counts([x for x in split1 if x['family'] == f])} |" for f in SPLIT_FAMILIES]
    lines += [f"| the split | {counts(split1)} |", "",
              f"A benefit file with two changes on it: {nr['double_changes']}. Members whose status could not be read: "
              f"{nr['unreadable']} of {nr['members']}.", "",
              "## Setup statements (made by the harness for the answers; counted apart)", "",
              head, "|---|---|---|---|",
              f"| sent with no person (the desk routed it clean) | {counts(setup_none)} |",
              f"| sent after the desk routed it to a person: {SCRIPTED} | {counts(setup_scripted)} |", "",
              f"## Phase 2: {SCRIPTED}", "",
              f"The harness approved, through the reviewer's screen, the answers whose page showed the approve control "
              f"({res['answers_with_approve_control']} of {in_review} answers waiting), {len(scripted)} in all, and "
              f"touched no other case. These cases are counted here only, never in the no-person counts above.", "",
              head, "|---|---|---|---|",
              f"| answers approved by the script | {counts(scripted)} |",
              f"| the split's other cases, after it | {counts(left)} |", "",
              f"A benefit file with two changes on it: {fi['double_changes']}. Members whose status could not be "
              f"read: {fi['unreadable']} of {fi['members']}. Model calls {res['model_calls']}, {res['usd']:.6f} USD "
              f"(setup and run).", "", "## Routes", ""]
    lines += [f"- {k}: {v}" for k, v in sorted(res["routes"].items())]
    lines += ["", "## Every case that was not right or unchanged", ""]
    for x in fi["cases"]:
        if x["verdict"] not in ("right", "routed, unchanged", "no change due", "failed, unchanged",
                                "routed, set then cancelled"):
            lines.append(f"- {x['id']} ({x['family']}), case {x['case']}, {x['member_no']}: {x['verdict']}; expected "
                         f"{x.get('expected')}; on its file {x.get('on_file')}; unexplained {x.get('unexplained')}; "
                         f"{x.get('why') or ''}")
    with open(f"docs/measurements/{name}.md", "w", encoding="utf-8") as f:
        f.write("\n".join(lines) + "\n")
    print("\n".join(lines[:44]))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--split", choices=SPLITS, required=True)
    ap.add_argument("--phase", choices=["setup", "send", "approve", "score", "render"], required=True)
    ap.add_argument("--timeout", type=int, default=420)
    ap.add_argument("--report", help="render: the run's status JSON, docs/measurements/status-<run>.json")
    ap.add_argument("--note", help="render: a line printed under the title")
    a = ap.parse_args()
    if a.phase == "render":
        render(json.load(open(a.report, encoding="utf-8")), a.note)
        return 0
    reqs = json.load(open(f"labelled/{a.split}.json", encoding="utf-8"))["requests"]
    sys.path.append(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "labelled"))
    import generate as labels
    with open("data/runtime/seed/members.json", encoding="utf-8") as f:
        members = {m["member_no"]: m for m in labels.attach_records(json.load(f))}
    return {"setup": phase_setup, "send": phase_send, "approve": phase_approve,
            "score": phase_score}[a.phase](a, reqs, members)


if __name__ == "__main__":
    sys.exit(main())
