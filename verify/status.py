"""The member's expected status in the old system after a case, for the FICTIONAL plan: the separate calculator's side
of docs/termination.md, Reading R92 (version 3.0).

Written from R92's text and plan/plan-text.md (9.1, 9.2, 9.4, 9.6, 9.10, 9.13, sections 4 to 6), apart from the desk's
own table (services/desk/member_status.py), with which it shares no code. The amounts it carries come from this folder's
calculators (oracle.py for a retirement, termination.py for a termination), never from the desk. Nothing here is
actuarial or legal advice. Python standard library only.

Each function returns the status row the old system must show for the case's benefit file, with the money as a
string of two decimals ("1234.56", "0.00") and the dates as ISO strings, or None when the case changes no status.
`same(row, read)` compares a row with what was read from the old system's screens, field by field.
"""

from __future__ import annotations

from datetime import date
from decimal import ROUND_HALF_UP, Decimal

FORMS = ("JS60", "G060")                         # plan 6.1 and 6.2
CHOICES = {"transfer": "TRANSFERE", "deferred": "DIFFERE", "refund": "REMBOURSE"}   # docs/termination.md section 12


def _money(x) -> str:
    if x is None:
        raise ValueError("an amount is needed")
    return str(Decimal(str(x)).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP))


def _day(x) -> str:
    return date.fromisoformat(str(x)).isoformat()


def retirement(start: str, monthly, form: str) -> dict:
    """A retirement: RETRAITE from the pension's start date, the pension in pay and its form (plan 4 to 6, 8.2)."""
    if form not in FORMS:
        raise ValueError(f"a pension in pay has a form of plan 6 ({form!r})")
    return {"status": "RETRAITE", "effective": _day(start), "monthly": _money(monthly), "form": form}


def termination(termination_date: str, deferred_monthly) -> dict:
    """A termination: TERMINE from the termination date (plan 9.1), carrying the deferred pension (9.2), with no form
    (9.4: section 6 applies only when the pension starts). The member's choice is not yet made."""
    return {"status": "TERMINE", "effective": _day(termination_date), "monthly": _money(deferred_monthly), "form": None}


def answer(choice: str, received: str, deferred_monthly=None) -> dict:
    """The member's answer to the termination statement, from the day it was received: keep (DIFFERE, the deferred
    pension, no form), transfer (TRANSFERE) or refund (REMBOURSE), the last two with no pension (9.13: the value
    replaces it)."""
    status = CHOICES[choice]
    monthly = _money(deferred_monthly) if status == "DIFFERE" else "0.00"
    return {"status": status, "effective": _day(received), "monthly": monthly, "form": None}


def recompute(changed: bool, start: str, revised_monthly=None, form: str | None = None) -> dict | None:
    """The year-end recompute: a changed pension stays RETRAITE from the same start date with the revised amount
    (plan 2.4, R30); a confirmed one changes nothing (R32)."""
    if not changed:
        return None
    return retirement(start, revised_monthly, form)


def same(row: dict | None, read: dict | None) -> bool:
    """`row` (this module's) equals `read` (the old system's status row as the robot read it: status, effective as ISO,
    monthly as a number or a string, form or None): every field, the money to the cent."""
    if row is None or read is None:
        return row is read
    try:
        return (row["status"] == read.get("status") and row["effective"] == read.get("effective")
                and Decimal(row["monthly"]) == Decimal(str(read.get("monthly"))).quantize(Decimal("0.01"))
                and (row["form"] or None) == (read.get("form") or None))
    except (ArithmeticError, TypeError, ValueError):
        return False
