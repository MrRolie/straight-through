"""The readings the member's election rests on, in one place: R19 to R28 of docs/termination.md section 12. Below
them, the year-end recompute's R31 to R36 (the project's readings, chosen by the author from its proposals on
2026-12-01; docs/worked-examples.md, "Year-end recompute").

The project's readings, chosen by the author from its proposals on 2026-12-01 (every reading kept as drafted, plan
9.13 adopted, and every election goes to the reviewer). Each setting below is one reading, named by its R number; a
later change of reading is a one-line change here plus its tests (tests/test_election.py) and the separate calculator's copy
(verify/election.py), whose agreement test fails until both say the same.
"""
import os
from datetime import date, datetime, timedelta, timezone
from zoneinfo import ZoneInfo

# R27 (chosen by the author from the project's proposals, 2026-12-01): every legal date the desk derives from an instant is the calendar date here, on every
# path (retirement, termination, election). The model cost runs (intake-YYYY-MM-DD) are not legal dates and stay UTC.
LEGAL_TIMEZONE = "America/Toronto"

# R19 (chosen by the author from the project's proposals, 2026-12-01): the member receives the s. 113 statement this many days after the desk mailed it. A late
# answer is referred to the reviewer, never refused.
STATEMENT_RECEIVED_DAYS_AFTER_MAILING = 0

# R20 (chosen by the author from the project's proposals, 2026-12-01): "within 90 days from" a date counts that date as day 0, so the last day inside is day
# 90; the committee's 60 days (s. 99, last paragraph) and the s. 66 notice's 30 days count the same way.
WINDOW_LAST_DAY = 90
TRANSFER_DUE_DAYS = 60
NOTICE_REPLY_DAYS = 30

# R21 (chosen by the author from the project's proposals, 2026-12-01; plan 9.13, adopted that day): a transfer application needs the receiving
# institution's written acceptance; without it the election waits (a stop, not a flag).
ACCEPTANCE_REQUIRED = True

# R22 (chosen by the author from the project's proposals, 2026-12-01): a fifth anniversary after the transfer cutoff opens no transfer window (s. 99(2)(2));
# for a refund (s. 66, which sets no end) the anniversaries before the normal retirement date are listed.
ANNIVERSARIES_STOP_AT_CUTOFF = True
REFUND_ANNIVERSARIES_BEFORE_NRD = True

# R23 (chosen by the author from the project's proposals, 2026-12-01): the day the member "attains an age which is 10 years under normal retirement age"
# (s. 99(2)(3)): "transfer_cutoff" (NRD minus 10 years, as R3) or "birthday_55".
CUTOFF_WINDOW_FROM = "transfer_cutoff"

# R24 (chosen by the author from the project's proposals, 2026-12-01): no text requires the spouse's consent to a transfer. True would stop every transfer by
# a member with a spouse on record (the form asks for no consent).
SPOUSE_CONSENT_REQUIRED = False

# R26 (chosen by the author from the project's proposals, 2026-12-01): keeping the deferred pension is not an application (s. 69); a "keep" answer is entered
# and confirmed. False: the reviewer answers a "keep" by hand (no approval offered).
CONFIRM_KEEP = True

# R28 (chosen by the author from the project's proposals, 2026-12-01): a refund is two steps, the application then the committee's s. 66 notice; the formulas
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

# Open question 4, the author's choice of 2026-12-01 from the project's proposed options: every election goes to the
# reviewer. False lets an election
# with no stop and no flag go out untouched (in practice a "keep" from the form). Before False is used, the desk
# must re-check the stops at entry: today it re-checks them only when the reviewer decides (section 12.10).
EVERY_ELECTION_TO_REVIEW = True


# ---------------------------------------------------------------------------------------------------------------------
# The year-end recompute of an estimated retirement pension (plan 2.4, R30): readings R31 to R36, the project's,
# chosen by the author from its proposed options on 2026-12-01 (R31 "Final mark, alert at 45 days (Recommended)", R32 and R35 "Mail a
# short confirmation (Recommended)", R33 and R34 "Accept as drafted (Recommended)", the s. 163.1 reading of the
# amount to be recovered and every change to the reviewer included; R36 "Estimate until the final mark
# (Recommended)", built in calc.estimated_years). Drafted by the project the same day (docs/worked-examples.md,
# "Year-end recompute"); the choice changed no setting.
# Each setting is one reading; a different reading is a one-line change here plus its tests (tests/test_recompute.py)
# and the separate calculator's copy (verify/year_end.py), whose agreement test fails until both say the same.

# R31 (chosen by the author from the project's proposals, 2026-12-01): when an estimated year counts as closed. "final_mark": the Québec calendar year is over AND the
# old system's year-end screen (F10) marks the year final, i.e. the payroll's last pay is posted; the figure used is
# the base salary paid shown there. "fixed_date": on FIXED_CLOSE (month, day) of the next year, with the earnings on
# record that day, final mark or not. With "final_mark", a year over for FINAL_FIGURE_OVERDUE_DAYS with no final mark
# raises an alert to the reviewer; the recompute keeps waiting for the figure.
YEAR_CLOSED_BY = "final_mark"
FIXED_CLOSE = (1, 31)
FINAL_FIGURE_OVERDUE_DAYS = 45

# R32 (chosen by the author from the project's proposals, 2026-12-01): an unchanged amount. True: the member is mailed a short confirmation (the statement promised the
# estimate would be "confirmed after the last pay"). False: the confirmation is only recorded on the desk.
CONFIRM_UNCHANGED_BY_MAIL = True

# R33 (chosen by the author from the project's proposals, 2026-12-01): a changed amount where payments were made at the estimate. Neither text read (the Act, CQLR c
# R-15.1, and its regulation r. 6, cached copies) provides for a pension paid at an estimate; see the section cited.
# ADJUST_FROM "retirement_date": the revised amount is the pension from its start, so each monthly payment made at the
# estimate (one on the first of each month from the retirement date) is short or over by the monthly difference. The
# payments are counted to the desk's day on the reviewer's page and the unmailed statement (recompute.recount,
# desk.shown); an approval holds only for the count it saw, and a payment between approval and mailing sends the case
# back to the reviewer, so the mailed adjustment counts every payment before the first at the revised amount, as
# r. 6 s. 15.20 counts them; "next_payment": past payments stand and the revised amount applies from the next payment.
# ARREARS_INTEREST_RATE None: no interest on the difference (no text read provides any for a pension's arrears).
# Arrears are paid with the first payment at the revised amount, as r. 6 s. 15.20, third paragraph, provides for an
# adjusted variable payment life pension (by analogy only; no text read sets it for this pension).
# OVERPAYMENT_RECOVERY "offset_s163_1": an overpayment is a debt toward the pension fund, offset against the later
# payments within Act s. 163.1's limit (each payment reduced by the greater of 25% of it and 1/12 of the amount to
# recover, at most 50% of it; up to 100% with the member's written consent), the limit cut to the cent since the Act
# sets a ceiling. "The amount to recover" is read as the debt when the deductions are set, so one limit holds to the
# last payment (not what is still owed before each one); "reviewer": no schedule is drafted.
ADJUST_FROM = "retirement_date"
ARREARS_INTEREST_RATE = None
OVERPAYMENT_RECOVERY = "offset_s163_1"
OFFSET_SHARE, OFFSET_TWELFTH_CAP = "0.25", "0.50"            # Act s. 163.1 (1) and (2)

# R34 (chosen by the author from the project's proposals, 2026-12-01): which changed amounts go to the reviewer. True sends them; False lets the revised statement go out
# untouched (entered in the old system, then mailed). Any other reason (a record that changed, a legal check, the
# s. 8504 cap) sends the case to the reviewer whatever these say.
REVIEW_LOWER = True
REVIEW_HIGHER = True

# R35 (chosen by the author from the project's proposals, 2026-12-01): "unchanged" compares the amounts paid, to the cent: the monthly and the annual pension. A final
# figure that moves the FAE but neither amount is unchanged.
UNCHANGED_COMPARES = ("monthly", "annual")

# R36 (chosen by the author from the project's proposals, 2026-12-01, "Estimate until the final mark (Recommended)"): a year counts as an estimate until the
# old system marks it final (plan 2.4 as amended that day), read through the robot like the recompute's figure, not
# from the calendar; a record without the year-end screen counts every year with earnings as an estimate. Built in
# `calc.estimated_years`, no setting: a request received in January before the mark gets the Estimate row and is
# recomputed like the others.


# ---------------------------------------------------------------------------------------------------------------------
# Plan 9.12 as amended 2026-12-02 (the author's choice from the project's proposed options, "Amend 9.12"): a termination goes straight through only when
# every fact is confirmed on the old system and the two calculators agree to the cent; anything else still goes to the
# reviewer. R77 to R86 are the project's drafting of that choice: the project's reading. Each setting is
# one reading; a different reading is a one-line change here plus its tests (tests/test_straight.py). Each check is in
# straight.py; the case is clean only when every check in straight.REQUIRED has run and holds.

# R77 (the project's reading): the amended rule is in force. False: every termination goes to the reviewer, as plan 9.12 read
# before 2026-12-02.
TERMINATION_STRAIGHT_THROUGH = True

# R78 (the project's reading): "the last day confirmed on the old system by the employer". The old system's employment screen
# (F9) is kept from the employer's notices, so a status TERMINE with a last day is the employer's confirmation. The
# last day the request states must equal it, and must not be after the day the request was received.
CONFIRM_LAST_DAY_ON_RECORD = True

# R79 (the project's reading): the record found, the identity matching: the member number found in the old system; the surname
# and the date of birth stated and equal to the record; by email, sent from the address on record (plan 8.3); and a
# spouse, where the member states one, as the record shows (the record sets the form, plan 6).
CONFIRM_IDENTITY = True

# R80 (the project's reading): the earnings final for every year used. Each final-average-earnings year with a month of
# membership has earnings on record, marked final on the old system's year-end screen (F10) at the figure the
# earnings screen shows (plan 2.4; R30, R36).
CONFIRM_FINAL_EARNINGS = True

# R81 (the project's reading): no member question: none read by the model, and no question mark in what the member wrote
# (the email's subject or body, or the form's comment box). A question written without a question mark rests on the
# model alone (README, Limits); R86 adds the model's notes.
NO_MEMBER_QUESTION = True

# R81 as amended (the project's reading; 2026-12-02): on a termination, a reading whose whole text only asks to be sent the
# statement ("Please send me my termination statement.", "Merci de m'envoyer le relevé prévu.") is the request itself,
# not a question, in the fixed forms of calc.STATEMENT_ASK; anything more keeps it a question, and a "?" anywhere in
# what the member wrote still stops the case. Since the stricter rule (same day): the member's own words must also
# hold a listed form of the request and consist of nothing else but sentences the desk accounts for (an allow-list:
# greetings, sign-offs, the record's name, the member's own facts in listed shapes; calc.member_asks_only_for_statement),
# and any line starting with ">" keeps the question, so the model's paraphrase alone never clears a stop. False: any
# reading in `member_questions` is a question, as before.
STATEMENT_ASK_IS_NO_QUESTION = True

# R82 (the project's reading; widened 2026-12-02 after review): no other case on the member, in ANY state, closed included: an
# election, a year-end recompute, a retirement, the same request again, or a termination a reviewer rejected to answer
# by hand. A member the desk has dealt with before is for a person. The member number is matched without regard to
# case or spaces. (It sees only the cases already read: README, Limits.)
NO_OTHER_OPEN_CASE = True

# R83 (the project's reading): no desk reason of any kind. Every reason the termination path gives (the R3 window, R13, a value
# not computable or not bounded, a refund right or one to be determined, the s. 8504 cap, a record in the old system's
# register or a register not read in full, a postponed pension, a date not written in the request, a spouse that
# contradicts the record) sends the case to the reviewer, as before. Since the author's choices of 2026-12-02 from the
# project's proposed options the s. 8517 limit inside the range is no reason, and past the cutoff the 58(5)(b), (g)
# and R14 items are settled by the register and the s. 66 test; that the value of a member past the cutoff cannot be
# transferred (Act s. 99) is a line of the statement, not a reason (the project's count, 2026-12-02, not among the
# author's choices: it was counted as one before). With PAST_CUTOFF_STRAIGHT_THROUGH_R88 off, every case past the cutoff
# carries the reason "R88 and R89 not adopted".
NO_DESK_REASON = True

# R84 (the project's reading), not a setting: "both calculators agree to the cent" (second.py). The separate calculator
# (verify/termination.py) runs on every termination the desk computes, from the same record and request; the two
# agree when every figure the statement prints is equal at the precision printed (money to the cent; dates, months,
# the rates; the s. 8517 age and factor at the four places printed; the refund answer), and the separate calculator
# gives no reason of its own. A figure only one side has, an error or a timeout is not agreement. Added 2026-12-02
# after review: every figure of the case's kind must be present on both sides (none skipped), and the statement as it
# will be mailed (rendered from the stored calculation by the same code that mails it) is read back line by line, each
# printed figure checked against the separate calculator's, the form against the record's spouse, and the plan's own
# dated lines against the plan data (printed.py). The read-back checks the computed figures and the record's dates
# only; the statement's prose (the form's wording, "a year"/"a month", the deadlines, the name) is pinned only by
# the golden statements at test time (tests/golden/termination-statement-*). Agreement cannot catch an error in
# what both read: README, Limits.

# R85 (the project's reading; added 2026-12-02 after review): the day received is dated by the mailbox (an email's INTERNALDATE)
# or by the form (n8n's submission time), never by the desk's registration fallback; a test run's set clock counts
# only where the desk allows one (DESK_CLOCK_SETTABLE). The day received sets the start options printed, and both
# calculators take it from the desk, so their agreement cannot confirm it.
CONFIRM_RECEIPT_DATED = True

# R86 (the project's reading; added 2026-12-02 after review): no note from the model. The model is asked for "anything odd
# (contradictions, corrections in the text)"; with no reviewer, a note would reach nobody, so any note stops the case.
# Its cost, measured on the 2026-12-02 runs: the model filled `notes` on 34 of 233 terminations, mostly a paraphrase of
# the stated date; 3 of the 15 emails the labels call clean carried one (all 3 already held by "the member asks").
# With that prompt fixed, R86 alone would hold back about 1 clean email in 5. The cheaper course is a prompt that fills
# `notes` only for contradictions and corrections, tuned on a tune split and measured on a new held-out one.
NO_MODEL_NOTE = True


# ---------------------------------------------------------------------------------------------------------------------
# The author's choices of 2026-12-02 from the project's proposed options, three on the termination path
# (docs/termination.md sections 8, 9, 11; R14, R15's not-built items, the s. 8517 reason); the readings they left to
# draft are R87 to R89, the project's reading (R88 and R89 adopted 2026-12-03).

# "Add records to old system" (the author's choice of 2026-12-02 from the project's proposed options): the old system keeps a register (screen F11) of the
# records r. 6 s. 58(5)(b) and (g) need: an early benefit, a seizure, a transfer or partition of benefits, a transfer in,
# a purchase of past service. "None", read by the robot from the whole register, counts as confirmed; any record sends
# the case to the reviewer; a register not read, or read in part, is not "none" (straight.no_benefit_record).
CONFIRM_NO_BENEFIT_RECORD = True

# R87 (the project's reading): the register counts for every termination, with a transfer right too, not only for the 58(5)
# statement past the cutoff: a seizure or a partition bears on a transfer value as much. It only adds routes to the
# reviewer. False: only a case past the cutoff needs the register read and empty.
RECORDS_ON_EVERY_TERMINATION = True

# R90 (the project's reading, adopted 2026-12-03): the register counts on EVERY case that could go out with no person
# or be drafted "approve", not only on terminations: a retirement, a year-end recompute and an answer to a termination
# statement read it too (calc.REGISTER_KINDS). Any record stops the case: it goes to the reviewer, and the draft is
# R-D4, refer: specialist, no letter. A register not read, or read in part, stops it too: a person decides. The basis
# for a termination is r. 6 s. 58(5)(b) and (g), as before; for a retirement the fail-safe needs no reading of the
# record's effect (a partition or a seizure reduces the pension, an early benefit is set off: a specialist computes
# that), only that the desk does not compute what it cannot read. On, a termination's gate reads the register
# whatever CONFIRM_NO_BENEFIT_RECORD and R87 say (straight.no_benefit_record). The register read again just before
# mailing (desk.register_changed) applies to every mailing of every kind, a reviewer's letter included, as it did to a
# termination's; a case with no reviewer's decision that does not hold at mailing goes to the reviewer, judged again.
# Found on a filmed
# retirement (2026-12-03): a surname typo drafted "approve" and mailed with an early benefit on the register that no
# one read. False: only a termination reads the register, as from 2026-12-02 to 2026-12-03.
REGISTER_ON_EVERY_CASE = True

# R91 (the project's reading, adopted 2026-12-03): plan 8.3 compares what the MEMBER wrote with the record, so on a
# request with free text (an email, of any kind) the surname and the member number the model read must be written in
# the member's own lines (calc.member_words: the subject and the body less its ">" quoted lines), as the dates already
# must be. The surname is compared through calc.name_key (accents and case set aside, hyphens and apostrophes as
# spaces) as a run of whole words (calc.name_written); the number with case and spaces set aside, as a whole token
# (calc.number_written). Not written: the reason "the surname read (X) is not written in the request as such" (or the
# member number's), the case goes to a person, and the drafts know no row for that line, so a person decides. The form
# is unaffected: its fields are typed by the member. Found on a filmed take (2026-12-03): a signature "Oullet" was read
# "Ouillet", and the reviewer's line quoted the model's spelling, not the member's; the converse, a misspelt signature
# read as the record's spelling, would have matched plan 8.3 and gone out with no person. R91 finds the name, not whose
# name it is: R91b below covers the record's spelling written elsewhere. Answers rely on EVERY_ELECTION_TO_REVIEW (a
# statement pasted without ">" writes the record's name and number); a year-end recompute has no member text and rests
# on its retirement case's check. False: the model's reading of the two is trusted, as before 2026-12-03.
IDENTITY_READ_WRITTEN = True

# R91b (the project's reading, adopted 2026-12-03, after the review of R91): R91 finds the surname read wherever it is
# written in the member's lines, not whose it is, so a signature misspelt "Bélange" read as the record's "Bélanger"
# still passed when "Bélanger" stood in a forwarded letter, a spouse's name or a common word ("côté" for Côté). A stop
# that reads no model output: any word or compound in the member's own lines (calc.member_words, email addresses cut
# out), and any two neighbouring pieces of a line read joined ("Ouel let", "Ouel.let"), whose calc.near_key (name_key,
# figures dropped) is within NEAR_SURNAME_EDITS letters (calc.osa, the typo row's measure) of the record's surname, at
# least NEAR_SURNAME_MIN_LETTERS long, and not equal to it, sends the case to a person with the line "a name close to
# the surname on record is written in the request ('X'): a person confirms (plan 8.3)"; a compound or pair one part of
# which is the record's spelling ("Ouellet's") is skipped. The drafts read that line as the surname typo row (R37:
# approve, the reviewer's act; every other row and R-D4 still apply). Not caught by it: a correcting model with no near
# spelling in the text (docs/termination.md, R91b, lists the shapes).
# False: R91 alone.
NEAR_SURNAME_STOPS = True
NEAR_SURNAME_EDITS = 2
NEAR_SURNAME_MIN_LETTERS = 4
# A surname of this many letters or fewer is near within 1 letter only (0: every surname within NEAR_SURNAME_EDITS).
# Chosen on the generator's splits, in-sample (docs/measurements/identity-check-labels.md, the variants table): within
# 2 letters for every surname held 26 of 291 clean requests for ordinary words ("Date" for Côté, "born" for Morin);
# this holds 2, catches the same typos, and misses a 2-letter typo of a short surname ("Mroni" for Morin).
NEAR_SURNAME_SHORT_LETTERS = 5

# R92 (the project's reading, adopted 2026-12-04, version 3.0): each case that enters a benefit file sets the member's
# status in the old system on that file (screen 05; member_status.py, docs/termination.md R92): a retirement RETRAITE with
# the pension in pay and its form, a termination TERMINE with the deferred pension, an answer DIFFERE, TRANSFERE or
# REMBOURSE, a recompute that changes the pension RETRAITE with the revised amount; a case with no file changes
# nothing. Written on the statement's leg after the mailing's own checks; nothing is mailed until the status read back
# from the old system equals the desk's row. False: no status is written, as before version 3.0.
STATUS_UPDATE = True

# R93 (the project's reading, adopted 2026-12-04, version 3.1): while a read the model made is not written in the request
# (the line "the <field> read (X) is not written in the request as such": the retirement date, the last day, the date
# of birth, and with R91 the surname and the member number; calc.unwritten_reads), the reviewer cannot approve: the
# Approve button and an "approve" draft are refused (desk.decide), and an approval that reaches the old system's entry
# or the mailing with such a read standing is sent back to the reviewer before the robot writes (desk.entry_refusal,
# checked just before the robot's entry; the release, before its status). The reviewer first corrects the field (types the value
# the member wrote) or confirms it as read, each recorded with who and when (the case's `read_acts`); the case is then
# judged again on the fields as settled (the rule check, the calculation, the separate calculator where it runs, a new
# draft) and approval is offered. A member number may only be confirmed, or corrected to the number of the record the
# robot read: another number is another member, whose record was never read. Found on case 0011 of status_heldout: a
# last day "02/10/2026" read as 10 February; approve would have mailed a statement computed on it. False: approval is
# offered whatever the reads, as before version 3.1.
READ_SETTLED_BEFORE_APPROVAL = True


def _switch(name):
    """A deployment switch from the desk's environment: "1" on, "0" or empty off; any other value stops the desk at
    start (a switch misread as off would send cases out with no person)."""
    v = os.environ.get(name, "").strip()
    if v not in ("", "0", "1"):
        raise ValueError(f"{name} must be 0 or 1, not {v!r}")
    return v == "1"


# SIGN_OFF_EVERY_CASE (version 3.1; a plan's choice, set in .env, default off): on, nothing is entered in the old system or
# mailed without a person's approval. Every case the desk assesses goes to the reviewer with the reason "the plan keeps
# a final sign-off" besides its own; one that would have gone straight through is drafted "approve" with its computed
# statement ready, and the reviewer's approval runs the same path (the entry, the status, its read-back, the mail). A
# recompute that waits for its final figure, or one recorded as unchanged with nothing to mail (R32), is not routed:
# it enters and mails nothing. The desk checks before the robot writes (desk.entry_refusal before the entry, the
# release before the status, the mailing before the mail), so a case assessed clean before the switch was turned on
# and driven again goes back to the reviewer, not into the old system. Off: the routes are unchanged; a case the
# entry would refuse goes back to the reviewer before the robot writes (version 3.1), not after.
SIGN_OFF_EVERY_CASE = _switch("SIGN_OFF_EVERY_CASE")

# R14 as chosen, "s. 66: compute value, run test" (the author's choice of 2026-12-02 from the project's proposed
# options): past the transfer cutoff the
# value of the deferred pension is computed (sections 5 and 6; R88 the basis) and the Act s. 66 test run on it (its
# first paragraph: a member who ceases to be active, value under 20% of the MPE, before a pension commences; no age
# limit in its words). False: no value past the cutoff, and the reviewer checks s. 66 (R14 as read before).
PAST_CUTOFF_REFUND_TEST = True

# "s. 8517 inside range may go out" (the author's choice of 2026-12-02 from the project's proposed options): the s. 8517 limit falling inside the value
# range is no reason for the reviewer; the statement prints the cash part at both ends and says the limit is recomputed
# at the transfer. True: the reason, as the desk gave it from version 1 to 2.5.
S8517_INSIDE_RANGE_IS_REASON = False

# R88 and R89 decide what a case past the cutoff is sent with: R88 the value the s. 66 answer rests on, R89 the 58(2)
# line printed. Both are the project's reading, adopted 2026-12-03 as drafted. True (in force since 2026-12-03): such a
# case goes straight through when nothing else stops it, as term_heldout4 was run (2026-12-02). False (in force from
# 2026-12-02 to 2026-12-03): every case past the transfer cutoff goes to the reviewer, its value and s. 66 answer
# computed and shown, with the reason "R88 and R89 not adopted", and the gate's own check holds it.
PAST_CUTOFF_STRAIGHT_THROUGH_R88 = True

# R88 (the project's reading, adopted 2026-12-03), not a setting: the value tested past the cutoff is the s. 61 value on
# the basis sections 5 and 6 give every value (Act s. 61; r. 6 s. 67.4; SOP 3520 to 3540, with 3530.06, which names
# "deferred pensions for a plan member who may also be entitled to an immediate pension"): at the termination date, on
# R11's candidates, at both ends of the band; R13's reason where the member is already unreduced at that date. Both
# calculators share this basis, so their agreement cannot test it.
# R89 (the project's reading, adopted 2026-12-03), not a setting: the 58(2) line past the cutoff prints the threshold
# and the test's answer, never the value (R15: the 58(5) statement shows no value); "entitled" says the committee gives
# the amount.


# ---------------------------------------------------------------------------------------------------------------------
# The reviewer's drafts (version 2.7; drafts.py). The author's choices of 2026-12-02 from the project's proposed
# options: "Code drafts, model on Qs" (every
# case routed to the reviewer gets a draft: the resolution decided by code from the desk's reasons, the letter written
# by a code template, a model drafting only an answer to a member's question that the plan text answers, behind a
# check). The project's readings, chosen by the author from its proposals that day: R37 to R47 as drafted (the resolution for each fault: the table below, one
# row per fault), R49 and R52 as below, and "a letter never states what the record holds that the member did not
# write (it asks)". Each row is one setting; a different reading is a one-line change here plus its tests
# (tests/test_drafts.py), and the labelled set's copy (labelled/generate.py, DRAFT_TRUTH), whose agreement test
# fails until both say the same.

# R37 to R47 (chosen by the author from the project's proposals, 2026-12-02, as drafted): fault -> (resolution, what to ask or whom to refer to, letter).
# A resolution is "approve" (the statement the desk drafted goes out), "ask" (a letter asks the member), "confirm"
# (a letter to the address on record asks the member to confirm the request is theirs), "decline" (a letter says why
# the request cannot be granted), or "refer" (to a queue of people; no letter).
FAULT_RESOLUTIONS = {
    "surname_typo": ("approve", None, False),         # R37: 1-2 letters off; number, birth date and address match
    "date_of_birth": ("ask", "date_of_birth", True),  # R38: no birth date, or a birth date not the record's
    "spouse": ("ask", "spouse", True),                # R39: spouse not stated, or contradicts the record
    "not_first": ("ask", "start_first", True),        # R40: a retirement date not on a first of a month
    "sender": ("confirm", "sender", True),            # R41: not from the address on record: asked at that address
    "under_55": ("decline", "under_55", True),        # R42: under 55 at the date asked
    "postponed": ("refer", "specialist", False),      # R43: starts after the normal retirement date
    "deferred_start": ("refer", "specialist", False),  # R43: a deferred member's start
    "last_day_nrd": ("refer", "specialist", False),   # R43: a last day on or after the normal retirement date
    "question": ("approve", None, None),              # R44: a question only: approve; the question to a person (or a
                                                      # checked answer from the plan: R-D2, below; R48 and R51, which
                                                      # would say who answers, were not chosen)
    "last_day_unconfirmed": ("refer", "employer", False),  # R45: a termination whose last day the record does not
                                                           # confirm, or no record of it (R45's other row, a confirmed
                                                           # last day, is now routed by plan 9.12 as amended)
    "address_change": ("refer", "records", False),    # R46: an address change
    "no_last_day": ("ask", "last_day", True),         # R47: leaving, no last day stated
    "benefit_record": ("refer", "specialist", False),  # R-D4: a record on the old system's register (F11): the
                                                       # record changes the benefit (r. 6 s. 58(5)(b), (g))
    "sign_off": ("approve", None, False),             # SIGN_OFF_EVERY_CASE (version 3.1): the plan keeps a final
                                                      # sign-off; alone, the computed statement is drafted "approve";
                                                      # with any other fault, that fault's row decides (R52)
}
# R-D4 (the project's reading, 2026-12-03): a record on the old system's register (an early benefit, a seizure, a
# transfer or partition of benefits, a transfer in, a purchase of past service) is referred to the specialist, with no
# letter: the record changes the benefit the statement shows (r. 6 s. 58(5)(b), (g)), which neither a letter to the
# member nor the reviewer's check of the drafted statement settles. A register not read in full is not a record: a
# person decides. The past-cutoff hold (straight.no_unapproved_reading) is in no row: it fails only with
# PAST_CUTOFF_STRAIGHT_THROUGH_R88 off, and then a person decides.
# Not in the table, so "a person decides" (the project's reading, fail-safe): a surname more than
# SURNAME_TYPO_LETTERS off the record's, a member number and a name that point to different records, a member number
# not found, any reason no pattern in drafts.py knows. R41's "wrong person", first under R52, is the sender only.
# A retirement request with no start date is in no row either: a person decides, even when it mentions an address
# (read as R46's address change before, so the start date was never asked; the project's reading).
# The surname typo (R37 to R47, "1-2 letters"): the stated surname is this many letters or fewer from the record's
# (insertions, deletions, substitutions, a swap of two neighbours counting one).
SURNAME_TYPO_LETTERS = 2

# R52 (chosen by the author from the project's proposals, 2026-12-02): with two faults or more, the first resolution in this order wins: the wrong person first,
# then decline, then refer, then ask, then the reviewer's check (approve). Every ask of the case goes in one letter.
RESOLUTION_ORDER = ("confirm", "decline", "refer", "ask", "approve")

# R49 (chosen by the author from the project's proposals, 2026-12-02): a termination whose last day is not confirmed and falls on or after the normal retirement
# date goes to the employer first (the specialist after). The order of the other queues is the project's reading:
# employer, then specialist, then records.
REFER_ORDER = ("employer", "specialist", "records")

# The author's choice (2026-12-02, from the project's proposed options): a letter never states what the record holds that the member did not write; it
# asks. The letter's check refuses a letter that does (drafts.letter_checks), the name on record excepted (a letter is
# addressed to the member by name).
LETTER_STATES_NO_RECORD_FACT = True

# R-D1 (the project's reading): under a resolution that sends no statement now (confirm, decline, refer, ask), a
# reason about the statement's own figures or lines (a legal check, a limit, the value, the lines a person adds) does
# not stop the draft: the case is assessed again, with every check, before any statement goes out (the member's reply
# is a case of its own). Under "approve" every reason must be one the table knows. False: any such reason means "a
# person decides".
STATEMENT_REASONS_WAIT = True

# R-D2 (the project's reading; extractive since the review of 2026-12-02): the answer to a member's question is
# the plan's own text of the sections chosen (without the plan's dated editorial notes), in a fixed frame, so it cannot
# say the opposite of the plan. The model only chooses the sections. The code allows a choice only when
# (drafts.question_plan, answer_checks):
#   - the question is in one topic the plan answers for the case's kind (QUESTION_TOPICS), and the chosen sections are
#     among the topic's;
#   - the sections apply to the member's record (SECTION_APPLIES: 6.1 with a spouse, 6.2 without);
#   - every word of the question is a function word or is found in the sections, as written, by its first five letters
#     for a word of six or more, or through EQUIVALENTS (uncovered: an allow-list, so what the plan does not settle
#     goes to a person);
#   - two draws choose the same, and the printed text passes the letter checks.
# Whether the sections answer what this member asked is not checked beyond that: the reviewer reads them. Any doubt: a
# person answers. False: every question goes to a person.
MODEL_ANSWERS_QUESTIONS = True
ANSWER_DRAWS = 2

# R-D3 (the project's reading, after the draft_tune run): a termination's note from the reading model (R86 stops
# straight-through on it) is shown on the draft, never a stop for the draft: the model's notes are shown to the
# reviewer, never used to route (docs/problem.md, item 1). True: any note means "a person decides".
MODEL_NOTE_STOPS_DRAFT = False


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
