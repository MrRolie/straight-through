"""The readings the member's election rests on, in one place: R19 to R28 of docs/termination.md section 12.

Approved by the author on 2026-12-01 (the author's card: every reading accepted as drafted, plan 9.13 adopted, and
every election goes to the reviewer). Each setting below is one reading, named by its R number; a later ruling is a
one-line change here plus its tests (tests/test_election.py) and the separate calculator's copy
(verify/election.py), whose agreement test fails until both say the same.
"""
from datetime import date, datetime, timedelta, timezone
from zoneinfo import ZoneInfo

# R27 (approved 2026-12-01): every legal date the desk derives from an instant is the calendar date here, on every
# path (retirement, termination, election). The model cost runs (intake-YYYY-MM-DD) are not legal dates and stay UTC.
LEGAL_TIMEZONE = "America/Toronto"

# R19 (approved 2026-12-01): the member receives the s. 113 statement this many days after the desk mailed it. A late
# answer is referred to the reviewer, never refused.
STATEMENT_RECEIVED_DAYS_AFTER_MAILING = 0

# R20 (approved 2026-12-01): "within 90 days from" a date counts that date as day 0, so the last day inside is day
# 90; the committee's 60 days (s. 99, last paragraph) and the s. 66 notice's 30 days count the same way.
WINDOW_LAST_DAY = 90
TRANSFER_DUE_DAYS = 60
NOTICE_REPLY_DAYS = 30

# R21 (approved 2026-12-01; plan 9.13, adopted that day): a transfer application needs the receiving
# institution's written acceptance; without it the election waits (a stop, not a flag).
ACCEPTANCE_REQUIRED = True

# R22 (approved 2026-12-01): a fifth anniversary after the transfer cutoff opens no transfer window (s. 99(2)(2));
# for a refund (s. 66, which sets no end) the anniversaries before the normal retirement date are listed.
ANNIVERSARIES_STOP_AT_CUTOFF = True
REFUND_ANNIVERSARIES_BEFORE_NRD = True

# R23 (approved 2026-12-01): the day the member "attains an age which is 10 years under normal retirement age"
# (s. 99(2)(3)): "transfer_cutoff" (NRD minus 10 years, as R3) or "birthday_55".
CUTOFF_WINDOW_FROM = "transfer_cutoff"

# R24 (approved 2026-12-01): no text requires the spouse's consent to a transfer. True would stop every transfer by
# a member with a spouse on record (the form asks for no consent).
SPOUSE_CONSENT_REQUIRED = False

# R26 (approved 2026-12-01): keeping the deferred pension is not an application (s. 69); a "keep" answer is entered
# and confirmed. False: the reviewer answers a "keep" by hand (no approval offered).
CONFIRM_KEEP = True

# R28 (approved 2026-12-01): a refund is two steps, the application then the committee's s. 66 notice; the formulas
# the notice offers (r. 6 s. 28(3)), each (English, French).
REFUND_FORMULAS = (
    ("in cash, subject to tax", "en espèces, imposable"),
    ("a transfer to a registered retirement savings plan (RRSP; r. 6 s. 28(3))",
     "un transfert à un régime enregistré d'épargne-retraite (REER ; r. 6, art. 28(3))"),
    ("a transfer to a registered retirement income fund (RRIF; r. 6 s. 28(3))",
     "un transfert à un fonds enregistré de revenu de retraite (FERR ; r. 6, art. 28(3))"),
    ("a transfer to the non-locked-in account of a voluntary retirement savings plan (VRSP; r. 6 s. 28(3))",
     "un transfert au compte non immobilisé d'un régime volontaire d'épargne-retraite (RVER ; r. 6, art. 28(3))"),
)

# Open question 4, ruled by the author on 2026-12-01: every election goes to the reviewer. False lets an election
# with no stop and no flag go out untouched (in practice a "keep" from the form). Before False is used, the desk
# must re-check the stops at entry: today it re-checks them only when the reviewer decides (section 12.10).
EVERY_ELECTION_TO_REVIEW = True


def legal_date(instant):
    """R27: the calendar date of an instant (an aware datetime, or 'YYYY-MM-DDTHH:MM:SSZ' in UTC) in Québec."""
    if isinstance(instant, str):
        instant = datetime.strptime(instant, "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=timezone.utc)
    return instant.astimezone(ZoneInfo(LEGAL_TIMEZONE)).date()


def legal_today():
    return legal_date(datetime.now(timezone.utc))


def statement_received(mailed):
    """R19: the day the member received the statement the desk mailed on `mailed` (a date)."""
    return mailed + timedelta(days=STATEMENT_RECEIVED_DAYS_AFTER_MAILING)


def window_end(start):
    """R20: the last day of a 90-day window that starts on `start`."""
    return start + timedelta(days=WINDOW_LAST_DAY)


def transfer_due(received):
    """R20: s. 99, last paragraph: the committee has 60 days from the receipt of the application."""
    return received + timedelta(days=TRANSFER_DUE_DAYS)


def notice_default(sent):
    """R20: s. 66, second paragraph: with no reply within 30 days of the notice's sending, the committee may refund."""
    return sent + timedelta(days=NOTICE_REPLY_DAYS)


def cutoff_window_start(transfer_cutoff, birthday_55):
    """R23: the day s. 99(2)(3)'s window opens."""
    return transfer_cutoff if CUTOFF_WINDOW_FROM == "transfer_cutoff" else birthday_55


def as_date(x):
    return x if isinstance(x, date) else date.fromisoformat(x)
