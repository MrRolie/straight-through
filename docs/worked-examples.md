# Worked examples

**Status: the project's examples, kept as drafted by the author's choice of 2026-11-25 from the project's proposed
options;** the last section (the year-end recompute, readings R31 to R36) likewise on 2026-12-01. No person checked
their figures. The author's choices: question 1, complete months; question 2, build the s. 72 and s. 8503 checks now
(`docs/legal-checks.md`); question 4, section 8.3 as drafted; questions 5 and 6, kept as drafted. The tables below show B and C under the count-up reading the author did not choose; the amounts that
apply are B 6 months, 5,156.29 and C 31 months, 797.24. Every plan, member and number here is fictional; the YMPE and the defined benefit limit are the
Canada Revenue Agency's published figures (see `rules/figures.json` and `docs/data-licences.md`).

Computed from `plan/plan-text.md` by a script written separately from the desk's calculation code, and again by the
separate calculator in `verify/` (written from the plan text alone): A and D agree to the cent; B and C differ by one
month of reduction, which is question 1. A and B are the
spike's first two cases; the desk's statements gave the same monthly amounts (5,888.78 and 5,143.21).

## Questions for the reviewer

1. **Counting the months of reduction in 5.3.** The reduction runs to the earlier of the 62nd birthday and the
   date 85 points is reached, and either date can fall mid-month. Two readings, and they give different amounts:
   - *count up a part month* (the desk in the spike): B 7 months, 5,143.21; C 32 months, 795.08;
   - *complete months only*, as 5.3 is worded (the separate calculator, `verify/`): B 6 months, 5,156.29;
     C 31 months, 797.24.
   A and D are unreduced and the same either way. The tables below show the count-up reading. Until this is chosen,
   the two implementations disagree on every reduced case whose end date falls mid-month. Which reading?
2. **Section 72 of the Act.** 5.4 claims a 0.25%-per-month reduction is smaller than an actuarial reduction, so the
   early pension's value is never below the normal pension's. Accept the claim as plan design, or require a check?
3. **Income Tax Regulations.** Only the defined benefit limit of s. 8504 is checked (never binding in these
   examples). The early-retirement conditions of s. 8503 are not checked. Enough for this version?
4. **Section 8.3, what makes a case clean.** Member number, surname and date of birth must all match the record, and
   the request must come through the form or from the address on record. Too strict, too loose?
5. **The formula itself**: step rate 1.3% / 2.0% around the three-year average YMPE, final average earnings over the
   three calendar years before retirement, unreduced at 62 or 85 points, a subsidised 60% joint and survivor form.
6. **The calculator's other readings.** `verify/README.md` lists each place the plan text left a choice and the
   reading taken: a 29 February birthday's anniversary, "the month following" a birthday on the 1st, points still
   accruing after retirement (two a month), the s. 8504 cap applied before the early reduction, rounding once to the
   cent. Confirm or correct each.

### A: unreduced by 85 points, earnings above the YMPE, spouse

Member VB100004 (fictional): born 1967-12-08, joined 2000-07-01, spouse born 1964-04-02; retirement date 2027-03-01.

| Step | Rule | Value |
|---|---|---|
| Earnings 2024, 2025, 2026 | 2.3 | 154,370.72, 156,780.10, 161,381.58 |
| Final average earnings | 2.4 | 157,510.80 |
| Average YMPE (68,500, 71,300, 74,600) | 2.5, CRA | 71,466.67 |
| Credited service | 2.2 | 320 months = 26.6667 years |
| Age | | 710 months (59 y 2 m) |
| Points | 2.6 | 1030 months (85 points = 1,020) |
| 1.3% of FAE up to average YMPE | 4.1 | 929.07 |
| 2.0% of FAE above average YMPE | 4.1 | 1,720.88 |
| Normal annual pension | 4.1 | 26.6667 x 2,649.95 = 70,665.32 |
| Months to 62 / to 85 points | 5.2, 5.3 | 34 / 0 |
| Reduction | 5.3 | unreduced (age 62 or 85 points reached): 0 x 0.25% = 0.00% |
| Annual pension | 5.3 | 70,665.32 |
| **Monthly pension** | | **5,888.78** |
| Form | 6 | joint and survivor, 60% to the spouse, unreduced |
| ITR 8504 check: service x DB limit 2027 (4,043.33) | 4.2 | 107,822.13 (not binding) |

### B: reduced to the 85-point date (half-month), no spouse

Member VB100014 (fictional): born 1968-01-12, joined 2002-05-01, no spouse; retirement date 2027-03-01.

| Step | Rule | Value |
|---|---|---|
| Earnings 2024, 2025, 2026 | 2.3 | 145,621.22, 154,954.24, 153,900.80 |
| Final average earnings | 2.4 | 151,492.09 |
| Average YMPE (68,500, 71,300, 74,600) | 2.5, CRA | 71,466.67 |
| Credited service | 2.2 | 298 months = 24.8333 years |
| Age | | 709 months (59 y 1 m) |
| Points | 2.6 | 1007 months (85 points = 1,020) |
| 1.3% of FAE up to average YMPE | 4.1 | 929.07 |
| 2.0% of FAE above average YMPE | 4.1 | 1,600.51 |
| Normal annual pension | 4.1 | 24.8333 x 2,529.58 = 62,817.78 |
| Months to 62 / to 85 points | 5.2, 5.3 | 35 / 6.5 |
| Reduction | 5.3 | reduced to 85 points (6.5 months, counted up): 7 x 0.25% = 1.75% |
| Annual pension | 5.3 | 61,718.47 |
| **Monthly pension** | | **5,143.21** |
| Form | 6 | life, guaranteed 60 months |
| ITR 8504 check: service x DB limit 2027 (4,043.33) | 4.2 | 100,409.36 (not binding) |

### C: reduced to age 62, earnings below the YMPE

Member VB100049 (fictional): born 1967-10-17, joined 2012-01-01, no spouse; retirement date 2027-03-01.

| Step | Rule | Value |
|---|---|---|
| Earnings 2024, 2025, 2026 | 2.3 | 50,537.12, 52,980.38, 54,277.91 |
| Final average earnings | 2.4 | 52,598.47 |
| Average YMPE (68,500, 71,300, 74,600) | 2.5, CRA | 71,466.67 |
| Credited service | 2.2 | 182 months = 15.1667 years |
| Age | | 712 months (59 y 4 m) |
| Points | 2.6 | 894 months (85 points = 1,020) |
| 1.3% of FAE up to average YMPE | 4.1 | 683.78 |
| 2.0% of FAE above average YMPE | 4.1 | 0.00 |
| Normal annual pension | 4.1 | 15.1667 x 683.78 = 10,370.67 |
| Months to 62 / to 85 points | 5.2, 5.3 | 32 / 63.0 |
| Reduction | 5.3 | reduced to age 62: 32 x 0.25% = 8.00% |
| Annual pension | 5.3 | 9,541.01 |
| **Monthly pension** | | **795.08** |
| Form | 6 | life, guaranteed 60 months |
| ITR 8504 check: service x DB limit 2027 (4,043.33) | 4.2 | 61,323.84 (not binding) |

### D: unreduced by age 62, no spouse

Member VB100196 (fictional): born 1964-06-27, joined 2007-12-01, no spouse; retirement date 2027-03-01.

| Step | Rule | Value |
|---|---|---|
| Earnings 2024, 2025, 2026 | 2.3 | 61,575.83, 62,490.25, 65,253.52 |
| Final average earnings | 2.4 | 63,106.53 |
| Average YMPE (68,500, 71,300, 74,600) | 2.5, CRA | 71,466.67 |
| Credited service | 2.2 | 231 months = 19.2500 years |
| Age | | 752 months (62 y 8 m) |
| Points | 2.6 | 983 months (85 points = 1,020) |
| 1.3% of FAE up to average YMPE | 4.1 | 820.38 |
| 2.0% of FAE above average YMPE | 4.1 | 0.00 |
| Normal annual pension | 4.1 | 19.2500 x 820.38 = 15,792.41 |
| Months to 62 / to 85 points | 5.2, 5.3 | 0 / 18.5 |
| Reduction | 5.3 | unreduced (age 62 or 85 points reached): 0 x 0.25% = 0.00% |
| Annual pension | 5.3 | 15,792.41 |
| **Monthly pension** | | **1,316.03** |
| Form | 6 | life, guaranteed 60 months |
| ITR 8504 check: service x DB limit 2027 (4,043.33) | 4.2 | 77,834.10 (not binding) |


## Year-end recompute (plan 2.4, R30): the specification and readings R31 to R36

**Status: the project's, chosen by the author from its proposed options on 2026-12-01.** Drafted by the project that
day from the author's choice ("Estimate, confirm later", plan 2.4); the author's choice on its readings the same day
took each recommended option: R31
"Final mark, alert at 45 days (Recommended)", R32 and R35 "Mail a short confirmation (Recommended)", R33 and R34
"Accept as drafted (Recommended)" (the s. 163.1 reading of the amount to be recovered and every change to the
reviewer included), R36 "Estimate until the final mark (Recommended)". R31 to R35 changed no setting; R36 is built
(below). A later change of reading is a one-line change (`services/desk/readings.py`). Every member, figure and case is
fictional.

### What it does

A retirement statement mailed while a final-average-earnings year was not yet marked final in the old system carries
that year at the annual base salary on record and says the pension is an estimate, "confirmed after the last pay of"
that year, or, for a year already over, "confirmed once that figure is recorded" (plan 2.4; R36;
`calc.estimated_years`). Once every such year has closed (R31), the desk opens a recompute
case of its own for the statement:

1. **Opened once.** Its request id is the statement's reference plus the years, so a second scan finds it instead of
   opening another. The scan runs every morning at 06:00 Québec time (n8n workflow "Desk: recompute") and on a webhook
   for tests; it hands each case to "process case", like intake.
2. **Read through the robot**, as the first lookup did: the member's screens, now with the year-end screen (F10).
3. **Recomputed with the same `calc` code**, from the record the statement used with only the estimated years'
   earnings replaced by the final figures. Any other difference in the record read now (date of birth, joining date,
   sex, spouse, the earnings of the other FAE years) is a reason for the reviewer and
   never changes the amount. The s. 8504 cap and both legal checks (`docs/legal-checks.md`) run again; any reason
   sends the case to the reviewer whatever R34 says.
4. **Unchanged** (R35): confirmed (R32): a short confirmation is mailed, nothing is entered in the old system.
5. **Changed**: to the reviewer (R34) with both amounts and a drafted revised statement, a new document. On approval
   the robot enters a dossier of type M (revised pension) at the retirement date with the revised monthly amount and
   the recompute's own reference, and the revised statement is mailed. The statement mailed first is never rewritten.
   Mailing waits for that entry in the desk's state machine itself; only a confirmation (step 4) has none.
6. **Never silent.** A year over with no final figure leaves the case waiting (`awaiting_final`); each scan looks
   again. From R31's overdue day an alert case is opened apart, once, for the reviewer (no statement, approval
   impossible: answered by hand); the recompute keeps waiting, so a figure that arrives later is still used.
   `/reconcile/recompute` fails while a due statement has no recompute or an overdue one has no alert.

### The final figure (plan 2.3)

The payroll's year-end file (`payroll_year_end` in the generated members file, FICTIONAL) gives each member's base
salary paid in 2026, the date of the last pay (2026-12-24) and any bonus. The old system's screen 04 posts it for a
whole year at once: the earnings screen (F8) then shows the base salary paid and the year-end screen (F10) marks the
year DEFINITIF, the bonus shown apart. A bonus is not base salary (plan 2.3), so it never enters the FAE. Of the 500
generated members, 352 were paid the rate on record (89 of them with a bonus beside it), 59 more (a raise granted
in December and paid back to an earlier month), 76 less (unpaid leave), and 13 are missing from the file (a
payroll correction pending).

### Payments made at the estimate (R33)

With the pension already started, the revised amount is the pension from its start: each monthly payment made at
the estimate, one on the first of each month from the retirement date, differs by the monthly difference d. The
adjustment is n x d. The payments are counted to the desk's day wherever the figures are shown before mailing:
the reviewer's page and the unmailed revised statement (`recompute.recount`). What the reviewer approves is what is
mailed: the approval carries the count the page showed and is refused when a payment has been made since (the page
is reloaded); a payment made between the approval and the mailing sends the case back to the reviewer with the new
count, its old-system entry kept and not repeated. The statement mailed so counts every payment made before it, and
the next payment is the first at the revised amount, as r. 6 s. 15.20, third paragraph, counts them (below). The
statement says the day it counts to ("made at the estimate to 2027-02-03").

- **Arrears** (d > 0): paid with the first payment at the revised amount, without interest.
- **Overpayment** (d < 0): recovered by offset against the next payments within Act s. 163.1: each payment P is
  reduced by L = max(25% x P, min(D / 12, 50% x P)), cut to the cent (the Act sets a ceiling, so L is never
  rounded up), D being the amount owed when the deductions are set; ceil(D / L) payments, the last taking what is
  left. "The amount to be recovered" could also be read as what is still owed before each payment, which would
  lower the limit as the debt falls; R33 reads it as the debt when the deductions are set, so one limit holds to
  the last payment. Section 163.1 allows up to the whole payment with the member's written consent; the drafted
  statement does not assume it.
- A recompute before the retirement date has no payment to adjust.

**What the law read says** (the cached Act, CQLR c R-15.1, and its regulation r. 6; nothing else was read; general
civil law on payments made in error was not read and is not cited):

- Neither text provides for a defined benefit pension paid at an estimate, its arrears, or interest on them.
  Searched in both (counts of lines, Act / r. 6): arrear 0/0, overpa 1/1, error 0/0, erroneous 0/6, correct 2/7,
  repay 1/0, reimburs 2/0, set-off 0/0, offset 8/1, retroactiv 4/0, recalculat 3/2, redetermin 8/8, provisional
  17/0, estimat 12/28, adjust 24/90, interest 68/49. The hits on the terms that bear on it (overpa, erroneous,
  repay, offset, estimat, adjust, interest) were read as excerpts; none concerns this case. "Estimate" appears for
  actuarial valuations, a public plan's benefit, termination and withdrawal statements, life income funds and the
  variable payment life pension's estimate statement (r. 6 s. 15.23); "adjust" for contributions, a suspended or
  postponed pension (Act s. 79 among others), target benefit plans and the variable payment life pension (r. 6
  ss. 15.17 to 15.20, below); "interest" for contributions, transferred amounts, partitions, refunds, a death
  benefit's lump sum, a fund's winding-up and unpaid employer amounts, never a pension's arrears; "overpayment" for
  a terminated plan (s. 210) and a seizure or partition (r. 6 s. 56.0.6); "erroneous" for the statements' "have
  that information corrected if it is erroneous".
- **Act s. 59**: periodic pension amounts "shall be equal" unless one of its listed cases applies; a recompute of an
  estimate is not listed. R33 reads the revised amount as the pension from its start, the estimate having been a
  payment on account. This is a reading, not a text.
- **Act s. 163.1**: the committee "may ... offset a debt of a member or beneficiary toward the pension fund against a
  pension benefit", up to the greater of 25% of it and 1/12 of the amount to be recovered without exceeding 50%, or
  up to 100% with written consent. R33 treats an overpayment at the estimate as such a debt.
- **r. 6 s. 15.20**, third paragraph, for the variable payment life pension only: "the first payment made must
  include the adjustment of the pension amounts paid since the adjustment has become effective. If amounts are to be
  recovered, the offset is applied in accordance with the rules set out in section 163.1 of the Act." R33 follows it
  by analogy.
- **Act s. 88.1**: the spouse's waiver of the pension referred to in s. 87, second paragraph, can be revoked only
  "before the first payment of the member's pension". A revised statement dated before the retirement date (no
  payment made yet) repeats that line; one dated after the first payment leaves it out. Both print the survivor
  amount (s. 87) again at the revised amount.

### The readings (each one setting in `services/desk/readings.py`)

| R | Reading (chosen by the author from the project's proposals, 2026-12-01) | Setting | Other choice |
|---|---|---|---|
| R31 | A year counts as closed once the Québec calendar year is over and the old system marks it final (the last pay posted). With no mark 45 days after the year ends, an alert goes to the reviewer and the recompute keeps waiting. | `YEAR_CLOSED_BY = "final_mark"`, `FINAL_FIGURE_OVERDUE_DAYS = 45` | `"fixed_date"`: closed on 31 January (`FIXED_CLOSE`) with the earnings on record that day, mark or not. If the payroll has not posted by then, the rate is taken as final and the estimate "confirmed". |
| R32 | An unchanged amount is confirmed to the member by mail. | `CONFIRM_UNCHANGED_BY_MAIL = True` | `False`: recorded on the desk only (state `confirmed`). |
| R33 | A changed amount applies from the retirement date; the payments made at the estimate are counted to the desk's day on the reviewer's page and the unmailed statement, and an approval holds only for the count it saw; arrears paid with the next payment, no interest; an overpayment offset within s. 163.1, its limit set once from the debt when the deductions are set and cut to the cent. | `ADJUST_FROM = "retirement_date"`, `ARREARS_INTEREST_RATE = None`, `OVERPAYMENT_RECOVERY = "offset_s163_1"` | `"next_payment"` (past payments stand); `"reviewer"` (no offset drafted). |
| R34 | Every changed amount goes to the reviewer, lower and higher. | `REVIEW_LOWER = True`, `REVIEW_HIGHER = True` | `False` for either: that direction is entered and mailed untouched. |
| R35 | "Unchanged" compares the amounts paid to the cent: monthly and annual. A final figure that moves the FAE but neither amount is unchanged. | `UNCHANGED_COMPARES = ("monthly", "annual")` | add `"fae"`. |
| R36 | A year counts as an estimate until the old system marks it final (plan 2.4 as amended), read by the robot on the year-end screen, the source the recompute uses, not from the calendar. A record read without that screen counts every year with earnings as an estimate. A mark counts only when it says final as True and shows the figure the earnings screen shows, to the cent; otherwise the year is an estimate and the case goes to the reviewer with both figures (the robot reads the year-end screen first, so a posting between its reads cannot put a mark over an older figure). A request received in January before the mark gets the Estimate row ("as the final payroll figure for 2026 is not yet on record") and is recomputed like the others. Statements for requests received before the mark read as before, byte for byte. | none: `calc.estimated_years` | the calendar (the rule before the choice). |

### Examples (figures from the separate calculator, `verify/year_end.py`)

**R, hand-worked** (an invented member, in `tests/test_recompute.py` and `verify/test_year_end.py`): born 1962-01-15,
joined 1990-01-01, retiring 2027-01-01 (444 months; 64 years 11 months, unreduced). Earnings 60,000 (2024), 62,000
(2025), 64,000 on record for 2026; 61,000 paid. Both FAEs are below the Average YMPE 71,466.67, so the pension is
37 x 1.3% x FAE: 62,000 gives 29,822.00 a year, 2,485.17 a month; 61,000 gives 29,341.00, 2,445.08. Recomputed on
2027-01-20, one payment was made at the estimate: 40.09 overpaid. The s. 163.1 limit is 25% of 2,445.08 = 611.27,
so it is deducted from the next payment. Approved on 2027-02-03, after the February payment, the count is two
payments: 80.18 overpaid, still one deduction; had mailing only begun on 2027-03-02, the case would go back to
the reviewer at three: 120.27. Paid 66,000 instead: 2,511.89 a month, 26.72 more; recomputed on
2027-03-01, three payments: 80.16 owed to the member.

**The end-to-end run's members** (retiring 2027-01-01, statements mailed 2026-12-01, recomputed 2027-01-20, one
payment made):

| Member | 2026 on record / paid | FAE | Monthly: estimate -> revised | Adjustment |
|---|---|---|---|---|
| VB100004, spouse | 161,381.58 / 161,381.58, bonus 7,000.00 not counted | 157,510.80 | 5,851.97 -> 5,851.97 | none: confirmed |
| VB100002, spouse | 87,517.06 / 78,128.26 (28 days unpaid leave) | 85,471.85 -> 82,342.25 | 2,938.96 -> 2,786.82 | 152.14 overpaid; limit 696.70 (25% of 2,786.82 = 696.705, cut), one deduction |
| VB100057 | 64,557.13 / 65,186.56 (raise paid back to October) | 63,078.12 -> 63,287.93 | 2,625.19 -> 2,633.92 | 8.73 owed |
| VB100049 | 54,277.91 / not in the file | | 784.21 | waits; alert on 2027-02-15 |

Approved and mailed on 2027-02-03, after the February payment, the two revised statements count two payments:
VB100002 304.28 overpaid (one deduction, limit 696.70), VB100057 17.46 owed.

### Known limits

- The count assumes the payment after the mailing day is the first at the revised amount. The desk does not pay
  pensions and cannot check it; a revised amount that starts later in the payroll than the statement's mailing
  leaves a payment out of the adjustment.
- A revised statement sent back to the reviewer after its entry (a payment fell between approval and mailing) and
  then rejected leaves the M dossier in the old system and nothing mailed: answered by hand, as any rejection.
- The desk does not pay pensions: "payments made" is a count of firsts of months from the retirement date, not a
  record. The old system's M dossier carries the revised amount and its own reference; nothing links it to the R
  dossier (as the election's X, D, B dossiers and the T dossier).
- The year-end screen is posted for a whole year at once. A member missing from the file can only be answered by
  hand: there is no screen to post one member's figure later.
- The desk's "today" is settable for a test run (`DESK_CLOCK_SETTABLE=1`, POST /clock): every legal "today" moves,
  event times and leases do not. The old system's own dates (a dossier's creation, the closing date) stay on its
  real clock.