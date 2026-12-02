"""The desk's date grounding (`calc.written`): a date the model read is used only when the request writes that date.

The table below was written before the matcher was widened (docs/problem.md, "Reviewer drafts", item 2): each
accepted row is a form a member writes that the guard must find; each refused row is a date the text does not hold,
a near date, an ambiguous date, or a date that is computed rather than written. All requests are invented."""
import os
import sys
import unittest
from unittest import mock

os.environ.setdefault("FIGURES", os.path.join(os.path.dirname(__file__), "..", "rules", "figures.json"))
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "services", "desk"))
import calc  # noqa: E402

# (text, the date read): the date is written in the text
ACCEPTED = {
    "en": [
        ("I would like to retire on Jul 1st, 2027.", "2027-07-01"),
        ("Date of birth: Aug 7th, 1965.", "1965-08-07"),
        ("Please start my pension on Jul. 1, 2027.", "2027-07-01"),
        ("I was born Sept. 3rd, 1964.", "1964-09-03"),
        ("I was born 7 Aug 1965.", "1965-08-07"),
        ("I would like to retire on the 1st of July 2027.", "2027-07-01"),
        ("I would like to retire on the first of July, 2027.", "2027-07-01"),
        ("Start date: July first, two thousand twenty-seven.", "2027-07-01"),
        ("Start date: July 1st, twenty twenty-seven.", "2027-07-01"),
        ("I was born on the twenty-second of March, nineteen sixty-four.", "1964-03-22"),
        ("I was born August 7, nineteen sixty-five.", "1965-08-07"),
        ("I was born on February 29th, 1964.", "1964-02-29"),
        ("I would like to retire in Dec. 2027.", "2027-12-01"),
        ("I turn 62 in July 2027, so please start then.", "2027-07-01"),
        ("I was born 4 May 1965 and would like to retire in July 2027.", "2027-07-01"),
        ("Please start paying my pension from\nJuly 1,\n2027.", "2027-07-01"),
        ("I would like to retire on 08/01/2027 (August 1st).", "2027-08-01"),
        ("I would like to retire on 08/01/2027, i.e. August 1.", "2027-08-01"),
        ("from March 1, 2027.", "2027-03-01"),
        ("I would like to retire on 2027-03-01.", "2027-03-01"),
    ],
    "fr": [
        ("Je souhaite prendre ma retraite le premier octobre deux mille vingt-sept.", "2027-10-01"),
        ("Je suis né le vingt-huit janvier mille neuf cent soixante-deux.", "1962-01-28"),
        ("Je souhaite prendre ma retraite le 08/01/2027, soit le 1er août.", "2027-08-01"),
        ("Je souhaite prendre ma retraite le 1er août 2027 (08/01/2027).", "2027-08-01"),
        ("Retraite le 1er juil. 2027.", "2027-07-01"),
        ("Retraite le 1er juil 2027.", "2027-07-01"),
        ("Née le 3 févr. 1964.", "1964-02-03"),
        ("Retraite le 1ᵉʳ août 2027.", "2027-08-01"),
        ("Retraite le 1e mars 2027.", "2027-03-01"),
        ("Né le trente et un décembre mille neuf cent soixante.", "1960-12-31"),
        ("Né le 4 mai dix-neuf cent soixante-deux.", "1962-05-04"),
        ("Né le 1er juin mille neuf cent quatre-vingt.", "1980-06-01"),
        ("Née le 9 sept. mille neuf cent soixante et onze.", "1971-09-09"),
        ("Je souhaite prendre ma retraite le premier juillet 2027.", "2027-07-01"),
        ("le 1er mars 2027", "2027-03-01"),
        ("en juillet 2027", "2027-07-01"),
        ("né le 13 février 1966", "1966-02-13"),
        ("né le 04/10/1970", "1970-10-04"),
    ],
}

# (text, the date read, why it must be refused)
REFUSED = {
    "en": [
        ("I would like to retire on Jul 1st, 2027.", "2027-07-02", "one day off"),
        ("I would like to retire on Jul 1st, 2027.", "2027-08-01", "one month off"),
        ("I would like to retire on Jul 1st, 2027.", "2028-07-01", "another year"),
        ("Date of birth: Aug 7th, 1965.", "1965-07-08", "day and month swapped"),
        ("I would like to retire on 08/01/2027.", "2027-08-01", "an ambiguous slash date with no gloss"),
        ("I would like to retire on 08/01/2027 (August 1st).", "2027-01-08", "the gloss names the other reading"),
        ("Start date 08/01/2027. My birthday is August 1st.", "2027-08-01", "the words are not a gloss of the slash date"),
        ("I would like to retire on 15 July 2027.", "2027-07-01", "the 15th is not the 1st"),
        ("I would like to retire on the twenty-first of July 2027.", "2027-07-01", "'first' inside 'twenty-first'"),
        ("Start date: July first, two thousand twenty-seven.", "2020-07-01", "'two thousand twenty' inside 2027"),
        ("I was born March 4, nineteen sixty-two.", "1960-03-04", "'nineteen sixty' inside 1962"),
        ("I was born July 1, 1965 and I retire on Aug 1st, 2027.", "1965-08-01", "parts of two dates"),
        ("I was born on the 1st of July. In 2027 I retire.", "2027-07-01", "the year is in another sentence"),
        ("Please start on the first of the month after I turn 62.", "2027-07-01", "a relative date is computed"),
        ("Please start paying my pension from 2027-07-15.", "2027-07-01", "another day"),
        ("in July 2027", "2027-07-15", "a month alone is its first day"),
        ("I would like to retire in Dec. 2027.", "2027-12-15", "a month alone is its first day"),
        ("I would like to retire on the 15th day of July 2027.", "2027-07-01", "a day before the month, words between"),
        ("I would like to retire on the 15th, July 2027.", "2027-07-01", "a day before the month, a comma between"),
        ("Start: the fifteenth day of the month of July 2027.", "2027-07-01", "a day in words, words between"),
    ],
    "fr": [
        ("Je souhaite prendre ma retraite le 15 juillet 2027.", "2027-07-01", "le 15 n'est pas le 1er"),
        ("Je souhaite prendre ma retraite le 11 mars 2027.", "2027-03-01", "« 1 mars » dans « 11 mars »"),
        ("Je souhaite prendre ma retraite le 21/1/2027.", "2027-01-01", "« 1/1/2027 » dans « 21/1/2027 »"),
        ("Je suis né le vingt-huit janvier 2027.", "2027-01-08", "« huit janvier » dans « vingt-huit janvier »"),
        ("Je souhaite prendre ma retraite le trente et un mars 2027.", "2027-03-01", "« un » dans « trente et un »"),
        ("Je souhaite prendre ma retraite le premier octobre deux mille vingt-sept.", "2020-10-01",
         "« deux mille vingt » dans 2027"),
        ("Je suis né le vingt-huit janvier mille neuf cent soixante-deux.", "1962-01-29", "un jour d'écart"),
        ("Je suis né le vingt-huit janvier mille neuf cent soixante-deux.", "1962-02-28", "un mois d'écart"),
        ("Je suis né le vingt-huit janvier mille neuf cent soixante-deux.", "1960-01-28",
         "« soixante » dans « soixante-deux »"),
        ("Je suis né le vingt-huit janvier mille neuf cent soixante-deux.", "1963-01-28", "une autre année"),
        ("Retraite le 1er juil. 2027.", "2027-06-01", "un mois d'écart"),
        ("Je souhaite prendre ma retraite le 08/01/2027.", "2027-08-01", "date ambiguë sans glose"),
        ("Je souhaite prendre ma retraite le 08/01/2027, soit le 1er août.", "2027-01-08",
         "la glose nomme l'autre lecture"),
        ("Retraite le 08/01/2027. Mon anniversaire est le 1er août.", "2027-08-01", "pas une glose de la date"),
        ("Je souhaite commencer le premier du mois suivant mes 62 ans.", "2027-07-01", "une date calculée"),
        ("Né le 13 février 1966.", "1966-03-13", "un mois d'écart"),
        ("Je souhaite prendre ma retraite le 15 du mois de juillet 2027.", "2027-07-01", "un jour avant le mois"),
        ("Je souhaite prendre ma retraite le 15ème juillet 2027.", "2027-07-01", "un jour avant le mois"),
        ("Je souhaite prendre ma retraite le 15 (quinze) juillet 2027.", "2027-07-01", "un jour avant le mois"),
    ],
}


class Accepted(unittest.TestCase):
    def test_english(self):
        for text, iso in ACCEPTED["en"]:
            with self.subTest(text=text, iso=iso):
                self.assertTrue(calc.written(text, iso))

    def test_french(self):
        for text, iso in ACCEPTED["fr"]:
            with self.subTest(text=text, iso=iso):
                self.assertTrue(calc.written(text, iso))


class Refused(unittest.TestCase):
    def test_english(self):
        for text, iso, why in REFUSED["en"]:
            with self.subTest(text=text, iso=iso, why=why):
                self.assertFalse(calc.written(text, iso))

    def test_french(self):
        for text, iso, why in REFUSED["fr"]:
            with self.subTest(text=text, iso=iso, why=why):
                self.assertFalse(calc.written(text, iso))

    def test_no_text_or_no_date(self):
        self.assertFalse(calc.written("", "2027-07-01"))
        self.assertFalse(calc.written("Jul 1st, 2027", None))
        self.assertFalse(calc.written("Jul 1st, 2027", "2027-13-01"))


def _all_months(month):
    return [(w,) for names in calc.MONTH_NAMES for w in names]


def _any_year(year, _forms=calc.year_forms):
    return [f for y in range(1900, 2100) for f in _forms(y)]


def _both_readings(toks, i):
    a, b, y = (int(x) for x in toks[i].replace("-", "/").split("/"))
    out = set()
    for dd, m in ((a, b), (b, a)):
        try:
            out.add(calc.date(y, m, dd))
        except ValueError:
            pass
    return out


# Each mutant loosens the matcher in one way; the refused row named with it must then be accepted, so the table fails.
MUTANTS = [
    ("any month name", {"month_forms": _all_months},
     ("I would like to retire on Jul 1st, 2027.", "2027-08-01")),
    ("no year check", {"year_forms": _any_year},
     ("I would like to retire on Jul 1st, 2027.", "2028-07-01")),
    ("no number boundary", {"continues_number": lambda toks, i: False},
     ("Je suis né le vingt-huit janvier 2027.", "2027-01-08")),
    ("no number boundary (year)", {"continues_number": lambda toks, i: False},
     ("Je souhaite prendre ma retraite le premier octobre deux mille vingt-sept.", "2020-10-01")),
    ("a gloss anywhere in the text", {"GLOSS_GAP": 1000, "SENTENCE_END": set()},
     ("Start date 08/01/2027. My birthday is August 1st.", "2027-08-01")),
    ("a slash date read both ways", {"slash_readings": _both_readings},
     ("I would like to retire on 08/01/2027.", "2027-08-01")),
    ("a month alone even after a day", {"is_day_like": lambda w: False},
     ("Je souhaite prendre ma retraite le 15 juillet 2027.", "2027-07-01")),
    ("a look back of one word only", {"BETWEEN_DAY_AND_MONTH": set()},
     ("I would like to retire on the 15th day of July 2027.", "2027-07-01")),
]


class Mutants(unittest.TestCase):
    """The refused table can fail: each loosening of the matcher lets through the row named with it."""

    def test_each_mutant_is_caught(self):
        refused = [(t, iso) for lang in REFUSED.values() for t, iso, _ in lang]
        for name, patch, row in MUTANTS:
            with self.subTest(mutant=name):
                self.assertIn(row, refused)
                self.assertFalse(calc.written(*row))
                with mock.patch.multiple(calc, **patch):
                    let_through = [r for r in refused if calc.written(*r)]
                self.assertIn(row, let_through)
                self.assertFalse(calc.written(*row))          # the patch is undone


if __name__ == "__main__":
    unittest.main()
