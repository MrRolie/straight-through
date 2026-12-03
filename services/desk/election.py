"""The member's election: the reply to the termination statement (docs/termination.md section 12).

The statement offers keeping the deferred pension (Act s. 69), a transfer of its value where the member has the
right (Act ss. 98, 99; plan 9.6), and a refund where the member is entitled (Act s. 66; plan 9.10). `assess` checks
an answer against the statement it names, by that statement's reference. It is called from `calc.assess` after the
checks every request goes through, never instead of them. `render` drafts the document mailed once the reviewer
approves: a confirmation, or for a refund the committee's s. 66 notice.

A stop (section 12.4) makes approval impossible: the calculation then carries the stop reasons and no figure from
the statement it names, `desk.drafted()` is false, and the desk refuses an approval. Every reading this rests on is
a named setting in readings.py (R19 to R28), chosen by the author from the project's proposals on 2026-12-01.
"""
import html
import re
from datetime import date

import readings
import statutes
import termination_statement

CHOICES = ("transfer", "deferred", "refund")
# Act s. 98 and r. 6 s. 28: where a transferred value may go. code: (English, French)
DESTINATIONS = {
    "lira": ("locked-in retirement account (LIRA; r. 6 ss. 28(4), 29)",
             "compte de retraite immobilisé (CRI ; r. 6, art. 28(4), 29)"),
    "lif": ("life income fund (LIF; r. 6 ss. 28(3.1), 18)", "fonds de revenu viager (FRV ; r. 6, art. 28(3.1), 18)"),
    "annuity": ("annuity contract with an insurer (r. 6 ss. 28(5), 30)",
                "contrat de rente avec un assureur (r. 6, art. 28(5), 30)"),
    "plan": ("another pension plan (Act s. 98; r. 6 s. 28(1), (2))",
             "un autre régime de retraite (Loi, art. 98 ; r. 6, art. 28(1), (2))"),
    "vrsp": ("locked-in account of a voluntary retirement savings plan (r. 6 s. 28(2.1), (2.2))",
             "compte immobilisé d'un régime volontaire d'épargne-retraite (r. 6, art. 28(2.1), (2.2))"),
}
# R24: where the spouse's death benefit before conversion or payment follows the value (r. 6).
SPOUSE_FOLLOWS = {"lira": "r. 6 s. 29(3), (5)", "lif": "r. 6 s. 19(4)", "annuity": "r. 6 s. 30(3) to (5)"}
ENTRY = {"transfer": "X", "deferred": "D", "refund": "B"}       # the old system's dossier types (section 12.7)
REF = re.compile(r"\bST\s?-?\s?([0-9A-F]{16})\b", re.IGNORECASE)

# The words that support a transfer's fields as the model read them from a message (section 12.5): the vehicle's
# names and acronyms as r. 6 and the plan's forms write them, in English and French, and the acceptance's status.
# A value the member's own words do not support counts as not stated (a stop, section 12.4), as a date the model read
# must be written in the message (calc.written). Matched on the member's own words (own_words), lowercased, accents
# kept, apostrophes made plain, a negated word not counted (says).
VEHICLE_WORDS = {
    "lira": [r"\blira\b", r"\bcri\b", r"locked[- ]in retirement account", r"compte de retraite immobilis"],
    "lif": [r"\blif\b", r"\bfrv\b", r"life income fund", r"fonds de revenu viager"],
    "annuity": [r"\bannuit", r"contrat de rente", r"\bassureur\b", r"\binsurer\b",
                # a life annuity bought (eval-elect_transfer-20261201T205403Z, answer 0048): rente(s) viagère(s)
                # achetée(s), l'achat d'une rente viagère, acheter une rente viagère, une rente viagère que j'achète
                r"\brentes? viagères?\b[^.;]{0,40}\bach[eè]t", r"\bachat\b[^.;]{0,20}\brentes? viagères?",
                r"\bach[eè]t\w*[^.;]{0,20}\brentes? viagères?"],
    # Another plan: the receiving one, never the plan being left. A plan word with a new, next, future, other or
    # receiving employer, or a new or other plan; "my employer's pension plan" alone is the plan the member leaves.
    "plan": [r"\b(new|next|future|other|another) employer'?s (registered )?(pension )?plan",
             r"\b(pension )?plan (of|at|with) (my|the|a) (new|next|future|other|another) employer",
             r"\b(another|other|new|receiving) (registered )?pension plan", r"\breceiving plan\b",
             r"\brégime\b[^.;,:]{0,40}\b(de|d'|du) (mon |ma |un |une |l')?(nouvel|nouveau|nouvelle|futur|prochain|autre) employeur",
             r"\b(autre|nouveau) régime (complémentaire )?de retraite", r"\brégime d'accueil\b"],
    "vrsp": [r"\bvrsp\b", r"\brver\b", r"voluntary retirement savings plan", r"régime volontaire d'épargne[- ]retraite"],
}
ACCEPTANCE_WORDS = {
    "attached": [r"\battach", r"\benclos", r"ci-joint", r"\bjointe?s?\b", r"pièce jointe", r"\bannex"],
    "to follow": [r"\bwill follow\b", r"\bto follow\b", r"\bto come\b", r"\blater\b", r"\bwill (send|forward)",
                  r"\bonce i (have|get|receive)", r"\bsuivra\b", r"à suivre", r"à venir", r"plus tard",
                  r"\benverrai\b", r"dès que je l'aurai", r"dès que je la recevrai", r"fera parvenir",
                  r"\bwill come\b", r"\bviendra\b", r"\bva venir\b"],
}


# What a reply quotes is not the member's own words: the desk's own mail says "is attached" / "ci-joint". A line
# starting with ">" is quoted. The quoted original starts at an attribution line ("On ... wrote:", "Le ... a
# écrit :", or a line with an address ending "wrote:" / "a écrit :", possibly wrapped over two lines), a forwarded
# header ("-----Original Message-----", a From/De line followed by a Sent, Date, To or Subject line, also as Gmail
# writes them in bold, "*From:*"), or a rule line alone (ten or more "_", "-" or "="). It runs to the end unless what
# follows it is ">"-quoted (then only those lines are dropped, so a reply written below the quote keeps its words).
# A space here is any space but a line break: French mail puts a no-break or narrow no-break space before a colon.
QUOTE_START = re.compile(
    r"^[^\S\n]*(?:"
    r"on\b[^\n]{0,200}(?:\n[^\n]{0,200})?\bwrote[^\S\n]*:[^\S\n]*$"
    r"|le\b[^\n]{0,200}(?:\n[^\n]{0,200})?\ba écrit[^\S\n]*:[^\S\n]*$"
    r"|[^\n]{0,200}@[^\n]{0,200}\b(?:wrote|a écrit)[^\S\n]*:[^\S\n]*$"
    r"|[^\n]{0,200}\n[^\S\n]*<?[^\s@<>]+@[^\n]{0,200}\b(?:wrote|a écrit)[^\S\n]*:[^\S\n]*$"
    r"|-{2,}[^\S\n]*(?:original message|message d'origine|forwarded message|message transféré)[^\S\n]*-{2,}"
    r"|\*?(?:from|de)\*?[^\S\n]*:\*?[^\n]*\n[^\S\n]*\*?(?:sent|envoyé|date|to|à|subject|objet)\*?[^\S\n]*:"
    r"|(?:_{10,}|-{10,}|={10,})[^\S\n]*$"
    r")", re.IGNORECASE | re.MULTILINE)
# A word for the field counts only if no negation stands before it in its clause: "not attached", "pas jointe", "a
# LIF, not a LIRA", "plutôt qu'un CRI", "no acceptance letter attached", "Je n'ai pas encore la lettre d'acceptation
# jointe". A clause ends at punctuation or at "and", "but", "et", "mais" ("I do not want to keep it and transfer it to
# a LIRA" names a LIRA). "no" counts unless a number, a period or "de" follows it ("compte no 12", "No de
# participant").
NEGATION = re.compile(r"\b(?:not|never|without|cannot|unable|neither|nor|rather than|instead of|pas|jamais|sans|"
                      r"aucune?|ni|plutôt qu(?:e|')|au lieu d(?:e|')|non)\b|n't\b"
                      r"|\bno\b(?![^\S\n]*[\d.:#°]|[^\S\n]+de\b)")
CLAUSE_END = re.compile(r"[.;:!?,\n()]|\b(?:and|but|et|mais)\b")


def desk_patterns(texts):
    """Patterns for the desk's own sentences (its mails, the statement an answer names): a member who pastes them
    without a quote mark has not written them. "§" in a text stands for a value that varies (a reference, a year).
    Sentences of 20 characters or more, split at line breaks and at a sentence's end; HTML tags are line breaks."""
    out = []
    for text in texts or ():
        t = html.unescape(re.sub(r"<[^>]+>", "\n", text or "")).replace("’", "'")
        for s in re.split(r"\n+|(?<=[.!?])\s+", t):
            words = s.split()
            if len(" ".join(words)) >= 20:
                out.append(r"[^\S\n]*\n?[^\S\n]*".join(re.escape(w).replace("§", r"\S+?") for w in words))
    return out


def own_words(text, desk_texts=()):
    """The member's own words in a message: its text less what it quotes (QUOTE_START, ">" lines) and less any of
    the desk's own sentences pasted into it (desk_patterns)."""
    t = (text or "").replace("\r\n", "\n").replace("’", "'")
    m = QUOTE_START.search(t)
    if m:
        rest = [ln for ln in t[m.end():].split("\n") if ln.strip()]
        quoted_below = rest and rest[0].lstrip().startswith(">")
        t = t[:m.start()] + ("\n" + t[m.end():] if quoted_below else "")
    t = "\n".join(ln for ln in t.split("\n") if not ln.lstrip().startswith(">"))
    for p in desk_patterns(desk_texts):
        t = re.sub(p, " ", t, flags=re.IGNORECASE)
    return t


def says(text, words):
    """Whether one of the words occurs, not negated, in the text (lowercased, accents kept, apostrophes made plain)."""
    t = (text or "").lower().replace("’", "'")
    for w in words:
        for m in re.finditer(w, t):
            start = max((c.end() for c in CLAUSE_END.finditer(t, 0, m.start())), default=0)
            if not NEGATION.search(t[start:m.start()]):
                return True
    return False


def unsupported(x, text, desk_texts=()):
    """The transfer fields the model read that the member's own words do not support: [(field, value, why)]."""
    out = []
    text = own_words(text, desk_texts)
    dest, acc = x.get("destination_type"), x.get("acceptance")
    if dest in VEHICLE_WORDS and not says(text, VEHICLE_WORDS[dest]):
        out.append(("destination", dest, "no word for it in the message"))
    if acc in ACCEPTANCE_WORDS and not says(text, ACCEPTANCE_WORDS[acc]):
        out.append(("acceptance", acc, "no word for it in the message"))
    elif acc == "attached" and says(text, ACCEPTANCE_WORDS["to follow"]):
        out.append(("acceptance", acc, "the message also says it will come later"))
    return out


# ---------- the reference ----------

def norm_ref(s):
    """'st-24f4692b05507fe1', 'ST 24F4…' -> 'ST-24F4692B05507FE1'; anything else -> None."""
    m = REF.fullmatch((s or "").strip())
    return f"ST-{m.group(1).upper()}" if m else None


def refs_in(text):
    """Every statement reference written in a text, normalized."""
    return {f"ST-{m.upper()}" for m in REF.findall(text or "")}


# ---------- the windows (section 12.2) ----------

def windows(choice, termination_date, received_statement, cutoff, nrd, birthday_55=None):
    """Every window of s. 99 (transfer) or s. 66 (refund), in order of start: [(kind, start, end)]. Dates only.
    cutoff is None for a member with no transfer right (then a transfer has no window at all)."""
    if choice == "transfer" and cutoff is None:
        return []
    out = [("first", received_statement, readings.window_end(received_statement))]
    k = 1
    while k <= 20:
        a = statutes.anniversary(termination_date, 5 * k)
        if choice == "transfer" and ((readings.ANNIVERSARIES_STOP_AT_CUTOFF and a > cutoff) or a >= nrd):
            break
        if choice == "refund" and readings.REFUND_ANNIVERSARIES_BEFORE_NRD and a >= nrd:
            break
        out.append((f"fifth-{k}", a, readings.window_end(a)))
        k += 1
    if choice == "transfer":
        c = readings.cutoff_window_start(cutoff, birthday_55)
        out.append(("cutoff", c, readings.window_end(c)))
    return sorted(out, key=lambda w: (w[1], w[0]))


def place(wins, applied):
    """The window an application on `applied` falls in, and the windows after it. The first window wins when it holds
    the date, even if a window that started earlier (the cutoff's) holds it too: an answer within 90 days of the
    statement takes the statement's value (Act s. 98(2)(a); section 12.2). Else the earliest window that holds it."""
    holding = [w for w in wins if w[1] <= applied <= w[2]]
    hit = next((w for w in holding if w[0] == "first"), holding[0] if holding else None)
    return hit, [w for w in wins if w[1] > applied]


def as_json(w):
    return {"kind": w[0], "start": w[1].isoformat(), "end": w[2].isoformat()} if w else None


# ---------- the check ----------

def assess(x, member, received, reasons, ctx, text=None):
    """x: the answer's fields; member: the record read through the old system's screens; received: the day the desk
    received the answer (R27); reasons: the checks every request went through already (calc.assess); ctx: what the
    desk holds about the statement named, {"linked": case or None, "mailed": date the statement was mailed or None,
    "elections": [{"id", "state", "choice"}] other elections naming it}; text: the free text the model read (an
    email), else None. Returns (route, reasons, calc)."""
    reasons = list(reasons)
    stops = []
    choice = x.get("choice") if x.get("choice") in CHOICES else None
    ref = norm_ref(x.get("case_ref"))
    linked = ctx.get("linked")
    if not ref:
        stops.append(f"no statement reference read (read '{x.get('case_ref')}'): the answer cannot be tied to a "
                     "statement (section 12.1)")
    elif text is not None and ref not in refs_in(text):
        stops.append(f"the reference read ({ref}) is not written in the message as such")
    elif not linked:
        stops.append(f"no case on the desk carries the reference {ref}")
    elif (linked.get("calc") or {}).get("kind") != "termination":
        stops.append(f"{ref} (case #{linked['id']}) is not a termination case: there is no statement to answer")
    else:
        owner = (linked.get("member") or {}).get("member_no")
        if owner != member.get("member_no"):
            stops.append(f"{ref} (case #{linked['id']}) belongs to member {owner}, not {member.get('member_no')}")
        if linked.get("state") != "sent" or not ctx.get("mailed"):
            stops.append(f"the statement {ref} (case #{linked['id']}) has not been sent (state '{linked.get('state')}'):"
                         " there is nothing to answer yet (Act s. 99(2)(1) counts from its receipt)")
    if not choice:
        stops.append(f"no choice read (read '{x.get('choice')}'): transfer, keep the deferred pension, or refund")
    if stops:
        return "review", reasons + stops, {"kind": "election", "choice": choice, "case_ref": ref, "stops": stops}

    k = linked["calc"]
    immediate = bool(k.get("immediate"))
    term = date.fromisoformat(k["termination_date"])
    nrd = date.fromisoformat(k["normal_retirement_date"])
    cutoff = date.fromisoformat(k["transfer_cutoff"]) if k.get("transfer_right") else None
    b55 = statutes.anniversary(date.fromisoformat(member["dob"]), 55)
    got = readings.statement_received(ctx["mailed"])                            # R19
    flags, wins, hit, later = [], [], None, []
    if readings.EVERY_ELECTION_TO_REVIEW:
        flags.append("election: every election goes to the reviewer (open question 4, the author's choice)")
    for e in ctx.get("elections") or []:
        if e.get("state") in ("approved", "entered", "mailing", "sent") and e.get("choice") in ("transfer", "refund"):
            stops.append(f"election #{e['id']} on the statement {ref} ({e['choice']}) is already approved: the value "
                         "is already being paid")
        elif e.get("state") != "closed":
            flags.append(f"another election on the statement {ref} is open: #{e['id']} ({e.get('choice')}, "
                         f"{e.get('state')})")
    if choice == "transfer":
        if immediate or k.get("low") is None:
            stops.append("the statement offered no transfer: past the transfer cutoff, or no value (Act s. 99, first "
                         "paragraph)")
        else:
            wins = windows("transfer", term, got, cutoff, nrd, b55)
        dest = x.get("destination_type")
        if dest not in DESTINATIONS:
            stops.append(f"no destination of r. 6 s. 28 named (read '{dest}') (Act s. 98: \"to such pension plan as he "
                         "indicates\")")
        if not x.get("institution") or not x.get("account_no"):
            stops.append("the destination is not fully named: the receiving institution or the account, contract or "
                         "plan number is missing (Act s. 98)")
        if readings.ACCEPTANCE_REQUIRED and x.get("acceptance") != "attached":
            stops.append("the receiving institution's acceptance is not attached: the election waits for it (R21, "
                         "plan 9.13)")
        elif x.get("acceptance") == "attached":
            flags.append("the desk holds no attachment: the reviewer confirms the receiving institution's acceptance "
                         "is on file (R21; plan 9.13)")
        if text is not None:                     # read by the model from a message; a form's dropdown is the member's own
            # A field the member's words do not support counts as not stated: stop 7 (the destination, Act s. 98) or
            # stop 8 (the acceptance, R21, plan 9.13), section 12.4.
            for field, value, why in unsupported(x, text, ctx.get("desk_texts")):
                stops.append(f"the {field} read ({value}) is not supported by the member's own words ({why}): it "
                             f"counts as not stated; ask the member to state it "
                             f"({'Act s. 98' if field == 'destination' else 'R21, plan 9.13'})")
        if member.get("spouse"):
            if readings.SPOUSE_CONSENT_REQUIRED:
                stops.append("a spouse is on record and the spouse's consent is required (R24 as chosen)")
            else:
                flags.append("a spouse is on record: no text asks the spouse's consent to a transfer; the spouse's death "
                             f"benefit follows into the vehicle ({SPOUSE_FOLLOWS.get(dest, 'per its contract')}) (R24)")
        if max(k.get("cash_above_limit") or [0]) > 0:
            lo, hi = k["cash_above_limit"]
            flags.append(f"part of the value may exceed the ITR s. 8517 limit and is paid in cash (plan 9.9): "
                         f"{lo:,.2f} to {hi:,.2f}")
    elif choice == "refund":
        if k.get("refund") != "yes":
            stops.append(f"the statement did not say the member is entitled to a refund (it said "
                         f"'{k.get('refund')}'; Act s. 66)")
        else:
            wins = windows("refund", term, got, None, nrd)
            flags.append("refund: on approval the desk mails the committee's s. 66 notice asking for instructions "
                         "(R28)")
    else:                                                                        # keep the deferred pension
        if not readings.CONFIRM_KEEP:
            stops.append("a 'keep' answer is answered by hand (R26 as chosen)")
        if cutoff:
            wins = windows("transfer", term, got, cutoff, nrd, b55)
    if choice in ("transfer", "refund") and wins:
        hit, later = place(wins, received)
        if not hit:
            nxt = ", ".join(f"{a} to {b}" for _, a, b in later[:1]) or "none"
            stops.append(f"applied on {received}, outside every window (Act s. {'99' if choice == 'transfer' else '66'});"
                         f" next window: {nxt}")
        elif hit[0] != "first":
            flags.append(f"a later window ({hit[0]}, {hit[1]} to {hit[2]}): the value is the one on the day of "
                         "application, which the desk does not compute (Act s. 98(2)(b); r. 6 s. 67.5 for a refund): "
                         "the reviewer sets it")
    if stops:
        return "review", reasons + flags + stops, {"kind": "election", "choice": choice, "case_ref": ref, "stops": stops}
    reasons += flags
    out = {"kind": "election", "choice": choice, "case_ref": ref, "stops": [], "linked_case": linked["id"],
           "linked_legacy_no": linked.get("legacy_no"), "immediate": immediate, "received": received.isoformat(),
           "statement_mailed": ctx["mailed"].isoformat(), "statement_received": got.isoformat(),
           "termination_date": k["termination_date"], "normal_retirement_date": k["normal_retirement_date"],
           "transfer_cutoff": k.get("transfer_cutoff") if cutoff else None,
           "windows": [as_json(w) for w in wins], "window": as_json(hit),
           "open_windows": [as_json(w) for w in wins if w[2] >= received],
           "basis": None if not hit else ("a" if hit[0] == "first" else "b"),
           "destination_type": x.get("destination_type"), "institution": x.get("institution"),
           "account_no": x.get("account_no"), "acceptance": x.get("acceptance"),
           "transfer_due": readings.transfer_due(received).isoformat() if choice == "transfer" else None,
           "valuation_date": k.get("valuation_date"), "low": k.get("low"), "high": k.get("high"),
           "first_payment": k.get("first_payment"), "balance": k.get("balance"),
           "degree_of_solvency": k.get("degree_of_solvency"), "degree_as_at": k.get("degree_as_at"),
           "limit_8517": k.get("limit_8517"), "cash_above_limit": k.get("cash_above_limit"),
           "refund": k.get("refund"), "refund_threshold": k.get("refund_threshold"),
           "deferred_annual": k.get("deferred_annual"), "deferred_monthly": k.get("deferred_monthly"),
           "earliest_start": k.get("earliest_start"), "unreduced_offered": k.get("unreduced_offered"),
           "form": k.get("form"), "has_spouse": bool(member.get("spouse")),
           # the old system's entry: a dossier of its own, dated the day the answer was received (section 12.7)
           "entry_type": ENTRY[choice], "entry_date": received.isoformat(),
           "monthly": k["deferred_monthly"] if k.get("deferred_monthly") is not None else k.get("earliest_monthly")}
    route = "review" if (reasons or readings.EVERY_ELECTION_TO_REVIEW) else "clean"
    return route, reasons, out


def drafted(k):
    """An election has a document to send only with a choice and no stop."""
    return k.get("kind") == "election" and bool(k.get("choice")) and not k.get("stops")


# ---------- the document mailed (section 12.6; R25, R28) ----------

def window_text(w, choice, t):
    kind, a, b = w["kind"], w["start"], w["end"]
    where = t("Loi, art. 66, 1er al.", "Act s. 66, first paragraph") if choice == "refund" else None
    if kind == "first":
        what = t("dans les 90 jours de la réception de votre relevé", "within 90 days of receiving your statement")
        where = where or t("Loi, art. 99, 2e al., par. 1", "Act s. 99, second paragraph, subparagraph 1")
    elif kind.startswith("fifth-"):
        n = 5 * int(kind.split("-")[1])
        what = t(f"dans les 90 jours suivant le {n}e anniversaire de la fin de votre participation active",
                 f"within 90 days after the {n}th anniversary of the end of your active membership")
        where = where or t("Loi, art. 99, 2e al., par. 2", "Act s. 99, second paragraph, subparagraph 2")
    else:
        what = t("dans les 90 jours de la date où vous atteignez l'âge inférieur de 10 ans à l'âge normal de la retraite",
                 "within 90 days of the day you reach the age 10 years under the normal retirement age")
        where = t("Loi, art. 99, 2e al., par. 3", "Act s. 99, second paragraph, subparagraph 3")
    return t(f"{what}, du {a} au {b} ({where})", f"{what}, {a} to {b} ({where})")


def render(c, page, money, mailed_on=None):
    """The confirmation (transfer, keep) or the s. 66 notice (refund), in the member's language on record.
    mailed_on: the day the document was mailed (R27), or None in the reviewer's preview."""
    m, k = c["member"], c["calc"]
    fr = m.get("lang") == "fr"
    money = termination_statement.french(money) if fr else money

    def t(f, e):
        return f if fr else e

    def rng(p):
        return f"{money(p[0])} – {money(p[1])}"
    rows = [(t("Participant", "Member"), f"{html.escape(m['given'])} {html.escape(m['surname'])} ({m['member_no']})"),
            (t("Votre relevé", "Your statement"),
             t(f"référence {k['case_ref']} (ENCLUME {html.escape(k.get('linked_legacy_no') or '-')}), fin de "
               f"participation active le {k['termination_date']}, reçu le {k['statement_received']}",
               f"reference {k['case_ref']} (ENCLUME {html.escape(k.get('linked_legacy_no') or '-')}), active "
               f"membership ended {k['termination_date']}, received {k['statement_received']}")),
            (t("Votre réponse reçue le", "Your answer received on"), k["received"])]
    w = k.get("window")
    if k["choice"] == "transfer":
        dest = DESTINATIONS[k["destination_type"]]
        value = (t(f"{rng((k['low'], k['high']))} au {k['valuation_date']}, telle qu'indiquée sur votre relevé "
                   "(Loi, art. 98(2)a)) ; le montant transféré est fixé avec les écarts de crédit publiés, avec les "
                   "intérêts jusqu'à la date du transfert au taux utilisé pour la valeur (Loi, art. 98, 2e al.)",
                   f"{rng((k['low'], k['high']))} at {k['valuation_date']}, as on your statement (Act s. 98(2)(a)); "
                   "the amount transferred is set with the published credit spreads, with interest to the date of "
                   "transfer at the rate used for the value (Act s. 98, second paragraph)")
                 if k["basis"] == "a" else
                 t("la valeur au jour de votre demande (Loi, art. 98(2)b)), que le comité établit",
                   "the value on the day of your application (Act s. 98(2)(b)), which the committee determines"))
        rows += [
            (t("Votre choix", "Your election"), t("transfert de la valeur de votre rente différée (Loi, art. 98 ; régime 9.6)",
                                                  "transfer of the value of your deferred pension (Act s. 98; plan 9.6)")),
            (t("Destination", "Destination"), f"{t(dest[1], dest[0])}{t(' : ', ': ')}{html.escape(k['institution'])}, "
                                              f"{html.escape(k['account_no'])} " + t("(FICTIF)", "(FICTIONAL)")),
            (t("Délai", "Time limit"), t("reçue ", "received ") + window_text(w, "transfer", t)),
            (t("Valeur", "Value"), value),
            (t("Paiement", "Payment"),
             t(f"au plus tard le {k['transfer_due']}, 60 jours de la réception de votre demande (Loi, art. 99, dernier al.)",
               f"by {k['transfer_due']}, 60 days from receipt of your application (Act s. 99, last paragraph)")
             + (t(f" ; degré de solvabilité {k['degree_of_solvency']:.0%} au {k['degree_as_at']} (FICTIF) : premier "
                  f"versement {rng(k['first_payment'])} (Loi, art. 143 ; régime 9.8) ; solde {rng(k['balance'])}, versé "
                  "selon le régime (9.8) dans le délai de l'art. 146 de la Loi : 5 ans, ou au plus tard à l'âge normal de "
                  "la retraite",
                  f"; degree of solvency {k['degree_of_solvency']:.0%} at {k['degree_as_at']} (FICTIONAL): first payment "
                  f"{rng(k['first_payment'])} (Act s. 143; plan 9.8); balance {rng(k['balance'])}, paid under the plan "
                  "(9.8) within the period of Act s. 146: 5 years, or by the normal retirement age if earlier")
                if k["basis"] == "a" else
                t(" ; la valeur est versée selon le degré de solvabilité du régime, et le solde selon le régime (9.8)",
                  "; the value is paid in proportion to the plan's degree of solvency, and the balance under the plan (9.8)"))),
        ]
        if k["basis"] == "a":
            rows.append((t("Plafond fiscal (RIR, art. 8517)", "Tax limit (ITR s. 8517)"),
                         t(f"l'excédent sur le plafond est versé en espèces, imposable : {rng(k['cash_above_limit'])} "
                           "(régime 9.9 ; recalculé au transfert)",
                           f"the excess over the limit is paid in cash, taxable: {rng(k['cash_above_limit'])} "
                           "(plan 9.9; recomputed at the transfer)")))
        rows.append((t("Votre rente différée", "Your deferred pension"),
                     t("une fois la valeur versée, votre rente différée prend fin, sauf le solde dû selon le régime "
                       "(9.8) (régime 9.13)", "once the value is paid, your deferred pension ends, except the balance "
                       "owed under the plan (9.8) (plan 9.13)")))
        if k.get("has_spouse") and k["destination_type"] in SPOUSE_FOLLOWS:
            cite = SPOUSE_FOLLOWS[k["destination_type"]]
            rows.append((t("Votre conjoint", "Your spouse"),
                         t(f"le contrat qui reçoit la valeur prévoit la prestation de décès au conjoint ({cite.replace('s.', 'art.')})",
                           f"the contract receiving the value provides the death benefit to your spouse ({cite})")))
    elif k["choice"] == "deferred":
        opened = k.get("open_windows") or []
        rows += [
            (t("Votre choix", "Your election"), t("conserver votre rente différée dans le régime (Loi, art. 69 ; régime 9.2)",
                                                  "keep your deferred pension in the plan (Act s. 69; plan 9.2)")),
            (t("Rente différée", "Deferred pension"),
             t(f"{money(k['deferred_annual'])} par année ({money(k['deferred_monthly'])} par mois), dès le "
               f"{k['normal_retirement_date']}",
               f"{money(k['deferred_annual'])} a year ({money(k['deferred_monthly'])} a month), from "
               f"{k['normal_retirement_date']}")),
            (t("Transfert plus tard", "Transfer later"),
             (t("conserver la rente n'est pas une demande et ne ferme rien : vous pouvez demander le transfert de la "
                "valeur ", "keeping the pension is not an application and closes nothing: you may apply to transfer the "
                "value ")
              + t(" ; ", "; ").join(window_text(x, "transfer", t) for x in opened)
              + t(" ; hors de la première période, la valeur est celle du jour de la demande (Loi, art. 98(2)b))",
                  "; outside the first period, the value is the one on the day you apply (Act s. 98(2)(b))"))
             if opened else
             t("aucun droit au transfert (Loi, art. 99)", "no right to transfer (Act s. 99)") if not k.get("transfer_cutoff")
             else t("aucune autre période de transfert", "no other transfer period")),
            (t("Début anticipé", "Early start"),
             t(f"sur demande écrite, le premier jour de tout mois dès le {k['earliest_start']} (Loi, art. 71 ; régime 9.3)",
               f"on written application, the first day of any month from {k['earliest_start']} (Act s. 71; plan 9.3)")),
            (t("Relevé à jour", "Updated statement"),
             t("sur demande écrite, dans les 60 jours, sans frais (Loi, art. 113, 2e al.)",
               "on written request, within 60 days, without charge (Act s. 113, second paragraph)")),
        ]
    else:
        default = readings.notice_default(mailed_on).isoformat() if mailed_on else None
        rows += [
            (t("Votre choix", "Your election"), t("remboursement de la valeur de votre rente (Loi, art. 66 ; régime 9.10)",
                                                  "refund of the value of your pension (Act s. 66; plan 9.10)")),
            (t("Délai", "Time limit"), t("reçue ", "received ") + window_text(w, "refund", t)),
            (t("Valeur", "Value"),
             t(f"{rng((k['low'], k['high']))} au {k['valuation_date']}, telle qu'indiquée sur votre relevé ; le montant "
               "remboursé est fixé avec les écarts de crédit publiés",
               f"{rng((k['low'], k['high']))} at {k['valuation_date']}, as on your statement; the amount refunded is set "
               "with the published credit spreads")
             if k["basis"] == "a" else
             t("établie avec les hypothèses à la date de votre demande, avec les intérêts jusqu'au remboursement "
               "(r. 6, art. 67.5)", "determined with the assumptions at the date of your application, with interest to "
               "the refund (r. 6 s. 67.5)")),
            (t("Vos instructions (Loi, art. 66, 2e al.)", "Your instructions (Act s. 66, second paragraph)"),
             t("indiquez au comité comment le remboursement doit être fait : ", "tell the committee how the refund is to "
               "be made: ") + t(" ; ", "; ").join(t(f, e) for e, f in readings.REFUND_FORMULAS)
             + t(f". Écrivez au comité en indiquant la référence {html.escape(c.get('ref') or '-')} du présent avis.",
                 f". Write to the committee quoting the reference {html.escape(c.get('ref') or '-')} of this notice.")),
            (t("Sans réponse", "With no reply"),
             (t(f"sans réponse dans les 30 jours de l'envoi du présent avis, soit après le {default}, le comité pourra "
                "vous rembourser (Loi, art. 66, 2e al.)",
                f"with no reply within 30 days of the sending of this notice, that is after {default}, the committee may "
                "make the refund (Act s. 66, second paragraph)") if default else
              t("sans réponse dans les 30 jours de l'envoi du présent avis, le comité pourra vous rembourser (Loi, art. "
                "66, 2e al.)", "with no reply within 30 days of the sending of this notice, the committee may make the "
                "refund (Act s. 66, second paragraph)"))),
        ]
    title = (t("Avis : votre remboursement, vos instructions (Loi, art. 66)", "Notice: your refund, your instructions "
               "(Act s. 66)") if k["choice"] == "refund" else t("Confirmation de votre choix", "Confirmation of your election"))
    body = (f"<h1>{title}</h1>"
            f"<p>{t('Régime de retraite des employés salariés de Ferronnerie Val-Brume inc. (FICTIF)', 'Pension Plan for the Salaried Employees of Ferronnerie Val-Brume inc. (FICTIONAL)')}</p>"
            "<table>" + "".join(f"<tr><th>{a}</th><td>{b}</td></tr>" for a, b in rows) + "</table>"
            f"<p style='font-size:12px'>{t('Document de démonstration (FICTIF). Les numéros renvoient aux articles du texte du régime, à la Loi sur les régimes complémentaires de retraite (RLRQ c R-15.1) et à son règlement (r. 6).', 'Demonstration document (FICTIONAL). Numbers refer to sections of the plan text, the Supplemental Pension Plans Act (CQLR c R-15.1) and its regulation (r. 6).')}</p>"
            f"<p style='font-size:12px'>ENCLUME {html.escape(c.get('legacy_no') or '-')} · {t('Référence', 'Reference')} "
            f"{html.escape(c.get('ref') or '-')}</p>")
    return page(t("Avis", "Notice") if k["choice"] == "refund" else "Confirmation", body)
