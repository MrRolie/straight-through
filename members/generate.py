"""Seeded generator of FICTIONAL plan members and their retirement requests.

Every person here is invented. Names are drawn from short lists of common given
names and surnames, so a combination may match some real person by chance, but
none is chosen to.

Outputs (JSON): the members the old system is seeded with, and the requests that
arrive at the desk, each with the truth it was generated from (the label).
"""
import argparse
import json
import random
from datetime import date

GIVEN_F = ["Sophie", "Isabelle", "Nathalie", "Chantal", "Julie", "Martine", "Karen", "Linda", "Annie", "Josée"]
GIVEN_M = ["Daniel", "Michel", "Stéphane", "Luc", "Patrick", "Robert", "Alain", "Kevin", "Marc", "Denis"]
SURNAMES = ["Tremblay", "Gagnon", "Roy", "Côté", "Bouchard", "Gauthier", "Morin", "Lavoie", "Fortin",
            "Gagné", "Ouellet", "Pelletier", "Bélanger", "Lévesque", "Bergeron", "Leblanc", "Paquette",
            "Girard", "Simard", "Boucher", "Campbell", "MacDonald", "Wilson", "Murray"]
STREETS = ["rue des Érables", "avenue du Lac", "chemin de la Brume", "rue Principale", "boulevard des Pins"]
TOWNS = ["Val-Brume", "Saint-Héron", "Lac-aux-Outardes-Nord", "Mont-Sauvin"]


def member(rng, n):
    """Members 1-300 are drawn exactly as before (every earlier split used them). Members from 301 on are a pool
    for termination requests and differ by design: some joined recently (short service), and many have a last day
    of employment on record in 2026."""
    female = rng.random() < 0.5
    given = rng.choice(GIVEN_F if female else GIVEN_M)
    surname = rng.choice(SURNAMES)
    dob = date(rng.randint(1960, 1976), rng.randint(1, 12), rng.randint(1, 28))
    join_age = rng.randint(22, 45)
    joined = date(dob.year + join_age, rng.randint(1, 12), 1)
    if n > 300 and rng.random() < 0.2:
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
    if n > 300 and rng.random() < 0.75:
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


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--seed", type=int, default=20261125)
    # 300: the first 200 are the members every split up to heldout6 drew from (the generator draws them in
    # order, so they are unchanged); 201-300 were added for heldout7, whose members no earlier split has seen.
    # 301-400: the termination pool (see member()); no split before the termination splits drew from it.
    # 401-500: a second termination pool, drawn the same way, for term_heldout2 (1-400 are unchanged).
    ap.add_argument("--members", type=int, default=500)
    ap.add_argument("--out", required=True)
    a = ap.parse_args()
    rng = random.Random(a.seed)
    members = [member(rng, i) for i in range(1, a.members + 1)]
    with open(a.out, "w", encoding="utf-8") as f:
        json.dump({"_fictional": "Invented members; no real person.", "seed": a.seed, "members": members},
                  f, ensure_ascii=False, indent=1)


if __name__ == "__main__":
    main()
