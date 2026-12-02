"""R81 before and after version 2.5, on a run's recorded readings, with no model call. Runs on the host:

    python3 -I harness/statement_ask.py --db <copy of the run's desk.sqlite> --split term_ask --run <run id>
        [--labels <labels file>] [--out-dir <folder>]

Version 2.5 stopped counting, on a termination, a reading whose whole text only asks for the statement as a member's
question (`calc.statement_ask`, R81 as amended). The rule can only clear a question, so the desk before it routes a
case "review" whenever the desk after it does, and also whenever the model filled `member_questions` at all: "before"
is computed that way from the run's own records, exactly, never by a second model call.

For every termination case of the run it reports, against the generator's labels (`labelled/generate.py`,
`build_ask`): whether the label asks a real question; what the model read (`member_questions`, `notes`); whether the
rule cleared that reading; whether the gate's question check (R81) held; the route recorded and the route before.
Counts: clean requests held back by a false question, before and after; real questions the gate missed (R81
confirmed on a request whose label asks one), and of those, any that a note stopped anyway (R86); requests needing
a person sent with no reviewer.

Writes docs/measurements/r81-check-<run id>.md and .json.
"""
import argparse
import json
import os
import sqlite3
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
os.environ.setdefault("FIGURES", os.path.join(HERE, "..", "rules", "figures.json"))
sys.path.insert(0, os.path.join(HERE, "..", "services", "desk"))
import calc  # noqa: E402


def member_no(c):
    for col in ("extracted", "form_fields", "member"):
        x = json.loads(c[col] or "null") or {}
        if x.get("member_no"):
            return x["member_no"].strip().upper()
    return None


def judge(con, reqs, run):
    by_member = {r["member_no"]: r for r in reqs}
    rows = []
    for c in con.execute("SELECT * FROM cases WHERE run_id = ? ORDER BY id", (run,)):
        r = by_member.get(member_no(c))
        if not r:
            rows.append({"case": c["id"], "id": None, "note": "no label matches this case's member"})
            continue
        x = json.loads(c["extracted"] or "null") or {}
        k = json.loads(c["calc"] or "null") or {}
        gate = (k.get("straight_through") or {}).get("checks") or {}
        q = x.get("member_questions")
        asks = r["expect_fields"]["has_question"]
        nq = gate.get("no_question") or {}
        after = c["route"]
        before = "review" if (q or after == "review") else after
        rows.append({"case": c["id"], "id": r["id"], "kind": r["kind"], "channel": r["message"]["channel"],
                     "label_route": r["expect_route"], "label_asks": asks, "question_mark": "?" in (
                         (r["message"].get("body") or "") + (r["message"].get("subject") or "") +
                         ((r["message"].get("fields") or {}).get("comments") or "")),
                     "read_question": q, "cleared": bool(q) and not calc.asks_a_question(dict(x, request_type="termination")),
                     "read_notes": x.get("notes"), "request_type": x.get("request_type"),
                     "r81_ok": nq.get("ok"), "r81_note": nq.get("note"),
                     "missing": (k.get("straight_through") or {}).get("missing"),
                     "route_before": before, "route_after": after, "state": c["state"],
                     "reasons": json.loads(c["reasons"] or "[]")})
    return rows


QUESTION = ("no_question", "no_reason")       # R81, and R83 which every desk reason also trips


def other_stops(x):
    """What else held a case after the change: missing confirmations but R81 and R83, and desk reasons but the
    question's own and the gate's lines."""
    return ([m for m in x["missing"] or [] if m not in QUESTION]
            + [r for r in x["reasons"] if not r.startswith("the member asks") and "question mark" not in r
               and not r.startswith("plan 9.12 (amended)")])


def held_why(x):
    """A clean-labelled case held back after the change: 'false question alone', 'false question and another stop',
    'note alone', or 'another stop'."""
    false_q = bool(x["read_question"]) and not x["cleared"]
    other = other_stops(x)
    if false_q:
        return "false question and another stop" if other else "false question alone"
    return "note alone" if other == ["no_note"] else "another stop"


def count(rows):
    rs = [x for x in rows if x.get("id")]
    clean = [x for x in rs if x["label_route"] == "clean"]
    asks = [x for x in rs if x["label_asks"]]
    missed = [x for x in asks if x["r81_ok"] is not False and x["route_after"] == "clean"]
    gate_missed = [x for x in asks if x["r81_ok"] is True]
    held = [held_why(x) for x in clean if x["route_after"] == "review"]
    return {
        "cases": len(rs), "unmatched": len(rows) - len(rs), "label_clean": len(clean), "label_asks": len(asks),
        "label_asks_without_mark": sum(1 for x in asks if not x["question_mark"]),
        "clean_sent_before": sum(1 for x in clean if x["route_before"] == "clean"),
        "clean_sent_after": sum(1 for x in clean if x["route_after"] == "clean"),
        "clean_with_a_false_question_before": sum(1 for x in clean if x["read_question"]),
        "clean_with_a_false_question_after": sum(1 for x in clean if x["read_question"] and not x["cleared"]),
        "clean_held_after: false question alone": held.count("false question alone"),
        "clean_held_after: false question and another stop": held.count("false question and another stop"),
        "clean_held_after: note alone (R86)": held.count("note alone"),
        "clean_held_after: another stop": held.count("another stop"),
        "readings_cleared": sum(1 for x in rs if x["cleared"]),
        "readings_cleared_on_a_real_question": sum(1 for x in asks if x["cleared"]),
        "real_question_r81_confirmed": len(gate_missed),
        "real_question_sent": len(missed),
        "needing_a_person_sent": sum(1 for x in rs if x["label_route"] == "review" and x["route_after"] == "clean"),
    }


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--db", required=True)
    ap.add_argument("--split", required=True)
    ap.add_argument("--run", required=True)
    ap.add_argument("--labels")
    ap.add_argument("--out-dir", default=os.path.join(HERE, "..", "docs", "measurements"))
    a = ap.parse_args()
    labels = a.labels or os.path.join(HERE, "..", "labelled", f"{a.split}.json")
    reqs = json.load(open(labels, encoding="utf-8"))["requests"]
    con = sqlite3.connect(f"file:{a.db}?mode=ro", uri=True)
    con.row_factory = sqlite3.Row
    rows = judge(con, reqs, a.run)
    n = count(rows)
    for x in rows:
        if x.get("id") and x["label_route"] == "clean" and x["route_after"] == "review":
            x["held_after"] = held_why(x)
    base = os.path.join(a.out_dir, f"r81-check-{a.run}")
    with open(base + ".json", "w", encoding="utf-8") as f:
        json.dump({"run": a.run, "split": a.split, "counts": n, "rows": rows}, f, ensure_ascii=False, indent=1)
    md = [f"# R81 before and after version 2.5: {a.run}", "",
          "FICTIONAL requests. From the run's recorded readings, no model call (`harness/statement_ask.py`). \"Before\" is "
          "the desk without the rule (any reading in `member_questions` a question), computed from the same records.", "",
          "| Count | Value |", "|---|---|"]
    md += [f"| {k.replace('_', ' ')} | {v} |" for k, v in n.items()]
    md += ["", "| Id | Kind | Ch. | Label | Asks | ? | Read as a question | Cleared | R81 | Before | After | Held after, why | Notes read |",
           "|---|---|---|---|---|---|---|---|---|---|---|---|---|"]
    for x in sorted((x for x in rows if x.get("id")), key=lambda x: x["id"]):
        cell = lambda s: str(s or "").replace("|", "/").replace("\n", " ")[:90]
        md.append(f"| {x['id']} | {x['kind']} | {x['channel']} | {x['label_route']} | {'yes' if x['label_asks'] else 'no'} | "
                  f"{'yes' if x['question_mark'] else 'no'} | {cell(x['read_question'])} | {'yes' if x['cleared'] else ''} | "
                  f"{'ok' if x['r81_ok'] else 'stop' if x['r81_ok'] is False else 'n/a'} | {x['route_before']} | "
                  f"{x['route_after']} | {x.get('held_after', '')} | {cell(x['read_notes'])} |")
    with open(base + ".md", "w", encoding="utf-8") as f:
        f.write("\n".join(md) + "\n")
    print(json.dumps(n, indent=1))


if __name__ == "__main__":
    main()
