"""R91 on a past run, offline: the surname and the member number the model read, judged against the request's text by
the desk's check as it is now. No model call, no stack. Runs on the host:

    python3 -I harness/identity_check.py --db <copy of the run's desk.sqlite> --run <run id>
        [--measurement docs/measurements/<run id>.json] [--out-dir <folder>]
    python3 -I harness/identity_check.py --splits labelled/*.json [--out-dir <folder>]

IN-SAMPLE, RE-JUDGED: the check was written after the take that showed the defect, and these runs were made before it.

With --db: for every email case of the run, the model's reading as the run stored it (`extracted`) and the text it read
(the subject and the body, built as desk.get builds `model_text`) are judged by `calc.name_written` and
`calc.number_written` on `calc.member_words`, as `calc.assess` does with R91 on. Each case is routed again from its
recorded reasons plus R91's lines (the desk routes a case "review" when any reason is left). Routed from its recorded
reasons alone, every case must reproduce the route the run recorded; a case that does not is listed and the page says
the method does not hold for it. The label (the run's measurement: `truth_route`, the generator's truth with the
register) says which requests are clean.

With --splits: the generator's own fields (`expect_fields`, the label, not a model's reading) against each email
request's text, for every split given: where the generator writes a surname or a number the check would not find.

Writes docs/measurements/identity-check-<run id>.md and .json, or identity-check-labels.md and .json.
"""
import argparse
import glob
import hashlib
import json
import os
import sqlite3
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
os.environ.setdefault("FIGURES", os.path.join(HERE, "..", "rules", "figures.json"))
sys.path.insert(0, os.path.join(HERE, "..", "services", "desk"))
import calc  # noqa: E402
import readings  # noqa: E402


def lines_for(x, text):
    """R91's lines for one reading, as calc.assess writes them."""
    own = calc.member_words(text)
    out = []
    if x.get("surname") and not calc.name_written(own, x["surname"]):
        out.append(f"the surname read ({x['surname']}) is not written in the request as such")
    if x.get("member_no") and not calc.number_written(own, x["member_no"]):
        out.append(f"the member number read ({x['member_no']}) is not written in the request as such")
    return out


def model_text(subject, body):
    return ((f"Subject: {subject}\n\n" if subject else "") + (body or "")).strip()


def judge_run(con, rows_by_case, run):
    rows = []
    for c in con.execute("SELECT * FROM cases WHERE run_id = ? AND source = 'email' ORDER BY id", (run,)):
        m = rows_by_case.get(c["id"]) or {}
        x = json.loads(c["extracted"] or "null") or {}
        text = model_text(c["subject"], c["text"])
        recorded = json.loads(c["reasons"] or "[]")
        new = [y for y in lines_for(x, text) if y not in recorded]
        rec = json.loads(c["member"] or "null") or {}
        # the counterfactual the take warned of: a surname read otherwise than the record, read instead as the
        # record's spelling (the model "correcting" it). R91 must hold every one of these.
        differs = bool(x.get("surname") and rec.get("surname") and calc.norm(x["surname"]) != calc.norm(rec["surname"]))
        corrected = lines_for(dict(x, surname=rec["surname"]), text) if differs else None
        rows.append({"id": m.get("id"), "case": c["id"], "kind": m.get("kind"), "label": m.get("truth_route"),
                     "recorded": c["route"], "off": "review" if recorded else "clean",
                     "now": "review" if recorded or new else "clean", "surname_read": x.get("surname"),
                     "member_no_read": x.get("member_no"), "r91": new, "record_surname_if_differs":
                     rec.get("surname") if differs else None, "r91_if_corrected": corrected})
    return rows


def run_page(a):
    meas = a.measurement or os.path.join(HERE, "..", "docs", "measurements", f"{a.run}.json")
    with open(meas, encoding="utf-8") as f:
        mj = json.load(f)
    rows_by_case = {r["case"]: r for r in mj["rows"] if r.get("case") is not None}
    con = sqlite3.connect(f"file:{a.db}?mode=ro", uri=True)
    con.row_factory = sqlite3.Row
    rows = judge_run(con, rows_by_case, a.run)
    if not rows:
        sys.exit(f"no email case of run {a.run} in {a.db}")
    unlabelled = [x["case"] for x in rows if x["label"] is None]
    off_differs = [x["case"] for x in rows if x["off"] != x["recorded"]]
    clean = [x for x in rows if x["label"] == "clean"]
    held = [x for x in clean if x["recorded"] == "clean" and x["now"] == "review"]
    lined = [x for x in rows if x["r91"]]
    differ = [x for x in rows if x["record_surname_if_differs"]]
    caught = [x for x in differ if x["r91_if_corrected"]]
    out = {"run": a.run, "split": mj.get("split"), "email_cases": len(rows),
           "calc_sha256": hashlib.sha256(open(calc.__file__, "rb").read()).hexdigest(),
           "r91_on": readings.IDENTITY_READ_WRITTEN,
           "off_reproduces_recorded": not off_differs, "off_differs": off_differs, "unlabelled": unlabelled,
           "label_clean": len(clean), "label_clean_recorded_clean": sum(1 for x in clean if x["recorded"] == "clean"),
           "label_clean_newly_held": [x["id"] for x in held],
           "cases_with_an_r91_line": [x["id"] for x in lined],
           "surname_read_differs_from_record": [x["id"] for x in differ],
           "corrected_reading_held": [x["id"] for x in caught],
           "label_review_routed_clean_now": [x["id"] for x in rows if x["label"] == "review" and x["now"] == "clean"],
           "rows": rows}
    base = os.path.join(a.out_dir or os.path.join(HERE, "..", "docs", "measurements"), f"identity-check-{a.run}")
    with open(base + ".json", "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False, indent=1)
    lines = [f"# R91 on a recorded run, re-judged: {a.run}", "",
             f"IN-SAMPLE, RE-JUDGED, no model call. The run's stored readings (split `{out['split']}`, {len(rows)} email "
             "cases) judged by `harness/identity_check.py`: the surname and the member number the model read, against "
             "the member's own lines of the text it read, by `calc.name_written` and `calc.number_written` (calc.py "
             f"sha256 {out['calc_sha256'][:12]}). Each case is routed again from its recorded reasons plus R91's lines. "
             "The form's cases are not judged: R91 does not apply to them.", "",
             "| Measure | Count |", "|---|---|",
             f"| Email cases judged | {len(rows)} |",
             f"| Routed from the recorded reasons alone, the recorded route reproduced | "
             f"{len(rows) - len(off_differs)} of {len(rows)} |",
             f"| Clean by the label | {len(clean)} |",
             f"| &nbsp; routed clean by the run | {out['label_clean_recorded_clean']} |",
             f"| &nbsp; newly held by R91 | {len(held)} |",
             f"| Cases (any label, any route) given an R91 line | {len(lined)} |",
             f"| Needing review by the label, routed clean with R91 | {len(out['label_review_routed_clean_now'])} |",
             f"| Surname read otherwise than the record | {len(differ)} |",
             f"| &nbsp; held by R91 had the model read it as the record's spelling (counterfactual) | "
             f"{len(caught)} of {len(differ)} |",
             "", f"Not reproduced from the recorded reasons alone: {', '.join(map(str, off_differs)) or 'none'}. "
             f"Cases with no label: {', '.join(map(str, unlabelled)) or 'none'}.", "",
             "## Cases given an R91 line", ""]
    for x in lined:
        lines.append(f"- {x['id']} ({x['kind']}, label {x['label']}, recorded {x['recorded']}): " + "; ".join(x["r91"]))
    if not lined:
        lines.append("None.")
    with open(base + ".md", "w", encoding="utf-8") as f:
        f.write("\n".join(lines) + "\n")
    print("\n".join(lines))


def labels_page(a):
    """The generator's fields against its own texts: no reading, no route."""
    per, flagged, n = {}, [], 0
    for path in sorted(p for g in a.splits for p in glob.glob(g)):
        with open(path, encoding="utf-8") as f:
            data = json.load(f)
        split = os.path.basename(path)[:-5]
        k = 0
        for r in data.get("requests") or []:
            msg, want = r.get("message") or {}, r.get("expect_fields") or {}
            if msg.get("channel") != "email":
                continue
            k += 1
            got = lines_for(want, model_text(msg.get("subject"), msg.get("body")))
            if got:
                flagged.append({"split": split, "id": r.get("id"), "kind": r.get("kind"), "lines": got})
        per[split] = k
        n += k
    out = {"splits": per, "email_requests": n, "flagged": flagged,
           "calc_sha256": hashlib.sha256(open(calc.__file__, "rb").read()).hexdigest()}
    base = os.path.join(a.out_dir or os.path.join(HERE, "..", "docs", "measurements"), "identity-check-labels")
    with open(base + ".json", "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False, indent=1)
    lines = ["# R91 on the generator's own fields", "",
             "The label's surname and member number (`expect_fields`, the generator's truth, NOT a model's reading) "
             f"judged against each email request's own text by `harness/identity_check.py --splits` (calc.py sha256 "
             f"{out['calc_sha256'][:12]}): where the generator writes a request whose true surname or number the check "
             "would not find, a model reading it right would be held.", "",
             f"Email requests judged: {n}, in {len(per)} splits. Flagged: {len(flagged)}.", ""]
    lines += [f"- {s}: {k} email requests" for s, k in per.items()]
    lines += ["", "## Flagged", ""] + ([f"- {x['split']} {x['id']} ({x['kind']}): " + "; ".join(x["lines"])
                                       for x in flagged] or ["None."])
    with open(base + ".md", "w", encoding="utf-8") as f:
        f.write("\n".join(lines) + "\n")
    print("\n".join(lines[:8] + lines[-max(1, len(flagged)):]))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--db", help="a copy of the run's desk database")
    ap.add_argument("--run")
    ap.add_argument("--measurement", help="the run's measurement, when not docs/measurements/<run>.json")
    ap.add_argument("--splits", nargs="+", help="labelled split files (globs) to judge by the generator's fields")
    ap.add_argument("--out-dir")
    a = ap.parse_args()
    if a.splits:
        labels_page(a)
    elif a.db and a.run:
        run_page(a)
    else:
        ap.error("give --db and --run, or --splits")


if __name__ == "__main__":
    main()
