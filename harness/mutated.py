"""The legal checks on a deliberately broken plan: the desk and the separate calculator must both FAIL, and
agree field by field.

The real plan passes both checks with wide margins, so agreement on it says nothing about a failure. Here the
plan's early-retirement reduction (plan 5.3) is changed on both sides at once, in this process only:
- no reduction at all: the pension exceeds the s. 8503(3)(c)(ii) limit whenever Y > 0, so s. 8503 must fail;
- 1% a month: the early pension is worth less than the normal one, so s. 72 must fail.
Each case is a labelled clean request's member and start date. Nothing here calls a model or the stack.

  python -I harness/mutated.py --split heldout7      (in the tools container: the CIA workbook is mounted)
Exit 0 only when every case agrees on both checks and each targeted check failed on both sides at least once.
"""
import argparse
import json
import os
import sys
import time
from collections import Counter
from datetime import date
from decimal import Decimal

os.environ.setdefault("RULES", "rules")
os.environ.setdefault("FIGURES", "rules/figures.json")
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "services", "desk"))
sys.path.insert(0, os.path.join(HERE, "..", "verify"))
sys.path.insert(0, HERE)
import calc    # noqa: E402  the desk
import oracle  # noqa: E402  the separate calculator
import run     # noqa: E402  compare_legal

MUTATIONS = [("no reduction", 0.0, "s8503"), ("1% a month", 0.01, "s72")]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--split", required=True)
    ap.add_argument("--members", default="data/runtime/seed/members.json")
    a = ap.parse_args()
    members = {m["member_no"]: m for m in json.load(open(a.members, encoding="utf-8"))["members"]}
    cases = [(r["id"], members[r["member_no"]], r["pension_start"])
             for r in json.load(open(f"labelled/{a.split}.json", encoding="utf-8"))["requests"] if r.get("pension_start")]
    stamp = time.strftime("%Y%m%dT%H%M%SZ", time.gmtime())
    keep_desk, keep_oracle = calc.REDUCTION_PER_MONTH, oracle.REDUCTION_PER_MONTH
    lines = [f"# Legal checks on a broken plan, mutated-{a.split}-{stamp}", "",
             f"`harness/mutated.py`: the members and start dates of the {len(cases)} clean requests of `{a.split}`, "
             "with plan 5.3's reduction changed on both sides. Counts from this run only.", "",
             "| Plan 5.3 changed to | Check that must fail | Desk fails | Calculator fails | Both fail | Agree s. 8503 | Agree s. 72 |",
             "|---|---|---|---|---|---|---|"]
    ok, detail = True, {}
    try:
        for name, rate, target in MUTATIONS:
            calc.REDUCTION_PER_MONTH, oracle.REDUCTION_PER_MONTH = rate, Decimal(str(rate))
            n = Counter()
            for rid, m, start in cases:
                ret = date.fromisoformat(start)
                dob = date.fromisoformat(m["dob"])
                nrd = calc.first_of_month_after(date(dob.year + 65, dob.month, 1))
                k, _ = calc.calculate(m, ret)
                calc.legal_checks(m, ret, nrd, k)
                o = oracle.expected({"dob": m["dob"], "joined": m["joined"], "earnings": m["earnings"],
                                     "spouse": m["spouse"], "sex": m["sex"]}, start)
                c = run.compare_legal(k, o)
                d_fail = (k.get(target) or {}).get("pass") is False
                o_fail = (o.get(target) or {}).get("pass") is False
                n["desk"] += d_fail
                n["oracle"] += o_fail
                n["both"] += d_fail and o_fail
                n["agree8503"] += c["s8503"] == "agree"
                n["agree72"] += c["s72"] == "agree"
                if c["s8503"] != "agree" or c["s72"] != "agree":
                    detail.setdefault(name, []).append({"id": rid, **c})
            good = n["both"] > 0 and n["agree8503"] == len(cases) and n["agree72"] == len(cases)
            ok = ok and good
            lines.append(f"| {name} | {target.replace('s', 's. ', 1)} | {n['desk']} | {n['oracle']} | {n['both']} | "
                         f"{n['agree8503']}/{len(cases)} | {n['agree72']}/{len(cases)} |")
    finally:
        calc.REDUCTION_PER_MONTH, oracle.REDUCTION_PER_MONTH = keep_desk, keep_oracle
    lines += ["", ("**Held**: each targeted check failed on both sides, and every case agreed on both checks."
                   if ok else "**DID NOT HOLD**: see the disagreements below."), ""]
    for name, rows in detail.items():
        lines.append(f"- {name}: " + "; ".join(f"{x['id']} s. 8503 {x['s8503']}, s. 72 {x['s72']}" for x in rows[:10]))
    os.makedirs("docs/measurements", exist_ok=True)
    with open(f"docs/measurements/mutated-{a.split}-{stamp}.md", "w", encoding="utf-8") as f:
        f.write("\n".join(lines) + "\n")
    print("\n".join(lines))
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
