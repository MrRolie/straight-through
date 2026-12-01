# Termination of active membership: the specification

**Status.** Approved by the author on 2026-11-26 (the author's choices): R2, deferred members keep the section 5
reduction (plan 9.3); R3, the transfer cutoff is the normal retirement date minus 10 years; R10, the stated termination
date is the last day of active membership, and a stated date the plan's record does not confirm goes to review; R1 and
R4 to R9 and the four worked examples accepted as drafted. R16 rests on the author's approval of the separate
calculator's readings on 2026-11-25. Also approved on 2026-11-26: section 11, its four worked examples
(`docs/termination-examples.md`, "Section 11") and Readings R11 to R15, accepted as drafted; and two rulings that
changed the plan text, R17 (plan 9.3; the author chose this option, as worded on the decision put to the author: "start
on the first of a month after the request is received, written into plan 9.3") and R18 (plan 2.4; the author chose this
option, as worded on the decision put to the author: "only salary paid while a member, averaged over the membership time
in the three years"). Accepted as drafted and approved by the author on 2026-11-27: the project's drafting of R18 (each
FAE year weighted by its complete months of membership, `m_y / Σm`; salary taken as paid evenly over the year; the
average YMPE taking the same weights; a referral when no FAE year has a month of membership); the project's drafting of
R17 (the value unchanged, determined at the termination date on R11's candidates; section 11's "earliest unreduced start
offered", printed on both statements as the later of `U` and `E`, so that no statement shows a date it does not offer; a
request received on or after `NRD` referred); the separate calculator's readings 28 and 29 (`verify/README.md`); in
section 1, the two kinds of case; in section 6, the paragraph on the SOP 3530.06 branch and its two guards; R3's last
sentence; and in Rounding, the exact arithmetic. Nothing on this page waits for the author.

This page specifies how the desk handles a member who leaves employment before retirement (plan section 9,
approved by the author on 2026-11-26). The author's rulings are marked as such. The readings are the project's:
the author approved R1 to R15 on 2026-11-26 and R16 on 2026-11-25, ruled R17 and R18 on 2026-11-26 and accepted
their drafting on 2026-11-27; see Status. The desk
(`services/desk/termination.py`) and the separate calculator (`verify/termination.py`) each implement this page
without importing the other; `tools/termination_examples.py` produced the worked examples.

Sources, all public: the Supplemental Pension Plans Act, CQLR c R-15.1 ("the Act"), and its regulation, CQLR c
R-15.1, r. 6 ("r. 6"), both cited, not reproduced; the CIA Standards of Practice, Section 3500 ("SOP"), cited, not
reproduced; the Income Tax Regulations, C.R.C., c. 945, s. 8517 (Justice Laws, reproduced under SI/97-5, unofficial).

## 1. Who and when

- **The termination date** is the member's last day of active membership (r. 6 s. 58(1); R10 as the author
  approved), as the request states it. The old system's employment record holds the last day of employment; a
  stated date that the record does not show (a different date, or no end of employment on record) is a reason for
  the reviewer to confirm it with the employer.
- **The valuation date** is the termination date (SOP 3520.07: the date the member becomes entitled to the deferred
  pension).
- **Two kinds of case.** A member under the s. 99 age limit at the termination date (section 4 below) has a
  transfer right: sections 2 to 10. A member past it has none and is entitled to an immediate early pension: the
  desk computes the pension's start options and drafts the r. 6 s. 58(5) statement (section 11).
- **Every termination case goes to the reviewer** (plan 9.12; the author's ruling 2026-11-26: every case with a
  transfer value).
  The desk drafts the statement; the reviewer approves it before the case is entered and the statement is sent.

## 2. The deferred pension (Act s. 69; plan 9.2)

- Credited service `S`: complete months from the date of joining to the termination date (plan 2.2).
- FAE and average YMPE over the three calendar years before the termination year (plan 2.4, 2.5), counting only
  salary paid while a member (R18; the weights below are the project's drafting, approved by the author on 2026-11-27): each
  year weighs `m_y / Σm`, `m_y` its complete months on or after
  the date of joining (salary taken as paid evenly), and the YMPE takes the same weights; three full years give
  1/3 each. No month of membership in the three years: no amount, review.
- Annual pension `P = S/12 × (1.3% × min(FAE, avg YMPE) + 2.0% × max(FAE − avg YMPE, 0))` (plan 4.1), capped at
  `S/12 ×` the s. 8504 defined-benefit limit of the termination year (plan 4.2). A binding cap is a review reason.
- `P` is payable from the normal retirement date `NRD` (plan 2.1), not indexed.

## 3. Early commencement of the deferred pension (Act s. 71, second paragraph; plan 9.3)

- Commencement on the first day of any month from the first day of a month on or after the 55th birthday to `NRD`,
  and strictly after the termination date (Reading R11).
- Points at a commencement date `C` = complete months of age at `C` + `S` (service stops at termination; plan 9.3).
- Unreduced if, at `C`, the member is at least 62 (744 months) or has at least 85 points (1,020 months).
- Otherwise reduced by 0.25% for each complete month from `C` to the earlier of the 62nd birthday and the date the
  member reaches 85 points with `S` frozen (the date `1020 − S` months after the date of birth).
- `U`, the earliest unreduced commencement date: the first candidate whose reduction is zero. A date less than a
  month before the 62nd birthday or the 85-point date counts no complete month, so it is already unreduced (plan 5.3
  as ruled: complete months).
- A member born on 29 February reaches an age on 28 February of a common year, and a month whose start day does not
  exist in the end month is complete on that month's last day (Reading R16, settled).
- **The dates a statement offers** (section 10's early-start line and section 11's options) are also strictly after
  the day the committee receives the request (plan 9.3 as ruled, R17), from `E`, the earliest such date. The value
  (sections 5 and 6) keeps the candidates above: it is determined at the termination date (the project's drafting,
  approved by the author on 2026-11-27).

## 4. The transfer right (Act ss. 98, 99; plan 9.6)

- The member has the right if the termination date is no later than `NRD` minus 10 years (s. 99, first paragraph:
  "at least 10 years under the normal retirement age set by the plan"; Reading R3).
- Windows (s. 99, second paragraph): within 90 days of receiving the s. 113 statement; then within 90 days after each
  fifth anniversary of the termination date; and within 90 days of reaching the age 10 years under normal retirement
  age. The committee has 60 days from the application to make the transfer (s. 99, fourth paragraph).
- Value transferred: at least the s. 61 value at the termination date if applied for within the first window
  (s. 98(2)(a)); otherwise the value on the day of application (s. 98(2)(b)). Interest from the valuation date to the
  first day of the payment month at the rates used for the value (SOP 3520.04).
- The plan does not use the s. 99 prohibition for members entitled to an early pension at least equal to the normal
  pension (moot below age 55).

## 5. The commuted value (Act s. 61; r. 6 s. 67.4; SOP 3520, 3530, 3540)

Computed at each spread corner `(s1, s2)`; the statement shows the range (section 6).

1. **Rates.** The month `M` before the valuation date's month (SOP 3540.02). i7 and iL from Statistics Canada
   v122542 and v122544 (`rules/rates-statcan.json`), annualized `(1 + y/200)² − 1` (SOP 3540.05). First 10 years
   `r1 = i7 + s1`; after, `r2 = iL + 0.5 × (iL − i7) + s2` (SOP 3540.09), each floored at 0 and rounded to the
   nearest 0.10%, half up (SOP 3540.14). **If month `M` is not published, the value cannot be computed: the desk
   says so and the reviewer gets the case** (no fallback to an earlier month, unlike the s. 72 check).
2. **Discount.** Payments fall on the first day of a month. Time from the valuation date `V` to a payment date `D`,
   in months: `T = f + m`, where `m` is the whole number of months from `V'` (the first day of a month on or after
   `V`) to `D`, and `f = (V' − V) in days / the number of days in `V`'s month` (0 when `V` is a first of the month).
   The payment is discounted by `(1 + r1)^−(min(T, 120)/12) × (1 + r2)^−(max(T − 120, 0)/12)`.
3. **Before commencement: interest only.** The plan's death benefit before commencement is the s. 86 value of the
   deferred pension, determined "without reference to the assumptions as to survival or mortality for the period
   prior to the first payment" (Act s. 86, second paragraph). SOP 3520.05 requires the commuted value to include it.
   A benefit that pays the value itself on death leaves the value unchanged by pre-commencement mortality, so the
   value is the payments from `C` on, discounted for interest to the valuation date, with the member (and the
   spouse) alive at `C`. Reading R1.
4. **After commencement.** Monthly payments in advance from `C`. Survival from `C` month by month: for the month
   starting at date `d`, `p ← p × (1 − q)^(1/12)` with `q` the rate at the integer age completed at `d` and the
   calendar year of `d`. Mortality: CPM2014 (composite) with improvement scale CPM-B, `q(age, year) = q2014(age) ×
   Π_{y=2015..year} (1 − CPM-B(age, min(y, 2030)))`; the table's rate at 115 is 1 (r. 6 s. 67.4; premise in
   `docs/legal-checks.md`). The member's own sex (r. 6 s. 67.4: sex-specific); the spouse 50% male, 50% female rates
   (the record holds no spouse sex; SOP 3530.01). Sums run until both lives have passed 116.
5. **Form.** Without a spouse on record: life, 60 monthly payments guaranteed from `C` (plan 6.2). With one: the
   larger of the 60% joint and survivor pension, unreduced (plan 6.1), and the guaranteed form (SOP 3520.10: the
   most valuable option). The spouse is the one on record at the termination date, at their actual age (SOP 3530.04;
   Reading R4).
6. **Value at a commencement date** `V(C) = P × (1 − reduction(C)) / 12 × Σ_k disc(t_k) × a_k`, where `t_k` is the
   time from the valuation date to `C` plus `k` months and `a_k` is the form's payment weight (life: `x_k`, or 1 for
   `k < 60` in the guaranteed form; joint: `x_k + 0.6 × (1 − x_k) × y_k`).
7. **Retirement age (SOP 3530.06; the author's ruling 2026-11-26 that it applies here).** Let `N = V(NRD)`. If some
   `C` before `NRD` gives `V(C) > N` (the early pension exceeds the actuarial equivalent of the normal pension), the
   commuted value is `0.5 × max_C V(C) + 0.5 × V(U)`; otherwise it is `N`. The search is over every first-of-month
   candidate in section 3, at each spread corner separately.

## 6. The range at the band ends (the author's ruling 2026-11-26)

- The FTSE index yields behind s1 and s2 (SOP 3540.07, .08) are paid data and are not used. Each spread lies in
  [0, 1.5%]. The value is computed at `(0, 0)` and `(1.5%, 1.5%)`. Higher rates lower every discount factor and
  `max` and averages of decreasing functions decrease, so these two corners bound the value over the whole box; the
  worked-example calculator also computes `(0, 1.5%)` and `(1.5%, 0)` and checks they fall inside.
- That argument holds within one branch of SOP 3530.06. The value switches branch where the best early value crosses
  the value at `NRD`, and a switch inside the band would break the bound. For this plan it does not happen: `U` is
  never later than the 62nd birthday, before `NRD`, and the plan's 0.25% a month is milder than an actuarial
  reduction, so 3530.06 applies at every point of the band (R2). The desk checks it anyway: if 3530.06 applies at
  one end and not at the other, or the value at the high end exceeds the value at zero spreads, it shows no range,
  drafts no statement and gives the reviewer that reason.
- The statement shows the range. It is not a commuted value determined in accordance with the standards (SOP
  3550.02): the statement says so, and says the reviewer sets the value with the published spreads before payment.

## 7. Payment conditions

- **Degree of solvency (Act s. 143).** The value is paid in proportion to the plan's most recent degree of solvency,
  up to 100%. The degree is plan data (`plan/plan-data.json`, FICTIONAL). The statement shows the first payment
  `value × min(1, degree)` and the balance at both ends.
- **Balance (plan 9.8, within the period of Act s. 146).** Paid within 5 years of the first payment, or by the normal
  retirement age if earlier. The promise is the plan's: s. 146 itself obliges payment of the balance only where the
  member cannot keep the benefits in the plan (1) or the plan pays above its degree of solvency (2), and neither holds
  here (the member may keep the deferred pension; the plan pays at the degree, up to 100%). Plan 9.8 adopts the s. 146
  period, and r. 6 s. 58(9)(e) lets the statement give "the rules determined by the plan". Corrected 2026-12-01 (the
  election spike found it); no amount changes.
- **Ss. 144 to 145.1** are not read for the spike; the statement says the reviewer applies them if relevant.

## 8. The tax limit on a transfer (ITR s. 8517)

- Prescribed amount `A × B`. `A`: the normalized pension (s. 8517(5)): `P` with no reduction, as if starting at the
  time of transfer at 65 (Reading R5: the plan's lifetime pension is the same in both forms, so `A = P`). `B`: the
  table factor for the age attained at the time of transfer; where that factor is less than the next age's, it is
  interpolated by the age in years with its fraction (s. 8517(1)(b)). "Under 50" is 9.0, so between 49 and 50 the
  factor interpolates from 9.0 to 9.4, and below 49 it is 9.0 (Reading R6).
- The time of transfer is not known when the statement is drafted: the statement uses the age at the valuation date
  and says the limit is recomputed at the transfer (it rises with age until 64). The table is in
  `rules/itr-8517.json`.
- The part of the transfer above `A × B` cannot go to a locked-in plan tax-free; the statement shows it at both ends
  as an amount paid in cash, subject to tax (Reading R7).

## 9. The small-benefit refund (Act s. 66)

- A refund right exists if the value is under 20% of the Maximum Pensionable Earnings of the termination year
  (QPP). The figure used is the YMPE from `rules/figures.json` (Reading R8: the QPP MPE equals the CPP YMPE).
- Tested at both ends: below at the high end → the right exists; at or above at the low end → it does not; between →
  "to be determined with the published spreads", a review item.
- Windows: within 90 days of receiving the statement, then every 5 years (s. 66). The committee must first ask the
  member's instructions (s. 66, second paragraph).

## 10. The s. 113 statement (Act s. 113; r. 6 s. 58)

Due within 60 days after the committee learns of the termination. The draft carries: the termination date
(58(1)); the refund right and amount at both ends (58(2)); the deferred pension, its start date, its form and the
early commencement options with `U` (Act s. 113: "the nature of ... other benefits"); the value of the deferred pension
as a range (58(8)(a)); the transfer rules, the degree of solvency, the s. 143 rule and the balance rule (plan 9.8, with the s. 146 period)
(58(9)); the personal information used, with a mention that the member may have errors corrected (58(10)); that the
plan has no annuity purchasing policy (58(11); plan data). The SOP 3550.01 disclosures: the entitlements; the basis
and the rate credited to the payment date; the 9-month period before recomputation (SOP 3520.03, no other period set
by the plan); the payment condition and balance schedule; that the retirement income bought may be more or less than
the pension; and that the range is not in accordance with the standards because the spreads are not used.
**Not built:** r. 6 s. 58(3), the accrual information since the last annual statement (the old system holds no
annual statements).

## 11. Past the transfer cutoff: the r. 6 s. 58(5) statement

A member whose termination date is after `NRD` minus 10 years (section 4) has no transfer right (Act s. 99) and is
entitled to an early pension that may start at once (plan 5.1, 9.3; Act s. 71). Until the member chooses, the s. 113
statement carries r. 6 s. 58(5) (Reading R15), with 58(1), (2), (10) and (11); every such case goes to the reviewer
(plan 9.12).

- **The deferred pension** `P`: section 2, unchanged. No value is computed, so sections 5 to 9 do not apply.
- **Start options:** every first of a month strictly after both the termination date (R11) and the day the request
  was received (plan 9.3, R17), from the first of a month on or after the 55th birthday, up to and including `NRD`;
  no arrears. For each, the reduction months of section 3 (points from
  age only after termination) and the annual pension `P × (1 − 0.25% × months)`, rounded half up to the cent. `E`,
  the earliest option, is the date the pension may start; `U` as in section 3.
- **A last day or a receipt in the month before `NRD`** leaves `NRD` as the only option: the unreduced pension at
  the normal retirement date (Reading R15). A last day, or a receipt, on or after `NRD` leaves none: a postponed
  pension (plan 7.1), which the desk refers to the reviewer with no statement.
- **The statement:**
  - 58(1): the termination date.
  - 58(5)(a): `E`. 58(5)(b): the pension at `E`, yearly and monthly, with its early-payment reduction (months ×
    0.25%). The other adjustments 58(5)(b) names (an early benefit, a seizure, a transfer or partition of benefits,
    integration, postponement) are shown as none: the plan's formula has no integration adjustment (4.1), and
    **not built:** the old system holds no record of an early benefit, seizure or partition, so the reviewer
    confirms none applies (a review reason on every such case).
  - 58(5)(c): the choices and their effect: a start on the first of any month from `E` to `NRD`, the reduction of
    0.25% for each complete month before `U` and none from `U`; the form is set by plan 6, and with a spouse the
    statement adds that the spouse may waive the survivor pension (Act s. 88.1), the committee then saying the form
    paid (Reading R12); a start after `NRD` is referred to a reviewer (plan 7.1).
  - 58(5)(d), (f): none. The plan has no member contributions (3.1), so no excess and no additional voluntary
    contributions. 58(5)(g): **not built:** the old system holds no record of a transfer in or a purchase of past
    service; the statement says the committee confirms any, and the reviewer gets a reason on every such case.
  - 58(2), the refund: the s. 66 test is not computed (Reading R14); the statement says the committee will tell the
    member whether the value is under 20% of the MPE.
  - 58(10): the personal information used (date of birth, sex, date of joining, the spouse's date of birth or none),
    with the mention that the member may have errors corrected. 58(11): from the plan data, as in section 10 (this
    plan has none).
  - A note that the value cannot be transferred (Act s. 99) and how to ask for the pension to start.
- **Due** within 60 days after the committee learns of the termination (Act s. 113), as in section 10.
- **Not built:** 58(3), as in section 10.

## Readings (the project's, for the author)

- **R1.** Before commencement, no mortality: the s. 86 death benefit equals the value itself. Valid only while the
  plan's pre-retirement death benefit is exactly the s. 86 minimum.
- **R2.** A deferred member keeps the plan's section 5 reduction (0.25% a month, 62 or 85 points) with points from
  age only after termination. This is a plan provision the author decides (plan 9.3); with it, SOP 3530.06 fires for
  every case, since 3% a year is milder than an actuarial reduction.
- **R3.** "At least 10 years under the normal retirement age set by the plan" is read as a termination date no later
  than `NRD` minus 10 years (the plan sets a date, not an age); the alternative is the 55th birthday. A member who
  terminates between the two (at most a month) has a transfer right under this reading and is also entitled to an
  immediate early pension; the desk drafts the transfer statement (section 10), whose start options show the early
  pension, and **not built:** the 58(5)(a) and (b) lines for that member, which the reviewer adds (a review reason
  on every such case).
- **R4.** The spouse on record at the termination date is assumed to be the spouse at commencement (SOP 3530.05
  asks for an assumption on the likelihood of a spouse at death; none is made here), and a member with none on
  record is assumed to have none.
- **R5.** `A` in s. 8517 is the deferred pension `P` (both plan forms pay the same lifetime amount).
- **R6.** The s. 8517 factor interpolates between 49 and 50, by the text of s. 8517(1)(b).
- **R7.** The excess over the s. 8517 amount is paid in cash; whether the plan offers any other route is the author's
  to say.
- **R8.** The QPP Maximum Pensionable Earnings equals the CPP YMPE published by the CRA; not checked against
  Retraite Québec's own publication.
- **R9.** The s. 8504 cap uses the termination year's limit.
- **R10.** The date the request states is the last day of active membership (approved 2026-11-26), checked against
  the plan's employment record; one that the record does not confirm goes to review. One day can move credited
  service by a complete month.
- **R11.** A deferred pension cannot start on the last day of active membership: the commencement candidates are
  the firsts of months strictly after the termination date. This differs from "on or after" only when the last day
  is the first of a month. The project's reading, approved by the author on 2026-11-26.

The readings below were added with section 11. The author approved R12 to R15 as drafted on 2026-11-26, settled
R16 by the approval of 2026-11-25, and ruled R17 and R18 on 2026-11-26.

- **R12.** SOP 3520.10 has the value use the most valuable optional form "within the member's control". With a
  spouse, the guaranteed form needs the spouse's waiver, so it is not within the member's control and SOP 3530.09
  may call for an assumption on its likelihood instead. The desk takes the larger of the two forms. For this plan
  it makes no difference so far: the joint and survivor form is paid unreduced (plan 6.1), and it was the larger in
  every valuation an agent review of version 1.2 probed (an observation, not a tracked measurement).
- **R13.** SOP 3530.06, last sentence: a member already entitled to an unreduced pension at the valuation date is
  valued with the valuation date as the retirement date, with any retroactive payments. The desk does not do this:
  it values from the first start date after the termination date and gives the reviewer a reason to confirm the
  value. Reachable only between the 55th birthday and the transfer cutoff, for a member with 85 points at 55.
- **R14.** Past the transfer cutoff no value is computed, so the s. 66 refund test (section 9) is not run. Whether
  the right exists, and with what value, is open for the author; the reviewer checks it on each such case.
- **R15.** A member past the cutoff who has not chosen a start date is "entitled to payment of a retirement pension
  but did not exercise the choices provided for under the plan" (r. 6 s. 58(5)), so 58(5) applies rather than
  58(8), and the statement shows no value. The options run up to and including `NRD`, as for the deferred pension
  (section 3): a last day in the month before `NRD` leaves `NRD` as the one option, the unreduced pension, and the
  desk drafts the statement.
- **R16.** Settled, not pending: the author accepted the separate calculator's readings on 2026-11-25
  (`verify/README.md`, reading 1, as drafted). A 29 February birthday falls on 28 February in a common year, and a
  month whose start day does not exist in the end month is complete on that month's last day. The desk follows it
  in both paths (`statutes.anniversary`, `statutes.months_between`); before version 1.3 it read 1 March.
- **R17.** Decided by the author on 2026-11-26, now plan 9.3: "A pension starts on the first day of a month that is
  after the day the committee receives the member's request." The dates a statement offers are therefore firsts of
  months strictly after both the termination date and the day received, from the 55th birthday, up to and including
  `NRD`; `E` is the earliest; no arrears. A request received on or after `NRD` leaves no option: a postponed pension
  (plan 7.1), review. The retirement path keeps referring a requested start that is not after the request. The author
  chose this option, as worded on the decision put to the author: "start on the first of a month after the request is
  received, written into plan 9.3". The project's drafting, accepted as drafted and approved by the author on
  2026-11-27: the value is unchanged (sections 5 and 6, at the termination date, on R11's candidates); the statements
  print the later of `U` and `E` as the earliest unreduced start offered; a request received on or after `NRD` is
  referred.
- **R18.** Decided by the author on 2026-11-26, now plan 2.4: the author chose this option, as worded on the decision
  put to the author: "only salary paid while a member, averaged over the membership time in the three years". The rest
  of this reading is the project's drafting of that ruling, accepted as drafted and approved by the author on
  2026-11-27: each FAE year enters the average with weight `m_y / Σm` instead of 1/3, `m_y` the complete months of year
  `y` on or after the date of joining (salary taken as paid evenly); the average YMPE takes the same weights; `Σm = 0`
  gives no amount and a review with that reason. With full membership in all three years nothing changes. Retirement and
  termination alike, exact and rounded half up once. The generator is unchanged: it still writes a salary for every
  year, and the record's full-year salary for a year of partial membership is weighted by its months. The labelled cases
  it moves (a joining date after 1 January of the first FAE year): terminations term_tune 0005, 0007, 0009, 0015, 0016,
  0027, 0030; term_heldout 0014, 0017, 0026, 0029, 0038, 0041, 0042, 0043, 0047, 0054; term_heldout2 0001, 0005, 0007,
  0011, 0032, 0039, 0043, 0057, 0059; clean retirements term_heldout 0048 and 0057 and term_heldout2 0002; and the
  section 11 example VB100480. Not moved: the four approved termination examples and the approved retirement examples
  (their members joined before the FAE years).

## Rounding (decided 2026-11-26; the exact arithmetic approved by the author on 2026-11-27)

Money is rounded half up to the cent once, then pieces are derived from the rounded amount, so that every figure
on a statement adds up: the value is rounded first; the s. 143 first payment is the rounded value times the degree
of solvency, rounded; the balance is the rounded value minus the first payment; the cash excess over the s. 8517
limit is the rounded value minus the rounded limit. Rates and factors are not rounded except where the SOP says so
(3540.14). The pension and its early amounts are computed exactly (the figures are decimals; the arithmetic is
rational), so a true half cent rounds up; binary floating point can put it a hair below. This replaced the draft examples' rounding of each piece from unrounded values, which left one example's
two pieces a cent more than its value; four figures in `docs/termination-examples.md` changed by one cent.
