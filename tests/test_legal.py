"""Unit checks of the desk's legal checks (services/desk/legal.py, docs/legal-checks.md) on synthetic tables:
no value of the CIA's workbook is kept in this repository, so none appears here."""
import os
import sys
import tempfile
import unittest
import zipfile
from datetime import date
from decimal import Decimal

HERE = os.path.dirname(os.path.abspath(__file__))
os.environ.setdefault("RULES", os.path.join(HERE, "..", "rules"))
os.environ.setdefault("FIGURES", os.path.join(HERE, "..", "rules", "figures.json"))
sys.path.insert(0, os.path.join(HERE, "..", "services", "desk"))
import calc   # noqa: E402
import legal  # noqa: E402


def flat_table(q):
    """A table with the same q at every age below 115 and no improvement."""
    ages = range(18, 116)
    base = {s: {a: (1.0 if a == 115 else q) for a in ages} for s in ("M", "F")}
    return {"q": base, "scale": {s: {a: {y: 0.0 for y in range(2000, 2031)} for a in ages} for s in ("M", "F")}}


MEMBER = {"member_no": "T1", "sex": "M", "dob": "1966-05-01", "joined": "2000-01-01", "spouse": None}
RATES = ("2026-10", Decimal("3.70"), Decimal("4.15"))


class Annuity(unittest.TestCase):
    def test_no_deaths_is_an_annuity_certain(self):
        v = legal.discount(Decimal("0.04"), Decimal("0.04"), 300)
        px = [1.0] * 301
        closed = (1 - (1.04 ** (-1 / 12)) ** 301) / (1 - 1.04 ** (-1 / 12))
        self.assertAlmostEqual(legal.annuity(v, px, None, 0), closed, places=6)

    def test_certain_death_pays_the_60_guaranteed_months(self):
        v = legal.discount(Decimal("0.04"), Decimal("0.04"), 300)
        px = [1.0] + [0.0] * 300
        self.assertAlmostEqual(legal.annuity(v, px, None, 0), sum(v[:60]), places=9)

    def test_survivor_gets_60_percent_after_the_member(self):
        v = [1.0] * 3
        self.assertAlmostEqual(legal.annuity(v, [1.0, 0.0, 0.0], [1.0, 1.0, 1.0], 0), 1 + 0.6 + 0.6)


class Rates(unittest.TestCase):
    def test_month_before_else_latest(self):
        self.assertEqual(legal.rates_month(date(2027, 3, 1))[0], "2026-10")
        self.assertEqual(legal.rates_month(date(2026, 8, 1))[0], "2026-07")
        with self.assertRaises(legal.Unavailable):
            legal.rates_month(date(2026, 5, 1))

    def test_annualized_floored_rounded(self):
        r1, r2 = legal.interest(Decimal("3.70"), Decimal("4.15"), Decimal(0), Decimal(0))
        self.assertEqual((r1, r2), (Decimal("0.037"), Decimal("0.044")))
        self.assertEqual(legal.round_10bp(Decimal("0.0365")), Decimal("0.037"))      # half up
        self.assertEqual(legal.round_10bp(Decimal("-0.01")), Decimal("0.000"))       # floored at 0


class Checks(unittest.TestCase):
    def test_s72_passes_for_a_mild_reduction_and_fails_for_a_harsh_one(self):
        start, nrd = date(2027, 3, 1), date(2031, 6, 1)
        ok = legal.s72(MEMBER, start, nrd, 30000.0, 30000.0 * (1 - 0.0025 * 24), flat_table(0.01), RATES)
        bad = legal.s72(MEMBER, start, nrd, 30000.0, 30000.0 * 0.5, flat_table(0.01), RATES)
        self.assertTrue(ok["pass"])
        self.assertFalse(bad["pass"])
        self.assertEqual(len(ok["corners"]), 4)
        self.assertEqual(ok["rates_month"], "2026-10")

    def test_s8503_limit(self):
        m = {**MEMBER, "dob": "1968-01-01", "joined": "2010-01-01"}     # 59 at the start: age 60 ends Y
        r = legal.s8503(m, date(2027, 1, 1), 40000.0, 40000.0 * (1 - 0.0025 * 12))
        self.assertEqual((r["y_months"], r["pass"]), (12, True))
        r = legal.s8503(m, date(2027, 1, 1), 40000.0, 40000.0 * (1 - 0.0025 * 11))
        self.assertFalse(r["pass"])


class Refusals(unittest.TestCase):
    def setUp(self):
        self.keep = legal.WORKBOOK, legal._TABLE
        legal._TABLE = None

    def tearDown(self):
        legal.WORKBOOK, legal._TABLE = self.keep

    def test_wrong_workbook_is_refused(self):
        with tempfile.NamedTemporaryFile(suffix=".xlsx") as f:
            f.write(b"not the CIA's workbook")
            f.flush()
            legal.WORKBOOK = f.name
            with self.assertRaises(legal.Unavailable):
                legal.table()

    def test_missing_sheet_is_refused(self):
        with tempfile.NamedTemporaryFile(suffix=".xlsx") as f:
            with zipfile.ZipFile(f.name, "w") as z:
                z.writestr("xl/workbook.xml", '<workbook xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main" '
                           'xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships"><sheets>'
                           '<sheet name="CPM2014" sheetId="1" r:id="rId1"/></sheets></workbook>')
                z.writestr("xl/_rels/workbook.xml.rels", '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
                           '<Relationship Id="rId1" Target="worksheets/sheet1.xml"/></Relationships>')
                z.writestr("xl/worksheets/sheet1.xml", '<worksheet xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main"><sheetData/></worksheet>')
            with self.assertRaises(legal.Unavailable):
                legal.parse_workbook(f.name)

    def test_a_check_that_cannot_run_sends_the_case_to_review(self):
        legal.WORKBOOK = "/nonexistent/cpm2014-tables1.xlsx"
        m = {**MEMBER, "earnings": {}}
        k = {"normal_annual": 30000.0, "ita_cap_annual": None, "annual": 28000.0}
        reasons = calc.legal_checks(m, date(2027, 3, 1), date(2031, 6, 1), k)
        self.assertTrue(any("s. 72 check could not run" in r for r in reasons), reasons)


if __name__ == "__main__":
    unittest.main()
