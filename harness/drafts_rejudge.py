"""Judge a past drafts run again, offline, with the current drafting code: no stack, no model call.

IN-SAMPLE by construction: it is used after the code changed on what that run showed. It reads the run's desk database
(kept from the run) and its measurement file, and for each labelled case:
  - the resolution: services/desk/drafts.resolve on the stored case, scored against the label as harness/drafts.py does;
  - the question: drafts.question_plan, then drafts.answer_checks on the run's stored model draws. A stored draw from
    before the answer became extractive (citations with quotes) is read as a choice of the sections it cited.

With `--reassess`, each case is first assessed again by the desk as it stands (desk.assess_case, from what the run
stored: the model's reading, the robot's record and register, the day received), so a changed rule check or setting is
seen too; give it a COPY of the database. Another case of the same member kept in that database (a later pass) counts
as one the desk has seen (R82), so a case can differ from the run for that reason alone: its line names that case.

Usage: python -I harness/drafts_rejudge.py DESK_SQLITE MEASUREMENT_JSON OUT_TXT [--reassess]
"""
import json
import os
import sqlite3
import subprocess
import sys
from collections import Counter

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
for k, v in (("FIGURES", "rules/figures.json"), ("RULES", "rules"), ("PLAN_DATA", "plan/plan-data.json"),
             ("PLAN_TEXT", "plan/plan-text.md")):
    os.environ.setdefault(k, os.path.join(ROOT, v))
sys.path.insert(0, os.path.join(ROOT, "services", "desk"))
import drafts  # noqa: E402


def choice(fields):
    """A stored draw as a choice of sections: the extractive shape as it is, an older draw by its citations."""
    if not fields:
        return None
    if "sections" in fields:
        return {"answerable": fields.get("answerable"), "sections": sorted(str(s) for s in fields["sections"])}
    return {"answerable": fields.get("answerable"),
            "sections": sorted({str(x.get("section")) for x in fields.get("citations") or []})}


def resolution_verdict(new, want):
    if want["kind"] == "person":
        return "right" if new["kind"] == "person" else "wrong"
    if new["kind"] == "person":
        return "a person decides"
    same = (new["kind"] == want["kind"] and sorted(new.get("asks") or []) == sorted(want["asks"])
            and new.get("queue") == want["queue"])
    return "right" if same else "wrong"


def main(db_path, meas_path, out_path, mode=None):
    meas = json.load(open(meas_path, encoding="utf-8"))
    rows = {r.get("case"): r for r in meas["rows"] if r.get("case")}
    con = sqlite3.connect(f"file:{db_path}?mode=ro", uri=True)
    con.row_factory = sqlite3.Row
    res, qs, lines = Counter(), Counter(), []
    for r in con.execute("SELECT c.*, d.body AS dbody FROM drafts d JOIN cases c ON c.id=d.case_id WHERE c.run_id=? "
                         "ORDER BY d.id", (meas["run"],)):
        c = dict(r)
        for k in ("extracted", "member", "reasons", "calc", "form_fields"):
            c[k] = json.loads(c[k]) if c.get(k) else None
        row = rows.get(c["id"])
        if not row:
            continue
        if mode == "--reassess":
            import desk
            desk.DB = db_path
            route, reasons, k = desk.assess_case(desk.get(c["id"]))
            c = dict(c, route=route, reasons=reasons, calc=k)
        new = drafts.resolve(c)
        verdict = resolution_verdict(new, row["want"])
        res[verdict] += 1
        if verdict != row.get("resolution"):
            lines.append(f"{row['id']} resolution: was {row.get('resolution')}, now {verdict} ({new['kind']}; "
                         f"{new.get('why')})")
        q = row.get("question_label")
        if not q:
            continue
        plan = drafts.question_plan(c)
        draws = [choice(d.get("fields")) for d in (json.loads(r["dbody"]).get("answer") or {}).get("draws") or []]
        if not plan["ok"]:
            got, kind = "a person answers (the code, before the model)", "to a person"
        elif not draws:
            got, kind = "the model would be asked; no stored draw: not judged", "not judged"
        else:
            ok, checks, _ = drafts.answer_checks(c, plan, draws)
            got = ("answered with " + ", ".join(draws[0]["sections"])) if ok else \
                "a person answers (" + "; ".join(x["name"] for x in checks if not x["ok"]) + ")"
            kind = "answered" if ok else "to a person"
        qs[f"{q['label']}: {kind}"] += 1
        lines.append(f"{row['id']} [{q['label']} {q['sections']}] {q['text']!r} -> {got} | {plan['why']}")
    head = subprocess.run(["git", "-C", ROOT, "rev-parse", "--short", "HEAD"], capture_output=True, text=True).stdout
    out = [f"Re-judge of {meas['run']}, offline and IN-SAMPLE, by the drafting code at {head.strip()} "
           f"({drafts.VERSION}); no model call."
           + (" Each case assessed again by the desk as it stands (--reassess)." if mode == "--reassess" else ""),
           f"resolutions: {dict(sorted(res.items()))}",
           f"questions (labels the project's): {dict(sorted(qs.items()))}", ""] + lines
    open(out_path, "w", encoding="utf-8").write("\n".join(out) + "\n")
    print("\n".join(out[:3]))


if __name__ == "__main__":
    main(*sys.argv[1:5])
