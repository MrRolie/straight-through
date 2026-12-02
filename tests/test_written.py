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
        # a day near a month alone, on either side, with any word or mark between
        ("I would like to retire on the 15th in Jul 2027.", "2027-07-01", "a day behind 'in'"),
        ("I would like to retire on the 15th in Jul. 2027.", "2027-07-01", "a day behind 'in'"),
        ("I would like to retire on the 15th in July 2027.", "2027-07-01", "a day behind 'in'"),
        ("I would like to retire on the 15th of this July 2027.", "2027-07-01", "a day behind 'this'"),
        ("I would like to retire on the 15th in July two thousand twenty-seven.", "2027-07-01", "a day behind 'in'"),
        ("I'd retire the 15th: Jul 2027.", "2027-07-01", "a day behind a colon"),
        ("Please start in Sep. 2027, on the 15th.", "2027-09-01", "a day after the year"),
        ("Please start in Sept 2027, on the 15th.", "2027-09-01", "a day after the year"),
        ("Please start in July 2027, on the 15th.", "2027-07-01", "a day after the year"),
        ("My final day on the job was the first Saturday of August 2026.", "2026-08-01", "a weekday: computed"),
        ("I would like to retire in mid-July 2027.", "2027-07-01", "the middle of the month"),
        ("I would like to retire at the end of Dec 2027.", "2027-12-01", "the end of the month"),
        ("My last day is the last day of July 2027.", "2027-07-01", "the last day of the month"),
        ("I want my pension to start after Aug. 2027.", "2027-08-01", "a bound, not a date"),
        ("I want my pension to start no earlier than July 2027.", "2027-07-01", "a bound, not a date"),
        ("I would like to retire sometime in July or August 2027.", "2027-08-01", "another month before it"),
        ("I would like to retire between July and September 2027.", "2027-09-01", "another month before it"),
        ("Any month from June to Aug 2027 would suit me.", "2027-08-01", "another month before it"),
        # words beside a slash date that are not its gloss
        ("Retirement 08/01/2027\nSpouse born August 1", "2027-08-01", "a line break is not a gloss's gap"),
        ("Retirement date 08/01/2027\nAugust 1 is my birthday", "2027-08-01", "a line break is not a gloss's gap"),
        ("Retire 08/01/2027, not August 1.", "2027-08-01", "a negated gloss"),
        ("Retire 08/01/2027 or August 1, whichever is earlier", "2027-08-01", "an alternative, not a gloss"),
        ("Retirement 08/01/2027 (born August 1)", "2027-08-01", "another date, not a gloss"),
        ("Retire 08/01/2027 (August 1, two thousand twenty-six)", "2027-08-01", "a gloss of another year in words"),
        ("Retire 08/01/2027 (August 1, 2026).", "2027-08-01", "a gloss of another year in figures"),
        ("Retire on August 1, 08/01/2027, January 8.", "2027-08-01", "glosses of both readings"),
        ("Retire 08/01/2027 (September 1).", "2027-01-08", "a gloss of a third date"),
        ("Retire 08/01/2027 (3) August 1", "2027-08-01", "figures between"),
        ("Retire 08/01/2027. August 1.", "2027-08-01", "a sentence end between"),
        ("Retire 08/01/2027 which is my birthday August 1", "2027-08-01", "too many words between"),
        ("Retire 08/01/2027, that is, namely, August 1", "2027-08-01", "too many words between, all links"),
        # only linking words may stand between a slash date and its gloss
        ("Retire 08/01/2027 vs August 1", "2027-08-01", "not a link: vs"),
        ("Retire 08/01/2027 (anniversary August 1)", "2027-08-01", "not a link: anniversary"),
        ("Retire 08/01/2027, never August 1", "2027-08-01", "not a link: never"),
        ("Retire 08/01/2027 unless August 1", "2027-08-01", "not a link: unless"),
        ("Retire 08/01/2027 — wife's birthday August 1", "2027-08-01", "not a link: wife's birthday"),
        ("Retire 08/01/2027 and August 1 is my birthday", "2027-08-01", "not a link: and"),
        ("Retire 08/01/2027, and August 1 for my spouse", "2027-08-01", "not a link: and"),
        ("Not August 1, 08/01/2027.", "2027-08-01", "a negated gloss before the figures"),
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
        # un jour près d'un mois seul, de chaque côté
        ("Retraite le 15 en juil. 2027.", "2027-07-01", "un jour derrière « en »"),
        ("Retraite en juil. 2027, le 15.", "2027-07-01", "un jour après l'année"),
        ("Retraite le quinze en juillet deux mille vingt-sept.", "2027-07-01", "un jour en lettres derrière « en »"),
        ("Retraite en juillet deux mille vingt-sept, le quinze.", "2027-07-01", "un jour en lettres après l'année"),
        ("Retraite le 15è juil. 2027.", "2027-07-01", "15è"),
        ("Retraite le vingt et unième juil. 2027.", "2027-07-01", "un ordinal en -ième"),
        ("Retraite le trente-et-unième juillet 2027.", "2027-07-01", "un ordinal en -ième"),
        ("Retraite le 15. juillet 2027.", "2027-07-01", "un point entre le jour et le mois"),
        ("Retraite en juillet 2027, le 15.", "2027-07-01", "un jour après l'année"),
        ("Mon dernier jour au travail a été le premier vendredi de juillet 2026.", "2026-07-01",
         "un jour de semaine : une date calculée"),
        ("Retraite à la mi-juillet 2027.", "2027-07-01", "le milieu du mois"),
        ("Retraite à la fin de juil. 2027.", "2027-07-01", "la fin du mois"),
        ("Je partirai en juillet ou en août 2027.", "2027-08-01", "un autre mois avant"),
        # des mots près d'une date en chiffres qui n'en sont pas la glose
        ("Retraite le 08/01/2027, pas le 1er août.", "2027-08-01", "une glose niée"),
        ("Retraite le 08/01/2027 (anniversaire le 1er août)", "2027-08-01", "pas un mot de liaison : anniversaire"),
    ],
}

# Requests whose text names more than one date that could be the start: a person confirms which.
# (text, the start date read, the request's day)
TWO_STARTS = [
    ("I am torn between Jul 1st, 2027 and 1 December 2027; either date would suit me.", "2027-07-01", "2026-12-01"),
    ("Please make it 1 September 2027.\n\n> Your pension could start on 1 August 2027.", "2027-09-01", "2026-12-01"),
    ("I want to retire on 15 September 2027. My spouse retires on 1 August 2027.", "2027-08-01", "2026-12-01"),
    ("I first pencilled in Aug 1st, 2027, but please make it 1 July 2027 instead.", "2027-07-01", "2026-12-01"),
    ("Je souhaite prendre ma retraite le 1er juil. 2027 ou le premier août deux mille vingt-sept.", "2027-07-01",
     "2026-12-01"),
    # two candidates sharing one year: the first names no year of its own
    ("I am torn between 1 July and 1 December 2027.", "2027-12-01", "2026-12-01"),
    ("Please start either July 1st or August 1st, 2027.", "2027-08-01", "2026-12-01"),
    ("Je souhaite partir le 1er juillet ou le 1er août 2027.", "2027-08-01", "2026-12-01"),
    ("Please start on the 1st of July or the 1st of August 2027.", "2027-08-01", "2026-12-01"),
    # a second start that the date check itself would refuse as a date: still a candidate
    ("I'd like to retire on 1 July 2027 or December 2027.", "2027-07-01", "2026-12-02"),
    ("I'd like to retire on Jul 1st, 2027 or Dec 2027, whichever suits.", "2027-07-01", "2026-12-02"),
    ("Retraite le 1er juillet 2027 ou décembre 2027.", "2027-07-01", "2026-12-02"),
    ("Either July 2027 or December 2027 would suit me.", "2027-07-01", "2026-12-02"),
    ("July 2027 or July 2028 would suit me.", "2027-07-01", "2026-12-02"),
    ("I'd like to retire on 1 July 2027 or 01/12/2027.", "2027-07-01", "2026-12-02"),
    ("I'd like to retire on 1 July 2027, or after December 2027 if that is better.", "2027-07-01", "2026-12-02"),
]
# A start date with an alternative beside it that is not written as a date: a person confirms which.
ALTERNATIVES = [
    ("I'd like to retire on 1 July 2027 or a month later.", "2027-07-01"),
    ("I'd like to retire on 1 July 2027, or the month after.", "2027-07-01"),
    ("Start my pension in July 2027 or in the autumn.", "2027-07-01"),
    ("I'd like to retire in July 2027 or September.", "2027-07-01"),
    ("I'd like to retire on 1 July 2027 (or December if July is too soon).", "2027-07-01"),
    ("I'd like to retire on 1 July 2027 or on my 62nd birthday.", "2027-07-01"),
    ("I'd like to retire on 1 July 2027 or 2028.", "2027-07-01"),
    ("Je souhaite partir le 1er juillet 2027 ou en septembre.", "2027-07-01"),
    ("Je souhaite partir soit le 1er juillet 2027, soit un mois plus tard.", "2027-07-01"),
    ("Either 1 July 2027 or a year later would suit me.", "2027-07-01"),
    ("Please start on 1 July 2027, or instead in the spring.", "2027-07-01"),
    ("Je préfère le 1er juillet 2027, ou plutôt l'automne.", "2027-07-01"),
    # the other option first, the start date after "or": the start is the second of two options
    ("As soon as possible, or 1 July 2027 at the latest.", "2027-07-01"),
    ("I'd like to retire next spring, or on 1 July 2027.", "2027-07-01"),
    ("Next spring would be ideal, or 1 July 2027.", "2027-07-01"),
    ("Je souhaite partir à mes 62 ans, ou le 1er juillet 2027.", "2027-07-01"),
    ("Au printemps, ou sinon le 1er juillet 2027.", "2027-07-01"),
    ("A month after my birthday, or else 1 July 2027.", "2027-07-01"),
    ("Please start in 2028, or rather on 1 July 2027.", "2027-07-01"),
    ("At 62, or alternatively 1 July 2027.", "2027-07-01"),
    ("In six months or 1 July 2027, whichever comes first.", "2027-07-01"),
    ("Dans six mois, ou le 1er juillet 2027.", "2027-07-01"),
    ("Right after my last day, otherwise 1 July 2027.", "2027-07-01"),
    ("Start me at 62 or 1 July 2027.", "2027-07-01"),
]
# One start date with "or" or "soit" in the message, no alternative to it: not referred by that rule.
NO_ALTERNATIVE = [
    ("Je souhaite prendre ma retraite le 1er juillet 2027, soit dans sept mois.", "2027-07-01"),
    ("Please start my pension on 1 July 2027. Call or write if anything is missing.", "2027-07-01"),
    ("Please start my pension on 1 July 2027. I have no spouse or children.", "2027-07-01"),
    # "rather" or "plutôt" on the start date itself is no alternative to it
    ("I would rather retire on 1 July 2027.", "2027-07-01"),
    ("Je préfère partir plutôt le 1er juillet 2027.", "2027-07-01"),
    # "sept" before a month or a period is the number seven, not September
    ("Je souhaite partir le 1er juillet 2027. Je suis né le sept août 1969.", "2027-07-01"),
    # "rather ... than": the member chooses the start date
    ("I would rather retire on 1 July 2027 than in 2028.", "2027-07-01"),
    ("Rather 1 July 2027 than a year later.", "2027-07-01"),
]
# A month named besides the start date with no day or year of its own: another option, or the date the member
# now wants. A person confirms which.
BARE_MONTH = [
    ("I'd like to retire on 1 July 2027 or, if that is too soon, September.", "2027-07-01"),
    ("Je souhaite partir le 1er juillet 2027 ou, si c'est trop tôt, en septembre.", "2027-07-01"),
    ("I'd like to retire on 1 July 2027, possibly September.", "2027-07-01"),
    ("I'd like to retire on 1 July 2027 if possible, if not then September.", "2027-07-01"),
    ("I'd like to retire on 1 July 2027, though August would also work.", "2027-07-01"),
    ("I'd like to retire on 1 July 2027. August is also fine.", "2027-07-01"),
    ("I'd like to retire on 1 July 2027.\nAlternatively: September.", "2027-07-01"),
    ("Je souhaite partir le 1er juillet 2027, voire en septembre.", "2027-07-01"),
    ("Je souhaite partir le 1er juillet 2027, éventuellement en septembre.", "2027-07-01"),
    ("Je souhaite partir le 1er juillet 2027, à défaut en août.", "2027-07-01"),
    ("I'd like to retire on 1 July 2027 / September.", "2027-07-01"),
    ("I'd like to retire on 1 July 2027 - September works too.", "2027-07-01"),
    # a start date the member withdrew for another month
    ("1 July 2027 is possible, but if you can, I'd prefer September.", "2027-07-01"),
    ("Please cancel 1 July 2027; I now want September.", "2027-07-01"),
    ("Not 1 July 2027 as I said before: make it September.", "2027-07-01"),
]
# One start date with birth dates and a gloss beside it: no second start.
ONE_START = [
    ("I would like to retire on Jul 1st, 2027. Date of birth: Aug 7th, 1965. I am married to Sam Morin, born "
     "the 2nd of December 1969.", "2027-07-01", "2026-12-01"),
    ("Je souhaite prendre ma retraite le 10/01/2027, soit le 1er octobre. Date de naissance : 16 avr. 1971.",
     "2027-10-01", "2026-12-01"),
    ("Please start paying my retirement pension from the first of November, two thousand twenty-seven.",
     "2027-11-01", "2026-12-01"),
    ("Retraite le vingt-quatre août 2027. Date de naissance : vingt-sept juin dix-neuf cent soixante-quatre.",
     "2027-08-24", "2026-12-01"),
    ("Je compte partir au début de juin 2027.\n\nDate : mar. 10 nov. 2026 à 09 h 12", "2027-06-01", "2026-12-01"),
]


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


class TwoStartDates(unittest.TestCase):
    """A request naming two dates after its own day that could be the start goes to a person (plan 8.1)."""

    def test_two_starts_found(self):
        for text, iso, day in TWO_STARTS:
            with self.subTest(text=text):
                self.assertTrue(calc.other_start_dates(text, iso, calc.date.fromisoformat(day)))

    def test_a_day_with_no_year_is_caught_only_by_its_part(self):
        text, iso, day = "I am torn between 1 July and 1 December 2027.", "2027-12-01", "2026-12-01"
        self.assertTrue(calc.other_start_dates(text, iso, calc.date.fromisoformat(day)))
        with mock.patch.object(calc, "yearless_days", lambda toks, months: []):
            self.assertEqual(calc.other_start_dates(text, iso, calc.date.fromisoformat(day)), [])

    def test_collected_more_loosely_than_written(self):
        """A second start is collected even in a form the date check refuses as a date: here "December 2027" with
        another month near it. The rule refers on doubt."""
        text, iso, day = "I'd like to retire on 1 July 2027 or December 2027.", "2027-07-01", "2026-12-02"
        self.assertFalse(calc.written(text, "2027-12-01"))
        self.assertIn("2027-12-01", calc.other_start_dates(text, iso, calc.date.fromisoformat(day)))

    def test_an_alternative_routes(self):
        for text, iso in ALTERNATIVES:
            fields = {"request_type": "retirement", "requested_retirement_date": iso}
            _, reasons, _ = calc.assess(fields, None, calc.date(2026, 12, 2), "email", None, text, (), text)
            with self.subTest(text=text):
                self.assertTrue(any("a person confirms which" in r for r in reasons), reasons)

    def test_no_alternative_alone(self):
        for text, iso in NO_ALTERNATIVE:
            fields = {"request_type": "retirement", "requested_retirement_date": iso}
            _, reasons, _ = calc.assess(fields, None, calc.date(2026, 12, 2), "email", None, text, (), text)
            with self.subTest(text=text):
                self.assertFalse(any("a person confirms which" in r for r in reasons), reasons)

    def test_a_bare_month_routes(self):
        for text, iso in BARE_MONTH:
            fields = {"request_type": "retirement", "requested_retirement_date": iso}
            _, reasons, _ = calc.assess(fields, None, calc.date(2026, 12, 2), "email", None, text, (), text)
            with self.subTest(text=text):
                self.assertTrue(any("a person confirms which" in r for r in reasons), reasons)

    def test_the_bare_month_part_alone(self):
        text = "I'd like to retire on 1 July 2027, possibly September."
        self.assertEqual(calc.bare_months(text, "2027-07-01"), ["september"])
        self.assertEqual(calc.bare_months("Retire in July 2027. Born 7 August 1965.", "2027-07-01"), [])

    def test_the_alternative_part_alone(self):
        text = "I'd like to retire on 1 July 2027 or a month later."
        self.assertTrue(calc.start_alternatives(text))
        with mock.patch.object(calc, "ALTERNATIVE_WORDS", set()):
            self.assertEqual(calc.start_alternatives(text), [])

    def test_one_start_alone(self):
        for text, iso, day in ONE_START:
            with self.subTest(text=text):
                self.assertEqual(calc.other_start_dates(text, iso, calc.date.fromisoformat(day)), [])

    def test_the_rule_routes(self):
        text, iso, day = TWO_STARTS[0]
        fields = {"request_type": "retirement", "requested_retirement_date": iso}
        _, reasons, _ = calc.assess(fields, None, calc.date.fromisoformat(day), "email", None, text, (), text)
        self.assertTrue(any("more than one date that could be the start" in r for r in reasons), reasons)
        text, iso, day = ONE_START[0]
        fields = {"request_type": "retirement", "requested_retirement_date": iso}
        _, reasons, _ = calc.assess(fields, None, calc.date.fromisoformat(day), "email", None, text, (), text)
        self.assertFalse(any("could be the start" in r for r in reasons), reasons)

    def test_a_date_only_in_a_quote_is_not_the_members(self):
        """Dates are looked for in the member's own words: a date found only in quoted lines is not written by the
        member."""
        for text in ("Yes, please go ahead.\n\n> Your pension could start on 1 August 2027.",
                     "Yes, please go ahead.\n\nOn Mon, Nov 30, 2026, the plan's desk wrote:\n> Your pension could start "
                     "on 1 August 2027."):
            fields = {"request_type": "retirement", "requested_retirement_date": "2027-08-01"}
            _, reasons, _ = calc.assess(fields, None, calc.date(2026, 12, 1), "email", None, text, (), text)
            with self.subTest(text=text):
                self.assertTrue(any("retirement date read (2027-08-01) is not written" in r for r in reasons), reasons)
        text = "Please start my pension on 1 August 2027.\n\n> Your pension could start on 1 August 2027."
        fields = {"request_type": "retirement", "requested_retirement_date": "2027-08-01"}
        _, reasons, _ = calc.assess(fields, None, calc.date(2026, 12, 1), "email", None, text, (), text)
        self.assertFalse(any("is not written" in r or "could be the start" in r for r in reasons), reasons)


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


def _both_glossed(g, day_first, month_first, _pick=getattr(calc, "pick_reading", None)):
    both = [r for r in (day_first, month_first) if r in g]
    return both if len(both) == 2 else _pick(g, day_first, month_first)


def _third_ignored(g, day_first, month_first, _pick=getattr(calc, "pick_reading", None)):
    return _pick({r for r in g if r in (day_first, month_first)}, day_first, month_first)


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
    ("a gloss anywhere in the text", {"GLOSS_GAP": 1000, "links_only": lambda between: True},
     ("Start date 08/01/2027. My birthday is August 1st.", "2027-08-01")),
    ("a slash date read both ways", {"slash_readings": _both_readings},
     ("I would like to retire on 08/01/2027.", "2027-08-01")),
    ("a month alone even after a day", {"is_day_like": lambda w: False},
     ("Start: the fifteenth day of the month of July 2027.", "2027-07-01")),
    ("a look back of one word only", {"BETWEEN_DAY_AND_MONTH": set()},
     ("Start: the fifteenth day of the month of July 2027.", "2027-07-01")),
    # each part of the month-alone rule and of the gloss rule on its own
    ("no look back", {"lookback_ok": lambda toks, i: True},
     ("Start: the fifteenth day of the month of July 2027.", "2027-07-01")),
    ("no day window", {"window_ok": lambda toks, i, e: True},
     ("Please start in Sep. 2027, on the 15th.", "2027-09-01")),
    ("another month before a month alone ignored", {"OTHER_MONTH_WORDS": set()},
     ("I would like to retire sometime in July or August 2027.", "2027-08-01")),
    ("no weekday or qualifier before a month alone", {"NOT_THE_FIRST": set()},
     ("Mon dernier jour au travail a été le premier vendredi de juillet 2026.", "2026-07-01")),
    ("any word in a gloss's gap", {"links_only": lambda between: True},
     ("Retire 08/01/2027 vs August 1", "2027-08-01")),
    ("a longer gloss gap", {"GLOSS_GAP": 10},
     ("Retire 08/01/2027, that is, namely, August 1", "2027-08-01")),
    ("a line break in a gloss's gap", {"line_break_between": lambda t, a, b: False},
     ("Retirement date 08/01/2027\nAugust 1 is my birthday", "2027-08-01")),
    ("a negated gloss before the figures", {"NOT_A_GLOSS": set()},
     ("Not August 1, 08/01/2027.", "2027-08-01")),
    ("a gloss's year unchecked", {"gloss_year": lambda toks, k: None},
     ("Retire 08/01/2027 (August 1, 2026).", "2027-08-01")),
    ("glosses of both readings accept both", {"pick_reading": _both_glossed},
     ("Retire on August 1, 08/01/2027, January 8.", "2027-08-01")),
    ("a gloss of a third date ignored", {"pick_reading": _third_ignored},
     ("Retire 08/01/2027 (September 1).", "2027-01-08")),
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
