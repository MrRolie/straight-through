"""R81 before and after version 2.5, on a run's recorded readings, with no model call. Runs on the host:

    python3 -I harness/statement_ask.py --db <copy of the run's desk.sqlite> --split term_ask --run <run id>
        [--labels <labels file>] [--out-dir <folder>]

Version 2.5 stopped counting, on a termination, a reading that only asks for the statement as a member's question
(R81 as amended). Three desks are compared on the same records, each exactly, never by a second model call:

- **before**: no rule; any reading in `member_questions` is a question. The rule can only clear a question, so this
  desk routes "review" wherever the run did, and also wherever the model filled `member_questions`.
- **as run**: the rule the run was made with (commit b9be2fb): the model's whole text a listed form
  (`calc.statement_ask`), whatever the member wrote. The route is the one the run recorded.
- **now**: the desk's rule as it stands (`calc.asks_a_question`): since the stricter rule of 2026-12-02, the member's
  own words (no line starting with ">") must also hold a listed form and nothing but sentences the desk accounts
  for (an allow-list; the shapes were written knowing term_ask, so "now" on it is in-sample). It can only add a stop
  to the rule as run, so a case the run sent clean goes to "review" exactly when its reading was cleared as run and
  is not now; the route is otherwise the recorded one. A re-judge, not a run.

For every case of the run it reports, against the generator's labels (`labelled/generate.py`, `build_ask`): whether
the label asks a real question; what the model read (`member_questions`, `notes`); whether each rule cleared that
reading; the gate's question check (R81) as recorded; the route under each desk; and for each clean case held back,
why. Counts: clean requests sent and held back, and why, under each desk; real questions the gate let through;
requests needing a person sent with no reviewer.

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

DESKS = ("before", "as_run", "now")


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
        term = x.get("request_type") == "termination"
        cleared = {"before": False,
                   "as_run": bool(q) and term and calc.statement_ask(q),
                   "now": bool(q) and not calc.asks_a_question(x, said=calc.said_by_member(c["subject"], c["text"]),
                                                                     member=json.loads(c["member"] or "null"))}
        recorded = c["route"]
        route = {"before": "review" if (q or recorded == "review") else recorded,
                 "as_run": recorded,
                 "now": "review" if (recorded == "review" or (cleared["as_run"] and not cleared["now"])) else recorded}
        nq = gate.get("no_question") or {}
        rows.append({"case": c["id"], "id": r["id"], "kind": r["kind"], "channel": r["message"]["channel"],
                     "label_route": r["expect_route"], "label_asks": r["expect_fields"]["has_question"],
                     "question_mark": "?" in ((r["message"].get("body") or "") + (r["message"].get("subject") or "") +
                                              ((r["message"].get("fields") or {}).get("comments") or "")),
                     "read_question": q, "cleared": cleared, "read_notes": x.get("notes"),
                     "request_type": x.get("request_type"), "r81_ok_as_run": nq.get("ok"), "r81_note": nq.get("note"),
                     "missing": (k.get("straight_through") or {}).get("missing"),
                     "route": route, "state": c["state"], "reasons": json.loads(c["reasons"] or "[]")})
    return rows


QUESTION = ("no_question", "no_reason")       # R81, and R83 which every desk reason also trips


def other_stops(x):
    """What else held a case: missing confirmations but R81 and R83, and desk reasons but the question's own and the
    gate's lines (as recorded; the question's stop is judged per desk)."""
    return ([m for m in x["missing"] or [] if m not in QUESTION]
            + [r for r in x["reasons"] if not r.startswith("the member asks") and "question mark" not in r
               and not r.startswith("plan 9.12 (amended)")])


def held_why(x, desk):
    """A clean-labelled case held back under `desk`: 'false question alone', 'false question and another stop',
    'note alone', or 'another stop'."""
    false_q = bool(x["read_question"]) and not x["cleared"][desk]
    other = other_stops(x)
    if false_q:
        return "false question and another stop" if other else "false question alone"
    return "note alone" if other == ["no_note"] else "another stop"


def count(rows):
    rs = [x for x in rows if x.get("id")]
    clean = [x for x in rs if x["label_route"] == "clean"]
    asks = [x for x in rs if x["label_asks"]]
    n = {"cases": len(rs), "unmatched": len(rows) - len(rs), "label_clean": len(clean), "label_asks": len(asks),
         "label_asks_without_mark": sum(1 for x in asks if not x["question_mark"])}
    for d in DESKS:
        held = [held_why(x, d) for x in clean if x["route"][d] == "review"]
        n.update({
            f"{d}: clean sent": sum(1 for x in clean if x["route"][d] == "clean"),
            f"{d}: clean with a false question": sum(1 for x in clean if x["read_question"] and not x["cleared"][d]),
            f"{d}: clean held, false question alone": held.count("false question alone"),
            f"{d}: clean held, false question and another stop": held.count("false question and another stop"),
            f"{d}: clean held, note alone (R86)": held.count("note alone"),
            f"{d}: clean held, another stop": held.count("another stop"),
            f"{d}: readings cleared": sum(1 for x in rs if x["cleared"][d]),
            f"{d}: readings cleared on a real question": sum(1 for x in asks if x["cleared"][d]),
            f"{d}: needing a person sent": sum(1 for x in rs if x["label_route"] == "review" and x["route"][d] == "clean"),
        })
    n["as_run: real questions the recorded R81 confirmed"] = sum(1 for x in asks if x["r81_ok_as_run"] is True)
    return n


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
        if x.get("id") and x["label_route"] == "clean":
            x["held"] = {d: held_why(x, d) for d in DESKS if x["route"][d] == "review"}
    base = os.path.join(a.out_dir, f"r81-check-{a.run}")
    with open(base + ".json", "w", encoding="utf-8") as f:
        json.dump({"run": a.run, "split": a.split, "counts": n, "rows": rows}, f, ensure_ascii=False, indent=1)
    md = [f"# R81 before and after version 2.5: {a.run}", "",
          "FICTIONAL requests. From the run's recorded readings, no model call (`harness/statement_ask.py`). Three desks "
          "on the same records: **before** (no rule: any reading in `member_questions` a question), **as run** (the rule "
          "the run was made with, b9be2fb: the model's text a listed form) and **now** (the rule as it stands: the "
          "member's own words must also hold a listed form and nothing but sentences the desk accounts for, an allow-list whose shapes were written knowing this set: in-sample). Before and now are re-judged, not run.",
          "", "| Count | Value |", "|---|---|"]
    md += [f"| {k.replace('_', ' ')} | {v} |" for k, v in n.items()]
    md += ["", "| Id | Kind | Ch. | Label | Asks | ? | Read as a question | Cleared as run / now | R81 as run | "
           "Before | As run | Now | Clean held now, why | Notes read |",
           "|---|---|---|---|---|---|---|---|---|---|---|---|---|---|"]
    for x in sorted((x for x in rows if x.get("id")), key=lambda x: x["id"]):
        cell = lambda s: str(s or "").replace("|", "/").replace("\n", " ")[:90]
        cl = x["cleared"]
        md.append(f"| {x['id']} | {x['kind']} | {x['channel']} | {x['label_route']} | {'yes' if x['label_asks'] else 'no'} | "
                  f"{'yes' if x['question_mark'] else 'no'} | {cell(x['read_question'])} | "
                  f"{('yes' if cl['as_run'] else 'no') + ' / ' + ('yes' if cl['now'] else 'no') if x['read_question'] else ''} | "
                  f"{'ok' if x['r81_ok_as_run'] else 'stop' if x['r81_ok_as_run'] is False else 'n/a'} | "
                  f"{x['route']['before']} | {x['route']['as_run']} | {x['route']['now']} | "
                  f"{(x.get('held') or {}).get('now', '')} | {cell(x['read_notes'])} |")
    with open(base + ".md", "w", encoding="utf-8") as f:
        f.write("\n".join(md) + "\n")
    print(json.dumps(n, indent=1))


if __name__ == "__main__":
    main()
