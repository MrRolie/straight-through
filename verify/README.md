# verify: the independent pension oracle

**FICTIONAL.** The plan, its sponsor and every member in these tests are invented. Nothing here is actuarial or
legal advice.

`oracle.py` computes the expected retirement pension of a member of the invented plan in `plan/plan-text.md`;
`legal.py` adds the two legal checks of `docs/legal-checks.md` (s. 8503(3)(c)(ii) and s. 72);
`termination.py` computes a termination of active membership from `docs/termination.md` and plan section 9. They are written
from the plan text, that specification, the published figures below, `rules/rates-statcan.json`, the CIA
Standards of Practice (3530, 3540) and the CIA's CPM2014 workbook only, and share no code with the automation
they measure. Its expected amounts are the reference a labelled test set is scored against, so where the plan is
ambiguous it implements one stated reading (below) rather than guessing silently.

Run the hand-worked cases: `python3 -I verify/test_oracle.py -v` and `python3 -I verify/test_legal.py -v`, or
`python3 -I -m unittest discover -s verify -p 'test_*.py'` (standard library only). The s. 72 tests that need the
CIA workbook are skipped, with a message, when it is absent.

## Figures supplied

Canada Revenue Agency figures, read from canada.ca on 2026-11-25:

| Year | YMPE | Defined benefit limit |
|---|---|---|
| 2023 | 66,600 | (not needed) |
| 2024 | 68,500 | 3,610.00 |
| 2025 | 71,300 | 3,756.67 |
| 2026 | 74,600 | 3,932.22 |
| 2027 | 76,700 | 4,043.33 |

**Supported retirement years: 2026 and 2027.** A pension starting in year Y needs the YMPE for Y-3, Y-2 and Y-1
(2.5) and the defined benefit limit for Y (4.2). Only Y = 2026 and 2027 have all four (the 2023 YMPE, from the same
page, was supplied on 2026-12-01 so that the year-end recompute's agreement test can cover a pension that started in
2026). For any other year, a case that
reaches the amount calculation raises `UnsupportedYear`, a refusal and not a case outcome: the oracle never
fills a figure it was not given. Cases stopped earlier by a gate that needs no figure (not the 1st, on or before
joining, under 55, postponed; see "No amount") return normally in any year.

## Interface

`expected(member, retirement_date) -> dict`, where `member` is
`{"dob": "YYYY-MM-DD", "joined": "YYYY-MM-DD", "earnings": {"YYYY": amount}, "spouse": object or null}`.
`python3 verify/oracle.py < request.json` does the same for `{"member": ..., "retirement_date": ...}`.

Every value returned is JSON-safe. The pension arithmetic is exact (Python fractions, inputs taken from their
decimal text); amounts are strings with trailing zeros dropped (`"11895"`, `"0.0025"`), every digit when the
decimal terminates, 40 significant digits when it repeats (thirds). `monthly` is a string with exactly two
decimals, rounded half up from the exact value.

| Key | Type | Meaning |
|---|---|---|
| `retirement_date` | ISO string | the requested date |
| `eligible` | bool | the plan permits a pension to start on this date (see "No amount") |
| `referrals` | list of strings | sections that send the case to a reviewer: `plan 5.1`, `plan 7.1`, `plan 4.2 / ITR s. 8504`, `plan 8.2`, `plan 2.2`, `plan 2.4` |
| `form_code` | string | `JS60` with a spouse (6.1), else `G060` (6.2) |
| `age_months`, `service_months` | int | complete months at the retirement date (2.2, 2.6) |
| `points_months` | int | age + service in complete months (2.6); 85 points = 1020 |
| `normal_retirement_date` | ISO string | 2.1 |
| `birthday_62` | ISO string | the 62nd birthday (5.2, 5.3) |
| `points_85_date` | ISO string or null | the date 85 points would be reached; null when not needed |
| `reduction_months` | int or null | complete months of 5.3 |
| `reduction` | decimal string or null | 0.0025 x reduction months |
| `fae_years` | list of int or null | the three calendar years of 2.4 |
| `fae_months` | object or null | months of membership in each FAE year, the weights of R18 |
| `fae`, `average_ympe` | decimal string or null | exact; 40 significant digits when the decimal repeats |
| `normal_annual` | decimal string or null | 4.1, unrounded, before the cap and the reduction |
| `s8504_limit` | decimal string or null | defined benefit limit x credited service years |
| `s8504_binds` | bool or null | `normal_annual` > `s8504_limit` |
| `annual` | decimal string or null | min(normal_annual, limit) x (1 - reduction), unrounded |
| `monthly` | string or null | `annual` / 12 rounded half-up to cents, once |
| `s8503` | object or null | s. 8503(3)(c)(ii); null when there is no amount (see "Legal checks") |
| `s72` | object or null | s. 72; null when there is no amount (see "Legal checks") |

### No amount

Money fields (`fae` onward, as applicable) are null when the plan gives no amount to pay:

| Case | `eligible` | `referrals` | money |
|---|---|---|---|
| retirement date not the 1st of a month | false | `plan 8.2` | null |
| retirement date on or before the joining date | false | `plan 2.2` | null |
| under 55 at the retirement date | false | `plan 5.1` | null |
| after the normal retirement date | true | `plan 7.1` | null (the plan defines no postponed amount) |
| an FAE year missing from `earnings` | true | `plan 2.4` | null |
| s. 8504 binds | true | `plan 4.2 / ITR s. 8504` | the capped amount |

The gates are checked in the order of this table; the first that applies returns.

## Ambiguities and the readings chosen

Every reading below is the project's; no person reviewed them line by line. Readings 1 to 11 were the oracle's own;
the author chose the option to keep them as drafted on 2026-11-25 ("the rest as drafted", which covers reading 1, the
29 February birthday), after choosing reading 3 (complete months) from the project's options the same day. Readings
12 to 27 (legal checks) and 28 and 29 (R17, R18) were kept as drafted by the author's choice of 2026-11-27 ("accept
as drafted"), except reading 23, which stays the project's bounding reading. The termination readings T1 to T15
restate the specification or were kept as drafted by the author's choices (marked one by one in that section); T15
as revised and T16 follow the author's choice of 2026-12-02 from the project's proposed options, and T16's basis (the
spec's R88) is the project's reading, adopted on 2026-12-03. Reading 23 is the project's
bounding reading; a disagreement with the automation on it is a reading difference to be settled, not a bug on either
side.

1. **Month arithmetic at month ends (29 February births, joins on the 29th to 31st).** The plan counts
   "complete months" but does not say when a month is complete if the start day does not exist in the end
   month. Reading: the anniversary falls on the last day of that month (a 29 February birthday falls on
   28 February in a common year). Because retirement dates are always the 1st, this changes no age or service
   count at the retirement date; it changes the 62nd and 65th birthdays and the 85-point date. For a
   29 February 1964 birth the normal retirement date is 1 March 2029 (it would be 1 April 2029 if the
   birthday fell on 1 March). This reading is not checked against any interpretation statute.
2. **"First day of the month following the member's 65th birthday" for a birthday on the 1st.** Read
   literally: born 1 March, the normal retirement date is 1 April, not 1 March.
3. **The date 85 points is reached falling mid-month.** Points change on the birth and joining anniversary
   days, which may be mid-month. Reading (the author's choice of 2026-11-25 from the project's options: complete
   months): the "date the
   member would reach 85 points" is that exact calendar day, and 5.3 counts complete months from the
   retirement date to it. Example: points 1019 on 1 March, 1020
   on 15 March: 0 complete months, no reduction. The other reading (the first 1st of a month on which points
   are at least 85) would give 1 month.
4. **The 62nd birthday falling mid-month.** Same treatment: complete months to the birthday itself. A member
   retiring on 1 March with a 20 March 62nd birthday is under 62 (5.2 does not apply) but has 0 complete
   months of reduction, so the pension is unreduced.
5. **"Would reach 85 points".** Reading: as if the member stayed in service, so both age and service keep
   accruing after the retirement date (points rise by about two a month). The other reading (service frozen
   at retirement, points rise by one a month) gives a later date and a larger reduction.
6. **s. 8504 limit.** Implemented as the defined benefit limit for the calendar year the pension starts,
   multiplied by credited service in years (months / 12). It does not implement the other terms of s. 8504
   (for example the compensation-based term, or any early-retirement adjustment of the limit). This is the
   oracle's reading and has not been checked against the regulation's text.
7. **Cap before or after the early-retirement reduction.** 4.2 sits in section 4 and 5.3 reduces "the pension
   of section 4". Reading: cap the normal pension first, then reduce. `s8504_binds` therefore compares the
   unreduced normal pension to the limit; a case can be referred even when the reduced amount is under the
   limit.
8. **Rounding.** Intermediates are exact (fractions), never rounded. The monthly amount is `annual / 12`
   rounded half up to cents, once, from the exact value (so an exact half cent always rounds up). Rounding the annual pension to cents first can change the monthly cent (a test shows
   972.59 against 972.60).
9. **FAE when a year has no earnings record.** *(Since R18, 2026-11-26: only a year with at least one month of
   membership needs an earnings record; a year of weight 0 is not read.)* The plan does not say whether a missing year counts as zero or
   is dropped from the average. Reading: neither; the case is referred under 2.4 with no amount.
10. **`eligible` for postponed retirement and a binding limit.** Reading: the plan permits these pensions, so
    `eligible` is true; the referral list carries the reviewer step.
11. **A spouse.** Any non-null `spouse` value counts as a spouse at the retirement date (6.1); the oracle does
    not test the spouse's own data.

## Legal checks (`legal.py`)

Both run whenever an amount is computed; a case that fails either gains a referral (`ITR s. 8503(3)(c)(ii)`,
`SPPA s. 72`).

**`s8503`**: `x` (section-4 pension after the s. 8504 cap), `dates` (A: 60th birthday, B: 30 years of credited
service, C: age plus service reaches 80; null when C is not reached before A or B), `earliest_date`, `clause`,
`y_months`, `limit` = x x (1 - 0.0025 x Y), `annual`, `pass` (annual <= limit). Exact decimals as strings.

**`s72`**: `applicable` (false when the start date is the normal retirement date), `rates_month`, `i7_annual`,
`iL_annual`, `deferral_months`, `spouse_table`, `member_sex`, `corners` (one per spread corner and member table:
`member_table`, `s1`, `s2`, `i_first_10`, `i_after_10`, `early_value`, `normal_value`, `margin`, `ratio`,
`pass`) and `pass`. `pass` is null, with a `refused` reason, when the check cannot be computed: the CIA workbook
absent, the spouse's date of birth not on record, or the rates month older than the series held. **Null is not
a pass.**

The CIA workbook is found by the `cpm_path` argument, then the `CPM2014_XLSX` environment variable, then
`data/runtime/sources/cia/cpm2014-tables1.xlsx` under this directory or any ancestor. It is read on each run and
validated: its sha256 must be the one in `rules/sources.json`, or the check refuses; then ages 18 to 115 with q(115) = 1, scale years 2000 to 2030 for both sexes; none of its values is stored
in this repository.

### Readings taken for the legal checks

Kept as drafted by the author's choice of 2026-11-27 from the project's proposals, except reading 23, which stays the
project's bounding reading. None of these has been checked by an actuary; the ones marked *unverified* rest on no text
at all.

12. **Y of s. 8503 counts complete months** from the start date to the earliest of A, B and C (the
    specification's stated reading). A date already passed gives Y = 0. C is searched from the start date
    only, so a C already met shows the start date itself; with Y = 0 the clause named is then only one of the
    clauses already met, earliest by date, ties A before B before C.
13. **Age "in years including any fraction" (clause C)** = completed years + days since the last birthday /
    days from the last to the next birthday (month-end reading for 29 February). Service is the plan's credited
    service, complete months / 12, assumed to continue. Day-by-day search in exact fractions; a sum equal to 80
    counts as reached. *Unverified.*
14. **X and the pension compared (s. 8503):** X is the capped section-4 pension; the pension compared is the
    unrounded annual pension after the plan's reduction.
15. **Member sex.** The record key `sex`, value `"M"` or `"F"` (the member generator's values). **When the key
    is absent, s. 72 runs under both the male and the female table, passes only if both pass, and says so in
    `member_sex`.** Any other value, null included, raises.
16. **Spouse mortality** blends the RATES 50% male and 50% female (SOP 3530.01 "blended mortality rates"), not
    the values. The spouse's date of birth is `spouse.dob`.
17. **Generational mortality.** q(age, year) = CPM2014 q(age) x product over years 2015 to the payment's calendar
    year of (1 - CPM-B(age, year)), the base being the beginning of 2014 and each year's scale applying to
    the prior year's rate, as the workbook states. The age is the age last birthday at the month's start, and
    the improvement for each year is read at that same age (not the age the person had in that year).
    *Unverified.*
18. **After 2030** the CPM-B rate for 2030 applies to every later year (the workbook stops at 2030 and does not
    say). *Unverified.*
19. **Within a year of age** a constant force: monthly q = 1 - (1 - q)^(1/12). *Unverified.*
20. **Interest.** Annualize each reported semi-annual yield ((1 + y/2)^2 - 1), add the spread, floor at 0, round
    to the nearest 0.1% (half up), in that order (SOP 3540.05, .09, .14). The first-10-years rate discounts
    payments up to month 120; later payments are discounted at the first rate for 10 years and the second
    beyond.
21. **Month of rates.** The month before the start date; if not published, the latest published month (the
    specification); a month older than the series held refuses.
22. **Values compared.** Early: the annual pension as calculated (after cap and reduction, unrounded) / 12,
    monthly in advance from the start date. Normal: the capped section-4 pension, unreduced, / 12, monthly in
    advance from the normal retirement date.
23. **Survival to the normal retirement date: the bounding reading** (the project's reading). The normal pension's
    value takes the member, and the spouse, to survive to the normal retirement date with certainty: before
    that date the only discount is interest; mortality applies from that date on. This value is at least as
    large as under any reading that values a pre-retirement death benefit, so the early pension passing
    against it passes under all of them.
24. **Form in the deferred value.** The 60-month guarantee and the survivor's 60% run from the normal retirement
    date: the survivor is paid only after a member death after that date.
25. **The spouse at the start date** is assumed to be the spouse at the normal retirement date in the deferred
    value. *Unverified.*
26. **Start date equal to the normal retirement date:** s. 72 is not applicable (`applicable` false, `pass`
    true).
27. **Spread corners.** s1 and s2 each at 0 and 1.5%; pass only if every corner (and every member table run)
    passes.

## Termination (`termination.py`)

`expected_termination(member, termination_date, request, cpm_path=None) -> dict`, JSON-safe. `request` is
`{"termination_date", "received", "record_last_day" (or null), "channel" ("email" or "form")}`; a missing key, a
date not in YYYY-MM-DD form or not a real date, another channel, or a `termination_date` differing from the
argument raises. Keys: `termination_date`, `valuation_date`, `received`, `channel`, `record_last_day`,
`statement_due` (received + 60 days, Act s. 113), `normal_retirement_date`, `transfer_cutoff`, `in_scope`, `transfer_right`,
`service_months`, `fae_years`, `fae`, `average_ympe`, `deferred_annual_uncapped`, `s8504_limit`, `s8504_binds`,
`deferred_annual` (P, exact) and `deferred_annual_cents`, `options` (every commencement date with age and points
in months, reduction months, reduction, and annual pension exact as `annual` and in cents as `annual_cents`; the
statement's start options of R17), `earliest_start` (E, the first option), `earliest_unreduced` (U, from the
value's candidates of R11), `fae_months`, `forms_valued`, `rates_month`, `i7_annual`, `iL_annual`,
`member_table`, `spouse_table`, `corners` (for each spread corner: rates, value at NRD, the maximum value and its
date, the value at U, each with its form, whether SOP 3530.06 applies, and the commuted value), `value` (`high` at
spreads (0, 0), `low` at (1.5%, 1.5%), `inner_corners_inside`), `s8517`, `s66`, `s143` and `review_reasons`.
Exact decimals as strings; values in cents as strings. When the value cannot be computed, `value` is null and
`review_reasons` says why; null is never a value.

**Added 2026-12-02 (version 2.4, plan 9.12 as amended): this calculator now also runs live.** The desk starts it on
every termination it computes, in a process of its own (`services/desk/verify_call.py`, `python -I`; the desk's code
is not importable there), with the record the robot read and the request, and compares the two on every printed
figure (`docs/termination.md` section 13). Four keys were added for that comparison, each derived from this
calculator's own exact values, by the session that built the desk's side (so less independent than the rest):
`deferred_monthly_cents` (P / 12), each option's `monthly_cents`, `fae_cents`, and `unreduced_offered` (the later of
U and E, which the statement prints). `disclosures` holds the SOP 3550.02 line (T12). Consequence for the labelled
sets: a termination now goes out only when the desk and this calculator agree on the desk's inputs, so the harness's
comparison of the two (on the label's member and request) tests the inputs and the routing more than the arithmetic,
and beyond it there are only the four regression examples of `tools/termination_examples.py` (the project's own
tool, from the same specification and its readings; no person checked their figures).

**Computable window:** termination dates from 2026-06-01 to 2026-11-30. The rates month (the month before) must be
published (2026-05 to 2026-10 are held), the three FAE years need a YMPE and the termination year a defined benefit
limit (`rules/figures.json`). `oracle.py`'s own figure tables are tested equal to that file.

### What the calculator does not check

The calculator checks amounts, dates, options and scope (`in_scope`); review reasons are the desk's. It does not
check: section 6's two guards (no range when SOP 3530.06 applies at one end only, or when the high-spread value
exceeds the zero-spread value; by the spec's own argument they never fire for this plan); the R13 reason (a member
already unreduced at the valuation date); the R3-window reason (a member between the 55th birthday and the cutoff,
whose 58(5)(a) and (b) lines are not built); the old system's register of benefit records (spec 11.1: a record, or a
register not read in full, is the desk's reason and the gate's own check, never a figure here). Since 2026-12-02 it returns the printed earliest unreduced start
offered, the later of U and E (`unreduced_offered`). The reasons it does not check rest on the desk's own tests.

### Readings taken for termination

All of `docs/termination.md` is the project's; the author chose among its proposed options: R1 to R16 and most of
the text on 2026-11-26, and on 2026-11-27 the rest, with the R17 and R18 drafting. A reading that restates the spec is
marked **from the spec** with the section and line it restates (line numbers as of main 3e1d0dc) or its R number;
where only part of it does, only that part is marked. The parts that went beyond the spec text were kept as drafted
by the author's choice of 2026-11-27 from the project's proposals:
- T4: the larger form is chosen separately at each commencement date and each spread corner.
- T5: on a tie for the largest value, the earliest date is reported as `max_at` (the value is the same).
- T7: the fraction of the year of age is counted in days (days since the last birthday / days to the next).
- T11: a record without the member's sex gets no value and a review reason (no fallback).
- T12: the request keys and their checks, and `received` taken as the day the committee learned of the
  termination for the s. 113 due date.
- T13: an inner spread corner outside the two ends adds a review reason.
- T14: a missing earnings record for a year with months of membership stops the calculation with a review reason
  (it is not read as zero).
T16's basis (the spec's R88), drafted 2026-12-02: the project's reading, adopted on 2026-12-03.

T1. **Credited service** = complete months from the date of joining to the termination date itself (plan 9.1, "as
    if it were a retirement date", and spec section 2, "to the termination date"), the termination date being the
    member's last day (R10). The alternative, counting through the end of that last day (to the next day), adds a
    month whenever the next day is the joining day of the month (for example joined on the 1st, last day the 30th
    of June). *From the spec: the stated date is the last day (R10, 2026-11-26; section 1, line 32), and S counts
    complete months "from the date of joining to the termination date" (section 2, line 47).*
T2. **Valuation date, FAE years, age for s. 8517** are all taken at the termination date. *From the spec: section 1,
    line 36 (valuation date); section 2, line 48 (the three years before the termination year); section 8,
    line 155 (the age at the valuation date).*
T3. *(For the value only since R17, 2026-11-26; the statement's start options follow R17, below.)*
    **Commencement candidates** start at the first of a month on or after the 55th birthday AND after the
    termination date (a member active on that date cannot have started a pension), and run to the NRD. *From the spec
    (the spec's R11, kept as drafted with R12 to R15 by the author's choice of 2026-11-26).*
T4. **Form with a spouse**: the larger of the 60% joint and survivor and the guaranteed form, chosen separately at
    each commencement date and each spread corner (SOP 3520.10). Without a spouse: the guaranteed form.
    *From the spec: the larger of the two forms (section 5.5, lines 113 to 116; R12, 2026-11-26). Choosing it at each
    date and each corner: kept as drafted, the author's choice of 2026-11-27 from the project's proposals.*
T5. **SOP 3530.06** fires when any date before NRD has a value strictly above N = V(NRD). The maximum is over all
    candidates; on a tie the earliest date. U is the first candidate whose reduction is zero. *From the spec: "V(C) >
    N" and "0.5 x max_C V(C) + 0.5 x V(U)" over every candidate at each corner (section 5.7, lines 120 to 123);
    U (section 3, line 65). The earliest date on a tie: kept as drafted by the author's
    choice of 2026-11-27.*
T6. **Lives at C**: the member and the spouse are alive at C with certainty (interest only before C, spec 5.3).
    Survival from C is the month-by-month product from C (computed once from the first candidate and taken as a
    ratio, which is the same product). *From the spec (R1, 2026-11-26).*
T7. **s. 8517 age with its fraction** = completed years + days since the last birthday / days in that year of age
    (as reading 13). A = P (capped). The factor interpolates only where the next age's factor is higher.
    *From the spec: A = P (R5); interpolation "by the age in years with its fraction" where the next factor is
    higher, and from 49 to 50 (R6; section 8, lines 150 to 154). The fraction counted in days: kept as drafted by the author's
    choice of 2026-11-27.*
T8. **Cash excess** is measured on the full value at each end (not on the s. 143 first payment), against the
    prescribed amount rounded to cents. *From the spec: "the cash excess over the s. 8517 limit is the rounded value
    minus the rounded limit" (Rounding, lines 301 to 302; section 8, line 158).*
T9. **Rounding** (adopted as the specification, docs/termination.md "Rounding", 2026-11-26). The pension, the
    options, the s. 8517 factor and limit, the s. 66 threshold and s. 143 are exact (fractions) and rounded half
    up to cents once; the commuted values, sums of discounted survival probabilities, are computed in floating
    point and rounded half up to cents from their decimal text; the s. 66 test, the s. 8517
    excess and s. 143 use the rounded ends. s. 143: first payment = value x min(1, degree) rounded half-up to
    cents; balance = value - first payment, so the two add up to the value shown. The alternative, rounding each
    piece from the unrounded value, can differ by a cent and need not add up. *From the spec: Rounding, lines 299 to
    304, the exact arithmetic kept as drafted by the author's choice of 2026-11-27.*
T10. **s. 66 threshold** = 20% of the termination year's YMPE (R8); "under" is strict. *The YMPE as the
    Maximum Pensionable Earnings: from the spec (R8, 2026-11-26); strictness: from the spec, "under 20%" and "at or above
    at the low end -> it does not" (section 9, lines 163 to 166).*
T11. **Member sex absent**: the value is not computed and the case says why (no fallback to both tables: there is
    no pass to bound). *Kept as drafted by the author's choice of 2026-11-27 from the project's proposals (the spec's "the member's own sex",
    section 5.4, line 111, says nothing about a record without one).*
T12. **The request** (contract set 2026-11-26): `received` is taken as the day the committee learned of the
    termination, so the s. 113 statement is due 60 days after it. The R10 reason (confirm the date with the
    employer) is added only when `record_last_day` is null or differs from the stated date. Until 2026-12-02 every
    case also carried the plan 9.12 reason; plan 9.12 as amended that day (the author's choice from the project's proposed options) refers no case by
    itself, so the line was removed, and the SOP 3550.02 line, which every value carries, moved from
    `review_reasons` to `disclosures` (a statement line, not a referral). *From the spec: the R10 review rule (R10;
    section 1, lines 32 to 35), and the 60 days (section 10). The request keys and their checks, and taking
    `received` as the day the committee learned of the termination: kept as drafted, the author's choice of 2026-11-27 from the project's proposals. The
    removal of the 9.12 line follows the amended 9.12, whose wording is the project's.*
T13. **Inner corners** outside the two ends add a review reason; nothing is clamped. *From the spec: the inner
    corners are computed and checked to fall inside (section 6, line 130). The review reason when one does not:
    kept as drafted by the author's choice of 2026-11-27. Not implemented here: section 6's two guards (lines 134 to 136: 3530.06 applying at one end only,
    or the high end above the zero-spread value, gives no range).*
T14. **An FAE year without earnings** stops the calculation with a review reason. *(Since R18, 2026-11-26: only
    a year with at least one month of membership; with no month in all three years there is no FAE and no amount,
    with a review reason; kept as drafted by the author's choice of 2026-11-27 as part of the R18 drafting. A missing earnings
    record for a year with months of membership: stop and review, kept as drafted by the author's choice of 2026-11-27.)* *From the spec: no month of membership, no amount, review
    (section 2, line 52).*
T15. **Past the transfer cutoff** (termination date after NRD minus 10 years): `in_scope` and `transfer_right` are
    false; the deferred pension (service and FAE frozen at the last day), the options (every first of a month
    strictly after the last day, from the 55th birthday, up to NRD, with frozen-points reductions as within the
    cutoff), U and the NRD are returned; `value`, `s8517` and `s143` are null; `s66.right` is "not computed" with
    the review reason "s. 66 past the cutoff: open for the author". A last day on or after the last start before
    NRD leaves no option: postponed retirement is not built (plan 7.1), a review reason. No rates are needed: the
    figures in `rules/figures.json` alone allow termination years 2026 and 2027; the labelled set uses
    2026-06-01 to 2026-11-30. *From the spec: the cutoff (R3; section 4, line 77); the start options (section 11,
    lines 192 to 196; R17); no value, so sections 5 to 9 do not apply (section 11, line 191); the s. 66 test
    not computed, left open (R14, lines 265 to 266; section 11, line 214); none on or after NRD,
    postponed, to the reviewer (section 11, lines 197 to 199).* **Revised 2026-12-02 (the author's choice from the project's
    proposed options, "s. 66: compute value, run test"):** past the cutoff `value`, the corners, `rates_month` and `s66` are computed as within
    the cutoff (T16); `s8517` and `s143` stay null (no transfer); "s. 66 past the cutoff: open for the author" is no
    longer a review reason (the choice settles it). "Act s. 99" is not one either, but that is not among the author's
    choices: it is the project's count of 2026-12-02 (the spec's R83, the project's reading), a line of the statement
    rather than a reason.
    With no start option (postponed), no value either: `s66.right` stays "not computed", with the postponed reason.
T16. **The value past the cutoff** (added 2026-12-02, the author's choice of that day from the project's proposed
    options; the spec's R88, the project's reading, adopted on 2026-12-03): the same commuted value as within the cutoff (spec 5 and 6: valuation date the termination
    date, candidates every first of a month strictly after it from the 55th birthday to NRD, SOP 3530.06 at each
    corner, all four corners with the inner ones checked inside), used only for the s. 66 test (spec 9: "under" is
    strict, at both ends). Written in this calculator by the session that built the desk's side (less independent
    than T1 to T15); its outside anchor is the in-scope machinery it reuses unchanged.

## R17 and R18: the author's choices of 2026-11-26 and the project's drafting

**R18 (plan 2.4).** The author's choice of 2026-11-26 from the project's proposed options: the author chose this option, as worded on the decision put to
the author: "only salary paid while a member, averaged over the membership time in the three years". The project's
drafting around it, kept as drafted by the author's choice of 2026-11-27: each of the three FAE years enters plan
4.1's average with weight m_y / sum(m), where m_y is the number of months of year y on or after the date of joining
(salary taken as paid evenly over the year); the Average YMPE takes the same weights; with full membership in all three
years this equals the plain average; if sum(m) = 0 there is no FAE and no amount, with a review reason. Both paths
(`oracle.py`, `termination.py`); exact arithmetic, half up once. It changes the plain three-year average of reading 9's
context and of T2 (the FAE years are still those before the termination year) and narrows T14.

**R17 (plan 9.3).** The author's choice of 2026-11-26 from the project's proposed options: the author chose this option, as worded on the decision put to
the author: "start on the first of a month after the request is received, written into plan 9.3". The project's drafting
around it, kept as drafted by the author's choice of 2026-11-27: every termination statement's start options (the
transfer statement's early-start options and the s. 58(5) options past the cutoff) are the firsts of months strictly
after both the termination date and the day the request was received, from the 55th birthday up to and including the
NRD; E (`earliest_start`) is the first; no arrears; a request received on or after the NRD leaves no option (postponed
retirement, plan 7.1, a review reason); the commuted value stays valued at the termination date with the R11 candidates
(T3), and U (`earliest_unreduced`) is taken from those candidates. It changes T15's "strictly after the last day" for
the options past the cutoff, and T3 for the statement's options.

28. **A month of membership (R18 drafting)** counts when its first day is on or after the date of joining, so a member
    who joins on the 15th earns no weight for that month. Every generated member joins on the 1st, where this is
    exact. *Kept as drafted by the author's choice of 2026-11-27 from the project's proposals.*
29. **U and E (R17 drafting).** U stays the first of the value's candidates (R11) with no reduction, so it can fall before
    E when the request arrives late; the options list shows each start's own reduction. *Kept as drafted by the
    author's choice of 2026-11-27 from the project's proposals.*

## Election (`election.py`): the windows of the member's answer

`windows(right, dob, termination_date, statement_mailed)` and `classify(right, dob, termination_date,
statement_mailed, applied)`, from `docs/termination.md` section 12.2 and plan 2.1 only: every window of a transfer
(Act s. 99, second paragraph) or a refund (Act s. 66, first paragraph), sorted by start, and where an application
falls (open or not, the window, the value's basis `a` or `b`, the windows after it). It computes the normal
retirement date and the transfer cutoff from the date of birth itself. Run its hand-worked cases with
`python3 -I -m unittest discover -s verify -p 'test_election.py'`.

**What it is worth.** The same agent session wrote this file, the desk's `services/desk/election.py` and section 12,
after reading the election spike's window code. Agreement (`tests/test_election.py`,
`AgreesWithTheSeparateCalculator`, on the generated members 301 to 500 with a last day, at every window edge) shows
the desk's code follows the page. It does not show the page is right; that rests on the page's reading of the Act, drafted by
the project and checked by agent reviews and its hand-worked cases; the author chose its readings from the project's
proposals (2026-12-01), which is not a check of them. The same test shows the comparison can fail: with the desk's day 90 moved to 91, it reports
differences. Agreement missed one error both sides shared: where the cutoff window and the first window overlap,
both put an answer in the cutoff window, which started earlier, instead of the first (a review found it). Both now
prefer the first window, and `test_the_first_window_wins` checks each side against section 12.2 directly, not
against the other, on generated cases that include the overlap.

Its readings are its own copies, kept apart on purpose so that a reading changed in one place only makes the
agreement test fail: E19 (R19, the statement is received the day it is mailed), E20 (R20, the start day is day 0,
day 90 the last inside), E22 (R22, transfer anniversaries not after the cutoff, refund anniversaries before the
normal retirement date), E23 (R23, the cutoff window opens on the cutoff). All kept as drafted by the author's choice of 2026-12-01
from the project's proposals.

## Year-end recompute (`year_end.py`): the estimate against the final figure

`expected_recompute(member, retirement_date, final, recompute_day)` (`final` is `{"YYYY": {"base_paid": ...,
"bonus": ...}}`), from the section "Year-end recompute" of `docs/worked-examples.md` and plan 2.3 and 2.4 only: the
pension at the estimate and the revised pension, both from `oracle.expected` (the estimate with the earnings on
record, the revised one with the estimated year's earnings replaced by the base salary paid; a bonus never counts),
whether the amount changed, the monthly difference, the payments made at the estimate (`payments`: the first of each
month from the retirement date up to and including the count day, `count_day`: the approval or the mailing, the
recompute day when absent), the adjustment and, for an overpayment, the
Act s. 163.1 offset (`offset`, written from the Act's text in its own words and in whole cents, not from the desk's
formula: the most kept back from one payment is the larger of a quarter of it and a twelfth of the debt, the twelfth
never above half the payment; each a most, so a part of a cent is never kept; the last payment keeps what is left). It is named
`year_end` because `verify/` is put on the path first by the harness and must not shadow the desk's modules. Run
its hand-worked cases with `python3 -I -m unittest discover -s verify -p 'test_year_end.py'`.

**What it is worth.** The same agent session wrote this file, the desk's `services/desk/recompute.py` and the
section it follows, after reading the desk's `calc.py` and this folder's `oracle.py`. Agreement
(`tests/test_recompute.py`, `AgreesWithTheSeparateCalculator`, 7,134 cases: every generated member in the payroll
file at two retirement dates and three recompute days through 2028; on groups of 120 members, a long unpaid leave
counted late, two estimated years, pensions that started in 2026, a base salary a few cents off the rate, and R31's
fixed date; each case counted again 1 to 75 days later) shows the desk's code follows the page: the
agreement test found the desk's rounding of the number of offset payments wrong (a Decimal floor division
truncates) before the first commit of this code. It does not show the page is right: readings R31 to R36 are the
project's, checked by agent review and the hand-worked cases below; the author chose them from the project's
proposals on 2026-12-01, which is not a check of them. The same test shows the comparison can fail: a desk that keeps the estimate, counts the bonus, drops the
50% cap, drops the 1/12 of the debt, rounds the limit up, or never counts the payments again, and a calculator that
counts payments from the month after the retirement date, each report differences. A separate review found the
1/12 and 50% branches never generated, the limit rounded up past the Act's ceiling, and this file's offset sharing
the desk's formula; it is now written from the Act's text, and three figures worked by hand
(`tests/test_recompute.py`, `Section1631ByHand`) check both sides. The two still share the reading of "the amount to
be recovered" (the debt when the deductions are set) and of the rounding (never up). The hand-worked cases
(`test_year_end.py`, example R of the section, and one case for each branch of the limit) are checked against the
page, not against the desk.

Its readings are its own copies, kept apart on purpose so that a reading changed in one place only makes the
agreement test fail: V33 (R33, payments from the retirement date; s. 163.1 in `offset`'s own words) and V35 (R35,
"unchanged" compares the monthly and the annual amount to the cent). Both kept as drafted by the author's choice of 2026-12-01 from the project's proposals.
`open_years(member, retirement_date, screen)` says which FAE years are still an estimate (plan 2.4 as amended on
R36: until the old system's year-end screen shows the year final, as True, at the earnings on record to the
cent; a screen not read shows nothing final);
`tests/test_recompute.py`, `EstimateUntilTheFinalMark`, compares it with the desk on every generated member. R31 and R32 (when the year
closes, how an unchanged amount is confirmed) and R34 (what goes to the reviewer) decide routing, not amounts, and
are tested on the desk only (`tests/test_recompute.py`, `Readings`).

## Member status (`status.py`): what the old system must show after a case

`retirement(start, monthly, form)`, `termination(termination_date, deferred_monthly)`, `answer(choice, received,
deferred_monthly)` and `recompute(changed, start, revised_monthly, form)` give the status row R92
(`docs/termination.md`, Readings) says the old system must show on the case's benefit file, or None for no change;
`same(row, read)` compares a row with a read, field by field, money as two decimals. The amounts come from this
folder's `oracle.py` and `termination.py`, never from the desk. `harness/status_run.py` and `harness/run.py` compare
it, case by case, with the status read from the old system's screens after every run.

**What it is worth.** The same agent session wrote this file, the desk's `services/desk/member_status.py` and R92.
It shares no code with the desk. `tests/test_status.py` (`AgreesWithTheSeparateCalculator`) compares the two on
generated retirements and terminations, each side with its own calculator, and on keep, transfer and refund answers
and a changed and an unchanged recompute from the same case facts; `verify/test_status.py` checks each row by hand
from R92's table. It does not show R92 is right: the
reading is the project's, and a fault in R92's text would be in both.
