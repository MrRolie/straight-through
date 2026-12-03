"""A run's terminations judged again by the desk as it stands, with PAST_CUTOFF_STRAIGHT_THROUGH_R88 on and off, on the
run's own recorded cases, with no model call. Runs on the host:

    python3 -I harness/r88_hold.py --db <copy of the run's desk.sqlite> --run <run id> [--out-dir <folder>]

The setting (services/desk/readings.py), off, holds every case past the transfer cutoff for the reviewer; on (in force
since 2026-12-03, Readings R88 and R89 adopted as the project's reading: the value the s. 66 answer rests on, and the
58(2) line printed) releases it when nothing else stops it. term_heldout4 was run
with the release on, before the setting existed. Each case of the run is assessed again from what the desk stored for
it (the model's reading, the robot's record and register, the day received): **on**, which must give the route the
run recorded (the check that the re-judge reproduces the run; a case that does not is listed and the page says
"NOT REPRODUCED"), and **off**, the hold (the desk in force from 2026-12-02 to 2026-12-03; on since). Counted against the run's labels (`truth_route` in the run's JSON):
needing a person sent with no reviewer, and clean requests sent. A re-judge, not a run.

Writes docs/measurements/r88-hold-<run id>.md and .json.
"""
import argparse
import json
import os
import sys
from unittest import mock

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
# the desk's rule and plan files from this tree, as the tests read them (in the stack: mounted at /rules and /plan)
os.environ.setdefault("FIGURES", os.path.join(ROOT, "rules", "figures.json"))
os.environ.setdefault("RULES", os.path.join(ROOT, "rules"))
os.environ.setdefault("PLAN_DATA", os.path.join(ROOT, "plan", "plan-data.json"))
sys.path.insert(0, os.path.join(ROOT, "services", "desk"))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--db", required=True)
    ap.add_argument("--run", required=True)
    ap.add_argument("--out-dir", default=os.path.join(ROOT, "docs", "measurements"))
    a = ap.parse_args()
    import desk
    import readings
    desk.DB = a.db
    with open(os.path.join(ROOT, "docs", "measurements", f"{a.run}.json"), encoding="utf-8") as f:
        run = json.load(f)
    rows = []
    for r in run["rows"]:
        if not r.get("termination"):
            continue
        c = desk.get(r["case"])
        out = {"id": r["id"], "kind": r["kind"], "case": r["case"], "truth": r["truth_route"], "as_run": r["route"],
               "transfer_right": (r["termination"].get("desk") or {}).get("transfer_right")}
        for name, on in (("on", True), ("off", False)):
            with mock.patch.object(readings, "PAST_CUTOFF_STRAIGHT_THROUGH_R88", on):
                route, reasons, k = desk.assess_case(c)
            out[name] = route
            if name == "off" and route != out.get("on"):
                out["off_reason"] = [x for x in reasons if "Reading R88" in x]
        rows.append(out)
    unreproduced = [x["id"] for x in rows if x["on"] != x["as_run"]]

    def counts(t):
        need = sum(v for (truth, _), v in t.items() if truth == "review")
        clean = sum(v for (truth, _), v in t.items() if truth == "clean")
        return {"needing_a_person": need, "needing_a_person_sent": t.get(("review", "clean"), 0),
                "clean": clean, "clean_sent": t.get(("clean", "clean"), 0)}
    past_clean = [x for x in rows if x["transfer_right"] is False and x["truth"] == "clean"]
    rep = {"run": a.run, "split": run["split"], "terminations": len(rows), "reproduced": not unreproduced,
           "not_reproduced": unreproduced, "as_run": counts(_tally(rows, "as_run")),
           "on": counts(_tally(rows, "on")), "off": counts(_tally(rows, "off")),
           "past_cutoff_clean": len(past_clean),
           "past_cutoff_clean_sent": {n: sum(x[n] == "clean" for x in past_clean) for n in ("as_run", "on", "off")},
           "held_by_the_setting": [x["id"] for x in rows if x["on"] == "clean" and x["off"] == "review"],
           "rows": rows}
    os.makedirs(a.out_dir, exist_ok=True)
    base = os.path.join(a.out_dir, f"r88-hold-{a.run}")
    with open(base + ".json", "w", encoding="utf-8") as f:
        json.dump(rep, f, ensure_ascii=False, indent=1)
    with open(base + ".md", "w", encoding="utf-8") as f:
        f.write(page(rep))
    print(page(rep))
    return 0 if rep["reproduced"] else 1


def _tally(rows, name):
    t = {}
    for x in rows:
        t[(x["truth"], x[name])] = t.get((x["truth"], x[name]), 0) + 1
    return t


def page(rep):
    def line(name, c):
        return (f"| {name} | **{c['needing_a_person_sent']} of {c['needing_a_person']}** | "
                f"{c['clean_sent']} of {c['clean']} |")
    held = ", ".join(rep["held_by_the_setting"]) or "none"
    return "\n".join([
        f"# R88 hold: {rep['run']} judged again",
        "",
        f"Split `{rep['split']}`, {rep['terminations']} terminations, each assessed again by the desk from what it "
        "stored for the case during the run (no model call), with `PAST_CUTOFF_STRAIGHT_THROUGH_R88` on and off "
        "(`harness/r88_hold.py`). Counted against the run's labels. A re-judge, not a run.",
        "",
        ("**Reproduced**: with the setting on, every case routes as the run recorded it." if rep["reproduced"] else
         f"**NOT REPRODUCED**: with the setting on, {', '.join(rep['not_reproduced'])} route otherwise than the run "
         "recorded; the counts below are not the run's."),
        "",
        "| Desk | Needing a person, sent with no reviewer | Clean, sent with no reviewer |",
        "|---|---|---|",
        line("as run (recorded)", rep["as_run"]),
        line("setting on, judged again", rep["on"]),
        line("setting off (the hold, in force 2026-12-02 to 2026-12-03), judged again", rep["off"]),
        "",
        f"Clean past the transfer cutoff: {rep['past_cutoff_clean']}; sent as run "
        f"{rep['past_cutoff_clean_sent']['as_run']}, on {rep['past_cutoff_clean_sent']['on']}, off "
        f"{rep['past_cutoff_clean_sent']['off']}. Held by the setting alone: {held}.",
        ""])


if __name__ == "__main__":
    sys.exit(main())
