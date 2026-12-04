"""Seeded generator of FICTIONAL plan members and their retirement requests.

Every person here is invented. Names are drawn from short lists of common given
names and surnames, so a combination may match some real person by chance, but
none is chosen to.

Outputs (JSON): the members the old system is seeded with, and the payroll's year-end
file for 2026 (`payroll_year_end`, FICTIONAL), which the old system posts once the year
closes, and the old system's register of benefit records (`benefit_records`, FICTIONAL: early benefits, seizures,
transfers and partitions of benefits, transfers in, purchases of past service). The labelled requests are written by
labelled/generate.py from these members.
"""
import argparse
import json
import random
from datetime import date
from decimal import ROUND_HALF_UP, Decimal

GIVEN_F = ["Sophie", "Isabelle", "Nathalie", "Chantal", "Julie", "Martine", "Karen", "Linda", "Annie", "Josée"]
GIVEN_M = ["Daniel", "Michel", "Stéphane", "Luc", "Patrick", "Robert", "Alain", "Kevin", "Marc", "Denis"]
SURNAMES = ["Tremblay", "Gagnon", "Roy", "Côté", "Bouchard", "Gauthier", "Morin", "Lavoie", "Fortin",
            "Gagné", "Ouellet", "Pelletier", "Bélanger", "Lévesque", "Bergeron", "Leblanc", "Paquette",
            "Girard", "Simard", "Boucher", "Campbell", "MacDonald", "Wilson", "Murray"]
STREETS = ["rue des Érables", "avenue du Lac", "chemin de la Brume", "rue Principale", "boulevard des Pins"]
TOWNS = ["Val-Brume", "Saint-Héron", "Lac-aux-Outardes-Nord", "Mont-Sauvin"]


def member(rng, n):
    """Members 1-300 are drawn exactly as before (every earlier split used them). Members 301-2400 are pools for
    termination requests and differ by design: some joined recently (short service), and many have a last day of
    employment on record in 2026. Members 2401-2800 are a retirement pool again (version 2.9), drawn as 1-300 are:
    active members, with no last day on record. Members from 2801 on are a mixed pool (version 3.0, the member-status
    update): an odd number is drawn as a retirement member (as 1-300), an even number as a termination member (as
    301-2400)."""
    term_pool = 300 < n <= 2400 or (n > 2800 and n % 2 == 0)
    female = rng.random() < 0.5
    given = rng.choice(GIVEN_F if female else GIVEN_M)
    surname = rng.choice(SURNAMES)
    dob = date(rng.randint(1960, 1976), rng.randint(1, 12), rng.randint(1, 28))
    join_age = rng.randint(22, 45)
    joined = date(dob.year + join_age, rng.randint(1, 12), 1)
    if term_pool and rng.random() < 0.2:
        joined = date(rng.randint(2024, 2025), rng.randint(1, 12), 1)
    lang = "fr" if rng.random() < 0.6 else "en"
    salary = rng.randint(42, 135) * 1000
    earnings = {}
    for y in range(2018, 2027):
        earnings[str(y)] = round(salary * (1.025 ** (y - 2018)) * rng.uniform(0.98, 1.02), 2)
    spouse = None
    if rng.random() < 0.65:
        sp_female = not female if rng.random() < 0.9 else female
        spouse = {
            "name": f"{rng.choice(GIVEN_F if sp_female else GIVEN_M)} {rng.choice(SURNAMES)}",
            "dob": date(dob.year + rng.randint(-6, 6), rng.randint(1, 12), rng.randint(1, 28)).isoformat(),
        }
    last_day = None
    if term_pool and rng.random() < 0.75:
        last_day = date(2026, rng.randint(6, 11), 1)
        last_day = date(last_day.year, last_day.month, rng.randint(1, 20 if last_day.month == 11 else 28))
    out = {
        "member_no": f"VB{100000 + n:06d}",
        "given": given, "surname": surname, "sex": "F" if female else "M",
        "dob": dob.isoformat(), "joined": joined.isoformat(), "lang": lang,
        "address": f"{rng.randint(10, 999)} {rng.choice(STREETS)}, {rng.choice(TOWNS)} QC",
        "email": f"{given.lower()}.{surname.lower()}.{n}@members.example.test"
                 .replace("é", "e").replace("è", "e").replace("ô", "o"),
        "earnings": earnings, "spouse": spouse,
    }
    if n > 300:
        out["employment_last_day"] = last_day.isoformat() if last_day else None
    return out


def first_of_next_month(d):
    return date(d.year + (d.month == 12), d.month % 12 + 1, 1)


# The payroll's year-end file for 2026 (FICTIONAL): the base salary actually paid in the year, which the old system
# posts once the year's last pay is in (plan 2.4, R30). Each member's facts come from a random stream of their own,
# so the members above, drawn from the main stream, are exactly as before.
YEAR_END, LAST_PAY = 2026, "2026-12-24"
WORKING_DAYS = 261                                         # Monday to Friday in 2026


def cents(x):
    return float(Decimal(str(x)).quantize(Decimal("0.01"), ROUND_HALF_UP))


def year_end(seed, m):
    """What the payroll paid member `m` in YEAR_END, against the annual base salary on record (m["earnings"]). Most
    members were paid exactly that salary; some had a raise granted late and paid back to an earlier month, some
    unpaid leave, a few both; a bonus is paid outside base salary and is not pensionable (plan 2.3). A few members are
    missing from the file (a payroll correction still pending). None for a member not in the file."""
    rng = random.Random(f"year-end/{seed}/{YEAR_END}/{m['member_no']}")
    rate = Decimal(str(m["earnings"][str(YEAR_END)]))
    u = rng.random()
    if u < 0.03:
        return None
    paid, why = rate, []
    if 0.73 <= u < 0.85 or u >= 0.97:
        pct, month = Decimal(rng.randint(15, 40)) / 1000, rng.randint(1, 11)
        paid += rate * pct * (13 - month) / 12
        why.append(f"raise of {pct * 100:.1f}% granted in December, paid back to {month:02d}/{YEAR_END}")
    if 0.85 <= u:
        days = rng.randint(3, 40)
        paid -= rate * days / WORKING_DAYS
        why.append(f"{days} days of unpaid leave")
    bonus = cents(rng.randint(10, 80) * 100) if 0.58 <= u < 0.73 else 0.0
    if bonus:
        why.append("a bonus paid outside base salary (not pensionable, plan 2.3)")
    return {"base_paid": cents(paid), "bonus": bonus, "why": "; ".join(why) or "paid the base salary on record"}


# The old system's register of benefit records (screen F11, FICTIONAL): what r. 6 s. 58(5)(b) and (g) ask a statement
# to mention. Codes: PA an early benefit, SA a seizure, CE a transfer of benefits between spouses, PT a partition of
# benefits, TR a transfer received by the plan, RS a purchase of past service. Each member's entries come from a random
# stream of their own, so every member above, drawn from the main stream, is exactly as before (the author's choice of
# 2026-12-02 from the project's proposed options, "Add records to old system": some members carry a record so the routing is exercised).
RECORD_CODES = ("PA", "SA", "SA", "CE", "CE", "PT", "PT", "PT", "TR", "TR", "RS", "RS")
RECORDS_BEFORE = date(2026, 6, 1)


def benefit_records(seed, m):
    """The register's entries for member `m`: none for most, one for about 1 in 10, two for a few."""
    rng = random.Random(f"records/{seed}/{m['member_no']}")
    u = rng.random()
    n = 2 if u < 0.015 else 1 if u < 0.11 else 0
    joined = date.fromisoformat(m["joined"])
    span = (RECORDS_BEFORE - joined).days
    if span <= 1:
        return []
    out = []
    for _ in range(n):
        day = date.fromordinal(joined.toordinal() + rng.randrange(1, span))
        out.append({"code": rng.choice(RECORD_CODES), "date": day.isoformat(), "amount": float(rng.randint(20, 400) * 100)})
    return sorted(out, key=lambda r: r["date"])


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--seed", type=int, default=20261125)
    # 300: the first 200 are the members every split up to heldout6 drew from (the generator draws them in
    # order, so they are unchanged); 201-300 were added for heldout7, whose members no earlier split has seen.
    # 301-400: the termination pool (see member()); no split before the termination splits drew from it.
    # 401-500: a second termination pool, drawn the same way, for term_heldout2 (1-400 are unchanged).
    # 501-800: a third termination pool, drawn the same way, for term_heldout3 (version 2.4, plan 9.12 as amended):
    # unseen by every earlier split, and large enough to hold about 60 members with a transfer right (1-500 unchanged).
    # 801-1600: a fourth termination pool, drawn the same way, for term_ask (version 2.5): of 501-800, only 11 unseen
    # members were left whose confirmed termination is clean under plan 9.12 as amended (1-800 unchanged).
    # 1601-2400: a fifth pool, drawn the same way, for term_heldout4 (version 2.6, the author's choices of
    # 2026-12-02) and the reviewer's drafts (version 2.7: draft_tune draws from 1601-2000, draft_heldout and
    # draft_heldout2 from 2001-2400); each split is run on a stack of its own (1-1600 unchanged).
    # 2401-2800: a retirement pool (version 2.9, R90: every case reads the register), drawn as members 1-300 are
    # (see member()), for heldout8, unseen by every earlier split (1-2400 unchanged).
    # 2801-3200: a mixed pool (version 3.0), retirement and termination members in turn (see member()), for the
    # member-status split, unseen by every earlier split (1-2800 unchanged).
    ap.add_argument("--members", type=int, default=3200)
    ap.add_argument("--out", required=True)
    a = ap.parse_args()
    rng = random.Random(a.seed)
    members = [member(rng, i) for i in range(1, a.members + 1)]
    rows = {m["member_no"]: y for m in members if (y := year_end(a.seed, m))}
    payroll = {"_fictional": "FICTIONAL: invented payroll figures for the invented members; no real person or employer.",
               "year": YEAR_END, "last_pay": LAST_PAY, "members": rows}
    register = {"_fictional": "FICTIONAL: invented benefit records for the invented members; no real person.",
                "members": {m["member_no"]: r for m in members if (r := benefit_records(a.seed, m))}}
    with open(a.out, "w", encoding="utf-8") as f:
        json.dump({"_fictional": "Invented members; no real person.", "seed": a.seed, "members": members,
                   "payroll_year_end": payroll, "benefit_records": register}, f, ensure_ascii=False, indent=1)


if __name__ == "__main__":
    main()
