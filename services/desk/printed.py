"""The statement as mailed, read back (plan 9.12 as amended, Reading R84; added after the review of 2026-12-02).

The termination statement a straight-through case mails is rendered from the stored calculation by
termination_statement.render. Nothing in the comparison of the two calculators (second.py) reads that text, so a
rendering error (a row printing the wrong figure, two figures swapped) would be mailed unseen. This module reads the
rendered statement back, row by row, and checks every figure printed in each row against the separate calculator's
figures (second.compare keeps them), the form against the record's spouse, the member's own data against the record,
and the plan's dated lines against the plan data.

It is written apart from the renderer: it knows each row only by the plan or statute section its label cites, and
each figure only by its printed shape (money "1,234.56 $" or "1 234,56 $", a date, a month, a number at four places,
a percentage, a count of months, a list of years). Each row's figures of each shape must be exactly those expected, in
order: a missing, extra, moved or swapped figure is a problem. A rate printed at 0.1% is equal when it is the separate
calculator's rate at the precision printed.

Only the statement with a transfer value (a member before the transfer cutoff) is read back: a case past the cutoff
always carries reasons the old system cannot settle (docs/termination.md section 11) and goes to a person.

What it does not read: the statement's prose (the form's wording, "a year" and "a month", "unreduced", the 90-day and
other deadlines, the member's name and sex). A template edit there is caught only by the golden statements at test
time (tests/golden/termination-statement-*.html, byte for byte), not at run time.
"""
import html as htmlmod
import re
from decimal import Decimal

ROW = re.compile(r"<tr><th>(.*?)</th><td>(.*?)</td></tr>", re.S)
TAG = re.compile(r"<[^>]+>")
SHAPES = {
    "money": re.compile(r"(?<![\d., ])(\d{1,3}(?:[, ]\d{3})*[.,]\d{2}) \$"),
    "date": re.compile(r"(?<![\d-])(\d{4}-\d{2}-\d{2})(?![\d-])"),
    "month": re.compile(r"(?<![\d-])(\d{4}-\d{2})(?![\d-])"),
    "places4": re.compile(r"(?<![\d.,])(\d+[.,]\d{4})(?![\d])"),
    "percent": re.compile(r"(?<![\d.,])(\d+(?:[.,]\d+)?)\s?%"),
    "months": re.compile(r"(?<![\d.,])(\d+) (?:months|mois)\b"),
    "years": re.compile(r"\((\d{4}(?:, \d{4})*)\)"),
}
# Each row of the transfer statement, in order, by the section its label cites (the same in both languages).
LABELS = ("", "58(1)", "(2.2, 9.1)", "(2.4)", "(4.1, 9.2", "(6)", "(5.2, 5.3, 9.3", "(8.1)", "(9.5", "58(8)",
          "67.4)", "98, 99", "143", "8517", "66", "58(10)", "58(11)", "113, 114")


def text(cell):
    return htmlmod.unescape(TAG.sub("", cell))


def tokens(cell):
    """The figures printed in one row, by shape, in order."""
    t = text(cell)
    out = {}
    for shape, rx in SHAPES.items():
        found = rx.findall(t)
        if shape == "money":
            found = [Decimal(x.replace(",", "").replace(" ", "")) if "." in x[-3:] else
                     Decimal(x.replace(" ", "").replace(",", ".")) for x in found]
        elif shape in ("places4", "percent"):
            found = [Decimal(x.replace(",", ".")) for x in found]
        elif shape == "months":
            found = [int(x) for x in found]
        elif shape == "years":
            found = [[int(y) for y in x.split(", ")] for x in found]
        out[shape] = found
    # a date also matches no month (the lookarounds), and a money amount no four-places number
    return out


def D(x):
    return None if x is None else Decimal(str(x))


def pct(x):
    """A rate as a percentage, exact."""
    return None if x is None else Decimal(str(x)) * 100


def expected(f, member, plan):
    """For each row, {shape: [figure, ...]} as it must print; a percentage given as (exact, places printed)."""
    sp = member.get("spouse")
    form_js = f.get("form") == "JS60"
    rates = [(pct(f.get(n)), 1) for n in ("rate_10y at 0%", "rate_after at 0%", "rate_10y at 1.5%", "rate_after at 1.5%")]
    return [
        {},
        {"date": [f["termination_date"]]},
        {"months": [f["service_months"]], "places4": [D(f["service_years"])]},
        {"money": [D(f["fae"])], "years": [list(f["fae_years"])]},
        {"money": [D(f["deferred_annual"]), D(f["deferred_monthly"])], "date": [f["normal_retirement_date"]]},
        {"percent": [(Decimal(60), 0)]} if form_js else {"months": [60]},
        {"date": [f["earliest_start"], f["unreduced_offered"]], "percent": [(Decimal("0.25"), 2)]},
        {},
        {},
        {"money": [D(f["low"]), D(f["high"])], "date": [f["valuation_date"]],
         "percent": [(Decimal(0), 0), (Decimal("1.5"), 1)]},
        {"month": [f["rates_month"]], "percent": rates},
        {"date": [f["transfer_cutoff"], f["valuation_date"]]},
        {"percent": [(pct(f["degree_of_solvency"]), 0)], "date": [plan["degree_of_solvency"]["as_at"]],
         "money": [D(f["first_payment low"]), D(f["first_payment high"]), D(f["balance low"]), D(f["balance high"])]},
        {"money": [D(f["deferred_annual"]), D(f["limit_8517"]), D(f["cash_above_limit low"]),
                   D(f["cash_above_limit high"])],
         "places4": [D(f["factor_8517"]), D(f["age_8517"])]},
        {"money": [D(f["refund_threshold"])], "percent": [(Decimal(20), 0)]},
        {"date": [member["dob"], member["joined"]] + ([sp["dob"]] if sp else [])},
        {},
        {},
    ]


REFUND = {"yes": ("entitled to a refund", "droit au remboursement"), "no": ("not entitled", "aucun droit"),
          "to be determined": ("to be determined", "à déterminer")}
POLICY = {True: ("has one", "en a une"), False: ("has none", "n'en a pas")}


def check(statement_html, figures, member, plan):
    """The problems found reading the mailed statement back ([] when every row prints what it must)."""
    rows = ROW.findall(statement_html)
    if len(rows) != len(LABELS):
        return [f"the statement has {len(rows)} rows, not the {len(LABELS)} of a statement with a transfer value"]
    try:
        want = expected(figures, member, plan)
    except (KeyError, TypeError, ValueError) as e:
        return [f"a figure the statement prints is not among the separate calculator's ({e.__class__.__name__}: {e})"]
    problems = []
    for i, ((label, cell), (anchor, exp)) in enumerate(zip(rows, zip(LABELS, want))):
        name = text(label)
        if anchor and anchor not in name:
            problems.append(f"row {i + 1} is '{name}', where the row citing {anchor} belongs")
            continue
        got = tokens(cell)
        for shape in SHAPES:
            e = exp.get(shape, [])
            g = got[shape]
            if shape == "percent":
                ok = len(g) == len(e) and all(x is not None and abs(p - x) <= Decimal(5).scaleb(-n - 1) + Decimal("1e-9")
                                              for p, (x, n) in zip(g, e))
                shown = [str(x) for x, _ in e]
            else:
                ok = g == e
                shown = [str(x) for x in e]
            if not ok:
                problems.append(f"row '{name}': {shape} printed {[str(x) for x in g]}, the separate calculator's "
                                f"{shown}")
    cells = [text(c) for _, c in rows]
    if not any(w in cells[14] for w in REFUND.get(figures.get("refund"), ("\0",))):
        problems.append(f"row '{text(rows[14][0])}': the refund answer is not '{figures.get('refund')}'")
    if not any(w in cells[16] for w in POLICY[bool(plan.get("annuity_purchasing_policy"))]):
        problems.append(f"row '{text(rows[16][0])}': the annuity purchasing policy is not as the plan data says")
    if member.get("member_no") and f"({member['member_no']})" not in cells[0]:
        problems.append("the member's number is not on the statement")
    return problems
