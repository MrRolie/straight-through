"""The date check before and after version 2.3, on a run's recorded readings, with no model call. Runs on the host:

    python3 -I harness/date_check.py --db <copy of the run's desk.sqlite> --split hard_dates --run <run id>
        [--labels <labels file>] [--out-dir <folder>]

For every email case of the run, every date the model read (retirement date, last day of employment, date of
birth) is judged by the check as it was before version 2.3 (`written_before_2_3`, a verbatim copy of the old
`calc.written`, kept here only for this comparison) and by the desk's `calc.written` as it is now. Each case is then
routed again from its recorded reasons: the reasons less the date-check ones, plus each check's. The desk routes a
case "review" when any reason is left, so a case with none is clean. The re-routing with the current check must give
the route the run recorded, unless the check changed after the run; every case where it does not is listed.

Writes docs/measurements/date-check-<run id>.md and .json. The labels (the generator's truth) say which dates were
read right and which cases are clean.
"""
import argparse
import hashlib
import json
import os
import sqlite3
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
os.environ.setdefault("FIGURES", os.path.join(HERE, "..", "rules", "figures.json"))
sys.path.insert(0, os.path.join(HERE, "..", "services", "desk"))
import calc  # noqa: E402

FIELDS = ("requested_retirement_date", "termination_date", "date_of_birth")
DATE_REASON = "is not written in the request as such"
# version 2.10 (R91) writes the same words for the surname and the member number read: only the three dates' lines
# are the date check's, the others stay among the case's other reasons
DATE_LINES = tuple(f"the {w} read (" for w in ("retirement date", "last day of employment", "date of birth"))


def date_line(reason):
    return reason.startswith(DATE_LINES) and DATE_REASON in reason
START_REASON = "more than one date that could be the start"           # version 2.3 (calc.assess)
ALT_REASON = "offers an alternative to its start date"                # version 2.3 (calc.assess)
MONTH_REASON = "names a month besides its start date"                 # version 2.3 (calc.assess)
MONTHS_BEFORE_2_3 = {"fr": ["janvier", "février", "mars", "avril", "mai", "juin", "juillet", "août", "septembre",
                            "octobre", "novembre", "décembre"],
                     "en": ["january", "february", "march", "april", "may", "june", "july", "august", "september",
                            "october", "november", "december"]}


def written_before_2_3(text, iso_date):
    """`calc.written` as it was before version 2.3 (a substring match), verbatim."""
    if not text or not iso_date:
        return False
    dt = calc.d(iso_date)
    if not dt:
        return False
    t = " ".join(text.lower().replace(",", " ").split())
    forms = {dt.isoformat(), f"{dt.day:02d}/{dt.month:02d}/{dt.year}", f"{dt.day}/{dt.month}/{dt.year}",
             f"{dt.day:02d}-{dt.month:02d}-{dt.year}"}
    for lang, names in MONTHS_BEFORE_2_3.items():
        mo = names[dt.month - 1]
        forms |= {f"{dt.day} {mo} {dt.year}", f"{mo} {dt.day} {dt.year}", f"{mo} {dt.day}th {dt.year}",
                  f"{mo} {dt.day}st {dt.year}"}
        if dt.day == 1:
            forms |= {f"1er {mo} {dt.year}", f"{mo} {dt.year}", f"{mo} 1st {dt.year}"}
    return any(f in t for f in forms)


def judge(con, reqs, run):
    rows = []
    for c in con.execute("SELECT * FROM cases WHERE run_id = ? AND source = 'email' ORDER BY id", (run,)):
        rid = c["request_id"].split("-")[-1].split("@")[0]
        r = reqs.get(rid) or {}
        truth = r.get("expect_fields", {})
        x = json.loads(c["extracted"] or "null") or {}
        text = ((f"Subject: {c['subject']}\n\n" if c["subject"] else "") + (c["text"] or "")).strip()
        dates = []
        for k in FIELDS:
            if x.get(k):
                dates.append({"field": k, "read": x[k], "truth": truth.get(k), "right": str(x[k]) == str(truth.get(k)),
                              "before": written_before_2_3(text, x[k]), "now": calc.written(calc.member_words(text), x[k])})
        base = [y for y in json.loads(c["reasons"] or "[]") if not date_line(y) and START_REASON not in y and ALT_REASON not in y
                and MONTH_REASON not in y]
        received = calc.d((c["received"] or "")[:10])
        starts = (calc.other_start_dates(text, x["requested_retirement_date"], received)
                  if x.get("requested_retirement_date") and received else [])
        rd = x.get("requested_retirement_date") if received else None
        alts = calc.start_alternatives(text, rd) if rd else []
        bare = calc.bare_months(text, rd) if rd else []
        rows.append({"id": rid, "kind": r.get("kind"), "label": r.get("expect_route"), "recorded": c["route"],
                     "before": "review" if base or any(not d["before"] for d in dates) else "clean",
                     "now": "review" if base or starts or alts or bare or any(not d["now"] for d in dates) else "clean",
                     "other_start_dates": starts, "alternatives": alts, "bare_months": bare, "other_reasons": base, "dates": dates})
    return rows


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--db", required=True, help="a copy of the run's desk database (data/runtime/desk/desk.sqlite)")
    ap.add_argument("--split", required=True)
    ap.add_argument("--run", required=True)
    ap.add_argument("--labels", help="the split's labels, when not labelled/<split>.json")
    ap.add_argument("--out-dir", help="where to write the page, when not docs/measurements/")
    a = ap.parse_args()
    labels = a.labels or os.path.join(HERE, "..", "labelled", f"{a.split}.json")
    reqs = {r["id"]: r for r in json.load(open(labels, encoding="utf-8"))["requests"]}
    con = sqlite3.connect(f"file:{a.db}?mode=ro", uri=True)
    con.row_factory = sqlite3.Row
    rows = judge(con, reqs, a.run)
    if not rows:
        sys.exit(f"no email case of run {a.run} in {a.db}")
    dates = [d for x in rows for d in x["dates"]]
    count = lambda pred: sum(1 for d in dates if pred(d))                          # noqa: E731
    clean = [x for x in rows if x["label"] == "clean"]
    out = {"run": a.run, "split": a.split, "cases": len(rows), "dates_read": len(dates),
           "calc_sha256": hashlib.sha256(open(calc.__file__, "rb").read()).hexdigest(),
           "flagged": {"before": count(lambda d: not d["before"]), "now": count(lambda d: not d["now"])},
           "read_right_flagged": {"before": count(lambda d: d["right"] and not d["before"]),
                                  "now": count(lambda d: d["right"] and not d["now"])},
           "read_wrong_accepted": {"before": count(lambda d: not d["right"] and d["before"]),
                                   "now": count(lambda d: not d["right"] and d["now"])},
           "changed_flag": count(lambda d: d["before"] != d["now"]),
           "label_clean": len(clean),
           "clean_routed_clean": {"before": sum(1 for x in clean if x["before"] == "clean"),
                                  "now": sum(1 for x in clean if x["now"] == "clean")},
           "label_review_routed_clean": {"before": [x["id"] for x in rows if x["label"] == "review" and x["before"] == "clean"],
                                         "now": [x["id"] for x in rows if x["label"] == "review" and x["now"] == "clean"]},
           "now_differs_from_recorded": [x["id"] for x in rows if x["now"] != x["recorded"]],
           "other_start_dates": {x["id"]: x["other_start_dates"] for x in rows if x["other_start_dates"]},
           "alternatives": {x["id"]: x["alternatives"] for x in rows if x["alternatives"]},
           "bare_months": {x["id"]: x["bare_months"] for x in rows if x["bare_months"]},
           "rows": rows}
    out_dir = a.out_dir or os.path.join(HERE, "..", "docs", "measurements")
    os.makedirs(out_dir, exist_ok=True)
    base = os.path.join(out_dir, f"date-check-{a.run}")
    with open(base + ".json", "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False, indent=1)
    lines = [f"# Date check before and after version 2.3: {a.run}", "",
             f"The run's recorded readings (split `{a.split}`, {len(rows)} email cases), judged again by "
             "`harness/date_check.py` with no model call: by the date check as it was before version 2.3 and by "
             f"`calc.written` as it is now (calc.py sha256 {out['calc_sha256'][:12]}). Each case is routed again from "
             "its recorded reasons; \"now\" also applies the rule that a retirement request naming more than one "
             "possible start date, offering an alternative to it or naming another month, goes to a person "
             "(`calc.other_start_dates`, `calc.start_alternatives`, `calc.bare_months`). A rescore of a recorded run, not a new "
             "measurement.", "",
             "| Measure | Before 2.3 | Now |", "|---|---|---|",
             f"| Dates read by the model, flagged as not written | {out['flagged']['before']} of {len(dates)} | "
             f"{out['flagged']['now']} of {len(dates)} |",
             f"| &nbsp; of which read right (the label's value) | {out['read_right_flagged']['before']} | "
             f"{out['read_right_flagged']['now']} |",
             f"| Dates read wrong but accepted as written | {out['read_wrong_accepted']['before']} | "
             f"{out['read_wrong_accepted']['now']} |",
             f"| Clean requests (by the label) routed clean | {out['clean_routed_clean']['before']} of {len(clean)} | "
             f"{out['clean_routed_clean']['now']} of {len(clean)} |",
             f"| Requests needing review (by the label) routed clean | "
             f"{len(out['label_review_routed_clean']['before'])} | {len(out['label_review_routed_clean']['now'])} |",
             "", f"Dates whose flag differs between the two checks: {out['changed_flag']}. Cases routed now otherwise "
             f"than the run recorded: {', '.join(out['now_differs_from_recorded']) or 'none'}. Cases naming more "
             f"than one possible start date: {', '.join(out['other_start_dates']) or 'none'}. Offering an "
             f"alternative to it: {', '.join(out['alternatives']) or 'none'}. Naming another month: "
             f"{', '.join(out['bare_months']) or 'none'}. Needing review by "
             f"the label but routed clean now: {', '.join(out['label_review_routed_clean']['now']) or 'none'}.", "",
             "## Dates read wrong but accepted, or read right but flagged", ""]
    for x in rows:
        for d in x["dates"]:
            if d["right"] != d["now"] or d["right"] != d["before"]:
                lines.append(f"- {x['id']} ({x['kind']}) {d['field']}: read {d['read']}, label {d['truth']}; "
                             f"before {'accepts' if d['before'] else 'flags'}, now {'accepts' if d['now'] else 'flags'}")
    with open(base + ".md", "w", encoding="utf-8") as f:
        f.write("\n".join(lines) + "\n")
    print("\n".join(lines[:16]))


if __name__ == "__main__":
    main()
