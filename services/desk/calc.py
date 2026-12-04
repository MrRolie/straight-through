"""Retirement pension calculation and rule checks for the FICTIONAL plan.

Each rule cites its source: the plan text (plan/plan-text.md, fictional, the project's
text, the author choosing among its options), the Supplemental Pension Plans Act (CQLR c R-15.1), or the Income Tax
Regulations. Public figures come from rules/figures.json (CRA, cited there).

`assess` returns the route and every reason. The model's own view of the request
never routes it: only facts checked against the plan's record and the plan's rules.
"""
import json
import os
import re
import unicodedata

import election
import readings
import recompute
import second
import statutes
import straight
import termination
from datetime import date, timedelta
from decimal import Decimal
from fractions import Fraction

FIGURES = json.load(open(os.environ.get("FIGURES", "/rules/figures.json")))
REDUCTION_PER_MONTH = 0.0025          # plan 5.3; harness/mutated.py changes it to show the legal checks failing


def d(s):
    try:
        return date.fromisoformat(s) if s else None
    except ValueError:
        return None


def months_between(a, b):
    """Complete months from a to b (statutes.months_between: complete on the end month's last day when the start
    day does not exist in it)."""
    return statutes.months_between(a, b)


def birthday(dob, years):
    """The day the member reaches `years` of age (29 February: 28 February in a common year, kept as drafted by the author's choice of 2026-11-25)."""
    return statutes.anniversary(dob, years)


def points_date(dob, joined, start, points_years=85):
    """Plan 2.6, 5.3: the first day on which age plus credited service, both in complete months, reaches
    `points_years` years, counted as if the member stayed in service. Both counts step on a known day of the
    month, so a day-by-day search from `start` is exact."""
    target, t = points_years * 12, start
    while months_between(dob, t) + months_between(joined, t) < target:
        t += timedelta(days=1)
    return t


def first_of_month_after(a, months=0):
    y, m = divmod(a.month - 1 + months + 1, 12)
    return date(a.year + y, m + 1, 1)


def norm(s):
    s = unicodedata.normalize("NFKD", s or "").encode("ascii", "ignore").decode()
    return " ".join(s.upper().replace("-", " ").replace("'", " ").split())


# ---------- the date grounding: is a date the model read written in the request? ----------
# The guard keeps an invented or misread date from reaching a statement or an amount, so it accepts a date only when
# one unbroken run of the text's words names that exact day, month and year, and nothing next to that run continues
# its number ("huit janvier" inside "vingt-huit janvier", "deux mille vingt" inside "deux mille vingt-sept").
# A month with a year and no day is its first day (plan 8.2). A slash date is read day first; it is read month first
# only when words right next to it name that reading ("08/01/2027, soit le 1er août"). A relative date ("the first
# of the month after I turn 62") is computed, not written, and is never found. tests/test_written.py holds the table.

# Each month as members write it, English and French, full or abbreviated (with or without a period).
MONTH_NAMES = [("january", "jan", "janvier", "janv"), ("february", "feb", "février", "févr", "fév"),
               ("march", "mar", "mars"), ("april", "apr", "avril", "avr"), ("may", "mai"), ("june", "jun", "juin"),
               ("july", "jul", "juillet", "juil", "juill"), ("august", "aug", "août"),
               ("september", "sep", "sept", "septembre"), ("october", "oct", "octobre"),
               ("november", "nov", "novembre"), ("december", "dec", "décembre", "déc")]
MONTH_ABBREVIATIONS = {"jan", "janv", "feb", "févr", "fév", "mar", "apr", "avr", "jun", "jul", "juil", "juill", "aug",
                       "sep", "sept", "oct", "nov", "dec", "déc"}
DAY_SUFFIXES = ("st", "nd", "rd", "th", "e", "er")       # 1st, 2nd, 3rd, 4th; 1er, 2e
EN_UNITS = ["", "one", "two", "three", "four", "five", "six", "seven", "eight", "nine", "ten", "eleven", "twelve",
            "thirteen", "fourteen", "fifteen", "sixteen", "seventeen", "eighteen", "nineteen"]
EN_TENS = {2: "twenty", 3: "thirty", 4: "forty", 5: "fifty", 6: "sixty", 7: "seventy", 8: "eighty", 9: "ninety"}
EN_ORDINALS = ["", "first", "second", "third", "fourth", "fifth", "sixth", "seventh", "eighth", "ninth", "tenth",
               "eleventh", "twelfth", "thirteenth", "fourteenth", "fifteenth", "sixteenth", "seventeenth",
               "eighteenth", "nineteenth"]
EN_TENS_ORDINALS = {2: "twentieth", 3: "thirtieth"}
FR_UNITS = ["", "un", "deux", "trois", "quatre", "cinq", "six", "sept", "huit", "neuf", "dix", "onze", "douze",
            "treize", "quatorze", "quinze", "seize", "dix sept", "dix huit", "dix neuf"]
FR_TENS = {2: "vingt", 3: "trente", 4: "quarante", 5: "cinquante", 6: "soixante"}
GLOSS_GAP = 3                     # words or marks allowed between a slash date and the words that gloss it
SENTENCE_END = {".", ";", ":", "!", "?"}
TOKEN = re.compile(r"(?<![\d/-])(?:\d{4}-\d{2}-\d{2}|\d{1,2}/\d{1,2}/\d{4}|\d{2}-\d{2}-\d{4})(?![\d/-])"
                   r"|\d+(?:st|nd|rd|th|er|e)\b|\d+|[^\W\d_]+|[.,;:!?()]")


def en_number(n):
    """1 to 99 in English words, as tuples of words (a hyphen splits words: "twenty-seven" is twenty, seven)."""
    if n < 20:
        return [(EN_UNITS[n],)]
    t, u = divmod(n, 10)
    return [(EN_TENS[t],) + ((EN_UNITS[u],) if u else ())]


def en_ordinal(n):
    if n < 20:
        return [(EN_ORDINALS[n],)]
    t, u = divmod(n, 10)
    return [(EN_TENS[t], EN_ORDINALS[u])] if u else [(EN_TENS_ORDINALS.get(t, EN_TENS[t] + "ieth"),)]


def fr_number(n):
    """1 to 99 in French words, each spelling in use (vingt et un or vingt-et-un, quatre-vingt or quatre-vingts)."""
    if n < 20:
        return [tuple(FR_UNITS[n].split())]
    t, u = divmod(n, 10)
    if t in FR_TENS:
        if u == 0:
            return [(FR_TENS[t],)]
        return [(FR_TENS[t], "et", "un"), (FR_TENS[t], "un")] if u == 1 else [(FR_TENS[t],) + w for w in fr_number(u)]
    if t == 7:                                                   # soixante-dix to soixante-dix-neuf
        return [("soixante", "et", "onze")] * (u == 1) + [("soixante",) + w for w in fr_number(10 + u)]
    if n == 80:
        return [("quatre", "vingts"), ("quatre", "vingt")]
    return [("quatre", "vingt") + w for w in fr_number(n - 80)]


NUMBER_WORDS = ({w for n in range(1, 100) for f in en_number(n) + fr_number(n) for w in f}
                | {w for n in range(1, 32) for f in en_ordinal(n) for w in f}
                | {"hundred", "thousand", "cent", "cents", "mille", "mil", "premier", "première"})


def day_forms(day):
    """The day as members write it: 1, 01, 1st, 1er, first, one, premier; in words for every day."""
    forms = [(str(day),), (f"{day:02d}",)] + [(f"{day}{s}",) for s in DAY_SUFFIXES]
    forms += en_number(day) + en_ordinal(day) + ([("premier",)] if day == 1 else fr_number(day))
    return forms                                                  # French "un" is never a day: "trente et un"


def month_forms(month):
    return [(w,) for w in MONTH_NAMES[month - 1]]


def year_forms(year):
    """The year in digits, and in words for 1900 to 2099: two thousand (and) twenty-seven, twenty twenty-seven,
    nineteen sixty-five, nineteen hundred (and) sixty-five, deux mille vingt-sept, mille neuf cent soixante-deux,
    mil neuf cent soixante-deux, dix-neuf cent soixante-deux."""
    forms = [(str(year),)]
    c, n = divmod(year, 100)
    en, fr = (en_number(n), fr_number(n)) if n else ([()], [()])
    if c == 20:
        forms += [("two", "thousand") + w for w in en] + [("two", "thousand", "and") + w for w in en if w]
        forms += [("twenty",) + w for w in en] if n >= 10 else [("twenty", "oh") + w for w in en if w]
        forms += [("deux", "mille") + w for w in fr]
    elif c == 19:
        forms += [("nineteen",) + w for w in en] if n >= 10 else [("nineteen", "oh") + w for w in en if w]
        forms += [p + w for p in (("nineteen", "hundred"), ("one", "thousand", "nine", "hundred")) for w in en]
        forms += [p + ("and",) + w for p in (("nineteen", "hundred"), ("one", "thousand", "nine", "hundred"))
                  for w in en if w]
        forms += [p + (cent,) + w for p in (("mille", "neuf"), ("mil", "neuf"), ("dix", "neuf"))
                  for cent in ("cent", "cents") for w in fr if cent == "cent" or not w]
    return forms


class Tokens(list):
    """A text's tokens, with `breaks`: the indices of the tokens that begin a new line. A date may run across a line
    (a mail client wraps "July 1,\\n2027"); a gloss may not (a new line is another statement)."""
    breaks = frozenset()


def line_break_between(t, a, b):
    return "\n" in t[a:b]


def tokens(text):
    """The text's words, numbers, dates in figures and marks, lowercased; a period after a month's abbreviation and
    the periods of "i.e." are dropped, so they neither end a sentence nor part a date."""
    t = unicodedata.normalize("NFKC", text).lower().replace("’", "'")
    t = re.sub(r"\bi\.\s?e\.", " ie ", t)
    t = re.sub(r"\bc\.-à-d\.", " cad ", t)
    out, breaks, prev = Tokens(), set(), 0
    for m in TOKEN.finditer(t):
        w = m.group()
        if w == "." and out and out[-1] in MONTH_ABBREVIATIONS:
            prev = m.end()
            continue
        if out and line_break_between(t, prev, m.start()):
            breaks.add(len(out))
        out.append(w)
        prev = m.end()
    out.breaks = frozenset(breaks)
    return out


def continues_number(toks, i):
    """Does the word at i belong to a number in words (a number word, or "et" / "and" between two of them)?"""
    if not 0 <= i < len(toks):
        return False
    w = toks[i]
    if w in NUMBER_WORDS:
        return True
    return w in ("et", "and") and i > 0 and toks[i - 1] in NUMBER_WORDS


def is_day_like(w):
    return w in NUMBER_WORDS or bool(re.fullmatch(r"\d{1,2}(?:st|nd|rd|th|er|e)?", w))


def match(toks, i, slots):
    """Every index where the sequence of slots, matched from i, can end. A slot is (alternatives, optional)."""
    ends = {i}
    for alts, optional in slots:
        nxt = set(ends) if optional else set()
        for j in ends:
            nxt |= {j + len(a) for a in alts if tuple(toks[j:j + len(a)]) == a}
        ends = nxt
    return ends


def word_run(toks, i, e):
    """The run toks[i:e] is one date: no number in words continues it on either side."""
    before = toks[i].isalpha() and continues_number(toks, i - 1)
    after = e > 0 and toks[e - 1].isalpha() and continues_number(toks, e)
    return not before and not after


def named_in_words(toks, dt, strict=True):
    """Does one run of words name this date? `strict=False` drops the window around a month alone: used only to
    collect possible second starts, where finding too many refers and finding too few sends."""
    comma = ([(",",)], True)
    day, month, year = (day_forms(dt.day), False), (month_forms(dt.month), False), (year_forms(dt.year), False)
    patterns = [[day, ([("of",), ("de",)], True), month, comma, year],          # 1st of July, 2027; 1er juillet 2027
                [month, ([("the",)], True), day, comma, year]]                  # July the 1st, 2027
    firsts = {f[0] for f in day[0] + month[0]}
    for i in range(len(toks)):
        if toks[i] not in firsts:
            continue
        for p in patterns:
            if any(word_run(toks, i, e) for e in match(toks, i, p)):
                return True
        if dt.day == 1 and month_alone(toks, i, month, comma, year, strict):
            return True
    return False


# Words and marks that can stand between a day and its month ("the 15th day of July", "le 15 du mois de juillet",
# "le 15ème juillet", "the 15th, July"): looking back from a month, they are passed over, so a day behind them is
# still that month's day and the month does not stand alone.
BETWEEN_DAY_AND_MONTH = {"of", "the", "day", "month", "de", "du", "d", "le", "la", "l", "mois", "jour", ",", "(", ")",
                         "ème", "eme", "ième", "ieme", "e", "er", "st", "nd", "rd", "th"}
# And whatever stands between: no day other than the 1st within this many tokens before the month, or after the year
# up to the end of its sentence or line ("the 15th in July 2027", "July 2027, on the 15th", "le 15. juillet 2027").
DAY_WINDOW_BEFORE, DAY_WINDOW_AFTER = 3, 5
DAY_WORDS = {}
for _n in range(1, 32):
    for _f in en_number(_n) + en_ordinal(_n) + fr_number(_n) + ([("premier",), ("première",)] if _n == 1 else []):
        DAY_WORDS.setdefault(_f[-1], set()).add(_n)


def may_be_another_day(w):
    """Can this token be a day of the month other than the 1st? 2 to 31 in figures (with or without a suffix), a day
    in words that is not only "first" / "premier", or any French ordinal in -ième."""
    m = re.fullmatch(r"(\d{1,2})(?:st|nd|rd|th|er|e)?", w)
    if m:
        return 2 <= int(m.group(1)) <= 31
    if w.endswith(("ième", "ieme")):
        return True
    return bool(DAY_WORDS.get(w, set()) - {1})


def lookback_ok(toks, i):
    """No day right before the month at i, past the words that can stand between a day and its month."""
    j = i - 1
    while j >= 0 and toks[j] in BETWEEN_DAY_AND_MONTH:
        j -= 1
    return not (j >= 0 and is_day_like(toks[j]))


# Words before a month alone that make it some other day than its 1st, or a day to compute: a weekday ("le premier
# vendredi de juillet"), the middle, end or last of the month, or a bound ("after July 2027").
NOT_THE_FIRST = {"monday", "tuesday", "wednesday", "thursday", "friday", "saturday", "sunday", "lundi", "mardi",
                 "mercredi", "jeudi", "vendredi", "samedi", "dimanche", "mid", "mi", "middle", "milieu", "end", "fin",
                 "last", "dernier", "dernière", "late", "après", "after", "before", "avant", "earlier", "later",
                 "until", "jusqu"}


# Another month just before a month alone makes a range or a choice ("July or August 2027", "between July and
# September 2027"), not a date. "may" is left out: it is also a verb ("I may retire in July 2027").
MONTH_WORDS = {w for names in MONTH_NAMES for w in names}
OTHER_MONTH_WORDS = MONTH_WORDS - {"may"}


def window_ok(toks, i, e):
    """No day other than the 1st near the month at i whose year ends at e, before it or after it in its sentence;
    no weekday or word of the middle, end or a bound just before it."""
    before = list(toks[max(0, i - DAY_WINDOW_BEFORE):i])
    near = list(before)
    for k in range(e, min(len(toks), e + DAY_WINDOW_AFTER)):
        if toks[k] in SENTENCE_END or k in toks.breaks:
            break
        near.append(toks[k])
    return (not any(may_be_another_day(w) for w in near) and not any(w in NOT_THE_FIRST for w in before)
            and not any(w in OTHER_MONTH_WORDS for w in before))


def month_alone(toks, i, month, comma, year, strict=True):
    """A month and a year with no day near the month (plan 8.2: the first of the month)."""
    ends = [e for e in match(toks, i, [month, comma, year]) if word_run(toks, i, e)]
    return bool(ends) and lookback_ok(toks, i) and (not strict or window_ok(toks, i, max(ends)))


# The only words or marks that may stand between a slash date and the words that gloss it ("08/01/2027 (August 1)",
# "08/01/2027, i.e. August 1", "08/01/2027, soit le 1er août", "08/01/2027, that is August 1"). Any other word
# ("vs", "unless", "never", "and", "anniversary") makes the words beside it another date.
GLOSS_LINKS = {"(", ")", ",", "ie", "cad", "soit", "le", "the", "that", "is", "namely", "meaning"}
# Before words that gloss figures written after them ("Not August 1, 08/01/2027"), the word just ahead of the gloss
# is free text, so there a negation, an alternative or a birth makes it another date.
NOT_A_GLOSS = {"not", "pas", "non", "ni", "nor", "or", "ou", "instead", "rather", "plutôt", "except", "sauf", "born",
               "né", "née", "nee"}


def gloss_year(toks, k):
    """The year named at k, in figures or in words (1900 to 2099), as a string; None when none is named there."""
    if k >= len(toks):
        return None
    if re.fullmatch(r"\d{4}", toks[k]):
        return toks[k]
    if toks[k] not in NUMBER_WORDS:
        return None
    for y in range(1900, 2100):
        if any(word_run(toks, k, e) for e in match(toks, k, [(year_forms(y)[1:], False)])):
            return str(y)
    return None


def glosses(toks, i):
    """The (day, month) pairs named in words right next to the figures at i, with no year, or with the figures' own
    year: what the member says the figures mean. Words beside them joined by anything but a linking word
    (`GLOSS_LINKS`) count as naming another date ("x")."""
    year = toks[i][-4:]
    found = set()
    for m in range(1, 13):
        for dd in range(1, 32):
            try:
                date(2000, m, dd)
            except ValueError:
                continue
            dm, mm = (day_forms(dd), False), (month_forms(m), False)
            for p in ([dm, ([("of",), ("de",)], True), mm], [mm, ([("the",)], True), dm]):
                for j in range(max(0, i - GLOSS_GAP - 8), min(len(toks), i + GLOSS_GAP + 2)):
                    for e in match(toks, j, p):
                        if not word_run(toks, j, e):
                            continue
                        k = e + (e < len(toks) and toks[e] == ",")
                        y = gloss_year(toks, k)
                        if y is not None:
                            if y != year:                     # a date of its own, another year: not a gloss
                                continue
                            e = k + 1 if toks[k].isdigit() else e   # the gloss carries the figures' own year
                        if e <= i and gap_ok(toks, e, i):
                            between, ahead = toks[e:i], toks[max(0, j - 1):j]
                        elif j > i and gap_ok(toks, i + 1, j):
                            between, ahead = toks[i + 1:j], []
                        else:
                            continue
                        ok = links_only(between) and not any(w in NOT_A_GLOSS for w in ahead)
                        found.add((dd, m) if ok else "x")
    return found


def gap_ok(toks, a, b):
    """Between a slash date and its gloss: at most GLOSS_GAP words or marks and no line break (a new line is another
    statement). Which words may stand there is `links_only`'s."""
    return b - a <= GLOSS_GAP and not any(k in toks.breaks for k in range(a, b + 1))


def links_only(between):
    return all(w in GLOSS_LINKS for w in between)


def pick_reading(g, day_first, month_first):
    """Day first with no gloss; the reading a gloss names; nothing when the glosses name another date or both."""
    if not g or g == {day_first}:
        return [day_first]
    return [month_first] if g == {month_first} else []


def slash_readings(toks, i):
    """The dates a slash date (or dd-mm-yyyy) at i names: day first, unless a gloss next to it names the month-first
    reading; none when the gloss names neither reading or both."""
    a, b, y = (int(x) for x in re.split(r"[/-]", toks[i]))
    day_first, month_first = (a, b), (b, a)                     # (day, month)
    out = set()
    for dd, m in pick_reading(glosses(toks, i), day_first, month_first):
        try:
            out.add(date(y, m, dd))
        except ValueError:
            pass
    return out


SLASH_DATE = re.compile(r"\d{1,2}/\d{1,2}/\d{4}|\d{2}-\d{2}-\d{4}")


def written(text, iso_date):
    """Is this date written in the request? The model's reading of a date is used only when the date can be found
    in the text; a date it produced on its own sends the case to review. It says the date is there, not whose date
    it is: another date written in the message (a spouse's, a signature's) passes. `assess` looks only in the lines
    the member did not quote (`member_words`), and for a start date `other_start_dates` refers a message that names
    more than one."""
    if not text or not iso_date:
        return False
    dt = d(iso_date)
    if not dt:
        return False
    toks = tokens(text)
    for i, w in enumerate(toks):
        if w == dt.isoformat():
            return True
        if SLASH_DATE.fullmatch(w) and dt in slash_readings(toks, i):
            return True
    return named_in_words(toks, dt)


def member_words(text):
    """The text the dates are looked for in: the message less its ">" quoted lines, so a date found only in a quote
    is not taken as the member's. A forwarded message stays in, unlike in `election.own_words`: members forward their
    own mail to HR, and their dates are in it."""
    return "\n".join(ln for ln in (text or "").split("\n") if not ln.lstrip().startswith(">"))


START_HORIZON_YEARS = 10


def other_start_dates(text, read_iso, received):
    """The dates after the request's day, other than the one read, that the text names (plan 8.1: the member states
    one retirement date). A member torn between two dates, a date quoted from another message or a spouse's start
    date makes the start a person's call. Dates of birth are before the request's day. Collected more loosely than
    `written` accepts a date: a month alone counts whatever stands near it ("1 July 2027 or December 2027"), and a
    slash date whose gloss names another date still counts in its day-first reading. A doubt refers."""
    if not text:
        return []
    toks = tokens(text)
    found = set()
    for i, w in enumerate(toks):
        if d(w) and len(w) == 10 and w[4] == "-":
            found.add(d(w))
        elif SLASH_DATE.fullmatch(w):
            found |= slash_readings(toks, i) or day_first(w)
    present = set(toks)
    years = [y for y in range(received.year, received.year + START_HORIZON_YEARS + 1)
             if str(y) in present or any(gloss_year(toks, k) == str(y) for k, w in enumerate(toks) if w in NUMBER_WORDS)]
    months = [m for m in range(1, 13) if any(f[0] in present for f in month_forms(m))]
    for y in years:
        for m in months:
            for dd in range(1, 32):
                try:
                    dt = date(y, m, dd)
                except ValueError:
                    continue
                if dt > received and named_in_words(toks, dt, strict=False):
                    found.add(dt)
    read = d(read_iso)
    out = sorted(x.isoformat() for x in found if x > received and x != read)
    return out + [f"{dd} {MONTH_NAMES[m - 1][0]}, no year" for dd, m in yearless_days(toks, months)
                  if not read or (dd, m) != (read.day, read.month)]


def day_first(w):
    a, b, y = (int(x) for x in re.split(r"[/-]", w))
    try:
        return {date(y, b, a)}
    except ValueError:
        return set()


# An alternative to the start date that is not written as a date ("or a month later", "ou en septembre", "or 2028",
# "soit le 1er juillet, soit un mois plus tard"): one of these words followed, within ALTERNATIVE_REACH tokens of the
# same sentence, by a month, a year, a figure or a word of a period. "soit" counts only twice in a sentence (alone it
# means "that is"). Fail-safe: "call or write in January" is referred too.
ALTERNATIVE_WORDS = {"or", "ou", "either", "instead", "plutôt", "otherwise", "sinon", "alternatively", "rather"}
PREFERENCE_WORDS = {"rather", "plutôt"}           # these may name the start date itself as the member's choice
ALTERNATIVE_REACH = 4
PERIOD_WORDS = {"month", "months", "week", "weeks", "year", "years", "later", "earlier", "sooner", "after", "before",
                "spring", "summer", "autumn", "fall", "winter", "birthday", "thousand", "mois", "semaine", "semaines",
                "an", "ans", "année", "années", "tard", "tôt", "après", "avant", "printemps", "été", "automne", "hiver",
                "anniversaire", "mille"}


def read_date_tokens(toks, read_iso):
    """The indices of the tokens that name the read date (in figures, or one run of words), so that the start date
    itself is never its own alternative ("I would rather retire on 1 July 2027")."""
    dt = d(read_iso) if read_iso else None
    if not dt:
        return set()
    comma = ([(",",)], True)
    day, month, year = (day_forms(dt.day), False), (month_forms(dt.month), False), (year_forms(dt.year), False)
    patterns = [[day, ([("of",), ("de",)], True), month, comma, year], [month, ([("the",)], True), day, comma, year]]
    if dt.day == 1:
        patterns.append([month, comma, year])
    covered = set()
    for i, w in enumerate(toks):
        if w == dt.isoformat() or SLASH_DATE.fullmatch(w) and dt in slash_readings(toks, i):
            covered.add(i)
        for pat in patterns:
            for e in match(toks, i, pat):
                if e > i and word_run(toks, i, e):
                    covered |= set(range(i, e))
    return covered


def same_sentence(toks, i):
    """The indices of the tokens in the sentence (and line) of the token at i."""
    a = i
    while a > 0 and toks[a - 1] not in SENTENCE_END and a not in toks.breaks:
        a -= 1
    b = i
    while b + 1 < len(toks) and toks[b + 1] not in SENTENCE_END and b + 1 not in toks.breaks:
        b += 1
    return range(a, b + 1)


def start_alternatives(text, read_iso=None):
    """The phrases in the text that offer an alternative to a date ("or a month later"). After a word of preference
    ("I would rather retire on 1 July 2027") the start date itself is no cue; after "or", "ou", "otherwise" and the
    rest it is ("As soon as possible, or 1 July 2027 at the latest": the start is the second of two options)."""
    if not text:
        return []
    toks = tokens(text)
    own = read_date_tokens(toks, read_iso)
    out = []
    for i, w in enumerate(toks):
        if w == "soit":
            if not any(toks[k] == "soit" for k in same_sentence(toks, i) if k != i):
                continue
        elif w not in ALTERNATIVE_WORDS:
            continue
        after = []
        for k in range(i + 1, min(len(toks), i + 1 + ALTERNATIVE_REACH)):
            if toks[k] in SENTENCE_END or k in toks.breaks:
                break
            after.append(k)
        skip = own if w in PREFERENCE_WORDS else set()
        if any(k not in skip and (toks[k] in OTHER_MONTH_WORDS or toks[k] in PERIOD_WORDS
                                 or any(c.isdigit() for c in toks[k])) for k in after):
            out.append(" ".join([w] + [toks[k] for k in after]))
    return out


# "sept" is also the French seven: before a month ("sept août 1969") or a period ("dans sept mois"), or after a
# number word ("vingt-sept"), it is the number.
SEVEN_BEFORE = {"mois", "ans", "années", "jours", "semaines", "heures", "fois"}


def bare_months(text, read_iso):
    """The months the member's own lines name with no day and no year of their own, other than the read start's
    month ("1 July 2027, possibly September", "cancel 1 July 2027; I now want September"): another option, or the
    date the member now wants. A month named with a day or a year is left to `other_start_dates`."""
    toks = tokens(member_words(text or ""))
    read = d(read_iso) if read_iso else None
    out = []
    for i, w in enumerate(toks):
        if w not in OTHER_MONTH_WORDS:
            continue
        m = next(k for k, names in enumerate(MONTH_NAMES, 1) if w in names)
        if read and m == read.month:
            continue
        nxt = [t for t in toks[i + 1:i + 3] if t != ","]
        prev = toks[i - 1] if i else ""
        if w == "sept" and (nxt and (nxt[0] in MONTH_WORDS or nxt[0] in SEVEN_BEFORE) or prev in NUMBER_WORDS):
            continue
        dated = (nxt and (re.fullmatch(r"\d{1,4}(?:st|nd|rd|th|er|e)?", nxt[0]) or nxt[0] in NUMBER_WORDS)
                 or is_day_like(prev) or i > 1 and prev in BETWEEN_DAY_AND_MONTH and is_day_like(toks[i - 2]))
        if not dated:
            out.append(w)
    return out


def yearless_days(toks, months):
    """The (day, month) pairs named in words with no year of their own ("1 July" in "torn between 1 July and 1
    December 2027"), less those that gloss a slash date: each may be a second start in the year written later. A run
    followed by a month is part of another date: "mar. 10 nov." is a Tuesday, "vingt-sept juin" the 27th."""
    glossed = set()
    for i, w in enumerate(toks):
        if SLASH_DATE.fullmatch(w):
            glossed |= {g for g in glosses(toks, i) if g != "x"}
    found = set()
    for m in months:
        mm = (month_forms(m), False)
        for dd in range(1, 32):
            try:
                date(2000, m, dd)
            except ValueError:
                continue
            dm = (day_forms(dd), False)
            firsts = {f[0] for f in dm[0] + mm[0]}
            for p in ([dm, ([("of",), ("de",)], True), mm], [mm, ([("the",)], True), dm]):
                for j in range(len(toks)):
                    if toks[j] not in firsts:
                        continue
                    for e in match(toks, j, p):
                        if (word_run(toks, j, e) and gloss_year(toks, e + (e < len(toks) and toks[e] == ",")) is None
                                and not (e < len(toks) and toks[e] in MONTH_WORDS)):
                            found.add((dd, m))
    return sorted(found - glossed, key=lambda x: (x[1], x[0]))


def fae_months(joined, years):
    """Plan 2.4 (R18): the months of each FAE year on or after the date of joining, complete months counted from the
    later of the joining date and 1 January to the next 1 January (0 to 12). The project's drafting of the author's
    choice of 2026-11-26, kept as drafted by the author's choice of 2026-11-27 (docs/termination.md, Status)."""
    return [max(0, min(12, months_between(max(joined, date(y, 1, 1)), date(y + 1, 1, 1)))) for y in years]


def accrual(member, ret, service_m):
    """Plan 2.4, 2.5, 4.1 and 4.2, exactly: the one implementation of the formula. The figures are decimals taken
    from their text, so the arithmetic is rational and the half-up rounding (docs/termination.md, Rounding) sees a
    true half cent as one (binary floats do not). Plan 2.4 (R18): on 2026-11-26 the author chose this option, as
    worded on the decision put to the author: "only salary paid while a member, averaged over the membership time
    in the three years". The project's drafting of it,
    chosen by the author from the project's proposals on 2026-11-27: salary taken as paid evenly over the year, so each FAE year enters with weight
    m_y / sum(m) (m_y its months of membership), earnings and YMPE alike, and None when no FAE year has a month of
    membership. With full membership in all three years each weight is 1/3."""
    years = [ret.year - 3, ret.year - 2, ret.year - 1]
    months = fae_months(d(member["joined"]), years)
    if not sum(months):
        return None
    w = [Fraction(n, sum(months)) for n in months]
    q = lambda x: Fraction(str(x))                                              # noqa: E731
    # a year of weight 0 (no month of membership) is not read: its salary was not paid while a member
    fae = sum(wy * q(member["earnings"][str(y)]) for wy, y in zip(w, years) if wy)   # plan 2.4 (R18)
    avg = sum(wy * q(FIGURES["ympe"][str(y)]) for wy, y in zip(w, years) if wy)      # plan 2.5, the same weights
    lower = Fraction(13, 1000) * min(fae, avg)                                   # plan 4.1
    upper = Fraction(2, 100) * max(fae - avg, 0)
    normal = Fraction(service_m, 12) * (lower + upper)
    limit = FIGURES["db_limit"].get(str(ret.year))                               # ITR s. 8504, plan 4.2
    cap = Fraction(service_m, 12) * q(limit) if limit else None
    return {"fae": fae, "avg_ympe": avg, "lower": lower, "upper": upper, "normal": normal, "cap": cap,
            "capped": min(normal, cap) if cap is not None else normal, "fae_months": months}


def exact_pension(member, ret, service_m):
    """The plan 4.1 pension capped by 4.2, as an exact rational (accrual())."""
    return accrual(member, ret, service_m)["capped"]


def calculate(member, ret):
    dob, joined = d(member["dob"]), d(member["joined"])
    years = [ret.year - 3, ret.year - 2, ret.year - 1]                         # plan 2.4
    weighted = [y for y, n in zip(years, fae_months(joined, years)) if n]        # R18: only years of membership
    missing = [y for y in weighted if str(y) not in member["earnings"] or str(y) not in FIGURES["ympe"]]
    if missing:
        return None, [f"earnings or YMPE missing for {missing} (plan 2.4, 2.5)"]
    if joined >= ret:
        return None, ["joined the plan on or after the retirement date: no credited service (plan 2.2)"]
    service_m = months_between(joined, ret)                                      # plan 2.2
    age_m = months_between(dob, ret)
    points_m = age_m + service_m                                                 # plan 2.6
    x = accrual(member, ret, service_m)                                          # plan 2.4, 2.5, 4.1, 4.2
    if x is None:
        return None, [f"no month of membership in the FAE years {years} (plan 2.4, R18 as the project drafted it): no "
                      "amount is computed"]
    unreduced = age_m >= 62 * 12 or points_m >= 85 * 12                          # plan 5.2
    b62 = birthday(dob, 62)
    d85 = ret if unreduced else points_date(dob, joined, ret)
    # plan 5.3: complete months from the retirement date to the earlier end date (the author's choice from the project's options, 2026-11-25)
    red_m = 0 if unreduced else months_between(ret, min(b62, d85))
    capped, cap = x["capped"], x["cap"]                                          # the cap applies to the 4.1 pension,
    annual = capped * (1 - Fraction(str(REDUCTION_PER_MONTH)) * red_m)          # then the 5.3 reduction
    c = lambda v: float(termination.cents(v))                                    # noqa: E731  half up, exactly
    d4 = lambda v: float(termination.cents(v * 100) / 100)                       # noqa: E731  four places, for display
    return {
        "retirement_date": ret.isoformat(), "fae_years": years, "fae_months": x["fae_months"],
        "fae": c(x["fae"]), "avg_ympe": c(x["avg_ympe"]),
        "service_months": service_m, "service_years": round(service_m / 12, 4), "age_months": age_m,
        "points_months": points_m, "accrual_lower": d4(x["lower"]), "accrual_upper": d4(x["upper"]),
        "normal_annual": c(x["normal"]), "birthday_62": b62.isoformat(),
        "points_85_date": None if unreduced else d85.isoformat(),
        "reduction_months": red_m, "reduction_pct": round(0.25 * red_m, 2),
        "annual": c(annual), "monthly": c(annual / 12),
        "capped_exact": float(capped), "annual_exact": float(annual),           # unrounded, for the legal checks
        "form": "JS60" if member.get("spouse") else "G060",                     # plan 6.1, 6.2
        # plan 6.1: the spouse receives 60% of the pension, for r. 6 s. 58(4)(c.2)
        "survivor_annual": c(annual * Fraction(3, 5)) if member.get("spouse") else None,
        "survivor_monthly": c(annual * Fraction(3, 5) / 12) if member.get("spouse") else None,
        "ita_cap_annual": c(cap) if cap is not None else None,
        "ita_cap_binds": cap is None or x["normal"] > cap,
    }, []


# ---------- a termination's "question" that only asks for the statement (R81 as amended 2026-12-02, the project's reading) ----------
# The reading model fills `member_questions` when a member leaving the plan only asks to be sent the statement the desk
# drafts for every termination anyway ("Please send me my termination statement."), and that alone held back clean
# terminations from plan 9.12's gate. The model's text is cleared only when the WHOLE of it is such a request, in one
# of the forms below, after case, spacing, apostrophes and a closing period are evened out; anything more (a second
# sentence, a question, a word not in the forms, a "?") keeps it a question. Fail-safe: the forms can only clear a
# question; a doubt keeps it. A question mark anywhere in what the member wrote still stops the case (R81).
_EN_ASK = (r"(?:(?:please|kindly)\s+)?(?:send|mail|email|e-mail|forward)(?:\s+me)?\s+(?:(?:my|the)\s+)?"
           r"(?:(?:termination|expected)\s+)?statement(?:\s+(?:i\s+am|i'm)\s+entitled\s+to)?(?:\s*\(relevé\))?"
           r"(?:,?\s+please)?")
_FR_ASK = (r"(?:(?:veuillez|merci\s+de)\s+)?(?:m'envoyer|me\s+faire\s+parvenir|envoyer|envoyez(?:-moi)?)\s+"
           r"(?:mon|le)\s+relevé(?:\s+(?:de\s+fin\s+de\s+participation|de\s+cessation|prévu))?"
           r"(?:\s+auquel\s+j'ai\s+droit)?(?:,?\s+(?:svp|s'il\s+vous\s+plaît))?")
STATEMENT_ASK = re.compile(f"(?:{_EN_ASK}|{_FR_ASK})")


def statement_ask(text):
    """True only when the whole of `text` (the model's `member_questions`) asks to be sent the termination statement,
    in one of the forms above, and nothing else."""
    if not text or not isinstance(text, str) or has_question_mark(text):
        return False
    t = unicodedata.normalize("NFC", text).replace("’", "'").replace(" ", " ").lower()
    t = " ".join(t.split()).rstrip(".").strip()
    return STATEMENT_ASK.fullmatch(t) is not None


# The member's own words must carry the request too (added after the term_ask run): the model's text alone is a
# paraphrase, and on term_ask it turned a wording outside the forms ("Pourriez-vous m'envoyer mon relevé.") into one
# inside them ("Send me my statement"); a shortening can as well drop a second request or a question. So the member's
# own text (the subject and the body, or the form's comment box), read line by line and sentence by sentence, must
# consist ONLY of sentences the desk accounts for: a listed form of the request (at least one), a greeting, a sign-off,
# the name on the record, a subject line naming the termination, or a statement of the member's own facts in the shapes
# below (last day, with the plan's employer if any; member number; date of birth; the record's spouse). Any other
# sentence, a question mark of the listed kinds (`QUESTION_MARKS`), any line starting with ">" (not read, so it could
# hold anything), or no text at all keeps the question: an allow-list, so a doubt keeps it. The shapes were written
# knowing term_ask's generated sentences, so its figures with them are in-sample (docs/prompt-log.md).
# ASCII, inverted, Arabic, reversed, full-width, small, Armenian, Ethiopic, the interrobang (NFKC first, so "⁇" counts)
QUESTION_MARKS = ("?", "\u00bf", "\u061f", "\u2e2e", "\uff1f", "\ufe56", "\u055e", "\u1367", "\u203d")
_MONTHS_EN = "january|february|march|april|may|june|july|august|september|october|november|december"
_MONTHS_FR = "janvier|février|mars|avril|mai|juin|juillet|août|septembre|octobre|novembre|décembre"
_DATE = (rf"(?:\d{{4}}-\d{{2}}-\d{{2}}|\d{{1,2}}/\d{{1,2}}/\d{{4}}|(?:{_MONTHS_EN})\s+\d{{1,2}},?\s+\d{{4}}|"
         rf"(?:1er|\d{{1,2}})\s+(?:{_MONTHS_FR})\s+\d{{4}})")
_EMPLOYER = r"ferronnerie\s+val-brume(?:\s+inc)?"          # the plan's (invented) employer, plan/plan-text.md
_NO = r"[a-z]{0,3}\s?\d{4,8}"
ACCOUNTED = re.compile("|".join([
    # greetings and sign-offs
    r"(?:hello|hi|good\s+(?:morning|afternoon)|dear\s+plan\s+administrator|dear\s+sir\s+or\s+madam|bonjour|"
    r"madame,?\s+monsieur|monsieur,?\s+madame|madame|monsieur)",
    r"(?:thanks|thank\s+you|regards|best\s+regards|kind\s+regards|sincerely|merci|cordialement|salutations|"
    r"meilleures\s+salutations|bien\s+à\s+vous)",
    # a subject line naming the termination
    r"(?:end\s+of\s+employment|leaving\s+the\s+company|termination|termination\s+statement|fin\s+d'emploi|"
    r"départ\s+de\s+l'entreprise|relevé\s+de\s+cessation|relevé\s+de\s+fin\s+de\s+participation)",
    # the member's own facts, English
    rf"my\s+last\s+day\s+of\s+employment(?:\s+with\s+{_EMPLOYER})?\s+was\s+{_DATE}",
    r"i\s+left\s+the\s+company",
    rf"my\s+last\s+day\s+of\s+work\s+was\s+{_DATE}",
    rf"my\s+employment\s+ended\s+on\s+{_DATE}(?:,\s+my\s+last\s+day\s+at\s+work)?",
    rf"member\s+number\s*:?\s*{_NO}",
    rf"date\s+of\s+birth\s*:?\s*{_DATE}",
    r"i\s+do\s+not\s+have\s+a\s+spouse",
    # and French
    rf"mon\s+dernier\s+jour\s+d'emploi(?:\s+chez\s+{_EMPLOYER})?\s+a\s+été\s+le\s+{_DATE}",
    r"j'ai\s+quitté\s+mon\s+emploi",
    rf"mon\s+dernier\s+jour\s+de\s+travail\s+était\s+le\s+{_DATE}",
    rf"ma\s+participation\s+active\s+a\s+pris\s+fin\s+le\s+{_DATE}(?:,\s+mon\s+dernier\s+jour\s+d'emploi)?",
    rf"(?:no|numéro)\s+de\s+participant\s*:?\s*{_NO}",
    rf"date\s+de\s+naissance\s*:?\s*{_DATE}",
    r"je\s+n'ai\s+pas\s+de\s+conjoint",
]))
# The spouse, named: accounted for only when the name is the record's spouse (`name_key`).
SPOUSE_SHAPES = (re.compile(rf"my\s+spouse\s+is\s+(?P<name>[^,]+),\s+born\s+{_DATE}"),
                 re.compile(rf"ma\s+conjointe\s+ou\s+mon\s+conjoint\s*:?\s*(?P<name>[^,]+),\s+né\(e\)\s+le\s+{_DATE}"))


def has_question_mark(text):
    """A question mark of the kinds in `QUESTION_MARKS` (ASCII, inverted, Arabic, reversed, full-width, small, Armenian,
    Ethiopic, the interrobang) in `text`, after NFKC, so a compatibility form such as "⁇" counts; no other mark does."""
    t = unicodedata.normalize("NFKC", text or "")
    return any(m in t for m in QUESTION_MARKS)


def sentence(s):
    """One sentence as the allow-list reads it: NFKC, straight apostrophes, lower case, single spaces, no closing
    comma, colon or period."""
    t = unicodedata.normalize("NFKC", s).replace("’", "'").lower()
    return " ".join(t.split()).strip(" ,:")


def name_key(s):
    """A name as the allow-list compares it: accents (combining marks) and case set aside, hyphens and apostrophes as
    spaces; every other character is kept, so "Marc Murray 🙏" or a name followed by another script is not the name.
    (`norm` deletes every character with no ASCII form, which made those equal to the name.)"""
    t = "".join(c for c in unicodedata.normalize("NFKD", s or "") if not unicodedata.combining(c))
    return " ".join(t.casefold().replace("-", " ").replace("'", " ").split())


# R91: an email address written in the text is not where a name or a number counts as written: a model that took the
# record's spelling from "kevin.ouellet@..." under a signature "Kevin Ouelet" read the address, not the member's name.
# Bounded by the address's own characters, so "Ouellet<kevin@x.test>" and "Ouellet,kevin@x.test" keep the name.
ADDRESS_IN_TEXT = re.compile(r"[\w.+-]+@[\w-]+(?:\.[\w-]+)+")


def osa(a, b):
    """Letters between two words: insertions, deletions, substitutions, and a swap of two neighbours as one (optimal
    string alignment). Shared by the drafts' typo row (R37) and the near-miss stop (R91b)."""
    d = [[0] * (len(b) + 1) for _ in range(len(a) + 1)]
    for i in range(len(a) + 1):
        d[i][0] = i
    for j in range(len(b) + 1):
        d[0][j] = j
    for i in range(1, len(a) + 1):
        for j in range(1, len(b) + 1):
            d[i][j] = min(d[i - 1][j] + 1, d[i][j - 1] + 1, d[i - 1][j - 1] + (a[i - 1] != b[j - 1]))
            if i > 1 and j > 1 and a[i - 1] == b[j - 2] and a[i - 2] == b[j - 1]:
                d[i][j] = min(d[i][j], d[i - 2][j - 2] + 1)
    return d[len(a)][len(b)]


# R91b: a word, or a compound joined by hyphens or apostrophes ("Gagné-Roy", "D'Amours"); figures may stand inside a word
# ("Ouel1et"). A piece: a run of letters and figures, split by anything else (a space, a period, a zero-width space)
NAME_WORD = re.compile(r"[^\W_]+(?:[-'’][^\W_]+)*")
NAME_PIECE = re.compile(r"[^\W_]+")
# two neighbouring pieces of one line are joined when this is all that stands between them ("Ouel let", "Ouel.let")
PIECE_GAP = re.compile(r"[^\w\n]{1,3}")


def near_key(w):
    """A word as R91b compares it: `name_key`, figures dropped ("Ouel1et" is "ouelet"), single spaces."""
    return " ".join(re.sub(r"\d", "", name_key(w)).split())


def near_surnames(text, surname):
    """R91b: the words of the member's own lines (`text`: already through `member_words`), outside any email address,
    whose `near_key` is within readings.NEAR_SURNAME_EDITS letters (`osa`) of the record's surname but not equal to it
    (1 letter for a surname of NEAR_SURNAME_SHORT_LETTERS letters or fewer), at least NEAR_SURNAME_MIN_LETTERS letters
    long. Looked at: each word, each compound whole and by its parts, and each two neighbouring pieces of a line
    joined by a space ("Ouel let", "Ouel.let", "Gagné Roi"), so a name broken by a stray space, a mark or a figure is
    seen whole. A compound, or two joined pieces, one part of which IS the record's spelling ("Ouellet's", "d'Ouellet",
    "M. Ouellet") is skipped: it writes the surname. A signature "Bélange" under a forwarded letter to "Bélanger" is
    found: the model may have read either."""
    want = name_key(surname)
    if not text or not want:
        return []
    allowed = 1 if len(want) <= readings.NEAR_SURNAME_SHORT_LETTERS else readings.NEAR_SURNAME_EDITS
    out = []

    def consider(w, k):
        if (len(k.replace(" ", "")) >= readings.NEAR_SURNAME_MIN_LETTERS and k != want
                and osa(k, want) <= allowed and w not in out):
            out.append(w)

    for line in ADDRESS_IN_TEXT.sub(" ", text).split("\n"):
        for m in NAME_WORD.finditer(line):
            parts = re.split(r"[-'’]", m.group(0))
            if len(parts) > 1 and any(near_key(x) == want for x in parts):
                continue                                    # R2-2: a possessive or an elision of the surname itself
            for w in dict.fromkeys([m.group(0)] + (parts if len(parts) > 1 else [])):
                consider(w, near_key(w))
        pieces = list(NAME_PIECE.finditer(line))
        for a, b in zip(pieces, pieces[1:]):
            gap = line[a.end():b.start()]
            ka, kb = near_key(a.group(0)), near_key(b.group(0))
            if not PIECE_GAP.fullmatch(gap) or not ka or not kb or want in (ka, kb):
                continue
            consider(a.group(0) + gap + b.group(0), f"{ka} {kb}")
    return out


def name_written(text, name):
    """R91: is the name the model read written in the text as such? Both through `name_key` (accents and case set
    aside, hyphens and apostrophes as spaces), then cut into words (runs of letters and figures); the name's words
    must stand in the text, outside any email address, as a run of whole words. "Roy" is not written in "Royal",
    "Ouellet" is in "Ouellet," and in "OUÉLLET"; a name the model spelt otherwise ("Ouellet" for a signature "Ouelet")
    is not."""
    want = re.findall(r"\w+", name_key(name))
    if not text or not want:
        return False
    words = re.findall(r"\w+", name_key(ADDRESS_IN_TEXT.sub(" ", text)))
    return any(words[i:i + len(want)] == want for i in range(len(words) - len(want) + 1))


def number_written(text, number):
    """R91: is the member number the model read written in the text as such, outside any email address? Case set
    aside, and spaces within the number (not a line break); any other character between its characters, a letter or a
    figure just before or after it, and it is not: VB10027 is not written in VB100270, VB-100270 is not VB100270."""
    want = "".join((number or "").split())
    if not text or not want:
        return False
    rx = r"(?<!\w)" + r"[^\S\n]*".join(re.escape(ch) for ch in want) + r"(?!\w)"
    return re.search(rx, ADDRESS_IN_TEXT.sub(" ", text), re.IGNORECASE) is not None


def accounted_for(s, names, spouse=None):
    """True when sentence `s` (already through `sentence`) is one the desk accounts for: a greeting, a sign-off, a
    subject naming the termination, a statement of the member's facts in the listed shapes, the record's spouse in a
    spouse shape, or the record's name (`names`, `spouse`: through `name_key`)."""
    if ACCOUNTED.fullmatch(s) is not None or name_key(s) in names:
        return True
    for shape in SPOUSE_SHAPES:
        m = shape.fullmatch(s)
        if m and spouse and name_key(m.group("name")) == spouse:
            return True
    return False


def own_lines(said):
    """The member's lines, or None when any line starts with ">": such a line is a quote the desk does not read, or
    the member's own text hidden behind the mark, and either way it is not accounted for."""
    lines = said.split("\n")
    return None if any(x.lstrip().startswith(">") for x in lines) else lines


def member_asks_only_for_statement(said, member=None):
    """True only when what the member wrote (`said`: the subject and the body, or the form's comment box) holds at
    least one listed form of the request for the statement and nothing but sentences the desk accounts for
    (`accounted_for`). No text, a question mark, a ">" line, or any other sentence: False."""
    if not said or not isinstance(said, str) or has_question_mark(said):
        return False
    lines = own_lines(said)
    if lines is None:
        return False
    m = member or {}
    names = {name_key(x) for x in (m.get("given"), m.get("surname"), f"{m.get('given') or ''} {m.get('surname') or ''}")
             if x and x.strip()}
    spouse = name_key((m.get("spouse") or {}).get("name")) or None
    asks = 0
    for line in lines:
        for s in re.split(r"[.!;]+", line):
            s = sentence(s)
            if not s:
                continue
            if statement_ask(s):
                asks += 1
            elif not accounted_for(s, names, spouse):
                return False
    return asks >= 1


def said_by_member(subject, free_text):
    """What the member wrote, as the question checks read it: the email's subject and body, or the comment box."""
    return "\n".join(x for x in (subject, free_text) if x) or None


def asks_a_question(fields, said=None, member=None):
    """The member asks something a person must answer: the model read a question, other than a termination's request
    for the statement the desk drafts anyway: the model's whole text a listed form (`statement_ask`) AND the member's
    own words nothing but listed forms of the request and sentences the desk accounts for
    (`member_asks_only_for_statement`; R81 as amended). With no text of the member's to look in, the reading stays a
    question. `member`: the record, whose name may sign the message."""
    q = (fields or {}).get("member_questions")
    if not q:
        return False
    return not (readings.STATEMENT_ASK_IS_NO_QUESTION and (fields or {}).get("request_type") == "termination"
                and statement_ask(q) and member_asks_only_for_statement(said, member))


# The reads the model made that must be written in the member's own lines (dates since version 2.3, the surname and
# the member number since R91), in the order their reason lines are written: field -> how the line names it.
GROUNDED_READS = (("requested_retirement_date", "retirement date"), ("termination_date", "last day of employment"),
                  ("date_of_birth", "date of birth"), ("surname", "surname"), ("member_no", "member number"))
READ_LINE = "the {} read ({}) is not written in the request as such"


def read_line(field, value):
    """The reviewer's line for a read not written in the request (R93 refuses approval while one stands)."""
    return READ_LINE.format(dict(GROUNDED_READS)[field], value)


def unwritten_reads(fields, text, settled=None):
    """The reads (field, value) the model made that are not written in the member's own lines (`member_words` of
    `text`, the subject and body of an email; None for the form, whose fields the member typed): the three dates
    (`written`) and, with R91, the surname (`name_written`) and the member number (`number_written`). A read a person
    settled (R93: corrected by typing it, or confirmed as read, on the reviewer's page) is not grounded again while the
    field still holds the value the person settled (`settled`: field -> value): the person's reading is the check."""
    if text is None or not fields:
        return []
    own, settled, out = member_words(text), settled or {}, []
    checks = {"requested_retirement_date": written, "termination_date": written, "date_of_birth": written}
    if readings.IDENTITY_READ_WRITTEN:
        # R91: plan 8.3 compares what the member wrote with the record, so the surname and the number the model read
        # must be written in the member's own lines; a reading the model "corrected" to the record's spelling would
        # otherwise pass the match below
        checks.update(surname=name_written, member_no=number_written)
    for k, _ in GROUNDED_READS:
        v = fields.get(k)
        if k in checks and v and not (k in settled and settled[k] == v) and not checks[k](own, v):
            out.append((k, v))
    return out


def assess(fields, member, received, source, sender, text=None, others=(), free_text=None, election_ctx=None,
           receipt=None, history=None, subject=None, settled=None):
    """fields: what the request states. member: the record read from the old system's screens (or None).
    text: the free text the model read (email), or None for the form. election_ctx: for an answer to a termination
    statement, what the desk holds about the statement it names (election.assess); for a year-end recompute, the
    retirement case it recomputes (recompute.assess), with `received` the desk's day. Every path, the election and
    the recompute included, goes through the checks below before its own. For a termination's gate (straight.py):
    receipt, how `received` was dated ({"basis", "clock_settable"}, R85); history, the member's other cases in any
    state (R82); subject, the email's subject (R81); settled, the reads a person corrected or confirmed on the
    reviewer's page (R93, `unwritten_reads`). Returns (route, reasons, calc)."""
    reasons = []
    for o in others:                       # one member, one retirement: a second open request is never sent untouched
        reasons.append(f"possible duplicate of case #{o['id']} ({o['state']}) for the same member")
    if text is not None and fields:
        reasons += [read_line(k, v) for k, v in unwritten_reads(fields, text, settled)]
        if fields.get("requested_retirement_date") and received:
            more = other_start_dates(text, fields["requested_retirement_date"], received)
            if more:
                reasons.append(f"the request names more than one date that could be the start (also {', '.join(more)}):"
                               " a person confirms which (plan 8.1)")
            alt = start_alternatives(text, fields["requested_retirement_date"])
            if alt:
                reasons.append(f"the request offers an alternative to its start date (\"{alt[0]}\"): a person confirms"
                               " which (plan 8.1)")
            bare = bare_months(text, fields["requested_retirement_date"])
            if bare:
                reasons.append(f"the request names a month besides its start date ({', '.join(bare)}): a person "
                               "confirms which (plan 8.1)")
    x = fields or {}
    if not fields:
        return "review", ["the request could not be read"], None
    kind = x.get("request_type")
    if kind not in ("retirement", "termination", "election", "recompute"):
        reasons.append(f"neither a retirement nor a termination request (read as '{kind}')")
    if asks_a_question(x, said=said_by_member(subject, free_text), member=member):
        reasons.append(f"the member asks: {x['member_questions']}")
    elif free_text and has_question_mark(free_text):
        # The model can miss a question (held-out run eval-heldout3-20261125T213307Z): a question mark in
        # anything the member wrote sends the case to a person, whatever the model read.
        reasons.append("the member's message contains a question (a question mark), not read as one by the model")
    if not x.get("member_no"):
        reasons.append("no member number stated (plan 8.3)")
        return "review", reasons, None
    if not member:
        reasons.append(f"member {x['member_no']} not found in the old system (plan 8.3)")
        return "review", reasons, None
    # plan 8.3: the request is the member's own only when these all match the record
    if not x.get("surname") or norm(x["surname"]) != norm(member["surname"]):
        reasons.append(f"surname '{x.get('surname')}' does not match the record (plan 8.3)")
    if text is not None and readings.NEAR_SURNAME_STOPS:
        # R91b: a word near the record's surname in the member's own lines, whatever the model read: the member may
        # have signed with it, and R91 finds the record's spelling wherever else it is written (a forwarded letter, a
        # spouse of the same name, a common word)
        near = near_surnames(member_words(text), member.get("surname"))
        if near:
            reasons.append("a name close to the surname on record is written in the request ("
                           + ", ".join(f"'{w}'" for w in near) + "): a person confirms (plan 8.3)")
    if not x.get("date_of_birth"):
        reasons.append("no date of birth stated (plan 8.3)")
    elif x["date_of_birth"] != member["dob"]:
        reasons.append(f"date of birth {x['date_of_birth']} does not match the record (plan 8.3)")
    if source == "email" and (sender or "").strip().lower() != (member.get("email") or "").lower():
        reasons.append("sent from an address that is not the one on record (plan 8.3)")
    if kind in REGISTER_KINDS and readings.REGISTER_ON_EVERY_CASE:
        # R90: before any return below, so a record is named on every route the case can take (and drafts refer it)
        reasons += register_reasons(member)
    if kind == "election":                       # docs/termination.md section 12, after the checks above
        return election.assess(x, member, received, reasons, election_ctx or {}, text)
    if kind == "recompute":                      # plan 2.4 (R30): the statement's own facts against the record now
        return recompute.assess(x, member, received, reasons, election_ctx or {})
    if kind == "termination":
        return assess_termination(x, member, received, reasons, source=source, sender=sender, free_text=free_text,
                                  others=others, receipt=receipt, history=history, subject=subject)
    if member.get("employment_last_day"):
        # calculate() credits service to the retirement date; a member whose employment has ended has a deferred
        # pension (plan 9), which this path does not compute.
        reasons.append(f"the plan's record shows employment ended on {member['employment_last_day']}: a deferred "
                       "member's pension start is for a person (plan 9.3)")
    ret = d(x.get("requested_retirement_date"))
    if not ret:
        reasons.append("no valid retirement date stated (plan 8.1)")
        return "review", reasons, None
    if ret.day != 1:
        reasons.append(f"retirement date {ret} is not the first of a month (plan 8.2)")
        ret = date(ret.year, ret.month, 1)
    if ret <= received:
        reasons.append(f"retirement date {ret} is not after the request date {received}")
    dob = d(member["dob"])
    if months_between(dob, ret) < 55 * 12:
        reasons.append("under 55 at the retirement date: no early pension (plan 5.1; Act s. 71)")
    nrd = first_of_month_after(date(dob.year + 65, dob.month, 1))                # plan 2.1
    if ret > nrd:
        reasons.append(f"starts after the normal retirement date {nrd}: postponed pension (plan 7.1)")
    reasons += spouse_reasons(x, member)
    calc, errs = calculate(member, ret)
    reasons += errs
    if calc:
        calc["estimated_years"] = estimated_years(member, calc["fae_years"])
        after = [y for y in calc["estimated_years"] if y < received.year]
        if after:                       # the year is over but not yet final: the statement says so (desk.retirement_rows)
            calc["estimated_after_year_end"] = after
        for y in calc["fae_years"]:
            pair = mark_disagrees(member, y)
            if pair:                    # an estimate, and a person looks (R36: never final on a figure its mark lacks)
                reasons.append(f"the old system's earnings screen shows {pair[0]:,.2f} for {y}, its year-end screen "
                               f"marks {y} final at {pair[1] if pair[1] is None else format(pair[1], ',.2f')}: "
                               "counted as an estimate (plan 2.4)")
    if calc and calc["ita_cap_binds"]:
        reasons.append("Income Tax Regulations s. 8504 maximum binds or is unknown (plan 4.2)")
    if calc and ret <= nrd:
        reasons += legal_checks(member, ret, nrd, calc)
    return ("review" if reasons else "clean"), reasons, calc


# R90 (the project's reading, adopted 2026-12-03): the kinds besides a termination that read the old system's register
# (F11) before they can go out with no person or be drafted "approve". A termination reads it by its own path
# (termination.record_reasons and the gate's straight.no_benefit_record), so it is not listed here.
REGISTER_KINDS = ("retirement", "recompute", "election")


def register_reasons(member):
    """R90: the reviewer's lines for a register that is not read in full and empty (straight.register_read): one line
    per record (the drafts refer it to the specialist, R-D4), or one line for a register not read in full (no draft
    row: a person decides). [] when the register was read in full and holds nothing."""
    ok, _ = straight.register_read(member)
    if ok:
        return []
    recs = (member or {}).get("records")
    if not isinstance(recs, list):
        why = ((member or {}).get("records_note") or ("not read" if recs is None else "read in a shape the desk does "
                                                       "not know")).strip()
        return [f"the old system's register of early benefits, seizures, transfers, partitions, transfers in and "
                f"purchases of service (F11) was not read in full ({why}): a person confirms none applies (R90)"]
    out = []
    for r in recs:
        _, en, _ = termination.RECORD_KINDS.get(r.get("code"), ("", f"a record of unknown code {r.get('code')!r}", ""))
        out.append(f"the old system's register (F11) records {en} on {r.get('date')}"
                   + (f" ({r['amount']:,.2f})" if isinstance(r.get("amount"), (int, float)) else "")
                   + ": a specialist sets its effect on the pension (R90)")
    return out


def legal_checks(member, ret, nrd, calc):
    """docs/legal-checks.md. A failed check, or one that could not run, sends the case to a person."""
    x = calc["capped_exact"]                     # the section-4 pension after the s. 8504 cap, unreduced, unrounded
    out = []
    try:
        calc["s8503"] = statutes.s8503(member, ret, x, calc["annual_exact"])
        if not calc["s8503"]["pass"]:
            out.append(f"Income Tax Regulations s. 8503(3)(c)(ii): the pension {calc['s8503']['annual']:,.2f} exceeds "
                       f"the early retirement limit {calc['s8503']['limit_annual']:,.2f} ({calc['s8503']['y_months']} months)")
    except Exception as e:                       # never clean on a check that did not run
        out.append(f"Income Tax Regulations s. 8503(3)(c)(ii) check could not run ({e.__class__.__name__}: {e})")
    if ret >= nrd:                               # s. 72 compares an early pension with the normal one
        return out
    try:
        calc["s72"] = statutes.s72(member, ret, nrd, x, calc["annual_exact"])
        if not calc["s72"]["pass"]:
            bad = [f"s1 {c['s1']:.1%}, s2 {c['s2']:.1%}" for c in calc["s72"]["corners"] if not c["pass"]]
            out.append("Supplemental Pension Plans Act s. 72: the early pension is worth less than the normal pension "
                       f"at the start date ({'; '.join(bad)}; rates of {calc['s72']['rates_month']})")
    except Exception as e:
        out.append(f"Supplemental Pension Plans Act s. 72 check could not run ({e.__class__.__name__}: {e})")
    return out


def estimated_years(member, fae_years):
    """Plan 2.4, R30 as the author chose R36 on 2026-12-01 from the project's proposed options ("Estimate until the final mark (Recommended)"): a year of
    the final average earnings counts at the salary on record, and the pension is an estimate, until the old system
    marks that year's earnings final (its year-end screen, F10, read by the robot through the screens: `year_end`,
    the same source the recompute uses). A record read without that screen cannot show the mark: every year with
    earnings on record then counts as an estimate (fail safe). A year with no earnings on record has nothing to
    confirm. A mark counts only when it says final as True and the figure it shows is the year's earnings read on the earnings
    screen, to the cent: the two screens are read at different moments, and a statement must never be final on a
    figure its mark does not show (`mark_disagrees` names the pair for the reviewer)."""
    marks = member.get("year_end")
    earnings = member.get("earnings") or {}
    return [y for y in fae_years if str(y) in earnings
            and not (marks is not None and final_mark(marks.get(str(y))) and not mark_disagrees(member, y))]


def final_mark(mark):
    return isinstance(mark, dict) and mark.get("final") is True


def cents(x):
    return None if x is None else Decimal(str(x)).quantize(Decimal("0.01"))


def mark_disagrees(member, y):
    """The year's final mark shows another figure than the earnings screen: (earnings, mark's base_paid), else None."""
    mark = (member.get("year_end") or {}).get(str(y))
    shown = (member.get("earnings") or {}).get(str(y))
    if not final_mark(mark) or shown is None or cents(mark.get("base_paid")) == cents(shown):
        return None
    return shown, mark.get("base_paid")


def spouse_reasons(x, member):
    on_file, said = bool(member.get("spouse")), x.get("has_spouse")
    if said == "unknown":
        return ["does not say whether there is a spouse (plan 6; Act s. 87)"]
    if (said == "yes") != on_file:
        return [f"says spouse '{said}', the record says {'a spouse' if on_file else 'none'} (plan 6; Act s. 87)"]
    if said == "yes" and x.get("spouse_date_of_birth") and member["spouse"].get("dob") \
            and x["spouse_date_of_birth"] != member["spouse"]["dob"]:
        return ["spouse's date of birth does not match the record (plan 6)"]
    return []


def assess_termination(x, member, received, reasons, source=None, sender=None, free_text=None, others=(),
                       receipt=None, history=None, subject=None):
    """plan section 9, docs/termination.md. Plan 9.12 as amended 2026-12-02: the separate calculator recomputes every
    termination the desk computes (second.py), and the case goes straight through only when every fact is confirmed on
    the old system and the two agree (straight.py, R77 to R86); anything else goes to the reviewer with its reasons."""
    last = d(x.get("termination_date"))
    if not last:
        reasons.append("no valid last day of employment stated (r. 6 s. 58(1))")
        return "review", reasons, None
    record = member.get("employment_last_day")
    if not record:                                                            # R10 as the author chose it
        reasons.append(f"the plan's record shows no end of employment; the stated last day {last} is not confirmed")
    elif record != last.isoformat():
        reasons.append(f"the stated last day {last} differs from the plan's record ({record})")
    if last > received:
        reasons.append(f"the last day {last} is after the request date {received}")
    reasons += [r for r in spouse_reasons(x, member) if "does not say" not in r]   # the record decides the form
    accrued, errs = calculate(member, last)
    if not accrued:
        return "review", reasons + errs, None
    accrued = dict(accrued, capped_fraction=exact_pension(member, last, accrued["service_months"]))
    k, more = termination.assess(member, last, received, accrued)
    reasons += more
    if k["ita_cap_binds"]:
        reasons.append("Income Tax Regulations s. 8504 maximum binds or is unknown (plan 4.2)")
    # R84: the separate calculator, on the same record and request (never a figure computed above)
    k["second_calculator"] = second.check(k, member, last, received, source)
    gate = straight.decide({"member": member, "fields": x, "stated": last, "received": received, "receipt": receipt,
                            "source": source, "sender": sender, "subject": subject, "free_text": free_text,
                            "others": list(others), "history": None if history is None else list(history),
                            "reasons": list(reasons), "calc": k})
    k["straight_through"] = gate
    if gate["clean"]:
        k["sent_by"] = "the desk, with no reviewer: every fact confirmed on the old system and both calculators agree"
        return "clean", [], k
    return "review", reasons + straight.reason_lines(gate) + second.reason_lines(k["second_calculator"]), k
