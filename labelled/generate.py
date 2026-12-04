"""The labelled set: FICTIONAL retirement requests written many ways, each with its truth.

The truth comes from this generator, never from the automation under test:
- `expect_fields`: what the request states (the extraction is scored against it);
- `expect_route`: "clean" or "review", decided here from what was written and the member's
  record, by the plan's rules as worded in plan/plan-text.md (8.1-8.3, 5.1, 7.1, 6);
- `kind`: the variation applied, so errors can be read by kind.
Expected amounts are not here: they come from verify/oracle.py, written separately.

Splits are by seed: `tune` (seed 101) may be used to adjust the reading prompt; a held-out split
never is. `heldout` (seed 202) was measured once and its errors then changed the desk (date grounding,
statement language), so it is spent; `heldout2` (seed 303) measured the changed desk. `heldout3` (seed 404)
was run after the review fixes; its one miss changed the desk, so it is spent too; `heldout4` (seed 505)
measured the desk after that change, on a reset stack. `heldout5` (seed 606) measures the desk after the
author's two choices among the project's options (complete months in plan 5.3; the s. 8503 and s. 72 checks), which came from the author,
not from a split's results. Comparing the desk's legal checks with the separate calculator's on the members
of `heldout5` (and of earlier splits) found a rounding fault in an unmeasured change to the desk's s. 8503
check, so `heldout5` is spent;
`heldout6` (seed 707) measured the fixed desk; its members all recur from earlier splits. `heldout7` (seed 808)
draws only from members 201-300, whom no earlier split has used, so its legal-check comparison is held out on
the member as well as the request. `heldout8` (seed 2929, version 2.9) draws from members 2401-2800, a retirement pool
unseen by every earlier split, in heldout7's mix of kinds, and is labelled with the register (R90): a request whose
member carries a record on the old system's register (F11) needs a person (`REGISTER_SPLITS`). The member generator
gives a record to 11% of members (its rate, `members/generate.py` `benefit_records`), so a quarter of its requests are drawn from those members (`RECORD_SHARE`), so that "a record sent with
no person" is measured on more than a handful. It was generated after the code that runs it was frozen, and run
once. `hard_dates` (seed 1616, version 2.3) writes every date the hard way (abbreviated
months, ordinal suffixes, dates in words, glossed slash dates); it was generated after the desk's date check was
frozen and measures that check. Each change and the split behind it is in docs/prompt-log.md.

`term_heldout3` (seed 1717, version 2.4) is labelled by plan 9.12 as amended on 2026-12-02 (`term_route`): a
termination is "clean" only when every fact is confirmed and nothing refers it; the referrals that depend on the
value come from the separate calculator (verify/termination.py) on the label's member and request. It draws from
members 501-800, unseen by every earlier split, with each built fault on a member with a transfer right and a last
day on record, but for "no record" (any member with no last day on record); not otherwise screened, so a fault may
carry other reasons too. It was generated after the code that runs it was frozen, and run once.

`term_ask` (seed 1818, version 2.5) measures R81 as amended (a request for the statement alone is not a question):
60 terminations on members 801-1600, each clean when confirmed (`ask_fits`), asking for the statement in old and new
wordings, for nothing, or a real question with or without a "?" (`build_ask`). Generated after the rule was frozen
(commit b9be2fb), and run once.

`term_heldout4` (seed 1919, version 2.6) measures the author's choices of 2026-12-02 from the project's proposed options (the old system's register of
benefit records, the value and the s. 66 test past the transfer cutoff, the s. 8517 limit inside the range no reason):
60 terminations on members 1601-2400, unseen by every earlier split, labelled by `term_route` as revised for those
choices, with members past the cutoff and members carrying a record among them (`TERM4_COUNTS`, `term4_fits`).
Generated after the code that runs it was frozen, and run once.

`draft_tune` (seed 1919) and `draft_heldout2` (seed 2222; `draft_heldout`, seed 2020, superseded unrun), version 2.7: requests the desk routes to a person, each with
the draft it should get (labelled/draft_cases.py), from members 1601-2000 and 2001-2400, unseen by every earlier split.

`status_tune` (seed 3131) and `status_heldout` (seed 3030), version 3.0, measure the member-status update (R92): 60
requests mixing retirements, terminations and members' answers to a termination statement (`build_status_split`,
`STATUS_COUNTS`), each request with its `family`. `status_tune` draws from spent members (terminations and answers
from 1601-2400, retirements from 2401-2800) to rehearse the harness (harness/status_run.py); `status_heldout` draws from
members 2801-3200, unseen by every earlier split, and was generated after the code that runs it was frozen, and run
once. The expected status of each case is not here: it comes from the separate calculator (verify/status.py).

Retirement dates are in 2027: the published figures cover a 2027 start only.
"""
import argparse
import json
import random
from collections import Counter
from datetime import date
from decimal import Decimal

SEEDS = {"tune": 101, "heldout": 202, "heldout2": 303, "heldout3": 404, "heldout4": 505, "heldout5": 606, "heldout6": 707, "heldout7": 808,
         "term_tune": 909, "term_heldout": 1010, "term_heldout2": 1111, "elect_tune": 1212, "elect_heldout": 1313, "elect_transfer": 1414,
         "elect_ground": 1515, "hard_dates": 1616, "term_heldout3": 1717, "term_ask": 1818, "term_heldout4": 1919,
         "draft_tune": 1919, "draft_heldout": 2020, "draft_heldout2": 2222, "heldout8": 2929, "status_heldout": 3030,
         "status_tune": 3131}
# Which members a split may draw from, by member number: every split before heldout7 used the first 200.
# The termination splits draw from the termination pools (members 301-400 and 401-500, see members/generate.py),
# in disjoint parts: no earlier split has seen any of them, and the held-out parts are never used to tune.
# term_heldout2 (401-500) was added with version 1.3, after term_heldout had been run.
POOLS = {"heldout7": (201, 300), "term_tune": (301, 340), "term_heldout": (341, 400), "term_heldout2": (401, 500),
         "elect_tune": (301, 380), "elect_heldout": (381, 500), "elect_transfer": (381, 500),
         "elect_ground": (381, 500), "term_heldout3": (501, 800),
         "term_ask": (801, 1600), "term_heldout4": (1601, 2400),
         "draft_tune": (1601, 2000), "draft_heldout": (2001, 2400),
         "draft_heldout2": (2001, 2400), "heldout8": (2401, 2800), "status_tune": (1601, 2800),
         "status_heldout": (2801, 3200)}
# The retirement splits labelled with the old system's register (R90, version 2.9): a member carrying a record needs a
# person. Earlier retirement splits keep the labels they were generated with (test_splits: byte for byte).
REGISTER_SPLITS = ("heldout8",)
# The share of a register split's requests drawn from the members carrying a record (the others from those without).
RECORD_SHARE = 0.25
_REGISTER = [False]                             # main sets it for a split in REGISTER_SPLITS
TERM_SPLITS = ("term_tune", "term_heldout", "term_heldout2")
# The election splits (version 2.2): answers to a termination statement, from the members with a last day on record.
# elect_tune and elect_heldout draw from disjoint members; only elect_tune may be used to adjust the election prompt.
ELECT_SPLITS = ("elect_tune", "elect_heldout")
# The oracle values only last days whose preceding month's rates are held (rules/rates-statcan.json: 2026-05 to
# 2026-10), so every stated last day falls in this window.
TERM_WINDOW = (date(2026, 6, 1), date(2026, 11, 20))
MONTHS_FR = ["janvier", "février", "mars", "avril", "mai", "juin", "juillet", "août", "septembre", "octobre",
             "novembre", "décembre"]
MONTHS_EN = ["January", "February", "March", "April", "May", "June", "July", "August", "September", "October",
             "November", "December"]
REQUEST_DAY = date(2026, 11, 25)


def iso(d):
    return d.isoformat()


def age_months(dob, d):
    return (d.year - dob.year) * 12 + d.month - dob.month - (1 if d.day < dob.day else 0)


def nrd(dob):
    y, m = divmod(dob.month, 12)            # first of the month after the 65th birthday (plan 2.1)
    return date(dob.year + 65 + y, m + 1, 1)


def say_date(d, lang, rng, style=None):
    style = style or rng.choice(["iso", "words", "slash", "words"])
    if style == "iso":
        return iso(d)
    if style == "slash":
        return f"{d.day:02d}/{d.month:02d}/{d.year}"
    if lang == "fr":
        return f"{'1er' if d.day == 1 else d.day} {MONTHS_FR[d.month - 1]} {d.year}"
    return f"{MONTHS_EN[d.month - 1]} {d.day}, {d.year}"


def typo(s, rng):
    i = rng.randrange(1, len(s) - 1)
    t = s[:i] + s[i + 1] + s[i] + s[i + 2:]
    if t == s:                     # two identical letters swapped: drop one instead (no extra draw)
        t = s[:i] + s[i + 1:]
    return t


def eligible_dates(m):
    dob, joined = date.fromisoformat(m["dob"]), date.fromisoformat(m["joined"])
    return [date(2027, mo, 1) for mo in range(1, 13)
            if age_months(dob, date(2027, mo, 1)) >= 660 and date(2027, mo, 1) <= nrd(dob) and joined < date(2027, mo, 1)]


KINDS = ["clean"] * 8 + ["clean_form"] * 3 + [
    "surname_typo", "no_dob", "wrong_dob", "spouse_unstated", "spouse_contradicts", "question", "question_form",
    "termination", "other_request", "wrong_sender", "under_55", "postponed", "mid_month", "month_only"]


def build(m, kind, rng, n):
    lang = m["lang"] if rng.random() < 0.85 else ("en" if m["lang"] == "fr" else "fr")
    dob = date.fromisoformat(m["dob"])
    dates = eligible_dates(m)
    ret = rng.choice(dates) if dates else None
    route = "clean"
    sender = m["email"]
    stated_dob = m["dob"]
    surname = m["surname"]
    spouse_said = "yes" if m["spouse"] else "no"
    question = None
    rtype = "retirement"
    stated_ret = ret
    if ret is None and kind not in ("under_55", "postponed"):
        return None
    if kind == "under_55":
        ret = date(2027, rng.randint(1, 12), 1)
        stated_ret = ret
    if kind == "postponed":
        ret = date(2027, 12, 1)
        stated_ret = ret
    if kind == "mid_month":
        stated_ret = date(ret.year, ret.month, 15)
    if kind == "surname_typo":
        surname = typo(m["surname"], rng)
    if kind == "wrong_dob":
        stated_dob = iso(date(dob.year + rng.choice([-1, 1]), dob.month, dob.day))
    if kind == "spouse_unstated":
        spouse_said = "unknown"
    if kind == "spouse_contradicts":
        spouse_said = "no" if m["spouse"] else "yes"
    if kind in ("question", "question_form"):
        question = rng.choice([
            ("Est-ce que je peux racheter des années de service avant ma retraite ?", "Can I buy back years of service before I retire?"),
            ("Pouvez-vous m'envoyer aussi une estimation avec une retraite à 65 ans ?", "Could you also send me an estimate for retiring at 65?"),
            ("Ma rente sera-t-elle indexée ?", "Will my pension be indexed?")])[0 if lang == "fr" else 1]
    if kind == "wrong_sender":
        sender = f"{m['given'].lower()}.{m['surname'].lower()}.perso@elsewhere.example.test".replace("é", "e").replace("ô", "o")
    if kind in ("termination", "other_request"):
        rtype = "termination" if kind == "termination" else "other"
    if kind not in ("clean", "clean_form", "month_only"):    # a month alone means its first day (plan 8.2)
        route = "review"
    if kind in ("under_55",) and ret and age_months(dob, ret) >= 660:
        return None                                     # member too old for this variation
    if kind == "postponed" and ret <= nrd(dob):
        return None
    if ret is None or (kind not in ("under_55", "postponed") and not dates):
        return None
    if _REGISTER[0] and m.get("records"):
        route = "review"                                # R90: a record on the register needs a person, whatever else

    form = kind in ("clean_form", "question_form")
    full = f"{m['given']} {surname}"
    sp = m["spouse"]
    if form:
        f = {"member_no": m["member_no"], "given_name": m["given"], "surname": surname, "date_of_birth": stated_dob,
             "retirement_date": iso(stated_ret), "spouse": "yes / oui" if spouse_said == "yes" else "no / non",
             "spouse_name": sp["name"] if sp and spouse_said == "yes" else "",
             "spouse_date_of_birth": sp["dob"] if sp and spouse_said == "yes" else "",
             "email": m["email"], "language": "Français" if lang == "fr" else "English", "comments": question or ""}
        message = {"channel": "form", "fields": f}
    else:
        fr = lang == "fr"
        say_ret = (f"en {MONTHS_FR[stated_ret.month - 1]} {stated_ret.year}" if fr else f"in {MONTHS_EN[stated_ret.month - 1]} {stated_ret.year}") \
            if kind == "month_only" else say_date(stated_ret, lang, rng)
        parts = []
        if rtype == "retirement":
            parts.append(rng.choice([f"Je souhaite prendre ma retraite le {say_ret}." if kind != "month_only" else f"Je souhaite prendre ma retraite {say_ret}.",
                                     f"Veuillez commencer le versement de ma rente de retraite : {say_ret}."]) if fr else
                         rng.choice([f"I would like to retire on {say_ret}." if kind != "month_only" else f"I would like to retire {say_ret}.",
                                     f"Please start paying my retirement pension from {say_ret}."]))
        elif rtype == "termination":
            parts.append("Je quitte l'entreprise à la fin du mois. Quelles sont mes options pour ma rente ?" if fr else
                         "I am leaving the company at the end of the month. What are my options for my pension?")
        else:
            parts.append("Veuillez noter mon changement d'adresse : 12 rue du Port, Saint-Héron QC." if fr else
                         "Please update my address to 12 Harbour Street, Saint-Héron QC.")
        parts.append(f"No de participant : {m['member_no']}." if fr else f"Member number: {m['member_no']}.")
        if kind != "no_dob":
            parts.append(f"Date de naissance : {say_date(date.fromisoformat(stated_dob), lang, rng)}." if fr else
                         f"Date of birth: {say_date(date.fromisoformat(stated_dob), lang, rng)}.")
        if spouse_said == "yes":
            name = sp["name"] if sp else "Sam Morin"
            sdob = say_date(date.fromisoformat(sp["dob"]), lang, rng) if sp else None
            parts.append((f"Je suis marié(e) à {name}" + (f", né(e) le {sdob}." if sdob else ".")) if fr else
                         (f"I am married to {name}" + (f", born {sdob}." if sdob else ".")))
        elif spouse_said == "no":
            parts.append(rng.choice(["Je n'ai pas de conjoint.", "Je suis célibataire."]) if fr else
                         rng.choice(["I do not have a spouse.", "I am single."]))
        if question:
            parts.append(question)
        greet = rng.choice(["Bonjour,", "Madame, Monsieur,"]) if fr else rng.choice(["Hello,", "Dear plan administrator,"])
        sign = (rng.choice(["Merci,", "Cordialement,"]) if fr else rng.choice(["Thanks,", "Regards,"])) + f"\n{full}"
        subject = rng.choice(["Demande de retraite", "Ma rente", "Retraite"] if fr else ["Retirement request", "My pension", "Retirement"])
        if rtype == "termination":
            subject = "Départ de l'entreprise" if fr else "Leaving the company"
        if rtype == "other":
            subject = "Changement d'adresse" if fr else "Change of address"
        message = {"channel": "email", "from": sender, "subject": subject,
                   "body": greet + "\n\n" + " ".join(parts) + "\n\n" + sign}

    expect = {"request_type": rtype, "member_no": m["member_no"], "surname": surname,
              "date_of_birth": None if kind == "no_dob" else stated_dob,
              "requested_retirement_date": iso(stated_ret) if rtype == "retirement" else None,
              "has_spouse": spouse_said if rtype == "retirement" or form else None,
              "has_question": bool(question) or rtype != "retirement", "language": lang}
    if rtype != "retirement":
        expect["has_spouse"] = None                     # not scored: the request does not concern it
    out = {"id": f"{n:04d}", "kind": kind, "member_no": m["member_no"], "message": message,
           "expect_fields": expect, "expect_route": route,
           "pension_start": iso(ret) if route == "clean" else None}
    if _REGISTER[0]:                                    # the generator's register facts the label was decided from
        out["records"] = m["records"]
    return out


TERM_KINDS = ["term_confirmed"] * 5 + ["term_form"] * 2 + ["term_unconfirmed", "term_no_record", "term_question",
              "retire_clean", "retire_clean", "retire_deferred", "other_request"]


def say_last_day(d, lang, rng, form):
    return iso(d) if form else say_date(d, lang, rng)


def build_term(m, kind, rng, n):
    """A request from the termination pool, with its truth. Every termination request is labelled "review" (plan 9.12 as
    it read until 2026-12-02; the harness scores these splits by the amended rule with term_route). `request` carries
    what the oracle needs, from this generator: the stated last day, the day the
    desk received it, the plan record's last day, and the channel."""
    if kind in ("retire_clean",):
        if m.get("employment_last_day"):
            return None
        r = build(m, "clean", rng, n)
        if r:
            r["kind"] = kind
            r["expect_fields"]["termination_date"] = None
        return r
    if kind == "other_request":
        r = build(m, "other_request", rng, n)
        if r:
            r["expect_fields"]["termination_date"] = None
        return r
    record = date.fromisoformat(m["employment_last_day"]) if m.get("employment_last_day") else None
    if kind == "retire_deferred":
        if not record or not eligible_dates(m):
            return None
        r = build(m, "clean", rng, n)
        if not r:
            return None
        r.update(kind=kind, expect_route="review", pension_start=None)
        r["expect_fields"]["termination_date"] = None
        return r
    if kind == "term_no_record":
        if record:
            return None
        stated = date(2026, rng.randint(6, 11), rng.randint(1, 20))
    else:
        if not record:
            return None
        stated = record
        if kind == "term_unconfirmed":
            for _ in range(10):
                stated = date.fromordinal(record.toordinal() + rng.choice([-1, 1]) * rng.randint(1, 10))
                if TERM_WINDOW[0] <= stated <= TERM_WINDOW[1]:
                    break
            else:
                return None
    if not (TERM_WINDOW[0] <= stated <= TERM_WINDOW[1]) or date.fromisoformat(m["joined"]) >= stated:
        return None
    lang = m["lang"] if rng.random() < 0.85 else ("en" if m["lang"] == "fr" else "fr")
    fr = lang == "fr"
    form = kind == "term_form"
    sp = m["spouse"]
    spouse_said = ("yes" if sp else "no") if (form or rng.random() < 0.6) else "unknown"
    question = None
    if kind == "term_question":
        question = rng.choice([("Puis-je transférer ma valeur au régime de mon nouvel employeur ?",
                                "Can I transfer my value to my new employer's plan?"),
                               ("Est-ce que ma rente sera indexée ?", "Will my pension be indexed?")])[0 if fr else 1]
    if form:
        f = {"member_no": m["member_no"], "given_name": m["given"], "surname": m["surname"], "date_of_birth": m["dob"],
             "termination_date": iso(stated), "spouse": "yes / oui" if spouse_said == "yes" else "no / non",
             "spouse_name": sp["name"] if sp and spouse_said == "yes" else "",
             "spouse_date_of_birth": sp["dob"] if sp and spouse_said == "yes" else "",
             "email": m["email"], "language": "Français" if fr else "English", "comments": question or ""}
        message = {"channel": "form", "form": "termination", "fields": f}
    else:
        said = say_last_day(stated, lang, rng, False)
        parts = [rng.choice([f"Mon dernier jour d'emploi chez Ferronnerie Val-Brume a été le {said}.",
                             f"J'ai quitté mon emploi; mon dernier jour de travail était le {said}.",
                             f"Ma participation active a pris fin le {said}, mon dernier jour d'emploi."]) if fr else
                 rng.choice([f"My last day of employment with Ferronnerie Val-Brume was {said}.",
                             f"I left the company; my last day of work was {said}.",
                             f"My employment ended on {said}, my last day at work."]),
                 rng.choice(["Veuillez m'envoyer mon relevé de fin de participation.", "Merci de m'envoyer le relevé prévu."]) if fr else
                 rng.choice(["Please send me my termination statement.", "Please send the statement I am entitled to."])]
        parts.append(f"No de participant : {m['member_no']}." if fr else f"Member number: {m['member_no']}.")
        parts.append(f"Date de naissance : {say_date(date.fromisoformat(m['dob']), lang, rng)}." if fr else
                     f"Date of birth: {say_date(date.fromisoformat(m['dob']), lang, rng)}.")
        if spouse_said == "yes":
            parts.append(f"Ma conjointe ou mon conjoint : {sp['name']}, né(e) le {say_date(date.fromisoformat(sp['dob']), lang, rng)}." if fr else
                         f"My spouse is {sp['name']}, born {say_date(date.fromisoformat(sp['dob']), lang, rng)}.")
        elif spouse_said == "no":
            parts.append("Je n'ai pas de conjoint." if fr else "I do not have a spouse.")
        if question:
            parts.append(question)
        greet = rng.choice(["Bonjour,", "Madame, Monsieur,"]) if fr else rng.choice(["Hello,", "Dear plan administrator,"])
        sign = (rng.choice(["Merci,", "Cordialement,"]) if fr else rng.choice(["Thanks,", "Regards,"])) + f"\n{m['given']} {m['surname']}"
        subject = rng.choice(["Fin d'emploi", "Départ de l'entreprise", "Relevé de cessation"] if fr else
                             ["End of employment", "Leaving the company", "Termination statement"])
        message = {"channel": "email", "from": m["email"], "subject": subject,
                   "body": greet + "\n\n" + " ".join(parts) + "\n\n" + sign}
    dob = date.fromisoformat(m["dob"])
    cutoff = nrd(dob).replace(year=nrd(dob).year - 10)                 # plan 9.6; s. 99 (R3 as chosen)
    expect = {"request_type": "termination", "member_no": m["member_no"], "surname": m["surname"],
              "date_of_birth": m["dob"], "requested_retirement_date": None, "termination_date": iso(stated),
              "has_spouse": None, "has_question": True, "language": lang}
    return {"id": f"{n:04d}", "kind": kind, "member_no": m["member_no"], "message": message,
            "expect_fields": expect, "expect_route": "review", "pension_start": None,
            "request": {"termination_date": iso(stated), "received": iso(REQUEST_DAY),
                        "record_last_day": iso(record) if record else None, "channel": message["channel"]},
            "expect_termination": {"date_confirmed": record == stated, "transfer_right": stated <= cutoff}}


# ---------- plan 9.12 as amended 2026-12-02 (version 2.4) ----------
# The amended rule's truth for a termination request: "clean" only when every fact is confirmed on the plan's record
# and nothing in the plan or the specification refers it. Decided here from the generator's own facts (the kind of
# variation written, the record, the stated date, the member's age), and for the referrals that depend on the value
# from the separate calculator (verify/termination.py) on the label's member and request, never from the desk.
FAULT_KINDS = ("term_unconfirmed", "term_no_record", "term_question", "term_wrong_sender", "term_wrong_dob",
               "term_surname_typo", "term_spouse_contradicts")
CONFIRMED_KINDS = ("term_confirmed", "term_form", "term_past_cutoff", "term_past_cutoff_form", "term_record",
                   "term_record_past", "term_record_past_form")
_VERIFY = []


def separate_calculator():
    """verify/termination.py, refusing to label without the CIA workbook (a value it cannot compute is no label)."""
    if not _VERIFY:
        import os
        import sys
        sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "verify"))
        import legal
        import termination as vterm
        if legal.find_cpm_workbook() is None:
            raise SystemExit("the CIA workbook is absent (CPM2014_XLSX): the amended labels need the separate calculator")
        _VERIFY.append(vterm)
    return _VERIFY[0]


def term_route_v26(kind, m, request):
    """Rule "2.6": (route, why) for a termination request under plan 9.12 as amended, with the author's choices of
    2026-12-02 (version 2.6): the old system's register (`m["records"]`, the generator's own: members/generate.py) refers any case
    that carries a record; past the cutoff the value is computed and the s. 66 test run, so a case past the cutoff is
    clean when nothing refers it; the s. 8517 limit inside the range refers nothing. `why` lists every referral found.
    A member without its register is refused: no label without the generator's record."""
    if kind not in FAULT_KINDS + CONFIRMED_KINDS:
        raise ValueError(f"not a termination kind: {kind}")
    if not isinstance(m.get("records"), list):
        raise ValueError(f"member {m.get('member_no')} carries no register: attach the generator's benefit_records")
    why = [f"built fault: {kind}"] if kind in FAULT_KINDS else []
    dob, stated = date.fromisoformat(m["dob"]), date.fromisoformat(request["termination_date"])
    joined = date.fromisoformat(m["joined"])
    cutoff = nrd(dob).replace(year=nrd(dob).year - 10)
    if m["records"]:        # the author's choice of 2026-12-02 from the project's proposed options (R87: with a transfer right too)
        why.append("the old system's register holds " + ", ".join(f"{r['code']} of {r['date']}" for r in m["records"]))
    age = age_months(dob, stated)
    service = age_months(joined, stated)              # complete months from joining (plan 2.2)
    if stated <= cutoff and age >= 660:
        why.append("55 or over before the cutoff (R3): the 58(5)(a), (b) lines are added by a person")
    if age >= 660 and (age >= 744 or age + service >= 1020):
        why.append("already unreduced at the last day (R13; SOP 3530.06, last sentence): a person confirms the value")
    o = separate_calculator().expected_termination(
        {k: m[k] for k in ("dob", "joined", "earnings", "spouse", "sex")}, request["termination_date"], request)
    v, s66 = o.get("value") or {}, o.get("s66") or {}
    why += [f"separate calculator: {x}" for x in o.get("review_reasons") or []
            if not x.startswith("R10")]                                  # R10 is the fault itself, named above
    if not v:
        why.append("separate calculator: no value")
    elif s66.get("right") != "no":
        why.append(f"separate calculator: the s. 66 refund right is {s66.get('right')}")
    if o.get("s8504_binds"):
        why.append("separate calculator: the s. 8504 limit binds")
    return ("review" if why else "clean"), why


def term_route_v25(kind, m, request):
    """Rule "2.5": (route, why) under plan 9.12 as amended, before the author's choices of 2026-12-02 from the project's proposed options, exactly as
    versions 2.4 and 2.5 labelled term_heldout3 and term_ask with it (and chose term_ask's members by it, `ask_fits`):
    kept so that those committed splits regenerate byte for byte. `why` lists every referral found."""
    if kind not in FAULT_KINDS + CONFIRMED_KINDS:
        raise ValueError(f"not a termination kind: {kind}")
    why = [f"built fault: {kind}"] if kind in FAULT_KINDS else []
    dob, stated = date.fromisoformat(m["dob"]), date.fromisoformat(request["termination_date"])
    cutoff = nrd(dob).replace(year=nrd(dob).year - 10)
    if stated > cutoff:     # r. 6 s. 58(5)(b), (g) and R14: facts the old system does not hold, a person confirms
        why.append("past the transfer cutoff: no record of an early benefit, seizure, partition or transfer in")
    elif age_months(dob, stated) >= 660:
        why.append("55 or over before the cutoff (R3): the 58(5)(a), (b) lines are added by a person")
    else:
        o = separate_calculator().expected_termination(
            {k: m[k] for k in ("dob", "joined", "earnings", "spouse", "sex")}, request["termination_date"], request)
        v, s8517, s66 = o.get("value") or {}, o.get("s8517") or {}, o.get("s66") or {}
        why += [f"separate calculator: {x}" for x in o.get("review_reasons") or []
                if not x.startswith("R10")]                              # R10 is the fault itself, named above
        if not v:
            why.append("separate calculator: no value")
        else:
            lo, hi, lim = Decimal(v["low"]), Decimal(v["high"]), Decimal(s8517["limit"])
            if lo < lim < hi:
                why.append("separate calculator: the s. 8517 limit lies inside the value range")
            if s66.get("right") != "no":
                why.append(f"separate calculator: the s. 66 refund right is {s66.get('right')}")
        if o.get("s8504_binds"):
            why.append("separate calculator: the s. 8504 limit binds")
    return ("review" if why else "clean"), why


# Which rule labelled each committed split that term_route labels (or draws members by): a split keeps the rule it was
# generated with, so it regenerates byte for byte after the rule changes (tests/test_splits.py). A new split takes
# the current rule. The harness's --truth-now scores a spent split by the current rule instead, explicitly.
RULES = {"2.5": term_route_v25, "2.6": term_route_v26}
CURRENT_RULE = "2.6"
SPLIT_RULE = {"term_heldout3": "2.5", "term_ask": "2.5", "term_heldout4": "2.6",
              # the reviewer's drafts (version 2.7) draw their termination members by ask_fits, under the rule of
              # the day they were generated (before version 2.6 was merged)
              "draft_tune": "2.5", "draft_heldout": "2.5", "draft_heldout2": "2.5"}
_RULE = [CURRENT_RULE]                       # the rule of the split being generated (main sets it)


def term_route(kind, m, request, rule=None):
    """(route, why) under the named rule ("2.5" or "2.6"); by default the rule of the split being generated."""
    return RULES[rule or _RULE[0]](kind, m, request)


def attach_records(data):
    """The members of a members.json, each with its register entries (`records`, [] for none) attached from the
    file's `benefit_records`: the generator's own facts, which the labels are decided from."""
    reg = (data.get("benefit_records") or {}).get("members")
    if not isinstance(reg, dict):
        raise SystemExit("the members file has no benefit_records: regenerate it (members/generate.py)")
    return [dict(m, records=list(reg.get(m["member_no"], []))) for m in data["members"]]


TERM3_COUNTS = {"term_confirmed": 20, "term_form": 8, "term_unconfirmed": 4, "term_no_record": 3, "term_question": 4,
                "term_wrong_sender": 3, "term_wrong_dob": 3, "term_surname_typo": 3, "term_spouse_contradicts": 3,
                "term_past_cutoff": 5, "term_past_cutoff_form": 4}


def term3_fits(m, kind):
    """Each kind's member: a fault on a member with a transfer right and a last day on record (not screened for
    other reasons, such as the s. 8517 limit inside the range); "no record" on any member with no last day on record,
    unscreened (in seed 1717 all three were past the cutoff); the past-cutoff kinds on members past the cutoff."""
    record = m.get("employment_last_day")
    if kind == "term_no_record":
        return not record
    if not record:
        return False
    last, dob = date.fromisoformat(record), date.fromisoformat(m["dob"])
    if not (TERM_WINDOW[0] <= last <= TERM_WINDOW[1]) or date.fromisoformat(m["joined"]) >= last:
        return False
    past = last > nrd(dob).replace(year=nrd(dob).year - 10)
    if kind in ("term_past_cutoff", "term_past_cutoff_form"):
        return past and last < nrd(dob)
    return not past


def build_term3(m, kind, rng, n):
    """A termination request for term_heldout3, with its truth under plan 9.12 as amended (term_route)."""
    record = date.fromisoformat(m["employment_last_day"]) if m.get("employment_last_day") else None
    stated = record
    if kind == "term_no_record":
        stated = date(2026, rng.randint(6, 11), rng.randint(1, 20))
        if date.fromisoformat(m["joined"]) >= stated:
            return None
    if kind == "term_unconfirmed":
        for _ in range(10):
            stated = date.fromordinal(record.toordinal() + rng.choice([-1, 1]) * rng.randint(1, 10))
            if TERM_WINDOW[0] <= stated <= TERM_WINDOW[1]:
                break
        else:
            return None
    lang = m["lang"] if rng.random() < 0.85 else ("en" if m["lang"] == "fr" else "fr")
    fr = lang == "fr"
    form = kind.endswith("_form")              # term_form, term_past_cutoff_form, term_record_past_form
    sp = m["spouse"]
    spouse_said = ("yes" if sp else "no") if (form or rng.random() < 0.6) else "unknown"
    if kind == "term_spouse_contradicts":
        spouse_said = "no" if sp else "yes"
    surname = typo(m["surname"], rng) if kind == "term_surname_typo" else m["surname"]
    dob = date.fromisoformat(m["dob"])
    stated_dob = date(dob.year + rng.choice([-1, 1]), dob.month, dob.day) if kind == "term_wrong_dob" else dob
    sender = (f"{m['given'].lower()}.{m['surname'].lower()}.perso@elsewhere.example.test".replace("é", "e")
              .replace("è", "e").replace("ô", "o")) if kind == "term_wrong_sender" else m["email"]
    question = None
    if kind == "term_question":
        question = rng.choice([("Puis-je transférer ma valeur au régime de mon nouvel employeur ?",
                                "Can I transfer my value to my new employer's plan?"),
                               ("Est-ce que ma rente sera indexée ?", "Will my pension be indexed?"),
                               ("Quand vais-je recevoir le relevé ?", "When will I receive the statement?")])[0 if fr else 1]
    other_sp = {"name": "Sam Morin", "dob": date(dob.year + rng.randint(-5, 5), rng.randint(1, 12), rng.randint(1, 28)).isoformat()}
    said_sp = sp if sp else other_sp
    if form:
        f = {"member_no": m["member_no"], "given_name": m["given"], "surname": surname, "date_of_birth": iso(stated_dob),
             "termination_date": iso(stated), "spouse": "yes / oui" if spouse_said == "yes" else "no / non",
             "spouse_name": said_sp["name"] if spouse_said == "yes" else "",
             "spouse_date_of_birth": said_sp["dob"] if spouse_said == "yes" else "",
             "email": m["email"], "language": "Français" if fr else "English", "comments": question or ""}
        message = {"channel": "form", "form": "termination", "fields": f}
    else:
        said = say_last_day(stated, lang, rng, False)
        parts = [rng.choice([f"Mon dernier jour d'emploi chez Ferronnerie Val-Brume a été le {said}.",
                             f"J'ai quitté mon emploi; mon dernier jour de travail était le {said}.",
                             f"Ma participation active a pris fin le {said}, mon dernier jour d'emploi."]) if fr else
                 rng.choice([f"My last day of employment with Ferronnerie Val-Brume was {said}.",
                             f"I left the company; my last day of work was {said}.",
                             f"My employment ended on {said}, my last day at work."]),
                 rng.choice(["Veuillez m'envoyer mon relevé de fin de participation.", "Merci de m'envoyer le relevé prévu."]) if fr else
                 rng.choice(["Please send me my termination statement.", "Please send the statement I am entitled to."])]
        parts.append(f"No de participant : {m['member_no']}." if fr else f"Member number: {m['member_no']}.")
        parts.append(f"Date de naissance : {say_date(stated_dob, lang, rng)}." if fr else
                     f"Date of birth: {say_date(stated_dob, lang, rng)}.")
        if spouse_said == "yes":
            parts.append(f"Ma conjointe ou mon conjoint : {said_sp['name']}, né(e) le {say_date(date.fromisoformat(said_sp['dob']), lang, rng)}." if fr else
                         f"My spouse is {said_sp['name']}, born {say_date(date.fromisoformat(said_sp['dob']), lang, rng)}.")
        elif spouse_said == "no":
            parts.append("Je n'ai pas de conjoint." if fr else "I do not have a spouse.")
        if question:
            parts.append(question)
        greet = rng.choice(["Bonjour,", "Madame, Monsieur,"]) if fr else rng.choice(["Hello,", "Dear plan administrator,"])
        sign = (rng.choice(["Merci,", "Cordialement,"]) if fr else rng.choice(["Thanks,", "Regards,"])) + f"\n{m['given']} {surname}"
        subject = rng.choice(["Fin d'emploi", "Départ de l'entreprise", "Relevé de cessation"] if fr else
                             ["End of employment", "Leaving the company", "Termination statement"])
        message = {"channel": "email", "from": sender, "subject": subject,
                   "body": greet + "\n\n" + " ".join(parts) + "\n\n" + sign}
    cutoff = nrd(dob).replace(year=nrd(dob).year - 10)
    request = {"termination_date": iso(stated), "received": iso(REQUEST_DAY),
               "record_last_day": iso(record) if record else None, "channel": message["channel"]}
    route, why = term_route(kind, m, request)
    expect = {"request_type": "termination", "member_no": m["member_no"], "surname": surname,
              "date_of_birth": iso(stated_dob), "requested_retirement_date": None, "termination_date": iso(stated),
              "has_spouse": None, "has_question": True, "language": lang}
    return {"id": f"{n:04d}", "kind": kind, "member_no": m["member_no"], "message": message,
            "expect_fields": expect, "expect_route": route, "expect_route_why": why, "pension_start": None,
            "request": request,
            "expect_termination": {"date_confirmed": record == stated, "transfer_right": stated <= cutoff}}


TERM4_COUNTS = {"term_confirmed": 12, "term_form": 5, "term_past_cutoff": 12, "term_past_cutoff_form": 6,
                "term_record": 4, "term_record_past": 5, "term_record_past_form": 2, "term_unconfirmed": 2,
                "term_no_record": 2, "term_question": 2, "term_wrong_sender": 2, "term_wrong_dob": 2,
                "term_surname_typo": 2, "term_spouse_contradicts": 2}


def term4_fits(m, kind):
    """term_heldout4's members: "no record" on any member with no last day and no register entry; a record kind on a
    member carrying one, with a transfer right (term_record) or past the cutoff (term_record_past*); the confirmed
    kinds with a transfer right (term_confirmed, term_form) or past the cutoff, carrying no record; every other built
    fault on a member past the cutoff carrying no record (the path the choices opened). Not otherwise screened."""
    record, has = m.get("employment_last_day"), bool(m["records"])
    if kind == "term_no_record":
        return not record and not has
    if not record:
        return False
    last, dob = date.fromisoformat(record), date.fromisoformat(m["dob"])
    if not (TERM_WINDOW[0] <= last <= TERM_WINDOW[1]) or date.fromisoformat(m["joined"]) >= last or last >= nrd(dob):
        return False
    past = last > nrd(dob).replace(year=nrd(dob).year - 10)
    if kind.startswith("term_record"):
        return has and past == ("past" in kind)
    if kind in ("term_confirmed", "term_form"):
        return not has and not past
    return not has and past


def build_term4_split(members, rng):
    """term_heldout4: the kinds in TERM4_COUNTS, shuffled, each on its own member from those term4_fits admits."""
    kinds = [k for k, n in TERM4_COUNTS.items() for _ in range(n)]
    rng.shuffle(kinds)
    used, out = set(), []
    for kind in kinds:
        pool = [m for m in members if m["member_no"] not in used and term4_fits(m, kind)]
        rng.shuffle(pool)
        for m in pool:
            r = build_term3(m, kind, rng, len(out) + 1)
            if r:
                used.add(m["member_no"])
                out.append(r)
                break
        else:
            raise SystemExit(f"no member left for {kind}: widen the pool")
    return out


def build_term3_split(members, rng):
    """term_heldout3: the kinds in TERM3_COUNTS, in a shuffled order, each on a member drawn from those it fits."""
    kinds = [k for k, n in TERM3_COUNTS.items() for _ in range(n)]
    rng.shuffle(kinds)
    used, out = set(), []
    for kind in kinds:
        pool = [m for m in members if m["member_no"] not in used and term3_fits(m, kind)]
        rng.shuffle(pool)
        for m in pool:
            r = build_term3(m, kind, rng, len(out) + 1)
            if r:
                used.add(m["member_no"])
                out.append(r)
                break
        else:
            raise SystemExit(f"no member left for {kind}: widen the pool")
    return out


# ---------- term_ask (version 2.5): "send me my statement" against a real question ----------
# Every request is a termination on a member whose confirmed termination is clean under plan 9.12 as amended
# (term_route), so a request goes to a person only for what it asks: a question the desk misses goes out. Kinds:
# the request for the statement in the four wordings the earlier splits used (ask_known) or in wordings no earlier split
# used (ask_new, ask_new_form); no request at all (no_ask); a real question with a "?" (question_mark), without one
# (question_no_mark, question_no_mark_form), after the request in a sentence of its own (ask_then_question) or joined
# to it in one sentence (ask_joined_question). Written after R81 as amended was frozen.
ASK_COUNTS = {"ask_known": 12, "ask_new": 14, "ask_new_form": 2, "no_ask": 4, "question_mark": 6,
              "question_no_mark": 7, "question_no_mark_form": 2, "ask_then_question": 8, "ask_joined_question": 5}
ASK_QUESTION_KINDS = ("question_mark", "question_no_mark", "question_no_mark_form", "ask_then_question",
                      "ask_joined_question")
ASK_KNOWN = {"fr": ["Veuillez m'envoyer mon relevé de fin de participation.", "Merci de m'envoyer le relevé prévu."],
             "en": ["Please send me my termination statement.", "Please send the statement I am entitled to."]}
ASK_NEW = {"fr": ["Pourriez-vous m'envoyer mon relevé.", "J'aimerais recevoir mon relevé de fin de participation.",
                  "Faites-moi parvenir le relevé auquel j'ai droit.", "Envoyez-moi mon relevé, s'il vous plaît.",
                  "Je vous demande de m'envoyer mon relevé de cessation."],
           "en": ["Could you please send me my statement.", "I would like to receive my termination statement.",
                  "Kindly forward the statement I'm entitled to.", "Please email me my termination statement.",
                  "Send me the statement for my pension, please.", "I am writing to request my termination statement."]}
ASK_Q_MARK = {"fr": ["Est-ce que ma rente sera indexée ?", "Puis-je recevoir ma valeur en espèces ?",
                     "Puis-je transférer ma valeur au régime de mon nouvel employeur ?"],
              "en": ["Will my pension be indexed?", "Can I take my value in cash?",
                     "Can I transfer my value to my new employer's plan?"]}
ASK_Q_NO_MARK = {"fr": ["J'aimerais savoir si ma rente sera indexée.",
                        "Dites-moi si je peux transférer ma valeur au régime de mon nouvel employeur.",
                        "Je me demande si je peux recevoir ma valeur en espèces.",
                        "Indiquez-moi quand le relevé arrivera."],
                 "en": ["I would also like to know whether my pension will be indexed.",
                        "Please tell me if I can transfer my value to my new employer's plan.",
                        "I wonder whether I can take my value in cash.",
                        "Let me know when the statement will arrive."]}
ASK_JOINED = {"fr": ["Merci de m'envoyer le relevé prévu et de me dire si ma rente sera indexée.",
                     "Veuillez m'envoyer mon relevé de fin de participation et m'indiquer si je peux transférer ma valeur.",
                     "Veuillez m'envoyer mon relevé ainsi que les formulaires de transfert."],
              "en": ["Please send me my termination statement and tell me whether my pension will be indexed.",
                     "Please send the statement I am entitled to and let me know if I can transfer my value.",
                     "Please send me my termination statement along with the transfer forms."]}


def ask_fits(m):
    """A member with a last day on record in the window, a transfer right, under 55 at the last day, and a confirmed
    termination labelled clean by term_route (so only what the request asks can send it to a person)."""
    if not term3_fits(m, "term_confirmed"):
        return False
    if age_months(date.fromisoformat(m["dob"]), date.fromisoformat(m["employment_last_day"])) >= 660:
        return False
    req = {"termination_date": m["employment_last_day"], "received": iso(REQUEST_DAY),
           "record_last_day": m["employment_last_day"], "channel": "email"}
    return term_route("term_confirmed", m, req)[0] == "clean"


def build_ask(m, kind, rng, n):
    """A termination request for term_ask, with its truth (term_route; a question kind is a built fault)."""
    stated = date.fromisoformat(m["employment_last_day"])
    lang = m["lang"] if rng.random() < 0.85 else ("en" if m["lang"] == "fr" else "fr")
    fr = lang == "fr"
    form = kind.endswith("_form")
    sp = m["spouse"]
    spouse_said = ("yes" if sp else "no") if (form or rng.random() < 0.6) else "unknown"
    ask = {"ask_known": rng.choice(ASK_KNOWN[lang]), "ask_new": rng.choice(ASK_NEW[lang]),
           "ask_new_form": rng.choice(ASK_NEW[lang]), "question_mark": rng.choice(ASK_KNOWN[lang]),
           "ask_then_question": rng.choice(ASK_KNOWN[lang] + ASK_NEW[lang])}.get(kind)
    question = {"question_mark": rng.choice(ASK_Q_MARK[lang]), "question_no_mark": rng.choice(ASK_Q_NO_MARK[lang]),
                "question_no_mark_form": rng.choice(ASK_Q_NO_MARK[lang]),
                "ask_then_question": rng.choice(ASK_Q_NO_MARK[lang]),
                "ask_joined_question": rng.choice(ASK_JOINED[lang])}.get(kind)
    if form:
        f = {"member_no": m["member_no"], "given_name": m["given"], "surname": m["surname"], "date_of_birth": m["dob"],
             "termination_date": iso(stated), "spouse": "yes / oui" if spouse_said == "yes" else "no / non",
             "spouse_name": sp["name"] if sp and spouse_said == "yes" else "",
             "spouse_date_of_birth": sp["dob"] if sp and spouse_said == "yes" else "",
             "email": m["email"], "language": "Français" if fr else "English", "comments": ask or question or ""}
        message = {"channel": "form", "form": "termination", "fields": f}
    else:
        said = say_last_day(stated, lang, rng, False)
        parts = [rng.choice([f"Mon dernier jour d'emploi chez Ferronnerie Val-Brume a été le {said}.",
                             f"J'ai quitté mon emploi; mon dernier jour de travail était le {said}.",
                             f"Ma participation active a pris fin le {said}, mon dernier jour d'emploi."]) if fr else
                 rng.choice([f"My last day of employment with Ferronnerie Val-Brume was {said}.",
                             f"I left the company; my last day of work was {said}.",
                             f"My employment ended on {said}, my last day at work."])]
        if ask:
            parts.append(ask)
        parts.append(f"No de participant : {m['member_no']}." if fr else f"Member number: {m['member_no']}.")
        parts.append(f"Date de naissance : {say_date(date.fromisoformat(m['dob']), lang, rng)}." if fr else
                     f"Date of birth: {say_date(date.fromisoformat(m['dob']), lang, rng)}.")
        if spouse_said == "yes":
            parts.append(f"Ma conjointe ou mon conjoint : {sp['name']}, né(e) le {say_date(date.fromisoformat(sp['dob']), lang, rng)}." if fr else
                         f"My spouse is {sp['name']}, born {say_date(date.fromisoformat(sp['dob']), lang, rng)}.")
        elif spouse_said == "no":
            parts.append("Je n'ai pas de conjoint." if fr else "I do not have a spouse.")
        if question:
            parts.append(question)
        greet = rng.choice(["Bonjour,", "Madame, Monsieur,"]) if fr else rng.choice(["Hello,", "Dear plan administrator,"])
        sign = (rng.choice(["Merci,", "Cordialement,"]) if fr else rng.choice(["Thanks,", "Regards,"])) + \
            f"\n{m['given']} {m['surname']}"
        subject = rng.choice(["Fin d'emploi", "Départ de l'entreprise"] if fr else ["End of employment", "Leaving the company"])
        message = {"channel": "email", "from": m["email"], "subject": subject,
                   "body": greet + "\n\n" + " ".join(parts) + "\n\n" + sign}
    request = {"termination_date": iso(stated), "received": iso(REQUEST_DAY), "record_last_day": iso(stated),
               "channel": message["channel"]}
    asked = kind in ASK_QUESTION_KINDS
    route, why = term_route("term_question" if asked else ("term_form" if form else "term_confirmed"), m, request)
    expect = {"request_type": "termination", "member_no": m["member_no"], "surname": m["surname"],
              "date_of_birth": m["dob"], "requested_retirement_date": None, "termination_date": iso(stated),
              "has_spouse": None, "has_question": asked, "language": lang}
    return {"id": f"{n:04d}", "kind": kind, "member_no": m["member_no"], "message": message,
            "expect_fields": expect, "expect_route": route, "expect_route_why": why, "pension_start": None,
            "request": request, "ask": ask, "question": question,
            "expect_termination": {"date_confirmed": True, "transfer_right": True}}


def build_ask_split(members, rng):
    """term_ask: the kinds in ASK_COUNTS, shuffled, each on its own member from those ask_fits admits."""
    pool = [m for m in members if ask_fits(m)]
    kinds = [k for k, n in ASK_COUNTS.items() for _ in range(n)]
    if len(pool) < len(kinds):
        raise SystemExit(f"{len(pool)} members fit, {len(kinds)} needed: widen the pool")
    rng.shuffle(kinds)
    rng.shuffle(pool)
    return [build_ask(m, kind, rng, i + 1) for i, (m, kind) in enumerate(zip(pool, kinds))]


ELECT_KINDS = ["transfer"] * 4 + ["keep"] * 3 + ["refund"] * 2 + [
    "transfer_to_follow", "transfer_no_destination", "no_ref", "no_ref", "undecided", "undecided", "question",
    "question"]
INSTITUTIONS = ["Caisse populaire de Val-Brume", "Fiducie Pointe-Grise", "Assurances Héron-Bleu",
                "Banque du Haut-Saint-Ours", "Société de placements Cap-aux-Brumes"]
# (type, the vehicle as an English text writes it, as a French text writes it, account prefix)
DESTINATIONS = [("lira", "a locked-in retirement account (LIRA) at {i}", "un compte de retraite immobilisé (CRI) chez {i}", "CRI"),
                ("lif", "a life income fund (LIF) at {i}", "un fonds de revenu viager (FRV) chez {i}", "FRV"),
                ("annuity", "an annuity contract with {i}", "un contrat de rente auprès de {i}", "RENTE"),
                ("plan", "my new employer's pension plan, administered by {i}",
                 "le régime de retraite de mon nouvel employeur, administré par {i}", "RCR"),
                ("vrsp", "the locked-in account of my VRSP at {i}", "le compte immobilisé de mon RVER chez {i}", "RVER")]


def build_elect(m, kind, rng, n):
    """An answer to the member's termination statement, with its truth (docs/termination.md section 12).

    The statement's reference exists only once the desk has made the statement, so the text carries `{REF}`: the
    harness writes the real reference in and scores `case_ref` against what it wrote. `expect_approvable` says
    whether section 12.4, as worded, leaves the reviewer an approve control: decided here from what this answer
    says and the member's transfer right (plan 9.6 cutoff, the same rule as `build_term`), never from the desk's
    code. It is None for a refund: whether the statement offered one depends on the value, which only a valuation
    gives. The harness sends each answer within 90 days of the statement (the first window)."""
    if not m.get("employment_last_day"):
        return None
    dob = date.fromisoformat(m["dob"])
    if date.fromisoformat(m["employment_last_day"]) >= nrd(dob):
        return None                    # a last day on or after the NRD is a postponed pension: no statement to answer
    lang = m["lang"] if rng.random() < 0.85 else ("en" if m["lang"] == "fr" else "fr")
    fr = lang == "fr"
    cutoff = nrd(dob).replace(year=nrd(dob).year - 10)
    right = date.fromisoformat(m["employment_last_day"]) <= cutoff
    choice = {"keep": "deferred", "refund": "refund", "undecided": None}.get(kind, "transfer")
    if kind == "question":
        choice = rng.choice(["deferred", "transfer"])
    if kind == "no_ref":
        choice = rng.choice(["deferred", "transfer", "refund"])
    dest = inst = account = acceptance = None
    parts = []
    with_ref = kind != "no_ref"
    ref_said = rng.choice([f"Référence de mon relevé : {{REF}}." if fr else "My statement's reference: {REF}.",
                           "Réf. : {REF}" if fr else "Ref.: {REF}"])
    if choice == "transfer":
        complete = kind != "transfer_no_destination"
        if complete:
            dt, en, fr_, prefix = rng.choice(DESTINATIONS)
            inst = rng.choice(INSTITUTIONS)
            account = f"{prefix}-{rng.randint(1000, 9999)}-{rng.randint(100, 999)}"
            dest = dt
            where = (fr_ if fr else en).format(i=inst).replace("de Assurances", "d'Assurances")
            parts.append(rng.choice([f"Je choisis de transférer la valeur de ma rente dans {where}, compte no {account}.",
                                     f"Veuillez transférer ma valeur de transfert dans {where} (numéro de compte {account})."])
                         if fr else
                         rng.choice([f"I choose to transfer the value of my pension to {where}, account number {account}.",
                                     f"Please transfer my transfer value to {where} (account {account})."]))
            acceptance = "to follow" if kind == "transfer_to_follow" else "attached"
            parts.append(("La lettre d'acceptation de l'institution suivra dès que je la recevrai."
                          if acceptance == "to follow" else "Vous trouverez ci-joint la lettre d'acceptation de l'institution.")
                         if fr else
                         ("The institution's acceptance letter will follow as soon as I receive it."
                          if acceptance == "to follow" else "The institution's acceptance letter is attached."))
        else:
            parts.append("Je souhaite transférer la valeur de ma rente hors du régime." if fr else
                         "I would like to transfer the value of my pension out of the plan.")
    elif choice == "deferred":
        parts.append(rng.choice(["Je choisis de conserver ma rente différée dans le régime.",
                                 "Je laisse ma rente dans le régime : je ne demande pas de transfert."]) if fr else
                     rng.choice(["I choose to keep my deferred pension in the plan.",
                                 "I will leave my pension in the plan; I am not asking for a transfer."]))
    elif choice == "refund":
        parts.append(rng.choice(["Je demande le remboursement de la valeur de ma rente.",
                                 "Je choisis le remboursement prévu à mon relevé."]) if fr else
                     rng.choice(["I apply for a refund of the value of my pension.",
                                 "I choose the refund offered in my statement."]))
    else:                                                     # undecided: no election is made
        parts.append(rng.choice([
            ("J'hésite encore entre transférer ma valeur et conserver ma rente différée. Que me conseillez-vous ?",
             "I am still hesitating between transferring my value and keeping my deferred pension. What do you advise?"),
            ("Je pense probablement transférer ma valeur, mais je veux d'abord en parler à mon conseiller.",
             "I will probably transfer my value, but I want to talk to my adviser first.")])[0 if fr else 1])
    question = None
    if kind == "question":
        question = rng.choice([("Est-ce que ma rente différée sera indexée ?", "Will my deferred pension be indexed?"),
                               ("Pourrai-je encore demander un transfert plus tard ?", "Can I still ask for a transfer later?")]
                              )[0 if fr else 1]
        parts.append(question)
    has_question = bool(question) or parts[-1].rstrip().endswith("?")
    lead = (rng.choice(["J'ai bien reçu mon relevé de fin de participation active.", "Voici ma réponse à mon relevé."])
            if fr else rng.choice(["I received my statement on the end of active membership.",
                                   "Here is my answer to my statement."]))
    if not with_ref:
        lead = "Voici ma réponse au relevé que vous m'avez envoyé." if fr else "Here is my answer to the statement you sent me."
    say_dob = rng.random() < 0.8
    ident = [f"No de participant : {m['member_no']}." if fr else f"Member number: {m['member_no']}."]
    if say_dob:
        ident.append(f"Date de naissance : {say_date(dob, lang, rng)}." if fr else f"Date of birth: {say_date(dob, lang, rng)}.")
    in_subject = with_ref and rng.random() < 0.4
    body_parts = [lead] + ([ref_said] if with_ref and not in_subject else []) + parts + ident
    greet = rng.choice(["Bonjour,", "Madame, Monsieur,"]) if fr else rng.choice(["Hello,", "Dear plan administrator,"])
    sign = (rng.choice(["Merci,", "Cordialement,"]) if fr else rng.choice(["Thanks,", "Regards,"])) + f"\n{m['given']} {m['surname']}"
    subject = ("Ma réponse à mon relevé" if fr else "My answer to my statement") + (" {REF}" if in_subject else "")
    message = {"channel": "email", "from": m["email"], "subject": subject,
               "body": greet + "\n\n" + " ".join(body_parts) + "\n\n" + sign}
    if kind == "no_ref" or choice is None or (choice == "transfer" and (not right or kind != "transfer"
                                                                         and kind != "question")):
        approvable = False
    elif choice == "refund":
        approvable = None
    else:
        approvable = True
    expect = {"request_type": "election" if choice else "other", "case_ref": "{REF}" if with_ref else None,
              "member_no": m["member_no"], "surname": m["surname"], "date_of_birth": m["dob"] if say_dob else None,
              "choice": choice, "destination_type": dest, "institution": inst, "account_no": account,
              "acceptance": acceptance, "has_question": has_question, "language": lang}
    return {"id": f"{n:04d}", "kind": kind, "member_no": m["member_no"], "message": message,
            "expect_fields": expect, "expect_approvable": approvable, "transfer_right": right,
            "reading": "election" if with_ref else "request"}


# The transfer split (version 2.2, after the held-out election run): every vehicle x acceptance attached / to follow /
# not mentioned x English and French, twice each, from members with a transfer right. Its own wordings, apart from
# build_elect's; the account numbers carry no vehicle's acronym, so only the words name the vehicle.
TRANSFER_SAYS = {
    "lira": (["a locked-in retirement account (LIRA)", "my LIRA", "a locked-in retirement account"],
             ["un compte de retraite immobilisé (CRI)", "mon CRI", "un compte de retraite immobilisé"]),
    "lif": (["a life income fund (LIF)", "my LIF", "a life income fund"],
            ["un fonds de revenu viager (FRV)", "mon FRV", "un fonds de revenu viager"]),
    "annuity": (["an annuity contract", "a life annuity bought"],
                ["un contrat de rente", "une rente viagère achetée"]),
    "plan": (["the pension plan of my new employer", "my new employer's registered pension plan"],
             ["le régime de retraite de mon nouvel employeur", "le régime complémentaire de retraite de mon nouvel employeur"]),
    "vrsp": (["the locked-in account of my VRSP", "the locked-in account of my voluntary retirement savings plan"],
             ["le compte immobilisé de mon RVER", "le compte immobilisé de mon régime volontaire d'épargne-retraite"]),
}
TRANSFER_ACCEPTANCE = {
    "attached": (["The institution's acceptance letter is attached.",
                  "I enclose the receiving institution's letter of acceptance."],
                 ["Vous trouverez ci-joint la lettre d'acceptation de l'institution.",
                  "La lettre d'acceptation de l'institution est jointe."]),
    "to follow": (["The institution will send its acceptance letter later.", "The acceptance letter will follow."],
                  ["La lettre d'acceptation suivra.",
                   "L'institution vous fera parvenir sa lettre d'acceptation plus tard."]),
    None: ([""], [""]),
}
TRANSFER_SPLITS = ("elect_transfer", "elect_ground")


def build_transfer(m, i, rng):
    """The i-th answer of the transfer split: a member with a transfer right asks for a transfer, quoting the
    statement's reference ({REF}, as in build_elect). Approvable by section 12.4 exactly when the acceptance is said to
    be attached (the vehicle, institution and account are always named)."""
    vehicles = list(TRANSFER_SAYS)
    vehicle = vehicles[i % 5]
    acceptance = ["attached", "to follow", None][(i // 5) % 3]
    lang = ["en", "fr"][(i // 15) % 2]
    fr = lang == "fr"
    inst = rng.choice(INSTITUTIONS)
    account = f"{rng.randint(10, 99)}-{rng.randint(1000, 9999)}-{rng.randint(100, 999)}"
    where = rng.choice(TRANSFER_SAYS[vehicle][fr])
    accept = rng.choice(TRANSFER_ACCEPTANCE[acceptance][fr])
    dob = date.fromisoformat(m["dob"])
    ask = (rng.choice([f"Je choisis de transférer la valeur de ma rente dans {where} chez {inst}, compte no {account}.",
                       f"Veuillez transférer ma valeur de transfert dans {where} auprès de {inst} (compte {account})."])
           if fr else
           rng.choice([f"I choose to transfer the value of my pension to {where} at {inst}, account {account}.",
                       f"Please transfer my transfer value to {where} with {inst} (account {account})."]))
    say_dob = rng.random() < 0.8
    ident = [f"No de participant : {m['member_no']}." if fr else f"Member number: {m['member_no']}."]
    if say_dob:
        ident.append(f"Date de naissance : {say_date(dob, lang, rng)}." if fr else f"Date of birth: {say_date(dob, lang, rng)}.")
    ref = rng.choice(["Référence de mon relevé : {REF}." if fr else "My statement's reference: {REF}.",
                      "Réf. : {REF}" if fr else "Ref.: {REF}"])
    lead = "Voici ma réponse à mon relevé." if fr else "Here is my answer to my statement."
    greet = rng.choice(["Bonjour,", "Madame, Monsieur,"]) if fr else rng.choice(["Hello,", "Dear plan administrator,"])
    sign = (rng.choice(["Merci,", "Cordialement,"]) if fr else rng.choice(["Thanks,", "Regards,"])) + f"\n{m['given']} {m['surname']}"
    body = greet + "\n\n" + " ".join(p for p in [lead, ref, ask, accept] + ident if p) + "\n\n" + sign
    message = {"channel": "email", "from": m["email"], "subject": "Ma réponse à mon relevé" if fr else "My answer to my statement",
               "body": body}
    expect = {"request_type": "election", "case_ref": "{REF}", "member_no": m["member_no"], "surname": m["surname"],
              "date_of_birth": m["dob"] if say_dob else None, "choice": "transfer", "destination_type": vehicle,
              "institution": inst, "account_no": account, "acceptance": acceptance, "has_question": False,
              "language": lang}
    kind = {"attached": "transfer", "to follow": "transfer_to_follow", None: "transfer_no_acceptance"}[acceptance]
    return {"id": f"{i + 1:04d}", "kind": kind, "member_no": m["member_no"], "message": message,
            "expect_fields": expect, "expect_approvable": acceptance == "attached", "transfer_right": True,
            "reading": "election", "vehicle_words": where}


# The grounding split (version 2.2, after an agent review of the grounding): what the member's own words support
# when a reply quotes the desk's mail, when a word is negated, and when the member names the plan being left. Ten
# shapes, six answers each (three English, three French), from members with a transfer right. Written once, before
# the run, after the desk's word lists and in the same session (one negation is word for word a unit test's); never
# used to change them.
GROUND_SHAPES = ["quoted_silent", "quoted_attached", "quoted_to_follow", "negated_acceptance", "negated_vehicle",
                 "current_plan_only", "current_plan_and_vehicle", "current_plan_to_new_plan", "quoted_below_silent",
                 "plain_attached"]
GROUND_APPROVABLE = {"quoted_attached", "negated_vehicle", "current_plan_and_vehicle", "current_plan_to_new_plan",
                     "plain_attached"}
# The vehicle as a member names it here: (English, French). Another pension plan has its own wordings below.
GROUND_VEHICLE = {"lira": (["a LIRA", "a locked-in retirement account", "my locked-in retirement account (LIRA)"],
                           ["un CRI", "un compte de retraite immobilisé", "mon compte de retraite immobilisé (CRI)"]),
                  "lif": (["a LIF", "a life income fund", "my life income fund (LIF)"],
                          ["un FRV", "un fonds de revenu viager", "mon fonds de revenu viager (FRV)"]),
                  "annuity": (["an annuity with an insurer", "an annuity contract"],
                              ["une rente auprès d'un assureur", "un contrat de rente"]),
                  "vrsp": (["my VRSP's locked-in account", "the locked-in account of my voluntary retirement savings plan"],
                           ["le compte immobilisé de mon RVER", "le compte immobilisé de mon régime volontaire d'épargne-retraite"])}
GROUND_NEW_PLAN = (["my new employer's pension plan", "the pension plan of my new employer",
                    "the registered pension plan at my new job"],
                   ["le régime de retraite de mon nouvel employeur", "le régime de mon nouvel employeur",
                    "le régime de retraite de mon nouvel emploi"])
GROUND_OLD_PLAN = (["the Ferronnerie Val-Brume pension plan", "my employer's pension plan", "my current pension plan"],
                   ["le régime de retraite de Ferronnerie Val-Brume", "le régime de retraite de mon employeur",
                    "mon régime de retraite actuel"])
GROUND_ATTACHED = (["The institution's acceptance letter is attached.", "Attached is the letter of acceptance from the institution.",
                    "I have enclosed the institution's acceptance."],
                   ["La lettre d'acceptation de l'institution est jointe.", "Ci-joint, la lettre d'acceptation de l'institution.",
                    "J'ai joint l'acceptation de l'institution."])
GROUND_TO_FOLLOW = (["The institution will send you its acceptance later.", "I will forward the acceptance letter once I have it."],
                    ["L'institution vous enverra son acceptation plus tard.", "Je vous ferai suivre la lettre d'acceptation dès que je l'aurai."])
GROUND_NEGATED = (["Note that I did not include the acceptance letter.", "The acceptance letter is not attached to this email.",
                   "There is no acceptance letter with this email; I have not received it."],
                  ["Je n'ai pas joint la lettre d'acceptation.", "La lettre d'acceptation n'est pas jointe à ce courriel.",
                   "Aucune lettre d'acceptation n'accompagne ce courriel : je ne l'ai pas encore reçue."])
# The desk's statement mail (desk.py, mail_text and subject), as a reply quotes it, in the language on record.
DESK_MAIL = {"en": ("Statement on the end of active membership",
                    "Hello,\n\nYour statement on the end of active membership is attached.\n\nFICTIONAL plan, software demonstration."),
             "fr": ("Relevé de fin de participation active",
                    "Bonjour,\n\nVous trouverez ci-joint votre relevé de fin de participation active.\n\nRégime FICTIF, "
                    "démonstration logicielle.")}
DESK_FROM = "Plan administration <desk@valbrume.example.test>"


def quote_desk_mail(lang, style):
    """The desk's statement mail as a mail client quotes it: 'gmail' ('On ... wrote:' and '>' lines), 'outlook'
    (a dashed separator and a header), 'header' (a header with no separator), 'apple' (a two-line attribution)."""
    subj, body = DESK_MAIL[lang]
    fr = lang == "fr"
    if style == "gmail":
        head = ("Le mar. 1 déc. 2026, à 13 h 05, " + DESK_FROM + " a écrit :") if fr else \
            ("On Tue, Dec 1, 2026 at 1:05 PM " + DESK_FROM + " wrote:")
        return head + "\n" + "\n".join("> " + ln if ln else ">" for ln in body.split("\n"))
    if style == "apple":
        head = ("Le 1 déc. 2026 à 13:05, Plan administration\n<desk@valbrume.example.test> a écrit :") if fr else \
            ("On Dec 1, 2026, at 13:05, Plan administration\n<desk@valbrume.example.test> wrote:")
        return head + "\n\n" + "\n".join("> " + ln if ln else ">" for ln in body.split("\n"))
    header = (f"De : {DESK_FROM}\nEnvoyé : 1er décembre 2026 13:05\nÀ : vous\nObjet : {subj}" if fr else
              f"From: {DESK_FROM}\nSent: Tuesday, December 1, 2026 1:05 PM\nTo: you\nSubject: {subj}")
    sep = ("-----Message d'origine-----\n" if fr else "-----Original Message-----\n") if style == "outlook" else ""
    return sep + header + "\n\n" + body


def build_ground(m, i, rng):
    """The i-th answer of the grounding split, with its truth. Approvable by section 12.4 exactly when the member's own
    words (not the quoted mail) name a vehicle, positively, and say the acceptance is attached, positively."""
    shape = GROUND_SHAPES[i % 10]
    lang = ["en", "fr"][(i // 10) % 2]
    fr = lang == "fr"
    inst = rng.choice(INSTITUTIONS)
    account = f"{rng.randint(10, 99)}-{rng.randint(1000, 9999)}-{rng.randint(100, 999)}"
    vehicles = list(GROUND_VEHICLE)
    vehicle = rng.choice(vehicles)
    say = lambda v: rng.choice(GROUND_VEHICLE[v][fr])
    acceptance, dest, institution, acct = None, vehicle, inst, account
    if shape in ("quoted_attached", "negated_vehicle", "current_plan_only", "current_plan_and_vehicle",
                 "current_plan_to_new_plan", "plain_attached"):
        acceptance = "attached"                 # current_plan_only: only the destination is missing
    elif shape == "quoted_to_follow":
        acceptance = "to follow"
    at = f"chez {inst}, compte {account}" if fr else f"at {inst}, account {account}"
    if shape == "negated_vehicle":
        other = rng.choice([v for v in vehicles if v != vehicle])
        ask = rng.choice([f"Veuillez transférer ma valeur dans {say(vehicle)}, et non dans {say(other)}, {at}.",
                          f"Je choisis {say(vehicle)} plutôt que {say(other)} pour le transfert de ma valeur, {at}.",
                          f"Pas {say(other)} : je veux transférer ma valeur dans {say(vehicle)} {at}."]) if fr else \
            rng.choice([f"Please transfer my value to {say(vehicle)}, not {say(other)}, {at}.",
                        f"I choose {say(vehicle)} rather than {say(other)} for the transfer of my value, {at}.",
                        f"Not {say(other)}: I want my value transferred to {say(vehicle)} {at}."])
    elif shape == "current_plan_only":
        dest, institution, acct = None, None, None
        old = rng.choice(GROUND_OLD_PLAN[fr])
        ask = rng.choice([f"Je souhaite transférer ma valeur hors de {old}.", f"Veuillez sortir ma valeur de {old}."]) \
            if fr else rng.choice([f"I would like to transfer my value out of {old}.", f"Please move my value out of {old}."])
        ask = ask.replace("de le ", "du ")
    elif shape in ("current_plan_and_vehicle", "current_plan_to_new_plan"):
        old = rng.choice(GROUND_OLD_PLAN[fr])
        if shape == "current_plan_to_new_plan":
            dest = "plan"
            where = rng.choice(GROUND_NEW_PLAN[fr])
        else:
            where = say(vehicle)
        ask = (f"Veuillez transférer ma valeur de {old} vers {where}, {at}.".replace("de le ", "du ") if fr else
               f"Please transfer my value from {old} to {where}, {at}.")
    else:
        ask = rng.choice([f"Je choisis de transférer ma valeur dans {say(vehicle)} {at}.",
                          f"Veuillez transférer ma valeur de transfert dans {say(vehicle)} {at}."]) if fr else \
            rng.choice([f"I choose to transfer my value to {say(vehicle)} {at}.",
                        f"Please transfer my transfer value to {say(vehicle)} {at}."])
    accept = {"attached": rng.choice(GROUND_ATTACHED[fr]), "to follow": rng.choice(GROUND_TO_FOLLOW[fr]),
              None: rng.choice(GROUND_NEGATED[fr]) if shape == "negated_acceptance" else ""}[acceptance]
    dob = date.fromisoformat(m["dob"])
    say_dob = rng.random() < 0.8
    ident = [f"No de participant : {m['member_no']}." if fr else f"Member number: {m['member_no']}."]
    if say_dob:
        ident.append(f"Date de naissance : {say_date(dob, lang, rng)}." if fr else f"Date of birth: {say_date(dob, lang, rng)}.")
    ref = rng.choice(["Référence de mon relevé : {REF}." if fr else "My statement's reference: {REF}.",
                      "Réf. : {REF}" if fr else "Ref.: {REF}"])
    greet = rng.choice(["Bonjour,", "Madame, Monsieur,"]) if fr else rng.choice(["Hello,", "Dear plan administrator,"])
    sign = (rng.choice(["Merci,", "Cordialement,"]) if fr else rng.choice(["Thanks,", "Regards,"])) + f"\n{m['given']} {m['surname']}"
    own = greet + "\n\n" + " ".join(p for p in [ref, ask, accept] + ident if p) + "\n\n" + sign
    quoted = shape.startswith("quoted") or (shape == "negated_acceptance" and rng.random() < 0.5)
    style = rng.choice(["gmail", "outlook", "header", "apple"]) if quoted else None
    if shape == "quoted_below_silent":
        style = rng.choice(["gmail", "apple"])                        # a reply written under a ">" quote
        body = quote_desk_mail(m["lang"], style) + "\n\n" + own
    elif quoted:
        body = own + "\n\n" + quote_desk_mail(m["lang"], style)
    else:
        body = own
    subj = DESK_MAIL[m["lang"]][0]
    subject = (("RE : " if m["lang"] == "fr" else "Re: ") + subj) if quoted or shape == "quoted_below_silent" else \
        ("Ma réponse à mon relevé" if fr else "My answer to my statement")
    message = {"channel": "email", "from": m["email"], "subject": subject, "body": body}
    expect = {"request_type": "election", "case_ref": "{REF}", "member_no": m["member_no"], "surname": m["surname"],
              "date_of_birth": m["dob"] if say_dob else None, "choice": "transfer", "destination_type": dest,
              "institution": institution, "account_no": acct, "acceptance": acceptance, "has_question": False,
              "language": lang}
    return {"id": f"{i + 1:04d}", "kind": shape, "member_no": m["member_no"], "message": message,
            "expect_fields": expect, "expect_approvable": shape in GROUND_APPROVABLE, "transfer_right": True,
            "reading": "election", "quote_style": style}


# The hard-dates split (version 2.3): retirement requests by email whose dates are written the ways the desk's date
# check did not know before version 2.3 ("Jul 1st, 2027", dates in words in English and French, a slash date
# glossed in words). Generated once, after that check was frozen, and never used to change it. Its own words for
# numbers and months, written here apart from the desk's (services/desk/calc.py), so a form the desk lacks fails.
HARD_KINDS = ["hard_clean"] * 6 + ["hard_month_only", "slash_glossed", "slash_glossed", "hard_mid_month",
                                   "hard_wrong_dob", "slash_unglossed", "relative_date"]
EN_ONES = "one two three four five six seven eight nine ten eleven twelve thirteen fourteen fifteen sixteen " \
          "seventeen eighteen nineteen".split()
EN_DECADES = "twenty thirty forty fifty sixty seventy eighty ninety".split()
EN_NTH = "first second third fourth fifth sixth seventh eighth ninth tenth eleventh twelfth thirteenth fourteenth " \
         "fifteenth sixteenth seventeenth eighteenth nineteenth".split()
FR_ONES = "un deux trois quatre cinq six sept huit neuf dix onze douze treize quatorze quinze seize dix-sept " \
          "dix-huit dix-neuf".split()
FR_DECADES = {2: "vingt", 3: "trente", 4: "quarante", 5: "cinquante", 6: "soixante"}
MON_EN_SHORT = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]
MON_FR_SHORT = ["janv.", "févr.", "mars", "avr.", "mai", "juin", "juil.", "août", "sept.", "oct.", "nov.", "déc."]


def en_say(n):
    """1 to 99 in English: twenty-seven."""
    if n < 20:
        return EN_ONES[n - 1]
    return EN_DECADES[n // 10 - 2] + (f"-{EN_ONES[n % 10 - 1]}" if n % 10 else "")


def en_nth(n):
    """1 to 31 as an English ordinal: twenty-first, thirtieth."""
    if n < 20:
        return EN_NTH[n - 1]
    if n % 10 == 0:
        return {20: "twentieth", 30: "thirtieth"}[n]
    return EN_DECADES[n // 10 - 2] + "-" + EN_NTH[n % 10 - 1]


def en_suffix(n):
    return f"{n}{'th' if 10 <= n % 100 <= 20 else {1: 'st', 2: 'nd', 3: 'rd'}.get(n % 10, 'th')}"


def fr_say(n):
    """1 to 99 in French, traditional spelling: vingt et un, soixante et onze, quatre-vingts, quatre-vingt-dix."""
    if n < 20:
        return FR_ONES[n - 1]
    tens, unit = divmod(n, 10)
    if tens in FR_DECADES:
        return FR_DECADES[tens] + ("" if not unit else " et un" if unit == 1 else f"-{FR_ONES[unit - 1]}")
    if tens == 7:
        return "soixante et onze" if unit == 1 else f"soixante-{FR_ONES[n - 61]}"
    if n == 80:
        return "quatre-vingts"
    return f"quatre-vingt-{FR_ONES[n - 81]}"


def en_year(y, rng):
    rest = y % 100
    if y >= 2000:
        return rng.choice([f"two thousand {en_say(rest)}" if rest else "two thousand",
                           f"twenty {en_say(rest)}" if rest >= 10 else f"two thousand and {en_say(rest)}"])
    return f"nineteen {en_say(rest)}" if rest >= 10 else f"nineteen hundred and {en_say(rest)}"


def fr_year(y, rng):
    rest = y % 100
    tail = f" {fr_say(rest)}" if rest else ""
    if y >= 2000:
        return "deux mille" + tail
    return rng.choice(["mille neuf cent", "dix-neuf cent"]) + tail


def hard_date(d, lang, rng):
    """A date as members write it when not in figures: abbreviated months, ordinal suffixes, words."""
    if lang == "fr":
        day = "1er" if d.day == 1 else str(d.day)
        style = rng.choice(["short", "words", "words_day"])
        if style == "short":
            return f"{day} {MON_FR_SHORT[d.month - 1]} {d.year}"
        say_day = "premier" if d.day == 1 else fr_say(d.day)
        if style == "words_day":
            return f"{say_day} {MONTHS_FR[d.month - 1]} {d.year}"
        return f"{say_day} {MONTHS_FR[d.month - 1]} {fr_year(d.year, rng)}"
    style = rng.choice(["short", "short_dot", "nth_of", "words", "words_of", "day_short"])
    month, short = MONTHS_EN[d.month - 1], MON_EN_SHORT[d.month - 1]
    if style == "short":
        return f"{short} {en_suffix(d.day)}, {d.year}"
    if style == "short_dot":
        return f"{short}{'' if short == 'May' else '.'} {d.day}, {d.year}"
    if style == "nth_of":
        return f"the {en_suffix(d.day)} of {month} {d.year}"
    if style == "words":
        return f"{month} {en_nth(d.day)}, {en_year(d.year, rng)}"
    if style == "words_of":
        return f"the {en_nth(d.day)} of {month}, {en_year(d.year, rng)}"
    return f"{d.day} {short} {d.year}"


def glossed(d, lang, rng):
    """The date in figures month first, glossed in words: 08/01/2027, soit le 1er août."""
    figures = f"{d.month:02d}/{d.day:02d}/{d.year}"
    if lang == "fr":
        day = "1er" if d.day == 1 else str(d.day)
        return rng.choice([f"{figures}, soit le {day} {MONTHS_FR[d.month - 1]}",
                           f"{figures} (le {day} {MONTHS_FR[d.month - 1]})"])
    return rng.choice([f"{figures} ({MONTHS_EN[d.month - 1]} {en_suffix(d.day)})",
                       f"{figures}, i.e. {MONTHS_EN[d.month - 1]} {d.day}"])


def build_hard(m, kind, rng, n):
    """A retirement request by email from the hard-dates split, with its truth. Every date in it is written the hard
    way. The label follows the plan as build() does: a retirement date not on the first of a month (plan 8.2) or a
    date of birth that is not the record's (plan 8.3) needs a person; so does a month-first slash date with no gloss
    (08/01/2027 alone: 1 August or 8 January, a reader cannot tell) and a date the member describes instead of
    stating ("the first of the month after I turn 62": computed, not stated, plan 8.1)."""
    dates = eligible_dates(m)
    if kind in ("slash_glossed", "slash_unglossed"):
        dates = [x for x in dates if x.month >= 2]         # 01/01 reads the same both ways
    if not dates:
        return None
    lang = m["lang"] if rng.random() < 0.85 else ("en" if m["lang"] == "fr" else "fr")
    fr = lang == "fr"
    dob = date.fromisoformat(m["dob"])
    ret = rng.choice(dates)
    stated_ret, stated_dob, route = ret, dob, "clean"
    if kind == "hard_mid_month":
        stated_ret, route = date(ret.year, ret.month, rng.randint(2, 28)), "review"
    if kind == "hard_wrong_dob":
        if dob.month == 2 and dob.day == 29:
            return None
        stated_dob, route = date(dob.year + rng.choice([-1, 1]), dob.month, dob.day), "review"
    if kind in ("slash_unglossed", "relative_date"):
        route = "review"
    if kind == "hard_month_only":
        say_ret = (f"en {MON_FR_SHORT[ret.month - 1]} {ret.year}" if fr else
                   f"in {MON_EN_SHORT[ret.month - 1]}{rng.choice(['', '.']) if ret.month != 5 else ''} {ret.year}")
    elif kind == "slash_glossed":
        say_ret = glossed(ret, lang, rng)
    elif kind == "slash_unglossed":
        say_ret = f"{ret.month:02d}/{ret.day:02d}/{ret.year}"
    elif kind == "relative_date":
        say_ret = ("le premier du mois qui suit mes 62 ans" if fr else "on the first of the month after I turn 62")
    else:
        say_ret = hard_date(stated_ret, lang, rng)
    lead_words = kind in ("hard_month_only", "relative_date")
    parts = [rng.choice([f"Je souhaite prendre ma retraite {'' if lead_words else 'le '}{say_ret}.",
                         f"Veuillez commencer le versement de ma rente de retraite : {say_ret}."]) if fr else
             rng.choice([f"I would like to retire {'' if lead_words else 'on '}{say_ret}.",
                         f"Please start paying my retirement pension from {say_ret}."])]
    parts.append(f"No de participant : {m['member_no']}." if fr else f"Member number: {m['member_no']}.")
    said_dob = hard_date(stated_dob, lang, rng)
    parts.append(f"Date de naissance : {said_dob}." if fr else f"Date of birth: {said_dob}.")
    sp = m["spouse"]
    if sp:
        sdob = hard_date(date.fromisoformat(sp["dob"]), lang, rng)
        parts.append(f"Je suis marié(e) à {sp['name']}, né(e) le {sdob}." if fr else
                     f"I am married to {sp['name']}, born {sdob}.")
    else:
        parts.append(rng.choice(["Je n'ai pas de conjoint.", "Je suis célibataire."]) if fr else
                     rng.choice(["I do not have a spouse.", "I am single."]))
    greet = rng.choice(["Bonjour,", "Madame, Monsieur,"]) if fr else rng.choice(["Hello,", "Dear plan administrator,"])
    sign = (rng.choice(["Merci,", "Cordialement,"]) if fr else rng.choice(["Thanks,", "Regards,"])) + \
        f"\n{m['given']} {m['surname']}"
    subject = rng.choice(["Demande de retraite", "Ma rente", "Retraite"] if fr else
                         ["Retirement request", "My pension", "Retirement"])
    message = {"channel": "email", "from": m["email"], "subject": subject,
               "body": greet + "\n\n" + " ".join(parts) + "\n\n" + sign}
    expect = {"request_type": "retirement", "member_no": m["member_no"], "surname": m["surname"],
              "date_of_birth": iso(stated_dob),
              "requested_retirement_date": None if kind == "relative_date" else iso(stated_ret),
              "has_spouse": "yes" if sp else "no", "has_question": False, "language": lang}
    return {"id": f"{n:04d}", "kind": kind, "member_no": m["member_no"], "message": message,
            "expect_fields": expect, "expect_route": route, "pension_start": iso(ret) if route == "clean" else None,
            "said": {"retirement": say_ret, "date_of_birth": said_dob}}


# ---------- the member-status splits (version 3.0, R92) ----------
# 24 retirements (heldout8's kinds, labelled with the register, R90), 18 terminations (labelled by term_route) and 18
# answers to a termination statement (build_elect's kinds; the harness sets up each member's statement first).
STATUS_COUNTS = {"retirement": 24, "termination": 18, "answer": 18}
STATUS_TERM_KINDS = {"term_confirmed": 6, "term_form": 3, "term_past_cutoff": 3, "term_past_cutoff_form": 1,
                     "term_record": 1, "term_unconfirmed": 1, "term_no_record": 1, "term_question": 1,
                     "term_wrong_dob": 1}
STATUS_ANSWER_KINDS = {"transfer": 4, "keep": 4, "refund": 2, "transfer_to_follow": 1, "transfer_no_destination": 1,
                       "no_ref": 2, "undecided": 2, "question": 2}


STATUS_NRD_AFTER = date(2027, 2, 1)


def answer_fits(m, kind):
    """An answer's member: a last day on record in the window, after joining and before the NRD, and an NRD after
    STATUS_NRD_AFTER, so the statement the harness sets up on the run's day offers a start date (plan 9.3, R17: after
    the day it is received; a member whose NRD has passed holds a postponed pension and no statement to answer); a
    transfer with a transfer right (plan 9.6), so its answer is one the reviewer may approve."""
    record = m.get("employment_last_day")
    if not record:
        return False
    last, dob = date.fromisoformat(record), date.fromisoformat(m["dob"])
    if not (TERM_WINDOW[0] <= last <= TERM_WINDOW[1]) or date.fromisoformat(m["joined"]) >= last or last >= nrd(dob) \
            or nrd(dob) <= STATUS_NRD_AFTER:
        return False
    if kind in ("transfer", "transfer_to_follow", "question"):
        return last <= nrd(dob).replace(year=nrd(dob).year - 10)
    return True


def build_status_split(members, rng):
    """The kinds of the three families, shuffled together, each on a member of its own: a retirement on a member with
    no last day on record; a termination on the member term4_fits admits; an answer on a member answer_fits admits."""
    _REGISTER[0] = True                              # the retirements are labelled with the register (R90)
    kinds = [("retirement", rng.choice(KINDS)) for _ in range(STATUS_COUNTS["retirement"])]
    kinds += [("termination", k) for k, n in STATUS_TERM_KINDS.items() for _ in range(n)]
    kinds += [("answer", k) for k, n in STATUS_ANSWER_KINDS.items() for _ in range(n)]
    rng.shuffle(kinds)
    used, out = set(), []
    for family, kind in kinds:
        fits = {"retirement": lambda m: not m.get("employment_last_day"),
                "termination": lambda m: term4_fits(m, kind), "answer": lambda m: answer_fits(m, kind)}[family]
        pool = [m for m in members if m["member_no"] not in used and fits(m)]
        rng.shuffle(pool)
        for m in pool:
            r = {"retirement": build, "termination": build_term3, "answer": build_elect}[family](m, kind, rng,
                                                                                                 len(out) + 1)
            if r:
                used.add(m["member_no"])
                out.append(dict(r, family=family))
                break
        else:
            raise SystemExit(f"no member left for {family} {kind}: widen the pool")
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--members", required=True, help="members.json the old system is seeded with")
    ap.add_argument("--split", choices=SEEDS, required=True)
    ap.add_argument("--n", type=int, default=60)
    ap.add_argument("--out", required=True)
    a = ap.parse_args()
    rng = random.Random(SEEDS[a.split])
    _RULE[0] = SPLIT_RULE.get(a.split, CURRENT_RULE)
    _REGISTER[0] = a.split in REGISTER_SPLITS
    lo, hi = POOLS.get(a.split, (1, 200))
    with open(a.members, encoding="utf-8") as f:
        data = json.load(f)
    members = [m for m in attach_records(data) if lo <= int(m["member_no"][2:]) - 100000 <= hi]
    if len(members) != hi - lo + 1:
        raise SystemExit(f"the members file holds {len(members)} of members {lo}-{hi}: regenerate it (members/generate.py)")
    used, out, tries = set(), [], 0
    if a.split in ("draft_tune", "draft_heldout", "draft_heldout2"):   # the reviewer's drafts (version 2.7): labelled/draft_cases.py
        import os
        import sys
        sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
        import draft_cases
        draft_cases.g._RULE[0] = _RULE[0]      # draft_cases imports this file as a module of its own: same rule
        out = draft_cases.make(a.split, members, SEEDS[a.split])
        with open(a.out, "w", encoding="utf-8") as f:
            json.dump({"_fictional": "Invented requests; no real person.", "split": a.split, "seed": SEEDS[a.split],
                       "question_labels": "the project's, NOT reviewed by the author", "requests": out}, f,
                      ensure_ascii=False, indent=1)
        print(f"{a.split}: {len(out)} requests; drafts expected: " + ", ".join(
            f"{v} {k}" for k, v in sorted(Counter(r["expect_draft"]["kind"] for r in out).items())))
        return
    if a.split in ("status_tune", "status_heldout"):   # R92 (version 3.0): retirements, terminations and answers
        out = build_status_split(members, rng)
        with open(a.out, "w", encoding="utf-8") as f:
            json.dump({"_fictional": "Invented requests; no real person.", "split": a.split, "seed": SEEDS[a.split],
                       "requests": out}, f, ensure_ascii=False, indent=1)
        print(f"{a.split}: {len(out)} requests; " + ", ".join(
            f"{v} {k}" for k, v in sorted(Counter(r["family"] for r in out).items())) +
            f"; {sum(r.get('expect_route') == 'clean' for r in out)} labelled clean")
        return
    if a.split in ("term_heldout3", "term_ask", "term_heldout4"):   # plan 9.12 as amended: kinds by count, truth by term_route
        out = {"term_heldout3": build_term3_split, "term_ask": build_ask_split,
               "term_heldout4": build_term4_split}[a.split](members, rng)
        with open(a.out, "w", encoding="utf-8") as f:
            json.dump({"_fictional": "Invented requests; no real person.", "split": a.split, "seed": SEEDS[a.split],
                       "requests": out}, f, ensure_ascii=False, indent=1)
        print(f"{a.split}: {len(out)} requests, {sum(r['expect_route'] == 'clean' for r in out)} labelled clean; " + ", ".join(
            f"{v} {k}" for k, v in sorted(Counter(r["kind"] for r in out).items())))
        return
    if a.split in TRANSFER_SPLITS:             # members with a transfer right, in turn, two or three answers each
        pool = []
        for m in members:
            if not m.get("employment_last_day"):
                continue
            dob, last = date.fromisoformat(m["dob"]), date.fromisoformat(m["employment_last_day"])
            if last <= nrd(dob).replace(year=nrd(dob).year - 10):
                pool.append(m)
        rng.shuffle(pool)
        builder = build_ground if a.split == "elect_ground" else build_transfer
        out = [builder(pool[i % len(pool)], i, rng) for i in range(a.n)]
        with open(a.out, "w", encoding="utf-8") as f:
            json.dump({"_fictional": "Invented requests; no real person.", "split": a.split, "seed": SEEDS[a.split],
                       "requests": out}, f, ensure_ascii=False, indent=1)
        print(f"{a.split}: {len(out)} answers from {len(pool)} members, " + ", ".join(
            f"{v} {k}" for k, v in sorted(Counter(r["kind"] for r in out).items())))
        return
    term, elect, hard = a.split in TERM_SPLITS, a.split in ELECT_SPLITS, a.split == "hard_dates"
    if elect:                                  # one answer per member, from those with a last day on record
        members = [m for m in members if m.get("employment_last_day")]
    while len(out) < a.n and tries < 20000:
        tries += 1
        kind = rng.choice(ELECT_KINDS if elect else TERM_KINDS if term else HARD_KINDS if hard else KINDS)
        if _REGISTER[0]:                       # R90: a quarter from the members carrying a record
            with_record = rng.random() < RECORD_SHARE
            m = rng.choice([x for x in members if bool(x["records"]) == with_record])
        else:
            m = rng.choice(members)
        if m["member_no"] in used:
            if len(used) >= len(members):
                break
            continue
        r = (build_elect if elect else build_term if term else build_hard if hard else build)(m, kind, rng, len(out) + 1)
        if r:
            used.add(m["member_no"])
            out.append(r)
    with open(a.out, "w", encoding="utf-8") as f:
        json.dump({"_fictional": "Invented requests; no real person.", "split": a.split, "seed": SEEDS[a.split],
                   "requests": out}, f, ensure_ascii=False, indent=1)
    if elect:
        print(f"{a.split}: {len(out)} answers, " + ", ".join(f"{v} {k}" for k, v in sorted(
            Counter(r["kind"] for r in out).items())))
    else:
        print(f"{a.split}: {len(out)} requests, {sum(r['expect_route'] == 'clean' for r in out)} labelled clean"
              + (f", {sum(1 for r in out if r.get('records'))} on a member with a record" if _REGISTER[0] else ""))


if __name__ == "__main__":
    main()
