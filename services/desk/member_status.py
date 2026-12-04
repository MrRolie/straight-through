"""The member's status in the old system after a case: the desk's table of docs/termination.md, Reading R92.

Each case that enters a benefit file sets the member's status on that file (the old system's screen 05), from the
file's own date: the type of the file says which status. A case with no file (a confirmed recompute, a reviewer's
letter) changes nothing. The separate calculator writes the same table apart (verify/status.py); the measurement
compares the old system's screens with it, never with this.
"""
import readings

# The benefit file's type (the old system's F02) -> the status it sets (R92).
STATUS_OF = {"R": "RETRAITE", "M": "RETRAITE", "T": "TERMINE", "D": "DIFFERE", "X": "TRANSFERE", "B": "REMBOURSE"}
NO_PENSION = ("TRANSFERE", "REMBOURSE")          # plan 9.13: the value replaces the pension


def file_type(k):
    """The type of benefit file the case's calculation enters (as the workflow's entry sends it), or None."""
    if k.get("no_entry") and not k.get("entered_as"):
        return None
    return k.get("entry_type") or (None if k.get("kind") in ("recompute", "election", "termination") else "R")


def due(c, letter=False):
    """The change the case makes to the member's status, or None: {member_no, status, effective, monthly, form,
    file}. `letter`: the case mails the reviewer's letter, which enters nothing."""
    if not readings.STATUS_UPDATE or letter:
        return None
    k = c.get("calc") or {}
    t = file_type(k)
    f = c.get("legacy_no") or k.get("entered_as")
    if t not in STATUS_OF or not f:
        return None
    status = STATUS_OF[t]
    if status == "TERMINE" or status == "DIFFERE":
        monthly = k.get("deferred_monthly")       # plan 9.2: the deferred pension, not in pay
    elif status in NO_PENSION:
        monthly = 0.0
    else:
        monthly = k.get("monthly")                # the pension in pay (R), or as revised (M)
    # a figure missing from the calculation stays missing (None): no read-back can then confirm it, so nothing is mailed
    return {"member_no": (c.get("member") or {}).get("member_no"), "status": status,
            "effective": k.get("entry_date") or k.get("retirement_date"),
            "monthly": None if monthly is None else round(float(monthly), 2),
            "form": k.get("form") if status == "RETRAITE" else None, "file": f}


def matches(row, d):
    """A status row as the robot read it equals the change due: every field, the amount to the cent."""
    if not isinstance(row, dict) or d is None:
        return False
    try:
        return (row.get("status") == d["status"] and row.get("effective") == d["effective"]
                and round(float(row.get("monthly")) * 100) == round(float(d["monthly"]) * 100)
                and (row.get("form") or None) == (d["form"] or None) and row.get("file") == d["file"])
    except (TypeError, ValueError):
        return False


def confirmed(read, d):
    """What the robot read back confirms the change: the row on the file is the one due, and it is the member's
    current status."""
    read = read or {}
    return matches(read.get("row"), d) and matches(read.get("read_back"), d)
