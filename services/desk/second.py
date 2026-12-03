"""The second calculator at run time (plan 9.12 as amended 2026-12-02, Reading R84): every termination the desk
computes is computed again by the separate calculator, verify/termination.py, and the two are compared on every
figure the statement prints and the dates that drive them (the form and the service in years included, since the
review of 2026-12-02); every figure of the case's kind must be there. The statement as mailed is then read back
against the separate calculator's figures (printed.py, straight.statement_as_mailed).

Independence: the separate calculator runs in a process of its own (verify_call.py, `python -I`), from its own
folder, and is given only what the desk was given: the member's record as the robot read it from the old system's
screens, the last day the request states, the day the request was received, and the channel. Never a figure the
desk computed. A difference, an error, a timeout, a figure only one side has, or a reason the separate calculator
gives for a person to look: no agreement, and the case goes to the reviewer with both figures.
"""
import json
import os
import subprocess
import sys
from decimal import Decimal, ROUND_HALF_UP

HERE = os.path.dirname(os.path.abspath(__file__))
# In the container the desk is /app and the separate calculator is mounted at /verify; in the checkout, ../../verify.
VERIFY_DIR = os.path.abspath(os.environ.get("VERIFY_DIR") or os.path.join(HERE, "..", "..", "verify"))
TIMEOUT = int(os.environ.get("SECOND_CALCULATOR_TIMEOUT", "40"))


def run(member, stated, received, channel):
    """The separate calculator's result for this termination: (result, None) or (None, why it gave none)."""
    q = {"member": {k: member.get(k) for k in ("dob", "joined", "earnings", "spouse", "sex") if k in member},
         "termination_date": stated.isoformat(),
         "request": {"termination_date": stated.isoformat(), "received": received.isoformat(),
                     "record_last_day": member.get("employment_last_day"), "channel": channel}}
    env = {"PATH": os.environ.get("PATH", "/usr/bin:/bin")}
    wb = os.environ.get("CPM2014_XLSX") or os.environ.get("CPM_WORKBOOK")
    if wb:
        env["CPM2014_XLSX"] = wb
    try:
        p = subprocess.run([sys.executable, "-I", "-B", os.path.join(HERE, "verify_call.py"), VERIFY_DIR],
                           input=json.dumps(q), capture_output=True, text=True, timeout=TIMEOUT, env=env)
    except (OSError, subprocess.TimeoutExpired) as e:
        return None, f"the separate calculator did not run ({e.__class__.__name__})"
    if p.returncode != 0:
        last = (p.stderr.strip().splitlines() or ["no message"])[-1]
        return None, f"the separate calculator refused: {last[:300]}"
    try:
        return json.loads(p.stdout), None
    except ValueError:
        return None, "the separate calculator's answer could not be read"


def cents(x):
    if x is None:
        return None
    return Decimal(repr(x) if isinstance(x, float) else str(x)).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)


def places(x, n=4):
    """A figure at the n places the statement prints, half up from its decimal text."""
    if x is None:
        return None
    return Decimal(repr(x) if isinstance(x, float) else str(x)).quantize(Decimal(1).scaleb(-n), rounding=ROUND_HALF_UP)


def exact(x):
    return None if x is None else Decimal(repr(x) if isinstance(x, float) else str(x))


def same(x):
    return x


REFUND = {"to be determined with the published spreads": "to be determined"}


def pairs(k, o):
    """(figure, the desk's, the separate calculator's) for every figure the statement prints and every date that drives
    them, each side brought to the precision the statement prints (money to the cent). docs/termination.md 10 and 11."""
    s8517, s66, s143 = o.get("s8517") or {}, o.get("s66") or {}, o.get("s143") or {}
    out = [("termination_date", k.get("termination_date"), o.get("termination_date"), same),
           ("valuation_date", k.get("valuation_date"), o.get("valuation_date"), same),
           ("statement_due", k.get("statement_due"), o.get("statement_due"), same),
           ("transfer_right", k.get("transfer_right"), o.get("transfer_right"), same),
           ("normal_retirement_date", k.get("normal_retirement_date"), o.get("normal_retirement_date"), same),
           ("transfer_cutoff", k.get("transfer_cutoff"), o.get("transfer_cutoff"), same),
           ("service_months", k.get("service_months"), o.get("service_months"), same),
           # printed "N months = Y.YYYY": the years at the four places printed, from the separate calculator's months
           ("service_years", k.get("service_years"),
            None if o.get("service_months") is None else Decimal(o["service_months"]) / 12, places),
           ("fae_years", k.get("fae_years"), o.get("fae_years"), same),
           ("fae", k.get("fae"), o.get("fae_cents"), cents),
           ("deferred_annual", k.get("deferred_annual"), o.get("deferred_annual_cents"), cents),
           ("deferred_monthly", k.get("deferred_monthly"), o.get("deferred_monthly_cents"), cents),
           ("earliest_start", k.get("earliest_start"), o.get("earliest_start"), same),
           ("earliest_unreduced", k.get("earliest_unreduced"), o.get("earliest_unreduced"), same),
           ("unreduced_offered", k.get("unreduced_offered"), o.get("unreduced_offered"), same)]
    if k.get("immediate") or o.get("in_scope") is False:
        opts_k, opts_o = k.get("options") or [], o.get("options") or []
        out.append(("options", len(opts_k), len(opts_o), same))
        for i, (a, b) in enumerate(zip(opts_k, opts_o)):
            out += [(f"options[{i}].commencement", a.get("commencement"), b.get("commencement"), same),
                    (f"options[{i}].reduction_months", a.get("reduction_months"), b.get("reduction_months"), same),
                    (f"options[{i}].annual", a.get("annual"), b.get("annual_cents"), cents),
                    (f"options[{i}].monthly", a.get("monthly"), b.get("monthly_cents"), cents)]
        first = opts_o[0] if opts_o else {}
        out += [("earliest_reduction_months", k.get("earliest_reduction_months"), first.get("reduction_months"), same),
                ("earliest_annual", k.get("earliest_annual"), first.get("annual_cents"), cents),
                ("earliest_monthly", k.get("earliest_monthly"), first.get("monthly_cents"), cents)]
        if not opts_k and not opts_o:
            # no start date to offer on either side (a request received on or after the NRD: a postponed pension,
            # plan 7.1): no statement is drafted, so there is no value, form or s. 66 answer to compare
            return out
        # The value and the s. 66 test past the cutoff (the author's choice of 2026-12-02 from the project's proposed options): the statement prints the
        # threshold and the answer, not the value (R89), but the answer rests on the value, so both ends are compared.
        out += valued(k, o) + [("refund_threshold", k.get("refund_threshold"), s66.get("threshold"), cents),
                               ("refund", k.get("refund"), REFUND.get(s66.get("right"), s66.get("right")), same)]
        return out
    fp, bal, cash = k.get("first_payment") or [None, None], k.get("balance") or [None, None], \
        k.get("cash_above_limit") or [None, None]
    out += valued(k, o) + [
            ("degree_of_solvency", k.get("degree_of_solvency"), s143.get("degree"), exact),
            ("first_payment low", fp[0], s143.get("first_payment_low"), cents),
            ("first_payment high", fp[1], s143.get("first_payment_high"), cents),
            ("balance low", bal[0], s143.get("balance_low"), cents),
            ("balance high", bal[1], s143.get("balance_high"), cents),
            ("age_8517", k.get("age_8517"), s8517.get("age"), places),
            ("factor_8517", k.get("factor_8517"), s8517.get("factor"), places),
            ("limit_8517", k.get("limit_8517"), s8517.get("limit"), cents),
            ("cash_above_limit low", cash[0], s8517.get("cash_excess_low"), cents),
            ("cash_above_limit high", cash[1], s8517.get("cash_excess_high"), cents),
            ("refund_threshold", k.get("refund_threshold"), s66.get("threshold"), cents),
            ("refund", k.get("refund"), REFUND.get(s66.get("right"), s66.get("right")), same)]
    return out


def valued(k, o):
    """The form valued (plan 6), the rates month, the four rates and the value at the two ends of the band."""
    ends_k = k.get("ends") or [{}, {}]
    corners = o.get("corners") or [{}, {}]
    v = o.get("value") or {}
    forms = o.get("forms_valued") or []
    return [("form", k.get("form"), ("JS60" if "JS60" in forms else "G060") if forms else None, same),  # plan 6
            ("rates_month", k.get("rates_month"), o.get("rates_month"), same),
            ("rate_10y at 0%", ends_k[0].get("rate_10y"), corners[0].get("r1"), exact),
            ("rate_after at 0%", ends_k[0].get("rate_after"), corners[0].get("r2"), exact),
            ("rate_10y at 1.5%", ends_k[-1].get("rate_10y"), corners[1].get("r1"), exact),
            ("rate_after at 1.5%", ends_k[-1].get("rate_after"), corners[1].get("r2"), exact),
            ("low", k.get("low"), v.get("low"), cents),
            ("high", k.get("high"), v.get("high"), cents)]


def jsonable(y):
    return str(y) if isinstance(y, Decimal) else y


def compare(k, o, error=None):
    """The agreement record kept on the case: agree only when the separate calculator ran, gave no reason for a person,
    and every figure of the case's kind is there and equal at the precision printed; a figure present on one side only
    is a difference, and one neither side gives is not compared, so `compared` falls short of `expected` and there is
    no agreement (a date both sides lost would print "None"). `figures` keeps the separate calculator's figures, which
    the statement as mailed is read back against (printed.py)."""
    if error or o is None:
        return {"agree": False, "ran": False, "error": error or "no result", "compared": 0, "expected": None,
                "differences": [], "reasons": [], "figures": {}}
    diffs, n, figures = [], 0, {}
    every = pairs(k, o)
    for name, a, b, norm in every:
        x, y = (None if a is None else norm(a)), (None if b is None else norm(b))
        figures[name] = jsonable(y)
        if x is None and y is None:          # neither side has the figure (no value past the cutoff, say)
            continue
        n += 1
        if x is None or y is None or x != y:
            diffs.append({"figure": name, "desk": None if a is None else str(x), "second": None if b is None else str(y)})
    reasons = list(o.get("review_reasons") or [])
    return {"agree": not diffs and not reasons and n == len(every), "ran": True, "error": None, "compared": n,
            "expected": len(every), "differences": diffs, "reasons": reasons, "figures": figures}


def check(k, member, stated, received, channel):
    o, error = run(member, stated, received, channel)
    return compare(k, o, error)


def reason_lines(rec):
    """What the reviewer reads when the two calculators do not agree."""
    if not rec.get("ran"):
        return [f"plan 9.12 (amended): the separate calculator gave no result ({rec.get('error')})"]
    out = [f"plan 9.12 (amended): the two calculators differ on {d['figure']}: desk {d['desk']}, separate calculator "
           f"{d['second']}" for d in rec.get("differences") or []]
    out += [f"plan 9.12 (amended): the separate calculator refers the case: {r}" for r in rec.get("reasons") or []]
    if rec.get("expected") is not None and rec.get("compared") != rec.get("expected"):
        out.append(f"plan 9.12 (amended): only {rec.get('compared')} of the {rec.get('expected')} figures were given by "
                   "either calculator")
    return out
