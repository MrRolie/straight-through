"""Independent calculator for the termination of active membership in the FICTIONAL plan, from
docs/termination.md (the specification), plan/plan-text.md section 9, plan/plan-data.json, rules/figures.json,
rules/itr-8517.json, rules/rates-statcan.json, the CIA Standards of Practice 3500 and the CIA's CPM2014 workbook.

Nothing here is actuarial or legal advice. Readings taken where the sources leave a choice are listed in
verify/README.md (T1 onward). Python standard library only.
"""

from __future__ import annotations

import calendar
import json
import re
from datetime import date, timedelta
from decimal import Decimal, localcontext
from fractions import Fraction
from pathlib import Path

import legal
from oracle import add_months, cents, complete_months, exact, fae_months, fmt, round_cents, weighted

ROOT = Path(__file__).resolve().parent.parent
FIGURES_PATH = ROOT / "rules" / "figures.json"
ITR8517_PATH = ROOT / "rules" / "itr-8517.json"
PLAN_DATA_PATH = ROOT / "plan" / "plan-data.json"

ACCRUAL_BELOW = Fraction(13, 1000)  # plan 4.1
ACCRUAL_ABOVE = Fraction(20, 1000)
REDUCTION_PER_MONTH = Fraction(1, 400)  # plan 5.3 via 9.3: 0.25%
UNREDUCED_AGE_MONTHS = 62 * 12  # plan 5.2
UNREDUCED_POINTS_MONTHS = 85 * 12
EARLIEST_AGE_YEARS = 55  # plan 9.3
NORMAL_AGE_YEARS = 65  # plan 2.1
TRANSFER_CUTOFF_MONTHS = 120  # s. 99 as read in R3: NRD minus 10 years
REFUND_SHARE = Fraction(1, 5)  # Act s. 66: 20%
SURVIVOR_SHARE = 0.6
GUARANTEE_MONTHS = 60
FIRST_PERIOD_MONTHS = 120
END_HIGH = (Decimal("0"), Decimal("0"))  # spreads giving the highest value
END_LOW = (Decimal("0.015"), Decimal("0.015"))
INNER = [(Decimal("0"), Decimal("0.015")), (Decimal("0.015"), Decimal("0"))]
PRECISION = 40


class NotComputable(Exception):
    """A figure, month or record field the calculation needs is missing; the case goes to review."""


def _load(path: Path) -> dict:
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def _d(x) -> Fraction:
    return exact(x)


def _s(x) -> str:
    return fmt(x)


def _cents(x) -> str:
    """Half up to the cent once, from the exact value (a float value from its decimal text)."""
    return cents(x)


# ------------------------------------------------------------------------------------------ dates

def first_of_month_on_or_after(d: date) -> date:
    return d if d.day == 1 else add_months(date(d.year, d.month, 1), 1)


def months_from_valuation(v: date, pay: date) -> float:
    """Spec 5.2: T = f + m. V' is the first of a month on or after V; f = (V' - V) days / days in V's month;
    m = whole months from V' to the payment date (a first of the month)."""
    v1 = first_of_month_on_or_after(v)
    f = (v1 - v).days / calendar.monthrange(v.year, v.month)[1]
    m = (pay.year - v1.year) * 12 + (pay.month - v1.month)
    return f + m


def discount(t: float, r1: float, r2: float) -> float:
    """Spec 5.2: (1 + r1)^-(min(T, 120)/12) x (1 + r2)^-(max(T - 120, 0)/12)."""
    return (1 + r1) ** -(min(t, FIRST_PERIOD_MONTHS) / 12) * (1 + r2) ** -(max(t - FIRST_PERIOD_MONTHS, 0) / 12)


# ------------------------------------------------------------------------------------------ rates

def rates_month_strict(v: date, rates: dict) -> str:
    """Spec 5.1: the month before the valuation date's month; no fallback when it is not published."""
    m = add_months(date(v.year, v.month, 1), -1).strftime("%Y-%m")
    if m not in rates["i7"] or m not in rates["iL"]:
        raise NotComputable(f"bond yields for {m} are not published in the rates held")
    return m


# ------------------------------------------------------------------------------------------ s. 8517

def s8517_factor(age, table: dict) -> Fraction:
    """s. 8517(1) table: factor for the age attained; where it is less than the next age's, interpolated by the
    age with its fraction. "Under 50" is the factor for ages below 50 (so 49 to 50 interpolates up to 50's)."""
    age = exact(age)

    def f(n: int) -> Fraction:
        if n < 50:
            return _d(table["under_50"])
        if n >= 96:
            return _d(table["96_or_over"])
        return _d(table["factors"][str(n)])
    n = int(age)
    lo, hi = f(n), f(n + 1)
    if lo < hi:
        return lo + (age - n) * (hi - lo)
    return lo


# ------------------------------------------------------------------------------------------ rules

def sop_3530_06(values: list, u_idx: int) -> tuple:
    """values by commencement date, the last at NRD. If an earlier date's value exceeds N = value at NRD:
    0.5 x max + 0.5 x value at U; otherwise N. Returns (value, fires, index of the max)."""
    n_val = values[-1]
    i_max = max(range(len(values)), key=lambda i: (values[i], -i))  # earliest date on a tie
    fires = any(x > n_val for x in values[:-1])
    return (0.5 * values[i_max] + 0.5 * values[u_idx] if fires else n_val), fires, i_max


TBD = "to be determined with the published spreads"


def s66_right(high: Decimal, low: Decimal, threshold: Decimal) -> str:
    """Act s. 66: refund right if the value is under the threshold; tested at both ends."""
    if high < threshold:
        return "yes"
    if low >= threshold:
        return "no"
    return TBD


def s143_split(value, degree) -> tuple:
    """Act s. 143: first payment = value x min(1, degree), rounded to cents; balance = value - first payment."""
    value = exact(value)
    first = round_cents(value * min(Fraction(1), exact(degree)))
    return first, value - first


# ------------------------------------------------------------------------------------------ options

def options(dob: date, s_months: int, after: date, nrd: date) -> list:
    """Spec 3: every first-of-month commencement date from the first on or after the 55th birthday (and after
    the termination date) to the normal retirement date, with its reduction."""
    b55 = add_months(dob, 12 * EARLIEST_AGE_YEARS)
    b62 = add_months(dob, UNREDUCED_AGE_MONTHS)
    d85 = add_months(dob, UNREDUCED_POINTS_MONTHS - s_months)  # 85 points with service frozen
    c = max(first_of_month_on_or_after(b55), first_of_month_on_or_after(after + timedelta(days=1)))
    out = []
    while c <= nrd:
        age_m = complete_months(dob, c)
        if age_m >= UNREDUCED_AGE_MONTHS or age_m + s_months >= UNREDUCED_POINTS_MONTHS:
            red_m = 0
        else:
            red_m = complete_months(c, min(b62, d85))
        out.append({"commencement": c, "age_months": age_m, "points_months": age_m + s_months,
                    "reduction_months": red_m, "reduction": exact(REDUCTION_PER_MONTH) * red_m})
        c = add_months(c, 1)
    return out


# ------------------------------------------------------------------------------------------ value

def ratio_survival(arr: list, c: int, k: int) -> float:
    return arr[c + k] / arr[c] if arr[c] > 0 else 0.0


def value_at(monthly: float, c_idx: int, c_date: date, v: date, pm: list, ps: list | None, n_after: int,
             r1: float, r2: float) -> dict:
    """Spec 5.3 to 5.6: payments from C on, discounted for interest only to the valuation date, the lives alive
    at C; survival from C month by month. Returns the guaranteed-form and (with a spouse) joint values."""
    t0 = months_from_valuation(v, c_date)
    g = 0.0
    j = 0.0
    for k in range(n_after):
        disc = discount(t0 + k, r1, r2)
        x = ratio_survival(pm, c_idx, k)
        g += disc * (1.0 if k < GUARANTEE_MONTHS else x)
        if ps is not None:
            y = ratio_survival(ps, c_idx, k)
            j += disc * (x + SURVIVOR_SHARE * (1 - x) * y)
    out = {"G060": monthly * g}
    if ps is not None:
        out["JS60"] = monthly * j
    return out


REQUEST_KEYS = ("termination_date", "received", "record_last_day", "channel")
CHANNELS = ("email", "form")
STATEMENT_DAYS = 60  # Act s. 113
_ISO = re.compile(r"\d{4}-\d{2}-\d{2}")


def strict_date(value, what: str) -> date:
    """A YYYY-MM-DD string that is a real date; anything else raises."""
    if not isinstance(value, str) or not _ISO.fullmatch(value):
        raise ValueError(f"{what}: malformed date {value!r}")
    return date.fromisoformat(value)


def parse_request(request: dict, termination_date: str) -> dict:
    """The request contract: termination_date (stated last day, R10), received (the day the committee learned of
    the termination), record_last_day (the record's last day of employment, or null), channel (email or form).
    A missing key, a malformed date, an unknown channel or a stated date differing from the argument raises."""
    if not isinstance(request, dict):
        raise ValueError("request must be an object")
    missing = [k for k in REQUEST_KEYS if k not in request]
    if missing:
        raise ValueError(f"request lacks {missing}")
    stated = strict_date(request["termination_date"], "request.termination_date")
    if stated != strict_date(termination_date, "termination_date"):
        raise ValueError("termination_date differs from request.termination_date")
    record = request["record_last_day"]
    record = None if record is None else strict_date(record, "request.record_last_day")
    if request["channel"] not in CHANNELS:
        raise ValueError(f"request.channel {request['channel']!r} is not one of {CHANNELS}")
    return {"stated": stated, "received": strict_date(request["received"], "request.received"),
            "record_last_day": record, "channel": request["channel"]}


def expected_termination(member: dict, termination_date: str, request: dict,
                         cpm_path: str | None = None) -> dict:
    """Termination of active membership: every intermediate of docs/termination.md. JSON-safe result; money as
    strings (exact decimals for the pension, cents for values). See verify/README.md for keys and readings."""
    with localcontext() as ctx:
        ctx.prec = PRECISION
        return _termination(member, termination_date, request, cpm_path)


def _termination(member: dict, termination_date: str, request: dict, cpm_path: str | None) -> dict:
    dob = date.fromisoformat(member["dob"])
    joined = date.fromisoformat(member["joined"])
    req = parse_request(request, termination_date)
    t = req["stated"]  # R10: the last day of active membership
    figures = _load(FIGURES_PATH)
    # Plan 9.12 as amended 2026-12-02 refers no case by itself: every reason below is one this calculator finds.
    reasons = []
    if req["record_last_day"] is None:
        reasons.append("R10: the record holds no last day of employment; confirm the termination date with the "
                       "employer (r. 6 s. 58(1))")
    elif req["record_last_day"] != t:
        reasons.append(f"R10: the stated termination date differs from the record's last day "
                       f"({req['record_last_day'].isoformat()}); confirm with the employer (r. 6 s. 58(1))")
    out: dict = {"termination_date": t.isoformat(), "valuation_date": t.isoformat(),
                 "received": req["received"].isoformat(), "channel": req["channel"],
                 "record_last_day": req["record_last_day"].isoformat() if req["record_last_day"] else None,
                 "statement_due": (req["received"] + timedelta(days=STATEMENT_DAYS)).isoformat(),
                 "review_reasons": reasons}

    b65 = add_months(dob, 12 * NORMAL_AGE_YEARS)
    nrd = add_months(date(b65.year, b65.month, 1), 1)
    cutoff = add_months(nrd, -TRANSFER_CUTOFF_MONTHS)
    out.update({"normal_retirement_date": nrd.isoformat(), "transfer_cutoff": cutoff.isoformat()})
    if t < joined:
        raise ValueError("termination date before the date of joining")
    in_scope = t <= cutoff
    out["in_scope"] = in_scope
    out["transfer_right"] = in_scope
    # Past the cutoff (T15 as revised 2026-12-02): no transfer right, an immediate early pension (r. 6 s. 58(5)); the
    # value is computed all the same, for the Act s. 66 test (the author's choice of 2026-12-02 from the project's proposed options, "s. 66: compute
    # value, run test"; T16). That the value cannot be transferred is the statement's to say, not a reason here.

    # Deferred pension (spec 2).
    s_months = complete_months(joined, t)
    years = [t.year - 3, t.year - 2, t.year - 1]
    ympe = figures["ympe"]
    for y in years:
        if str(y) not in ympe:
            raise NotComputable(f"no YMPE for {y} in rules/figures.json")
    if str(t.year) not in figures["db_limit"]:
        raise NotComputable(f"no defined benefit limit for {t.year} in rules/figures.json")
    earnings = {int(k): _d(v) for k, v in (member.get("earnings") or {}).items()}
    months = fae_months(joined, years)  # R18: weights m_y / sum(m)
    out.update({"service_months": s_months, "fae_years": years, "fae_months": {str(y): m for y, m in months.items()}})
    if sum(months.values()) == 0:
        reasons.append("plan 2.4 (R18): no month of membership in the FAE years, so no FAE; no amount")
        return out
    if any(months[y] and y not in earnings for y in years):
        reasons.append("plan 2.4: an FAE year has no earnings record; not computed")
        return out
    fae = weighted(earnings, months)
    avg_ympe = weighted({y: ympe[str(y)] for y in years}, months)
    # Exact arithmetic (fractions); money is rounded half up to the cent once, where shown in cents.
    sy = Fraction(s_months, 12)
    uncapped = sy * (exact(ACCRUAL_BELOW) * min(fae, avg_ympe)
                     + exact(ACCRUAL_ABOVE) * max(fae - avg_ympe, Fraction(0)))
    limit = sy * _d(figures["db_limit"][str(t.year)])
    p = min(uncapped, limit)
    out.update({"fae": _s(fae), "fae_cents": _cents(fae), "average_ympe": _s(avg_ympe), "deferred_annual_uncapped": _s(uncapped),
                "s8504_limit": _s(limit), "s8504_binds": uncapped > limit, "deferred_annual": _s(p),
                "deferred_annual_cents": _cents(p), "deferred_monthly_cents": _cents(p / 12)})
    if uncapped > limit:
        reasons.append("plan 4.2 / ITR s. 8504: the defined benefit limit binds")

    # Commencement dates (spec 3). The value's candidates follow R11 (strictly after the termination date);
    # the statement's start options follow R17 (strictly after both the termination date and the day the
    # request was received); E is the earliest option.
    opts = options(dob, s_months, t, nrd)
    stmt = options(dob, s_months, max(t, req["received"]), nrd)
    u = next((o for o in opts if o["reduction_months"] == 0), None)
    out["options"] = [{"commencement": o["commencement"].isoformat(), "age_months": o["age_months"],
                       "points_months": o["points_months"], "reduction_months": o["reduction_months"],
                       "reduction": _s(o["reduction"]), "annual": _s(p * (1 - o["reduction"])),
                       "annual_cents": _cents(p * (1 - o["reduction"])),
                       "monthly_cents": _cents(p * (1 - o["reduction"]) / 12)} for o in stmt]
    out["earliest_start"] = stmt[0]["commencement"].isoformat() if stmt else None
    out["earliest_unreduced"] = u["commencement"].isoformat() if u else None
    # The earliest unreduced start a statement offers: the later of U and E (R17 as drafted, kept as drafted 2026-11-27).
    out["unreduced_offered"] = max(u["commencement"], stmt[0]["commencement"]).isoformat() if u and stmt else None
    if not stmt:
        reasons.append("no start date after both the termination date and the day the request was received, up "
                       "to the normal retirement date: postponed retirement is not built (plan 7.1; R17)")
        if not in_scope:
            out.update({"value": None, "s8517": None, "s143": None, "s66": {"threshold": None, "right": "not computed"}})
            return out
    if not in_scope:
        out.update({"s8517": None, "s143": None})
    spouse = member.get("spouse")
    out["forms_valued"] = ["G060", "JS60"] if spouse is not None else ["G060"]

    # Value (spec 5, 6).
    try:
        sex = member["sex"] if "sex" in member else None
        if sex is None:
            raise NotComputable("member sex not on record")
        tables = legal.parse_sex(sex)
        spouse_dob = None
        if spouse is not None:
            if not spouse.get("dob"):
                raise NotComputable("spouse date of birth not on record")
            spouse_dob = date.fromisoformat(spouse["dob"])
        rates = legal.load_rates()
        month = rates_month_strict(t, rates)
        mort = legal.mortality(cpm_path)
    except (NotComputable, legal.CheckRefused) as e:
        reasons.append(f"value not computable: {e}")
        out["value"] = None
        return out

    i7 = legal.annualize(rates["i7"][month])
    il = legal.annualize(rates["iL"][month])
    c0 = opts[0]["commencement"]
    lives = [dob] + ([spouse_dob] if spouse_dob else [])
    n_after = 117 * 12 - min(complete_months(x, c0) for x in lives) + GUARANTEE_MONTHS
    n_total = len(opts) + n_after
    pm = legal.survival(mort, tables[0], dob, c0, n_total)
    ps = legal.survival(mort, "blended", spouse_dob, c0, n_total) if spouse_dob else None

    corners = []
    for s1, s2 in [END_HIGH, END_LOW] + INNER:
        r1, r2 = legal.corner_rates(i7, il, s1, s2)
        vals = []
        for idx, o in enumerate(opts):
            monthly = float(p * (1 - o["reduction"])) / 12
            forms = value_at(monthly, idx, o["commencement"], t, pm, ps, n_after, float(r1), float(r2))
            best = max(forms, key=lambda k: (forms[k], k == "JS60"))
            vals.append((forms[best], best, forms))
        n_val = vals[-1][0]  # C = NRD is the last option
        u_idx = opts.index(u)
        cv, fires, i_max = sop_3530_06([x[0] for x in vals], u_idx)
        corners.append({
            "s1": _s(s1), "s2": _s(s2), "r1": _s(r1), "r2": _s(r2),
            "value_at_nrd": _cents(n_val), "value_at_nrd_form": vals[-1][1],
            "max_value": _cents(vals[i_max][0]), "max_at": opts[i_max]["commencement"].isoformat(),
            "max_form": vals[i_max][1],
            "value_at_earliest_unreduced": _cents(vals[u_idx][0]), "earliest_unreduced_form": vals[u_idx][1],
            "sop_3530_06_applies": fires,
            "commuted_value": _cents(cv), "_cv": cv,
        })
    high, low = corners[0]["_cv"], corners[1]["_cv"]
    inner_ok = all(low <= c["_cv"] <= high for c in corners[2:])
    if not inner_ok:
        reasons.append("spec 6: an inner spread corner falls outside the two ends")
    for c in corners:
        del c["_cv"]
    out.update({"rates_month": month, "i7_annual": _s(i7), "iL_annual": _s(il), "member_table": tables[0],
                "spouse_table": "blended 50% male 50% female" if spouse_dob else None,
                "corners": corners,
                "value": {"high": _cents(high), "low": _cents(low), "inner_corners_inside": inner_ok}})

    hv, lv = round_cents(high), round_cents(low)
    # s. 66 (spec 9; past the cutoff too, T16).
    threshold = REFUND_SHARE * _d(ympe[str(t.year)])
    refund = s66_right(hv, lv, threshold)
    if refund == TBD:
        reasons.append("Act s. 66: the refund right depends on the spreads")
    out["s66"] = {"threshold": _cents(threshold), "right": refund}
    if not in_scope:            # no transfer: no s. 8517 limit, no s. 143 split, no transfer disclosure
        return out

    # s. 8517 (spec 8): A = P, B by the age at the valuation date.
    age = legal.age_exact(dob, t)
    factor = s8517_factor(age, _load(ITR8517_PATH))
    presc = p * factor
    out["s8517"] = {"age": _s(age), "factor": _s(factor), "a": _s(p), "limit": _cents(presc),
                    "cash_excess_high": _cents(max(hv - round_cents(presc), Fraction(0))),
                    "cash_excess_low": _cents(max(lv - round_cents(presc), Fraction(0)))}

    # s. 143 (spec 7).
    degree = _d(_load(PLAN_DATA_PATH)["degree_of_solvency"]["value"])
    fh, bh = s143_split(hv, degree)
    fl, bl = s143_split(lv, degree)
    out["s143"] = {"degree": _s(degree), "first_payment_high": _cents(fh), "balance_high": _cents(bh),
                   "first_payment_low": _cents(fl), "balance_low": _cents(bl)}
    # A disclosure every value carries (the statement says it), not a reason to refer the case.
    out["disclosures"] = ["SOP 3550.02: the value is a range, not determined with the published spreads"]
    return out
