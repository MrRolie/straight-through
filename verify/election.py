"""Separate calculator for the windows of the member's election in the FICTIONAL plan: docs/termination.md section
12.2 (chosen by the author from the project's proposals on 2026-12-01), plan 2.1 and section 4 of that page (the transfer cutoff, R3). Standard
library only; shares no code with the desk.

Its readings are its own copies of R19, R20, R22 and R23 (verify/README.md, "Election"), kept as drafted by the author's
choice of 2026-12-01, kept here on purpose: a later change of reading is made in services/desk/readings.py and here, and
tests/test_election.py's agreement test fails until both say the same. Nothing here is actuarial or legal advice.
"""
from __future__ import annotations

from datetime import date, timedelta

# E19 (R19): days from the mailing of the statement to its receipt.
RECEIPT_LAG_DAYS = 0
# E20 (R20): the start day of a window is day 0; the last day inside is day 90.
LAST_DAY = 90
# E22 (R22): for a transfer, no fifth anniversary after the cutoff opens a window; for a refund, only those before
# the normal retirement date.
ANNIVERSARIES_TO_CUTOFF = True
REFUND_ANNIVERSARIES_BEFORE_NRD = True
# E23 (R23): the cutoff window opens on the transfer cutoff (alternative: the 55th birthday).
CUTOFF_WINDOW_ON_CUTOFF = True


def years_later(d: date, n: int) -> date:
    """The n-th anniversary; a 29 February falls on 28 February in a common year (R16)."""
    if d.month == 2 and d.day == 29:
        y = d.year + n
        leap = y % 4 == 0 and (y % 100 != 0 or y % 400 == 0)
        return date(y, 2, 29 if leap else 28)
    return d.replace(year=d.year + n)


def normal_retirement_date(dob: date) -> date:
    """Plan 2.1: the first day of the month following the 65th birthday."""
    y, m = dob.year + 65, dob.month + 1
    if m == 13:
        y, m = y + 1, 1
    return date(y, m, 1)


def transfer_cutoff(dob: date) -> date:
    """Section 4, R3: the normal retirement date minus 10 years."""
    nrd = normal_retirement_date(dob)
    return date(nrd.year - 10, nrd.month, 1)


def windows(right: str, dob: date, termination_date: date, statement_mailed: date) -> list[dict]:
    """Every window of `right` ("transfer": Act s. 99, second paragraph; "refund": Act s. 66, first paragraph) for a
    member born `dob` whose active membership ended on `termination_date`, whose statement was mailed on
    `statement_mailed`. Sorted by start; an empty list for a transfer with no transfer right."""
    nrd, cutoff = normal_retirement_date(dob), transfer_cutoff(dob)
    if right == "transfer" and termination_date > cutoff:
        return []
    received = statement_mailed + timedelta(days=RECEIPT_LAG_DAYS)
    found = [{"kind": "first", "start": received}]
    k = 1
    while True:
        a = years_later(termination_date, 5 * k)
        if right == "transfer":
            if a >= nrd or (ANNIVERSARIES_TO_CUTOFF and a > cutoff):
                break
        elif a >= nrd and REFUND_ANNIVERSARIES_BEFORE_NRD:
            break
        if k > 20:
            break
        found.append({"kind": f"fifth-{k}", "start": a})
        k += 1
    if right == "transfer":
        found.append({"kind": "cutoff", "start": cutoff if CUTOFF_WINDOW_ON_CUTOFF else years_later(dob, 55)})
    for w in found:
        w["end"] = w["start"] + timedelta(days=LAST_DAY)
    found.sort(key=lambda w: (w["start"], w["kind"]))
    return [{"kind": w["kind"], "start": w["start"].isoformat(), "end": w["end"].isoformat()} for w in found]


def classify(right: str, dob: date, termination_date: date, statement_mailed: date, applied: date) -> dict:
    """Where an application received on `applied` falls: open (bool), the window (kind, start, end) or None, the
    value's basis ("a": s. 98(2)(a), the statement's value; "b": the value on the day of application), and the
    windows that start after `applied`. An application inside the first window is in the first window, whatever
    other window also holds it (s. 98(2)(a): within 90 days of the statement, the statement's value applies);
    outside it, the window that started earliest."""
    ws = windows(right, dob, termination_date, statement_mailed)
    a = applied.isoformat()
    inside = [w for w in ws if w["start"] <= a <= w["end"]]
    firsts = [w for w in inside if w["kind"] == "first"]
    hit = (firsts or inside or [None])[0]
    return {"open": hit is not None, "window": hit,
            "basis": None if hit is None else ("a" if hit["kind"] == "first" else "b"),
            "later": [w for w in ws if w["start"] > a]}
