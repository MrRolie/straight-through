# verify: the independent pension oracle

**FICTIONAL.** The plan, its sponsor and every member in these tests are invented. Nothing here is actuarial or
legal advice.

`oracle.py` computes the expected retirement pension of a member of the invented plan in `plan/plan-text.md`.
It is written from that plan text and the published figures below only, and shares no code with the automation
it measures. Its expected amounts are the reference a labelled test set is scored against, so where the plan is
ambiguous it implements one stated reading (below) rather than guessing silently.

Run the hand-worked cases: `python3 -I verify/test_oracle.py -v`, or
`python3 -I -m unittest discover -s verify -p test_oracle.py` (standard library only).

## Figures supplied

Canada Revenue Agency figures, read from canada.ca on 2026-11-25:

| Year | YMPE | Defined benefit limit |
|---|---|---|
| 2024 | 68,500 | 3,610.00 |
| 2025 | 71,300 | 3,756.67 |
| 2026 | 74,600 | 3,932.22 |
| 2027 | 76,700 | 4,043.33 |

**Supported retirement years: 2027 only.** A pension starting in year Y needs the YMPE for Y-3, Y-2 and Y-1
(2.5) and the defined benefit limit for Y (4.2). Only Y = 2027 has all four. For any other year, a case that
reaches the amount calculation raises `UnsupportedYear`, a refusal and not a case outcome: the oracle never
fills a figure it was not given. Cases stopped earlier by a gate that needs no figure (not the 1st, on or before
joining, under 55, postponed; see "No amount") return normally in any year.

## Interface

`expected(member, retirement_date) -> dict`, where `member` is
`{"dob": "YYYY-MM-DD", "joined": "YYYY-MM-DD", "earnings": {"YYYY": amount}, "spouse": object or null}`.
`python3 verify/oracle.py < request.json` does the same for `{"member": ..., "retirement_date": ...}`.

Every value returned is JSON-safe. Exact decimals are strings with trailing zeros dropped (`"11895"`,
`"0.0025"`); `monthly` is a string with exactly two decimals.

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
| `fae`, `average_ympe` | decimal string or null | unrounded (40 significant digits) |
| `normal_annual` | decimal string or null | 4.1, unrounded, before the cap and the reduction |
| `s8504_limit` | decimal string or null | defined benefit limit x credited service years |
| `s8504_binds` | bool or null | `normal_annual` > `s8504_limit` |
| `annual` | decimal string or null | min(normal_annual, limit) x (1 - reduction), unrounded |
| `monthly` | string or null | `annual` / 12 rounded half-up to cents, once |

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

These readings are the oracle's own. The plan's judge has not ruled on them; any of them may be changed by that
ruling, and a disagreement with the automation on one of them is a reading difference to be ruled on, not a bug
on either side.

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
   days, which may be mid-month. Reading: the "date the member would reach 85 points" is that exact calendar
   day, and 5.3 counts complete months from the retirement date to it. Example: points 1019 on 1 March, 1020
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
8. **Rounding.** Intermediates are kept unrounded. The monthly amount is `annual / 12` rounded half-up to
   cents, once. Rounding the annual pension to cents first can change the monthly cent (a test shows
   972.59 against 972.60).
9. **FAE when a year has no earnings record.** The plan does not say whether a missing year counts as zero or
   is dropped from the average. Reading: neither; the case is referred under 2.4 with no amount.
10. **`eligible` for postponed retirement and a binding limit.** Reading: the plan permits these pensions, so
    `eligible` is true; the referral list carries the reviewer step.
11. **A spouse.** Any non-null `spouse` value counts as a spouse at the retirement date (6.1); the oracle does
    not test the spouse's own data.
