"""Retirement pension calculation and rule checks for the FICTIONAL plan.

Each rule cites its source: the plan text (plan/plan-text.md, fictional, approved by the
author), the Supplemental Pension Plans Act (CQLR c R-15.1), or the Income Tax
Regulations. Public figures come from rules/figures.json (CRA, cited there).

`assess` returns the route and every reason. The model's own view of the request
never routes it: only facts checked against the plan's record and the plan's rules.
"""
import json
import os
import unicodedata

import election
import recompute
import second
import statutes
import straight
import termination
from datetime import date, timedelta
from decimal import Decimal
from fractions import Fraction

FIGURES = json.load(open(os.environ.get("FIGURES", "/rules/figures.json")))
REDUCTION_PER_MONTH = 0.0025          # plan 5.3; harness/mutated.py changes it to show the legal checks failing


def d(s):
    try:
        return date.fromisoformat(s) if s else None
    except ValueError:
        return None


def months_between(a, b):
    """Complete months from a to b (statutes.months_between: complete on the end month's last day when the start
    day does not exist in it)."""
    return statutes.months_between(a, b)


def birthday(dob, years):
    """The day the member reaches `years` of age (29 February: 28 February in a common year, approved 2026-11-25)."""
    return statutes.anniversary(dob, years)


def points_date(dob, joined, start, points_years=85):
    """Plan 2.6, 5.3: the first day on which age plus credited service, both in complete months, reaches
    `points_years` years, counted as if the member stayed in service. Both counts step on a known day of the
    month, so a day-by-day search from `start` is exact."""
    target, t = points_years * 12, start
    while months_between(dob, t) + months_between(joined, t) < target:
        t += timedelta(days=1)
    return t


def first_of_month_after(a, months=0):
    y, m = divmod(a.month - 1 + months + 1, 12)
    return date(a.year + y, m + 1, 1)


def norm(s):
    s = unicodedata.normalize("NFKD", s or "").encode("ascii", "ignore").decode()
    return " ".join(s.upper().replace("-", " ").replace("'", " ").split())


MONTHS = {"fr": ["janvier", "février", "mars", "avril", "mai", "juin", "juillet", "août", "septembre", "octobre",
                  "novembre", "décembre"],
          "en": ["january", "february", "march", "april", "may", "june", "july", "august", "september", "october",
                 "november", "december"]}


def written(text, iso_date):
    """Is this date written in the request, in any common form? The model's reading of a date is used
    only when the date can be found in the text; a date it produced on its own sends the case to review."""
    if not text or not iso_date:
        return False
    dt = d(iso_date)
    if not dt:
        return False
    t = " ".join(text.lower().replace(",", " ").split())
    forms = {dt.isoformat(), f"{dt.day:02d}/{dt.month:02d}/{dt.year}", f"{dt.day}/{dt.month}/{dt.year}",
             f"{dt.day:02d}-{dt.month:02d}-{dt.year}"}
    for lang, names in MONTHS.items():
        mo = names[dt.month - 1]
        forms |= {f"{dt.day} {mo} {dt.year}", f"{mo} {dt.day} {dt.year}", f"{mo} {dt.day}th {dt.year}",
                  f"{mo} {dt.day}st {dt.year}"}
        if dt.day == 1:
            forms |= {f"1er {mo} {dt.year}", f"{mo} {dt.year}", f"{mo} 1st {dt.year}"}
    return any(f in t for f in forms)


def fae_months(joined, years):
    """Plan 2.4 (R18): the months of each FAE year on or after the date of joining, complete months counted from the
    later of the joining date and 1 January to the next 1 January (0 to 12). The project's drafting of the author's
    ruling of 2026-11-26, approved by the author on 2026-11-27 (docs/termination.md, Status)."""
    return [max(0, min(12, months_between(max(joined, date(y, 1, 1)), date(y + 1, 1, 1)))) for y in years]


def accrual(member, ret, service_m):
    """Plan 2.4, 2.5, 4.1 and 4.2, exactly: the one implementation of the formula. The figures are decimals taken
    from their text, so the arithmetic is rational and the half-up rounding (docs/termination.md, Rounding) sees a
    true half cent as one (binary floats do not). Plan 2.4 (R18): on 2026-11-26 the author chose this option, as
    worded on the decision put to the author: "only salary paid while a member, averaged over the membership time
    in the three years". The project's drafting of it,
    approved by the author on 2026-11-27: salary taken as paid evenly over the year, so each FAE year enters with weight
    m_y / sum(m) (m_y its months of membership), earnings and YMPE alike, and None when no FAE year has a month of
    membership. With full membership in all three years each weight is 1/3."""
    years = [ret.year - 3, ret.year - 2, ret.year - 1]
    months = fae_months(d(member["joined"]), years)
    if not sum(months):
        return None
    w = [Fraction(n, sum(months)) for n in months]
    q = lambda x: Fraction(str(x))                                              # noqa: E731
    # a year of weight 0 (no month of membership) is not read: its salary was not paid while a member
    fae = sum(wy * q(member["earnings"][str(y)]) for wy, y in zip(w, years) if wy)   # plan 2.4 (R18)
    avg = sum(wy * q(FIGURES["ympe"][str(y)]) for wy, y in zip(w, years) if wy)      # plan 2.5, the same weights
    lower = Fraction(13, 1000) * min(fae, avg)                                   # plan 4.1
    upper = Fraction(2, 100) * max(fae - avg, 0)
    normal = Fraction(service_m, 12) * (lower + upper)
    limit = FIGURES["db_limit"].get(str(ret.year))                               # ITR s. 8504, plan 4.2
    cap = Fraction(service_m, 12) * q(limit) if limit else None
    return {"fae": fae, "avg_ympe": avg, "lower": lower, "upper": upper, "normal": normal, "cap": cap,
            "capped": min(normal, cap) if cap is not None else normal, "fae_months": months}


def exact_pension(member, ret, service_m):
    """The plan 4.1 pension capped by 4.2, as an exact rational (accrual())."""
    return accrual(member, ret, service_m)["capped"]


def calculate(member, ret):
    dob, joined = d(member["dob"]), d(member["joined"])
    years = [ret.year - 3, ret.year - 2, ret.year - 1]                         # plan 2.4
    weighted = [y for y, n in zip(years, fae_months(joined, years)) if n]        # R18: only years of membership
    missing = [y for y in weighted if str(y) not in member["earnings"] or str(y) not in FIGURES["ympe"]]
    if missing:
        return None, [f"earnings or YMPE missing for {missing} (plan 2.4, 2.5)"]
    if joined >= ret:
        return None, ["joined the plan on or after the retirement date: no credited service (plan 2.2)"]
    service_m = months_between(joined, ret)                                      # plan 2.2
    age_m = months_between(dob, ret)
    points_m = age_m + service_m                                                 # plan 2.6
    x = accrual(member, ret, service_m)                                          # plan 2.4, 2.5, 4.1, 4.2
    if x is None:
        return None, [f"no month of membership in the FAE years {years} (plan 2.4, R18 as the project drafted it): no "
                      "amount is computed"]
    unreduced = age_m >= 62 * 12 or points_m >= 85 * 12                          # plan 5.2
    b62 = birthday(dob, 62)
    d85 = ret if unreduced else points_date(dob, joined, ret)
    # plan 5.3: complete months from the retirement date to the earlier end date (the author's ruling, 2026-11-25)
    red_m = 0 if unreduced else months_between(ret, min(b62, d85))
    capped, cap = x["capped"], x["cap"]                                          # the cap applies to the 4.1 pension,
    annual = capped * (1 - Fraction(str(REDUCTION_PER_MONTH)) * red_m)          # then the 5.3 reduction
    c = lambda v: float(termination.cents(v))                                    # noqa: E731  half up, exactly
    d4 = lambda v: float(termination.cents(v * 100) / 100)                       # noqa: E731  four places, for display
    return {
        "retirement_date": ret.isoformat(), "fae_years": years, "fae_months": x["fae_months"],
        "fae": c(x["fae"]), "avg_ympe": c(x["avg_ympe"]),
        "service_months": service_m, "service_years": round(service_m / 12, 4), "age_months": age_m,
        "points_months": points_m, "accrual_lower": d4(x["lower"]), "accrual_upper": d4(x["upper"]),
        "normal_annual": c(x["normal"]), "birthday_62": b62.isoformat(),
        "points_85_date": None if unreduced else d85.isoformat(),
        "reduction_months": red_m, "reduction_pct": round(0.25 * red_m, 2),
        "annual": c(annual), "monthly": c(annual / 12),
        "capped_exact": float(capped), "annual_exact": float(annual),           # unrounded, for the legal checks
        "form": "JS60" if member.get("spouse") else "G060",                     # plan 6.1, 6.2
        # plan 6.1: the spouse receives 60% of the pension, for r. 6 s. 58(4)(c.2)
        "survivor_annual": c(annual * Fraction(3, 5)) if member.get("spouse") else None,
        "survivor_monthly": c(annual * Fraction(3, 5) / 12) if member.get("spouse") else None,
        "ita_cap_annual": c(cap) if cap is not None else None,
        "ita_cap_binds": cap is None or x["normal"] > cap,
    }, []


def assess(fields, member, received, source, sender, text=None, others=(), free_text=None, election_ctx=None,
           receipt=None, history=None, subject=None):
    """fields: what the request states. member: the record read from the old system's screens (or None).
    text: the free text the model read (email), or None for the form. election_ctx: for an answer to a termination
    statement, what the desk holds about the statement it names (election.assess); for a year-end recompute, the
    retirement case it recomputes (recompute.assess), with `received` the desk's day. Every path, the election and
    the recompute included, goes through the checks below before its own. For a termination's gate (straight.py):
    receipt, how `received` was dated ({"basis", "clock_settable"}, R85); history, the member's other cases in any
    state (R82); subject, the email's subject (R81). Returns (route, reasons, calc)."""
    reasons = []
    for o in others:                       # one member, one retirement: a second open request is never sent untouched
        reasons.append(f"possible duplicate of case #{o['id']} ({o['state']}) for the same member")
    if text is not None and fields:
        for k, what in (("requested_retirement_date", "retirement date"), ("termination_date", "last day of employment"),
                        ("date_of_birth", "date of birth")):
            if fields.get(k) and not written(text, fields[k]):
                reasons.append(f"the {what} read ({fields[k]}) is not written in the request as such")
    x = fields or {}
    if not fields:
        return "review", ["the request could not be read"], None
    kind = x.get("request_type")
    if kind not in ("retirement", "termination", "election", "recompute"):
        reasons.append(f"neither a retirement nor a termination request (read as '{kind}')")
    if x.get("member_questions"):
        reasons.append(f"the member asks: {x['member_questions']}")
    elif free_text and "?" in free_text:
        # The model can miss a question (held-out run eval-heldout3-20261125T213307Z): a question mark in
        # anything the member wrote sends the case to a person, whatever the model read.
        reasons.append("the member's message contains a question (a question mark), not read as one by the model")
    if not x.get("member_no"):
        reasons.append("no member number stated (plan 8.3)")
        return "review", reasons, None
    if not member:
        reasons.append(f"member {x['member_no']} not found in the old system (plan 8.3)")
        return "review", reasons, None
    # plan 8.3: the request is the member's own only when these all match the record
    if not x.get("surname") or norm(x["surname"]) != norm(member["surname"]):
        reasons.append(f"surname '{x.get('surname')}' does not match the record (plan 8.3)")
    if not x.get("date_of_birth"):
        reasons.append("no date of birth stated (plan 8.3)")
    elif x["date_of_birth"] != member["dob"]:
        reasons.append(f"date of birth {x['date_of_birth']} does not match the record (plan 8.3)")
    if source == "email" and (sender or "").strip().lower() != (member.get("email") or "").lower():
        reasons.append("sent from an address that is not the one on record (plan 8.3)")
    if kind == "election":                       # docs/termination.md section 12, after the checks above
        return election.assess(x, member, received, reasons, election_ctx or {}, text)
    if kind == "recompute":                      # plan 2.4 (R30): the statement's own facts against the record now
        return recompute.assess(x, member, received, reasons, election_ctx or {})
    if kind == "termination":
        return assess_termination(x, member, received, reasons, source=source, sender=sender, free_text=free_text,
                                  others=others, receipt=receipt, history=history, subject=subject)
    if member.get("employment_last_day"):
        # calculate() credits service to the retirement date; a member whose employment has ended has a deferred
        # pension (plan 9), which this path does not compute.
        reasons.append(f"the plan's record shows employment ended on {member['employment_last_day']}: a deferred "
                       "member's pension start is for a person (plan 9.3)")
    ret = d(x.get("requested_retirement_date"))
    if not ret:
        reasons.append("no valid retirement date stated (plan 8.1)")
        return "review", reasons, None
    if ret.day != 1:
        reasons.append(f"retirement date {ret} is not the first of a month (plan 8.2)")
        ret = date(ret.year, ret.month, 1)
    if ret <= received:
        reasons.append(f"retirement date {ret} is not after the request date {received}")
    dob = d(member["dob"])
    if months_between(dob, ret) < 55 * 12:
        reasons.append("under 55 at the retirement date: no early pension (plan 5.1; Act s. 71)")
    nrd = first_of_month_after(date(dob.year + 65, dob.month, 1))                # plan 2.1
    if ret > nrd:
        reasons.append(f"starts after the normal retirement date {nrd}: postponed pension (plan 7.1)")
    reasons += spouse_reasons(x, member)
    calc, errs = calculate(member, ret)
    reasons += errs
    if calc:
        calc["estimated_years"] = estimated_years(member, calc["fae_years"])
        after = [y for y in calc["estimated_years"] if y < received.year]
        if after:                       # the year is over but not yet final: the statement says so (desk.retirement_rows)
            calc["estimated_after_year_end"] = after
        for y in calc["fae_years"]:
            pair = mark_disagrees(member, y)
            if pair:                    # an estimate, and a person looks (R36: never final on a figure its mark lacks)
                reasons.append(f"the old system's earnings screen shows {pair[0]:,.2f} for {y}, its year-end screen "
                               f"marks {y} final at {pair[1] if pair[1] is None else format(pair[1], ',.2f')}: "
                               "counted as an estimate (plan 2.4)")
    if calc and calc["ita_cap_binds"]:
        reasons.append("Income Tax Regulations s. 8504 maximum binds or is unknown (plan 4.2)")
    if calc and ret <= nrd:
        reasons += legal_checks(member, ret, nrd, calc)
    return ("review" if reasons else "clean"), reasons, calc


def legal_checks(member, ret, nrd, calc):
    """docs/legal-checks.md. A failed check, or one that could not run, sends the case to a person."""
    x = calc["capped_exact"]                     # the section-4 pension after the s. 8504 cap, unreduced, unrounded
    out = []
    try:
        calc["s8503"] = statutes.s8503(member, ret, x, calc["annual_exact"])
        if not calc["s8503"]["pass"]:
            out.append(f"Income Tax Regulations s. 8503(3)(c)(ii): the pension {calc['s8503']['annual']:,.2f} exceeds "
                       f"the early retirement limit {calc['s8503']['limit_annual']:,.2f} ({calc['s8503']['y_months']} months)")
    except Exception as e:                       # never clean on a check that did not run
        out.append(f"Income Tax Regulations s. 8503(3)(c)(ii) check could not run ({e.__class__.__name__}: {e})")
    if ret >= nrd:                               # s. 72 compares an early pension with the normal one
        return out
    try:
        calc["s72"] = statutes.s72(member, ret, nrd, x, calc["annual_exact"])
        if not calc["s72"]["pass"]:
            bad = [f"s1 {c['s1']:.1%}, s2 {c['s2']:.1%}" for c in calc["s72"]["corners"] if not c["pass"]]
            out.append("Supplemental Pension Plans Act s. 72: the early pension is worth less than the normal pension "
                       f"at the start date ({'; '.join(bad)}; rates of {calc['s72']['rates_month']})")
    except Exception as e:
        out.append(f"Supplemental Pension Plans Act s. 72 check could not run ({e.__class__.__name__}: {e})")
    return out


def estimated_years(member, fae_years):
    """Plan 2.4, R30 as the author ruled R36 on 2026-12-01 ("Estimate until the final mark (Recommended)"): a year of
    the final average earnings counts at the salary on record, and the pension is an estimate, until the old system
    marks that year's earnings final (its year-end screen, F10, read by the robot through the screens: `year_end`,
    the same source the recompute uses). A record read without that screen cannot show the mark: every year with
    earnings on record then counts as an estimate (fail safe). A year with no earnings on record has nothing to
    confirm. A mark counts only when it says final as True and the figure it shows is the year's earnings read on the earnings
    screen, to the cent: the two screens are read at different moments, and a statement must never be final on a
    figure its mark does not show (`mark_disagrees` names the pair for the reviewer)."""
    marks = member.get("year_end")
    earnings = member.get("earnings") or {}
    return [y for y in fae_years if str(y) in earnings
            and not (marks is not None and final_mark(marks.get(str(y))) and not mark_disagrees(member, y))]


def final_mark(mark):
    return isinstance(mark, dict) and mark.get("final") is True


def cents(x):
    return None if x is None else Decimal(str(x)).quantize(Decimal("0.01"))


def mark_disagrees(member, y):
    """The year's final mark shows another figure than the earnings screen: (earnings, mark's base_paid), else None."""
    mark = (member.get("year_end") or {}).get(str(y))
    shown = (member.get("earnings") or {}).get(str(y))
    if not final_mark(mark) or shown is None or cents(mark.get("base_paid")) == cents(shown):
        return None
    return shown, mark.get("base_paid")


def spouse_reasons(x, member):
    on_file, said = bool(member.get("spouse")), x.get("has_spouse")
    if said == "unknown":
        return ["does not say whether there is a spouse (plan 6; Act s. 87)"]
    if (said == "yes") != on_file:
        return [f"says spouse '{said}', the record says {'a spouse' if on_file else 'none'} (plan 6; Act s. 87)"]
    if said == "yes" and x.get("spouse_date_of_birth") and member["spouse"].get("dob") \
            and x["spouse_date_of_birth"] != member["spouse"]["dob"]:
        return ["spouse's date of birth does not match the record (plan 6)"]
    return []


def assess_termination(x, member, received, reasons, source=None, sender=None, free_text=None, others=(),
                       receipt=None, history=None, subject=None):
    """plan section 9, docs/termination.md. Plan 9.12 as amended 2026-12-02: the separate calculator recomputes every
    termination the desk computes (second.py), and the case goes straight through only when every fact is confirmed on
    the old system and the two agree (straight.py, R77 to R86); anything else goes to the reviewer with its reasons."""
    last = d(x.get("termination_date"))
    if not last:
        reasons.append("no valid last day of employment stated (r. 6 s. 58(1))")
        return "review", reasons, None
    record = member.get("employment_last_day")
    if not record:                                                            # R10 as the author approved
        reasons.append(f"the plan's record shows no end of employment; the stated last day {last} is not confirmed")
    elif record != last.isoformat():
        reasons.append(f"the stated last day {last} differs from the plan's record ({record})")
    if last > received:
        reasons.append(f"the last day {last} is after the request date {received}")
    reasons += [r for r in spouse_reasons(x, member) if "does not say" not in r]   # the record decides the form
    accrued, errs = calculate(member, last)
    if not accrued:
        return "review", reasons + errs, None
    accrued = dict(accrued, capped_fraction=exact_pension(member, last, accrued["service_months"]))
    k, more = termination.assess(member, last, received, accrued)
    reasons += more
    if k["ita_cap_binds"]:
        reasons.append("Income Tax Regulations s. 8504 maximum binds or is unknown (plan 4.2)")
    # R84: the separate calculator, on the same record and request (never a figure computed above)
    k["second_calculator"] = second.check(k, member, last, received, source)
    gate = straight.decide({"member": member, "fields": x, "stated": last, "received": received, "receipt": receipt,
                            "source": source, "sender": sender, "subject": subject, "free_text": free_text,
                            "others": list(others), "history": None if history is None else list(history),
                            "reasons": list(reasons), "calc": k})
    k["straight_through"] = gate
    if gate["clean"]:
        k["sent_by"] = "the desk, with no reviewer: every fact confirmed on the old system and both calculators agree"
        return "clean", [], k
    return "review", reasons + straight.reason_lines(gate) + second.reason_lines(k["second_calculator"]), k
