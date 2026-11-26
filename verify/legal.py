"""Two legal checks on a retirement pension of the FICTIONAL plan, implemented independently from
docs/legal-checks.md (the specification), plan/plan-text.md and the public sources it names.

- Income Tax Regulations s. 8503(3)(c)(ii): the early-retirement limit X x (1 - 0.0025 x Y).
- Quebec Supplemental Pension Plans Act s. 72: the value of the early pension is at least the value of the
  normal pension, discounted to the early start date, on the CIA commuted-value basis (SOP 3530, 3540).

Nothing here is actuarial or legal advice. Readings taken where the sources leave a choice are listed in
verify/README.md. The CIA mortality workbook is read at run time from a local cache outside version control; no
value from it is stored in this repository.

Python standard library only.
"""

from __future__ import annotations

import hashlib
import json
import os
import zipfile
import xml.etree.ElementTree as ET
from datetime import date, timedelta
from decimal import ROUND_HALF_UP, Decimal
from fractions import Fraction
from pathlib import Path

from oracle import add_months, complete_months, exact, fmt

HERE = Path(__file__).resolve().parent
RATES_PATH = HERE.parent / "rules" / "rates-statcan.json"
CPM_RELATIVE = Path("data") / "runtime" / "sources" / "cia" / "cpm2014-tables1.xlsx"
CPM_ENV = "CPM2014_XLSX"

SPREAD_CORNERS = [(Decimal("0"), Decimal("0")), (Decimal("0.015"), Decimal("0")),
                  (Decimal("0"), Decimal("0.015")), (Decimal("0.015"), Decimal("0.015"))]
RATE_STEP = Decimal("0.001")  # SOP 3540.14: nearest multiple of 0.10%
SURVIVOR_SHARE = 0.6  # plan 6.1
GUARANTEE_MONTHS = 60  # plan 6.2
FIRST_PERIOD_MONTHS = 120  # SOP 3540.03: first 10 years

S8503_REFERRAL = "ITR s. 8503(3)(c)(ii)"
S72_REFERRAL = "SPPA s. 72"


class CheckRefused(Exception):
    """The check cannot be computed from the sources at hand (missing file, month or field)."""


# ============================================================================ s. 8503(3)(c)(ii)

def age_exact(dob: date, d: date) -> Fraction:
    """Age in years including the fraction: completed years plus the elapsed share of the current year of
    age, counted in days between the last and the next birthday (month-end reading for 29 February)."""
    years = complete_months(dob, d) // 12
    last = add_months(dob, 12 * years)
    nxt = add_months(dob, 12 * (years + 1))
    return years + Fraction((d - last).days, (nxt - last).days)


def points_80_date(dob: date, joined: date, start: date, stop: date) -> date | None:
    """First day on or after start on which age (exact) + credited service (complete months / 12, service
    continuing) reaches 80; None if not reached before stop."""
    d = start
    while d < stop:
        if age_exact(dob, d) + Fraction(complete_months(joined, d), 12) >= 80:
            return d
        d += timedelta(days=1)
    return None


def s8503_check(x_annual, annual, start: date, dob: date, joined: date) -> dict:
    """X = section-4 pension after the s. 8504 cap, no reduction; annual = the pension as calculated."""
    date_a = add_months(dob, 60 * 12)  # (A) age 60
    date_b = add_months(joined, 30 * 12)  # (B) 30 years of early retirement eligibility service
    date_c = points_80_date(dob, joined, start, max(min(date_a, date_b), start) + timedelta(days=1))
    dates = {"A": date_a, "B": date_b, "C": date_c}
    clause = min((k for k in dates if dates[k] is not None), key=lambda k: (dates[k], k))
    earliest = dates[clause]
    y = complete_months(start, earliest)  # 0 when earliest <= start
    x_annual, annual = exact(x_annual), exact(annual)  # exact arithmetic (fractions)
    limit = x_annual * (1 - Fraction(1, 400) * y)
    return {
        "x": _dec_s(x_annual),
        "dates": {k: (v.isoformat() if v else None) for k, v in dates.items()},
        "earliest_date": earliest.isoformat(),
        "clause": clause,
        "y_months": y,
        "limit": _dec_s(limit),
        "annual": _dec_s(annual),
        "pass": annual <= limit,
    }


# ============================================================================ rates (SOP 3540)

def load_rates(path: Path = RATES_PATH) -> dict:
    with open(path, encoding="utf-8") as f:
        data = json.load(f)
    s = data["series"]
    return {
        "i7": {m: Decimal(str(v)) for m, v in s["v122542"]["values"].items()},
        "iL": {m: Decimal(str(v)) for m, v in s["v122544"]["values"].items()},
    }


def rates_month(start: date, rates: dict) -> str:
    """SOP 3540.02: the month before the valuation date; if that month is not yet published, the latest
    published month. Refuses when the wanted month is older than the series held."""
    wanted = add_months(date(start.year, start.month, 1), -1).strftime("%Y-%m")
    months = sorted(set(rates["i7"]) & set(rates["iL"]))
    if not months:
        raise CheckRefused("no bond yields held")
    if wanted in months:
        return wanted
    if wanted > months[-1]:
        return months[-1]
    raise CheckRefused(f"bond yields for {wanted} are not held")


def annualize(reported_percent: Decimal) -> Decimal:
    """Reported semi-annual yield (percent) to an annual effective rate (SOP 3540.05)."""
    j = reported_percent / 100
    return (1 + j / 2) ** 2 - 1


def _round_rate(x: Decimal) -> Decimal:
    return (x / RATE_STEP).quantize(Decimal(1), rounding=ROUND_HALF_UP) * RATE_STEP


def corner_rates(i7: Decimal, il: Decimal, s1: Decimal, s2: Decimal) -> tuple[Decimal, Decimal]:
    """SOP 3540.09 and .14: first 10 years i7 + s1; after, iL + 0.5 (iL - i7) + s2; floor 0; round 0.1%."""
    first = max(i7 + s1, Decimal(0))
    after = max(il + (il - i7) / 2 + s2, Decimal(0))
    return _round_rate(first), _round_rate(after)


# ============================================================================ mortality (CPM2014, CPM-B)

class Mortality:
    """Generational mortality: q(sex, age, year) = q2014(age) x product over y = 2015..year of
    (1 - s(age, min(y, last_scale_year))). Age above the table's last age dies with certainty."""

    def __init__(self, base: dict, scale: dict, base_year: int = 2014):
        self.base = base  # {"male": {age: q}, "female": {...}}
        self.scale = scale  # {"male": {year: {age: s}}, "female": {...}}
        self.base_year = base_year
        self.last_age = {sx: max(t) for sx, t in base.items()}
        self.last_scale_year = {sx: max(t) for sx, t in scale.items()}
        self._cache: dict = {}

    def q(self, sex: str, age: int, year: int) -> float:
        if sex == "blended":
            return 0.5 * self.q("male", age, year) + 0.5 * self.q("female", age, year)
        key = (sex, age, year)
        if key not in self._cache:
            if age > self.last_age[sex]:
                val = 1.0
            else:
                val = self.base[sex][age]
                for y in range(self.base_year + 1, year + 1):
                    val *= 1 - self.scale[sex][min(y, self.last_scale_year[sex])][age]
            self._cache[key] = val
        return self._cache[key]


def find_cpm_workbook(explicit: str | None = None) -> Path | None:
    """Argument, then the CPM2014_XLSX environment variable, then the cache path under this directory's
    ancestors (a worktree sits inside the main checkout)."""
    for cand in (explicit, os.environ.get(CPM_ENV)):
        if cand:
            p = Path(cand)
            return p if p.is_file() else None
    for parent in [HERE, *HERE.parents]:
        p = parent / CPM_RELATIVE
        if p.is_file():
            return p
    return None


_M = "{http://schemas.openxmlformats.org/spreadsheetml/2006/main}"
_R = "{http://schemas.openxmlformats.org/officeDocument/2006/relationships}"


def _col_index(ref: str) -> int:
    n = 0
    for ch in ref:
        if ch.isalpha():
            n = n * 26 + (ord(ch.upper()) - 64)
        else:
            break
    return n


def _row_of(ref: str) -> int:
    return int("".join(ch for ch in ref if ch.isdigit()))


def _read_sheet(z: zipfile.ZipFile, name: str, strings: list) -> dict:
    wb = ET.fromstring(z.read("xl/workbook.xml"))
    rels = {r.get("Id"): r.get("Target") for r in ET.fromstring(z.read("xl/_rels/workbook.xml.rels"))}
    for s in wb.iter(_M + "sheet"):
        if s.get("name") == name:
            target = rels[s.get(_R + "id")]
            break
    else:
        raise CheckRefused(f"sheet {name} not in workbook")
    root = ET.fromstring(z.read("xl/" + target.lstrip("/").removeprefix("xl/")))
    cells = {}
    for c in root.iter(_M + "c"):
        v = c.find(_M + "v")
        if v is None:
            continue
        val = strings[int(v.text)] if c.get("t") == "s" else v.text
        cells[(_row_of(c.get("r")), _col_index(c.get("r")))] = val
    return cells


def _num(x):
    try:
        return float(x)
    except (TypeError, ValueError):
        return None


SOURCES_PATH = HERE.parent / "rules" / "sources.json"


def check_cpm_sha256(path: Path) -> None:
    """The workbook must be the one recorded in rules/sources.json (the file read on 2026-11-25)."""
    want = json.loads(SOURCES_PATH.read_text())["cpm2014_tables1"]["sha256"]
    got = hashlib.sha256(Path(path).read_bytes()).hexdigest()
    if got != want:
        raise CheckRefused(f"CPM2014 workbook sha256 {got[:12]}... is not the one in rules/sources.json")


def load_cpm(path: Path) -> Mortality:
    """Read CPM2014 (composite; columns A to C only) and CPM-B (two-dimensional scale) and validate."""
    check_cpm_sha256(path)
    with zipfile.ZipFile(path) as z:
        strings = []
        if "xl/sharedStrings.xml" in z.namelist():
            for si in ET.fromstring(z.read("xl/sharedStrings.xml")).iter(_M + "si"):
                strings.append("".join(t.text or "" for t in si.iter(_M + "t")))
        base_cells = _read_sheet(z, "CPM2014", strings)
        scale_cells = _read_sheet(z, "CPM-B", strings)

    base = {"male": {}, "female": {}}
    for (row, col), val in base_cells.items():
        if col != 1:
            continue
        age = _num(val)
        if age is None or age != int(age):
            continue
        m, f = _num(base_cells.get((row, 2))), _num(base_cells.get((row, 3)))
        if m is None or f is None:
            continue
        base["male"][int(age)] = m
        base["female"][int(age)] = f

    # CPM-B: a header row of years; the male block sits left of the column whose header text names the
    # female block, the female block to its right. Age labels in column A (male) and the female block's own
    # age column.
    female_col = next(c for (r, c), v in scale_cells.items() if v == "Female")
    header_row = None
    for (r, c), v in scale_cells.items():
        if c == 2 and _num(v) == 2000:
            header_row = r
    if header_row is None:
        raise CheckRefused("CPM-B header row not found")
    years = {c: int(_num(v)) for (r, c), v in scale_cells.items() if r == header_row and _num(v)}
    scale = {"male": {}, "female": {}}
    for (r, c), v in scale_cells.items():
        if r <= header_row or c not in years:
            continue
        sex = "male" if c < female_col else "female"
        age_col = 1 if sex == "male" else female_col
        age = _num(scale_cells.get((r, age_col)))
        s = _num(v)
        if age is None or s is None:
            continue
        scale[sex].setdefault(years[c], {})[int(age)] = s

    for sex in ("male", "female"):
        ages = sorted(base[sex])
        if ages != list(range(18, 116)):
            raise CheckRefused(f"CPM2014 {sex} ages are not 18 to 115")
        if base[sex][115] != 1.0:
            raise CheckRefused(f"CPM2014 {sex} q(115) is not 1")
        if sorted(scale[sex]) != list(range(2000, 2031)):
            raise CheckRefused(f"CPM-B {sex} years are not 2000 to 2030")
        for y, col in scale[sex].items():
            if sorted(col) != list(range(18, 116)):
                raise CheckRefused(f"CPM-B {sex} {y} ages are not 18 to 115")
    return Mortality(base, scale)


# ============================================================================ s. 72 valuation

def survival(mort: Mortality, sex: str, dob: date, start: date, n: int) -> list:
    """p[k]: probability of being alive at the payment date start + k months, k = 0..n. Within each month
    the annual rate for the age last birthday at the month's start and that month's calendar year applies
    as a constant force: monthly q = 1 - (1 - q)^(1/12)."""
    p = [1.0]
    for j in range(n):
        t = add_months(start, j)
        age = complete_months(dob, t) // 12
        qa = mort.q(sex, age, t.year)
        p.append(p[-1] * (1 - qa) ** (1 / 12) if qa < 1 else 0.0)
    return p


def discounts(i_first: float, i_after: float, n: int) -> list:
    """v[k] for a payment k months after the valuation date (SOP 3540.03 rate switch after 10 years)."""
    v10 = (1 + i_first) ** -10
    return [(1 + i_first) ** (-k / 12) if k <= FIRST_PERIOD_MONTHS
            else v10 * (1 + i_after) ** (-(k - FIRST_PERIOD_MONTHS) / 12) for k in range(n + 1)]


def value_early(monthly: float, form: str, pm: list, ps: list | None, v: list) -> float:
    """Monthly in advance from k = 0. JS60: member's amount while alive, then 60% while the spouse lives.
    G060: certain for the first 60 payments, then while the member lives."""
    total = 0.0
    for k in range(len(v)):
        if form == "JS60":
            w = pm[k] + SURVIVOR_SHARE * (1 - pm[k]) * ps[k]
        else:
            w = 1.0 if k < GUARANTEE_MONTHS else pm[k]
        total += v[k] * w
    return monthly * total


def value_normal(monthly: float, d: int, form: str, pm: list, ps: list | None, v: list) -> float:
    """Deferred to month d (the normal retirement date), on the BOUNDING reading (README 23): both lives
    survive to d with certainty, so the only discount before d is interest; mortality applies from d on
    (survival from d to k = p[k] / p[d]). JS60: member's amount while alive after d, then 60% while the
    spouse lives. G060: the first 60 payments from d are certain."""
    if pm[d] <= 0 or (form == "JS60" and ps[d] <= 0):
        raise CheckRefused("no life survives to the normal retirement date in the table")
    total = 0.0
    for k in range(d, len(v)):
        m = pm[k] / pm[d]
        if form == "JS60":
            w = m + SURVIVOR_SHARE * (1 - m) * (ps[k] / ps[d])
        else:
            w = 1.0 if k < d + GUARANTEE_MONTHS else m
        total += v[k] * w
    return monthly * total


def horizon(start: date, dobs: list) -> int:
    """Months from start to the oldest-table age plus margin for every life valued (all dead by then)."""
    youngest = max(dobs)
    return 117 * 12 - complete_months(youngest, start) + GUARANTEE_MONTHS


ABSENT = object()


def parse_sex(value=ABSENT) -> list:
    """Member record "sex" ("M" or "F") -> the tables to run. Key absent: both tables, and the check passes
    only if both pass. Any other value, null included, raises."""
    if value is ABSENT:
        return ["male", "female"]
    if value == "M":
        return ["male"]
    if value == "F":
        return ["female"]
    raise ValueError(f"unrecognized member sex {value!r}")


def s72_check(early_annual: Decimal, normal_annual: Decimal, start: date, nrd: date, dob: date,
              sexes: list, form: str, spouse_dob: date | None, mort: Mortality, rates: dict) -> dict:
    """Value of the early pension against the normal pension deferred to the normal retirement date, both
    at the early start date, at the four spread corners and for each member table in sexes."""
    if start >= nrd:
        return {"applicable": False, "pass": True, "corners": []}
    month = rates_month(start, rates)
    i7 = annualize(rates["i7"][month])
    il = annualize(rates["iL"][month])
    d = complete_months(start, nrd)
    dobs = [dob] + ([spouse_dob] if spouse_dob else [])
    n = horizon(start, dobs)
    ps = survival(mort, "blended", spouse_dob, start, n) if form == "JS60" else None
    e_m = float(early_annual) / 12
    n_m = float(normal_annual) / 12
    corners = []
    for sex in sexes:
        pm = survival(mort, sex, dob, start, n)
        for s1, s2 in SPREAD_CORNERS:
            r1, r2 = corner_rates(i7, il, s1, s2)
            v = discounts(float(r1), float(r2), n)
            ve = value_early(e_m, form, pm, ps, v)
            vn = value_normal(n_m, d, form, pm, ps, v)
            corners.append({
                "member_table": sex,
                "s1": _dec_s(s1), "s2": _dec_s(s2),
                "i_first_10": _dec_s(r1), "i_after_10": _dec_s(r2),
                "early_value": f"{ve:.2f}", "normal_value": f"{vn:.2f}",
                "margin": f"{ve - vn:.2f}", "ratio": f"{ve / vn:.6f}" if vn else None,
                "pass": ve >= vn,
            })
    return {
        "applicable": True,
        "rates_month": month,
        "i7_annual": _dec_s(i7), "iL_annual": _dec_s(il),
        "deferral_months": d,
        "spouse_table": "blended 50% male 50% female" if form == "JS60" else None,
        "corners": corners,
        "pass": all(c["pass"] for c in corners),
    }


# ============================================================================ per case

_MORT_CACHE: dict = {}


def mortality(path: str | None = None) -> Mortality:
    p = find_cpm_workbook(path)
    if p is None:
        raise CheckRefused("CPM2014 workbook not found (set CPM2014_XLSX or place the cache)")
    if p not in _MORT_CACHE:
        _MORT_CACHE[p] = load_cpm(p)
    return _MORT_CACHE[p]


def s72_for_case(member: dict, early_annual: Decimal, normal_annual: Decimal, start: date, nrd: date,
                 form: str, cpm_path: str | None = None) -> dict:
    """Refusal is reported as pass None with a reason, never as a pass."""
    try:
        sex_absent = "sex" not in member
        sexes = parse_sex() if sex_absent else parse_sex(member["sex"])
        spouse_dob = None
        if form == "JS60":
            sp = member.get("spouse") or {}
            if not sp.get("dob"):
                raise CheckRefused("spouse date of birth not on record")
            spouse_dob = date.fromisoformat(sp["dob"])
        if start >= nrd:
            return {"applicable": False, "pass": True, "corners": []}
        out = s72_check(early_annual, normal_annual, start, nrd, date.fromisoformat(member["dob"]), sexes,
                        form, spouse_dob, mortality(cpm_path), load_rates())
        out["member_sex"] = "absent from the record: both tables run" if sex_absent else member["sex"]
        return out
    except CheckRefused as e:
        return {"applicable": True, "pass": None, "refused": str(e), "corners": []}


def _dec_s(x) -> str:
    return fmt(x)
