"""The year-end recompute of an estimated retirement pension: plan 2.4 (R30) and readings R31 to R36 (the project's, chosen by
the author from its proposals on 2026-12-01, in readings.py), specified in docs/worked-examples.md, "Year-end recompute".

A retirement statement mailed while a final-average-earnings year was not yet final in the old system carries
`estimated_years` (calc.estimated_years, R36): that year counted at the annual base salary on record. Once the year closes (R31), the desk opens a case of its own for the
recompute, tied to the statement by its reference. The process reads the member through the old system's screens, as
the first lookup did, and `assess` recomputes the pension with the same `calc` code. It uses the record the statement
used, with only the estimated years' earnings replaced by the final figures; any other change in the re-read record
is a reason for the reviewer, never folded into the amount. An unchanged amount is confirmed (R32); a changed one goes
to the reviewer (R34) with both amounts and a drafted revised statement, which is a new document. The statement that
was mailed is never rewritten.

FICTIONAL plan and members; not actuarial advice.
"""
import html
from datetime import date, timedelta
from decimal import ROUND_CEILING, ROUND_FLOOR, Decimal

import calc
import readings

CENT = Decimal("0.01")


def dec(x):
    return Decimal(str(x))


# ---------- dates (R31, R33) ----------

def closed_on(year):
    """R31: the first day on which `year` can count as closed (with "final_mark", the final mark is needed too)."""
    if readings.YEAR_CLOSED_BY == "fixed_date":
        return date(year + 1, *readings.FIXED_CLOSE)
    return date(year + 1, 1, 1)


def overdue_on(year):
    """R31: from this day, a year with no final mark raises an alert to the reviewer."""
    return date(year + 1, 1, 1) + timedelta(days=readings.FINAL_FIGURE_OVERDUE_DAYS)


def due(years, today):
    """Whether every estimated year can count as closed on `today` (a Québec calendar date, R27)."""
    return bool(years) and all(today >= closed_on(y) for y in years)


def payments_made(start, today):
    """R33: the monthly payments made at the estimate: one on the first of each month from the retirement date
    (plan 8.2) up to and including `today`, the day they are counted (`recount`)."""
    if today < start:
        return 0
    return (today.year - start.year) * 12 + today.month - start.month + 1


def offset(owed, payment):
    """R33, Act s. 163.1: each later payment is reduced by the greater of 25% of it and 1/12 of the amount owed, at
    most 50% of it, until the overpayment is recovered. The limit is a ceiling the Act sets, so it is rounded down to
    the cent, never up. Returns (per payment, number of payments, the last one)."""
    limit = max(payment * dec(readings.OFFSET_SHARE),
                min(owed / 12, payment * dec(readings.OFFSET_TWELFTH_CAP))).quantize(CENT, rounding=ROUND_FLOOR)
    if limit <= 0:
        return None
    n = (owed / limit).to_integral_value(rounding=ROUND_CEILING)
    return {"per_payment": float(limit), "payments": int(n), "last": float(owed - limit * (n - 1))}


def recount(k, day):
    """R33: the payments made at the estimate counted to `day`, with the adjustment and the s. 163.1 offset that
    follow from them. The desk counts to its own day wherever the figures are shown before mailing (the reviewer's page
    and the unmailed statement, `desk.shown`), at approval and when mailing begins; an approval holds only for the
    count it saw, and a payment between approval and mailing sends the case back to the reviewer. So the revised
    statement's "paid with the first payment at the new amount" or "deducted from your next payment" holds on the day
    it is mailed (r. 6 s. 15.20, third paragraph, by analogy: the first payment at the adjusted amount includes the
    adjustment of every payment made since it took effect). Returns a new calculation; one that is not a recompute's
    figures is returned as it is."""
    if k.get("kind") != "recompute" or k.get("monthly") is None or "monthly_difference" not in k:
        return k
    diff = dec(k["monthly_difference"])
    n = payments_made(calc.d(k["retirement_date"]), day) if readings.ADJUST_FROM == "retirement_date" else 0
    adjustment = diff * n if k.get("changed") else Decimal(0)
    recovery = (offset(-adjustment, dec(k["monthly"])) if adjustment < 0
                and readings.OVERPAYMENT_RECOVERY == "offset_s163_1" else None)
    return dict(k, payments_at_estimate=n, payments_through=day.isoformat(), adjustment=float(adjustment),
                offset=recovery)


# ---------- the check ----------

def finals_of(member, years):
    """The final figures the old system shows for `years`, R31's way: {year: {base_paid, bonus, last_pay}} for each
    year that counts as final, and the years that do not."""
    out, missing = {}, []
    shown = (member or {}).get("year_end") or {}
    for y in years:
        f = shown.get(str(y))
        if readings.YEAR_CLOSED_BY == "fixed_date":
            # the earnings on record that day, final mark or not
            out[y] = {"base_paid": (member.get("earnings") or {}).get(str(y)), "bonus": (f or {}).get("bonus"),
                      "last_pay": (f or {}).get("last_pay"), "final_mark": isinstance(f, dict) and f.get("final") is True}
        elif isinstance(f, dict) and f.get("final") is True:   # only True is final (as verify)
            out[y] = {"base_paid": f["base_paid"], "bonus": f.get("bonus") or 0.0, "last_pay": f.get("last_pay"),
                      "final_mark": True}
        else:
            missing.append(y)
    return out, missing


def record_changes(before, now, fae_years, years):
    """What differs between the record the statement used and the one read now, other than the estimated years'
    earnings: each is a reason for the reviewer, and none changes the amount."""
    out = []
    for k, what in (("dob", "date of birth"), ("joined", "date of joining"), ("sex", "sex")):
        if before.get(k) != now.get(k):
            out.append(f"the record's {what} changed since the statement ({before.get(k)} -> {now.get(k)})")
    sb, sn = before.get("spouse"), now.get("spouse")
    if bool(sb) != bool(sn) or (sb and sn and sb.get("dob") != sn.get("dob")):
        out.append("the record's spouse changed since the statement (plan 6)")
    for y in fae_years:
        if y in years:
            continue
        v, w = (before.get("earnings") or {}).get(str(y)), (now.get("earnings") or {}).get(str(y))
        if v != w:
            out.append(f"the record's earnings for {y} changed since the statement ({v} -> {w}); the recompute uses "
                       "the statement's")
    return out


def assess(x, member, today, reasons, ctx):
    """x: the recompute's fields (the original request's, with the statement's reference); member: the record read
    now through the old system's screens; today: the desk's day (R27); reasons: the checks every request went through
    (calc.assess), here the original request's facts against the record read now; ctx: {"original": the retirement
    case, "mailed": the day its statement was mailed}. Returns (route, reasons, calc). Routes: "wait" (no final figure
    yet), "confirm" (unchanged, mail the confirmation), "confirmed" (unchanged, recorded only), "clean" (changed, sent
    untouched under R34), "review", and "dropped" (an overdue alert whose figure has arrived)."""
    orig = ctx.get("original")
    purpose = x.get("purpose") or "recompute"
    base = {"kind": "recompute", "purpose": purpose, "case_ref": x.get("case_ref"),
            "original_case": orig and orig["id"], "recomputed_on": today.isoformat()}
    k0 = (orig or {}).get("calc") or {}
    if not orig or k0.get("kind") or not k0.get("estimated_years") or orig.get("state") != "sent":
        return "review", reasons + ["no sent retirement statement with an estimate carries this reference"], \
            dict(base, stops=["no statement to recompute"])
    years, ret = list(k0["estimated_years"]), calc.d(k0["retirement_date"])
    base.update(years=years, original_legacy_no=orig.get("legacy_no"),
                statement_mailed=ctx["mailed"].isoformat() if ctx.get("mailed") else None)
    finals, missing = finals_of(member, years)
    if purpose == "overdue":                                   # R31: the alert, apart from the recompute itself
        if not missing:
            return "dropped", reasons + ["the final figure has arrived; no alert"], dict(base, missing=[])
        stop = (f"no final figure for {', '.join(map(str, missing))} on the old system's year-end screen "
                f"{readings.FINAL_FIGURE_OVERDUE_DAYS} days after the year closed (R31, overdue since "
                f"{max(overdue_on(y) for y in missing)}); the recompute keeps waiting for it: answer by hand")
        return "review", reasons + [stop], dict(base, missing=missing, stops=[stop])
    if missing:
        return "wait", reasons, dict(base, waiting_for=missing,
                                     overdue_on=max(overdue_on(y) for y in missing).isoformat())
    m0 = orig["member"]
    reasons = list(reasons)
    for y in years:
        f, shown = finals[y], (member.get("earnings") or {}).get(str(y))
        if f["base_paid"] is None:
            return "review", reasons + [f"no earnings on record for {y} (plan 2.4)"], dict(base, stops=["no figure"])
        if readings.YEAR_CLOSED_BY == "final_mark" and shown != f["base_paid"]:
            reasons.append(f"the old system's earnings screen shows {shown} for {y}, its year-end screen "
                           f"{f['base_paid']}: the year-end figure is used")
    reasons += record_changes(m0, member, k0.get("fae_years") or [], years)
    # the record the statement used, with only the estimated years' earnings replaced by the final figures
    used = dict(m0, earnings=dict(m0["earnings"], **{str(y): finals[y]["base_paid"] for y in years}))
    k1, errs = calc.calculate(used, ret)
    if not k1:
        return "review", reasons + errs, dict(base, stops=errs)
    if k1["ita_cap_binds"]:
        reasons.append("Income Tax Regulations s. 8504 maximum binds or is unknown (plan 4.2)")
    dob = calc.d(used["dob"])
    nrd = calc.first_of_month_after(date(dob.year + 65, dob.month, 1))      # plan 2.1
    if ret <= nrd:
        reasons += calc.legal_checks(used, ret, nrd, k1)
    changed = any(k1[f] != k0[f] for f in readings.UNCHANGED_COMPARES)       # R35
    diff = dec(k1["monthly"]) - dec(k0["monthly"])
    lower = diff < 0 or (diff == 0 and dec(k1["annual"]) < dec(k0["annual"]))
    k = dict(k1, **base)
    k.update(finals={str(y): dict(finals[y], on_record=m0["earnings"].get(str(y))) for y in years},
             original={f: k0.get(f) for f in ("monthly", "annual", "survivor_annual", "survivor_monthly", "fae")},
             changed=changed, direction=None if not changed else "lower" if lower else "higher",
             monthly_difference=float(diff), arrears_interest=readings.ARREARS_INTEREST_RATE,
             adjust_from=readings.ADJUST_FROM, no_entry=not changed,
             entry_type="M" if changed else None, entry_date=ret.isoformat())
    k = recount(k, today)
    if changed:
        both = (f"recomputed with the final earnings of {', '.join(map(str, years))}: {k1['monthly']:,.2f} a month "
                f"({k1['annual']:,.2f} a year); the statement mailed {k['statement_mailed']} said {k0['monthly']:,.2f} "
                f"a month ({k0['annual']:,.2f} a year)")
        if k["payments_at_estimate"] and k["adjustment"]:
            # the count is not written here: it moves on the first of each month, and the reviewer's page and the
            # statement show it counted to the desk's day (`recount`)
            both += "; payments were made at the estimate: the adjustment (R33) is on the statement, counted to today"
        rule = readings.REVIEW_LOWER if lower else readings.REVIEW_HIGHER
        if rule:
            reasons.append(f"{'lower' if lower else 'higher'} amount, which goes to the reviewer (R34): {both}")
        elif reasons:
            reasons.append(both)
    if reasons:
        return "review", reasons, k
    if changed:
        return "clean", reasons, k
    return ("confirm" if readings.CONFIRM_UNCHANGED_BY_MAIL else "confirmed"), reasons, k


def drafted(k):
    """A document to send: the figures were recomputed (a revised statement, or the confirmation). An alert, a wait
    or a stop has none."""
    return k.get("purpose") == "recompute" and k.get("monthly") is not None and not k.get("stops")


# ---------- the documents ----------

def render(c, page, money, rows, tools):
    """The revised statement (a changed amount) or the confirmation (unchanged, R32), in the member's language on
    record. rows: desk.retirement_rows; tools: desk.lang_tools. Both are new documents: the retirement statement that
    was mailed is not touched."""
    m, k = c["member"], c["calc"]
    fr, t, cur, cur4, n = tools(m)
    years = ", ".join(map(str, k["years"]))
    head = [(t("Participant", "Member"), f"{html.escape(m['given'])} {html.escape(m['surname'])} ({m['member_no']})"),
            (t("Votre relevé", "Your statement"),
             t(f"relevé de rente de retraite posté le {k['statement_mailed']} (ENCLUME "
               f"{html.escape(k.get('original_legacy_no') or '-')}) : rente estimée de {cur(k['original']['monthly'])} "
               f"par mois, les gains de {years} étant le salaire de base annuel au dossier",
               f"retirement pension statement mailed {k['statement_mailed']} (ENCLUME "
               f"{html.escape(k.get('original_legacy_no') or '-')}): an estimated pension of "
               f"{cur(k['original']['monthly'])} a month, the earnings for {years} being the annual base salary on record"))]
    for y, f in sorted(k["finals"].items()):
        bonus = (t(f" ; une prime de {cur(f['bonus'])} a été versée hors salaire de base : elle ne compte pas (2.3)",
                   f"; a bonus of {cur(f['bonus'])} was paid outside base salary: it does not count (2.3)")
                 if f.get("bonus") else "")
        head.append((t(f"Gains de {y}, définitifs (2.3, 2.4)", f"Earnings for {y}, final (2.3, 2.4)"),
                     t(f"salaire de base versé {cur(f['base_paid'])} (dernière paie le {f.get('last_pay') or '-'}) ; "
                       f"le relevé utilisait {cur(f['on_record'])}", f"base salary paid {cur(f['base_paid'])} (last pay "
                       f"{f.get('last_pay') or '-'}); the statement used {cur(f['on_record'])}") + bonus))
    if not k["changed"]:
        body = "".join(f"<tr><th>{a}</th><td>{b}</td></tr>" for a, b in head + [
            (t("Votre rente", "Your pension"),
             t(f"<b>{cur(k['monthly'])} par mois</b> ({cur(k['annual'])} par année) : les gains définitifs donnent le "
               "même montant, l'estimation est confirmée (2.4)",
               f"<b>{cur(k['monthly'])} a month</b> ({cur(k['annual'])} a year): the final earnings give the same "
               "amount, so the estimate is confirmed (2.4)"))])
        doc = (f"<h1>{t('Confirmation de votre rente', 'Confirmation of your pension')}</h1>"
               f"<p>{t(PLAN_FR, PLAN_EN)}</p><table>{body}</table>"
               f"<p style='font-size:12px'>{t('Les numéros renvoient aux articles du texte du régime.', 'Numbers refer to sections of the plan text.')}</p>"
               f"<p style='font-size:12px'>{t('Demande', 'Request')} #{c['id']}</p>")
        return page("Confirmation", doc)
    d = k["monthly_difference"]
    sign = "+" if d > 0 else "−" if d < 0 else ""          # a change in the annual amount alone (R35): no sign
    change = [(t("Changement (2.4)", "Change (2.4)"),
               t(f"rente mensuelle {cur(k['original']['monthly'])} → <b>{cur(k['monthly'])}</b> "
                 f"({sign}{cur(abs(k['monthly_difference']))} par mois), "
                 f"dès la date de retraite {k['retirement_date']}",
                 f"monthly pension {cur(k['original']['monthly'])} → <b>{cur(k['monthly'])}</b> "
                 f"({sign}{cur(abs(k['monthly_difference']))} a month), "
                 f"from the retirement date {k['retirement_date']}"))]
    if k["payments_at_estimate"] and k["adjustment"]:
        p, a = k["payments_at_estimate"], abs(k["adjustment"])
        if k["adjustment"] > 0:
            line = t(f"{p} versement{'s' if p > 1 else ''} mensuel{'s' if p > 1 else ''} fait{'s' if p > 1 else ''} à "
                     f"l'estimation jusqu'au {k['payments_through']} : la différence, {cur(a)}, vous est due et est "
                     "versée avec le premier versement au nouveau montant, sans intérêts",
                     f"{p} monthly payment{'s' if p > 1 else ''} made at the estimate to {k['payments_through']}: the "
                     f"difference, {cur(a)}, is owed to you and is paid with the first payment at the new amount, "
                     "without interest")
        else:
            o = k.get("offset")
            if not o:
                rec = t(" ; le comité vous indiquera comment il est récupéré",
                        "; the committee will tell you how it is recovered")
            elif o["payments"] == 1:
                rec = t(f" ; il est retenu sur votre prochain versement (Loi, art. 163.1 : au plus "
                        f"{cur(o['per_payment'])} par versement sans votre consentement écrit)",
                        f"; it is deducted from your next payment (Act s. 163.1: at most {cur(o['per_payment'])} a "
                        "payment without your written consent)")
            else:
                rec = t(f" ; il est récupéré en réduisant vos {o['payments']} prochains versements de "
                        f"{cur(o['per_payment'])}, le dernier de {cur(o['last'])} (Loi, art. 163.1), ou en une fois "
                        "si vous y consentez par écrit",
                        f"; it is recovered by reducing your next {o['payments']} payments by {cur(o['per_payment'])}, "
                        f"the last by {cur(o['last'])} (Act s. 163.1), or at once if you consent in writing")
            line = t(f"{p} versement{'s' if p > 1 else ''} mensuel{'s' if p > 1 else ''} fait{'s' if p > 1 else ''} à "
                     f"l'estimation jusqu'au {k['payments_through']} : {cur(a)} vous a été versé en trop",
                     f"{p} monthly payment{'s' if p > 1 else ''} made at the estimate to {k['payments_through']}: "
                     f"{cur(a)} was paid to you in excess") + rec
        change.append((t("Versements faits à l'estimation", "Payments made at the estimate"), line))
    # Act s. 88.1: the spouse may revoke the waiver of the s. 87 pension before the first payment of the member's
    # pension; a revised statement dated before the retirement date keeps that line
    waiver = calc.d(k["payments_through"]) < calc.d(k["retirement_date"])
    body = "".join(f"<tr><th>{a}</th><td>{b}</td></tr>" for a, b in head + rows(m, k, extra=change, waiver=waiver))
    ss = "72, 87" + (", 88.1" if waiver and k.get("survivor_annual") is not None else "") + ", 113, 114" + (
        ", 163.1" if k.get("offset") else "")
    doc = (f"<h1>{t('Relevé de rente de retraite révisé', 'Revised retirement pension statement')}</h1>"
           f"<p>{t(PLAN_FR, PLAN_EN)}</p><p>{t(f'Ce relevé remplace l{chr(39)}estimation de votre relevé du ', 'This statement replaces the estimate in your statement of ')}"
           f"{k['statement_mailed']}.</p><table>{body}</table>"
           f"<p style='font-size:12px'>{t(f'Les numéros renvoient aux articles du texte du régime. Loi sur les régimes complémentaires de retraite (RLRQ c R-15.1), art. {ss}, et son règlement (r. 6). MGA et plafond : Agence du revenu du Canada.', f'Numbers refer to sections of the plan text. Supplemental Pension Plans Act (CQLR c R-15.1), ss. {ss}, and its regulation (r. 6). YMPE and limit: Canada Revenue Agency.')}</p>"
           f"<p style='font-size:12px'>ENCLUME {html.escape(c.get('legacy_no') or '-')} · {t('Demande', 'Request')} #{c['id']}</p>")
    return page("Revised statement", doc)


PLAN_FR = "Régime de retraite des employés salariés de Ferronnerie Val-Brume inc. (FICTIF)"
PLAN_EN = "Pension Plan for the Salaried Employees of Ferronnerie Val-Brume inc. (FICTIONAL)"
