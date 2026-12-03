"""Termination of active membership: plan section 9 and docs/termination.md.

Written from that page, the project's, on which the author chose among its proposed options: sections 1 to 10, readings R1 to R10, the Rounding rule and
four worked examples on 2026-11-26; R16 with the separate calculator's readings on 2026-11-25; section 11 (below in
immediate()), its four examples and readings R11 to R15 on 2026-11-26, with plan 9.3's start rule (R17) and plan
2.4's earnings rule (R18) chosen the same day; their drafting and the page's last items on 2026-11-27. Whether a case
then goes to the reviewer is decided in calc.assess_termination (plan 9.12 as amended 2026-12-02). For a member with a transfer
right the desk computes the deferred pension, the commuted value at the two ends of the spread band (SOP
3540.07-.08 at 0 and 1.5%) with SOP 3530.06, the payment conditions (Act s. 143; plan 9.8), the ITR s. 8517 limit and
the Act s. 66 refund test, and drafts the s. 113 statement. A member past the transfer cutoff is entitled to an
immediate pension: the desk computes its start options and drafts the r. 6 s. 58(5) statement (section 11).
"""
import calendar
import json
import os
from datetime import date, timedelta
from decimal import Decimal, ROUND_HALF_UP
from fractions import Fraction

import readings
import statutes

BAND_ENDS = ((Decimal("0"), Decimal("0")), (Decimal("0.015"), Decimal("0.015")))     # the author's choice from the project's options
SURVIVOR = 0.6            # plan 6.1
GUARANTEED = 60           # plan 6.2, months
REDUCTION = 0.0025        # plan 5.3 a complete month
LAST_AGE = 116            # the table's rate at 115 is 1


def plan_data():
    """The plan's own data (plan/plan-data.json, FICTIONAL): degree of solvency, annuity purchasing policy."""
    with open(os.environ.get("PLAN_DATA", "/plan/plan-data.json")) as f:
        return json.load(f)


def cents(x):
    """Half up to the cent (docs/termination.md, Rounding). An exact rational is rounded exactly."""
    if isinstance(x, Fraction):
        n = x * 100
        return (Decimal((n.numerator * 2 + n.denominator) // (2 * n.denominator)) / 100).quantize(Decimal("0.01"))
    return Decimal(repr(x)).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)


# ---------- dates ----------

def shift(d, n):
    """d moved n calendar months, the day kept (clipped to the month's length)."""
    y, m = divmod(d.year * 12 + d.month - 1 + n, 12)
    return date(y, m + 1, min(d.day, calendar.monthrange(y, m + 1)[1]))


def next_first(d):
    """The first day of a month on or after d."""
    return d if d.day == 1 else shift(date(d.year, d.month, 1), 1)


def whole_months(a, b):
    return statutes.months_between(a, b)


# ---------- plan sections 2, 5, 9 ----------

def normal_retirement_date(dob):
    return shift(date(dob.year + 65, dob.month, 1), 1)                       # plan 2.1


def transfer_cutoff(nrd):
    """The last termination date with a transfer right: NRD minus 10 years (Act s. 99; R3 as the author chose it)."""
    return date(nrd.year - 10, nrd.month, nrd.day)


def reduction_months(dob, service, start):
    """plan 5.2, 5.3 and 9.3: points count age only after termination; complete months to the earlier end."""
    age = whole_months(dob, start)
    if age >= 62 * 12 or age + service >= 85 * 12:
        return 0
    return whole_months(start, min(statutes.anniversary(dob, 62), shift(dob, 85 * 12 - service)))


def start_dates(dob, last_day, nrd):
    """Every first of a month from age 55, strictly after the last day of active membership (R11: a deferred
    pension cannot start on a day the member is still active), to the normal retirement date."""
    d = max(next_first(statutes.anniversary(dob, 55)), shift(date(last_day.year, last_day.month, 1), 1))
    out = []
    while d <= nrd:
        out.append(d)
        d = shift(d, 1)
    return out


# ---------- the value (spec section 5) ----------

def published_rates(valuation):
    """SOP 3540.02: the month before the valuation date's month. Not published: no value (no fallback)."""
    m = shift(date(valuation.year, valuation.month, 1), -1)
    key = f"{m.year}-{m.month:02d}"
    with open(os.path.join(os.environ.get("RULES", "/rules"), "rates-statcan.json")) as f:
        series = json.load(f)["series"]
    i7, il = series["v122542"]["values"].get(key), series["v122544"]["values"].get(key)
    if i7 is None or il is None:
        raise statutes.Unavailable(f"the bond yields of {key} are not yet published (SOP 3540.02)")
    return key, Decimal(str(i7)), Decimal(str(il))


class Valuation:
    """The value of the deferred pension started at a given date, for one member, at one pair of rates."""

    def __init__(self, tab, member, service, annual, valuation, r1, r2):
        self.tab, self.member, self.service, self.annual = tab, member, service, annual
        self.dob = date.fromisoformat(member["dob"])
        sp = member.get("spouse") or {}
        self.sp_dob = date.fromisoformat(sp["dob"]) if sp.get("dob") else None
        self.r1, self.r2 = 1 + float(r1), 1 + float(r2)
        v1 = next_first(valuation)
        self.frac = (v1 - valuation).days / calendar.monthrange(valuation.year, valuation.month)[1]
        self.v1 = v1

    def discount(self, t):
        return self.r1 ** (-min(t, 120) / 12) * self.r2 ** (-max(t - 120, 0) / 12)

    def at(self, start):
        """(value, form, reduction months): spec 5.3 to 5.6. Interest only before `start` (Act s. 86)."""
        lives = [date(self.dob.year + LAST_AGE, self.dob.month, 1)]
        if self.sp_dob:
            lives.append(date(self.sp_dob.year + LAST_AGE, self.sp_dob.month, 1))
        n = whole_months(start, max(lives)) + 1
        member_alive = statutes.survival(self.tab, self.dob, self.member["sex"], start, n)
        spouse_alive = statutes.survival(self.tab, self.sp_dob, "blend", start, n) if self.sp_dob else None
        t0 = self.frac + whole_months(self.v1, start)
        guaranteed = joint = 0.0
        for k, x in enumerate(member_alive):
            v = self.discount(t0 + k)
            guaranteed += v * (1.0 if k < GUARANTEED else x)
            if spouse_alive is not None:
                joint += v * (x + SURVIVOR * (1 - x) * spouse_alive[k])
        red = reduction_months(self.dob, self.service, start)
        monthly = self.annual * (1 - REDUCTION * red) / 12
        options = {"G060": monthly * guaranteed}
        if spouse_alive is not None:
            options["JS60"] = monthly * joint
        form = max(options, key=options.get)                                   # SOP 3520.10
        return options[form], form, red


def commuted_value(val, starts, nrd, unreduced):
    """SOP 3530.06 (that it applies is the project's reading, chosen by the author): 50% at the highest-value date, 50% at the earliest
    unreduced date, when some early date is worth more than the normal pension; else the normal pension."""
    values = {d: val.at(d) for d in starts}
    normal = values[nrd][0]
    best = max(starts, key=lambda d: values[d][0])
    applies = any(values[d][0] > normal for d in starts if d < nrd)
    cv = 0.5 * values[best][0] + 0.5 * values[unreduced][0] if applies else normal
    return cv, {"value_nrd": round(normal, 2), "best_date": best.isoformat(), "value_best": round(values[best][0], 2),
                "best_reduction_months": values[best][2], "value_unreduced": round(values[unreduced][0], 2),
                "form_valued": values[best][1], "sop_3530_06": applies}


def factor_8517(age):
    with open(os.path.join(os.environ.get("RULES", "/rules"), "itr-8517.json")) as f:
        t = json.load(f)

    def at(a):
        if a < 50:
            return t["under_50"]
        return t["96_or_over"] if a >= 96 else t["factors"][str(a)]
    whole = int(age)
    lo, hi = at(whole), at(whole + 1)
    return lo + (age - whole) * (hi - lo) if lo < hi else lo        # s. 8517(1)(b): interpolate where it rises


# ---------- the case ----------

def assess(member, last_day, received, accrued):
    """accrued: the plan's section 2 and 4 figures at the last day (calc.calculate). Returns (calc, reasons)."""
    dob = date.fromisoformat(member["dob"])
    nrd = normal_retirement_date(dob)
    cutoff = transfer_cutoff(nrd)
    exact = accrued["capped_fraction"]                                        # the rational pension (calc)
    annual = float(exact)
    k = {"kind": "termination", "termination_date": last_day.isoformat(), "valuation_date": last_day.isoformat(),
         "statement_due": (received + timedelta(days=60)).isoformat(),        # Act s. 113
         "fae_years": accrued["fae_years"], "fae": accrued["fae"], "avg_ympe": accrued["avg_ympe"],
         "service_months": accrued["service_months"], "service_years": accrued["service_years"],
         "accrual_lower": accrued["accrual_lower"], "accrual_upper": accrued["accrual_upper"],
         "normal_annual": accrued["normal_annual"], "ita_cap_annual": accrued["ita_cap_annual"],
         "ita_cap_binds": accrued["ita_cap_binds"],
         "deferred_annual": float(cents(exact)), "deferred_monthly": float(cents(exact / 12)),
         "normal_retirement_date": nrd.isoformat(), "transfer_cutoff": cutoff.isoformat(),
         "transfer_right": last_day <= cutoff, "form": "JS60" if member.get("spouse") else "G060",
         # the old system's type T entry: the last day in its date field, the deferred monthly pension as amount
         "entry_type": "T", "entry_date": last_day.isoformat(), "monthly": float(cents(exact / 12))}
    reasons = []
    starts = start_dates(dob, last_day, nrd)
    if not starts:
        reasons.append(f"the last day {last_day} is on or after the normal retirement date {nrd}: a postponed pension "
                       "(plan 7.1), for which the desk drafts no statement")
        return k, reasons
    unreduced = next(d for d in starts if reduction_months(dob, accrued["service_months"], d) == 0)
    # plan 9.3 as chosen 2026-11-26 (R17): a pension starts on the first of a month after the day the committee
    # receives the request, so the statement's start options are also strictly after the received day; the value
    # keeps the candidates above (valued at the termination date, R11: the project's drafting, kept as drafted 2026-11-27)
    offered = start_dates(dob, max(last_day, received), nrd)
    k.update({"earliest_unreduced": unreduced.isoformat(), "received": received.isoformat(),
              "fae_months": accrued.get("fae_months")})
    if not offered:
        reasons.append(f"the request was received on {received}, on or after the normal retirement date {nrd}: no start "
                       "date can be offered (plan 9.3, R17); a postponed pension (plan 7.1), for which the desk drafts "
                       "no statement")
        return k, reasons
    k["earliest_start"] = offered[0].isoformat()
    # the statements print the earliest unreduced start offered: U can fall before E when the request is late
    k["unreduced_offered"] = max(unreduced, offered[0]).isoformat()
    reasons += record_reasons(k, member)
    if age_at_least(dob, last_day, 55) and reduction_months(dob, accrued["service_months"], last_day) == 0:
        reasons.append("SOP 3530.06, last sentence: the member is already entitled to an unreduced pension at the "
                       "valuation date, which it takes as the retirement date; the desk values from the first start "
                       f"date {starts[0]} instead (Reading R13): the reviewer confirms the value")
    if not k["transfer_right"]:
        return immediate(k, reasons, member, dob, accrued["service_months"], exact, offered, starts, nrd, unreduced,
                         last_day)
    if age_at_least(dob, last_day, 55):
        reasons.append(f"the member was 55 or over on the last day and is before the transfer cutoff {cutoff} (Reading "
                       "R3): also entitled to an immediate pension, whose r. 6 s. 58(5)(a) and (b) lines (the date it "
                       "may start and its amount) the transfer statement does not carry; the reviewer adds them")
    value = band_value(k, reasons, member, accrued["service_months"], annual, last_day, starts, nrd, unreduced)
    if value is None:
        return k, reasons
    low, high = value
    plan = plan_data()
    dos = min(Decimal(1), Decimal(str(plan["degree_of_solvency"]["value"])))
    age = statutes.years_frac(dob, last_day)
    limit = cents(annual * factor_8517(age))
    if not refund_test(k, reasons, low, high, last_day):
        k.pop("low"), k.pop("high")                    # no s. 66 line: no transfer statement drafted (as before)
        return k, reasons
    first =[(v * dos).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP) for v in (low, high)]
    k.update({"degree_of_solvency": plan["degree_of_solvency"]["value"],
              "degree_as_at": plan["degree_of_solvency"]["as_at"],
              "first_payment": [float(x) for x in first],
              "balance": [float(low - first[0]), float(high - first[1])],
              "age_8517": round(age, 4), "factor_8517": round(factor_8517(age), 4), "limit_8517": float(limit),
              "cash_above_limit": [float(max(Decimal(0), low - limit)), float(max(Decimal(0), high - limit))],
              "annuity_purchasing_policy": bool(plan.get("annuity_purchasing_policy"))})
    # Section 8 as the author chose it on 2026-12-02 ("s. 8517 inside range may go out"): the limit inside the range is no
    # reason; the statement prints the cash part at both ends and that the limit is recomputed at the transfer.
    if readings.S8517_INSIDE_RANGE_IS_REASON and low < limit < high:
        reasons.append("the ITR s. 8517 limit lies inside the value range: the cash part depends on the spreads applied")
    return k, reasons


def band_value(k, reasons, member, service, annual, last_day, starts, nrd, unreduced):
    """Sections 5 and 6: the value at the two ends of the spread band, at the termination date, on R11's candidates,
    with SOP 3530.06. Writes rates_month, ends, low and high into k and returns (low, high) rounded to the cent, or
    None with the reason when there is no range."""
    try:
        tab = statutes.table()
        month, i7, il = published_rates(last_day)
    except statutes.Unavailable as e:
        reasons.append(f"the value cannot be computed: {e}")
        return None
    ends = []
    for s1, s2 in BAND_ENDS:
        r1, r2 = statutes.interest(i7, il, s1, s2)
        cv, detail = commuted_value(Valuation(tab, member, service, annual, last_day, r1, r2), starts, nrd, unreduced)
        ends.append({"s1": float(s1), "s2": float(s2), "rate_10y": float(r1), "rate_after": float(r2),
                     "cv": float(cents(cv)), "cv_exact": cv, **detail})
    high, low = cents(ends[0]["cv_exact"]), cents(ends[1]["cv_exact"])     # Rounding: the value first
    if ends[0]["sop_3530_06"] != ends[1]["sop_3530_06"]:
        k["ends"] = ends
        reasons.append("SOP 3530.06 applies at one end of the band and not at the other: the two ends do not bound the "
                       "value (section 6), so no range and no statement are drafted")
        return None
    if low > high:
        k["ends"] = ends
        reasons.append("the value at the high end of the band exceeds the value at zero spreads: no range and no "
                       "statement are drafted")
        return None
    k.update({"rates_month": month, "ends": ends, "low": float(low), "high": float(high)})
    return low, high


def refund_right(low, high, threshold):
    """Act s. 66, first paragraph, tested at both ends (section 9): a value under 20% of the MPE. Strictly under: a
    value at exactly the threshold gives no right."""
    return "yes" if high < threshold else "no" if low >= threshold else "to be determined"


def refund_test(k, reasons, low, high, last_day):
    """Section 9 (and, past the cutoff, R14 as the author chose it on 2026-12-02 from the project's proposed options): writes the threshold and the answer
    into k with its reasons; False when the test cannot run."""
    with open(os.environ.get("FIGURES", "/rules/figures.json")) as f:
        ympe = json.load(f)["ympe"].get(str(last_day.year))
    if ympe is None:
        reasons.append(f"no YMPE for {last_day.year}: the Act s. 66 refund test cannot run")
        return False
    threshold = cents(0.2 * ympe)                                             # Act s. 66; R8
    refund = refund_right(low, high, threshold)
    k.update({"refund_threshold": float(threshold), "refund": refund})
    if refund == "yes":
        reasons.append("the value is under 20% of the Maximum Pensionable Earnings: the member may ask for a refund "
                       "(Act s. 66); the committee first asks for instructions")
    elif refund == "to be determined":
        reasons.append("the Act s. 66 refund threshold lies inside the value range")
    return True


def age_at_least(dob, d, years):
    return d >= statutes.anniversary(dob, years)


def immediate(k, reasons, member, dob, service, annual, offered, starts, nrd, unreduced, last_day):
    """A member past the transfer cutoff (docs/termination.md section 11): the immediate early pension and its
    options, for the r. 6 s. 58(5) statement. That the value cannot be transferred (Act s. 99) is a line of the
    statement, not a reason (R83's count, 2026-12-02). R14 as the author chose it on 2026-12-02 from the project's proposed options ("s. 66: compute value,
    run test"): the value is computed on the basis of sections 5 and 6 (R88) and the s. 66 test run on it (section 9);
    the statement prints the test's answer, not the value (R15, R89)."""
    options = []
    for d in offered:
        red = reduction_months(dob, service, d)
        amount = annual * (1 - Fraction(red, 400))                           # plan 5.3: 0.25% a month, exactly
        options.append({"commencement": d.isoformat(), "reduction_months": red, "annual": float(cents(amount)),
                        "monthly": float(cents(amount / 12))})
    first = options[0]
    plan = plan_data()
    k.update({"immediate": True, "options": options, "earliest_reduction_months": first["reduction_months"],
              "earliest_annual": first["annual"], "earliest_monthly": first["monthly"],
              "refund": "not computed",
              "annuity_purchasing_policy": bool(plan.get("annuity_purchasing_policy"))})
    if not readings.PAST_CUTOFF_REFUND_TEST:
        reasons.append("the Act s. 66 refund test is not computed for a member past the cutoff (no value is computed): "
                       "the reviewer checks it (Reading R14 as read before 2026-12-02)")
        return k, reasons
    value = band_value(k, reasons, member, service, float(annual), last_day, starts, nrd, unreduced)
    if value is not None:
        refund_test(k, reasons, value[0], value[1], last_day)
    if not readings.PAST_CUTOFF_STRAIGHT_THROUGH_R88:
        reasons.append("past the transfer cutoff: the s. 66 answer rests on the value's basis (Reading R88) and the "
                       "58(2) line on Reading R89, not adopted: the reviewer confirms both "
                       "(PAST_CUTOFF_STRAIGHT_THROUGH_R88 off)")
    return k, reasons


# ---------- the old system's register (F11): r. 6 s. 58(5)(b) and (g) ----------

# The register's codes (FICTIONAL old system), each with the paragraph of r. 6 s. 58(5) it bears on and its words.
RECORD_KINDS = {
    "PA": ("b", "an early benefit", "une prestation anticipée"),
    "SA": ("b", "a seizure of benefits", "une saisie de droits"),
    "CE": ("b", "a transfer of benefits", "une cession de droits"),
    "PT": ("b", "a partition of benefits", "un partage de droits"),
    "TR": ("g", "a transfer of benefits or assets to the plan", "un transfert de droits ou d'actifs au régime"),
    "RS": ("g", "a purchase of past service", "un rachat de service passé"),
}


def record_reasons(k, member):
    """The author's choice of 2026-12-02 from the project's proposed options ("Add records to old system"): the register the robot read from screen F11 is
    kept on the calculation. "None" read in full confirms that no early benefit, seizure, transfer or partition of
    benefits (58(5)(b)) and no transfer in or purchase of past service (58(5)(g)) applies; any record sends the case
    to the reviewer. A register not read, or read only in part (`records` absent or null), is not "none". Past the
    cutoff the 58(5) statement prints it; with a transfer right the same holds (R87, the project's reading)."""
    recs = member.get("records")
    k["records"] = None if recs is None else list(recs)
    if not (readings.RECORDS_ON_EVERY_TERMINATION or not k["transfer_right"]):
        return []
    if recs is None:
        why = (member.get("records_note") or "not read").strip()
        return [f"r. 6 s. 58(5)(b), (g): the old system's register of early benefits, seizures, transfers, partitions, "
                f"transfers in and purchases of service (F11) was not read in full ({why}): the reviewer confirms "
                "none applies"]
    out = []
    for r in recs:
        para, en, _ = RECORD_KINDS.get(r.get("code"), ("b, g", f"a record of unknown code {r.get('code')!r}", ""))
        out.append(f"r. 6 s. 58(5)({para}): the old system records {en} on {r.get('date')}"
                   + (f" ({r['amount']:,.2f})" if isinstance(r.get("amount"), (int, float)) else "")
                   + ": the reviewer sets its effect on the statement")
    return out
