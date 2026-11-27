"""Offline: the Rounding rule's pieces (s. 143 first payment and balance, s. 8517 limit and cash excess, s. 66
right) that a termination run recorded for the desk, against the separate calculator's output on the label's member
and request. Sends nothing.

    docker compose run --rm tools python -I harness/term_pieces.py term_tune:<run> term_heldout:<run>
"""
import json
import sys
from decimal import Decimal

sys.path.insert(0, "verify")
import termination as oracle_term  # noqa: E402  (verify/termination.py, the separate calculator)


def norm66(x):
    """The desk says "to be determined"; the separate calculator "to be determined with the published spreads"."""
    return "to be determined" if str(x).startswith("to be determined") else x


def cents(x):
    return Decimal(str(x)).quantize(Decimal("0.01"))


def main(args):
    members = {m["member_no"]: m for m in json.load(open("data/runtime/seed/members.json", encoding="utf-8"))["members"]}
    lines, n, agree = [], 0, 0
    for arg in args:
        split, run = arg.split(":")
        labels = {r["id"]: r for r in json.load(open(f"labelled/{split}.json", encoding="utf-8"))["requests"]}
        for x in json.load(open(f"docs/measurements/{run}.json", encoding="utf-8"))["rows"]:
            t = x.get("termination")
            if not t or t["desk"]["low"] is None:
                continue
            r, m = labels[x["id"]], members[labels[x["id"]]["member_no"]]
            o = oracle_term.expected_termination({k: m[k] for k in ("dob", "joined", "earnings", "spouse", "sex")},
                                                 r["request"]["termination_date"], r["request"])
            d = t["desk"]
            pairs = [("first payment, low", d["first_payment"][0], o["s143"]["first_payment_low"]),
                     ("first payment, high", d["first_payment"][1], o["s143"]["first_payment_high"]),
                     ("balance, low", d["balance"][0], o["s143"]["balance_low"]),
                     ("balance, high", d["balance"][1], o["s143"]["balance_high"]),
                     ("s. 8517 limit", d["limit_8517"], o["s8517"]["limit"]),
                     ("cash excess, low", d["cash_above_limit"][0], o["s8517"]["cash_excess_low"]),
                     ("cash excess, high", d["cash_above_limit"][1], o["s8517"]["cash_excess_high"])]
            bad = [w for w, a, b in pairs if cents(a) != cents(b)] + (["s. 66"] if norm66(d["refund"]) != norm66(o["s66"]["right"]) else [])
            n += 1
            agree += not bad
            lines.append(f"| {split} {x['id']} | {d['refund']} | {'agree' if not bad else 'differ: ' + ', '.join(bad)} |")
    out = ["# Termination: the Rounding rule's pieces against the separate calculator", "",
           f"Runs {', '.join(args)}. Every valued case: {agree} of {n} agree on all eight figures, to the cent.", "",
           "| Case | s. 66 right | Verdict |", "|---|---|---|"] + lines
    print("\n".join(out))
    return 0 if agree == n else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
