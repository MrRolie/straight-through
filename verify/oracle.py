"""Independent reference calculator ("oracle") for the retirement pension of a FICTIONAL plan.

The plan is invented for a software demonstration (see plan/plan-text.md). Nothing here is actuarial or
legal advice. This module is written from the plan text and the published figures listed below only; it
shares no code with the automation it is used to measure. Readings of ambiguous provisions are listed in
verify/README.md.

Python standard library only.
"""

from __future__ import annotations

import calendar
import json
import sys
from datetime import date, timedelta
from decimal import Decimal, localcontext
from fractions import Fraction

# Published figures (Canada Revenue Agency, read from canada.ca on 2026-11-25), as supplied to this oracle.
# Year's Maximum Pensionable Earnings.
YMPE = {
    2023: Decimal("66600"),         # supplied 2026-12-01 for 2026 retirements (the year-end recompute's spread)
    2024: Decimal("68500"),
    2025: Decimal("71300"),
    2026: Decimal("74600"),
    2027: Decimal("76700"),
}
# Defined benefit limit (Income Tax Act / Regulations), per year of pensionable service.
DB_LIMIT = {
    2024: Decimal("3610.00"),
    2025: Decimal("3756.67"),
    2026: Decimal("3932.22"),
    2027: Decimal("4043.33"),
}

# Plan provisions (plan/plan-text.md, fictional).
ACCRUAL_BELOW = Decimal("0.013")  # 4.1: 1.3% of FAE up to the Average YMPE
ACCRUAL_ABOVE = Decimal("0.020")  # 4.1: 2.0% of FAE above the Average YMPE
REDUCTION_PER_MONTH = Decimal("0.0025")  # 5.3: 0.25% per complete month
EARLIEST_AGE_MONTHS = 55 * 12  # 5.1
UNREDUCED_AGE_YEARS = 62  # 5.2
UNREDUCED_POINTS_MONTHS = 85 * 12  # 5.2, points counted in months (2.6)
NORMAL_AGE_YEARS = 65  # 2.1
FAE_YEARS = 3  # 2.4, 2.5

PRECISION = 40  # significant digits for unrounded intermediates


class UnsupportedYear(ValueError):
    """A figure the calculation needs (YMPE or defined benefit limit) is not in the supplied table.

    This is a refusal, not a case outcome: the oracle never fills a figure it was not given."""


# ---------------------------------------------------------------------------------------------- dates

def add_months(d: date, n: int) -> date:
    """d moved n calendar months; a day that does not exist in the target month becomes that month's
    last day (month-end reading, see README)."""
    total = d.year * 12 + (d.month - 1) + n
    y, m0 = divmod(total, 12)
    m = m0 + 1
    return date(y, m, min(d.day, calendar.monthrange(y, m)[1]))


def complete_months(start: date, end: date) -> int:
    """Number of complete months from start to end (0 if end < start)."""
    if end < start:
        return 0
    m = (end.year - start.year) * 12 + (end.month - start.month)
    if add_months(start, m) > end:
        m -= 1
    return m


def birthday(dob: date, years: int) -> date:
    return add_months(dob, 12 * years)


def points_months_at(dob: date, joined: date, d: date) -> int:
    """2.6: age plus credited service, both in complete months, at date d."""
    return complete_months(dob, d) + complete_months(joined, d)


def date_reaching_points(dob: date, joined: date, start: date, target: int) -> date:
    """First calendar day on or after start on which points (age + service, complete months, service
    assumed to continue) reach target. Day-by-day search: points only change on anniversary days."""
    d = start
    limit = start + timedelta(days=366 * 60)
    while points_months_at(dob, joined, d) < target:
        d += timedelta(days=1)
        if d > limit:  # cannot happen for real inputs; refuse rather than loop
            raise ValueError("85-point date not found within 60 years")
    return d


# ---------------------------------------------------------------------------------------------- helpers

def exact(x) -> Fraction:
    """An input amount as an exact fraction: a number's decimal text (so 154370.72 is 15437072/100)."""
    if isinstance(x, Fraction):
        return x
    if isinstance(x, (int, Decimal)):
        return Fraction(x)
    return Fraction(str(x))


def fmt(x) -> str:
    """Plain decimal text of an exact amount: every digit when the decimal terminates, else 40 significant
    digits. Trailing zeros dropped."""
    if isinstance(x, Decimal):
        return format(x.normalize(), "f")
    x = exact(x)
    d = x.denominator
    for p in (2, 5):
        while d % p == 0:
            d //= p
    with localcontext() as ctx:
        ctx.prec = 200 if d == 1 else PRECISION
        v = Decimal(x.numerator) / Decimal(x.denominator)
    return format(v.normalize(), "f")


def _cent_count(x) -> int:
    """Whole cents of the exact value, rounded half up (away from zero), once."""
    q = exact(x) * 100
    n = (abs(q.numerator) * 2 + q.denominator) // (2 * q.denominator)
    return n if q >= 0 else -n


def round_cents(x) -> Fraction:
    return Fraction(_cent_count(x), 100)


def cents(x) -> str:
    """Two-decimal text of the exact value rounded half up to the cent."""
    n = _cent_count(x)
    return f"{'-' if n < 0 else ''}{abs(n) // 100}.{abs(n) % 100:02d}"


def fae_months(joined: date, years: list) -> dict:
    """R18: the author chose "salary paid while a member, averaged over the membership time in the three years"
    (2026-11-26). The project's drafting, kept as drafted by the author's choice of 2026-11-27: the months of each FAE year on or
    after the date of joining; a month counts when its first day is on or after that date (README reading 28)."""
    return {y: sum(1 for mo in range(1, 13) if date(y, mo, 1) >= joined) for y in years}


def weighted(values: dict, weights: dict) -> Fraction:
    """Average of values[y] with weight weights[y] / sum(weights) (R18); years of weight 0 are not read."""
    total = sum(weights.values())
    return sum(Fraction(weights[y]) * exact(values[y]) for y in weights if weights[y]) / total


def _s(x):
    """JSON-safe form of a value: exact amount -> plain decimal text, date -> ISO string."""
    if x is None or isinstance(x, bool):
        return x
    if isinstance(x, (Decimal, Fraction)):
        return fmt(x)
    if isinstance(x, date):
        return x.isoformat()
    return x


# ---------------------------------------------------------------------------------------------- main

def expected(member: dict, retirement_date: str, cpm_path: str | None = None) -> dict:
    """Expected retirement pension for a member of the fictional plan.

    member: {"dob": "YYYY-MM-DD", "joined": "YYYY-MM-DD", "earnings": {"YYYY": amount}, "spouse": obj|None}
    retirement_date: "YYYY-MM-DD", the requested first payment date.

    Returns a JSON-safe dict (keys and types in verify/README.md). Money fields are None whenever the
    plan gives the desk no amount to pay (ineligible, postponed, or an earnings year missing).
    Raises UnsupportedYear when a needed published figure is not in the supplied table.
    s8503 and s72 (legal.py) are filled whenever an amount is; s72 needs the CPM2014 workbook (cpm_path, the
    CPM2014_XLSX environment variable, or the local cache) and reports pass None with a reason without it.
    """
    with localcontext() as ctx:
        ctx.prec = PRECISION
        return _expected(member, retirement_date, cpm_path)


def _expected(member: dict, retirement_date: str, cpm_path: str | None) -> dict:
    dob = date.fromisoformat(member["dob"])
    joined = date.fromisoformat(member["joined"])
    r = date.fromisoformat(retirement_date)
    earnings = {int(k): exact(v) for k, v in (member.get("earnings") or {}).items()}
    has_spouse = member.get("spouse") is not None

    out: dict = {
        "retirement_date": r,
        "eligible": True,
        "referrals": [],
        "form_code": "JS60" if has_spouse else "G060",  # 6.1 / 6.2
        "age_months": complete_months(dob, r),
        "service_months": complete_months(joined, r),
        "points_months": None,
        "normal_retirement_date": None,
        "birthday_62": birthday(dob, UNREDUCED_AGE_YEARS),
        "points_85_date": None,
        "reduction_months": None,
        "reduction": None,
        "fae_years": None,
        "fae_months": None,
        "fae": None,
        "average_ympe": None,
        "normal_annual": None,
        "s8504_limit": None,
        "s8504_binds": None,
        "annual": None,
        "monthly": None,
        "s8503": None,
        "s72": None,
    }
    out["points_months"] = out["age_months"] + out["service_months"]
    nrd_birthday = birthday(dob, NORMAL_AGE_YEARS)
    out["normal_retirement_date"] = add_months(date(nrd_birthday.year, nrd_birthday.month, 1), 1)  # 2.1

    # Gates that leave no amount to pay.
    if r.day != 1:  # 8.2
        out["eligible"] = False
        out["referrals"].append("plan 8.2")
        return _finish(out)
    if r <= joined:  # no credited service at all
        out["eligible"] = False
        out["referrals"].append("plan 2.2")
        return _finish(out)
    if out["age_months"] < EARLIEST_AGE_MONTHS:  # 5.1 (Act s. 71)
        out["eligible"] = False
        out["referrals"].append("plan 5.1")
        return _finish(out)
    if r > out["normal_retirement_date"]:  # 7.1
        out["referrals"].append("plan 7.1")
        return _finish(out)

    # Reduction (5.2, 5.3).
    if (out["age_months"] >= UNREDUCED_AGE_YEARS * 12
            or out["points_months"] >= UNREDUCED_POINTS_MONTHS):
        out["reduction_months"] = 0
    else:
        d85 = date_reaching_points(dob, joined, r, UNREDUCED_POINTS_MONTHS)
        out["points_85_date"] = d85
        out["reduction_months"] = complete_months(r, min(out["birthday_62"], d85))
    out["reduction"] = exact(REDUCTION_PER_MONTH) * out["reduction_months"]

    # Earnings and figures (2.4, 2.5).
    years = list(range(r.year - FAE_YEARS, r.year))
    out["fae_years"] = years
    missing_ympe = [y for y in years if y not in YMPE]
    if missing_ympe:
        raise UnsupportedYear(f"no YMPE supplied for {missing_ympe}")
    if r.year not in DB_LIMIT:
        raise UnsupportedYear(f"no defined benefit limit supplied for {r.year}")
    months = fae_months(joined, years)  # R18: weights m_y / sum(m)
    out["fae_months"] = {str(y): m for y, m in months.items()}
    if sum(months.values()) == 0:
        out["referrals"].append("plan 2.4 (R18): no month of membership in the FAE years, so no FAE")
        return _finish(out)
    out["average_ympe"] = weighted(YMPE, months)
    if any(months[y] and y not in earnings for y in years):
        out["referrals"].append("plan 2.4")
        return _finish(out)
    fae = weighted(earnings, months)
    out["fae"] = fae

    # Normal pension (4.1).
    # Exact arithmetic throughout (fractions); rounding happens once, at the monthly amount.
    service_years = Fraction(out["service_months"], 12)
    avg_ympe = out["average_ympe"]
    below = min(fae, avg_ympe)
    above = max(fae - avg_ympe, Fraction(0))
    normal = (exact(ACCRUAL_BELOW) * below + exact(ACCRUAL_ABOVE) * above) * service_years
    out["normal_annual"] = normal

    # Maximum (4.2): defined benefit limit of the commencement year x credited service, applied to the
    # section-4 pension before the early-retirement reduction of 5.3.
    limit = exact(DB_LIMIT[r.year]) * service_years
    out["s8504_limit"] = limit
    binds = normal > limit
    out["s8504_binds"] = binds
    if binds:
        out["referrals"].append("plan 4.2 / ITR s. 8504")
    capped = min(normal, limit)

    annual = capped * (1 - out["reduction"])
    out["annual"] = annual
    out["monthly"] = cents(annual / 12)  # rounded once, from the exact annual; 2 places

    # Legal checks (docs/legal-checks.md), implemented in legal.py.
    import legal  # noqa: PLC0415 (legal imports this module's date helpers)
    out["s8503"] = legal.s8503_check(capped, annual, r, dob, joined)
    if not out["s8503"]["pass"]:
        out["referrals"].append(legal.S8503_REFERRAL)
    out["s72"] = legal.s72_for_case(member, annual, capped, r, out["normal_retirement_date"],
                                    out["form_code"], cpm_path)
    if out["s72"]["pass"] is False:
        out["referrals"].append(legal.S72_REFERRAL)
    return _finish(out)


def _finish(out: dict) -> dict:
    return {k: (_s(v) if not isinstance(v, list) else list(v)) for k, v in out.items()}


if __name__ == "__main__":  # usage: python3 oracle.py < {"member": {...}, "retirement_date": "..."}
    req = json.load(sys.stdin)
    json.dump(expected(req["member"], req["retirement_date"]), sys.stdout, indent=2)
    sys.stdout.write("\n")
