"""The year-end recompute of an estimated retirement pension, computed again apart from the desk (FICTIONAL plan).

Written from docs/worked-examples.md, "Year-end recompute" (plan 2.3, 2.4 and readings R31 to R36, chosen by the author from the project's proposals on 2026-12-01), with
this directory's own pension arithmetic (oracle.py). It shares no code with the desk. What that is worth is in
verify/README.md, "Year-end recompute": the same agent session wrote this file, the desk's recompute.py and the
specification, having read the desk's calc.py and this directory's oracle.py.

Python standard library only. Not actuarial advice.
"""
from __future__ import annotations

from datetime import date
from decimal import ROUND_HALF_UP, Decimal

import oracle

# Its own copies of the readings, kept apart on purpose: a reading changed in one place only makes the agreement test
# (tests/test_recompute.py) fail until both say the same.
V33_FROM_RETIREMENT_DATE = True              # R33: each payment from the retirement date to the count day differs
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


def _whole_cents(x) -> int:
    """An amount of money as a whole number of cents (the amounts here are already to the cent)."""
    return int((Decimal(str(x)) * 100).to_integral_value())


def _money(cents: int) -> str:
    return f"{cents // 100}.{cents % 100:02d}"


def offset(owed: Decimal, payment: Decimal):
    """V33. The Act, s. 163.1, in this file's own words: from one pension payment, the committee may keep back, toward
    a debt owed to the fund, as much as the larger of two amounts and no more (without the member's written consent):
    (1) a quarter of that payment; (2) a twelfth of the amount to be recovered, but never above half of that payment.

    Worked in whole cents. Each allowance is a most, so a part of a cent is never kept: a quarter of 251,795 cents is
    62,948.75, of which 62,948 may be kept. "The amount to be recovered" is read as the debt when the deductions are
    set (R33, as the page says), so the same most applies to every payment until the last, which keeps what is left."""
    pay, debt = _whole_cents(payment), _whole_cents(owed)
    quarter = pay // 4                                  # (1)
    twelfth = min(debt // 12, pay // 2)                 # (2), with its ceiling
    most = quarter if quarter >= twelfth else twelfth
    if most <= 0:
        return None
    deductions = []
    while sum(deductions) < debt:
        deductions.append(min(most, debt - sum(deductions)))
    return {"per_payment": _money(most), "payments": len(deductions), "last": _money(deductions[-1])}


def open_years(member: dict, retirement_date: str, screen) -> list:
    """Plan 2.4 as the author chose R36 on 2026-12-01 from the project's proposed options: which of the three final-average-earnings years are still an
    estimate. `screen` is what the old system's year-end screen showed for the member, {"YYYY": {"final": ...}}, or
    None when it could not be read. A year is an estimate while that screen does not show it final, as True, at the
    same figure, to the cent, as the earnings on record for that year; a screen not read shows nothing final. Only a year with earnings on record can be an estimate (nothing else is confirmed).
    Returns the years in order; [] when the plan gives no three years for the date."""
    years = oracle.expected(member, retirement_date, cpm_path="/nonexistent").get("fae_years") or []
    shown = screen or {}
    out = []
    for y in years:
        if str(y) not in member["earnings"]:
            continue
        mark = shown.get(str(y)) or {}
        # final only when the mark is True AND shows the very figure the earnings screen shows, cent for cent: a mark
        # with another figure leaves the year an estimate (the statement must not be final on an unshown figure)
        same_figure = mark.get("base_paid") is not None and _cents(mark["base_paid"]) == _cents(member["earnings"][str(y)])
        if mark.get("final") is True and same_figure:
            continue
        out.append(y)
    return out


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
