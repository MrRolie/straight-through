"""Worked examples for a termination of active membership, with every intermediate number.

Written from docs/termination.md alone. It imports nothing from services/ (the desk): the mortality table is read
with the separate calculator's loader in verify/legal.py, and everything specific to termination is computed here.
The plan is FICTIONAL and so are the members. Not actuarial advice.

    python3 tools/termination_examples.py --members MEMBERS.json --cpm WORKBOOK.xlsx \
        --case VB100003:2026-11-01 --case ... --out docs/termination-examples.md [--json out.json]

Section 11 (past the transfer cutoff): its examples take every figure from the separate calculator
(verify/termination.py) and lay out what the r. 6 s. 58(5) statement must show; they replace the page's
"Section 11" part and leave the examples above it untouched:

    python3 tools/termination_examples.py --members MEMBERS.json --cpm WORKBOOK.xlsx \
        --immediate VB100480:2026-08-13:2026-11-26 --immediate ... --out docs/termination-examples.md --section11
"""
import argparse
import calendar
import json
import sys
from datetime import date
from decimal import Decimal, ROUND_HALF_UP
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "verify"))
import legal  # noqa: E402  (the separate calculator's mortality loader; not desk code)

FIG = json.loads((ROOT / "rules" / "figures.json").read_text())
RATES = json.loads((ROOT / "rules" / "rates-statcan.json").read_text())["series"]
T8517 = json.loads((ROOT / "rules" / "itr-8517.json").read_text())
PLAN = json.loads((ROOT / "plan" / "plan-data.json").read_text())
ENDS = [(Decimal("0"), Decimal("0")), (Decimal("0.015"), Decimal("0.015"))]
MIXED = [(Decimal("0"), Decimal("0.015")), (Decimal("0.015"), Decimal("0"))]


# ---------- dates (spec: complete months; first-of-month payment dates) ----------

def months(a, b):
    return (b.year - a.year) * 12 + (b.month - a.month) - (1 if b.day < a.day else 0)


def plus_months(d, n):
    y, m = divmod(d.month - 1 + n, 12)
    return date(d.year + y, m + 1, min(d.day, calendar.monthrange(d.year + y, m + 1)[1]))


def first_on_or_after(d):
    return d if d.day == 1 else plus_months(date(d.year, d.month, 1), 1)


def age_exact(dob, d):
    n = d.year - dob.year - (1 if (d.month, d.day) < (dob.month, dob.day) else 0)
    a, b = date(dob.year + n, dob.month, dob.day), date(dob.year + n + 1, dob.month, dob.day)
    return n + (d - a).days / (b - a).days


# ---------- spec sections 2, 3 ----------

def deferred(m, term):
    dob, joined = date.fromisoformat(m["dob"]), date.fromisoformat(m["joined"])
    S = months(joined, term)
    yrs = [term.year - 3, term.year - 2, term.year - 1]
    # plan 2.4 (R18, chosen 2026-11-26; these weights are the project's drafting, kept as drafted 2026-11-27): a year
    # weighs its months of membership (firsts of months on or after the joining date); three full years weigh 1/3
    # each, computed as before
    mo = [sum(1 for k in range(1, 13) if date(y, k, 1) >= joined) for y in yrs]
    if sum(mo) == 0:
        raise ValueError("plan 2.4 (R18): no month of membership in the FAE years")
    if mo == [12, 12, 12]:
        fae = sum(m["earnings"][str(y)] for y in yrs) / 3
        aym = sum(FIG["ympe"][str(y)] for y in yrs) / 3
    else:
        fae = sum(n * m["earnings"][str(y)] for n, y in zip(mo, yrs)) / sum(mo)
        aym = sum(n * FIG["ympe"][str(y)] for n, y in zip(mo, yrs)) / sum(mo)
    lower, upper = 0.013 * min(fae, aym), 0.020 * max(fae - aym, 0)
    P41 = S / 12 * (lower + upper)
    cap = S / 12 * FIG["db_limit"][str(term.year)]
    nrd = plus_months(date(dob.year + 65, dob.month, 1), 1)
    return {"dob": dob, "joined": joined, "S": S, "fae_years": yrs, "earnings": [m["earnings"][str(y)] for y in yrs],
            "fae": fae, "avg_ympe": aym, "lower": lower, "upper": upper, "P41": P41, "cap": cap,
            "P": min(P41, cap), "cap_binds": P41 > cap, "nrd": nrd}


def reduction_months(dob, S, C):
    age_m = months(dob, C)
    if age_m >= 744 or age_m + S >= 1020:
        return 0
    b62 = date(dob.year + 62, dob.month, dob.day)
    d85 = plus_months(dob, 1020 - S)
    return months(C, min(b62, d85))


def candidates(dob, val, nrd):
    c = max(first_on_or_after(date(dob.year + 55, dob.month, dob.day)), first_on_or_after(val))
    out = []
    while c <= nrd:
        out.append(c)
        c = plus_months(c, 1)
    return out


# ---------- spec section 5 ----------

def annualize(y):
    return (1 + Decimal(str(y)) / 200) ** 2 - 1


def r10(x):
    return max(x, Decimal(0)).quantize(Decimal("0.001"), rounding=ROUND_HALF_UP)


def rates_for(val):
    prev = date(val.year, val.month, 1)
    prev = plus_months(prev, -1)
    key = f"{prev.year}-{prev.month:02d}"
    i7, il = RATES["v122542"]["values"].get(key), RATES["v122544"]["values"].get(key)
    if i7 is None or il is None:
        raise SystemExit(f"rates for {key} are not published: the value cannot be computed (spec 5.1)")
    return key, i7, il, annualize(i7), annualize(il)


def corner(a7, aL, s1, s2):
    return r10(a7 + s1), r10(aL + Decimal("0.5") * (aL - a7) + s2)


def time_months(val, C):
    """Spec 5.2: (f, m) with T = f + m months from the valuation date to C."""
    v1 = first_on_or_after(val)
    return (v1 - val).days / calendar.monthrange(val.year, val.month)[1], months(v1, C)


def disc(T, r1, r2):
    return (1 + float(r1)) ** (-min(T, 120) / 12) * (1 + float(r2)) ** (-max(T - 120, 0) / 12)


class Valuer:
    def __init__(self, mort, m, d, val):
        self.mort, self.m, self.d, self.val = mort, m, d, val
        self.sex = {"M": "male", "F": "female"}[m["sex"]]
        self.sp = date.fromisoformat(m["spouse"]["dob"]) if m.get("spouse") else None
        self._surv = {}

    def surv(self, C):
        if C not in self._surv:
            end = max(date(self.d["dob"].year + 116, self.d["dob"].month, 1),
                      date(self.sp.year + 116, self.sp.month, 1) if self.sp else date(1, 1, 1))
            n = months(C, end) + 1
            px = legal.survival(self.mort, self.sex, self.d["dob"], C, n)
            py = legal.survival(self.mort, "blended", self.sp, C, n) if self.sp else None
            self._surv[C] = (px, py)
        return self._surv[C]

    def value(self, C, r1, r2):
        """Spec 5.6: V(C) and the form that gives it."""
        px, py = self.surv(C)
        f, mm = time_months(self.val, C)
        T0 = f + mm
        red = reduction_months(self.d["dob"], self.d["S"], C)
        monthly = self.d["P"] * (1 - 0.0025 * red) / 12
        g = sum(disc(T0 + k, r1, r2) * (1.0 if k < 60 else px[k]) for k in range(len(px)))
        fac = {"G060": g}
        if py is not None:
            fac["JS60"] = sum(disc(T0 + k, r1, r2) * (px[k] + 0.6 * (1 - px[k]) * py[k]) for k in range(len(px)))
        out = {k: monthly * v for k, v in fac.items()}
        form = max(out, key=out.get)
        return out[form], form, red, monthly, out, {"f": f, "m": mm, "factor": fac[form]}


def factor_8517(age):
    def f(a):
        if a < 50:
            return T8517["under_50"]
        if a >= 96:
            return T8517["96_or_over"]
        return T8517["factors"][str(a)]
    n = int(age)
    lo, hi = f(n), f(n + 1)
    return (lo + (age - n) * (hi - lo), True) if lo < hi else (lo, False)


def example(mort, m, term):
    d = deferred(m, term)
    val = term
    right_until = date(d["nrd"].year - 10, d["nrd"].month, d["nrd"].day)
    cands = candidates(d["dob"], val, d["nrd"])
    U = next(C for C in cands if reduction_months(d["dob"], d["S"], C) == 0)
    key, i7, il, a7, aL = rates_for(val)
    vr = Valuer(mort, m, d, val)
    corners = {}
    for s1, s2 in ENDS + MIXED:
        r1, r2 = corner(a7, aL, s1, s2)
        vals = {C: vr.value(C, r1, r2) for C in cands}
        N = vals[d["nrd"]][0]
        best = max(cands, key=lambda C: vals[C][0])
        trig = any(vals[C][0] > N for C in cands if C < d["nrd"])
        cv = 0.5 * vals[best][0] + 0.5 * vals[U][0] if trig else N
        corners[(float(s1), float(s2))] = {
            "r1": r1, "r2": r2, "N": N, "N_form": vals[d["nrd"]][1], "best": best, "V_best": vals[best][0],
            "best_red": vals[best][2], "best_monthly": vals[best][3], "best_form": vals[best][1],
            "V_U": vals[U][0], "U_form": vals[U][1], "triggered": trig, "cv": cv,
            "forms_at_best": vals[best][4],
            "V55": vals[cands[0]][0], "V55_red": vals[cands[0]][2],
            "detail": {name: (C, vals[C]) for name, C in (("NRD", d["nrd"]), ("first date", cands[0]), ("U", U))}}
    hi, lo = corners[(0.0, 0.0)]["cv"], corners[(0.015, 0.015)]["cv"]
    inside = all(lo - 1e-6 <= corners[k]["cv"] <= hi + 1e-6 for k in [(0.0, 0.015), (0.015, 0.0)])
    age_v = age_exact(d["dob"], val)
    B, interp = factor_8517(age_v)
    limit = d["P"] * B
    dos = PLAN["degree_of_solvency"]["value"]
    mpe = FIG["ympe"][str(term.year)]
    threshold = 0.2 * mpe
    refund = "yes" if hi < threshold else ("no" if lo >= threshold else "to be determined")
    return {"member": m, "term": term, "d": d, "right_until": right_until, "transfer_right": term <= right_until,
            "cands": (cands[0], cands[-1], len(cands)), "U": U, "rates": (key, i7, il, a7, aL),
            "corners": corners, "range": (lo, hi), "mixed_inside": inside, "age_v": age_v, "B": B,
            "interp": interp, "limit": limit, "dos": dos, "mpe": mpe, "threshold": threshold, "refund": refund}


def money(x):
    return f"{x:,.2f}"


def pct(x):
    return f"{float(x) * 100:.4f}%"


def render(e):
    m, d, c0, c1 = e["member"], e["d"], e["corners"][(0.0, 0.0)], e["corners"][(0.015, 0.015)]
    sp = m.get("spouse")
    key, i7, il, a7, aL = e["rates"]
    L = [f"## {m['member_no']} ({m['given']} {m['surname']}, FICTIONAL), termination date {e['term']}", "",
         f"Record: sex {m['sex']}, born {m['dob']}, joined {m['joined']}, "
         + (f"spouse born {sp['dob']}." if sp else "no spouse on record."), "",
         "| Step | Value | Rule |", "|---|---|---|",
         f"| Credited service S | {d['S']} complete months = {d['S'] / 12:.4f} years | plan 2.2, 9.1 |",
         f"| FAE years and earnings | {', '.join(f'{y}: {money(x)}' for y, x in zip(d['fae_years'], d['earnings']))} | plan 2.4 |",
         f"| FAE | {money(d['fae'])} | plan 2.4 |",
         f"| Average YMPE | {money(d['avg_ympe'])} | plan 2.5 |",
         f"| Accrual a year | 1.3% × {money(min(d['fae'], d['avg_ympe']))} + 2.0% × {money(max(d['fae'] - d['avg_ympe'], 0))} = {money(d['lower'] + d['upper'])} | plan 4.1 |",
         f"| Section 4 pension | {money(d['P41'])} a year | plan 4.1 |",
         f"| s. 8504 cap (termination year) | {money(d['cap'])}; binds: {'yes' if d['cap_binds'] else 'no'} | plan 4.2; R9 |",
         f"| Deferred pension P | {money(d['P'])} a year ({money(d['P'] / 12)} a month) from {d['nrd']} | Act s. 69; plan 9.2 |",
         f"| Transfer right | termination date on or before {e['right_until']}: {'yes' if e['transfer_right'] else 'no'} | Act s. 99; R3 |",
         f"| Commencement dates searched | {e['cands'][0]} to {e['cands'][1]} ({e['cands'][2]} first-of-month dates) | plan 9.3 |",
         f"| Earliest unreduced date U | {e['U']} | plan 5.2, 9.3 |",
         f"| Rates month | {key}: i7 {i7}%, iL {il}% reported; annualized {pct(a7)}, {pct(aL)} | SOP 3540.02, .05 |"]
    for name, c in (("(0, 0)", c0), ("(1.5%, 1.5%)", c1)):
        L += [f"| Rates at {name} | first 10 years {pct(c['r1'])}, after {pct(c['r2'])} | SOP 3540.09, .14 |"]
        for what, (C, v) in c["detail"].items():
            x = v[5]
            L.append(f"| V({what}) at {name}: inputs | start {C}; T to start = {x['f']:.4f} + {x['m']} = {x['f'] + x['m']:.4f} months; "
                     f"reduction {v[2]} months; {money(v[3])} a month; value of 1 a month in the {v[1]} form {x['factor']:.6f}; "
                     f"{money(v[3])} × {x['factor']:.6f} = {money(v[0])} | spec 5.2 to 5.6 |")
        L += [
              f"| V(NRD) at {name} | {money(c['N'])} ({c['N_form']}) | spec 5.6 |",
              f"| V at the first date {e['cands'][0]} at {name} | {money(c['V55'])} (reduction {c['V55_red']} months) | spec 5.6 |",
              f"| Highest-value date at {name} | {c['best']}: {money(c['V_best'])} ({c['best_form']}; reduction {c['best_red']} months, {money(c['best_monthly'])} a month) | SOP 3530.06 |",
              f"| V(U) at {name} | {money(c['V_U'])} ({c['U_form']}) | SOP 3530.06 |",
              f"| 3530.06 applies at {name} | {'yes' if c['triggered'] else 'no'}: some early date is worth more than V(NRD) | SOP 3530.06 |",
              f"| Commuted value at {name} | " + (f"0.5 × {money(c['V_best'])} + 0.5 × {money(c['V_U'])} = **{money(c['cv'])}**" if c['triggered'] else f"**{money(c['cv'])}**") + " | spec 5.7 |"]
    lo, hi = e["range"]
    mx = [e["corners"][k]["cv"] for k in [(0.0, 0.015), (0.015, 0.0)]]
    L += [f"| Mixed corners (0, 1.5%), (1.5%, 0) | {money(mx[0])}, {money(mx[1])}; inside the range: {'yes' if e['mixed_inside'] else 'NO'} | spec 6 |",
          f"| **Value range** | **{money(lo)} to {money(hi)}** | spec 6 |",
          f"| Degree of solvency (FICTIONAL) | {e['dos']:.0%}: first payment {money(lo * min(1, e['dos']))} to {money(hi * min(1, e['dos']))}; balance {money(lo * (1 - min(1, e['dos'])))} to {money(hi * (1 - min(1, e['dos'])))} | Act s. 143; plan 9.8 (period of Act s. 146) |",
          f"| s. 8517 age and factor B | age {e['age_v']:.4f} at the valuation date; B = {e['B']:.4f}{' (interpolated)' if e['interp'] else ''} | ITR s. 8517(1); R6 |",
          f"| s. 8517 limit A × B | {money(d['P'])} × {e['B']:.4f} = {money(e['limit'])} | ITR s. 8517; R5 |",
          f"| Paid in cash above the limit | {money(max(0, lo - e['limit']))} at the low end, {money(max(0, hi - e['limit']))} at the high end | R7 |",
          f"| s. 66 refund test | 20% × MPE {money(e['mpe'])} = {money(e['threshold'])}; right to a refund: {e['refund']} | Act s. 66; R8 |", ""]
    return "\n".join(L)


SECTION11 = "## Section 11: past the transfer cutoff"


def half_up(x):
    """A Fraction to the cent, half up, once."""
    n = x * 100
    return Decimal((n.numerator * 2 + n.denominator) // (2 * n.denominator)) / 100


def render_section11(ms, cases):
    import fractions
    import termination as calculator      # verify/termination.py: the separate calculator (not desk code)
    L = [SECTION11, "",
         "FICTIONAL plan and members. Not actuarial advice. Every figure below is the separate calculator's "
         "(`verify/termination.py`, `expected_termination`, on the generated member's record and the request shown), "
         "laid out by `tools/termination_examples.py` as the r. 6 s. 58(5) statement of `docs/termination.md` section 11 "
         "must show it. The author chose to keep section 11, Readings R11 to R15 and the four drafted examples as "
         "drafted on 2026-11-26 and chose plan 9.3 (R17: a pension starts after the day the request is received) and "
         "plan 2.4 (R18: only salary paid while a member counts) from the project's options the same day; the figures "
         "below were then computed again under those choices. The monthly amount is the calculator's exact annual amount divided by 12, rounded half up once.", "",
         "Command: `python3 tools/termination_examples.py --members <generated members> --cpm <CIA workbook> "
         + " ".join(f"--immediate {c}" for c in cases) + " --out docs/termination-examples.md --section11`", ""]
    for c in cases:
        no, last, received = c.split(":")
        m = ms[no]
        o = calculator.expected_termination({k: m[k] for k in ("dob", "joined", "earnings", "spouse", "sex")}, last,
                                            {"termination_date": last, "received": received, "record_last_day": last,
                                             "channel": "email"})
        opts = o["options"]
        sp = m.get("spouse")
        L += [f"### {no} ({m['given']} {m['surname']}, FICTIONAL), last day {last}, request received {received}", "",
              f"Record: sex {m['sex']}, born {m['dob']}, joined {m['joined']}, "
              + (f"spouse born {sp['dob']}." if sp else "no spouse on record."), "",
              "| Step | Value | Rule |", "|---|---|---|",
              f"| Credited service S | {o['service_months']} complete months | plan 2.2, 9.1 |",
              f"| FAE ({', '.join(map(str, o['fae_years']))}) / average YMPE | {money(float(o['fae']))} / {money(float(o['average_ympe']))}"
              + (" (months of membership " + "/".join(str(o["fae_months"][str(y)]) for y in o["fae_years"])
                 + ": each year weighs its months, R18) | plan 2.4, 2.5; R18 |"
                 if any(o["fae_months"][str(y)] != 12 for y in o["fae_years"]) else " | plan 2.4, 2.5 |"),
              f"| Deferred pension P | {money(float(o['deferred_annual_cents']))} a year (s. 8504 limit {money(float(o['s8504_limit']))}, binds: {'yes' if o['s8504_binds'] else 'no'}) | plan 4.1, 4.2, 9.2 |",
              f"| Normal retirement date NRD; transfer cutoff | {o['normal_retirement_date']}; {o['transfer_cutoff']} | plan 2.1; Act s. 99, R3 |",
              f"| Transfer right | {'yes' if o['transfer_right'] else 'no'}: the last day is after the cutoff | Act s. 99 |"]
        if not opts:
            L += [f"| Start options | none: no first of a month after the last day and the day received up to NRD; a postponed pension, referred (plan 7.1) | plan 7.1, 9.3 |", ""]
            continue
        e = opts[0]
        exact = fractions.Fraction(Decimal(e["annual"]))
        L += [f"| Start options | {len(opts)}: every first of a month after both {last} and {received}, from {e['commencement']} to {opts[-1]['commencement']} | plan 5.1, 9.3; R11, R15, R17 |",
              f"| 58(5)(a): earliest start E | {e['commencement']} | r. 6 s. 58(5)(a); plan 9.3 |",
              f"| 58(5)(b): the pension at E | {money(float(e['annual_cents']))} a year ({money(half_up(exact / 12))} a month), reduction {e['reduction_months']} months × 0.25% = {float(e['reduction']) * 100:.2f}% (age {e['age_months']} months, points {e['points_months']} months at E) | plan 5.2, 5.3, 9.3 |",
              f"| Earliest unreduced date U; earliest unreduced start offered | {o['earliest_unreduced']}; {max(o['earliest_unreduced'], e['commencement'])} | plan 5.2, 9.3 |"]
        uo = max(o["earliest_unreduced"], e["commencement"])
        shown = {0, len(opts) - 1} | {i for i, x in enumerate(opts) if x["commencement"] == uo}
        for i in sorted(shown | {1} if len(opts) > 2 else shown):
            x = opts[i]
            L.append(f"| 58(5)(c): start {x['commencement']} | reduction {x['reduction_months']} months: {money(float(x['annual_cents']))} a year | plan 5.3 |")
        L += [f"| 58(5)(c): form | {'joint and survivor, 60% to the spouse, unreduced (6.1); the spouse may waive the survivor pension (Act s. 88.1; R12)' if sp else 'life pension guaranteed for 60 months (6.2)'} | plan 6 |",
              "| 58(5)(d), (f) | none: no member contributions | plan 3.1 |",
              "| 58(5)(g); other 58(5)(b) adjustments | not held by the old system: the reviewer confirms none applies | section 11 |",
              "| 58(2), the refund | not computed past the cutoff (R14): the committee tells the member | Act s. 66; R14 |",
              f"| s. 113 statement due | {o['statement_due']} (received + 60 days) | Act s. 113 |", ""]
    return "\n".join(L) + "\n"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--members", required=True)
    ap.add_argument("--cpm", required=True)
    ap.add_argument("--case", action="append", default=[], help="MEMBER_NO:YYYY-MM-DD (termination date)")
    ap.add_argument("--immediate", action="append", default=[],
                    help="MEMBER_NO:LAST_DAY:RECEIVED, a member past the transfer cutoff (section 11)")
    ap.add_argument("--section11", action="store_true", help="replace only the page's Section 11 part")
    ap.add_argument("--out", required=True)
    ap.add_argument("--json")
    a = ap.parse_args()
    legal.check_cpm_sha256(Path(a.cpm))
    mort = legal.load_cpm(Path(a.cpm))
    ms = {m["member_no"]: m for m in json.loads(Path(a.members).read_text())["members"]}
    if a.section11:
        page = Path(a.out).read_text()
        page = page.split(SECTION11)[0].rstrip("\n") + "\n\n"          # the part above is kept as is
        Path(a.out).write_text(page + render_section11(ms, a.immediate))
        return
    ex = []
    for c in a.case:
        no, t = c.split(":")
        ex.append(example(mort, ms[no], date.fromisoformat(t)))
    head = ["# Termination: worked examples (DRAFT, the project's)", "",
            "FICTIONAL plan and members. Not actuarial advice. Computed by `tools/termination_examples.py` from "
            "`docs/termination.md`, separately from the spike's desk code (branch `spike/termination`, never merged); "
            "the same session wrote both from the same page, so agreement between them shows the code follows the "
            "page, not that the page is right. The page's readings (R1 to R10) are the project's; no person "
            "checked these figures. Figures are shown rounded; each product is computed from the unrounded figures.", "",
            "Command: `python3 tools/termination_examples.py --members <generated members> --cpm <CIA workbook> "
            + " ".join(f"--case {c}" for c in a.case) + " --out docs/termination-examples.md`", ""]
    Path(a.out).write_text("\n".join(head) + "\n" + "\n".join(render(e) for e in ex))
    if a.json:
        Path(a.json).write_text(json.dumps([{"member_no": e["member"]["member_no"], "termination_date": str(e["term"]),
                                             "P": e["d"]["P"], "U": str(e["U"]), "low": e["range"][0], "high": e["range"][1],
                                             "corners": {f"{k[0]},{k[1]}": v["cv"] for k, v in e["corners"].items()},
                                             "N": {f"{k[0]},{k[1]}": v["N"] for k, v in e["corners"].items()},
                                             "limit_8517": e["limit"], "refund": e["refund"]} for e in ex], indent=1))


if __name__ == "__main__":
    main()
