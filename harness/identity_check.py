"""R91 and R91b on a past run, offline, and on the generator's own requests: no model call, no stack. Runs on the host:

    python3 -I harness/identity_check.py --db <copy of the run's desk.sqlite> --run <run id>
        [--measurement docs/measurements/<run id>.json] [--out-dir <folder>]
    python3 -I harness/identity_check.py --splits labelled/*.json --members <members/generate.py output>
        [--out-dir <folder>]

IN-SAMPLE, RE-JUDGED: both checks were written after the take and the review that showed the defect, and these runs and
splits were made before them.

R91 (calc.name_written, calc.number_written): the surname and the member number read must be written in the member's
own lines. R91b (calc.near_surnames): a word near the record's surname in those lines, whatever was read, holds the case.

With --db: for every email case of the run, the model's reading as the run stored it (`extracted`), the record as the
robot read it (`member`) and the text the model read (the subject and the body, built as desk.get builds `model_text`)
are judged as `calc.assess` judges them with both on. Each case is routed again from its recorded reasons plus the new
lines (the desk routes a case "review" when any reason is left). Routed from its recorded reasons alone, every case must
reproduce the route the run recorded; a case that does not is listed. The label (the run's measurement: `truth_route`,
the generator's truth with the register) says which requests are clean. The counterfactual: a surname read otherwise
than the record, read instead as the record's spelling, must be held.

With --splits: the generator's own fields (`expect_fields`: the label, NOT a model's reading) against each email
request's text, counted only where the label carries the field, and R91b on the record's surname (from --members). The
draft splits carry no `expect_fields`: they are counted apart, R91 judged on the request's member number and the
record's surname, whose expected misses (a typo kind, a request with no member number) are printed.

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


def near_line(text, surname):
    """R91b's line, as calc.assess writes it, or None."""
    near = calc.near_surnames(calc.member_words(text), surname)
    if not near:
        return None
    return ("a name close to the surname on record is written in the request ("
            + ", ".join(f"'{w}'" for w in near) + "): a person confirms (plan 8.3)")


def model_text(subject, body):
    return ((f"Subject: {subject}\n\n" if subject else "") + (body or "")).strip()


def settings():
    """R91b's threshold as the page was made with it (readings.py)."""
    return (f"R91b settings: within {readings.NEAR_SURNAME_EDITS} letters, words of {readings.NEAR_SURNAME_MIN_LETTERS}+ "
            f"letters, 1 letter for a surname of {readings.NEAR_SURNAME_SHORT_LETTERS} letters or fewer "
            "(0: none).")


def sha(path):
    return hashlib.sha256(open(path, "rb").read()).hexdigest()


def judge_run(con, rows_by_case, run):
    rows = []
    for c in con.execute("SELECT * FROM cases WHERE run_id = ? AND source = 'email' ORDER BY id", (run,)):
        m = rows_by_case.get(c["id"]) or {}
        x = json.loads(c["extracted"] or "null") or {}
        rec = json.loads(c["member"] or "null") or {}
        text = model_text(c["subject"], c["text"])
        recorded = json.loads(c["reasons"] or "[]")
        r91 = [y for y in lines_for(x, text) if y not in recorded]
        # R91b runs only where calc.assess reaches it: a record found for the member number read
        near = near_line(text, rec.get("surname")) if x.get("member_no") and rec else None
        r91b = [near] if near and near not in recorded else []
        # the counterfactual the take warned of: a surname read otherwise than the record, read instead as the
        # record's spelling (the model "correcting" it). R91 and R91b together must hold every one of these.
        differs = bool(x.get("surname") and rec.get("surname") and calc.norm(x["surname"]) != calc.norm(rec["surname"]))
        corrected = (lines_for(dict(x, surname=rec["surname"]), text) + ([near] if near else [])) if differs else None
        rows.append({"id": m.get("id"), "case": c["id"], "kind": m.get("kind"), "label": m.get("truth_route"),
                     "recorded": c["route"], "off": "review" if recorded else "clean",
                     "now": "review" if recorded or r91 or r91b else "clean", "surname_read": x.get("surname"),
                     "member_no_read": x.get("member_no"), "r91": r91, "r91b": r91b,
                     "record_surname_if_differs": rec.get("surname") if differs else None,
                     "held_if_corrected": corrected})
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
    lined = [x for x in rows if x["r91"] or x["r91b"]]
    differ = [x for x in rows if x["record_surname_if_differs"]]
    caught = [x for x in differ if x["held_if_corrected"]]
    out = {"run": a.run, "split": mj.get("split"), "email_cases": len(rows), "calc_sha256": sha(calc.__file__),
           "r91_on": readings.IDENTITY_READ_WRITTEN, "r91b_on": readings.NEAR_SURNAME_STOPS,
           "off_reproduces_recorded": not off_differs, "off_differs": off_differs, "unlabelled": unlabelled,
           "label_clean": len(clean), "label_clean_recorded_clean": sum(1 for x in clean if x["recorded"] == "clean"),
           "label_clean_newly_held": [x["id"] for x in held],
           "cases_with_a_new_line": [x["id"] for x in lined],
           "surname_read_differs_from_record": [x["id"] for x in differ],
           "corrected_reading_held": [x["id"] for x in caught],
           "label_review_routed_clean_now": [x["id"] for x in rows if x["label"] == "review" and x["now"] == "clean"],
           "rows": rows}
    base = os.path.join(a.out_dir or os.path.join(HERE, "..", "docs", "measurements"), f"identity-check-{a.run}")
    with open(base + ".json", "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False, indent=1)
    lines = [f"# R91 and R91b on a recorded run, re-judged: {a.run}", "",
             f"IN-SAMPLE, RE-JUDGED, no model call. The run's stored readings (split `{out['split']}`, {len(rows)} email "
             "cases) judged by `harness/identity_check.py`: R91, the surname and the member number the model read "
             "against the member's own lines of the text it read (`calc.name_written`, `calc.number_written`), and "
             "R91b, a word near the record's surname in those lines whatever was read (`calc.near_surnames`); calc.py "
             f"sha256 {out['calc_sha256'][:12]}. Each case is routed again from its recorded reasons plus the new "
             "lines. The form's cases are not judged: neither applies to them. " + settings(), "",
             "| Measure | Count |", "|---|---|",
             f"| Email cases judged | {len(rows)} |",
             f"| Routed from the recorded reasons alone, the recorded route reproduced | "
             f"{len(rows) - len(off_differs)} of {len(rows)} |",
             f"| Clean by the label | {len(clean)} |",
             f"| &nbsp; routed clean by the run | {out['label_clean_recorded_clean']} |",
             f"| &nbsp; newly held by R91 or R91b | {len(held)} |",
             f"| Cases (any label, any route) given a new line | {len(lined)} |",
             f"| Needing review by the label, routed clean now | {len(out['label_review_routed_clean_now'])} |",
             f"| Surname read otherwise than the record | {len(differ)} |",
             f"| &nbsp; held had the model read it as the record's spelling (counterfactual) | "
             f"{len(caught)} of {len(differ)} |",
             "", f"Not reproduced from the recorded reasons alone: {', '.join(map(str, off_differs)) or 'none'}. "
             f"Cases with no label: {', '.join(map(str, unlabelled)) or 'none'}.", "",
             "## Cases given a new line", ""]
    for x in lined:
        lines.append(f"- {x['id']} ({x['kind']}, label {x['label']}, recorded {x['recorded']}): "
                     + "; ".join(x["r91"] + x["r91b"]))
    if not lined:
        lines.append("None.")
    with open(base + ".md", "w", encoding="utf-8") as f:
        f.write("\n".join(lines) + "\n")
    print("\n".join(lines))


# R91b's threshold, chosen on the generator's splits (in-sample): each row is (label, NEAR_SURNAME_EDITS,
# NEAR_SURNAME_SHORT_LETTERS). The probes: the review's four shapes and two typos of two letters.
VARIANTS = [("within 2 letters for every surname", 2, 0),
            ("within 1 letter for a surname of 5 letters or fewer, else 2 (chosen)", 2, 5),
            ("within 1 letter for every surname", 1, 0)]
PROBES = [("Regards,\nKevin Ouelet\nMy spouse is Isabelle Ouellet.", "Ouellet"),
          ("De mon côté tout est prêt.\nJean Cotté", "Côté"),
          ("Je suis marié(e) à Robert Bélanger.\nJosée Bléanger", "Bélanger"),
          ("Regards,\nAnne Bélange\n---------- Forwarded message ---------\nDear Anne Bélanger,", "Bélanger"),
          ("Regards,\nKevin Oeulelt", "Ouellet"),
          ("Regards,\nAnne Mroni", "Morin")]


def variants(rows):
    """rows: (text, record surname, label route, kind) of the labelled email requests. Per variant: clean held, typo
    kinds with a near word, probes caught."""
    out = []
    keep = (readings.NEAR_SURNAME_EDITS, readings.NEAR_SURNAME_SHORT_LETTERS)
    try:
        for label, edits, short in VARIANTS:
            readings.NEAR_SURNAME_EDITS, readings.NEAR_SURNAME_SHORT_LETTERS = edits, short
            near = [(bool(calc.near_surnames(calc.member_words(t), s)), route, kind) for t, s, route, kind in rows]
            out.append({"variant": label, "clean": sum(1 for _, r, _ in near if r == "clean"),
                        "clean_held": sum(1 for n, r, _ in near if n and r == "clean"),
                        "typo": sum(1 for _, _, k in near if "typo" in (k or "")),
                        "typo_caught": sum(1 for n, _, k in near if n and "typo" in (k or "")),
                        "probes": len(PROBES),
                        "probes_caught": sum(bool(calc.near_surnames(calc.member_words(t), s)) for t, s in PROBES)})
    finally:
        readings.NEAR_SURNAME_EDITS, readings.NEAR_SURNAME_SHORT_LETTERS = keep
    return out


def labels_page(a):
    """The generator's fields against its own texts: no reading, no route."""
    with open(a.members, encoding="utf-8") as f:
        records = {m["member_no"]: m for m in json.load(f)["members"]}
    groups = {"labelled": {"splits": {}, "requests": 0, "surname_judged": 0, "number_judged": 0, "r91": [],
                           "r91b": [], "label_clean": 0, "label_clean_held": []},
              "draft": {"splits": {}, "requests": 0, "surname_judged": 0, "number_judged": 0, "r91": [],
                        "r91b": [], "label_clean": None, "label_clean_held": None}}
    missing_record = []
    var_rows = []
    for path in sorted(p for g in a.splits for p in glob.glob(g)):
        with open(path, encoding="utf-8") as f:
            data = json.load(f)
        split = os.path.basename(path)[:-5]
        for r in data.get("requests") or []:
            msg = r.get("message") or {}
            if msg.get("channel") != "email":
                continue
            text = model_text(msg.get("subject"), msg.get("body"))
            rec = records.get(r.get("member_no"))
            if rec is None:
                missing_record.append(f"{split} {r.get('id')}")
            if "expect_fields" in r and rec:
                var_rows.append((text, rec["surname"], r.get("expect_route"), r.get("kind")))
            if "expect_fields" in r:
                g, want = groups["labelled"], r["expect_fields"] or {}
            else:
                # the draft splits: the request's member number and the record's surname stand in for a label
                g, want = groups["draft"], {"member_no": r.get("member_no"), "surname": (rec or {}).get("surname")}
            g["splits"][split] = g["splits"].get(split, 0) + 1
            g["requests"] += 1
            g["surname_judged"] += bool(want.get("surname"))
            g["number_judged"] += bool(want.get("member_no"))
            row = {"split": split, "id": r.get("id"), "kind": r.get("kind"), "route": r.get("expect_route")}
            got = lines_for(want, text)
            if got:
                g["r91"].append(dict(row, lines=got))
            near = near_line(text, rec.get("surname")) if rec else None
            if near:
                g["r91b"].append(dict(row, line=near))
            if g["label_clean"] is not None and r.get("expect_route") == "clean":
                g["label_clean"] += 1
                if got or near:
                    g["label_clean_held"].append(dict(row, lines=got + ([near] if near else [])))
    table = variants(var_rows)
    out = {"groups": groups, "variants": table, "missing_record": missing_record, "calc_sha256": sha(calc.__file__),
           "members_sha256": sha(a.members)}
    base = os.path.join(a.out_dir or os.path.join(HERE, "..", "docs", "measurements"), "identity-check-labels")
    with open(base + ".json", "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False, indent=1)
    lab, dr = groups["labelled"], groups["draft"]
    lines = ["# R91 and R91b on the generator's own requests", "",
             "IN-SAMPLE (the checks were written after these splits). `harness/identity_check.py --splits`: R91 on the "
             "label's surname and member number (`expect_fields`, the generator's truth, NOT a model's reading) "
             "against each email request's own text, and R91b on the record's surname (members/generate.py's output, "
             f"sha256 {out['members_sha256'][:12]}); calc.py sha256 {out['calc_sha256'][:12]}. A line on a request "
             "whose label is clean is an over-hold: a model reading it right would send it to a person. " + settings(),
             "",
             "| Measure | Labelled splits | Draft splits (no `expect_fields`) |", "|---|---|---|",
             f"| Email requests | {lab['requests']} in {len(lab['splits'])} splits | {dr['requests']} in "
             f"{len(dr['splits'])} splits |",
             f"| Surnames judged by R91 | {lab['surname_judged']} (the label's) | {dr['surname_judged']} (the "
             "record's) |",
             f"| Member numbers judged by R91 | {lab['number_judged']} (the label's) | {dr['number_judged']} (the "
             "request's) |",
             f"| R91 lines | {len(lab['r91'])} | {len(dr['r91'])} |",
             f"| R91b lines | {len(lab['r91b'])} | {len(dr['r91b'])} |",
             f"| Clean by the label / held by R91 or R91b | {lab['label_clean']} / {len(lab['label_clean_held'])} | "
             "no route label |", "",
             f"Requests whose member is not in the members file: {', '.join(missing_record) or 'none'}.", "",
             "## R91b's threshold: the variants measured (in-sample, labelled splits)", "",
             "| Variant | Clean held | Typo requests with a near word | Probes caught |", "|---|---|---|---|"]
    lines += [f"| {v['variant']} | {v['clean_held']} of {v['clean']} | {v['typo_caught']} of {v['typo']} | "
              f"{v['probes_caught']} of {v['probes']} |" for v in table]
    lines += ["", "The generator's typos are always one letter, so the typo column cannot tell the variants apart; the "
              "probes (`PROBES`: the review's four shapes, then two typos of two letters, of Ouellet and of Morin) can.",
              "", "## Labelled splits: clean requests held (over-holds)", ""]
    lines += [f"- {x['split']} {x['id']} ({x['kind']}): " + "; ".join(x["lines"]) for x in lab["label_clean_held"]] \
        or ["None."]
    lines += ["", "## Labelled splits: every R91b line", ""]
    lines += [f"- {x['split']} {x['id']} ({x['kind']}, label {x['route']}): {x['line']}" for x in lab["r91b"]] \
        or ["None."]
    lines += ["", "## Labelled splits: every R91 line", ""]
    lines += [f"- {x['split']} {x['id']} ({x['kind']}, label {x['route']}): " + "; ".join(x["lines"])
              for x in lab["r91"]] or ["None."]
    lines += ["", "## Draft splits: every line (R91 on the record's surname: a typo kind is an expected miss; on the "
              "request's member number: a request with no number written is one)", ""]
    lines += [f"- {x['split']} {x['id']} ({x['kind']}): " + "; ".join(x["lines"]) for x in dr["r91"]]
    lines += [f"- {x['split']} {x['id']} ({x['kind']}): {x['line']}" for x in dr["r91b"]]
    if not dr["r91"] and not dr["r91b"]:
        lines.append("None.")
    with open(base + ".md", "w", encoding="utf-8") as f:
        f.write("\n".join(lines) + "\n")
    print("\n".join(lines))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--db", help="a copy of the run's desk database")
    ap.add_argument("--run")
    ap.add_argument("--measurement", help="the run's measurement, when not docs/measurements/<run>.json")
    ap.add_argument("--splits", nargs="+", help="labelled split files (globs) to judge by the generator's fields")
    ap.add_argument("--members", help="members/generate.py's output, for the record's surname (with --splits)")
    ap.add_argument("--out-dir")
    a = ap.parse_args()
    if a.splits and a.members:
        labels_page(a)
    elif a.db and a.run:
        run_page(a)
    else:
        ap.error("give --db and --run, or --splits and --members")


if __name__ == "__main__":
    main()
