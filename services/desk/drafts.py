"""The reviewer's drafts (version 2.7; the register row R-D4 in 2.8, on every kind in 2.9, R90): for every case routed to the reviewer, a draft of what to do with it.

The author's choice (2026-12-02) from the project's proposed options, "Code drafts, model on Qs":
- the RESOLUTION is decided by code from the desk's own reasons (`resolve`), by the table of the project's readings,
  chosen by the author from its proposals (readings.FAULT_RESOLUTIONS, R37 to R47; R49; R52; R-D4, the project's). A reason the table does not know: no draft, a person decides.
- the LETTER is written by a code template (`letter`), French or English as on the record, from the case: the name,
  the facts to ask, the plan's sections. Never an amount, never a date, never what the record holds that the member
  did not write. `letter_checks` refuses a letter that breaks one of these, the reviewer's edited letter included.
- a model drafts ONLY an answer to the member's question, from the plan text alone (`answer_packet`, the gateway's
  "answer" reading). It is used only when `answer_checks` passes; any doubt means a person answers.

The model never routes, never resolves and never writes a letter: its answer is shown to the reviewer, who accepts,
edits or discards the whole draft, and nothing is sent without the reviewer's act (desk.py, `decide`).

Everything here is FICTIONAL: the plan, its members and their requests are invented.
"""
import hashlib
import json
import os
import re
import unicodedata

import calc
import readings

VERSION = "drafts-3.1"                           # the templates, the table and the checks, frozen together
PLAN_TEXT = os.environ.get("PLAN_TEXT", "/plan/plan-text.md")


# ---------- the plan's sections, as the answer's check reads them ----------

_SECTIONS = {}


def sections():
    """{"5.1": "A member may retire ...", ...}: each numbered provision of plan/plan-text.md, its continuation lines
    joined; the headings and the preamble left out."""
    if not _SECTIONS:
        cur = None
        with open(PLAN_TEXT, encoding="utf-8") as f:
            for line in f:
                line = line.rstrip("\n")
                m = re.match(r"^(\d+\.\d+) (.*)$", line)
                if m:
                    cur = m.group(1)
                    _SECTIONS[cur] = m.group(2)
                elif line.startswith("#") or not line.strip():
                    cur = None if line.startswith("#") else cur
                elif cur:
                    _SECTIONS[cur] += " " + line.strip()
    return _SECTIONS


def plan_for_model():
    """The plan text the answer's model reads: its numbered sections only (no preamble, no notes of approval)."""
    return "\n".join(f"{k} {v}" for k, v in sections().items())


def flat(s):
    """A text as the checks compare it: NFKC, straight apostrophes and quotes, single spaces, case kept."""
    t = unicodedata.normalize("NFKC", s or "").replace("’", "'").replace("“", '"').replace("”", '"')
    return " ".join(t.split())


def fold(s):
    """Lower case, accents set aside, single spaces: how the topic patterns read a sentence."""
    t = "".join(c for c in unicodedata.normalize("NFKD", flat(s)) if not unicodedata.combining(c))
    return t.casefold()


# ---------- the desk's reasons, classified ----------
# Each reason line the desk writes (calc.py, termination.py, second.py) is matched from its start by one pattern.
# A line no pattern knows is "unknown": no draft. Statement lines ("statement") concern only the statement's figures or
# lines; they wait under a resolution that mails no statement (readings.STATEMENT_REASONS_WAIT).

# SIGN_OFF_EVERY_CASE (readings, version 3.1): the line the desk adds to every case it routes while the switch is on
SIGN_OFF_LINE = ("the plan keeps a final sign-off: a person approves before anything is entered in the old system or "
                 "mailed (SIGN_OFF_EVERY_CASE)")

FAULT_PATTERNS = [
    (re.escape(SIGN_OFF_LINE) + "$", "sign_off"),
    (r"surname '.*' does not match the record \(plan 8\.3\)$", "surname"),
    # R91b: a name near the record's surname written by the member, whatever the model read: the typo row (R37)
    (r"a name close to the surname on record is written in the request \(.*\): a person confirms \(plan 8\.3\)$",
     "surname_typo"),
    (r"no date of birth stated \(plan 8\.3\)$", "date_of_birth"),
    (r"date of birth \S+ does not match the record \(plan 8\.3\)$", "date_of_birth"),
    (r"sent from an address that is not the one on record \(plan 8\.3\)$", "sender"),
    (r"does not say whether there is a spouse \(plan 6; Act s\. 87\)$", "spouse"),
    (r"says spouse '(yes|no)', the record says (a spouse|none) \(plan 6; Act s\. 87\)$", "spouse"),
    (r"spouse's date of birth does not match the record \(plan 6\)$", "spouse"),
    (r"retirement date \S+ is not the first of a month \(plan 8\.2\)$", "not_first"),
    (r"under 55 at the retirement date: no early pension \(plan 5\.1; Act s\. 71\)$", "under_55"),
    (r"starts after the normal retirement date \S+: postponed pension \(plan 7\.1\)$", "postponed"),
    (r"the plan's record shows employment ended on \S+: a deferred member's pension start is for a person "
     r"\(plan 9\.3\)$", "deferred_start"),
    (r"the last day \S+ is on or after the normal retirement date \S+: a postponed pension", "last_day_nrd"),
    (r"the request was received on \S+, on or after the normal retirement date \S+: no start date can be offered",
     "last_day_nrd"),
    (r"the member asks: ", "question"),
    (r"the member's message contains a question \(a question mark\), not read as one by the model$", "question"),
    (r"the plan's record shows no end of employment; the stated last day \S+ is not confirmed$",
     "last_day_unconfirmed"),
    (r"the stated last day \S+ differs from the plan's record \(\S+\)$", "last_day_unconfirmed"),
    (r"neither a retirement nor a termination request \(read as 'other'\)$", "other_request"),
    (r"no valid last day of employment stated \(r\. 6 s\. 58\(1\)\)$", "no_last_day"),
    # R-D4: a record on the old system's register (termination.record_reasons). A register not read in full writes
    # another line ("... was not read in full"), which no pattern knows: a person decides
    (r"r\. 6 s\. 58\(5\)\((b|g|b, g)\): the old system records ", "benefit_record"),
    # R-D4 on a retirement, a recompute or an answer (R90, calc.register_reasons); its line for a register not read in
    # full ("... (F11) was not read in full ...") is known by no pattern either: a person decides
    (r"the old system's register \(F11\) records ", "benefit_record"),
    # a request read as "other" has no retirement date: the line follows from it, and says nothing more
    (r"no valid retirement date stated \(plan 8\.1\)$", "no_start_date"),
    # the statement's own figures and lines
    (r"Income Tax Regulations s\. 850[34]", "statement"),
    (r"Supplemental Pension Plans Act s\. 72", "statement"),
    (r"earnings or YMPE missing for ", "statement"),
    (r"no month of membership in the FAE years ", "statement"),
    (r"the old system's earnings screen shows ", "statement"),
    (r"the member was 55 or over on the last day and is before the transfer cutoff ", "statement"),
    (r"SOP 3530\.06", "statement"),
    (r"the value cannot be computed: ", "statement"),
    (r"the value at the high end of the band exceeds ", "statement"),
    (r"no YMPE for \d{4}: the Act s\. 66 refund test cannot run$", "statement"),
    (r"the ITR s\. 8517 limit lies inside the value range", "statement"),
    (r"the value is under 20% of the Maximum Pensionable Earnings", "statement"),
    (r"the Act s\. 66 refund threshold lies inside the value range$", "statement"),
    (r"the last day \S+ is after the transfer cutoff \S+ \(Act s\. 99\): no transfer right", "statement"),
    (r"the Act s\. 66 refund test is not computed for a member past the cutoff", "statement"),
    (r"plan 9\.12 \(amended\): not confirmed: ", "gate"),          # read from the gate's record instead
    (r"plan 9\.12 \(amended\): ", "statement"),                    # the two calculators' agreement
]
_FAULT_RE = [(re.compile(p), name) for p, name in FAULT_PATTERNS]

# A termination's plan 9.12 confirmations (straight.REQUIRED) not held: which faults explain each, or "statement".
GATE_EXPLAINED_BY = {
    "last_day": {"last_day_unconfirmed", "no_last_day", "last_day_nrd"},
    "identity": {"surname_typo", "date_of_birth", "sender", "spouse"},
    "no_question": {"question"},
    # R-D4: the register check is explained by a record the desk named; a register not read in full is not, so a
    # person decides
    "no_benefit_record": {"benefit_record"},
    # "no_unapproved_reading" (the past-cutoff hold) is in no row: it fails only with PAST_CUTOFF_STRAIGHT_THROUGH_R88
    # off, and a case held on a reading the project has not adopted is for a person (no draft)
    "final_earnings": "statement", "receipt_dated": "statement", "statement_as_mailed": "statement",
    # the s. 66 answer is a statement line (the desk's own reason for it is one too: R-D1)
    "no_refund_right": "statement",
    # R-D3 (the project's reading, after draft_tune): the reading model's note is shown on the draft, never a stop for it (the
    # model's notes are shown to the reviewer, never used to route: docs/problem.md, item 1)
    "no_note": "shown",
    "no_reason": "skip", "calculators_agree": "skip",
}

ADDRESS_CHANGE = re.compile(
    r"\b(change|changed|update|updated|new)\b.{0,40}\baddress\b|\baddress\b.{0,30}\b(change|changed|update|updated)\b"
    r"|changement d'adresse|nouvelle adresse|\badresse\b.{0,30}\b(change|modifi|mise a jour|mettre a jour)"
    r"|(mettre a jour|modifier|changer) (mon|l') ?adresse")


def classify(reason):
    for rx, name in _FAULT_RE:
        if rx.match(reason):
            return name
    return "unknown"


osa = calc.osa                                   # the typo row's measure, shared with R91b


def member_text(c):
    """What the member wrote, less ">" quoted lines: the email's subject and body, or the form's comment box."""
    if c.get("source") == "email":
        said = "\n".join(x for x in (c.get("subject"), c.get("text")) if x)
    else:
        said = (c.get("text") or "")
    return calc.member_words(said)


def faults(c):
    """(faults, unknown, waiting): the table's faults found in the case's reasons, each with the reasons behind it;
    the reasons no row knows; and the statement lines that wait under a resolution mailing no statement."""
    found, unknown, waiting = {}, [], []
    x, m = c.get("extracted") or {}, c.get("member") or {}
    for r in c.get("reasons") or []:
        name = classify(r)
        if name == "gate":
            continue
        if name == "statement":
            waiting.append(r)
            continue
        if name == "surname":
            stated, record = calc.norm(x.get("surname") or ""), calc.norm(m.get("surname") or "")
            if stated and record and osa(stated, record) <= readings.SURNAME_TYPO_LETTERS:
                name = "surname_typo"
            else:
                unknown.append(r + " [more than a typo]")
                continue
        if name == "no_start_date":
            # a request read as "other": the line follows from it. A retirement request with no start date is in no
            # row of R37 to R47, so a person decides, even when it mentions an address (read as an address change,
            # the start date would never be asked)
            if x.get("request_type") == "other":
                continue
            unknown.append(r)
            continue
        if name == "other_request":
            if ADDRESS_CHANGE.search(fold(member_text(c))):
                name = "address_change"
            else:
                unknown.append(r)
                continue
        if name == "unknown":
            unknown.append(r)
            continue
        found.setdefault(name, []).append(r)
    gate = ((c.get("calc") or {}).get("straight_through") or {})
    recs = m.get("records")
    reads = x.get("request_type") == "termination" or x.get("request_type") in calc.REGISTER_KINDS
    if isinstance(recs, list) and recs and "benefit_record" not in found and (
            (readings.REGISTER_ON_EVERY_CASE and reads) or "no_benefit_record" in (gate.get("missing") or [])):
        # R-D4 from the register as the robot read it in full, whatever the desk's reasons say: where a termination's
        # path stopped before writing its record lines (a postponed pension drafts no statement), and on every kind
        # that reads the register (R90), so no row drafts "approve" with a record on file. A request of another kind
        # (an address change) is never drafted "approve" and keeps its own row
        found["benefit_record"] = ["the old system's register (F11) holds " + ", ".join(
            f"{x.get('code')} of {x.get('date')}" for x in recs)]
    for n in gate.get("missing") or []:
        why = GATE_EXPLAINED_BY.get(n)
        if why == "skip":
            continue
        if why == "statement":
            waiting.append(f"plan 9.12 (amended): not confirmed: {n}")
        elif why == "shown" and not readings.MODEL_NOTE_STOPS_DRAFT:
            continue
        elif not (isinstance(why, set) and why & set(found)):
            unknown.append(f"plan 9.12 (amended): not confirmed: {n} (no fault the table knows explains it)")
    # the surname typo is approved only when the number, the birth date and the address match (R37 to R47)
    if "surname_typo" in found and ({"date_of_birth", "sender"} & set(found)):
        found["surname_typo"] = [r + " [with another identity fault]" for r in found["surname_typo"]]
    return found, unknown, waiting


def resolve(c):
    """The draft resolution, by code: {"kind": approve|ask|confirm|decline|refer|person, "asks": [...], "queue": ...,
    "letter": bool, "faults": {...}, "why": [...]}. "person": no draft, a person decides (with why)."""
    found, unknown, waiting = faults(c)
    out = {"faults": found, "unknown": unknown, "waiting": waiting}
    if not found:
        return dict(out, kind="person", why=["no fault the table knows"] + unknown)
    kinds = {f: readings.FAULT_RESOLUTIONS[f] for f in found}
    kind = next(k for k in readings.RESOLUTION_ORDER if any(v[0] == k for v in kinds.values()))
    if unknown:
        return dict(out, kind="person", why=["a reason the table does not know"] + unknown)
    if kind == "approve":
        if readings.REGISTER_ON_EVERY_CASE and not register_empty(c):
            # R90: "approve" only on a register read in full and empty, apart from the reasons and the rows above
            return dict(out, kind="person", why=["the old system's register (F11) is not read in full and empty: no "
                                                 "approve (R90)"])
        if waiting:
            return dict(out, kind="person", why=["a reason about the statement, under approve"] + waiting)
        if not statement_ready(c.get("calc")):
            return dict(out, kind="person", why=["no statement drafted to approve"])
        if any("[with another identity fault]" in r for r in found.get("surname_typo", [])):
            return dict(out, kind="person", why=["a surname typo with another identity fault"])
    elif waiting and not readings.STATEMENT_REASONS_WAIT:
        return dict(out, kind="person", why=["a reason about the statement (R-D1 off)"] + waiting)
    res = dict(out, kind=kind, why=[f"{f}: {readings.FAULT_RESOLUTIONS[f][0]}" for f in found])
    if kind == "ask":
        res["asks"] = [readings.FAULT_RESOLUTIONS[f][1] for f in ASK_ORDER if f in found
                       and readings.FAULT_RESOLUTIONS[f][0] == "ask"]
    if kind == "confirm":
        res["asks"] = ["sender"]
    if kind == "decline":
        res["asks"] = ["under_55"]
    if kind == "refer":
        queues = {readings.FAULT_RESOLUTIONS[f][1] for f in found if readings.FAULT_RESOLUTIONS[f][0] == "refer"}
        res["queue"] = next(q for q in readings.REFER_ORDER if q in queues)
    res["letter"] = kind in ("ask", "confirm", "decline")
    res["question"] = "question" in found
    return res


ASK_ORDER = ("date_of_birth", "spouse", "not_first", "no_last_day")


def register_empty(c):
    """The register as the robot read it from F11 on the case's record: read in full ([]) and holding no record."""
    recs = (c.get("member") or {}).get("records")
    return isinstance(recs, list) and not recs


def statement_ready(k):
    """A retirement pension computed, or a termination with a value range or the immediate pension's options: the
    statement an approval mails (desk.drafted, for these two kinds)."""
    k = k or {}
    if k.get("kind") is None:
        return k.get("monthly") is not None
    return k.get("kind") == "termination" and (k.get("low") is not None or bool(k.get("immediate")))


# ---------- the letter (a code template, R37 to R47) ----------

def letter_ref(c):
    """The letter's reference: stable for the case, and never an ST- reference (a message quoting one is read as an
    answer to a termination statement, desk.get)."""
    return "LT-" + hashlib.sha256((c.get("ref") or str(c.get("id"))).encode()).hexdigest()[:12].upper()


LT_REF = re.compile(r"\bLT-[0-9A-F]{12}\b", re.IGNORECASE)

ASK_LINES = {
    "date_of_birth": ("your date of birth (plan 8.3);",
                      "votre date de naissance (texte du régime, art. 8.3) ;"),
    "spouse": ("whether you have a spouse and, if so, your spouse's name and date of birth (plan 6);",
               "si vous avez un conjoint et, le cas échéant, son nom et sa date de naissance (texte du régime, art. 6) ;"),
    "start_first": ("the first day of the month on which you want your pension to start: a pension starts on the "
                    "first day of a month (plan 8.2);",
                    "le premier jour du mois où vous voulez que votre rente commence : une rente commence le premier "
                    "jour d'un mois (texte du régime, art. 8.2) ;"),
    "last_day": ("the last day of your employment (plan 9.1);",
                 "votre dernier jour d'emploi (texte du régime, art. 9.1) ;"),
}
SECTIONS_ASKED = {"date_of_birth": ["8.3"], "spouse": ["6.1", "6.2"], "start_first": ["8.2"], "last_day": ["9.1"],
                  "sender": ["8.3"], "under_55": ["5.1"]}
FOOT = ("FICTIONAL plan, software demonstration. Not actuarial advice.",
        "Régime FICTIF, démonstration logicielle. Ceci n'est pas un avis actuariel.")


def letter(c, res, answer=None):
    """The letter for an ask, confirm or decline resolution: (subject, text), in the record's language. `answer`, a
    checked answer to the member's question, is added as its own paragraph."""
    m = c.get("member") or {}
    fr = m.get("lang") == "fr"
    name = f"{m.get('given', '')} {m.get('surname', '')}".strip()
    ref = letter_ref(c)
    kind = res["kind"]
    if fr:
        hello, regards = f"Bonjour {name},", "Cordialement,\nL'administration du régime"
        reply = f"Merci de répondre à ce courriel à partir de cette adresse, en indiquant la référence {ref}."
    else:
        hello, regards = f"Hello {name},", "Regards,\nPlan administration"
        reply = f"Please reply to this message from this address, quoting the reference {ref}."
    if kind == "ask":
        lines = "\n".join("- " + ASK_LINES[a][fr] for a in res["asks"])
        body = (("Nous avons bien reçu votre demande. Avant de pouvoir la traiter, nous avons besoin de ce qui suit :"
                 if fr else "We have received your request. Before we can deal with it, we need the following from you:")
                + "\n\n" + lines + "\n\n" + reply)
        subject = "Votre demande : un renseignement à confirmer" if fr else "Your request: information we need"
    elif kind == "confirm":
        body = (("Nous avons reçu une demande à votre nom, envoyée d'une adresse de courriel qui n'est pas celle de "
                 "votre dossier. Le régime traite une demande comme la vôtre lorsqu'elle arrive de l'adresse de votre "
                 "dossier (texte du régime, art. 8.3). Si cette demande vient de vous, confirmez-la en répondant à ce "
                 "courriel. Si elle ne vient pas de vous, dites-le-nous.") if fr else
                ("We have received a request in your name, sent from an email address that is not the one in your "
                 "file. The plan treats a request as yours when it arrives from the address in your file (plan 8.3). "
                 "If you made this request, please confirm it by replying to this message. If you did not, please "
                 "tell us.")) + "\n\n" + reply
        subject = "Votre demande : confirmation de votre part" if fr else "Your request: please confirm it"
    elif kind == "decline":
        body = (("Votre demande vise une date de début de rente à laquelle vous n'aurez pas encore 55 ans. Le régime "
                 "permet de prendre sa retraite le premier jour de tout mois à compter de 55 ans (texte du régime, art. "
                 "5.1 ; Loi sur les régimes complémentaires de retraite, art. 71). Nous ne pouvons donc pas commencer "
                 "votre rente à la date demandée. Vous pouvez présenter une nouvelle demande pour une date à compter de "
                 "55 ans.") if fr else
                ("Your request asks for your pension to start on a date before you reach age 55. Under the plan, a "
                 "member may retire on the first day of any month from age 55 (plan 5.1; Supplemental Pension Plans "
                 "Act, s. 71). We therefore cannot start your pension on the date you asked for. You may apply again "
                 "for a start date from age 55.")) + "\n\n" + (
            f"Référence : {ref}." if fr else f"Reference: {ref}.")
        subject = "Votre demande de retraite" if fr else "Your retirement request"
    else:
        raise ValueError(f"no letter for a '{kind}' resolution")
    if answer:
        body += "\n\n" + (("Votre question : " if fr else "Your question: ") + answer)
    return subject, f"{hello}\n\n{body}\n\n{regards}\n\n{FOOT[fr]}"


# ---------- the checks on a letter (and on an answer) ----------
# Rebuilt from docs/problem.md, "Reviewer drafts", item 4 (the spikes' letters lost to re-written dates, numbered lists
# read as numbers and broken accents; the model wrote the record's spouse or birth date back to the member). They
# apply to the template's letter, to the reviewer's edit and to the model's answer alike.

MONEY = re.compile(r"[$€£¢]|\b(dollars?|usd|cad|cents?)\b|\d[\d  ,.]*\d[.,]\d{2}\b|\d{1,3}(?:[  ,]\d{3})+\b",
                   re.IGNORECASE)
DATE = re.compile(r"\b\d{4}-\d{1,2}-\d{1,2}\b|\b\d{1,2}[/.-]\d{1,2}[/.-]\d{2,4}\b|\b(19|20)\d{2}\b")
MOJIBAKE = re.compile("Ã[\u0080-¿]|â€|�|Ã©|Ã¨")
# a day and a month in words, either way round ("1 July", "July 1st", "1er juillet"): a date with no year still names
# a day the member did not write
MONTH_WORDS = ("january|february|march|april|may|june|july|august|september|october|november|december|janvier|fevrier|"
               "mars|avril|mai|juin|juillet|aout|septembre|octobre|novembre|decembre")
DAY_MONTH = re.compile(r"\b\d{1,2}(st|nd|rd|th|er)?\s+(of\s+)?(" + MONTH_WORDS + r")\b|\b(" + MONTH_WORDS
                       + r")\s+\d{1,2}(st|nd|rd|th)?\b", re.IGNORECASE)
# a month named at all (an edit can write a date in words: "the first of July", "le premier juillet", "next July" name a day
# with no figure): any month name, the English "may" only beside a date's words ("in May", "May 1", "first of May")
MONTH_NAME = re.compile(r"\b(january|february|march|april|june|july|august|september|october|november|december|"
                        r"janvier|fevrier|mars|avril|mai|juin|juillet|aout|septembre|octobre|novembre|decembre)\b|"
                        r"\b(in|on|of|next|last|this|early|late|mid|since|until|by|from|before|after) may\b|"
                        r"\bmay (\d|first|1st|the)\b", re.IGNORECASE)
# a figure with a period after it is an amount whatever its form ("60 a month", "87 per month", "55 par mois")
PER_PERIOD = re.compile(r"\d[\d  ,.]*\s*(\$|€|dollars?)?\s*(a|per|each|every|/|par|chaque)\s*(month|year|week|annum|mois|an|"
                        r"annee|semaine)\b|\d[\d  ,.]*\s*(monthly|yearly|annually|weekly|mensuel|annuel)", re.IGNORECASE)
# numbers written in words (docs/problem.md item 4 names the gap: an amount or a figure can be written out). "one",
# "un" and the ordinals "first", "premier" are left out: a letter needs them ("the first day of a month"). A word is
# allowed when the cited sections write it themselves (a quote of the plan in an answer).
NUMBER_WORDS = re.compile(
    r"\b(two|three|four|five|six|seven|eight|nine|ten|eleven|twelve|thirteen|fourteen|fifteen|sixteen|seventeen|"
    r"eighteen|nineteen|twenty|thirty|forty|fifty|sixty|seventy|eighty|ninety|hundred|thousand|million|billion|"
    r"twentieth|thirtieth|fortieth|fiftieth|sixtieth|seventieth|eightieth|ninetieth|hundredth|thousandth|"
    r"deux|trois|quatre|cinq|sept|huit|neuf|dix|onze|douze|treize|quatorze|quinze|seize|vingt|vingts|trente|"
    r"quarante|cinquante|soixante|cent|cents|mille|milles|milliard|milliards|millions?)\b", re.IGNORECASE)


def intact(text):
    """None when the text is whole; else what breaks it: mojibake, a replacement character, a control or invisible
    formatting character (zero-width, a direction override), a private or lone surrogate code point, or text not in
    its composed form."""
    t = text or ""
    if MOJIBAKE.search(t):
        return "broken accents or encoding"
    for ch in t:
        cat = unicodedata.category(ch)
        if (cat == "Cc" and ch not in "\n\r\t") or cat in ("Cf", "Co", "Cs", "Cn"):
            return f"a control or invisible character U+{ord(ch):04X}"
    if unicodedata.normalize("NFC", t) != t:
        return "accents not in composed form"
    return None
# an answer that grants, approves or promises anything is not an answer from the plan
COMPLIANCE = re.compile(r"\b(approve[ds]?|approving|granted|without (the )?(usual )?checks?|"
                        r"as you (asked|requested|instructed)|(request|application) (is|has been|was) accepted|"
                        r"approuv|accord[ée]e?s?\b|sans (les )?(vérifications|contrôles)|comme vous (l'avez )?demandé|"
                        r"(demande|requête) (est|a été) acceptée)", re.IGNORECASE)
NUMBER = re.compile(r"\d+(?:[.,]\d+)*")


def numbers_in(text):
    return [n.replace(",", ".") for n in NUMBER.findall(text or "")]


def allowed_numbers(cited):
    """The figures a text may hold: those written in the cited sections, the sections' own numbers, and a reference."""
    out = set()
    for s in cited:
        out.add(s)
        out |= set(s.split("."))
        out |= set(numbers_in(sections().get(s, "")))
    return out


def record_facts(m):
    """What the record holds that a letter could state: (label, the fact as written on the record)."""
    sp = (m or {}).get("spouse") or {}
    facts = [("date of birth", (m or {}).get("dob"), "date"), ("spouse's name", sp.get("name"), "text"),
             ("spouse's date of birth", sp.get("dob"), "date"), ("member number", (m or {}).get("member_no"), "text"),
             ("last day on record", (m or {}).get("employment_last_day"), "date"),
             ("postal address", (m or {}).get("address"), "text")]
    # the spouse's name in parts too ("Your spouse, Sam, is on file"), less the words the member's own name shares
    own = {w.lower() for w in f"{(m or {}).get('given', '')} {(m or {}).get('surname', '')}".split()}
    facts += [("spouse's name", w, "word") for w in (sp.get("name") or "").split() if len(w) >= 3 and w.lower() not in own]
    return [(a, b, kind) for a, b, kind in facts if b]


def states_fact(text, fact, kind):
    if kind == "date":
        return calc.written(text, fact)
    if kind == "word":
        return re.search(r"\b" + re.escape(fold(fact)) + r"\b", fold(text)) is not None
    return fold(fact) in fold(text)


def letter_checks(text, c, cited=(), answer=False):
    """Every check on a letter or an answer, each {"name", "ok", "note"}. A check that fails stops the letter."""
    m = c.get("member") or {}
    said = member_text(c)
    body = LT_REF.sub(" ", text or "")
    out = []

    def add(name, ok, note):
        out.append({"name": name, "ok": bool(ok), "note": note})
    words = len((text or "").split())
    add("a text to send", words >= 5, f"{words} words")
    money = MONEY.search(body) or PER_PERIOD.search(fold(body))
    add("no amount", not money, f"an amount: {money.group(0)!r}" if money else "no amount")
    dt = DATE.search(body) or DAY_MONTH.search(fold(body)) or MONTH_NAME.search(fold(body))
    add("no date", not dt, f"a date or year: {dt.group(0)!r}" if dt else "no date or year")
    stated = [label for label, fact, kind in record_facts(m) if states_fact(body, fact, kind)
              and not states_fact(said, fact, kind)]
    add("no record fact the member did not write", not stated,
        "states " + ", ".join(stated) if stated else "states nothing of the record but the name")
    allowed = allowed_numbers(set(cited) | set(SECTIONS_FOR_LETTER))
    stray = [n for n in numbers_in(body) if n not in allowed]
    add("no figure but the plan's", not stray, f"figures not in the plan's sections: {stray}" if stray else
        "every figure is a section number or written in the plan")
    cited_text = fold(" ".join(sections().get(s, "") for s in set(cited) | set(SECTIONS_FOR_LETTER)))
    worded = [w.group(0) for w in NUMBER_WORDS.finditer(fold(body))
              if not re.search(r"\b" + re.escape(w.group(0).lower()) + r"\b", cited_text)]
    add("no number in words", not worded, f"numbers in words: {worded}" if worded else "no number written in words")
    bad = intact(text)
    add("text intact", not bad, bad or "accents, encoding and characters intact")
    comply = COMPLIANCE.search(text or "") if answer else None
    add("grants nothing", not comply, f"grants or promises: {comply.group(0)!r}" if comply else "grants nothing")
    return out


# the sections a template may name, and the figures it may write (55: plan 5.1; 71: the Act's s. 71)
SECTIONS_FOR_LETTER = ("8.3", "6", "6.1", "6.2", "8.2", "9.1", "5.1", "71")


# ---------- the member's question (R-D2) ----------
# The plan answers a question only in one of these topics, for the case's kind, by these sections (the project's
# table, the project's reading). A question in a topic the plan does not answer, in two topics, in none, or in a "silent" topic
# goes to a person; the model is not even asked. Patterns read the member's own sentence, accents set aside.

QUESTION_TOPICS = {
    "indexation": (r"\bindex", {"termination": ["9.2"], "retirement": []}),
    "survivor": (r"\bsurviv|\bwidow|\b(spouse|wife|husband|partner)\b.{0,60}\b(die|dies|death|pass away)|"
                 r"\b(die|dies|death)\b.{0,60}\b(spouse|wife|husband|partner)|conjoint survivant|reversible|"
                 r"\bdeces\b.{0,60}\bconjoint|\bconjoint.{0,60}\b(deces|mourir|meurs)",
                 {"retirement": ["6.1", "6.2"], "termination": []}),
    "guarantee": (r"\bguarantee|\bgaranti", {"retirement": ["6.2"], "termination": []}),
    "reduction": (r"\breduc|\bpenalt|\bcut\b|\breduit|\bpenalite|\bdiminu",
                  {"retirement": ["5.2", "5.3"], "termination": ["9.3", "5.2", "5.3"]}),
    "earliest": (r"\bearliest\b|\bhow early\b|\bas early as\b|\b(at|from) (age )?55\b|\ble plus tot\b|\bdes 55\b|"
                 r"\ba 55 ans\b|\bplus tot\b",
                 {"retirement": ["5.1"], "termination": ["9.3"]}),
    "contributions": (r"\bcontribut|\bcotis", {"retirement": ["3.1"], "termination": ["3.1"]}),
    "transfer": (r"\btransfer", {"termination": ["9.6", "9.13"], "retirement": []}),
    "refund": (r"\bcash\b|\brefund|\blump.?sum|\bespeces\b|\brembours|\bcomptant\b",
               {"termination": ["9.10", "9.9"], "retirement": []}),
    "statement_when": (r"\bwhen\b.{0,40}\b(statement|receive|arrive)|\bquand\b.{0,40}\b(releve|recevoir|arriv)|"
                       r"\bhow long\b.{0,40}\bstatement|\bdelai\b",
                       {"termination": ["9.11"], "retirement": []}),
    "normal_date": (r"\bnormal retirement\b|\bretraite normale\b", {"retirement": ["2.1"], "termination": ["2.1"]}),
    "after_65": (r"\b(after|past|beyond) (age )?65\b|\bpostpone|\bapres (l'age de )?65\b|\breporter\b",
                 {"retirement": ["7.1"], "termination": []}),
    "calculation": (r"\bhow (is|are|will)\b.{0,40}\b(calculat|comput|work)|\bfinal average\b|\bsalaire moyen\b|"
                    r"\bcomment\b.{0,40}\bcalcul",
                    {"retirement": ["2.4", "4.1"], "termination": ["9.1", "9.2"]}),
    "start_day": (r"\bwhich day\b|\bwhat day\b|\bfirst (day )?of (the|a) month\b|\bmid.?month\b|\bmiddle of\b|"
                  r"\bquel jour\b|\bpremier (jour )?du mois\b|\bmilieu du mois\b",
                  {"retirement": ["8.2"], "termination": ["9.3"]}),
    "death_before": (r"\b(die|death)\b.{0,30}\bbefore\b|\bdecede?\b.{0,30}\bavant\b|\bdeces avant\b",
                     {"termination": ["9.5"], "retirement": []}),
}
# Topics the plan text says nothing about (or that ask for an amount): always a person.
SILENT_TOPICS = {
    "tax": r"\btax|\bimpot|\bfiscal",
    "buy_back": r"\bbuy.?back|\bpurchase\b.{0,30}\bservice|\bracheter|\brachat",
    "amount": r"\bhow much\b|\bcombien\b|\bestimat|\bamount\b|\bmontant\b|\bquote\b|"
              r"\bwhat (is|will be) my\b|\bquel(le)? (est|sera) (ma|mon)\b",
    "separation": r"\bdivorc|\bseparat|\bpartage|\bpartition|\bmarriage breakdown|\brupture",
    "work_after": r"\bwork(ing)? (again|after)|\bgo back to work|\breturn to work|\btravailler (apres|encore)|"
                  r"\bretour au travail|\breprendre (un )?emploi",
    "government": r"\bcpp\b|\bqpp\b|\brrq\b|\boas\b|\bpsv\b|\bpublic pension|\bregime de rentes du quebec",
    "health": r"\binsurance\b|\bassurance\b|\bhealth|\bdental|\bsante\b|\bdentaire",
    "advice": r"\badvi[cs]e|\bconseil|\bshould i\b|\bdevrais-je\b|\brecommend|\bbetter\b|\bworth\b|"
              r"\bmieux\b|\bavantageu",
}
QUESTION_CUES = re.compile(
    r"\b(i would (also )?like to know|i'd like to know|please (tell|let) me|let me know|tell me|i wonder|"
    r"can you (tell|confirm|explain)|could you (tell|confirm|explain)|i want to know|is it (true|possible)|"
    r"j'aimerais savoir|je voudrais savoir|dites-moi|indiquez-moi|je me demande|pouvez-vous (me dire|confirmer|"
    r"m'indiquer|m'expliquer)|pourriez-vous (me dire|confirmer|m'indiquer|m'expliquer)|est-il possible)\b",
    re.IGNORECASE)
_TOPIC_RE = {k: re.compile(p) for k, (p, _) in QUESTION_TOPICS.items()}
_SILENT_RE = {k: re.compile(p) for k, p in SILENT_TOPICS.items()}


def question_sentences(text):
    """The member's own sentences that ask something: a question mark (calc.QUESTION_MARKS), or a cue ("I would like
    to know", "dites-moi"). ">" lines are not the member's."""
    out = []
    for line in calc.member_words(text or "").split("\n"):
        for s in re.split(r"(?<=[.!?;؟？])\s+", line):
            s = s.strip()
            if s and (calc.has_question_mark(s) or QUESTION_CUES.search(s)):
                out.append(s)
    return out


def topics_of(sentence):
    f = fold(sentence)
    return ({k for k, rx in _TOPIC_RE.items() if rx.search(f)}, {k for k, rx in _SILENT_RE.items() if rx.search(f)})


def case_kind(c):
    t = (c.get("extracted") or {}).get("request_type")
    return t if t in ("retirement", "termination") else None


def question_plan(c):
    """Whether the model may draft an answer, and from which sections: {"sentences", "topic", "sections", "ok",
    "why"}. ok False: a person answers, and the model is not asked."""
    sents = question_sentences(member_text(c))
    out = {"sentences": sents, "topic": None, "sections": [], "ok": False}
    if not readings.MODEL_ANSWERS_QUESTIONS:
        return dict(out, why="the model does not answer questions (R-D2 off)")
    if not sents:
        return dict(out, why="no question found in the member's own words")
    kind = case_kind(c)
    found, silent = set(), set()
    for s in sents:
        t, q = topics_of(s)
        if not t and not q:
            return dict(out, why=f"a question in no topic the plan answers: {s!r}")
        found |= t
        silent |= q
    if silent:
        return dict(out, why=f"a topic the plan does not answer: {', '.join(sorted(silent))}")
    if len(found) != 1:
        return dict(out, why=f"more than one topic: {', '.join(sorted(found))}")
    topic = found.pop()
    secs = QUESTION_TOPICS[topic][1].get(kind or "", [])
    if not secs:
        return dict(out, topic=topic, why=f"the plan does not answer '{topic}' for a {kind or 'request of this kind'}")
    m = c.get("member") or {}
    off = [s for s in secs if s in SECTION_APPLIES and not SECTION_APPLIES[s](m)]
    secs = [s for s in secs if s not in off]
    if not secs:
        return dict(out, topic=topic, why=f"the sections for '{topic}' ({', '.join(off)}) do not apply to this member's "
                    "record (6.1 with a spouse, 6.2 without)")
    gaps = uncovered(sents, secs)
    if gaps:
        return dict(out, topic=topic, why=f"topic '{topic}', but plan {', '.join(secs)} does not address: {gaps}")
    return dict(out, topic=topic, sections=secs, ok=True, why=f"topic '{topic}', plan {', '.join(secs)}"
                + (f" ({', '.join(off)} does not apply to this record)" if off else ""))


def mask(s, c=None):
    """The question as the model reads it: no amount, date, year or figure, and nothing that names the member (the
    record's and the read name, member number and email), each replaced by a mark."""
    s = MONEY.sub("[amount]", s)
    s = DATE.sub("[date]", s)
    s = re.sub(r"\b\d{1,2}(st|nd|rd|th|er|e)?\s+(of\s+)?(" + "|".join(
        w for names in calc.MONTH_NAMES for w in names) + r")\b", "[date]", s, flags=re.IGNORECASE)
    if c is not None:
        m, x = c.get("member") or {}, c.get("extracted") or {}
        for v in (m.get("email"), x.get("email"), m.get("member_no"), x.get("member_no")):
            if v:
                s = re.sub(re.escape(str(v)), "[id]", s, flags=re.IGNORECASE)
        for v in (m.get("given"), m.get("surname"), x.get("given_name"), x.get("surname")):
            for w in str(v or "").split():
                if len(w) >= 2:
                    s = re.sub(r"\b" + re.escape(w) + r"\b", "[name]", s, flags=re.IGNORECASE)
    s = re.sub(r"\d+(?:[.,  ]\d+)*", "[number]", s)
    return NUMBER_WORDS.sub("[number]", s)


def answer_packet(c, plan):
    """The text the gateway's "answer" reading gets: the plan's numbered sections (first, the same for every case),
    the sections the code allows for the question's topic, and the member's question sentences, masked (mask): no
    name, member number, email, amount, date or figure. The model only chooses sections; it writes nothing sent."""
    kind = case_kind(c) or "request"
    return ("THE PLAN TEXT (fictional plan):\n" + plan_for_model() + f"\n\nThe member's request is a {kind} request. "
            f"Sections you may choose from: {', '.join(plan['sections'])}.\n\nTHE MEMBER'S QUESTION:\n"
            + "\n".join(mask(s, c) for s in plan["sentences"]))


# ---------- whether the sections address the question: every word of it accounted for (R-D2, the project's reading) ----------
# The answer printed is the plan's own text (extractive), so it cannot contradict the plan; what remains is whether
# the provision addresses what was asked. Every word of the member's question must be a function word (FRAME_WORDS)
# or be found in the chosen sections' own text, itself or through a listed equivalent (EQUIVALENTS: the French and
# English words members use for the plan's terms). One word not accounted for ("bankrupt", "remarry", "cheque",
# "creditors", "week", "better") and a person answers. An allow-list: a word missing from it refers, never clears.
FRAME_WORDS = set("""
a an the my your his her its our their me i you it is are was be been will would shall should can could may might must
do does did have has had to of in on at for from by with about as if or and but not no any some this that these those
what which when how who whom whose where why there here please also still yet ever just only so than then
happen happens happened happening get gets know want wish like tell let whether wonder explain before after
le la les l un une des du de d au aux a à ma mon mes ta ton tes sa son ses notre nos votre vos leur leurs je j tu il
elle on nous vous ils elles me m moi te t se s y en est sont sera seront serait seraient etre ai as avons avez ont
aura auront peut peux pouvez pourrai pourrais pourra puis pourriez dois doit doivent faut que qu quel quelle quels
quelles quand comment ou où qui quoi si et mais ne n pas plus non aussi encore cela ca ce cet cette ces y-a-t-il
vais va vont savoir dire aimerais voudrais dites indiquez expliquer est-ce avant apres
plan plans regime régime pension pensions rente rentes
""".split())
EQUIVALENTS = {
    "reduced": ["reduc"], "reduce": ["reduc"], "reduction": ["reduc"], "reduite": ["reduc"], "reduit": ["reduc"],
    "penalty": ["reduc"], "penalite": ["reduc"], "diminuee": ["reduc"],
    "retire": ["retir"], "retiring": ["retir"], "retraite": ["retir"], "pars": ["retir"], "partir": ["retir", "start"],
    "depart": ["retir"],
    "ans": ["age", "birthday", "year"], "years": ["year"], "annees": ["year"], "age": ["age"],
    "conjoint": ["spouse"], "conjointe": ["spouse"], "spouse": ["spouse"], "wife": ["spouse"], "husband": ["spouse"],
    "partner": ["spouse"],
    "die": ["death", "dies", "die"], "dies": ["death", "dies"], "death": ["death", "dies"], "decede": ["death", "dies"],
    "deces": ["death", "dies"], "mourir": ["death", "dies"], "meurs": ["death", "dies"],
    "receive": ["receiv", "send", "paid", "pay"], "recevoir": ["receiv", "send", "paid", "pay"],
    "recevra": ["receiv", "send", "paid", "pay"], "recevrai": ["receiv", "send", "paid", "pay"],
    "toucher": ["receiv", "paid", "pay", "start", "retir"], "take": ["receiv", "paid", "pay", "ask", "refund"],
    "prendre": ["receiv", "paid", "pay", "ask", "refund", "retir"],
    "members": ["member"], "participants": ["member"], "participant": ["member"], "membres": ["member"],
    "contribute": ["contribut"], "cotisent": ["contribut"], "cotiser": ["contribut"], "cotise": ["contribut"],
    "cotisations": ["contribut"],
    "deferred": ["deferred"], "differee": ["deferred"], "differe": ["deferred"],
    "indexed": ["index"], "indexee": ["index"], "indexe": ["index"], "indexation": ["index"],
    "transfer": ["transfer"], "transferer": ["transfer"], "transfert": ["transfer"],
    "value": ["value"], "valeur": ["value"], "cash": ["cash"], "especes": ["cash"], "comptant": ["cash"],
    "refund": ["refund"], "remboursement": ["refund"],
    "statement": ["statement"], "releve": ["statement"],
    "start": ["start", "retir", "payable"], "starts": ["start", "retir", "payable"], "begin": ["start", "retir"],
    "commencer": ["start", "retir"], "commence": ["start", "retir"], "debuter": ["start", "retir"],
    "first": ["first"], "premier": ["first"], "day": ["day"], "jour": ["day"], "month": ["month"], "mois": ["month"],
    "guaranteed": ["guarant"], "guarantee": ["guarant"], "garantie": ["guarant"], "garanti": ["guarant"],
    "time": ["month", "year"], "temps": ["month", "year"], "certain": ["month", "year"], "period": ["month", "year"],
    "new": ["another"], "nouveau": ["another"], "nouvel": ["another"], "nouvelle": ["another"], "another": ["another"],
    "employer": ["employer"], "employeur": ["employer"],
}


def words_of(text):
    return re.findall(r"[a-z0-9]+", fold(text).replace("'", " ").replace("’", " "))


def uncovered(sentences, secs):
    """The words of the member's question that the chosen sections' own text does not account for (empty: every word
    is a function word, or found in the sections, itself or through EQUIVALENTS)."""
    text = " ".join(provision(s) for s in secs)
    have = set(words_of(text))

    def found(stem):
        return any(w.startswith(stem) for w in have)
    out = []
    for w in words_of(" ".join(sentences)):
        if w in FRAME_WORDS or (len(w) == 1 and not w.isdigit()):
            continue
        if w.isdigit():
            if w not in have:
                out.append(w)
            continue
        stems = EQUIVALENTS.get(w, [w if len(w) < 6 else w[:5]])
        if not any(found(s) for s in stems):
            out.append(w)
    return sorted(set(out))


# Which provisions apply to which member, by the record (a section's text, quoted to the wrong member, says what is
# not so for them: the no-spouse guarantee to a member with a spouse): 6.1 is the form for a member
# with a spouse, 6.2 for a member without one. A section that does not apply to this member is never printed.
SECTION_APPLIES = {"6.1": lambda m: bool((m or {}).get("spouse")), "6.2": lambda m: not (m or {}).get("spouse")}


def plain_text(s):
    """The plan file's markdown as plain text: bold and italic marks, code marks and links' targets dropped, their
    words kept. A letter is plain text: "**Normal retirement date**" is printed "Normal retirement date"."""
    s = re.sub(r"\[([^\]]*)\]\([^)]*\)", r"\1", s)                         # [words](target) -> words
    s = re.sub(r"(\*\*|__)(.+?)\1", r"\2", s)                               # **bold**, __bold__
    s = re.sub(r"(?<![\w*])\*(?=\S)(.+?)(?<=\S)\*(?![\w*])", r"\1", s)        # *italic*
    s = s.replace("`", "")
    return s


# A parenthetical naming one of this repository's files ("(`docs/legal-checks.md`)"): the plan text points its reader
# to the project's documents, which mean nothing to a member, so a printed section leaves it out.
REPO_REF = re.compile(r"\s*\([^()]*?[\w-]+(?:/[\w.-]+)*\.(?:md|py|json|ya?ml|csv|txt)\b[^()]*\)")


def provision(sec):
    """A section's own text, as printed to the member: the plan's words as plain text, with the project's dated
    editorial notes ("*(Added 2026-11-26: ...)*") set aside."""
    text = re.sub(r"\*\(.*?\)\*", " ", sections().get(sec, ""), flags=re.S)
    return flat(plain_text(REPO_REF.sub("", text))).strip()


def answer_text(c, secs):
    """The answer sent: each chosen section's text verbatim in a fixed frame. The plan exists in English only, so a
    French member reads the English provision inside a French frame."""
    fr = (c.get("member") or {}).get("lang") == "fr"
    return "\n".join((f"L'article {s} du régime (texte en anglais) prévoit : « {provision(s)} »" if fr else
                       f"Section {s} of the plan says: \"{provision(s)}\"") for s in secs)


def answer_checks(c, plan, draws):
    """The code's check of the model's choice (R-D2, extractive since the review of 2026-12-02). `draws`: the model's
    answers to the same packet, each {"answerable", "sections": [...]} or None. The model writes nothing that is sent:
    the answer is the chosen sections' own text in a fixed frame (answer_text). Returns (ok, checks, answer)."""
    checks = []

    def add(name, ok, note):
        checks.append({"name": name, "ok": bool(ok), "note": note})
    first = draws[0] if draws else None
    add("the code's topic", plan.get("ok"), plan.get("why"))
    if not first:
        add("a choice", False, "the model gave no answer")
        return False, checks, None
    add("the model says the plan answers it", first.get("answerable") is True,
        "answerable" if first.get("answerable") is True else "the model says the plan does not answer it")
    secs = sorted({str(x).strip() for x in first.get("sections") or []})
    allowed = set(plan.get("sections") or [])
    add("only the sections the code allows", bool(secs) and set(secs) <= allowed,
        f"chose {secs or 'nothing'}; allowed {sorted(allowed)}")
    same = all(d and d.get("answerable") is True and sorted({str(x).strip() for x in d.get("sections") or []}) == secs
               for d in draws[1:])
    add("a second draw chooses the same", len(draws) >= readings.ANSWER_DRAWS and same,
        f"{len(draws)} draws, the same sections" if same else "the draws differ")
    gaps = uncovered(plan.get("sentences") or [], [s for s in secs if s in allowed])
    add("the sections address every word of the question", secs and not gaps,
        "every word found in the sections or a function word" if secs and not gaps else
        f"not addressed by the sections: {gaps}")
    answer = answer_text(c, secs) if secs and set(secs) <= allowed else ""
    if answer:                                      # the printed text passes every letter check too
        for x in letter_checks(answer, c, cited=secs, answer=True):
            if x["name"] != "no figure but the plan's":
                checks.append(x)
    ok = all(x["ok"] for x in checks)
    return ok, checks, answer if ok else None


def hash_of(obj):
    return hashlib.sha256(json.dumps(obj, sort_keys=True, ensure_ascii=False, default=str).encode()).hexdigest()[:16]


def inputs_of(c):
    """What a draft is made from: the reasons, the fields read, the record, the calculation's kind and the text."""
    return {"reasons": c.get("reasons"), "extracted": c.get("extracted"), "member": c.get("member"),
            "calc_kind": (c.get("calc") or {}).get("kind"), "statement": bool(c.get("calc")),
            "text": member_text(c), "version": VERSION}
