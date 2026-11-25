"""Retirement pension calculation and rule checks for the FICTIONAL plan.

Each rule cites its source: the plan text (plan/plan-text.md, fictional, unreviewed
draft), the Supplemental Pension Plans Act (CQLR c R-15.1), or the Income Tax
Regulations. Public figures come from rules/figures.json (CRA, cited there).

`assess` returns the route and every reason. The model's own view of the request
never routes it: only facts checked against the plan's record and the plan's rules.
"""
import json
import os
import unicodedata
from datetime import date

FIGURES = json.load(open(os.environ.get("FIGURES", "/rules/figures.json")))


def d(s):
    try:
        return date.fromisoformat(s) if s else None
    except ValueError:
        return None


def months_between(a, b):
    """Complete months from a to b."""
    return (b.year - a.year) * 12 + (b.month - a.month) - (1 if b.day < a.day else 0)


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


def calculate(member, ret):
    dob, joined = d(member["dob"]), d(member["joined"])
    years = [ret.year - 3, ret.year - 2, ret.year - 1]                         # plan 2.4
    missing = [y for y in years if str(y) not in member["earnings"] or str(y) not in FIGURES["ympe"]]
    if missing:
        return None, [f"earnings or YMPE missing for {missing} (plan 2.4, 2.5)"]
    if joined >= ret:
        return None, ["joined the plan on or after the retirement date: no credited service (plan 2.2)"]
    fae = sum(member["earnings"][str(y)] for y in years) / 3                     # plan 2.4
    avg_ympe = sum(FIGURES["ympe"][str(y)] for y in years) / 3                  # plan 2.5
    service_m = months_between(joined, ret)                                      # plan 2.2
    age_m = months_between(dob, ret)
    points_m = age_m + service_m                                                 # plan 2.6
    lower = 0.013 * min(fae, avg_ympe)                                           # plan 4.1
    upper = 0.020 * max(fae - avg_ympe, 0)
    normal = service_m / 12 * (lower + upper)
    unreduced = age_m >= 62 * 12 or points_m >= 85 * 12                          # plan 5.2
    to_62 = max(0, 62 * 12 - age_m)
    to_85 = max(0, -(-(85 * 12 - points_m) // 2))       # points grow 2 a month; a part month counts (open question 1)
    red_m = 0 if unreduced else min(to_62, to_85)                                # plan 5.3
    db_limit = FIGURES["db_limit"].get(str(ret.year))                            # ITR s. 8504, plan 4.2
    cap = service_m / 12 * db_limit if db_limit else None
    capped = min(normal, cap) if cap is not None else normal                    # the cap applies to the 4.1 pension,
    annual = capped * (1 - 0.0025 * red_m)                                      # then the 5.3 reduction
    return {
        "retirement_date": ret.isoformat(), "fae_years": years, "fae": round(fae, 2), "avg_ympe": round(avg_ympe, 2),
        "service_months": service_m, "service_years": round(service_m / 12, 4), "age_months": age_m,
        "points_months": points_m, "accrual_lower": round(lower, 2), "accrual_upper": round(upper, 2),
        "normal_annual": round(normal, 2), "reduction_months": red_m, "reduction_pct": round(0.25 * red_m, 2),
        "annual": round(annual, 2), "monthly": round(annual / 12, 2),
        "form": "JS60" if member.get("spouse") else "G060",                     # plan 6.1, 6.2
        "ita_cap_annual": round(cap, 2) if cap is not None else None,
        "ita_cap_binds": cap is None or normal > cap,
    }, []


def assess(fields, member, received, source, sender, text=None, others=(), free_text=None):
    """fields: what the request states. member: the record read from the old system's screens (or None).
    text: the free text the model read (email), or None for the form. Returns (route, reasons, calc)."""
    reasons = []
    for o in others:                       # one member, one retirement: a second open request is never sent untouched
        reasons.append(f"possible duplicate of case #{o['id']} ({o['state']}) for the same member")
    if text is not None and fields:
        for k, what in (("requested_retirement_date", "retirement date"), ("date_of_birth", "date of birth")):
            if fields.get(k) and not written(text, fields[k]):
                reasons.append(f"the {what} read ({fields[k]}) is not written in the request as such")
    x = fields or {}
    if not fields:
        return "review", ["the request could not be read"], None
    if x.get("request_type") != "retirement":
        reasons.append(f"not a retirement request (read as '{x.get('request_type')}')")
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
    on_file = bool(member.get("spouse"))
    said = x.get("has_spouse")
    if said == "unknown":
        reasons.append("does not say whether there is a spouse (plan 6; Act s. 87)")
    elif (said == "yes") != on_file:
        reasons.append(f"says spouse '{said}', the record says {'a spouse' if on_file else 'none'} (plan 6; Act s. 87)")
    elif said == "yes" and x.get("spouse_date_of_birth") and member["spouse"].get("dob") \
            and x["spouse_date_of_birth"] != member["spouse"]["dob"]:
        reasons.append("spouse's date of birth does not match the record (plan 6)")
    calc, errs = calculate(member, ret)
    reasons += errs
    if calc and calc["ita_cap_binds"]:
        reasons.append("Income Tax Regulations s. 8504 maximum binds or is unknown (plan 4.2)")
    return ("review" if reasons else "clean"), reasons, calc
