"""The statement on termination of active membership (Act s. 113; r. 6 s. 58), as the desk drafts it, for the
reviewer or, under plan 9.12 as amended, sent with no reviewer. Contents: docs/termination.md section 10. Written in
the member's language on record."""
import html

import termination


def money(x):
    """Money as the desk prints it in English ("1,234.56 $"); french() turns it into the French form. The desk's own
    money() is this one, so the statement read back before mailing (printed.py) is the statement mailed."""
    return f"{x:,.2f} $"


def num(x, spec, fr):
    """A number in the statement's language: "20,50" in French, "20.50" in English."""
    out = format(x, spec)
    return out.replace(".", ",") if fr else out


def french(money):
    """Money as French writes it: a space between thousands and a comma before the cents."""
    return lambda x: money(x).replace(",", "\u202f").replace(".", ",")


def reference_line(c, t):
    """The statement's stable reference (docs/termination.md section 12.1), which the member quotes to answer it: the
    case's ST- reference, derived from the request and carried by the old system's dossier, never the desk's row id."""
    ref = html.escape(c.get("ref") or "-")
    return (f"<p style='font-size:12px'>ENCLUME {html.escape(c.get('legacy_no') or '-')} · "
            f"{t('Référence', 'Reference')} <b>{ref}</b></p>"
            f"<p style='font-size:12px'>{t(f'Pour répondre à ce relevé, indiquez la référence {ref} dans le formulaire de réponse ou dans votre courriel au comité.', f'To answer this statement, quote the reference {ref} on the reply form or in your email to the committee.')}</p>")


def member_rows(m, t, policy):
    """The rows every statement carries: the information used (r. 6 s. 58(10)), the annuity purchasing policy
    (58(11)), and the member's rights to the data used (Act s. 113) and to the plan's documents (Act s. 114)."""
    sp = m.get("spouse")
    return [
        (t("Renseignements utilisés (r. 6, art. 58(10))", "Information used (r. 6 s. 58(10))"),
         t(f"naissance {m['dob']}, sexe {m['sex']}, adhésion {m['joined']}, conjoint "
           f"{'né(e) le ' + sp['dob'] if sp else 'aucun'} ; vous avez intérêt à faire corriger toute erreur",
           f"born {m['dob']}, sex {m['sex']}, joined {m['joined']}, spouse {'born ' + sp['dob'] if sp else 'none'}; "
           "it may be in your interest to have any error corrected")),
        (t("Politique d'achat de rentes (r. 6, art. 58(11))", "Annuity purchasing policy (r. 6 s. 58(11))"),
         t("le régime en a une", "the plan has one") if policy else t("le régime n'en a pas", "the plan has none")),
        (t("Vos droits (Loi, art. 113, 114)", "Your rights (Act ss. 113, 114)"),
         t("sur demande écrite, le comité vous fournit sans frais les données utilisées pour établir le présent relevé "
           "(dans les 30 jours) et vous permet de consulter le texte du régime et les autres documents prévus par "
           "règlement",
           "on written request, the committee gives you without charge the data used to prepare this statement "
           "(within 30 days) and lets you examine the plan text and the other documents prescribed by regulation")),
    ]


def render(c, page, money):
    if c["calc"].get("immediate"):
        return render_immediate(c, page, money)
    m, k = c["member"], c["calc"]
    fr = m.get("lang") == "fr"
    money = french(money) if fr else money

    def t(f, e):
        return f if fr else e

    def rng(pair):
        return f"{money(pair[0])} – {money(pair[1])}"
    form = {"JS60": t("rente réversible à 60 % au conjoint, sans réduction", "joint and survivor, 60% to the spouse, unreduced"),
            "G060": t("rente viagère garantie 60 mois", "life pension guaranteed for 60 months")}[k["form"]]
    rows = [
        (t("Participant", "Member"), f"{html.escape(m['given'])} {html.escape(m['surname'])} ({m['member_no']})"),
        (t("Dernier jour de participation active (r. 6, art. 58(1))", "Last day of active membership (r. 6 s. 58(1))"),
         k["termination_date"]),
        (t("Service crédité (2.2, 9.1)", "Credited service (2.2, 9.1)"),
         f"{k['service_months']} {t('mois', 'months')} = {num(k['service_years'], '.4f', fr)}"),
        (t("Salaire moyen final (2.4)", "Final average earnings (2.4)"), f"{money(k['fae'])} ({', '.join(map(str, k['fae_years']))})"),
        (t("Rente différée (4.1, 9.2 ; Loi, art. 69)", "Deferred pension (4.1, 9.2; Act s. 69)"),
         t(f"{money(k['deferred_annual'])} par année ({money(k['deferred_monthly'])} par mois), dès le {k['normal_retirement_date']}",
           f"{money(k['deferred_annual'])} a year ({money(k['deferred_monthly'])} a month), from {k['normal_retirement_date']}")),
        (t("Forme (6)", "Form (6)"), form),
        (t("Début anticipé (5.2, 5.3, 9.3 ; Loi, art. 71)", "Early start (5.2, 5.3, 9.3; Act s. 71)"),
         t(f"le premier jour de tout mois dès le {k['earliest_start']} ; réduction de 0,25 % par mois complet avant le "
           f"{k['unreduced_offered']}, aucune à compter de cette date",
           f"the first day of any month from {k['earliest_start']}; reduced by 0.25% for each complete month before "
           f"{k['unreduced_offered']}, unreduced from that date")),
        (t("Début de la rente (8.1)", "Starting the pension (8.1)"),
         t("la rente ne commence pas d'elle-même : demandez-la par écrit au comité",
           "the pension does not start by itself: apply to the committee in writing")),
        (t("Décès avant le début de la rente (9.5 ; Loi, art. 86)", "Death before the pension starts (9.5; Act s. 86)"),
         t("le conjoint ou, à défaut, les ayants cause reçoivent la valeur de la rente différée",
           "the spouse, or failing one the successors, receives the value of the deferred pension")),
        (t("Valeur de la rente différée (r. 6, art. 58(8)a))", "Value of the deferred pension (r. 6 s. 58(8)(a))"),
         f"<b>{rng((k['low'], k['high']))}</b> " + t(
             f"au {k['valuation_date']}, aux deux extrémités des écarts de crédit (NPA 3540.07-.08 : 0 % et 1,5 %)",
             f"at {k['valuation_date']}, at the two ends of the credit spreads (SOP 3540.07-.08: 0% and 1.5%)")),
        (t("Hypothèses (Loi, art. 61 ; r. 6, art. 67.4)", "Basis (Act s. 61; r. 6 s. 67.4)"),
         t("NPA 3520 à 3540 de l'ICA, y compris 3530.06 ; ", "CIA SOP 3520 to 3540, including 3530.06; ")
         + t(f"taux de {k['rates_month']} (Statistique Canada, tableau 10-10-0122-01) : ",
             f"rates of {k['rates_month']} (Statistics Canada table 10-10-0122-01): ")
         + "; ".join(f"{e['rate_10y']:.1%} / {e['rate_after']:.1%}" for e in k["ends"])
         + t(" ; mortalité CPM2014, échelle CPM-B ; aucune mortalité avant le début de la rente (Loi, art. 86)",
             "; mortality CPM2014, scale CPM-B; no mortality before the pension starts (Act s. 86)")),
        (t("Transfert (Loi, art. 98, 99 ; r. 6, art. 58(9)a))", "Transfer (Act ss. 98, 99; r. 6 s. 58(9)(a))"),
         t("dans les 90 jours de la réception du présent relevé, puis dans les 90 jours suivant chaque 5e anniversaire "
           f"de la fin de la participation active, et dans les 90 jours du {k['transfer_cutoff']} (10 ans avant la date normale "
           "de retraite) ; le comité effectue le transfert "
           f"dans les 60 jours de la demande ; intérêts du {k['valuation_date']} au premier jour du mois du paiement, aux "
           "taux ci-dessus (NPA 3520.04)",
           "within 90 days of receiving this statement, then within 90 days after each 5th anniversary of the end of "
           f"active membership, and within 90 days of {k['transfer_cutoff']} (10 years before the normal retirement date); "
           "the committee makes the transfer within 60 days "
           f"of the application; interest from {k['valuation_date']} to the first day of the month of payment, at the "
           "rates above (SOP 3520.04)")),
        (t("Degré de solvabilité (r. 6, art. 58(9)b), c), e) ; Loi, art. 143 ; régime 9.8)",
           "Degree of solvency (r. 6 s. 58(9)(b), (c), (e); Act s. 143; plan 9.8)"),
         t(f"{k['degree_of_solvency']:.0%} au {k['degree_as_at']} (FICTIF) : premier versement {rng(k['first_payment'])} ; "
           f"solde {rng(k['balance'])}, versé selon le régime (9.8) dans le délai de l'art. 146 de la Loi : 5 ans, ou au "
           "plus tard à l'âge normal de la retraite",
           f"{k['degree_of_solvency']:.0%} at {k['degree_as_at']} (FICTIONAL): first payment {rng(k['first_payment'])}; "
           f"balance {rng(k['balance'])}, paid under the plan (9.8) within the period of Act s. 146: 5 years, or by the "
           "normal retirement age if earlier")),
        (t("Plafond fiscal (RIR, art. 8517)", "Tax limit (ITR s. 8517)"),
         t(f"{money(k['deferred_annual'])} × {num(k['factor_8517'], '.4f', fr)} = {money(k['limit_8517'])} (âge {num(k['age_8517'], '.4f', fr)}, "
           f"recalculé au transfert) ; excédent versé en espèces, imposable : {rng(k['cash_above_limit'])}",
           f"{money(k['deferred_annual'])} × {k['factor_8517']:.4f} = {money(k['limit_8517'])} (age {k['age_8517']:.4f}, "
           f"recomputed at the transfer); excess paid in cash, taxable: {rng(k['cash_above_limit'])}")),
        (t("Remboursement (Loi, art. 66 ; r. 6, art. 58(2))", "Refund (Act s. 66; r. 6 s. 58(2))"),
         t(f"seuil 20 % du MGA = {money(k['refund_threshold'])} : ", f"threshold 20% of the MPE = {money(k['refund_threshold'])}: ")
         + {"yes": t("droit au remboursement de la valeur, sur demande dans les 90 jours de la réception du présent relevé, "
                     "puis tous les 5 ans",
                     "entitled to a refund of the value, on application within 90 days of receiving this statement, then "
                     "every 5 years"),
            "no": t("aucun droit", "not entitled"),
            "to be determined": t("à déterminer avec les écarts publiés", "to be determined with the published spreads")}[k["refund"]]),
    ]
    rows += member_rows(m, t, k.get("annuity_purchasing_policy"))
    note = t(
        "Cette valeur est une fourchette et non une valeur de transfert établie conformément aux normes de l'ICA "
        "(NPA 3550.02) : les écarts de crédit publiés n'ont pas été utilisés. La valeur versée sera fixée avec ces écarts "
        "et recalculée après 9 mois (NPA 3520.03). Le revenu de retraite procuré par la valeur peut être supérieur ou "
        "inférieur à la rente du régime.",
        "This value is a range and not a commuted value determined in accordance with the CIA standards (SOP 3550.02): "
        "the published credit spreads were not used. The value paid will be set with them, and recomputed after 9 "
        "months (SOP 3520.03). The retirement income the value provides may be greater or less than the plan's pension.")
    body = (f"<h1>{t('Relevé de fin de participation active (Loi, art. 113)', 'Statement on the end of active membership (Act s. 113)')}</h1>"
            f"<p>{t('Régime de retraite des employés salariés de Ferronnerie Val-Brume inc. (FICTIF)', 'Pension Plan for the Salaried Employees of Ferronnerie Val-Brume inc. (FICTIONAL)')}</p>"
            "<table>" + "".join(f"<tr><th>{a}</th><td>{b}</td></tr>" for a, b in rows) + "</table>"
            f"<p style='font-size:12px'>{note}</p>"
            f"<p style='font-size:12px'>{t('Les numéros renvoient aux articles du texte du régime. Loi sur les régimes complémentaires de retraite (RLRQ c R-15.1) et son règlement (r. 6).', 'Numbers refer to sections of the plan text. Supplemental Pension Plans Act (CQLR c R-15.1) and its regulation (r. 6).')}</p>"
            + reference_line(c, t))
    return page("Statement", body)


def recorded(k, para, t):
    """The old system's register entries bearing on r. 6 s. 58(5)(`para`), as the statement names them."""
    out = []
    for r in k.get("records") or []:
        p, en, fr = termination.RECORD_KINDS.get(r.get("code"), ("b, g", f"a record coded {r.get('code')}",
                                                                 f"une inscription de code {r.get('code')}"))
        if para in p:
            out.append(t(f"{fr} le {r.get('date')}", f"{en} on {r.get('date')}"))
    return out


def adjustments(k, t):
    """58(5)(b)'s other adjustments, from the old system's register (the author's choice of 2026-12-02 from the project's proposed options): none when
    the register was read in full and is empty; what it holds, for the committee to state; or that it was not read."""
    tail = t(" ; aucun ajustement d'intégration (4.1) ou d'ajournement", "; no integration (4.1) or postponement "
             "adjustment")
    if k.get("records") is None:
        return t("le registre du régime n'a pas pu être lu en entier : le comité vous confirmera si une prestation "
                 "anticipée, une saisie, une cession ou un partage de droits s'applique",
                 "the plan's register could not be read in full: the committee will confirm whether an early benefit, "
                 "seizure, transfer or partition of benefits applies") + tail
    got = recorded(k, "b", t)
    if got:
        return t("le registre du régime inscrit " + " ; ".join(got) + " : le comité vous indiquera l'ajustement qui en "
                 "résulte", "the plan's register shows " + "; ".join(got) + ": the committee will tell you the "
                 "resulting adjustment") + tail
    return t("aucun : ni prestation anticipée, ni saisie, ni cession ou partage de droits, ni ajustement d'intégration "
             "(4.1) ou d'ajournement", "none: no early benefit, seizure, transfer or partition of benefits, and no "
             "integration (4.1) or postponement adjustment")


def transfers_in(k, t):
    """58(5)(g), from the old system's register (the author's choice of 2026-12-02 from the project's proposed options)."""
    if k.get("records") is None:
        return t("un transfert reçu ou un rachat de service, s'il y en a, sera confirmé par le comité (le registre du "
                 "régime n'a pas pu être lu en entier)", "a transfer in or a purchase of service, if any, will be "
                 "confirmed by the committee (the plan's register could not be read in full)")
    got = recorded(k, "g", t)
    if got:
        return t("le registre du régime inscrit " + " ; ".join(got) + " : le comité vous indiquera la rente qui en "
                 "résulte", "the plan's register shows " + "; ".join(got) + ": the committee will tell you the "
                 "pension it provides")
    return t("aucune rente constituée par un transfert de droits ou d'actifs ni par un rachat de service passé",
             "no pension constituted by a transfer of benefits or assets or by a purchase of past service")


def refund_past_cutoff(k, t, money):
    """58(2) past the cutoff (R14 as the author chose it on 2026-12-02 from the project's proposed options; R89): the threshold and the Act s. 66 test's
    answer, never the value (R15)."""
    if k.get("refund") not in ("yes", "no", "to be determined") or k.get("refund_threshold") is None:
        return t("le comité vous indiquera si la valeur de votre rente est inférieure à 20 % du MGA de l'année de votre "
                 "fin de participation, ce qui donne droit à un remboursement",
                 "the committee will tell you whether the value of your pension is under 20% of the MPE of the year "
                 "your membership ended, which gives a right to a refund")
    head = t(f"seuil 20 % du MGA de l'année de votre fin de participation = {money(k['refund_threshold'])} : ",
             f"threshold 20% of the MPE of the year your membership ended = {money(k['refund_threshold'])}: ")
    return head + {
        "yes": t("la valeur de votre rente est inférieure au seuil : droit au remboursement de la valeur, sur demande "
                 "dans les 90 jours de la réception du présent relevé, puis tous les 5 ans, avant le début de votre "
                 "rente ; le comité vous en indiquera le montant, établi avec les écarts publiés",
                 "the value of your pension is under the threshold: entitled to a refund of the value, on application "
                 "within 90 days of receiving this statement, then every 5 years, before your pension starts; the "
                 "committee will tell you its amount, set with the published spreads"),
        "no": t("aucun droit : la valeur de votre rente n'est pas inférieure au seuil",
                "not entitled: the value of your pension is not under the threshold"),
        "to be determined": t("à déterminer avec les écarts publiés ; le comité vous l'indiquera",
                              "to be determined with the published spreads; the committee will tell you")}[k["refund"]]


def render_immediate(c, page, money):
    """A member past the transfer cutoff: r. 6 s. 58(5), with 58(1), (2), (10), (11). docs/termination.md section 11."""
    m, k = c["member"], c["calc"]
    fr = m.get("lang") == "fr"
    money = french(money) if fr else money

    def t(f, e):
        return f if fr else e
    form = {"JS60": t("rente réversible à 60 % au conjoint, sans réduction", "joint and survivor, 60% to the spouse, unreduced"),
            "G060": t("rente viagère garantie 60 mois", "life pension guaranteed for 60 months")}[k["form"]]
    red = k["earliest_reduction_months"]
    sp = m.get("spouse")
    rows = [
        (t("Participant", "Member"), f"{html.escape(m['given'])} {html.escape(m['surname'])} ({m['member_no']})"),
        (t("Dernier jour de participation active (r. 6, art. 58(1))", "Last day of active membership (r. 6 s. 58(1))"),
         k["termination_date"]),
        (t("Service crédité (2.2, 9.1)", "Credited service (2.2, 9.1)"),
         f"{k['service_months']} {t('mois', 'months')} = {num(k['service_years'], '.4f', fr)}"),
        (t("Salaire moyen final (2.4)", "Final average earnings (2.4)"), f"{money(k['fae'])} ({', '.join(map(str, k['fae_years']))})"),
        (t("Rente acquise (4.1, 9.2)", "Accrued pension (4.1, 9.2)"),
         t(f"{money(k['deferred_annual'])} par année, sans réduction dès le {k['unreduced_offered']}",
           f"{money(k['deferred_annual'])} a year, unreduced from {k['unreduced_offered']}")),
        (t("Date à laquelle la rente peut commencer (r. 6, art. 58(5)a) ; Loi, art. 71 ; régime 9.3)",
           "Date the pension may start (r. 6 s. 58(5)(a); Act s. 71; plan 9.3)"), k["earliest_start"]),
        (t("Montant de la rente à cette date (r. 6, art. 58(5)b))", "Amount of the pension at that date (r. 6 s. 58(5)(b))"),
         t(f"<b>{money(k['earliest_annual'])} par année ({money(k['earliest_monthly'])} par mois)</b>, "
           + (f"après une réduction pour début anticipé de {red} mois × 0,25 % = {num(red * 0.25, '.2f', fr)} % (5.3, 9.3)" if red
              else "sans réduction (5.2, 9.3)"),
           f"<b>{money(k['earliest_annual'])} a year ({money(k['earliest_monthly'])} a month)</b>, "
           + (f"after a reduction for early start of {red} months × 0.25% = {red * 0.25:.2f}% (5.3, 9.3)" if red
              else "unreduced (5.2, 9.3)"))),
        (t("Autres ajustements (r. 6, art. 58(5)b))", "Other adjustments (r. 6 s. 58(5)(b))"), adjustments(k, t)),
        (t("Choix et leurs effets (r. 6, art. 58(5)c))", "Choices and their effect (r. 6 s. 58(5)(c))"),
         t(f"début le premier jour de tout mois du {k['earliest_start']} au {k['normal_retirement_date']} ; "
           + (f"réduction de 0,25 % par mois complet avant le {k['unreduced_offered']}, aucune à compter de cette date"
              if red else "aucune réduction à ces dates")
           + f" ; forme : {form} (6)" + (" ; votre conjoint peut renoncer à la rente de conjoint survivant par une "
                                          "déclaration au comité (Loi, art. 88.1), et le comité vous indiquera alors la "
                                          "forme versée" if sp else "")
           + f" ; un début après le {k['normal_retirement_date']} est examiné par une personne (7.1)",
           f"start on the first day of any month from {k['earliest_start']} to {k['normal_retirement_date']}; "
           + (f"reduced by 0.25% for each complete month before {k['unreduced_offered']}, unreduced from that date"
              if red else "unreduced at every one of these dates")
           + f"; form: {form} (6)" + ("; your spouse may waive the survivor pension by a statement to the committee "
                                      "(Act s. 88.1), and the committee will then tell you the form paid" if sp else "")
           + f"; a start after {k['normal_retirement_date']} is referred to a reviewer (7.1)")),
        (t("Cotisations excédentaires, cotisations volontaires, transferts (r. 6, art. 58(5)d), f), g))",
           "Excess contributions, voluntary contributions, transfers in (r. 6 s. 58(5)(d), (f), (g))"),
         t("aucune cotisation excédentaire ni volontaire : le régime n'a pas de cotisations salariales (3.1) ; ",
           "no excess or voluntary contributions: the plan has no member contributions (3.1); ") + transfers_in(k, t)),
        (t("Remboursement (Loi, art. 66 ; r. 6, art. 58(2))", "Refund (Act s. 66; r. 6 s. 58(2))"),
         refund_past_cutoff(k, t, money)),
        *member_rows(m, t, k.get("annuity_purchasing_policy")),
    ]
    body = (f"<h1>{t('Relevé de fin de participation active (Loi, art. 113)', 'Statement on the end of active membership (Act s. 113)')}</h1>"
            f"<p>{t('Régime de retraite des employés salariés de Ferronnerie Val-Brume inc. (FICTIF)', 'Pension Plan for the Salaried Employees of Ferronnerie Val-Brume inc. (FICTIONAL)')}</p>"
            "<table>" + "".join(f"<tr><th>{a}</th><td>{b}</td></tr>" for a, b in rows) + "</table>"
            f"<p style='font-size:12px'>{t('Votre fin de participation est survenue moins de 10 ans avant la date normale de retraite : la valeur de votre rente ne peut pas être transférée (Loi, art. 99). Pour demander le début de votre rente, écrivez au comité.', 'Your active membership ended less than 10 years before the normal retirement date: the value of your pension cannot be transferred (Act s. 99). To start your pension, write to the committee.')}</p>"
            f"<p style='font-size:12px'>{t('Les numéros renvoient aux articles du texte du régime. Loi sur les régimes complémentaires de retraite (RLRQ c R-15.1) et son règlement (r. 6).', 'Numbers refer to sections of the plan text. Supplemental Pension Plans Act (CQLR c R-15.1) and its regulation (r. 6).')}</p>"
            + reference_line(c, t))
    return page("Statement", body)
