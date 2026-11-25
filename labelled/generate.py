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
author's two rulings (complete months in plan 5.3; the s. 8503 and s. 72 checks), which came from the author,
not from a split's results. Comparing the desk's legal checks with the separate calculator's on the members
of `heldout5` (and of earlier splits) found a rounding fault in an unmeasured change to the desk's s. 8503
check, so `heldout5` is spent;
`heldout6` (seed 707) measured the fixed desk; its members all recur from earlier splits. `heldout7` (seed 808)
draws only from members 201-300, whom no earlier split has used, so its legal-check comparison is held out on
the member as well as the request. Each change and the split behind it is in docs/prompt-log.md.

Retirement dates are in 2027: the published figures cover a 2027 start only.
"""
import argparse
import json
import random
from datetime import date

SEEDS = {"tune": 101, "heldout": 202, "heldout2": 303, "heldout3": 404, "heldout4": 505, "heldout5": 606, "heldout6": 707, "heldout7": 808}
# Which members a split may draw from, by member number: every split before heldout7 used the first 200.
POOLS = {"heldout7": (201, 300)}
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
    return {"id": f"{n:04d}", "kind": kind, "member_no": m["member_no"], "message": message,
            "expect_fields": expect, "expect_route": route,
            "pension_start": iso(ret) if route == "clean" else None}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--members", required=True, help="members.json the old system is seeded with")
    ap.add_argument("--split", choices=SEEDS, required=True)
    ap.add_argument("--n", type=int, default=60)
    ap.add_argument("--out", required=True)
    a = ap.parse_args()
    rng = random.Random(SEEDS[a.split])
    lo, hi = POOLS.get(a.split, (1, 200))
    members = [m for m in json.load(open(a.members, encoding="utf-8"))["members"] if lo <= int(m["member_no"][2:]) - 100000 <= hi]
    if len(members) != hi - lo + 1:
        raise SystemExit(f"the members file holds {len(members)} of members {lo}-{hi}: regenerate it (members/generate.py)")
    used, out = set(), []
    while len(out) < a.n:
        kind = rng.choice(KINDS)
        m = rng.choice(members)
        if m["member_no"] in used:
            if len(used) >= len(members):
                break
            continue
        r = build(m, kind, rng, len(out) + 1)
        if r:
            used.add(m["member_no"])
            out.append(r)
    with open(a.out, "w", encoding="utf-8") as f:
        json.dump({"_fictional": "Invented requests; no real person.", "split": a.split, "seed": SEEDS[a.split],
                   "requests": out}, f, ensure_ascii=False, indent=1)
    print(f"{a.split}: {len(out)} requests, {sum(r['expect_route'] == 'clean' for r in out)} labelled clean")


if __name__ == "__main__":
    main()
