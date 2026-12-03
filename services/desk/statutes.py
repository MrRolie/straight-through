"""Legal checks on an early retirement pension, from the specification in docs/legal-checks.md:

- Income Tax Regulations, C.R.C., c. 945, s. 8503(3)(c)(ii): the early pension may not exceed X(1 - 0.0025 Y).
- Supplemental Pension Plans Act, CQLR c R-15.1, s. 72: the value of the early pension is at least the value of
  the normal pension, discounted to the start date. Basis named by its regulation (r. 6, s. 67.4): CIA Standards
  of Practice 3530 and 3540, and the CPM2014 table with improvement scale CPM-B.

Written from that page alone; it shares no code with the separate calculator in verify/. The mortality workbook
is the CIA's, read at run time from a mounted file whose sha256 must match rules/sources.json; no value of it is
kept in this repository. Every reading the specification leaves open is listed in READINGS and in the page.

A check that cannot run raises Unavailable: the caller sends the case to a person, never clean.
"""
import calendar
import hashlib
import json
import os
import re
import zipfile
from datetime import date, timedelta
from decimal import Decimal, ROUND_HALF_UP
from xml.etree import ElementTree as ET

RULES = os.environ.get("RULES", "/rules")
WORKBOOK = os.environ.get("CPM_WORKBOOK", "/sources/cpm2014-tables1.xlsx")
SPREAD_CORNERS = [(Decimal(a), Decimal(b)) for a in ("0", "0.015") for b in ("0", "0.015")]   # SOP 3540.07, .08
SPOUSE_SHARE = 0.6                                                                                # plan 6.1
GUARANTEE_MONTHS = 60                                                                             # plan 6.2

READINGS = [
    "s. 8503: Y counts complete months; age for the 80-point condition is in years with its fraction by days "
    "since the last birthday; service is the plan's credited service, complete months / 12, as the page defines.",
    "s. 8503: X is the section-4 pension after the s. 8504 cap and the pension compared is the annual pension after "
    "the plan's reduction, both unrounded; the check also runs when the pension starts at the normal retirement "
    "date (Y = 0), where s. 72 does not apply.",
    "s. 72: the comparator is the section-4 pension accrued at the start date, after the s. 8504 cap, unreduced, "
    "starting at the normal retirement date; no further accrual is projected.",
    "s. 72: the normal pension is valued on the project's bounding reading (not among the author's choices): "
    "the member and the spouse survive to the normal retirement date with certainty, so before it the only "
    "discount is interest; the 60-month guarantee and the survivor's 60% run from each pension's own start.",
    "s. 72: mortality q for an integer age and calendar year is CPM2014 at that age times the product of "
    "(1 - CPM-B) for the years 2015 to that year, the 2030 rate applying to every later year; within a year of "
    "age the force of mortality is constant, so a month's survival is (1 - q) ** (1/12), with the age and year "
    "taken at the start of the month.",
    "s. 72: the spouse's mortality rate is the average of the male and female rates (a blend of rates).",
    "s. 72: rates are annualized from semi-annual yields, (1 + y/2) ** 2 - 1; each period's rate is rounded to "
    "the nearest 0.10% half up after the floor at 0.",
]


class Unavailable(Exception):
    pass


# ---------- sources ----------

def sources():
    with open(os.path.join(RULES, "sources.json")) as f:
        return json.load(f)


_TABLE = None
NS = "{http://schemas.openxmlformats.org/spreadsheetml/2006/main}"
REL = "{http://schemas.openxmlformats.org/officeDocument/2006/relationships}id"


def _sheets(z):
    """Sheet name -> list of rows, each a dict column letters -> text."""
    try:
        strings = ["".join(t.text or "" for t in si.iter(NS + "t"))
                   for si in ET.fromstring(z.read("xl/sharedStrings.xml")).findall(NS + "si")]
    except KeyError:
        strings = []
    rels = {r.get("Id"): r.get("Target") for r in ET.fromstring(z.read("xl/_rels/workbook.xml.rels"))}
    out = {}
    for sh in ET.fromstring(z.read("xl/workbook.xml")).iter(NS + "sheet"):
        target = rels[sh.get(REL)].lstrip("/")
        path = target if target.startswith("xl/") else "xl/" + target
        rows = []
        for r in ET.fromstring(z.read(path)).iter(NS + "row"):
            row = {}
            for c in r.findall(NS + "c"):
                v = c.find(NS + "v")
                if v is not None:
                    row[re.match(r"[A-Z]+", c.get("r")).group()] = strings[int(v.text)] if c.get("t") == "s" else v.text
            rows.append(row)
        out[sh.get("name")] = rows
    return out


def _col(letters):
    n = 0
    for ch in letters:
        n = n * 26 + ord(ch) - 64
    return n


def _letters(n):
    s = ""
    while n:
        n, r = divmod(n - 1, 26)
        s = chr(65 + r) + s
    return s


def parse_workbook(path):
    """Read CPM2014 (composite) and CPM-B from the CIA workbook, checking its layout rather than trusting it."""
    with zipfile.ZipFile(path) as z:
        sh = _sheets(z)
    if "CPM2014" not in sh or "CPM-B" not in sh:
        raise Unavailable(f"the workbook has no CPM2014 or CPM-B sheet ({sorted(sh)})")
    base, head = {"M": {}, "F": {}}, False
    for row in sh["CPM2014"]:
        if (row.get("A"), row.get("B"), row.get("C")) == ("Age", "Male", "Female"):
            head = True
            continue
        if head and (row.get("A") or "").isdigit() and row.get("B") and row.get("C"):
            base["M"][int(row["A"])], base["F"][int(row["A"])] = float(row["B"]), float(row["C"])
    if not head or min(base["M"], default=99) > 55 or base["M"].get(115) != 1.0 or base["F"].get(115) != 1.0:
        raise Unavailable("the CPM2014 sheet is not laid out as expected (Age/Male/Female, ages to 115, q(115) = 1)")
    rows = sh["CPM-B"]
    hdr = next((r for r in rows if sum(1 for v in r.values() if re.fullmatch(r"20\d\d", v or "")) >= 20), None)
    if hdr is None:
        raise Unavailable("the CPM-B sheet has no row of years")
    cols = sorted((_col(k), int(v)) for k, v in hdr.items() if re.fullmatch(r"20\d\d", v or ""))
    blocks, cur = [], [cols[0]]
    for c in cols[1:]:
        if c[0] == cur[-1][0] + 1 and c[1] == cur[-1][1] + 1:
            cur.append(c)
        else:
            blocks.append(cur)
            cur = [c]
    blocks.append(cur)
    labels = next((r for r in rows if "Male" in r.values() and "Female" in r.values()), {})
    if len(blocks) != 2 or [y for _, y in blocks[0]] != [y for _, y in blocks[1]] or blocks[0][-1][1] != 2030 \
            or blocks[0][0][1] > 2015:
        raise Unavailable("the CPM-B sheet does not hold two blocks of the same years ending in 2030")
    scale = {}
    for sex, blk in zip(("M", "F"), blocks):
        age_col = _letters(blk[0][0] - 1)
        if labels.get(age_col) != {"M": "Male", "F": "Female"}[sex]:
            raise Unavailable(f"the CPM-B block in column {age_col} is not labelled {sex}")
        scale[sex] = {}
        for r in rows:
            a = r.get(age_col) or ""
            if a.isdigit() and r is not hdr:
                scale[sex][int(a)] = {y: float(r.get(_letters(c)) or 0) for c, y in blk}
    if 115 not in scale["M"] or 115 not in scale["F"]:
        raise Unavailable("the CPM-B sheet does not reach age 115")
    return {"q": base, "scale": scale}


def table():
    global _TABLE
    if _TABLE is None:
        src = sources()["cpm2014_tables1"]
        try:
            with open(WORKBOOK, "rb") as f:
                raw = f.read()
        except OSError as e:
            raise Unavailable(f"the mortality workbook cannot be read ({e.__class__.__name__})")
        if hashlib.sha256(raw).hexdigest() != src["sha256"]:
            raise Unavailable("the mortality workbook's sha256 does not match rules/sources.json")
        _TABLE = parse_workbook(WORKBOOK)
    return _TABLE


def rates_month(start, series=None):
    """SOP 3540.02: the month before the valuation date; if it is not yet published, the latest published month."""
    if series is None:
        with open(os.path.join(RULES, "rates-statcan.json")) as f:
            series = json.load(f)["series"]
    r = series
    i7, il = r["v122542"]["values"], r["v122544"]["values"]
    before = f"{start.year - (start.month == 1)}-{(start.month - 2) % 12 + 1:02d}"
    months = sorted(m for m in set(i7) & set(il) if m <= before)
    if not months:
        raise Unavailable(f"no published bond yields for {before} or earlier")
    m = months[-1]
    return m, Decimal(str(i7[m])), Decimal(str(il[m]))


def annualize(semi_pct):
    return (1 + semi_pct / 200) ** 2 - 1


def round_10bp(x):
    return max(x, Decimal(0)).quantize(Decimal("0.001"), rounding=ROUND_HALF_UP)


def interest(i7_pct, il_pct, s1, s2):
    """SOP 3540.05 to .09, .14: i7 + s1 for 10 years, then iL + 0.5 (iL - i7) + s2; floored, rounded to 0.10%."""
    i7, il = annualize(i7_pct), annualize(il_pct)
    return round_10bp(i7 + s1), round_10bp(il + Decimal("0.5") * (il - i7) + s2)


# ---------- dates ----------

def months_between(a, b):
    """Complete months from a to b. A month whose start day does not exist in the end month is complete on that
    month's last day (kept as drafted by the author's choice of 2026-11-25: a 29 February anniversary falls on 28 February)."""
    last = calendar.monthrange(b.year, b.month)[1]
    return (b.year - a.year) * 12 + (b.month - a.month) - (1 if b.day < a.day and b.day != last else 0)


def add_months(d, n):
    y, m = divmod(d.month - 1 + n, 12)
    return date(d.year + y, m + 1, 1) if d.day == 1 else date(d.year + y, m + 1, min(d.day, 28))


def anniversary(d, years):
    """29 February: 28 February in a common year (chosen by the author from the project's proposals, 2026-11-25; docs/termination.md R16)."""
    try:
        return date(d.year + years, d.month, d.day)
    except ValueError:
        return date(d.year + years, 2, 28)


def years_frac(since, t):
    """Years from `since` to `t`, with the fraction of the current year by days."""
    n = t.year - since.year - (1 if (t.month, t.day) < (since.month, since.day) else 0)
    a, b = anniversary(since, n), anniversary(since, n + 1)
    return n + (t - a).days / (b - a).days


# ---------- s. 8503(3)(c)(ii) ----------

def s8503(member, start, x_annual, annual):
    dob, joined = date.fromisoformat(member["dob"]), date.fromisoformat(member["joined"])
    a60 = anniversary(dob, 60)                                                 # (A)
    s30 = anniversary(joined, 30)                                              # (B) 30 years of service
    t = start                                                                  # (C) age + service = 80
    while years_frac(dob, t) + months_between(joined, t) / 12 < 80:
        t += timedelta(days=1)
    end = min(a60, s30, t)
    y = max(0, months_between(start, end)) if end > start else 0
    limit = x_annual * (1 - 0.0025 * y)
    return {"pass": annual <= limit + 1e-9, "y_months": y, "end": end.isoformat(),
            "limit_annual": round(limit, 2), "annual": round(annual, 2)}


# ---------- s. 72 ----------

_Q = {}


def q_rate(tab, sex, age, year):
    key = (id(tab), sex, age, year)
    if key not in _Q:
        _Q[key] = _q_rate(tab, sex, age, year)
    return _Q[key]


def _q_rate(tab, sex, age, year):
    age = min(max(age, min(tab["q"][sex])), 115)
    q = tab["q"][sex][age]
    for y in range(2015, year + 1):
        q *= 1 - tab["scale"][sex][age][min(y, 2030)]
    return min(q, 1.0)


def survival(tab, dob, sex, start, n):
    """p[t]: probability of being alive t months after `start`, t = 0..n."""
    p, alive = [1.0], 1.0
    for t in range(n):
        d = add_months(start, t)
        age = years_frac(dob, d)
        if sex == "blend":
            q = 0.5 * q_rate(tab, "M", int(age), d.year) + 0.5 * q_rate(tab, "F", int(age), d.year)
        else:
            q = q_rate(tab, sex, int(age), d.year)
        alive *= (1 - q) ** (1 / 12)
        p.append(alive)
    return p


def discount(r1, r2, n):
    v1, v2 = (1 + float(r1)) ** (-1 / 12), (1 + float(r2)) ** (-1 / 12)
    return [v1 ** t if t <= 120 else v1 ** 120 * v2 ** (t - 120) for t in range(n + 1)]


def annuity(v, px, py, defer):
    """Value at the start date of 1 a month, paid in advance from month `defer`, in the member's form. The
    lives are taken to be alive at month `defer` (the bounding reading for a deferred start): survival is
    counted from that month on, and before it the only discount is interest."""
    total, sx = 0.0, px[defer]
    sy = py[defer] if py is not None else None
    for t in range(defer, len(v)):
        x = px[t] / sx if sx else 0.0
        if py is None:                                          # life, 60 months guaranteed from its start
            total += v[t] * (1.0 if t < defer + GUARANTEE_MONTHS else x)
        else:                                                   # 60% joint and survivor
            total += v[t] * (x + SPOUSE_SHARE * (1 - x) * (py[t] / sy if sy else 0.0))
    return total


def s72(member, start, nrd, x_annual, annual, tab=None, rates=None):
    tab = tab or table()
    month, i7, il = rates or rates_month(start)
    dob = date.fromisoformat(member["dob"])
    sp = member.get("spouse")
    defer = months_between(start, nrd)
    n = (116 - min(int(years_frac(dob, start)),
                   int(years_frac(date.fromisoformat(sp["dob"]), start)) if sp else 200)) * 12
    px = survival(tab, dob, member["sex"], start, n)
    py = survival(tab, date.fromisoformat(sp["dob"]), "blend", start, n) if sp else None
    corners, ok = [], True
    for s1, s2 in SPREAD_CORNERS:
        r1, r2 = interest(i7, il, s1, s2)
        v = discount(r1, r2, n)
        early = annual / 12 * annuity(v, px, py, 0)
        normal = x_annual / 12 * annuity(v, px, py, defer)
        passed = early >= normal
        ok = ok and passed
        corners.append({"s1": float(s1), "s2": float(s2), "rate_10y": float(r1), "rate_after": float(r2),
                        "value_early": round(early, 2), "value_normal": round(normal, 2), "pass": passed})
    return {"pass": ok, "rates_month": month, "normal_retirement_date": nrd.isoformat(),
            "min_margin": round(min(c["value_early"] - c["value_normal"] for c in corners), 2), "corners": corners}
