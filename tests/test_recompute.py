"""The year-end recompute of an estimated retirement pension (plan 2.4, R30; readings R31 to R36, chosen by the author from the project's proposals on 2026-12-01;
docs/worked-examples.md, "Year-end recompute").

- The generator: members 1 to 500 exactly as before, and the payroll's year-end file (FICTIONAL).
- The desk against the separate calculator (verify/year_end.py) on a spread of generated cases, each counted again
  after the first of the next month, with every branch of the s. 163.1 limit; the same comparison failing on six
  mutants of the desk and one of the calculator.
- The s. 163.1 limit by hand, each branch, cut to the cent.
- The desk's case: opened once, waiting for the final figure, confirmed, sent to the reviewer, the alert, the
  reconciliation, the clock; each reading changed in its one place.
- The old system's year-end screens.
Needs no CIA workbook: the spread leaves the legal checks out (they are tested in test_statutes.py and run in the
desk's own flow tests below, which skip their outcome when the workbook is absent)."""
import hashlib
import http.cookiejar
import io
import json
import os
import subprocess
import sys
import tempfile
import threading
import types
import unittest
import urllib.parse
import urllib.request
from datetime import date, datetime, timezone
from decimal import Decimal
from html.parser import HTMLParser
from unittest import mock

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
os.environ.setdefault("FIGURES", os.path.join(ROOT, "rules", "figures.json"))
os.environ.setdefault("RULES", os.path.join(ROOT, "rules"))
os.environ.setdefault("PLAN_DATA", os.path.join(ROOT, "plan", "plan-data.json"))
sys.path.insert(0, os.path.join(ROOT, "services", "desk"))
sys.path.append(os.path.join(ROOT, "verify"))      # last: verify/ has its own termination.py and election.py
import calc  # noqa: E402
import readings  # noqa: E402
import recompute as desk_recompute  # noqa: E402
import importlib.util  # noqa: E402

_spec = importlib.util.spec_from_file_location("verify_year_end", os.path.join(ROOT, "verify", "year_end.py"))
verify = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(verify)

# sha256 of members/generate.py's output at 86e79c9 (before the year-end file), seed 20261125, 500 members
MEMBERS_SHA256 = "e4a99c6135588ad4684861f40e7031a52f70f3ec1e9ef550462de20fe2a6bcd0"
MEMBERS_800_SHA256 = "3834ab918419215c6d7d4237709e336e35cbdf9b586798226269c450af6aac09"   # members 1-800, version 2.4
MEMBERS_1600_SHA256 = "4c6937cd0a0b83635b5d1ea3a66c9f57f809576dfe073c8c4bfd33ee1bd76dfe"  # members 1-1600, version 2.5
_GEN = {}


def generated():
    if not _GEN:
        with tempfile.TemporaryDirectory() as d:
            out = os.path.join(d, "m.json")
            subprocess.run([sys.executable, "-I", os.path.join(ROOT, "members", "generate.py"), "--out", out], check=True)
            with open(out, encoding="utf-8") as f:
                _GEN["raw"] = json.load(f)
    return _GEN["raw"]


def members():
    return {m["member_no"]: m for m in generated()["members"]}


def payroll():
    return generated()["payroll_year_end"]["members"]


class Generator(unittest.TestCase):
    def test_members_unchanged(self):
        """Members 1 to 500 are byte-for-byte what the generator gave before the year-end file was added."""
        g = dict(generated())
        g.pop("payroll_year_end")
        g.pop("benefit_records")                     # the old system's register, added in version 2.6 (its own streams)
        g["members"] = g["members"][:500]            # 501-800 were added in version 2.4 (term_heldout3's pool)
        blob = json.dumps(g, ensure_ascii=False, indent=1).encode()
        self.assertEqual(hashlib.sha256(blob).hexdigest(), MEMBERS_SHA256)
        # 801-1600 were added in version 2.5 (term_ask's pool): 1-800 are what version 2.4 generated
        g["members"] = generated()["members"][:800]
        blob = json.dumps(g, ensure_ascii=False, indent=1).encode()
        self.assertEqual(hashlib.sha256(blob).hexdigest(), MEMBERS_800_SHA256)
        # 1601-2400 were added in version 2.6 (term_heldout4's pool): 1-1600 are what version 2.5 generated
        g["members"] = generated()["members"][:1600]
        blob = json.dumps(g, ensure_ascii=False, indent=1).encode()
        self.assertEqual(hashlib.sha256(blob).hexdigest(), MEMBERS_1600_SHA256)

    def test_year_end_file(self):
        """Every kind is there: paid the rate, more (a raise paid back), less (unpaid leave), a bonus beside an
        unchanged base salary, and members missing from the file."""
        p, ms = generated()["payroll_year_end"], members()
        self.assertTrue(p["_fictional"].startswith("FICTIONAL"))
        self.assertEqual((p["year"], p["last_pay"]), (2026, "2026-12-24"))
        kinds = {"same": 0, "higher": 0, "lower": 0, "bonus": 0, "missing": 0}
        for no, m in ms.items():
            r = p["members"].get(no)
            if r is None:
                kinds["missing"] += 1
                continue
            d = Decimal(str(r["base_paid"])) - Decimal(str(m["earnings"]["2026"]))
            kinds["same" if d == 0 else "higher" if d > 0 else "lower"] += 1
            if r["bonus"]:
                kinds["bonus"] += 1
                self.assertEqual(d, 0, f"{no}: a bonus is paid outside base salary (plan 2.3)")
        self.assertTrue(all(kinds.values()), kinds)


# ---------- the desk's recompute, called as the desk calls it ----------

def original(m, ret, received=date(2026, 11, 20)):
    """A sent retirement case for member m: its calculation as the desk made it, with the estimated years."""
    k, _ = calc.calculate(m, ret)
    k["estimated_years"] = [y for y in k["fae_years"] if y >= received.year]
    return {"id": 1, "state": "sent", "member": m, "calc": k, "legacy_no": "R-000001", "ref": "ST-0000000000000001"}


def now_member(m, final, bonus=0.0, mark=True):
    """The record read at the recompute: the year closed in the old system (F8 shows the base salary paid; F10 the
    final mark, the bonus apart)."""
    if final is None:
        return dict(m, year_end={})
    return dict(m, earnings=dict(m["earnings"], **{"2026": final}),
                year_end={"2026": {"base_paid": final, "bonus": bonus, "last_pay": "2026-12-24", "final": True}}
                if mark else {})


def desk_side(m, ret, entry, day):
    """recompute.assess as the desk calls it, the legal checks left out (they do not change the amounts)."""
    return desk_side_years(m, ret, {"2026": entry}, day)


def desk_side_years(m, ret, finals, day, received=date(2026, 11, 20), mark=True):
    """The same for any estimated years: finals {"YYYY": {"base_paid", "bonus"}}; the statement's request received
    on `received` (its year and later FAE years are the estimate, R30); mark False: the old system's earnings screen
    shows the figures but the year-end screen has no final mark (R31 "fixed_date")."""
    orig = original(m, ret, received)
    now = dict(m, earnings=dict(m["earnings"], **{y: f["base_paid"] for y, f in finals.items()}),
               year_end={y: {"base_paid": f["base_paid"], "bonus": f.get("bonus", 0.0), "last_pay": f"{y}-12-24",
                             "final": True} for y, f in finals.items()} if mark else {})
    x = {"request_type": "recompute", "purpose": "recompute", "case_ref": orig["ref"]}
    ctx = {"original": orig, "mailed": received}
    with mock.patch.object(calc, "legal_checks", lambda *a: []):
        return desk_recompute.assess(x, now, day, [], ctx)


RETS, DAYS = (date(2027, 1, 1), date(2027, 6, 1)), (date(2027, 1, 20), date(2027, 8, 31))
# A long unpaid leave (base salary paid: 15% of the rate) counted late, so that the s. 163.1 limit's three branches
# all occur: 25% of the payment, 1/12 of the debt, and the 50% cap. Invented here from the generated rate, on the
# first 120 members in the payroll file (the mutant tests' spread).
LONG_LEAVE, LATE_DAYS = Decimal("0.15"), (date(2027, 12, 31), date(2028, 8, 31))
TWO_YEARS_RECEIVED = date(2025, 11, 20)        # a request in 2025: both 2025 and 2026 are estimated (R30)
FACTORS_2025 = (Decimal("1"), Decimal("0.96"), Decimal("1.03"), Decimal("0.90"), Decimal("0.85"))
NUDGES = (Decimal("0.06"), Decimal("0.12"), Decimal("0.18"))  # a few cents: the annual moves, the monthly may not


def cents(x):
    return float(Decimal(x).quantize(Decimal("0.01")))


def varied_day(i):
    """A recompute day of its own for the i-th member: 2027-01-01 plus 0 to 599 days."""
    return date.fromordinal(date(2027, 1, 1).toordinal() + (i * 37) % 600)


def recount_gap(i):
    """Days from the recompute to the approval or mailing: 1 to 75, so some cross the first of a month and some not."""
    return 1 + (i * 7) % 75


def scenarios(i, m, entry):
    """The cases compared for the i-th member in the payroll file: (name, retirement dates, finals, received, days,
    reading of R31). Beyond the payroll file's own figure (every member): a long unpaid leave counted late (members
    0-119); two estimated years and a pension that started before 2027 (120-239); a base salary a few cents above
    the rate, so the annual changes while the monthly may not (240-359); R31 "fixed_date" (360-479)."""
    yield "payroll", RETS, {"2026": entry}, date(2026, 11, 20), DAYS + (varied_day(i),), "final_mark"
    rate = Decimal(str(m["earnings"]["2026"]))
    if i < 120:
        yield "long_leave", RETS, {"2026": {"base_paid": cents(rate * LONG_LEAVE), "bonus": 0.0}}, \
            date(2026, 11, 20), LATE_DAYS, "final_mark"
    elif i < 240:
        y25 = {"base_paid": cents(Decimal(str(m["earnings"]["2025"])) * FACTORS_2025[i % 5]), "bonus": 0.0}
        yield "two_years", (date(2027, 1, 1),), {"2025": y25, "2026": entry}, TWO_YEARS_RECEIVED, \
            (varied_day(i),), "final_mark"
        yield "before_2027", (date(2026, 12, 1), date(2026, 6, 1)), {"2025": y25}, TWO_YEARS_RECEIVED, \
            (date(2026, 1, 20), date(2027, 1, 20)), "final_mark"
    elif i < 360:
        for nudge in NUDGES:
            yield "annual_only", RETS, {"2026": {"base_paid": float(rate + nudge), "bonus": 0.0}}, \
                date(2026, 11, 20), DAYS, "final_mark"
    elif i < 480:
        yield "fixed_date", RETS, {"2026": entry}, date(2026, 11, 20), \
            (date(2027, 1, 31), max(varied_day(i), date(2027, 1, 31))), "fixed_date"


def branch(v):
    """Which part of s. 163.1's limit the separate calculator's offset took."""
    p, per = Decimal(v["revised_monthly"]), Decimal(v["offset"]["per_payment"])
    cut = lambda x: x.quantize(Decimal("0.01"), rounding="ROUND_DOWN")       # noqa: E731
    return "cap" if per == cut(p / 2) else "share" if per == cut(p / 4) else "twelfth"


def compare(limit=None):
    """Desk and separate calculator on every generated member in the payroll file (`scenarios`), each case compared as
    assessed and counted again a few days later (the approval or the mailing: `recompute.recount`).
    Returns (cases, differences, counts)."""
    cases, diffs = 0, []
    counts = dict.fromkeys(("changed", "lower", "higher", "unchanged", "arrears", "offset", "before_start", "share",
                            "twelfth", "cap", "annual_only_changed", "count_moved", "year_boundary"), 0)
    i = 0
    for no, m in list(members().items())[:limit]:
        entry = payroll().get(no)
        if entry is None:
            continue
        for name, rets, finals, received, days, closed_by in scenarios(i, m, entry):
            for ret in rets:
                for day in days:
                    with mock.patch.object(readings, "YEAR_CLOSED_BY", closed_by):
                        _, _, k0 = desk_side_years(m, ret, finals, day, received, mark=closed_by == "final_mark")
                    for count in (day, date.fromordinal(day.toordinal() + recount_gap(i))):
                        v = verify.expected_recompute(m, ret.isoformat(), finals, day.isoformat(), count.isoformat())
                        if not v["eligible"]:
                            continue
                        cases += 1
                        counts[name] = counts.get(name, 0) + 1
                        if k0.get("monthly") is None:
                            diffs.append((no, name, ret, day, count, "the desk gave no amount", k0.get("stops")))
                            continue
                        k = desk_recompute.recount(k0, count)
                        got = {"estimate_monthly": k["original"]["monthly"], "revised_monthly": k["monthly"],
                               "revised_annual": k["annual"], "changed": k["changed"], "direction": k["direction"],
                               "monthly_difference": k["monthly_difference"],
                               "payments_at_estimate": k["payments_at_estimate"], "adjustment": k["adjustment"],
                               "offset": k["offset"]}
                        want = {"estimate_monthly": float(v["estimate_monthly"]),
                                "revised_monthly": float(v["revised_monthly"]),
                                "revised_annual": float(v["revised_annual"]), "changed": v["changed"],
                                "direction": v["direction"], "monthly_difference": float(v["monthly_difference"]),
                                "payments_at_estimate": v["payments_at_estimate"], "adjustment": float(v["adjustment"]),
                                "offset": None if v["offset"] is None else {
                                    "per_payment": float(v["offset"]["per_payment"]),
                                    "payments": v["offset"]["payments"], "last": float(v["offset"]["last"])}}
                        if got != want:
                            diffs.append((no, name, ret, day, count,
                                          {f: (got[f], want[f]) for f in got if got[f] != want[f]}))
                        counts["changed" if v["changed"] else "unchanged"] += 1
                        if v["changed"]:
                            counts[v["direction"]] += 1
                            counts["arrears" if Decimal(v["adjustment"]) > 0 else "offset" if v["offset"] else
                                   "before_start"] += 1
                            if Decimal(v["monthly_difference"]) == 0:
                                counts["annual_only_changed"] += 1
                        if v["offset"]:
                            counts[branch(v)] += 1
                        if count != day and k["payments_at_estimate"] != k0["payments_at_estimate"]:
                            counts["count_moved"] += 1
                        if ret.year < count.year and k["payments_at_estimate"]:
                            counts["year_boundary"] += 1
        i += 1
    return cases, diffs, counts


class AgreesWithTheSeparateCalculator(unittest.TestCase):
    def test_agree(self):
        cases, diffs, counts = compare()
        print(f"\nrecompute agreement: {cases} cases, {len(diffs)} differences, {counts}", file=sys.stderr)
        self.assertEqual(diffs[:5], [])
        self.assertGreater(cases, 1000)
        for k in ("lower", "higher", "unchanged", "arrears", "offset", "before_start"):
            self.assertGreater(counts[k], 20, k)
        for k in ("share", "twelfth", "cap"):                                   # every branch of s. 163.1's limit
            self.assertGreater(counts[k], 10, k)
        for k in ("long_leave", "two_years", "before_2027", "annual_only", "fixed_date", "count_moved",
                  "year_boundary"):                                             # every part of the spread ran
            self.assertGreater(counts.get(k, 0), 20, k)
        self.assertGreater(counts["annual_only_changed"], 0)                    # R35: the annual alone moved

    def offset_mutant(self, limit_of):
        """The desk's offset with its limit computed by limit_of(owed, payment) instead."""
        def mutant(owed, payment):
            limit = limit_of(owed, payment).quantize(Decimal("0.01"), rounding="ROUND_FLOOR")
            n = (owed / limit).to_integral_value(rounding="ROUND_CEILING")
            return {"per_payment": float(limit), "payments": int(n), "last": float(owed - limit * (n - 1))}
        with mock.patch.object(desk_recompute, "offset", mutant):
            return compare(limit=120)[1]

    def test_a_desk_without_the_half_cap_disagrees(self):
        """Mutant (the review's Z1): 1/12 of the debt taken even above 50% of the payment."""
        diffs = self.offset_mutant(lambda owed, p: max(p * Decimal("0.25"), owed / 12))
        self.assertGreater(len(diffs), 10, "the comparison must fail on this mutant")

    def test_a_desk_without_the_twelfth_disagrees(self):
        """Mutant (the review's Z2): always 25% of the payment, never 1/12 of the debt."""
        diffs = self.offset_mutant(lambda owed, p: p * Decimal("0.25"))
        self.assertGreater(len(diffs), 10, "the comparison must fail on this mutant")

    def test_a_desk_that_rounds_the_limit_up_disagrees(self):
        """Mutant (L1): the limit rounded half up can pass the Act's ceiling by half a cent."""
        real = desk_recompute.offset

        def mutant(owed, payment):
            exact = max(payment * Decimal("0.25"), min(owed / 12, payment * Decimal("0.50")))
            up = exact.quantize(Decimal("0.01"), rounding="ROUND_HALF_UP")
            o = real(owed, payment)
            if o and Decimal(str(o["per_payment"])) != up:
                n = (owed / up).to_integral_value(rounding="ROUND_CEILING")
                o = {"per_payment": float(up), "payments": int(n), "last": float(owed - up * (n - 1))}
            return o
        with mock.patch.object(desk_recompute, "offset", mutant):
            diffs = compare(limit=120)[1]
        self.assertGreater(len(diffs), 3, "the comparison must fail on this mutant")

    def test_a_desk_that_never_counts_again_disagrees(self):
        """Mutant (M1): the payments stay counted to the recompute day, whatever the approval or mailing day."""
        real = desk_recompute.recount
        with mock.patch.object(desk_recompute, "recount",
                               lambda k, day: k if "payments_through" in k else real(k, day)):
            diffs = compare(limit=120)[1]
        self.assertGreater(len(diffs), 10, "the comparison must fail on this mutant")

    def test_a_desk_that_keeps_the_estimate_disagrees(self):
        """Mutant: the desk recomputes with the 2026 salary on record (the estimate), never the final figure."""
        real, ms = calc.calculate, members()

        def mutant(member, ret):
            rate = ms[member["member_no"]]["earnings"]["2026"]
            return real(dict(member, earnings=dict(member["earnings"], **{"2026": rate})), ret)
        with mock.patch.object(calc, "calculate", mutant):
            cases, diffs, _ = compare(limit=120)
        self.assertGreater(len(diffs), 10, "the comparison must fail on this mutant")

    def test_a_desk_that_counts_the_bonus_disagrees(self):
        """Mutant: the desk adds the bonus to the base salary paid (plan 2.3 says it does not count)."""
        real = desk_recompute.finals_of

        def mutant(member, years):
            out, missing = real(member, years)
            return {y: dict(f, base_paid=f["base_paid"] + (f.get("bonus") or 0)) for y, f in out.items()}, missing
        with mock.patch.object(desk_recompute, "finals_of", mutant):
            cases, diffs, _ = compare(limit=120)
        self.assertGreater(len(diffs), 10, "the comparison must fail on this mutant")

    def test_a_calculator_that_counts_from_the_next_month_disagrees(self):
        """Mutant on the calculator's side: payments counted from the month after the retirement date."""
        real = verify.payments
        with mock.patch.object(verify, "payments", lambda start, day: max(0, real(start, day) - 1)):
            cases, diffs, _ = compare(limit=120)
        self.assertGreater(len(diffs), 10)


class HandWorked(unittest.TestCase):
    """docs/worked-examples.md, "Year-end recompute", example R: an invented member, born 1962-01-15, joined
    1990-01-01, retiring 2027-01-01 (444 months, 64 years 11 months: unreduced), earnings 60,000 (2024), 62,000
    (2025) and the 2026 salary on record 64,000; the year-end file says 61,000 paid. FAE 62,000 -> 61,000, both below
    the Average YMPE 71,466.67, so 444/12 x 1.3% x FAE: 29,822.00 -> 29,341.00 a year, 2,485.17 -> 2,445.08 a month.
    Recomputed on 2027-01-20, one payment was made at the estimate: 40.09 overpaid, recovered within s. 163.1 by one
    reduction of 40.09 (the limit, 25% of 2,445.08, is 611.27)."""
    M = {"member_no": "VB1", "surname": "Roy", "dob": "1962-01-15", "joined": "1990-01-01", "sex": "F", "spouse": None,
         "email": "a@b.test", "lang": "en", "given": "Annie",
         "earnings": {"2024": 60000.0, "2025": 62000.0, "2026": 64000.0}}

    def test_desk(self):
        route, reasons, k = desk_side(self.M, date(2027, 1, 1), {"base_paid": 61000.0, "bonus": 0.0}, date(2027, 1, 20))
        self.assertEqual((k["original"]["monthly"], k["original"]["annual"]), (2485.17, 29822.0))
        self.assertEqual((k["monthly"], k["annual"]), (2445.08, 29341.0))
        self.assertEqual((k["changed"], k["direction"], k["monthly_difference"]), (True, "lower", -40.09))
        self.assertEqual((k["payments_at_estimate"], k["adjustment"]), (1, -40.09))
        self.assertEqual(k["offset"], {"per_payment": 611.27, "payments": 1, "last": 40.09})
        self.assertEqual(route, "review")                                    # R34: a lower amount
        self.assertTrue(any("lower amount" in r and "2,445.08" in r and "2,485.17" in r for r in reasons), reasons)

    def test_calculator(self):
        v = verify.expected_recompute(self.M, "2027-01-01", {"2026": {"base_paid": 61000.0, "bonus": 0.0}}, "2027-01-20")
        self.assertEqual((v["estimate_monthly"], v["revised_monthly"], v["adjustment"]), ("2485.17", "2445.08", "-40.09"))
        self.assertEqual(v["offset"], {"per_payment": "611.27", "payments": 1, "last": "40.09"})


class Offset(unittest.TestCase):
    """Act s. 163.1 on the desk: the greater of 25% of the payment and 1/12 of the debt, at most 50% of the payment,
    cut to the cent (a ceiling is never rounded up). The same cases as verify/test_year_end.py, by hand."""

    def off(self, owed, payment):
        return desk_recompute.offset(Decimal(owed), Decimal(payment))

    def test_a_quarter_of_the_payment(self):
        # 1,200 owed, payments of 3,000: max(750, min(100, 1,500)) = 750; 750 + 450
        self.assertEqual(self.off("1200", "3000"), {"per_payment": 750.0, "payments": 2, "last": 450.0})

    def test_a_twelfth_between_the_two(self):
        # 4,800 owed, payments of 1,000: max(250, min(400, 500)) = 400; 12 payments of 400
        self.assertEqual(self.off("4800", "1000"), {"per_payment": 400.0, "payments": 12, "last": 400.0})

    def test_capped_at_half_the_payment(self):
        # 24,000 owed, payments of 1,000: max(250, min(2,000, 500)) = 500; 48 payments of 500
        self.assertEqual(self.off("24000", "1000"), {"per_payment": 500.0, "payments": 48, "last": 500.0})

    def test_a_twelfth_cut_to_the_cent(self):
        # 4,000 owed, payments of 1,000: 1/12 = 333.333...; cut to 333.33; 12 x 333.33 = 3,999.96, a 13th of 0.04
        self.assertEqual(self.off("4000", "1000"), {"per_payment": 333.33, "payments": 13, "last": 0.04})

    def test_the_ceiling_is_never_passed(self):
        # payment 2,517.95: 25% = 629.4875; rounded half up it would be 629.49, above the limit the Act allows
        self.assertEqual(self.off("100", "2517.95"), {"per_payment": 629.48, "payments": 1, "last": 100.0})


class Section1631ByHand(unittest.TestCase):
    """Act s. 163.1, worked by hand here and checked against both sides: the desk (`recompute.offset`) and the separate
    calculator (`verify/year_end.offset`, written from the Act's text in its own words, in whole cents).

    1. Payment 2,517.95, owed 1,000.00. A quarter: 629.4875, at most 629.48 (a part of a cent is never kept). A
       twelfth: 83.33, under half (1,258.97). The larger: 629.48. 1,000.00 - 629.48 = 370.52: two payments.
    2. Payment 1,234.56, owed 9,000.00. A quarter: 308.64. A twelfth: 750.00, above half (617.28), so 617.28. The
       larger: 617.28. 14 x 617.28 = 8,641.92; 9,000.00 - 8,641.92 = 358.08: fifteen payments.
    3. Payment 2,000.00, owed 7,000.00. A quarter: 500.00. A twelfth: 583.333..., at most 583.33, under half
       (1,000.00). The larger: 583.33. 12 x 583.33 = 6,999.96; a thirteenth of 0.04."""
    FIGURES = ((("1000.00", "2517.95"), (629.48, 2, 370.52)),
               (("9000.00", "1234.56"), (617.28, 15, 358.08)),
               (("7000.00", "2000.00"), (583.33, 13, 0.04)))

    def test_the_desk(self):
        for (owed, pay), (per, n, last) in self.FIGURES:
            self.assertEqual(desk_recompute.offset(Decimal(owed), Decimal(pay)),
                             {"per_payment": per, "payments": n, "last": last}, (owed, pay))

    def test_the_separate_calculator(self):
        for (owed, pay), (per, n, last) in self.FIGURES:
            self.assertEqual(verify.offset(Decimal(owed), Decimal(pay)),
                             {"per_payment": f"{per:.2f}", "payments": n, "last": f"{last:.2f}"}, (owed, pay))


class Readings(unittest.TestCase):
    """Each reading is one setting in readings.py; changing it changes the outcome."""
    M = HandWorked.M

    def run_case(self, final, day=date(2027, 1, 20), bonus=0.0, mark=True, ret=date(2027, 1, 1)):
        orig = original(self.M, ret)
        x = {"request_type": "recompute", "purpose": "recompute", "case_ref": orig["ref"]}
        with mock.patch.object(calc, "legal_checks", lambda *a: []):
            return desk_recompute.assess(x, now_member(self.M, final, bonus, mark), day, [],
                                         {"original": orig, "mailed": date(2026, 11, 20)})

    def test_r31_waits_for_the_final_mark(self):
        route, _, k = self.run_case(61000.0, mark=False)
        self.assertEqual((route, k["waiting_for"], k["overdue_on"]), ("wait", [2026], "2027-02-15"))

    def test_r31_fixed_date(self):
        with mock.patch.object(readings, "YEAR_CLOSED_BY", "fixed_date"):
            self.assertFalse(desk_recompute.due([2026], date(2027, 1, 30)))
            self.assertTrue(desk_recompute.due([2026], date(2027, 1, 31)))
            route, _, k = self.run_case(61000.0, mark=False, day=date(2027, 2, 1))   # the figure on record, no mark
        self.assertEqual((route, k["monthly"]), ("review", 2445.08))

    def test_r32_unchanged(self):
        self.assertEqual(self.run_case(64000.0)[0], "confirm")
        with mock.patch.object(readings, "CONFIRM_UNCHANGED_BY_MAIL", False):
            self.assertEqual(self.run_case(64000.0)[0], "confirmed")

    def test_r33_next_payment(self):
        with mock.patch.object(readings, "ADJUST_FROM", "next_payment"):
            _, _, k = self.run_case(61000.0)
        self.assertEqual((k["payments_at_estimate"], k["adjustment"], k["offset"]), (0, 0.0, None))

    def test_r33_recovery_left_to_the_reviewer(self):
        with mock.patch.object(readings, "OVERPAYMENT_RECOVERY", "reviewer"):
            _, _, k = self.run_case(61000.0)
        self.assertEqual((k["adjustment"], k["offset"]), (-40.09, None))

    def test_r33_arrears_and_before_the_start(self):
        _, _, k = self.run_case(66000.0, day=date(2027, 3, 1))              # three payments: January to March
        self.assertEqual((k["payments_at_estimate"], k["monthly_difference"], k["adjustment"]), (3, 26.72, 80.16))
        _, _, k = self.run_case(66000.0, day=date(2027, 1, 20), ret=date(2027, 6, 1))
        self.assertEqual((k["payments_at_estimate"], k["adjustment"]), (0, 0.0))

    def test_r34(self):
        self.assertEqual(self.run_case(66000.0)[0], "review")
        with mock.patch.object(readings, "REVIEW_HIGHER", False):
            self.assertEqual(self.run_case(66000.0)[0], "clean")
            self.assertEqual(self.run_case(61000.0)[0], "review")            # lower still goes
        with mock.patch.object(readings, "REVIEW_LOWER", False):
            self.assertEqual(self.run_case(61000.0)[0], "clean")

    def test_r35_a_moved_fae_with_the_same_amounts_is_unchanged(self):
        route, _, k = self.run_case(64000.03)                                  # FAE moves by a cent
        self.assertEqual((route, k["changed"]), ("confirm", False))
        with mock.patch.object(readings, "UNCHANGED_COMPARES", ("monthly", "annual", "fae")):
            self.assertTrue(self.run_case(64000.03)[2]["changed"])

    def test_a_bonus_does_not_count(self):
        route, _, k = self.run_case(64000.0, bonus=5000.0)
        self.assertEqual((route, k["changed"], k["finals"]["2026"]["bonus"]), ("confirm", False, 5000.0))

    def test_record_changes_are_reasons_not_amounts(self):
        orig = original(self.M, date(2027, 1, 1))
        now = dict(now_member(self.M, 64000.0), earnings=dict(self.M["earnings"], **{"2025": 70000.0, "2026": 64000.0}))
        with mock.patch.object(calc, "legal_checks", lambda *a: []):
            route, reasons, k = desk_recompute.assess({"request_type": "recompute", "case_ref": orig["ref"]}, now,
                                                      date(2027, 1, 20), [], {"original": orig, "mailed": date(2026, 11, 20)})
        self.assertEqual((route, k["monthly"]), ("review", 2485.17))           # the statement's 2025, not the new one
        self.assertTrue(any("earnings for 2025 changed" in r for r in reasons), reasons)

    def test_screens_that_disagree_are_a_reason(self):
        now = now_member(self.M, 61000.0)
        now["earnings"]["2026"] = 64000.0                                      # F8 not updated, F10 final
        orig = original(self.M, date(2027, 1, 1))
        with mock.patch.object(calc, "legal_checks", lambda *a: []):
            route, reasons, k = desk_recompute.assess({"request_type": "recompute", "case_ref": orig["ref"]}, now,
                                                      date(2027, 1, 20), [], {"original": orig, "mailed": date(2026, 11, 20)})
        self.assertEqual((route, k["monthly"]), ("review", 2445.08))
        self.assertTrue(any("year-end screen" in r for r in reasons), reasons)


# ---------- the desk's case, step by step as n8n drives it ----------

class DeskFlow(unittest.TestCase):
    # the register (F11) read in full by the robot: no record (R90)
    M = dict(HandWorked.M, member_no="VB100999", email="annie.roy.999@members.example.test", records=[])

    def setUp(self):
        import desk
        self.desk = desk
        self.tmp = tempfile.TemporaryDirectory()
        self.saved = desk.DB, desk.CLOCK_SETTABLE
        desk.DB = os.path.join(self.tmp.name, "desk.sqlite")
        desk.CLOCK_SETTABLE = True
        desk.init()
        self.legal = mock.patch.object(calc, "legal_checks", lambda *a: [])
        self.legal.start()

    def tearDown(self):
        self.legal.stop()
        self.desk.DB, self.desk.CLOCK_SETTABLE = self.saved
        self.tmp.cleanup()

    def post(self, path, body=None):
        h = self.desk.H.__new__(self.desk.H)
        body = dict(body or {})
        parts = path.strip("/").split("/")
        if parts[-1] in ("mailing", "release") and "register" not in body and self.desk.get(int(parts[1])):
            # as n8n does before every mailing (R90): the robot reads the register again, here as the case holds it
            m = self.desk.get(int(parts[1]))["member"] or {}
            body["register"] = {"status": 200, "body": {"member_no": m.get("member_no"), "records": m.get("records"),
                                                        "records_note": None}}
        data = json.dumps(body).encode()
        h.path, h.headers, h.rfile, h.got = path, {"Content-Type": "application/json", "Content-Length": len(data)}, \
            io.BytesIO(data), {}
        h.out = lambda status, b, ctype="application/json": h.got.update(status=status, body=b)
        h.html = lambda status, title, b: h.got.update(status=status, body=b)
        h.do_POST()
        return h.got["status"], h.got["body"]

    def status_back(self, cid):
        """R92 (version 3.0): the robot's read-back of the status due, as the old system would show it, so the mailing
        can go on (nothing is mailed before it)."""
        due = self.desk.get(cid)["status_due"]
        self.assertIsNotNone(due)
        row = dict(due, seq=3, changed="2027-01-20", user="DESKBOT")
        self.assertEqual(self.post(f"/cases/{cid}/status", {"row": row, "read_back": row, "created": True})[0], 200)

    def test_a_record_on_the_register_holds_the_confirmation(self):
        """R90 (2026-12-03): an unchanged recompute goes out by mail with no reviewer (R32) only with the register
        (F11) read in full and empty; a record on it, or a register not read in full, sends it to the reviewer with
        the reason. With the register restricted to terminations again (the mutant), it would be confirmed by mail."""
        oid = self.sent_retirement(self.M)
        self.post("/clock", {"today": "2027-01-20"})
        rid = self.post("/recompute/scan")[1]["opened"][0]
        pa = [{"code": "PA", "label": "PRESTATION ANTICIPEE", "date": "2025-05-10", "amount": 38400.0}]
        c = self.drive(rid, dict(now_member(self.M, 64000.0, bonus=2500.0), records=pa))
        self.assertEqual((c["state"], c["route"], c["next_step"]), ("assessed", "review", "queue"))
        self.assertIn("the old system's register (F11) records an early benefit on 2025-05-10 (38,400.00)",
                      " ".join(c["reasons"]))
        self.assertFalse(self.desk.straight_through_holds(c))
        self.assertEqual(oid, c["calc"]["original_case"])
        for kinds, records, route in (((), pa, "confirm"), (calc.REGISTER_KINDS, None, "review")):
            self.fresh_flow()
            oid = self.sent_retirement(self.M)
            self.post("/clock", {"today": "2027-01-20"})
            rid = self.post("/recompute/scan")[1]["opened"][0]
            with mock.patch.object(calc, "REGISTER_KINDS", kinds):
                c = self.drive(rid, dict(now_member(self.M, 64000.0, bonus=2500.0), records=records), ex="e9")
            self.assertEqual(c["route"], route, kinds)

    def fresh_flow(self):
        self.n_fresh = getattr(self, "n_fresh", 0) + 1
        self.desk.DB = os.path.join(self.tmp.name, f"fresh-{self.n_fresh}.sqlite")
        self.desk.init()

    def sent_retirement(self, member, ref="ST-00000000000000AA"):
        o = original(member, date(2027, 1, 1))
        x = {"request_type": "retirement", "member_no": member["member_no"], "surname": member["surname"],
             "date_of_birth": member["dob"], "requested_retirement_date": "2027-01-01", "has_spouse": "no",
             "member_questions": "a question answered with the statement", "language": "en"}
        con = self.desk.db()
        cur = con.execute("INSERT INTO cases (request_id, ref, source, sender, text, received, state, route, member, "
                          "extracted, calc, legacy_no, created, updated) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
                          (f"r-{ref}", ref, "form", member["email"], "", "2026-11-20", "sent", "clean",
                           json.dumps(member), json.dumps(x), json.dumps(o["calc"]), "R-000001",
                           "2026-11-20T15:00:00Z", "2026-11-20T15:00:00Z"))
        con.execute("INSERT INTO events VALUES (?,?,?,?)", (cur.lastrowid, "2026-11-20T15:00:00Z", "sent", ""))
        con.commit()
        return cur.lastrowid

    def drive(self, cid, member_now, ex="e1"):
        """start, read, look up, assess: as process-case does. Returns the case."""
        status, c = self.post(f"/cases/{cid}/start", {"execution_id": ex})
        if c["next_step"] == "read":
            self.assertEqual(self.post(f"/cases/{cid}/read", {})[0], 200)
        self.assertEqual(self.post(f"/cases/{cid}/member", {"status": 200, "body": member_now})[0], 200)
        status, c = self.post(f"/cases/{cid}/assess", {})
        self.assertEqual(status, 200)
        return c

    def test_unchanged_confirmed_and_mailed(self):
        oid = self.sent_retirement(self.M)
        before = self.desk.statement(self.desk.get(oid))
        self.post("/clock", {"today": "2026-12-31"})
        self.assertEqual(self.post("/recompute/scan")[1]["opened"], [])           # 2026 not over in Québec
        self.post("/clock", {"today": "2027-01-20"})
        ok, rep = self.desk.reconcile_recompute()
        self.assertEqual((ok, rep["due_without_recompute"]), (False, [oid]))      # due, and the scan has not run
        scan = self.post("/recompute/scan")[1]
        self.assertEqual(len(scan["opened"]), 1)
        rid = scan["opened"][0]
        self.assertEqual(self.post("/recompute/scan")[1]["process"], [])          # opened once
        self.assertTrue(self.desk.reconcile_recompute()[0])
        c = self.drive(rid, now_member(self.M, None))                             # no final mark yet
        self.assertEqual((c["state"], c["next_step"]), ("awaiting_final", "wait"))
        self.assertTrue(self.desk.reconcile_stalled(0)[0])                        # waiting is not stalled
        self.assertEqual(self.post("/recompute/scan")[1]["rechecked"], [rid])
        c = self.drive(rid, now_member(self.M, 64000.0, bonus=2500.0), ex="e2")
        self.assertEqual((c["state"], c["route"], c["next_step"], c["reasons"]), ("assessed", "confirm", "send", []))
        self.assertIsNone(c["extracted"]["member_questions"])                     # answered with the statement
        status, mail = self.post(f"/cases/{rid}/mailing", {})
        self.assertEqual((status, mail["subject"], mail["filename"]), (200, "Confirmation of your pension",
                                                                       f"confirmation-{rid}.pdf"))
        doc = self.desk.statement(self.desk.get(rid))
        for s in ("Confirmation of your pension", "2,485.17 $ a month", "the estimate is confirmed",
                  "a bonus of 2,500.00 $ was paid outside base salary: it does not count (2.3)"):
            self.assertIn(s, doc)
        self.assertEqual(self.post(f"/cases/{rid}/sent", {"to": self.M["email"]})[0], 200)
        e = self.desk.get(oid)["estimate"]
        self.assertEqual((e["recompute_case"], e["state"], e["changed"]), (rid, "sent", False))
        self.assertEqual(self.desk.statement(self.desk.get(oid)), before)         # the mailed statement is untouched

    def test_changed_to_the_reviewer_then_entered_and_mailed(self):
        oid = self.sent_retirement(self.M)
        self.post("/clock", {"today": "2027-01-20"})
        rid = self.post("/recompute/scan")[1]["opened"][0]
        c = self.drive(rid, now_member(self.M, 61000.0))
        self.assertEqual((c["route"], c["next_step"]), ("review", "queue"))
        self.assertTrue(self.desk.drafted(c))
        doc = self.desk.statement(c)
        for s in ("Revised retirement pension statement", "monthly pension 2,485.17 $ → <b>2,445.08 $</b>",
                  "1 monthly payment made at the estimate to 2027-01-20: 40.09 $ was paid to you in excess",
                  "it is deducted from your next payment (Act s. 163.1: at most 611.27 $ a payment",
                  "the statement used 64,000.00 $", "base salary paid 61,000.00 $"):
            self.assertIn(s, doc)
        self.assertNotIn("Spouse's waiver", doc)
        # several payments to recover: the schedule (an invented overpayment of 1,500.00 on payments of 2,445.08)
        many = dict(c, state="mailing", calc=dict(c["calc"], payments_at_estimate=3, adjustment=-1500.0,
                                 offset={"per_payment": 611.27, "payments": 3, "last": 277.46}))
        self.assertIn("reducing your next 3 payments by 611.27 $, the last by 277.46 $ (Act s. 163.1)",
                      self.desk.statement(many))
        higher = dict(c, state="mailing", calc=dict(c["calc"], adjustment=40.09, monthly_difference=40.09, offset=None))
        self.assertNotIn("163.1", self.desk.statement(higher))
        self.assertEqual(self.post(f"/cases/{rid}/queue", {"resume_url": "http://n8n:5678/webhook-waiting/1"})[0], 200)
        status = self.approve(rid)
        c = self.desk.get(rid)
        self.assertEqual((status, c["state"], c["next_step"]), (200, "approved", "enter"))
        self.assertEqual((c["calc"]["entry_type"], c["calc"]["entry_date"], c["calc"]["monthly"]), ("M", "2027-01-01", 2445.08))
        self.assertEqual(self.post(f"/cases/{rid}/entered", {"legacy_no": "M-000002"})[0], 200)
        self.assertEqual(self.post(f"/cases/{rid}/mailing", {})[0], 409)      # R92: not before the status
        due = self.desk.get(rid)["status_due"]
        self.assertEqual({k: due[k] for k in ("status", "effective", "monthly", "form", "file")},
                         {"status": "RETRAITE", "effective": "2027-01-01", "monthly": 2445.08,
                          "form": c["calc"]["form"], "file": "M-000002"})
        self.status_back(rid)
        status, mail = self.post(f"/cases/{rid}/mailing", {})
        self.assertEqual((status, mail["subject"]), (200, "Your revised retirement pension statement"))

    def page(self, cid):
        """The reviewer's page for the case, as the desk serves it."""
        h = self.desk.H.__new__(self.desk.H)
        h.path, h.headers, h.got = f"/queue/{cid}", {}, {}
        h.html = lambda status, title, b: h.got.update(status=status, body=b)
        h.out = lambda status, b, ctype="application/json": h.got.update(status=status, body=b)
        h.do_GET()
        return h.got["body"]

    def approve(self, cid, count=None):
        """Approve as the reviewer does: with the count the page showed (or `count`, an older page's)."""
        if count is None:
            import re
            m = re.search(r"name='count' value='(\d+)'", self.page(cid))
            count = m.group(1) if m else ""
        h = self.desk.H.__new__(self.desk.H)
        h.html = lambda status, title, b: setattr(h, "status", status)
        with mock.patch.object(self.desk.urllib.request, "urlopen"):
            h.decide(cid, {"decision": "approve", "count": str(count)})
        return h.status

    @staticmethod
    def payments_row(doc):
        import re
        return re.search(r"<th>Payments made at the estimate</th><td>(.*?)</td>", doc).group(1)

    def test_what_is_approved_is_what_is_mailed(self):
        """Recomputed on 2027-01-20 (one payment at the estimate, 40.09 overpaid). The reviewer's page and draft are
        counted to the desk's day: on 2027-01-31 one payment; across the first of February, two (80.18). An approval
        from the 31 January page on 1 February is refused; approved from the page of 2027-02-03, the statement mailed
        that day says exactly what the page and draft showed, offset included."""
        self.sent_retirement(self.M)
        self.post("/clock", {"today": "2027-01-20"})
        rid = self.post("/recompute/scan")[1]["opened"][0]
        c = self.drive(rid, now_member(self.M, 61000.0))
        self.assertEqual((c["calc"]["payments_at_estimate"], c["calc"]["adjustment"]), (1, -40.09))
        self.assertFalse(any("40.09" in r for r in c["reasons"]))                 # no count that goes stale
        self.assertEqual(self.post(f"/cases/{rid}/queue", {"resume_url": "http://n8n:5678/webhook-waiting/1"})[0], 200)
        self.post("/clock", {"today": "2027-01-31"})
        self.assertIn("name='count' value='1'", self.page(rid))
        self.assertIn("1 monthly payment made at the estimate to 2027-01-31: 40.09 $",
                      self.desk.statement(self.desk.get(rid)))
        self.post("/clock", {"today": "2027-02-01"})
        self.assertEqual(self.approve(rid, count=1), 409)                       # the 31 January page is out of date
        self.assertEqual(self.desk.get(rid)["state"], "in_review")
        self.post("/clock", {"today": "2027-02-03"})
        page = self.page(rid)
        self.assertIn("name='count' value='2'", page)
        self.assertIn("Counted to 2027-02-03 (today): 2 payment(s) made at the estimate, adjustment -80.18 $", page)
        shown = self.payments_row(self.desk.statement(self.desk.get(rid)))
        self.assertIn("2 monthly payments made at the estimate to 2027-02-03: 80.18 $ was paid to you in excess", shown)
        self.assertIn("at most 611.27 $ a payment", shown)
        self.assertEqual(self.approve(rid), 200)
        self.assertEqual(self.post(f"/cases/{rid}/entered", {"legacy_no": "M-000002"})[0], 200)
        self.status_back(rid)
        self.assertEqual(self.post(f"/cases/{rid}/mailing", {})[0], 200)
        mailed = self.desk.get(rid)
        self.assertEqual(self.payments_row(self.desk.statement(mailed)), shown)    # approved = mailed
        self.assertEqual((mailed["calc"]["adjustment"], mailed["calc"]["offset"]),
                         (-80.18, {"per_payment": 611.27, "payments": 1, "last": 80.18}))

    def test_a_change_in_the_annual_alone_is_not_held_by_the_count(self):
        """R35: 64,000.12 paid moves the annual (29,822.00 -> 29,822.02) but not the monthly (2,485.17): the adjustment
        is 0 whatever the count, so an approval from a page of before the first of the month is not refused."""
        self.sent_retirement(self.M)
        self.post("/clock", {"today": "2027-01-20"})
        rid = self.post("/recompute/scan")[1]["opened"][0]
        c = self.drive(rid, now_member(self.M, 64000.12))
        self.assertEqual((c["calc"]["changed"], c["calc"]["monthly_difference"], c["route"]), (True, 0.0, "review"))
        self.post(f"/cases/{rid}/queue", {"resume_url": "http://n8n:5678/webhook-waiting/4"})
        self.post("/clock", {"today": "2027-02-03"})
        self.assertEqual(self.approve(rid, count=1), 200)
        self.assertEqual(self.post(f"/cases/{rid}/entered", {"legacy_no": "M-000004"})[0], 200)
        self.post("/clock", {"today": "2027-03-02"})
        self.status_back(rid)
        self.assertEqual(self.post(f"/cases/{rid}/mailing", {})[0], 200)

    def test_a_payment_after_approval_sends_it_back_to_the_reviewer(self):
        """Approved on 2027-02-03 (two payments), entered, but mailing only begins on 2027-03-02, after the March
        payment: the approved figures are no longer true, so nothing is mailed; the case goes back to the reviewer
        with three payments (120.27), is not entered twice, and is mailed as approved again."""
        self.sent_retirement(self.M)
        self.post("/clock", {"today": "2027-01-20"})
        rid = self.post("/recompute/scan")[1]["opened"][0]
        self.drive(rid, now_member(self.M, 61000.0))
        self.post(f"/cases/{rid}/queue", {"resume_url": "http://n8n:5678/webhook-waiting/1"})
        self.post("/clock", {"today": "2027-02-03"})
        self.assertEqual(self.approve(rid), 200)
        self.assertEqual(self.post(f"/cases/{rid}/entered", {"legacy_no": "M-000002"})[0], 200)
        self.post("/clock", {"today": "2027-03-02"})
        # the mailing's own checks run before the status (R92, `release`): the payment since approval sends it back
        # with the member's status untouched
        self.assertEqual(self.post(f"/cases/{rid}/release", {})[0], 409)
        self.assertIsNone(self.desk.get(rid)["status_read"])
        c = self.desk.get(rid)
        self.assertEqual((c["state"], c["route"], c["next_step"], c["calc"]["entered_as"]),
                         ("assessed", "review", "queue", "M-000002"))
        self.assertTrue(any("counted again on 2027-03-02: 3 payments" in r for r in c["reasons"]), c["reasons"])
        # as it happens live: the 409 fails n8n's "Check before the status" node, its error path marks the case
        # failed, and the next morning's scan resumes it into the reviewer's queue
        self.assertTrue(self.post("/errors", {"execution_id": "e1", "node": "Check before the status",
                                              "message": "409"})[1]
                        ["marked_failed"])
        self.assertTrue(self.desk.get(rid)["failed"])
        self.assertIn(rid, self.post("/recompute/scan")[1]["resumed"])
        c = self.desk.get(rid)
        self.assertEqual((c["state"], c["failed"], c["next_step"]), ("assessed", 0, "queue"))
        self.assertEqual(self.post(f"/cases/{rid}/start", {"execution_id": "e9"})[1]["next_step"], "queue")
        self.post(f"/cases/{rid}/queue", {"resume_url": "http://n8n:5678/webhook-waiting/2"})
        self.assertIn("Entered as M-000002; approve mails the revised statement.", self.page(rid))
        shown = self.payments_row(self.desk.statement(self.desk.get(rid)))
        self.assertIn("3 monthly payments made at the estimate to 2027-03-02: 120.27 $ was paid to you in excess", shown)
        self.assertEqual(self.approve(rid), 200)
        self.assertEqual(self.desk.get(rid)["next_step"], "send")                 # not entered twice
        # nor can a late or stray call enter it again: its old-system number stays the first entry's
        self.assertEqual(self.post(f"/cases/{rid}/entered", {"legacy_no": "M-000099"})[0], 409)
        self.assertEqual((self.desk.get(rid)["legacy_no"], self.desk.get(rid)["state"]), ("M-000002", "approved"))
        self.status_back(rid)
        self.assertEqual(self.post(f"/cases/{rid}/mailing", {})[0], 200)
        self.assertEqual(self.payments_row(self.desk.statement(self.desk.get(rid))), shown)

    def test_arrears_counted_again_when_mailed_untouched(self):
        """M1, the untouched route (R34 off for a higher amount): assessed on 2027-01-20, mailed on 2027-02-02."""
        self.sent_retirement(self.M)
        self.post("/clock", {"today": "2027-01-20"})
        rid = self.post("/recompute/scan")[1]["opened"][0]
        with mock.patch.object(readings, "REVIEW_HIGHER", False):
            c = self.drive(rid, now_member(self.M, 66000.0))
        self.assertEqual((c["route"], c["calc"]["adjustment"]), ("clean", 26.72))
        self.assertEqual(self.post(f"/cases/{rid}/entered", {"legacy_no": "M-000003"})[0], 200)
        self.post("/clock", {"today": "2027-02-02"})
        self.status_back(rid)
        self.assertEqual(self.post(f"/cases/{rid}/mailing", {})[0], 200)
        self.assertIn("2 monthly payments made at the estimate to 2027-02-02: the difference, 53.44 $, is owed to you",
                      self.desk.statement(self.desk.get(rid)))

    def insert(self, state, route, k, ref):
        con = self.desk.db()
        cur = con.execute("INSERT INTO cases (request_id, ref, source, sender, text, received, state, route, member, "
                          "extracted, calc, created, updated) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?)",
                          (f"x-{ref}", ref, "form", self.M["email"], "", "2027-01-20", state, route,
                           json.dumps(self.M), json.dumps({}), json.dumps(k), "2027-01-20T15:00:00Z",
                           "2027-01-20T15:00:00Z"))
        con.commit()
        return cur.lastrowid

    def test_mailing_needs_the_entry(self):
        """M2: a case the old system must hold is never mailed before its entry, whatever next_step or a late retry
        says: an approved changed recompute, an assessed clean retirement case, an approved retirement case. Only a
        recompute's confirmation (nothing to enter) is mailed without one."""
        _, _, changed = desk_side(self.M, date(2027, 1, 1), {"base_paid": 61000.0, "bonus": 0.0}, date(2027, 1, 20))
        _, _, same = desk_side(self.M, date(2027, 1, 1), {"base_paid": 64000.0, "bonus": 0.0}, date(2027, 1, 20))
        ret = original(self.M, date(2027, 1, 1))["calc"]
        for state, route, k, ref in (("approved", "review", changed, "ST-0000000000000C01"),
                                     ("assessed", "clean", changed, "ST-0000000000000C02"),
                                     ("assessed", "clean", ret, "ST-0000000000000C03"),
                                     ("approved", "review", ret, "ST-0000000000000C04"),
                                     ("assessed", "review", same, "ST-0000000000000C05")):  # unchanged, not yet reviewed
            cid = self.insert(state, route, k, ref)
            # next_step is bypassed on purpose: the refusal must come from the state machine itself
            with mock.patch.object(self.desk, "next_step", lambda c: "send"):
                self.assertEqual(self.post(f"/cases/{cid}/mailing", {})[0], 409, (state, route, ref))
            self.assertEqual(self.desk.get(cid)["state"], state)
        for state, route in (("assessed", "confirm"), ("approved", "review")):
            cid = self.insert(state, route, same, f"ST-000000000000D{state[:3].upper()}")
            self.assertEqual(self.post(f"/cases/{cid}/mailing", {})[0], 200, state)

    def test_the_waiver_line_while_no_payment_is_made(self):
        """L2: Act s. 88.1: the spouse may revoke a waiver of the s. 87 pension before the first payment. A revised
        statement dated before the retirement date keeps the line; one dated after the first payment drops it."""
        m = dict(self.M, spouse={"given": "Marc", "surname": "Roy", "dob": "1963-03-03"})
        self.post("/clock", {"today": "2027-01-20"})                              # the draft is counted to today
        for ret, day, kept in ((date(2027, 6, 1), date(2027, 1, 20), True), (date(2027, 1, 1), date(2027, 1, 20), False)):
            _, _, k = desk_side(m, ret, {"base_paid": 61000.0, "bonus": 0.0}, day)
            doc = self.desk.statement({"id": 7, "member": m, "calc": k, "legacy_no": None})
            self.assertEqual("Spouse's waiver (Act s. 88.1)" in doc, kept, ret)
            self.assertEqual("88.1, 113" in doc, kept, ret)
            self.assertIn("Survivor pension", doc)

    def test_no_sign_on_a_zero_monthly_difference(self):
        """L3: a change in the annual amount alone (R35) prints the monthly difference with no sign, never -0.00."""
        _, _, k = desk_side(self.M, date(2027, 1, 1), {"base_paid": 61000.0, "bonus": 0.0}, date(2027, 1, 20))
        k = dict(k, monthly=2485.17, monthly_difference=0.0, adjustment=0.0, offset=None)
        doc = self.desk.statement({"id": 8, "member": self.M, "calc": k, "legacy_no": None})
        self.assertIn("(0.00 $ a month)", doc)
        self.assertNotIn("−0.00", doc)
        self.assertNotIn("+0.00", doc)

    def test_a_failed_case_in_review_is_queued_again_by_the_scan(self):
        """L4: a recompute in review that lost its waiting n8n run (marked failed) goes back to assessed, so the
        scan's pass queues it again instead of finding it 'waiting' with nobody waiting."""
        self.sent_retirement(self.M)
        self.post("/clock", {"today": "2027-01-20"})
        rid = self.post("/recompute/scan")[1]["opened"][0]
        self.drive(rid, now_member(self.M, 61000.0))
        self.post(f"/cases/{rid}/queue", {"resume_url": "http://n8n:5678/webhook-waiting/9"})
        self.desk.update(rid, failed=1, last_error="no waiting run").commit()
        scan = self.post("/recompute/scan")[1]
        self.assertIn(rid, scan["resumed"])
        c = self.desk.get(rid)
        self.assertEqual((c["state"], c["failed"], c["next_step"]), ("assessed", 0, "queue"))

    def test_record_only_confirmation_after_review(self):
        """L4, R32 off: an unchanged amount that went to the reviewer (here, the record's 2025 earnings changed) is
        approved into 'confirmed': recorded, nothing mailed."""
        self.sent_retirement(self.M)
        self.post("/clock", {"today": "2027-01-20"})
        rid = self.post("/recompute/scan")[1]["opened"][0]
        now = dict(now_member(self.M, 64000.0), earnings=dict(self.M["earnings"], **{"2025": 70000.0, "2026": 64000.0}))
        with mock.patch.object(readings, "CONFIRM_UNCHANGED_BY_MAIL", False):
            c = self.drive(rid, now)
            self.assertEqual((c["route"], c["calc"]["changed"]), ("review", False))
            self.post(f"/cases/{rid}/queue", {"resume_url": "http://n8n:5678/webhook-waiting/3"})
            self.assertEqual(self.approve(rid), 200)
        c = self.desk.get(rid)
        self.assertEqual((c["state"], c["next_step"]), ("confirmed", "done"))
        self.assertEqual(self.post(f"/cases/{rid}/mailing", {})[0], 409)

    def test_record_only_confirmation(self):
        self.sent_retirement(self.M)
        self.post("/clock", {"today": "2027-01-20"})
        rid = self.post("/recompute/scan")[1]["opened"][0]
        with mock.patch.object(readings, "CONFIRM_UNCHANGED_BY_MAIL", False):
            c = self.drive(rid, now_member(self.M, 64000.0))
        self.assertEqual((c["state"], c["next_step"]), ("confirmed", "done"))
        self.assertEqual(self.post(f"/cases/{rid}/mailing", {})[0], 409)

    def test_overdue_alert_apart_and_the_recompute_still_runs(self):
        self.sent_retirement(self.M)
        self.post("/clock", {"today": "2027-01-20"})
        rid = self.post("/recompute/scan")[1]["opened"][0]
        self.drive(rid, now_member(self.M, None))
        self.post("/clock", {"today": "2027-02-14"})
        self.assertEqual(self.post("/recompute/scan")[1]["alerts"], [])           # not yet overdue
        self.drive(rid, now_member(self.M, None), ex="e2")
        self.post("/clock", {"today": "2027-02-15"})
        self.assertFalse(self.desk.reconcile_recompute()[0])                      # overdue, no alert yet
        scan = self.post("/recompute/scan")[1]
        self.assertEqual(len(scan["alerts"]), 1)
        aid = scan["alerts"][0]
        self.assertTrue(self.desk.reconcile_recompute()[0])
        a = self.drive(aid, now_member(self.M, None), ex="a1")
        self.assertEqual((a["route"], a["next_step"]), ("review", "queue"))
        self.assertFalse(self.desk.drafted(a))
        self.assertTrue(any("45 days after the year closed" in s for s in a["calc"]["stops"]))
        self.assertEqual(self.post(f"/cases/{aid}/queue", {"resume_url": "http://n8n:5678/webhook-waiting/2"})[0], 200)
        h = self.desk.H.__new__(self.desk.H)
        h.html = lambda status, title, b: setattr(h, "status", status)
        h.decide(aid, {"decision": "approve"})
        self.assertEqual(h.status, 409)                                           # nothing to approve: by hand
        self.drive(rid, now_member(self.M, None), ex="e3")                        # still waiting, re-checked
        scan = self.post("/recompute/scan")[1]
        self.assertEqual((scan["alerts"], scan["rechecked"]), ([], [rid]))        # one alert, never a second
        c = self.drive(rid, now_member(self.M, 64000.0), ex="e4")                 # the figure arrives late
        self.assertEqual(c["route"], "confirm")

    def test_an_alert_whose_figure_arrived_is_dropped(self):
        self.sent_retirement(self.M)
        self.post("/clock", {"today": "2027-01-20"})
        rid = self.post("/recompute/scan")[1]["opened"][0]
        self.drive(rid, now_member(self.M, None))
        self.post("/clock", {"today": "2027-03-01"})
        aid = self.post("/recompute/scan")[1]["alerts"][0]
        a = self.drive(aid, now_member(self.M, 64000.0), ex="a1")
        self.assertEqual((a["state"], a["next_step"]), ("closed", "done"))

    def test_a_failed_recompute_is_resumed_by_the_next_scan(self):
        self.sent_retirement(self.M)
        self.post("/clock", {"today": "2027-01-20"})
        rid = self.post("/recompute/scan")[1]["opened"][0]
        self.post(f"/cases/{rid}/start", {"execution_id": "e1"})
        self.post("/errors", {"execution_id": "e1", "node": "Read the record (screens)", "message": "busy"})
        self.assertTrue(self.desk.get(rid)["failed"])
        self.assertEqual(self.post("/recompute/scan")[1]["resumed"], [rid])
        self.assertFalse(self.desk.get(rid)["failed"])

    def test_statements_without_an_estimate_are_left_alone(self):
        m = dict(self.M, member_no="VB100998")
        oid = self.sent_retirement(m, ref="ST-00000000000000BB")
        con = self.desk.db()
        k = self.desk.get(oid)["calc"]
        k["estimated_years"] = []
        con.execute("UPDATE cases SET calc=? WHERE id=?", (json.dumps(k), oid))
        con.commit()
        self.post("/clock", {"today": "2027-06-01"})
        self.assertEqual(self.post("/recompute/scan")[1]["opened"], [])

    def test_the_clock(self):
        self.desk.CLOCK_SETTABLE = False
        self.assertEqual(self.post("/clock", {"today": "2027-01-20"})[0], 403)
        self.desk.CLOCK_SETTABLE = True
        self.assertEqual(self.post("/clock", {"today": "2027-13-01"})[0], 400)
        self.assertEqual(self.post("/clock", {"today": "2027-01-20"})[1]["today"], "2027-01-20")
        self.assertEqual(self.desk.today(), date(2027, 1, 20))
        self.assertEqual(self.desk.arrival_date(), date(2027, 1, 20))             # new requests take the desk's day
        self.post("/clock", {"today": None})
        self.assertEqual(self.desk.today(), readings.legal_date(datetime.now(timezone.utc)))

    def test_the_year_closes_at_midnight_in_quebec(self):
        """R27, R31: 2027-01-01 04:30 UTC is 23:30 on 31 December in Québec: 2026 is not over; at 05:00 UTC it is."""
        late = readings.legal_date(datetime(2027, 1, 1, 4, 30, tzinfo=timezone.utc))
        self.assertEqual(late, date(2026, 12, 31))
        self.assertFalse(desk_recompute.due([2026], late))
        self.assertTrue(desk_recompute.due([2026], readings.legal_date(datetime(2027, 1, 1, 5, 0, tzinfo=timezone.utc))))


# ---------- R36: a year is an estimate until the old system marks it final ----------

def screens(m, final=(), past_final=True):
    """The record as the robot reads it through the screens: F10 shows the years before 2026 final (closed before the
    record begins) and the years in `final` (the payroll's year-end file posted)."""
    marks = {y: {"base_paid": a, "bonus": 0.0, "last_pay": None, "final": True}
             for y, a in m["earnings"].items() if past_final and int(y) < 2026}
    marks.update({str(y): {"base_paid": m["earnings"][str(y)], "bonus": 0.0, "last_pay": f"{y}-12-24", "final": True}
                  for y in final})
    return dict(m, year_end=marks)


def assess_request(m, received, ret="2027-03-01"):
    req = {"request_type": "retirement", "member_no": m["member_no"], "surname": m["surname"],
           "date_of_birth": m["dob"], "requested_retirement_date": ret, "has_spouse": "yes" if m["spouse"] else "no"}
    with mock.patch.object(calc, "legal_checks", lambda *a: []):
        return calc.assess(req, m, received, "form", None)


class EstimateUntilTheFinalMark(unittest.TestCase):
    """Plan 2.4, R30 as the author chose R36 on 2026-12-01 from the project's proposed options ("Estimate until the final mark (Recommended)"): a year
    counts as an estimate until the old system marks it final, read through the screens like the recompute's figure.
    VB100264 retiring 2027-03-01 (FAE years 2024-2026)."""
    NO = "VB100264"

    def statement(self, m, k):
        import desk
        return desk.statement({"member": m, "calc": k, "id": 1})

    def test_a_november_request_is_unchanged(self):
        """Received 2026-11-25, before the year ends: 2026 is an estimate, and the statement is byte for byte the one
        dd60edb's desk wrote for the same request (tests/golden/retirement-estimate-november-*.html, the calendar rule)."""
        for lang in ("en", "fr"):
            m = screens(dict(members()[self.NO], lang=lang))
            _, _, k = assess_request(m, date(2026, 11, 25))
            self.assertEqual(k["estimated_years"], [2026])
            self.assertNotIn("estimated_after_year_end", k)
            with open(os.path.join(ROOT, "tests", "golden", f"retirement-estimate-november-{lang}.html"),
                      encoding="utf-8") as f:
                self.assertEqual(self.statement(m, k), f.read(), lang)

    def test_a_january_request_before_the_mark_is_an_estimate(self):
        """Received 2027-01-15, 2026 over but not yet final in the old system: an estimate, the row says why."""
        m = screens(dict(members()[self.NO], lang="en"))
        _, _, k = assess_request(m, date(2027, 1, 15))
        self.assertEqual((k["estimated_years"], k.get("estimated_after_year_end")), ([2026], [2026]))
        doc = self.statement(m, k)
        self.assertIn("<th>Estimate (2.4)</th><td>the earnings for 2026 are the annual base salary on record, as the "
                      "final payroll figure for 2026 is not yet on record: this pension is an estimate, confirmed once "
                      "that figure is recorded</td>", doc)
        fr = self.statement(dict(m, lang="fr"), k)
        self.assertIn("le chiffre définitif de la paie de 2026 n'étant pas encore inscrit", fr)

    def test_after_the_mark_there_is_no_estimate(self):
        """With 2026 marked final: received 2027-01-25, no estimate (as before); received 2026-12-29 after an early
        year-end posting on screen 04, no estimate either (the calendar rule said estimate)."""
        m = screens(members()[self.NO], final=(2026,))
        for received in (date(2027, 1, 25), date(2026, 12, 29)):
            _, _, k = assess_request(m, received)
            self.assertEqual(k["estimated_years"], [], received)
            self.assertNotIn("Estimate (2.4)", self.statement(dict(m, lang="en"), k))

    def test_a_record_read_without_the_year_end_screen_is_an_estimate(self):
        """Fail safe: a record that does not carry the year-end screen cannot show any year final, so every year with
        earnings on record is an estimate, in November as in January."""
        m = dict(members()[self.NO])
        m.pop("year_end", None)
        for received in (date(2026, 11, 25), date(2027, 1, 15)):
            _, _, k = assess_request(m, received)
            self.assertEqual(k["estimated_years"], [2024, 2025, 2026], received)

    def test_a_mark_at_another_figure_is_an_estimate(self):
        """The year-end screen marks 2026 final at another figure than the earnings screen shows (read at different
        moments, or out of step): 2026 stays an estimate and the case goes to the reviewer with both figures. One cent
        apart is apart; the same figure is final."""
        on_record = members()[self.NO]["earnings"]["2026"]
        for base, received in ((on_record - 500, date(2027, 1, 25)), (round(on_record - 0.01, 2), date(2027, 1, 25)),
                               (on_record - 500, date(2026, 12, 29))):
            m = screens(members()[self.NO], final=(2026,))
            m["year_end"]["2026"] = dict(m["year_end"]["2026"], base_paid=base)
            route, reasons, k = assess_request(m, received)
            self.assertEqual(k["estimated_years"], [2026], (base, received))
            self.assertEqual(route, "review")
            self.assertIn(f"the old system's earnings screen shows {on_record:,.2f} for 2026, its year-end screen "
                          f"marks 2026 final at {base:,.2f}: counted as an estimate (plan 2.4)", reasons)
        route, reasons, k = assess_request(screens(members()[self.NO], final=(2026,)), date(2027, 1, 25))
        self.assertEqual((k["estimated_years"], [r for r in reasons if "year-end screen" in r]), ([], []))

    def test_only_true_is_final(self):
        """A mark that is not exactly True (1, "true", "no", "false") shows nothing final, at the desk (estimate and
        recompute) as at the separate calculator."""
        for odd in (1, "true", "no", "false"):
            m = screens(members()[self.NO], final=(2026,))
            m["year_end"] = {y: dict(v, final=odd) for y, v in m["year_end"].items()}
            _, _, k = assess_request(m, date(2027, 1, 25))
            self.assertEqual(k["estimated_years"], [2024, 2025, 2026], odd)
            self.assertEqual(desk_recompute.finals_of(m, [2026]), ({}, [2026]), odd)

    def test_the_separate_calculator_agrees(self):
        """verify/year_end.open_years against the desk, on every generated member retiring 2027-03-01 (where the plan
        gives an amount), for a record with no year-end screen, before the mark, after it, and with the mark at the
        payroll's figure while the earnings screen still shows the salary on record (members in the payroll file),
        received in November and in January."""
        cases, diffs, calendar_differs = 0, [], 0
        for no, m in members().items():
            if verify.oracle.expected(m, "2027-03-01", cpm_path="/nonexistent")["monthly"] is None:
                continue                                                          # no amount: nothing is estimated
            for screen in ("none", "before", "after", "out_of_step"):
                if screen in ("after", "out_of_step") and no not in payroll():
                    continue
                rec = (dict(m) if screen == "none" else screens(m, final=() if screen == "before" else (2026,)))
                if screen == "out_of_step":     # F10 posted with the payroll's figure, F8 still the salary on record
                    rec["year_end"]["2026"] = dict(rec["year_end"]["2026"], base_paid=payroll()[no]["base_paid"])
                want = verify.open_years(m, "2027-03-01", rec.get("year_end"))
                for received in (date(2026, 11, 25), date(2027, 1, 15)):
                    _, _, k = assess_request(rec, received)
                    if k is None:
                        continue
                    cases += 1
                    if k["estimated_years"] != want:
                        diffs.append((no, screen, received, k["estimated_years"], want))
                    if want != [y for y in k["fae_years"] if y >= received.year]:     # the calendar rule before R36
                        calendar_differs += 1
        print(f"\nR36 agreement: {cases} cases, {len(diffs)} differences, {calendar_differs} where the calendar "
              f"rule would differ", file=sys.stderr)
        self.assertGreater(cases, 1000)
        self.assertGreater(calendar_differs, 500)
        self.assertEqual(diffs[:5], [])


class EstimateRecomputedLater(unittest.TestCase):
    """R36 through the desk: a January statement made before the final mark is recomputed once the mark is there."""
    setUp, tearDown, post, drive = DeskFlow.setUp, DeskFlow.tearDown, DeskFlow.post, DeskFlow.drive

    def test_a_january_statement_is_recomputed(self):
        m = screens(dict(members()["VB100002"], lang="en"))
        _, _, k = assess_request(m, date(2027, 1, 12))
        self.assertEqual(k["estimated_years"], [2026])
        con = self.desk.db()
        cur = con.execute("INSERT INTO cases (request_id, ref, source, sender, text, received, state, route, member, "
                          "extracted, calc, legacy_no, created, updated) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
                          ("r-jan", "ST-00000000000000JA", "form", m["email"], "", "2027-01-12", "sent", "clean",
                           json.dumps(m), json.dumps({"request_type": "retirement", "member_no": m["member_no"],
                                                      "surname": m["surname"], "date_of_birth": m["dob"],
                                                      "requested_retirement_date": "2027-03-01", "has_spouse": "yes",
                                                      "language": "en"}),
                           json.dumps(k), "R-000001", "2027-01-12T15:00:00Z", "2027-01-12T15:00:00Z"))
        con.execute("INSERT INTO events VALUES (?,?,?,?)", (cur.lastrowid, "2027-01-12T15:00:00Z", "sent", ""))
        con.commit()
        self.post("/clock", {"today": "2027-01-20"})                              # 2026 over: due (R31)
        rid = self.post("/recompute/scan")[1]["opened"][0]
        c = self.drive(rid, m)                                                    # no final mark yet: waits
        self.assertEqual(c["state"], "awaiting_final")
        self.assertEqual(self.post("/recompute/scan")[1]["rechecked"], [rid])
        entry = payroll()["VB100002"]
        now = dict(m, earnings=dict(m["earnings"], **{"2026": entry["base_paid"]}),
                   year_end=dict(m["year_end"], **{"2026": {"base_paid": entry["base_paid"], "bonus": entry["bonus"],
                                                           "last_pay": "2026-12-24", "final": True}}))
        c = self.drive(rid, now, ex="e2")                                         # the mark is there: recomputed
        self.assertEqual((c["route"], c["calc"]["changed"], c["calc"]["payments_at_estimate"]), ("review", True, 0))
        self.assertEqual(c["calc"]["original"]["monthly"], k["monthly"])
        self.assertLess(c["calc"]["monthly"], k["monthly"])                       # 28 days of unpaid leave in 2026


# ---------- n8n and the old system ----------

class Workflows(unittest.TestCase):
    def load(self, fn):
        with open(os.path.join(ROOT, "n8n", "workflows", fn), encoding="utf-8") as f:
            return json.load(f)

    def test_the_desk_decides_where_a_case_goes(self):
        wf = self.load("process-case.json")
        names = {n["name"]: n for n in wf["nodes"]}
        self.assertNotIn("Clean?", names)
        route = [r["outputKey"] for r in names["Route"]["parameters"]["rules"]["values"]]
        self.assertEqual(route, ["enter", "queue", "send"])
        outs = [[e["node"] for e in o] for o in wf["connections"]["Route"]["main"]]
        again = "Read the register again (screens)"
        # version 3.1: "enter" goes to the desk's check before the entry, which alone leads to the robot's entry
        entry = "Check before the entry"
        self.assertEqual(outs, [[entry], ["Queue for the reviewer"], [again]])
        outs = [[e["node"] for e in o] for o in wf["connections"]["After review"]["main"]]
        # R92 (after review): "cancel", any decision but approval on a case whose status an earlier pass wrote
        self.assertEqual(outs, [[entry], [again], ["Cancel the status (screens)"]])
        self.assertEqual([[e["node"] for e in o] for o in wf["connections"][entry]["main"]],
                         [["Enter in the old system (screens)"]])
        # every way to the mail passes through the register's second read, then the mailing's own checks (R92,
        # version 3.0: before the status is set), then the status set and read back where one is due
        def into(node):
            return sorted(src for src, c in wf["connections"].items() for o in c["main"] for e in o if e["node"] == node)
        check, ask = "Check before the status", "Status to set?"
        self.assertEqual(into(check), [again])
        self.assertEqual(into(ask), [check])
        self.assertEqual(into("Set the status (screens)"), [ask])
        self.assertEqual(into("Save status"), ["Set the status (screens)"])
        self.assertEqual(into("Prepare mail"), ["Save status", ask])
        self.assertEqual([[e["node"] for e in o] for o in wf["connections"][ask]["main"]],
                         [["Set the status (screens)"], ["Prepare mail"]])
        self.assertEqual(into(again), ["After cancellation", "After review", "Next step", "Route", "Save entry"])
        self.assertIn("register: {status: $json.statusCode, body: $json.body} }", names[check]["parameters"]["jsonBody"])
        self.assertIn("register: {status: $('Read the register again (screens)').item.json.statusCode, "
                      "body: $('Read the register again (screens)').item.json.body} }",
                      names["Prepare mail"]["parameters"]["jsonBody"])
        self.assertTrue(names["Check before the status"]["parameters"]["url"].endswith("/release"))
        self.assertEqual(names["Set the status (screens)"]["parameters"]["url"], "http://bot:8080/status")

    def test_recompute_workflow(self):
        wf = self.load("recompute.json")
        names = {n["name"]: n for n in wf["nodes"]}
        self.assertEqual(names["Every morning"]["type"], "n8n-nodes-base.scheduleTrigger")
        self.assertEqual(names["Scan now (tests)"]["parameters"]["authentication"], "headerAuth")
        self.assertEqual(names["Start processing"]["credentials"]["httpHeaderAuth"]["id"], "StLocalHook00001")
        self.assertEqual(wf["settings"]["errorWorkflow"], "StDeskErrors0001")
        with open(os.path.join(ROOT, "scripts", "up.sh"), encoding="utf-8") as f:
            self.assertIn("StDeskRecompute1", f.read())


class OldSystem(unittest.TestCase):
    """The simulated old system (FICTIONAL) on a loopback port, seeded with the first 40 generated members and the
    payroll's year-end file; no test of its own."""

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        seed = os.path.join(self.tmp.name, "members.json")
        raw = generated()
        with open(seed, "w", encoding="utf-8") as f:
            json.dump({"members": raw["members"][:40], "payroll_year_end": raw["payroll_year_end"]}, f)
        env = {"LEGACY_DB": os.path.join(self.tmp.name, "legacy.sqlite"), "LEGACY_SEED": seed, "LEGACY_BUSY_RATE": "0"}
        with mock.patch.dict(os.environ, env):
            spec = importlib.util.spec_from_file_location("legacy_ye", os.path.join(ROOT, "services", "legacy", "legacy.py"))
            self.legacy = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(self.legacy)
        self.legacy.init()
        from http.server import ThreadingHTTPServer
        self.srv = ThreadingHTTPServer(("127.0.0.1", 0), self.legacy.H)
        threading.Thread(target=self.srv.serve_forever, daemon=True).start()
        self.base = f"http://127.0.0.1:{self.srv.server_address[1]}"
        self.web = urllib.request.build_opener(urllib.request.HTTPCookieProcessor(http.cookiejar.CookieJar()))
        self.web.open(self.base + "/login", urllib.parse.urlencode({"USERID": "DESKBOT", "PASSWD": "local-test"}).encode())

    def tearDown(self):
        self.srv.shutdown()
        self.srv.server_close()
        self.tmp.cleanup()

    def get(self, path):
        return self.web.open(self.base + path).read().decode("latin-1")

    def post(self, path, form):
        import re
        page = self.get(path if path != "/paie/confirm" else "/paie/cloture")
        token = re.search(r'name="TKN" value="([0-9a-f]+)"', page).group(1)
        return self.web.open(self.base + path, urllib.parse.urlencode(dict(form, TKN=token)).encode()).read().decode("latin-1")

    def close(self, year):
        import re
        page = self.post("/paie/cloture", {"ANNEE": year})
        m = re.search(r'name="TKN" value="([0-9a-f]+)"', page)
        if not m:
            return page
        return self.web.open(self.base + "/paie/confirm", urllib.parse.urlencode(
            {"TKN": m.group(1), "ANNEE": year, "CONF": "O"}).encode()).read().decode("latin-1")

    def moved(self):
        """A member whose payroll figure for 2026 differs from the salary on record."""
        p, ms = payroll(), members()
        return next(no for no in list(ms)[:40] if p.get(no) and p[no]["base_paid"] != ms[no]["earnings"]["2026"])


class OldSystemYearEnd(OldSystem):
    """The old system's screen 04 posts the payroll's year-end file once; F8 then shows the base salary paid and
    F10 the final mark, the bonus apart."""

    def test_years_before_the_payroll_year_are_final(self):
        """Before any posting, F10 shows each year before the payroll file's year (2026) final at the earnings on
        record, no bonus, no last-pay date; 2026 is not there (plan 2.4 as chosen on R36)."""
        no = self.moved()
        f10, e = self.get(f"/mbr/cloture?MBRNO={no}"), members()[no]["earnings"]
        for y in ("2024", "2025"):
            self.assertIn(f"<td>{y}</td><td>{self.legacy.money(e[y])}</td><td>{self.legacy.money(0)}</td><td>-</td>"
                          "<td>DEFINITIF</td>", f10)
        self.assertNotIn("<td>2026</td>", f10)

    def test_close_the_year(self):
        p, ms = payroll(), members()
        bonus = next(no for no in list(ms)[:40] if p.get(no, {}).get("bonus"))
        moved = next(no for no in list(ms)[:40] if p.get(no) and p[no]["base_paid"] != ms[no]["earnings"]["2026"])
        self.assertNotIn("<td>2026</td>", self.get(f"/mbr/cloture?MBRNO={moved}"))     # nothing final before
        self.assertIn(self.legacy.money(ms[moved]["earnings"]["2026"]), self.get(f"/mbr/gains?MBRNO={moved}"))
        self.assertIn("ERR 051", self.close("2025"))                                    # no payroll file for 2025
        done = self.close("2026")
        self.assertIn("GAINS 2026 CLOTURES", done)
        self.assertIn(self.legacy.money(p[moved]["base_paid"]), self.get(f"/mbr/gains?MBRNO={moved}"))
        f10 = self.get(f"/mbr/cloture?MBRNO={bonus}")
        self.assertIn(f"<td>2026</td><td>{self.legacy.money(p[bonus]['base_paid'])}</td><td>"
                      f"{self.legacy.money(p[bonus]['bonus'])}</td><td>24122026</td><td>DEFINITIF</td>", f10)
        self.assertIn("ERR 052", self.close("2026"))                                    # once only


class _Tables(HTMLParser):
    """The cells of each table with an id, row by row: what a browser's "#id tr" then "td" selects."""

    def __init__(self, html):
        super().__init__(convert_charrefs=True)
        self.tables, self.cur, self.row, self.cell = {}, None, None, None
        self.feed(html)

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if tag == "table" and a.get("id"):
            self.cur = self.tables.setdefault(a["id"], [])
        elif tag == "tr" and self.cur is not None:
            self.row = []
            self.cur.append(self.row)
        elif tag == "td" and self.row is not None:
            self.cell = []

    def handle_endtag(self, tag):
        if tag == "td" and self.cell is not None:
            self.row.append("".join(self.cell).strip())
            self.cell = None
        elif tag == "tr":
            self.row = None
        elif tag == "table":
            self.cur = None

    def handle_data(self, data):
        if self.cell is not None:
            self.cell.append(data)


class _Text:
    def __init__(self, text):
        self.text = text

    def inner_text(self):
        return self.text


class _Row:
    def __init__(self, cells):
        self.cells = cells

    def query_selector_all(self, sel):
        return [_Text(c) for c in self.cells]


class ScreenPage:
    """A stand-in for the robot's browser page: each page is the simulated old system's own HTML, fetched with a
    signed-in session; `before(path)` runs before a page loads, `alter(path, html)` rewrites what it shows."""

    def __init__(self, fetch, before=None, alter=None):
        self.fetch, self.before, self.alter = fetch, before, alter or (lambda path, html: html)
        self.visits, self.url, self.html = [], "", ""

    def goto(self, url):
        path = urllib.parse.urlsplit(url).path
        if self.before:
            self.before(path)
        self.visits.append(path)
        self.url, self.html = url, self.alter(path, self.fetch(url))

    def content(self):
        return self.html

    def query_selector_all(self, sel):
        return [_Row(r) for r in _Tables(self.html).tables.get(sel.split()[0].lstrip("#"), [])]


class _Anything:
    """Stands in for playwright's objects at the robot's import (no browser is started)."""

    def __getattr__(self, name):
        return _Anything()

    def __call__(self, *a, **k):
        return _Anything()


class RobotReadsTheYearEnd(OldSystem):
    """services/bot/bot.py's read_member, the code the stack runs, against the simulated old system's screens
    (plan 2.4 as chosen on R36): F10 read before F8, and every unreadable year-end screen fails safe."""

    def setUp(self):
        super().setUp()
        fake = types.ModuleType("playwright.sync_api")
        fake.sync_playwright = _Anything()
        pkg = types.ModuleType("playwright")
        pkg.sync_api = fake
        with mock.patch.dict(sys.modules, {"playwright": pkg, "playwright.sync_api": fake}):
            spec = importlib.util.spec_from_file_location("bot_under_test", os.path.join(ROOT, "services", "bot", "bot.py"))
            self.bot = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(self.bot)
        self.bot.LEGACY = self.base

    def read(self, no, before=None, alter=None):
        self.bot.page = ScreenPage(lambda url: self.web.open(url).read().decode("latin-1"), before, alter)
        return self.bot.read_member(no)

    def test_before_any_posting(self):
        no = self.moved()
        r = self.read(no)
        self.assertEqual({y: v["final"] for y, v in r["year_end"].items() if y in ("2024", "2025", "2026")},
                         {"2024": True, "2025": True})
        self.assertEqual(r["year_end"]["2025"]["base_paid"], members()[no]["earnings"]["2025"])
        self.assertEqual(calc.estimated_years(r, [2024, 2025, 2026]), [2026])

    def test_the_year_end_screen_is_read_before_the_earnings(self):
        self.read(self.moved())
        v = self.bot.page.visits
        self.assertLess(v.index("/mbr/cloture"), v.index("/mbr/gains"), v)

    def test_a_posting_between_the_reads_is_never_final(self):
        """Screen 04 posts 2026 between the robot's two reads: whatever the order, no year counts as final at a
        figure other than its mark's, and 2026 is an estimate."""
        no, done = self.moved(), []

        def before(path):
            if path in ("/mbr/gains", "/mbr/cloture") and not done and \
                    {"/mbr/gains", "/mbr/cloture"} & set(self.bot.page.visits):
                done.append(self.close("2026"))
        r = self.read(no, before)
        self.assertTrue(done)
        est = calc.estimated_years(r, [2024, 2025, 2026])
        self.assertIn(2026, est)
        for y in {2024, 2025, 2026} - set(est):
            self.assertEqual(r["year_end"][str(y)]["base_paid"], r["earnings"][str(y)], y)

    def test_an_unreadable_year_end_screen_fails_safe(self):
        import re
        no = self.moved()
        for what, alter in (
                ("no table", lambda p, h: h.replace('id="cloture"', 'id="other"') if p == "/mbr/cloture" else h),
                ("header only", lambda p, h: re.sub(r"<tr><td>\d{4}</td>.*?</tr>", "", h) if p == "/mbr/cloture" else h)):
            r = self.read(no, alter=alter)
            self.assertEqual(r["year_end"], {}, what)
            self.assertEqual(calc.estimated_years(r, [2024, 2025, 2026]), [2024, 2025, 2026], what)
        for what, alter in (
                ("PROVISOIRE", lambda p, h: h.replace("<td>DEFINITIF</td>", "<td>PROVISOIRE</td>", 1) if p == "/mbr/cloture" else h),
                ("a four-cell row", lambda p, h: h.replace("<td>-</td>", "", 1) if p == "/mbr/cloture" else h),
                ("an unreadable amount", lambda p, h: re.sub(r"(<tr><td>\d{4}</td><td>)[^<]*", r"\1N/D", h, count=1)
                 if p == "/mbr/cloture" else h)):
            with self.assertRaises((RuntimeError, ValueError), msg=what):
                self.read(no, alter=alter)


if __name__ == "__main__":
    unittest.main()
