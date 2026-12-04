"""The sign-off run's page (version 3.1), from the desk's own database as the run left it: no model call, no stack.

    python3 -I harness/signoff_page.py --db <the desk's desk.sqlite after the run> --run <run id>

It reads a copy of the database (the reconciliations run on the copy), and the run's tracked report
(`docs/measurements/<run>.json`) for the labels. It writes `docs/measurements/signoff-<run>.md`:
- each case's draft as the desk made it during the run (its first draft) against the case's label;
- the reads standing (R93) on the run's cases, from the desk's facts (`desk.reads_standing`) as stored;
- every act recorded on the run's cases after it (a read settled, a decision, the entry, the status, the mail), so a
  scripted stand-in for the reviewer is shown apart from the run, never counted in it;
- the straight-through and status reconciliations, computed again on the copy (the mailbox and queue ones need the
  live stack and are in the run's own report).
Every member and case is FICTIONAL."""
import argparse
import collections
import json
import os
import shutil
import sys
import tempfile

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
for k, v in (("FIGURES", "rules/figures.json"), ("RULES", "rules"), ("PLAN_DATA", "plan/plan-data.json"),
             ("PLAN_TEXT", "plan/plan-text.md")):
    os.environ.setdefault(k, os.path.join(ROOT, v))
sys.path.insert(0, os.path.join(ROOT, "services", "desk"))
import desk  # noqa: E402

AFTER = ("read_corrected", "read_confirmed", "decided", "entered", "status_set", "status_mismatch", "mailing", "sent")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--db", required=True)
    ap.add_argument("--run", required=True)
    a = ap.parse_args()
    res = json.load(open(os.path.join(ROOT, "docs", "measurements", f"{a.run}.json"), encoding="utf-8"))
    label = {r["case"]: r for r in res["rows"] if r.get("case")}
    with tempfile.TemporaryDirectory() as t:
        desk.DB = os.path.join(t, "desk.sqlite")
        for ext in ("", "-wal"):           # the desk writes ahead of its database file (WAL): both make the database
            if os.path.exists(a.db + ext):
                shutil.copyfile(a.db + ext, desk.DB + ext)
        con = desk.db()
        ids = [r["id"] for r in con.execute("SELECT id FROM cases WHERE run_id=? ORDER BY id", (a.run,))]
        first = {r["case_id"]: json.loads(r["body"])["resolution"]["kind"] for r in con.execute(
            "SELECT case_id, body FROM drafts WHERE id IN (SELECT min(id) FROM drafts GROUP BY case_id)")}
        table = collections.Counter((label[i]["truth_route"], first.get(i, "none")) for i in ids if i in label)
        acts = {i: [(r["ts"], r["kind"], r["detail"]) for r in con.execute(
            "SELECT ts, kind, detail FROM events WHERE case_id=? AND kind IN (%s) ORDER BY rowid" % ",".join("?" * len(AFTER)),
            (i, *AFTER))] for i in ids}
        acts = {i: x for i, x in acts.items() if x}
        line_only = sum(1 for i in ids if i in label and label[i].get("sign_off") and len(label[i]["reasons"]) == 1)
        read_lines = {i: [x for x in label[i]["reasons"] if "is not written in the request as such" in x]
                      for i in ids if i in label}
        # with the desk's setting as the run had it (its report), so the sign-off count is the run's
        desk.readings.SIGN_OFF_EVERY_CASE = bool(res["straight_through_reconciliation"].get("sign_off_every_case"))
        st_ok, st = desk.reconcile_straight_through()
        s_ok, s = desk.reconcile_status()
        cases = {i: desk.get(i) for i in acts}
    lines = [f"# The sign-off run {a.run}, from the desk's database", "",
             f"Written by `harness/signoff_page.py` from the desk's database as the run left it (a copy), and the run's "
             f"report [{a.run}]({a.run}.md) for the labels. {len(ids)} cases of the run. No model call.", "",
             "## Each case's draft as the desk made it during the run (its first draft), by the case's label", "",
             "| Label | Draft | Cases |", "|---|---|---|"]
    lines += [f"| {k[0]} | {k[1]} | {v} |" for k, v in sorted(table.items())]
    lines += ["", f"Cases whose only reason was the sign-off line (from the run's report): {line_only}.", "",
              "## Reads not written in the request (R93) on the run's cases, from the run's report", ""]
    lines += [f"- case {i} ({label[i]['id']}, label {label[i]['truth_route']}, first draft {first.get(i)}): "
              + "; ".join(x) for i, x in read_lines.items() if x] or ["- none"]
    lines += ["", "## Acts recorded on the run's cases after the run", "",
              "No reviewer acted during the run (the run's report). Every act below came after it. A script stood in for "
              "the reviewer, and no person decided.", ""]
    for i, xs in acts.items():
        c = cases[i]
        lines.append(f"- case {i} ({label.get(i, {}).get('id')}): now {c['state']}, old system {c['legacy_no']}")
        for ts, kind, detail in xs:
            lines.append(f"  - {ts} {kind}: {detail[:300]}")
        if c.get("status_read"):
            lines.append(f"  - status read back: {json.dumps(c['status_read'].get('read_back'), ensure_ascii=False)}; "
                         f"confirmed {c['status_confirmed']}")
        if c.get("calc"):
            lines.append(f"  - calculation now: start {c['calc'].get('retirement_date')}, "
                         f"{c['calc'].get('monthly')} a month")
    if not acts:
        lines.append("- none")
    lines += ["", "## Reconciliations computed again on the copy", "",
              f"- straight-through: {'ok' if st_ok else 'FAILED'}: SIGN_OFF_EVERY_CASE "
              f"{'on' if st['sign_off_every_case'] else 'off'} (as in the run), entered or mailed with no person "
              f"{st['out_with_no_person']} {st['out_with_no_person_ids']}",
              f"- status: {'ok' if s_ok else 'FAILED'}: {s['entered']} files entered, listed "
              f"{[x['case_id'] for x in s['entered_without_status']]}, failing {s['failing']}", ""]
    out = os.path.join(ROOT, "docs", "measurements", f"signoff-{a.run}.md")
    with open(out, "w", encoding="utf-8") as f:
        f.write("\n".join(lines))
    print(out)


if __name__ == "__main__":
    main()
