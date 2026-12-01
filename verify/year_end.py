"""The year-end recompute of an estimated retirement pension, computed again apart from the desk (FICTIONAL plan).

Written from docs/worked-examples.md, "Year-end recompute" (plan 2.3, 2.4 and readings R31 to R36, UNREVIEWED), with
this directory's own pension arithmetic (oracle.py). It shares no code with the desk. What that is worth is in
verify/README.md, "Year-end recompute": the same agent session wrote this file, the desk's recompute.py and the
specification, having read the desk's calc.py and this directory's oracle.py.

Python standard library only. Not actuarial advice.
"""
from __future__ import annotations

from datetime import date
from decimal import ROUND_DOWN, ROUND_HALF_UP, Decimal

import oracle

# Its own copies of the readings, kept apart on purpose: a ruling changed in one place only makes the agreement test
# (tests/test_recompute.py) fail until both say the same.
V33_FROM_RETIREMENT_DATE = True              # R33: each payment from the retirement date to the count day differs
V33_OFFSET = (Decimal("0.25"), Decimal("0.50"))   # R33, Act s. 163.1 (1) and (2)
V35_COMPARE = ("monthly", "annual")         # R35: the two amounts paid, to the cent


def _cents(x) -> Decimal:
    return Decimal(str(x)).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)


def payments(start: date, day: date) -> int:
    """V33: monthly payments on the first of each month from `start` up to and including `day`."""
    n = 0
    y, m = start.year, start.month
    while date(y, m, 1) <= day:
        n += 1
        y, m = (y + 1, 1) if m == 12 else (y, m + 1)
    return n


def _cents_down(x: Decimal) -> Decimal:
    return x.quantize(Decimal("0.01"), rounding=ROUND_DOWN)


def offset(owed: Decimal, payment: Decimal):
    """V33, Act s. 163.1: each later payment reduced by the greater of 25% of it and 1/12 of the amount owed, at most
    50% of it; the last payment takes what is left. The Act sets a ceiling: the limit is cut to the cent, never
    rounded up."""
    share, cap = V33_OFFSET
    limit = _cents_down(max(payment * share, min(owed / 12, payment * cap)))
    count, left = 0, owed
    while left > 0:
        count += 1
        last = min(limit, left)
        left -= last
    return {"per_payment": str(limit), "payments": count, "last": str(last)}


def expected_recompute(member: dict, retirement_date: str, final: dict, recompute_day: str,
                       count_day: str | None = None) -> dict:
    """member: the record the statement used ({"dob", "joined", "earnings", "spouse"}), the open years' earnings being
    the salary on record. final: the payroll's year-end entries for those years, {"YYYY": {"base_paid", "bonus"}};
    the bonus is not base salary (plan 2.3) and is never added. recompute_day: the day of the recompute (ISO).
    count_day: the day the payments made at the estimate are counted to (ISO; the approval or the mailing, which
    the payment after it is the first at the revised amount); the recompute day when absent.

    Returns the estimate and the revised amounts (strings, cents), whether the amount changed (R35), the monthly
    difference, the payments made at the estimate and the adjustment (R33), and the s. 163.1 offset of an
    overpayment. Raises oracle.UnsupportedYear for a retirement year without its published figures."""
    est = oracle.expected(member, retirement_date, cpm_path="/nonexistent")
    earnings = dict(member["earnings"])
    for y, f in final.items():
        earnings[str(y)] = f["base_paid"]
    rev = oracle.expected(dict(member, earnings=earnings), retirement_date, cpm_path="/nonexistent")
    if est["monthly"] is None or rev["monthly"] is None:
        return {"eligible": False, "estimate": est, "revised": rev}
    amounts = {"estimate": {"monthly": Decimal(est["monthly"]), "annual": _cents(est["annual"])},
               "revised": {"monthly": Decimal(rev["monthly"]), "annual": _cents(rev["annual"])}}
    changed = any(amounts["estimate"][k] != amounts["revised"][k] for k in V35_COMPARE)
    diff = amounts["revised"]["monthly"] - amounts["estimate"]["monthly"]
    day = date.fromisoformat(count_day or recompute_day)
    n = payments(date.fromisoformat(retirement_date), day) if V33_FROM_RETIREMENT_DATE else 0
    adjustment = diff * n if changed else Decimal(0)
    return {"eligible": True,
            "estimate_monthly": str(amounts["estimate"]["monthly"]), "estimate_annual": str(amounts["estimate"]["annual"]),
            "revised_monthly": str(amounts["revised"]["monthly"]), "revised_annual": str(amounts["revised"]["annual"]),
            "changed": changed,
            "direction": None if not changed else "lower" if (diff < 0 or (diff == 0 and amounts["revised"]["annual"]
                                                                          < amounts["estimate"]["annual"])) else "higher",
            "monthly_difference": str(diff), "payments_at_estimate": n, "adjustment": str(adjustment),
            "offset": offset(-adjustment, amounts["revised"]["monthly"]) if adjustment < 0 else None}
