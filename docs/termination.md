# Termination of active membership: the specification

**Status.** Every reading on this page is the project's; the author chose among the options the project proposed,
on the dates below, and no person reviewed the readings or the code line by line. Chosen by the author from the
project's proposed options on 2026-11-26: R2, deferred members keep the section 5 reduction (plan 9.3); R3, the
transfer cutoff is the normal retirement date minus 10 years; R10, the stated termination date is the last day of
active membership, and a stated date the plan's record does not confirm goes to review; for R1 and R4 to R9 and the
four worked examples, the option to keep them as drafted. R16 rests on the author's choice of 2026-11-25 to keep the
separate calculator's readings as drafted. Also chosen on 2026-11-26, the option to keep them as drafted: section 11,
its four worked examples (`docs/termination-examples.md`, "Section 11") and Readings R11 to R15; and two choices that
changed the plan text, R17 (plan 9.3; the author chose this option, as worded on the decision put to the author: "start
on the first of a month after the request is received, written into plan 9.3") and R18 (plan 2.4; the author chose this
option, as worded on the decision put to the author: "only salary paid while a member, averaged over the membership time
in the three years"). Kept as drafted, the author's choice of 2026-11-27 from the project's proposed options: the
project's drafting of R18 (each
FAE year weighted by its complete months of membership, `m_y / Σm`; salary taken as paid evenly over the year; the
average YMPE taking the same weights; a referral when no FAE year has a month of membership); the project's drafting of
R17 (the value unchanged, determined at the termination date on R11's candidates; section 11's "earliest unreduced start
offered", printed on both statements as the later of `U` and `E`, so that no statement shows a date it does not offer; a
request received on or after `NRD` referred); the separate calculator's readings 28 and 29 (`verify/README.md`); in
section 1, the two kinds of case; in section 6, the paragraph on the SOP 3530.06 branch and its two guards; R3's last
sentence; and in Rounding, the exact arithmetic. Chosen by the author from the project's proposed options on
2026-12-01: section 12 (the member's election) with its readings R19 to R28, kept as drafted; plan 9.13 adopted (R21);
and every election goes to the reviewer. Chosen by the author from the project's proposed options on 2026-12-02 (three
choices, named here by the options' own words; what each settles is the project's statement of it): "Add records to old system" (the old
system's register of the records r. 6 s. 58(5)(b) and (g) need; "none" read by the robot counts as confirmed, any
record goes to the reviewer: section 11, R15's not-built items settled); "s. 66: compute value, run test" (past the
transfer cutoff the value is computed and the Act s. 66 test run: sections 9 and 11, R14 as chosen); "s. 8517 inside
range may go out" (section 8: no longer a reason). **The project's reading, not among those choices:** that the s. 99
line is a statement line and not a reason (R83's count); plan 9.12 as amended on 2026-12-02 (the amendment the author
chose from the project's proposed options; its wording the project's) and its readings R77 to R86 (section 13); and
R87 to R89, the project's drafting of what the three choices left open. **Adopted by the project on 2026-12-03:** R88
and R89, so that a case past the cutoff goes out with no reviewer once the register and the s. 66 test clear it, the
setting `PAST_CUTOFF_STRAIGHT_THROUGH_R88` **on** (section 11).

This page specifies how the desk handles a member who leaves employment before retirement (plan section 9, chosen
by the author from the project's proposals on 2026-11-26). The author's choices are marked as such. The readings are
the project's: the author chose to keep R1 to R15 as drafted on 2026-11-26 and R16 on 2026-11-25, chose R17 and R18
among the project's options on 2026-11-26 and kept their drafting on 2026-11-27, and chose R14 anew on 2026-12-02; R87
to R89 are the project's reading, R88 and R89 adopted on 2026-12-03; see Status. The desk
(`services/desk/termination.py`) and the separate calculator (`verify/termination.py`) each implement this page
without importing the other; `tools/termination_examples.py` produced the worked examples.

Sources, all public: the Supplemental Pension Plans Act, CQLR c R-15.1 ("the Act"), and its regulation, CQLR c
R-15.1, r. 6 ("r. 6"), both cited, not reproduced; the CIA Standards of Practice, Section 3500 ("SOP"), cited, not
reproduced; the Income Tax Regulations, C.R.C., c. 945, s. 8517 (Justice Laws, reproduced under SI/97-5, unofficial).

## 1. Who and when

- **The termination date** is the member's last day of active membership (r. 6 s. 58(1); R10 as the author chose it
  from the project's proposals), as the request states it. The old system's employment record holds the last day of employment; a
  stated date that the record does not show (a different date, or no end of employment on record) is a reason for
  the reviewer to confirm it with the employer.
- **The valuation date** is the termination date (SOP 3520.07: the date the member becomes entitled to the deferred
  pension).
- **Two kinds of case.** A member under the s. 99 age limit at the termination date (section 4 below) has a
  transfer right: sections 2 to 10. A member past it has none and is entitled to an immediate early pension: the
  desk computes the pension's start options, values the deferred pension for the Act s. 66 test (the author's choice
  of 2026-12-02 from the project's proposed options) and drafts the r. 6 s. 58(5) statement (section 11).
- **The old system's register** (screen F11; the author's choice of 2026-12-02 from the project's proposed options,
  "Add records to old system"): the
  early benefits, seizures, transfers and partitions of benefits, transfers in and purchases of past service on
  record. The robot reads the whole register; "none" read that way counts as confirmed, any record sends the case
  to the reviewer, and a register not read, or read in part, is not "none" (section 11; R87 for a member with a
  transfer right).
- **Straight through or to the reviewer** (plan 9.12 as amended 2026-12-02, section 13). The desk drafts the
  statement, and the separate calculator computes it again. The case is entered and the statement sent with no
  reviewer only when every fact is confirmed on the old system, the desk gives no reason, and the two calculators
  agree to the cent; otherwise the reviewer approves it first, as every case did before 2026-12-02 (the author's
  choice of 2026-11-26 from the project's proposed options: every case with a transfer value to the reviewer).

## 2. The deferred pension (Act s. 69; plan 9.2)

- Credited service `S`: complete months from the date of joining to the termination date (plan 2.2).
- FAE and average YMPE over the three calendar years before the termination year (plan 2.4, 2.5), counting only
  salary paid while a member (R18; the weights below are the project's drafting, kept as drafted by the author's choice
  of 2026-11-27 from the project's proposed options): each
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
  as the author chose it: complete months).
- A member born on 29 February reaches an age on 28 February of a common year, and a month whose start day does not
  exist in the end month is complete on that month's last day (Reading R16, settled).
- **The dates a statement offers** (section 10's early-start line and section 11's options) are also strictly after
  the day the committee receives the request (plan 9.3 as the author chose it, R17), from `E`, the earliest such date. The value
  (sections 5 and 6) keeps the candidates above: it is determined at the termination date (the project's drafting,
  kept as drafted by the author's choice of 2026-11-27).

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
7. **Retirement age (SOP 3530.06; that it applies here is the project's reading, chosen by the author from its
   proposals on 2026-11-26).** Let `N = V(NRD)`. If some
   `C` before `NRD` gives `V(C) > N` (the early pension exceeds the actuarial equivalent of the normal pension), the
   commuted value is `0.5 × max_C V(C) + 0.5 × V(U)`; otherwise it is `N`. The search is over every first-of-month
   candidate in section 3, at each spread corner separately.

## 6. The range at the band ends (the author's choice of 2026-11-26 from the project's proposed options)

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
  as an amount paid in cash, subject to tax (Reading R7). **The limit inside the range is no reason** (the author's
  choice of 2026-12-02 from the project's proposed options, "s. 8517 inside range may go out"): whether any part is
  paid in cash depends on the spreads applied, and the statement prints the cash part at both ends and says the
  limit is recomputed at the transfer. From version 1 to 2.5 the desk gave the reviewer a reason for it (the
  setting `S8517_INSIDE_RANGE_IS_REASON` restores it).

## 9. The small-benefit refund (Act s. 66)

- A refund right exists if the value is under 20% of the Maximum Pensionable Earnings of the termination year
  (QPP). The figure used is the YMPE from `rules/figures.json` (Reading R8: the QPP MPE equals the CPP YMPE).
- Tested at both ends: below at the high end → the right exists; at or above at the low end → it does not; between →
  "to be determined with the published spreads", a review item. "Under" is strict: a value at exactly 20% gives no
  right.
- **Past the transfer cutoff too** (the author's choice of 2026-12-02 from the project's proposed options, "s. 66:
  compute value, run test"): s. 66, first paragraph, gives the right to "a member who ceases to be an active member"
  whose value is under the threshold, exercised "before a pension commences"; its words set no age limit. The value
  tested is computed as every value here is (sections 5 and 6; Reading R88), and the statement prints the answer
  (section 11; R89).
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
statement carries r. 6 s. 58(5) (Reading R15), with 58(1), (2), (10) and (11). The author's choices of 2026-12-02
from the project's proposed options settle 58(5)(b) and (g) by the register and have the s. 66 test run (R14 as
chosen). That such a case may then go out with no reviewer, under plan 9.12 as amended (section 13, the project's
wording), rests on Readings R88 (the value the s. 66 answer rests on) and R89 (the 58(2) line printed), the project's
reading, adopted on 2026-12-03. **In force since 2026-12-03 (the setting `PAST_CUTOFF_STRAIGHT_THROUGH_R88` on):** such
a case goes straight through when the register is read in full and empty, the s. 66 test says no, and nothing below
refers it (run end to end once on `term_heldout4`, a spent set, as a regression: README). With the setting off (in force from 2026-12-02 to 2026-12-03) every case
past the cutoff goes to the reviewer, its value and s. 66 answer computed, compared with the separate calculator and
shown, with the reason "R88 and R89 not adopted", and the gate holds it by a check of its own
(`no_unapproved_reading`, section 13), so even with every desk reason off (R83) it does not go out. That the value
cannot be transferred (Act s. 99) is a line of the statement, not a reason: the project's count of 2026-12-02 (R83,
the project's reading), not among the author's choices; before, R83 counted it as one.

- **The deferred pension** `P`: section 2, unchanged.
- **The value, for the s. 66 test only** (R14 as chosen; Reading R88): sections 5 and 6 at the termination date, on
  R11's candidates, at both ends of the band, with SOP 3530.06 (which applies to "deferred pensions for a plan
  member who may also be entitled to an immediate pension"). A member already entitled to an unreduced pension at
  the termination date (62 or 85 points) gets R13's reason, as before the cutoff. The value is not printed (R15);
  sections 7 (payment conditions) and 8 (s. 8517) do not apply, since there is no transfer. A value that cannot be
  computed (rates not published), or ends that do not bound it, leaves the refund line as before ("the committee
  will tell you") with that reason.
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
    0.25%). The other adjustments 58(5)(b) names: integration and postponement are none (the plan's formula has no
    integration adjustment, 4.1); an early benefit, a seizure, a transfer or partition of benefits come from the old
    system's register (the author's choice of 2026-12-02 from the project's proposed options): "none" when the register, read in full, holds none of
    them; a record is named for the committee to state its effect, and the case goes to the reviewer; a register not
    read in full is said to be so, and the case goes to the reviewer.
  - 58(5)(c): the choices and their effect: a start on the first of any month from `E` to `NRD`, the reduction of
    0.25% for each complete month before `U` and none from `U`; the form is set by plan 6, and with a spouse the
    statement adds that the spouse may waive the survivor pension (Act s. 88.1), the committee then saying the form
    paid (Reading R12); a start after `NRD` is referred to a reviewer (plan 7.1).
  - 58(5)(d), (f): none. The plan has no member contributions (3.1), so no excess and no additional voluntary
    contributions. 58(5)(g): from the old system's register (the author's choice of 2026-12-02): no pension
    constituted by a transfer of benefits or assets or a purchase of past service when it holds none; otherwise as
    for 58(5)(b).
  - 58(2), the refund (R14 as chosen; Reading R89): the threshold, 20% of the MPE of the termination year, and the
    test's answer: not entitled; entitled (on application within 90 days of receiving the statement, then every 5
    years, before the pension starts; the committee gives the amount, set with the published spreads; a review
    reason, as in section 9); or to be determined with the published spreads (a review reason). Never the value
    (R15).
  - 58(10): the personal information used (date of birth, sex, date of joining, the spouse's date of birth or none),
    with the mention that the member may have errors corrected. 58(11): from the plan data, as in section 10 (this
    plan has none).
  - A note that the value cannot be transferred (Act s. 99) and how to ask for the pension to start.
- **Due** within 60 days after the committee learns of the termination (Act s. 113), as in section 10.
- **Not built:** 58(3), as in section 10; the effect of a record on the pension (the committee states it: such a
  case always goes to the reviewer).

### 11.1 The register (screen F11)

The old system (FICTIONAL) keeps a register of the records 58(5)(b) and (g) need, one line per record: a code, its
label, a date and an amount. Codes: `PA` an early benefit, `SA` a seizure, `CE` a transfer of benefits between
spouses, `PT` a partition of benefits (58(5)(b)); `TR` a transfer of benefits or assets received by the plan, `RS` a
purchase of past service (58(5)(g)). Every line is followed by a total line; an empty register shows a total of 0 and
"AUCUNE INSCRIPTION"; a register not loaded shows an error. The robot reads the screen after the employment screen
and returns `records`: the list read, `[]` for none, or null with `records_note` when the screen is not loaded, the
table or its total line is missing, the total does not count the lines read, an empty total lacks its "AUCUNE
INSCRIPTION" line, or a line cannot be read (an unknown code, a date or an amount it cannot parse). Only `[]` counts
as none: the gate's check `no_benefit_record` (section 13) and the desk's reasons each refuse anything else, and the
statement as mailed is read back against the register read (a "none" printed over a record is a problem). The screen
names the member it shows (`NO PARTICIPANT`), and a screen of any other member, or of none, is not read.

**What "read in full" means, and does not.** In full as far as the old system's own total says: the total is the old
system's count of its own lines, so the check catches the robot's misreading of the screen (a line dropped, a line it
cannot parse), not a register the old system itself holds incompletely; a record the old system never received (a
seizure order sent to the employer only) is not seen. A real register that pages and prints a total per page would
pass the count on its first page: pagination needs its own reading before a real system is connected.

**Read again just before mailing** (fix of 2026-12-02, the project's). A case is decided on the register as read with
the record; for a case that waits for the reviewer, that read can be days old when the statement is mailed. So the
robot reads F11 again (`GET /member/<no>/register`) in the step right before the desk prepares the mail, on every
route to the mail (n8n "Read the register again (screens)"), and the desk compares it with the read the case was
decided on (`desk.register_changed`). The same whole read, of the case's own member (the robot's answer names it),
mails the statement; a new or removed line, a read not whole, a read of another member, or no second read sends the
case back to the reviewer, its old-system entry kept (never entered twice). It goes back **judged again** on the
register as read now (`desk.judged_again`, as at assessment): its reasons, the gate's checks, the draft statement and
its read-back all come from that read, so the page the reviewer approves names what the register now holds, never the
"none" drafted before. The desk's own stop is not counted a failure: a new pass queues it for the reviewer. Until
2026-12-03 only a termination was read again (its reviewer's letters too); since R90 every mailing of every kind is (a
retirement's statement, a year-end recompute's revised statement or confirmation, an answer's notice, a reviewer's
letter).

**What the second read costs** (fails safe, by design). A case decided on a register not read in full, and approved by
the reviewer so, goes back once more when the second read is whole (the read changed), and needs a second approval. A
register the old system cannot show at all (ERR 060) sends every termination back at mailing, approved or not: none is
mailed until the register can be read, even with a person's approval; since R90 (2026-12-03) the same holds for every
case that mails, not only a termination.

## 12. The member's election: the reply to the statement

**Status.** This section and its readings R19 to R28 were drafted from the election spike (`docs/problem.md`,
"Election: what the spike taught"). Chosen by the author from the project's proposed options on 2026-12-01: every
reading kept as drafted; R21 written into the plan as 9.13, adopted that day; and every election goes to the reviewer
(open question 4). Every choice that depends on a reading is a named setting in `services/desk/readings.py`, so a
later change of reading is a one-line change there plus its tests. The separate calculator (`verify/election.py`) keeps
its own copy of the window readings, so a changed reading is made in both, and their agreement test fails until it is. R29 (the balance
rests on plan 9.8) is settled and is in section 7.

Sources, all public: the Act, ss. 66, 69, 71, 98, 99, 101, 113, 143, 146; r. 6, ss. 18, 19, 28, 29, 30, 67.5. Both
cited, not reproduced.

### 12.1 What the member may answer

- **Keep the deferred pension** (Act s. 69; plan 9.2). Every statement offers it. Keeping is not an application:
  a member who does nothing keeps the pension, no deadline applies, and keeping closes nothing. The transfer right
  reopens in the later windows (s. 99, second paragraph, subparagraphs 2 and 3) (R26).
- **Transfer the value** (Act ss. 98, 99; plan 9.6). Offered only where the statement shows a value range (a
  transfer right, section 4). The application names the destination, "such pension plan as he indicates" (s. 98).
  r. 6 s. 28 lists the vehicles outside the Act: a LIRA (s. 28(4), s. 29), a LIF (s. 28(3.1), s. 18), an annuity
  contract (s. 28(5), s. 30), another supplemental plan (s. 28(1), (2)), or the locked-in account of a VRSP (s. 28(2.1),
  (2.2)). A plan governed by the Act is a destination by s. 98 itself.
- **A refund** (Act s. 66; plan 9.10). Offered only where the statement said the member is entitled (section 9,
  refund "yes"). It has two steps: the member's application, then the committee's notice asking for instructions on
  the refund formula (s. 66, second paragraph) (R28).

The termination statement prints the case's reference: `ST-` and 16 characters, derived from the request itself,
so it survives a desk reset and is also the reference the old system's dossier carries. The answer is matched to
its statement by that reference only, never by the desk's row number.

### 12.2 The windows (Act s. 99, second paragraph; s. 66, first paragraph)

Let `S` be the day the member received the statement (R19), `T` the termination date, `C` the transfer cutoff
(section 4, R3), `NRD` the normal retirement date and `D` the day the desk received the application (R27).

- **First window**, transfer and refund: `S` to `S + 90 days`. `S` is day 0, so day 90 is inside and day 91 is
  outside (R20).
- **Fifth-anniversary windows**: `A_k` is the k-th fifth anniversary of `T` (`T + 5k` years; a 29 February
  falls on 28 February, R16). Each window runs from `A_k` to `A_k + 90 days`. For a transfer, a window opens only while
  `A_k` is not after `C` ("subsequently and not later than the date provided for in paragraph 3", R22). For a refund,
  s. 66 sets no end; the desk lists the anniversaries before `NRD`, since a refund is "before a pension commences"
  (R22).
- **Cutoff window**, transfer only: `C` to `C + 90 days`, the member having reached "an age which is 10 years under
  normal retirement age" on `C` (R23).
- **The application** counts on `D`. It falls in the first window whenever `D` is from `S` to `S + 90 days`, even
  when a window that started earlier also holds it: a last day just before `C` and a statement received just after
  it put an answer in both the cutoff window and the first. Otherwise it falls in the earliest window that holds
  `D`. In the first window the value is
  the statement's (s. 98(2)(a): the s. 61 value at `T`; the same value for a refund). In a later window it is the
  value on the day of application: s. 98(2)(b) for a transfer, and for a refund r. 6 s. 67.5 (assumptions at the
  application date, with interest to the refund). The desk computes no such value. The confirmation states the
  basis, and the reviewer sets the amount.
- **Outside every window** approval is impossible (12.4). The reviewer answers by hand, and the desk shows the next
  window.

### 12.3 Dates

- Every legal date the desk derives from an instant is the calendar date in Québec (`America/Toronto`), on every
  path: the day a request or an application is received (retirement, termination and election alike), and the day
  the statement was mailed (R27). An answer sent at 20:48 on 30 November in Québec is received on 30 November,
  not on 1 December (UTC). The model cost runs (`intake-YYYY-MM-DD`) are not legal dates and stay in UTC.
- **The instant a request is received** is the one its own channel records, not when the desk gets to it:
  - an email: when the desk's mail server received it, its IMAP INTERNALDATE, which the desk reads from the mailbox
    by the message's number. It is never the `Date` header, which the sender writes. An email the trigger picks up
    late, or one the mailbox reconciliation finds skipped and a later fetch takes, keeps the day it arrived;
  - a form: when it was submitted, n8n's `submittedAt`, passed beside the form's fields (never one of them, so the
    same form sent twice is still one request). n8n sets it on its server: on 2026-12-01 a false date posted as an
    extra part named `submittedAt`, as `field-submittedAt`, as an extra `field-13` and in the query string was
    ignored each time, and the desk recorded the server's time; a body that is not multipart is refused (415). No
    form has a field labelled `submittedAt` (`tests/test_workflows.py`).
  - If neither can be read, or the time is more than 10 minutes after the desk's own clock, the desk dates the
    request when it registers it. It records that it did, and why, on the case (`received_from`, `received_note`),
    and the reviewer's page says so. A case registered before this rule existed has no `received_from`: it was
    dated on registration. A test run that has set the desk's day (`POST /clock`) dates every arrival on that day.
- The committee makes a transfer within 60 days of receiving the application (s. 99, last paragraph): `D + 60`
  (R20).
- The s. 66 notice: with no reply within 30 days of its sending, the committee may make the refund (s. 66, second
  paragraph). The notice prints that date: the day it is mailed plus 30 (R20).

### 12.4 Hard stops: approval is impossible

The desk records the stop and its reason on the case. The reviewer's screen shows the reasons, offers no approve
control and no confirmation, and the desk refuses an approval sent to it anyway (HTTP 409). The desk checks the
stops again when the reviewer decides. With a stop, the election's calculation copies no figure from the statement
it names. Each stop is the same discipline as `drafted()` for a termination with no range.

1. No reference stated, or (by email) a reference that is not written in the message as such.
2. No termination case on the desk carries that reference.
3. The case named belongs to another member.
4. Its statement has not been sent.
5. No choice was read, or the choice is one the statement did not offer: a transfer where it showed no value range
   (past the cutoff, or no value), or a refund where it did not say "entitled".
6. A transfer or refund applied for outside every window (12.2).
7. A transfer with no destination named: no r. 6 s. 28 vehicle, or no receiving institution, or no account,
   contract or plan number. A vehicle read from a message that the member's own words do not support counts as not
   named (12.5).
8. A transfer without the receiving institution's acceptance (R21; plan 9.13): the election waits. An acceptance
   status read from a message that the member's own words do not support counts as not stated (12.5).
9. A transfer or refund already approved on the same statement: the value is already being paid.

### 12.5 For the reviewer (approval stays possible)

Every election goes to the reviewer (open question 4, the author's choice of 2026-12-01 from the project's proposed
options; the setting
`EVERY_ELECTION_TO_REVIEW`). The reviewer also sees the plan 8.3 checks (surname, date
of birth, the address on record), the reading checks every path shares (each date the model read must be written in
the message; a question mark goes to a person), another election open on the same statement, a later window (the
value on the day of application), the s. 8517 cash part (plan 9.9), the spouse on record (R24), and that the desk
holds no attachment, so the reviewer confirms the institution's acceptance.

A transfer's vehicle and its acceptance, when the model read them from a message, must be supported by the member's
own words, the way each date it reads must be written there. The member's own words are the message less what it
quotes and less what the desk wrote. Quoted: lines starting with ">", and the original under an attribution line
("On ... wrote:", "Le ... a écrit :", or a line with an address ending "wrote:" / "a écrit :"), a forwarded header
("-----Original Message-----"; "From:" then "Sent:", "To:" or "Subject:"; "De :" then "Envoyé :", "À :" or
"Objet :", any space before the colon, also in Gmail's bold "*From:*"), or a rule line alone (ten or more "_", "-" or
"="), since the desk's own mail says "is attached" / "ci-joint". What the desk wrote: any sentence of its mails (both
languages) or of the statement the answer names, pasted with no quote mark (`desk.desk_texts`). A word counts only if
no negation stands before it in its clause ("not attached", "pas jointe", "a LIF, not a LIRA", "no acceptance letter
attached", "Je n'ai pas encore la lettre d'acceptation jointe"); a clause ends at punctuation or at "and", "but",
"et", "mais"; "no" counts unless a number, a period or "de" follows it. The vehicle needs one of its names or acronyms in English or French (LIRA/CRI,
LIF/FRV, annuity contract/contrat de rente, VRSP/RVER) or, for another pension plan (r. 6 s. 28(1)), a plan of a new,
next, future or other employer, a new or other plan, or a receiving plan: the plan the member is leaving names no
destination;
"attached" needs a word for enclosed now (attached, enclosed, ci-joint, jointe) and no word for later; "to follow"
needs a word for later (will follow, will come, later, suivra, viendra, à venir). A purchased life annuity ("une rente viagère achetée",
its plural and close forms) is annuity wording. Otherwise the field counts as not stated: a hard stop (12.4, stop 7
for the vehicle, stop 8 for the acceptance) names the field and the value read and asks the member to state it, and
there is no approve control (`election.unsupported`; the word lists `VEHICLE_WORDS`, `ACCEPTANCE_WORDS`). The stop is
the project's reading of plan 9.13 and of the existing "no destination" stop (2026-12-01), shown to the author with
this change. A form's dropdown is the member's own answer and is not checked this way.

### 12.6 What is mailed (R25, R28)

No text prescribes a confirmation of an election (R25). After the reviewer approves, the desk enters the election
in the old system and mails one document to the address on record:

- **Transfer:** the destination; the window it was received in and the value's basis (s. 98(2)(a) or (b)); the
  value range at `T` from the statement (first window only); interest to the transfer at the rate used for the
  value (s. 98, second paragraph); the payment by `D + 60` (s. 99); the first payment at the degree of solvency
  and the balance under plan 9.8, within the period of s. 146 (section 7, R29); the cash part above the s. 8517
  limit (plan 9.9); that once the value is paid the deferred pension ends, except the plan 9.8 balance (plan 9.13);
  with a spouse on record, that the receiving contract carries the spouse's death benefit (R24).
- **Keep:** the deferred pension and its date; that keeping closes nothing (s. 69); the member's own transfer
  windows from `D` on, as computed (never a generic "after each 5th anniversary"), or none; early start on written
  application from the earliest start date (s. 71; plan 9.3); an updated statement on written request (s. 113,
  second paragraph).
- **Refund:** the committee's s. 66 notice. The application's window and the value's basis; the refund formulas
  the member may choose from: cash (taxable), or a transfer to an RRSP, a RRIF or the non-locked-in account of a
  VRSP (r. 6 s. 28(3)); and that with no reply within 30 days of its sending the committee may make the refund,
  with that date. The member's instructions in reply are **not built**: a person handles them.

### 12.7 The old system

The election is a dossier of its own, entered through the entry and confirm screens: type `X` (transfer), `D`
(deferred kept) or `B` (refund), dated `D`, with the deferred pension's form and monthly amount, under the
election's own reference, so a rerun finds it. Nothing on the old system's screens links it to the `T` dossier;
the link, the destination and the value live on the desk and in the mailed document.

### 12.8 Not built

The member's instructions in reply to the s. 66 notice; a value at a later window's application date (s. 98(2)(b),
r. 6 s. 67.5); attachments (the form asks only whether the acceptance is attached); a partition or seizure in
progress (Act ss. 107 to 110); the s. 71 application to start the pension early; withdrawing an application (the
texts read are silent); interest to the payment date as an amount.

### 12.9 Readings R19 to R28 (the setting each one is)

The project's readings, all kept as drafted by the author's choice of 2026-12-01 from the project's proposed options.

- **R19. When the statement is received** (s. 99(2)(1), s. 66): the texts do not define receipt. The day the desk
  mailed it (`STATEMENT_RECEIVED_DAYS_AFTER_MAILING = 0`). Counting from the mailing day can only shorten the first
  window, so a late answer is referred to the reviewer, never refused.
- **R20. Counting days** ("within 90 days from", "60 days from", "within 30 days of"): the start day is day 0
  (`WINDOW_LAST_DAY = 90`, `TRANSFER_DUE_DAYS = 60`, `NOTICE_REPLY_DAYS = 30`). The texts read set no computation
  rule; an interpretation statute may (not read).
- **R21. The receiving institution's acceptance.** r. 6 ss. 19, 29 and 30 require the receiving LIF, LIRA or
  annuity contract to conform to a standard contract registered with Retraite Québec; nothing says how the plan
  knows. A plan provision, plan 9.13 (`plan/plan-text.md`, adopted 2026-12-01): a transfer application comes with
  the institution's written acceptance naming the account type; without it the election waits and the reviewer sees
  why (`ACCEPTANCE_REQUIRED = True`); once the value is paid the deferred pension ends, except the plan 9.8 balance.
- **R22. The fifth-anniversary windows** stop at the cutoff for a transfer (`ANNIVERSARIES_STOP_AT_CUTOFF = True`);
  for a refund they run to `NRD` (`REFUND_ANNIVERSARIES_BEFORE_NRD = True`).
- **R23. "Attains an age which is 10 years under normal retirement age"** (s. 99(2)(3)) is reached on the transfer
  cutoff `C` of R3 (`CUTOFF_WINDOW_FROM = "transfer_cutoff"`); the alternative is the 55th birthday
  (`"birthday_55"`), up to a month earlier.
- **R24. No spouse's consent to a transfer** (`SPOUSE_CONSENT_REQUIRED = False`). No text requires it; the spouse's
  death benefit follows into the LIRA, LIF or annuity contract (r. 6 ss. 29(3), (5); 19(4); 30(3) to (5)), and the
  spouse's waivers there go to the institution (ss. 29(6), 19(5), 30(5)).
- **R25. The confirmation's content**: 12.6. No text prescribes it.
- **R26. Keeping is not an application** (s. 69): a "keep" answer is recorded, entered and confirmed, never
  required; silence means the same (`CONFIRM_KEEP = True`; with `False` the reviewer answers a "keep" by hand).
- **R27. The local clock**: `LEGAL_TIMEZONE = "America/Toronto"` (12.3).
- **R28. A refund is two steps**: the application, then the s. 66 notice (12.6), with the formulas of r. 6
  s. 28(3) (`REFUND_FORMULAS`).

### 12.10 Known limits

- **The word lists decide what counts as stated** (12.5): a vehicle or acceptance the member words in a way the lists
  lack is stopped and must be asked again, even when the model read it right. The lists and both transfer sets'
  wordings were written in the same session. Measured: on the recorded readings of
  `eval-elect_transfer-20261201T205403Z`, judged again after the change (a rescore, not a new held-out result), 0 of
  54 vehicles and 0 of 56 acceptances read right are stopped, one wording ("rente viagère achetée") having been
  added from that run; on `elect_ground`, held out and run once (`eval-elect_ground-20261201T214438Z`), 1 of 49 and
  0 of 45 ("the registered pension plan at my new job" is not in the plan list). A wording no set has shown can
  still be stopped.
- **Desk changes after the measured runs.** The numbers above are for the desk at d4cd6ac, the one
  `eval-elect_ground-20261201T214438Z` measured. Two changes came after it, both tested but measured on no held-out
  set: 7135ffd (a French header with a no-break or narrow no-break space before the colon is a quote) and a137eaa
  (negations to the clause start, "no" before a noun, "will come" / "viendra" as later, an address line ending
  "wrote:", Gmail's bold header, a rule line, the desk's own sentences pasted). Each time, both runs' recorded
  readings were judged again with no model call (rescores, not new held-out results): no approve control and no stop
  changed on either run.
- **What the grounding does not see.** A client that quotes in a way 12.5 does not list leaves the quote in the
  member's words. A negation after the word ("Acceptance attached? Not yet.") is not seen, nor one in an earlier
  clause ("I don't have it, and it is attached" names "attached"). "no" followed by a number, a period or "de" is not a
  negation ("compte no 12", "No de participant"), so "no. of acceptances attached" would count. A negated word for
  later ("I can't send it until later") does not cast doubt on an "attached". Of the desk's own words, only its mails
  and the statement the answer names are matched; a confirmation or s. 66 notice document from another case, and a
  sentence under 20 characters, are not. An acceptance word that is about something else ("I attach the signed
  form") still supports "attached"; no set measures that. The model reads the whole message, quote included, since
  the reference may be there only: the stop, not the reading, keeps a quoted word from deciding.

- **An email quoting any statement reference is read with the election prompt**, whatever it asks; one that is not
  an election comes back as "other" and goes to the reviewer with no approve control.
- **With `EVERY_ELECTION_TO_REVIEW = False`, a clean "keep" would be entered without a re-check**: stop 9 is
  checked again only when the reviewer decides, so that setting needs a re-check at entry first.

## 13. Straight through: plan 9.12 as amended (2026-12-02)

**Status.** The author's choice of 2026-12-02 from the project's proposed options ("Amend 9.12, build that first"):
run the second calculator on every
live termination; a termination goes straight through only when every fact is confirmed on the old system and both
calculators agree to the cent; anything else still goes to the reviewer. The plan's wording (9.12) and the readings
below are the project's drafting of that choice: the project's reading. Each reading is a named setting in
`services/desk/readings.py`; each check is a function in `services/desk/straight.py`; the agreement is
`services/desk/second.py`.

**How it runs.** For every termination the desk computes (sections 2 to 11), the desk starts the separate calculator
(`verify/termination.py`) in a process of its own (`python -I`, from its own folder, the desk's code not importable
there) and gives it what the desk was given: the member's record as the robot read it, the last day the request
states, the day it was received, and the channel. Never a figure the desk computed. The two results are compared on
every figure the statement prints and the dates that drive them, every one of them required on both sides; the
statement as it will be mailed is then read back against the separate calculator's figures. The case is clean only
when each confirmation below is present and holds (a check that does not run, or is missing, leaves its name missing: the case goes to the
reviewer). A clean case is entered in the old system and its statement mailed exactly as an approved one is; the
case's page shows that the desk sent it and the confirmations it rests on. A reconciliation
(`POST /reconcile/straight-through`) lists any termination routed clean without them, and any computed termination
without the separate calculator's record.

- **R77. The amended rule in force** (`TERMINATION_STRAIGHT_THROUGH = True`). False sends every termination to the
  reviewer, as plan 9.12 read before.
- **R78. The last day confirmed by the employer** (`CONFIRM_LAST_DAY_ON_RECORD`). The old system's employment screen
  (F9) is kept from the employer's notices: a status TERMINE with a last day is the employer's confirmation. The
  stated last day equals it and is not after the day received. (A separate employer notice channel is not built.)
- **R79. The record found, the identity matching** (`CONFIRM_IDENTITY`): plan 8.3 (member number, surname, date of
  birth; by email, the address on record), and a spouse, where stated, as the record shows.
- **R80. Earnings final for every year used** (`CONFIRM_FINAL_EARNINGS`): each FAE year with a month of membership
  marked final on the year-end screen (F10) at the earnings screen's figure (R30, R36).
- **R81. No member question** (`NO_MEMBER_QUESTION`): none read by the model, no question mark in what the member
  wrote (the email's subject or body, the form's comment box). A question written without a question mark rests on
  the model alone (README, Limits). **As amended 2026-12-02 (version 2.5, the project's reading;
  `STATEMENT_ASK_IS_NO_QUESTION`):** a reading whose whole text only asks to be sent the statement the desk drafts
  anyway ("Please send me my termination statement.", "Merci de m'envoyer le relevé prévu."), in the fixed forms of
  `calc.STATEMENT_ASK`, is the request itself, not a question, provided the member's own words also hold a listed
  form of the request and nothing but sentences the desk accounts for (greetings, a sign-off, the record's name with
  nothing else on its line, a subject naming the termination, the member's own last day with the plan's employer if
  named, number, date of birth or the record's spouse in listed shapes); any other sentence, any line starting with
  ">", or a question mark of the kinds in `calc.QUESTION_MARKS` (ASCII, inverted, Arabic, reversed, full-width, small,
  Armenian, Ethiopic, the interrobang) keeps it a question. The model's paraphrase alone never clears the stop.
- **R82. No other case on the member** (`NO_OTHER_OPEN_CASE`): an election, a recompute, a retirement or the same
  request again, in **any** state, closed included: a termination a reviewer rejected to answer by hand is closed, and
  the member's next request must not go out over that hand answer. The number is matched without regard to case or
  spaces. (Widened on 2026-12-02 after review; it read "in any state but closed".)
- **The register read in full and empty** (`CONFIRM_NO_BENEFIT_RECORD`, the check `no_benefit_record`; the author's
  choice of 2026-12-02 from the project's proposed options): the old system's register (section 11.1) read by the
  robot in full, with no record. A record, a register not read, or one read in part leaves it unconfirmed. On every
  termination (R87).
- **R83. No desk reason of any kind** (`NO_DESK_REASON`): every reason of sections 1 to 11 still sends the case to
  the reviewer (the R3 window, R13, a value not computable or not bounded, a refund right or one to be determined,
  the s. 8504 cap, a record in the register or a register not read in full, a postponed pension, a date not written
  in the request, a spouse that contradicts the record). Since the author's choices of 2026-12-02 from the project's
  proposed options the s. 8517 limit inside the range is no reason, and past the cutoff the 58(5)(b), (g) and R14
  items are settled by the register and the s. 66 test. The project's reading, not among those choices: that the
  value past the cutoff cannot be transferred (Act s. 99) is a line of the statement, not a reason (the project's
  count, 2026-12-02); and with `PAST_CUTOFF_STRAIGHT_THROUGH_R88` off (as from 2026-12-02 to 2026-12-03), every case
  past the cutoff carries the reason "R88 and R89 not adopted" (section 11), and the gate's own check `no_unapproved_reading` fails for it, apart
  from this one (the register is held twice the same way, and so is the s. 66 answer: `no_refund_right`).
- **R84. Both calculators agree to the cent** (the rule itself, not a setting): every money figure the statement
  prints equal to the cent; dates, months and the rates exactly; the s. 8517 age and factor at the four places
  printed; the refund answer; and the separate calculator gives no reason of its own. A figure only one side has, an
  error or a timeout is not agreement. Its figures the desk prints but it did not give before 2026-12-02 (the monthly
  deferred pension and each option's monthly amount in cents, the FAE in cents, the earliest unreduced start offered)
  are derived in `verify/termination.py` from its own exact values (`verify/README.md`). Since the review of
  2026-12-02 the comparison also covers the service in years (printed to four places) and the form (JS60 with a
  spouse on record, G060 without, plan 6), every figure of the case's kind must be given by both (a figure neither
  gives is no agreement), and **the statement as mailed is read back** (`services/desk/printed.py`): rendered from the
  stored calculation by the code that mails it, each row is found by the section its label cites and each figure it
  prints (money, dates, the rates month, the four-place numbers, the percentages, the months, the FAE years) must be
  exactly the separate calculator's, in order; the member's dates against the record, the degree's date and the
  annuity line against the plan data. Since 2026-12-02 the statement past the transfer cutoff is read back too (the
  author's choices of that day, with R88 and R89, let such a case go out): its rows by the paragraphs of r. 6 s. 58(5) they cite, the pension, the
  amount at `E` and its reduction, the dates offered, the form, the s. 66 threshold and answer, and the two register
  rows against the register read. Past the cutoff the comparison also covers the value at both ends, the rates
  month and rates, the form and the s. 66 threshold and answer (the value is compared, not printed).
- **R85. The day received dated by the mailbox or the form** (`CONFIRM_RECEIPT_DATED`; added 2026-12-02 after
  review). The day received sets the start options the statement prints, and both calculators take it from the desk,
  so their agreement cannot confirm it. It must come from the mailbox's receipt time (an email) or n8n's submission
  time (a form), not from the desk's registration fallback (`desk.arrival`); a test run's set day counts only where
  the desk allows one (`DESK_CLOCK_SETTABLE`).
- **R86. No note from the model** (`NO_MODEL_NOTE`; added 2026-12-02 after review). The model is asked for anything
  odd (a contradiction, a correction in the text); with no reviewer such a note would reach nobody, so any note sends
  the case to a person.
- **The s. 66 answer, read by the gate itself** (`straight.no_refund_right`; added 2026-12-03 with the release past
  the cutoff, the project's): a termination goes out only when the s. 66 test ran and says "no". A refund right, an
  answer to be determined or a test that did not run fails this check apart from the desk's reason (R83), so a refund
  right is held twice, as the register is. Before the release the past-cutoff hold covered it; a refund line names
  neither the amount nor the method (r. 6 s. 58(2)), which a person completes.

What the agreement shows: two implementations of this page compute the same figures from the same inputs. They share
their authors' model family and every reading this page fixes, so agreement does not show the readings right
(README, "How it was built and checked"). They also share every input: the rule and plan files (`rules/figures.json`,
`rules/itr-8517.json`, `rules/rates-statcan.json`, `plan/plan-data.json`), the CIA workbook, the robot's reading of
the old system's screens, and the day received (R85); an error in any of these is agreed to the cent. Beyond it,
the arithmetic has only the worked examples: regression examples the project's own tool computed from this page, with
no person checking their figures, sharing this page's readings.

## Readings (the project's)

- **R1.** Before commencement, no mortality: the s. 86 death benefit equals the value itself. Valid only while the
  plan's pre-retirement death benefit is exactly the s. 86 minimum.
- **R2.** A deferred member keeps the plan's section 5 reduction (0.25% a month, 62 or 85 points) with points from
  age only after termination. This is a plan provision the author chose from the project's options (plan 9.3); with it, SOP 3530.06 fires for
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
- **R10.** The date the request states is the last day of active membership (chosen by the author from the
  project's proposals, 2026-11-26), checked against
  the plan's employment record; one that the record does not confirm goes to review. One day can move credited
  service by a complete month.
- **R11.** A deferred pension cannot start on the last day of active membership: the commencement candidates are
  the firsts of months strictly after the termination date. This differs from "on or after" only when the last day
  is the first of a month. The project's reading, kept as drafted by the author's choice of 2026-11-26.

The readings below were added with section 11. The author chose to keep R12 to R15 as drafted on 2026-11-26, settled
R16 by the choice of 2026-11-25, and chose R17 and R18 among the project's options on 2026-11-26.

- **R12.** SOP 3520.10 has the value use the most valuable optional form "within the member's control". With a
  spouse, the guaranteed form needs the spouse's waiver, so it is not within the member's control and SOP 3530.09
  may call for an assumption on its likelihood instead. The desk takes the larger of the two forms. For this plan
  it makes no difference so far: the joint and survivor form is paid unreduced (plan 6.1), and it was the larger in
  every valuation an agent review of version 1.2 probed (an observation, not a tracked measurement).
- **R13.** SOP 3530.06, last sentence: a member already entitled to an unreduced pension at the valuation date is
  valued with the valuation date as the retirement date, with any retroactive payments. The desk does not do this:
  it values from the first start date after the termination date and gives the reviewer a reason to confirm the
  value. Before 2026-12-02 reachable only between the 55th birthday and the transfer cutoff, for a member with 85
  points at 55; since the value is computed past the cutoff (R14 as chosen), also for any member past the cutoff who
  is 62 or has 85 points at the termination date.
- **R14.** As the author chose it on 2026-12-02 from the project's proposed options ("s. 66: compute value, run
  test"): past the transfer cutoff the value is computed (R88) and the s. 66 test run on it (section 9). The
  setting `PAST_CUTOFF_REFUND_TEST`; with it off, the reading before: no value, and the reviewer checks s. 66.
- **R15.** A member past the cutoff who has not chosen a start date is "entitled to payment of a retirement pension
  but did not exercise the choices provided for under the plan" (r. 6 s. 58(5)), so 58(5) applies rather than
  58(8), and the statement shows no value. The options run up to and including `NRD`, as for the deferred pension
  (section 3): a last day in the month before `NRD` leaves `NRD` as the one option, the unreduced pension, and the
  desk drafts the statement. Its not-built items (58(5)(b) and (g)) are settled by the author's choice of 2026-12-02
  from the project's proposed options: the old system's register (section 11.1).
- **R16.** Settled, not pending: the author chose to keep the separate calculator's readings as drafted on 2026-11-25
  (`verify/README.md`, reading 1, as drafted). A 29 February birthday falls on 28 February in a common year, and a
  month whose start day does not exist in the end month is complete on that month's last day. The desk follows it
  in both paths (`statutes.anniversary`, `statutes.months_between`); before version 1.3 it read 1 March.
- **R17.** Chosen by the author from the project's proposed options on 2026-11-26, now plan 9.3: "A pension starts on the first day of a month that is
  after the day the committee receives the member's request." The dates a statement offers are therefore firsts of
  months strictly after both the termination date and the day received, from the 55th birthday, up to and including
  `NRD`; `E` is the earliest; no arrears. A request received on or after `NRD` leaves no option: a postponed pension
  (plan 7.1), review. The retirement path keeps referring a requested start that is not after the request. The author
  chose this option, as worded on the decision put to the author: "start on the first of a month after the request is
  received, written into plan 9.3". The project's drafting, kept as drafted by the author's choice of 2026-11-27:
  the value is unchanged (sections 5 and 6, at the termination date, on R11's candidates); the statements
  print the later of `U` and `E` as the earliest unreduced start offered; a request received on or after `NRD` is
  referred.
- **R18.** Chosen by the author from the project's proposed options on 2026-11-26, now plan 2.4: the author chose
  this option, as worded on the decision put to the author: "only salary paid while a member, averaged over the
  membership time in the three years". The rest of this reading is the project's drafting of that choice, kept as
  drafted by the author's choice of 2026-11-27: each FAE year enters the average with weight `m_y / Σm` instead of 1/3, `m_y` the complete months of year
  `y` on or after the date of joining (salary taken as paid evenly); the average YMPE takes the same weights; `Σm = 0`
  gives no amount and a review with that reason. With full membership in all three years nothing changes. Retirement and
  termination alike, exact and rounded half up once. The generator is unchanged: it still writes a salary for every
  year, and the record's full-year salary for a year of partial membership is weighted by its months. The labelled cases
  it moves (a joining date after 1 January of the first FAE year): terminations term_tune 0005, 0007, 0009, 0015, 0016,
  0027, 0030; term_heldout 0014, 0017, 0026, 0029, 0038, 0041, 0042, 0043, 0047, 0054; term_heldout2 0001, 0005, 0007,
  0011, 0032, 0039, 0043, 0057, 0059; clean retirements term_heldout 0048 and 0057 and term_heldout2 0002; and the
  section 11 example VB100480. Not moved: the four termination worked examples and the retirement worked examples
  (their members joined before the FAE years).

The readings below are the project's drafting of what the author's choices of 2026-12-02 left open: the project's
reading; R88 and R89 adopted on 2026-12-03. R87 and R89 only add a route to the reviewer or fix what a statement
prints. R88 does more: its basis decides the s. 66 answer past the cutoff, and a "not entitled" on it lets such a
case go out, so a wrong basis could send a case that should be held back. Both calculators share R88's basis, so
their agreement cannot test it.

- **R87. The register counts on every termination** (`RECORDS_ON_EVERY_TERMINATION = True`). The author's choice names the
  records r. 6 s. 58(5)(b) and (g) need, which only the statement past the cutoff prints. A seizure, a partition or a
  transfer in bears on a transfer value as much, so a member with a transfer right also needs the register read in
  full and empty to go straight through, and any record sends the case to the reviewer. False: only a case past the
  cutoff needs it.
- **R88. The value tested past the cutoff** is the s. 61 value on the basis every value here has (Act s. 61; r. 6
  s. 67.4; SOP 3520 to 3540, plan 9.7): sections 5 and 6 at the termination date, on R11's candidates, both ends of
  the band, with SOP 3530.06, whose first sentence names "deferred pensions for a plan member who may also be
  entitled to an immediate pension"; R13's reason where the member is already unreduced at that date. The texts read
  set no other basis for the s. 66 "value of the benefits accrued"; another one (say, the value at the first start
  offered) would be another reading. The separate calculator computes it the same way, on its own (`verify/`, T16).
- **R89. The 58(2) line past the cutoff** prints the threshold and the answer, never the value (R15: the 58(5)
  statement shows none). "Entitled" adds the windows of s. 66 and that the committee gives the amount, set with the
  published spreads (58(2): "the amount of the refund or the method used to determine it"); such a case goes to the
  reviewer (section 9).

The reading below is the project's reading, adopted 2026-12-03, after a filmed retirement: a member with a surname
typo and an early benefit on the register was drafted "approve" (R37) and mailed, because only a termination read the
register.

- **R90. The register on every case** (`REGISTER_ON_EVERY_CASE = True`; `calc.REGISTER_KINDS`). Any record on the old
  system's register, on any case that could go out with no person or be drafted "approve" (a retirement, a
  termination, a year-end recompute, an answer to a statement), stops the case: it goes to the reviewer
  (`calc.register_reasons`, one line per record), and the draft is R-D4, refer to the specialist, no letter. A register
  not read in full stops it too, with a line no draft row knows: a person decides. Basis: r. 6 s. 58(5)(b) and (g) for
  a termination, as R87, and on, R90 holds there whatever R87 and `CONFIRM_NO_BENEFIT_RECORD` say (the gate's
  `no_benefit_record` reads the register in full on every termination); for a retirement the fail-safe needs no reading of the record's effect (a partition or a
  seizure reduces the pension, an early benefit is set off: a specialist computes that), only that the desk does not
  compute what it cannot read. Three layers, each tested with a mutant that restricts it to terminations again
  (`tests/test_register_every_case.py`): the route; the drafts, which read the register as the robot read it, so no
  "approve" row fires on a record even from reasons that do not name it; and the desk's own check
  (`desk.straight_through_holds`) at the entry, at a mailing with no reviewer's decision (the case is not mailed: it
  goes to the reviewer judged again on the register as read then, its entry kept), and in the straight-through
  reconciliation. The second read before mailing (section 11.1) applies to every mailing of every kind, a reviewer's
  letter included, as it did to a termination's. R52's
  order stands: a wrong sender (confirm) or a member under 55 (decline) still outranks the referral; the member's
  reply is a case of its own, assessed again with the register. False: only a termination reads the register, as from
  2026-12-02 to 2026-12-03.

The reading below is the project's reading, adopted 2026-12-03, after a filmed take: a signature "Oullet" (the record:
Ouellet) was read "Ouillet", and the reviewer's line quoted the model's spelling, not the member's.

- **R91. The identity read is written in the request** (`IDENTITY_READ_WRITTEN = True`; `calc.name_written`,
  `calc.number_written`). Plan 8.3 compares what the member wrote with the record. On a request with free text (an
  email, of any kind), the surname and the member number the model read must be written in the member's own lines
  (`calc.member_words`: the subject and the body less its ">" quoted lines), outside any email address, as the dates
  already must be. The surname is compared through `calc.name_key` (accents and case set aside, hyphens and
  apostrophes as spaces) as a run of whole words: "OUÉLLET" writes Ouellet, "Royal" does not write Roy. The number is
  compared with case and spaces set aside, as a whole token: "VB 100270" writes VB100270, "VB-100270" and "VB1002701"
  do not. Not written: the line "the surname read (X) is not written in the request as such" (or "the member number
  read (X) ..."), the case goes to the reviewer, and no draft row knows the line, so a person decides; a typo the
  model read as written keeps its own row (R37). The form is unaffected: its fields are typed by the member. R91
  finds the surname read wherever the member's lines write it, not whose it is: alone, a misspelt signature "corrected"
  to the record's spelling still passed when that spelling stood elsewhere (a forwarded letter, a spouse of the same
  name, a word like "côté"); R91b closes that. An answer to a statement passes R91 when the statement is pasted below
  it without ">" marks (it renders the record's name and number): answers rely on `EVERY_ELECTION_TO_REVIEW`, which
  sends every answer to the reviewer. A year-end recompute carries no member text (`text=None`): it inherits its
  retirement case's fields, checked by R91 only if that case was assessed on version 2.10 or later. Tested in
  `tests/test_identity_written.py`, with the setting off as its mutant. False: the model's reading of the two is
  trusted, as before 2026-12-03.
- **R91b. A name near the record's surname** (`NEAR_SURNAME_STOPS = True`; `calc.near_surnames`; the project's
  reading, adopted 2026-12-03 after the review of R91). In the member's own lines (">" lines and email addresses cut
  out), any word or compound whose `name_key` is within 2 letters of the record's surname (`calc.osa`, the typo
  row's measure), 1 letter for a surname of 5 letters or fewer (`NEAR_SURNAME_SHORT_LETTERS = 5`), at least four
  letters long, and not equal to it, sends the case to a person with the line "a name close to the surname on record
  is written in the request ('X'): a person confirms (plan 8.3)", whatever the model read. It reads no model output,
  so a correcting model cannot pass it. The drafts read the line as the surname typo row (R37: approve, the
  reviewer's act; every other row and R-D4 still apply). The threshold was chosen on the generator's splits, so the
  figures below are in-sample
  ([identity-check-labels](measurements/identity-check-labels.md); the probes are the review's four shapes and two
  typos of two letters, of Ouellet and of Morin):

  | Variant | Clean requests held | Typo requests caught | Probes caught |
  |---|---|---|---|
  | within 2 letters for every surname | 26 of 291 | 25 of 28 | 6 of 6 |
  | within 1 letter for a surname of 5 letters or fewer, else 2 (chosen) | 2 of 291 | 25 of 28 | 5 of 6 |
  | within 1 letter for every surname | 0 of 291 | 25 of 28 | 4 of 6 |

  The first held ordinary words near short surnames ("Date" for Côté in 17 requests, "born" or "marié" for Morin in
  6); the chosen threshold holds 2 ("juillet" for Ouellet, "Boucher" for Bouchard), and other ordinary words hold a
  clean request the same way, near short surnames and longer ones ("Note" or "code" for Côté, "Troy" for Roy,
  "Quelles" or "ou elle" for Ouellet, "voie" or "la voie" for Lavoie, "le blanc" for Leblanc, "gagne" for Gagnon,
  "fort" for Fortin; pinned as known over-holds). The generator's typos are all one letter,
  so the typo column cannot tell the variants apart. Besides each word and each compound (whole and by its parts),
  two neighbouring pieces of a line, split by up to three characters that are not letters or figures, are read
  joined by a space ("Ouel let", "Ouel.let", "Gagné Roi"), and a figure inside a word is dropped ("Ouel1et" reads
  "ouelet"; read as a look-alike letter it would equal the record and pass). A compound or a joined pair one part of
  which is the record's spelling is skipped ("Ouellet's", "d'Ouellet", "M. Ouellet"). Not caught, when the record's
  spelling also stands elsewhere in the member's lines: a typo of 2 letters in a surname of 5 letters or fewer
  ("Mroni" for Morin, pinned as a known limit in `tests/test_identity_written.py`), a typo of 3 letters or more, a
  misspelling of 3 letters or fewer once its figures are dropped ("Rio" for Roy), and a name broken into three pieces
  or more, by more than three characters, or across lines ("Ou el let", pinned), a figure added to the record's
  spelling ("Ouell1et", pinned: the figure dropped leaves the record's spelling), and a misspelling glued by a hyphen to
  the record's spelling ("Ouelet-Ouellet", pinned: the compound holds the surname, so it is skipped). False: R91
  alone.

The reading below is the project's reading, adopted 2026-12-04, when the desk took on the member-status update in the
old system (version 3.0): before it, the desk entered one benefit file per case and changed nothing else.

- **R92. What each case sets as the member's status in the old system** (`STATUS_UPDATE = True`;
  `services/desk/member_status.py`). The old system (FICTIONAL) keeps, per member, a status and its history (screen 05, shown on
  screen 01). Each change rests on the case's benefit file and carries the file's date as its effective date:

  | The case (its benefit file) | Status | Effective | Monthly pension | Form | The plan says |
  |---|---|---|---|---|---|
  | retirement (R) | RETRAITE | the pension's start date | the pension in pay | JS60 or G060 | 4, 5, 6, 8.2 |
  | termination (T) | TERMINE | the termination date | the deferred pension, not in pay | none | 9.1, 9.2, 9.4 |
  | answer: keep (D) | DIFFERE | the day the answer was received | the deferred pension | none | 9.2, section 12.7 |
  | answer: transfer (X) | TRANSFERE | the day the answer was received | none | none | 9.6, 9.13 |
  | answer: refund (B) | REMBOURSE | the day the answer was received | none | none | 9.10 |
  | year-end recompute that changes the pension (M) | RETRAITE, unchanged | the pension's start date | the revised pension | JS60 or G060 | 2.4 (R30) |
  | recompute that confirms the pension (no file, R32); a reviewer's letter; a referral; a case not approved | no change | | | | |

  A termination is TERMINE, not DIFFERE: plan 9.1 ends active membership on the termination date, and the statement
  offers the member a choice (section 12) that is not yet made; the deferred pension (9.2) is carried as the amount
  the member is entitled to, with no form, since section 6 applies only when the pension starts (9.4). After a
  transfer or a refund the status carries no pension: the value replaces it (9.13, "the deferred pension ends").
  Every member starts ACTIF, effective the day the member joined, as the old system loads its seed. This is the
  stand-in's simplification: the old system's status lags the employment record (the end of employment the employer
  reported, screen F9, is not a plan status) until a clerk, now the desk, updates it. The desk never routes or decides
  on the status: the robot's record of the member does not carry it, and only the statement's leg reads it
  (`tests/test_status.py`, `TheDeskNeverDecidesOnTheStatus` and `TheRobot.test_the_lookup_never_carries_the_status`).
  An old system's database that already holds benefit files when the status table is created gains, per member,
  ACTIF and then the status each file implies, in the order entered (R and M: RETRAITE; T: TERMINE; D: DIFFERE; X:
  TRANSFERE; B: REMBOURSE). The old system's own rule (FICTIONAL, its screen 05) accepts only a change that follows
  from the current status, on a file of the matching type: ACTIF to RETRAITE (R) or TERMINE (T); TERMINE or DIFFERE
  to RETRAITE (R), TRANSFERE (X), REMBOURSE (B), and TERMINE to DIFFERE (D); RETRAITE to RETRAITE on a revised
  pension (M) only. A retirement on a member already RETRAITE is refused (ERR 073). A case failed after its entry
  (the change refused, or the old system busy) is re-driven from the statement's leg, never from the entry: no second
  benefit file and no second change. `POST /reconcile/status` lists every case with a benefit file entered whose
  status is not where its decision leaves it (sent without it; set on a case not sent and not cancelled; entered and
  not set, failed or stalled). A status set and not cancelled fails it in every state but sent, a person holding the
  case included; only a case a person holds before any status was written passes, listed. A run is trusted only if
  it passes.
  The desk writes the change on the statement's leg, after the mailing's own checks (the register read again, R90's
  check at mailing, a recompute counted again) and before anything is mailed: on a case's first pass, a case those
  checks send back to the reviewer has its file entered and its status untouched. A re-drive's pass (a failure
  between the status and the mail) or a recount can send back a case whose status an earlier pass wrote (or may
  have written: a pass went past the checks): it carries a reason naming the status written, and any decision but
  approval cancels the change first, through the old system's screen 06 (FICTIONAL), back to the status it
  replaced, by the file it rests on, recorded in the history (ANNULATION O) and never deleted; the decision takes
  effect only once the robot reads back no change standing on the file, and a cancellation that fails leaves the
  case failed (`cancelling`) and re-drivable. Approval keeps the change: the robot finds it on the file and writes
  nothing. When the re-judged figures differ from the change written, the robot refuses the case (a change on the
  same file with other values is not its to overwrite), the case fails, the status reconciliation lists it, and a
  person cancels the change on screen 06. The robot reads the status first and writes nothing when
  a change resting on the same file is already there (a re-drive, a busy answer after the write); the mailing
  requires the status read back from the old system equal, field by field, to the desk's row of this table, and a
  case whose read-back differs fails and is never mailed. The desk does not read the status at assessment: a request
  the old system will refuse (a retirement on a member it shows RETRAITE) fails at this step, its file entered, and
  a person takes it. The separate calculator (`verify/status.py`) writes the expected status from this text, apart
  from the desk's table, and the measurement compares it with the status read from the old system's screens.
  False: no status is written, as before version 3.0.

The reading below is the project's reading, adopted 2026-12-04 (version 3.1), after case 0011 of `status_heldout`: a last
day written "02/10/2026" (2 October) was read 2026-02-10. The date check held the case for a person, but the reviewer's
page still offered Approve, which would have mailed a statement computed on 10 February.

- **R93. A read not written in the request is settled before approval** (`READ_SETTLED_BEFORE_APPROVAL = True`;
  `calc.unwritten_reads`, `desk.reads_standing`). While a read the model made is not written in the member's own lines
  (the line "the <field> read (X) is not written in the request as such": the retirement date, the last day of
  employment, the date of birth, and under R91 the surname and the member number), the reviewer cannot approve: the
  Approve button is not shown, an approval is refused whether by that button or by accepting an "approve" draft, and an
  approval that reached the old system's entry, the release or the mailing with such a read standing is sent back to
  the reviewer before the robot writes: n8n calls the desk's check before the entry (`enter-check`,
  `desk.entry_refusal`) and the release before the status, and a refusal there stops the pass with the robot not
  called; the error path then queues the case (`sent_back_by`), where the read can be settled. The record of the entry
  (`entered`) refuses it too, as a backstop after the robot's write.
  The check reads the case's facts (the fields and the text the model read), not its reason lines. On the case's page,
  each such read shows the field, the value read and the member's own lines, with two acts: correct it (the reviewer
  types the value the member wrote, a date as YYYY-MM-DD) or confirm it as read. Each act is kept on the case
  (`read_acts`: the field, the act, the model's read, the value, who, when) and as an event. The case is then judged
  again on the fields as settled: the corrected value is written into the case's fields, so a later year-end recompute
  reads it too; the rule check and the calculation run again, with the separate calculator where it runs; the draft is
  made again, so the old one cannot be accepted. A read a person settled is not grounded again while the field still
  holds the settled value, including when the case is judged again at mailing. The lines the desk added outside the
  rule check (a reply linked, a send-back at mailing, a status written, a recount) and an entry already made
  (`entered_as`) are kept. A correction on a case already entered in the old system adds a line naming the file and
  what it carries ("the old system's file <number> was entered while the <field> read <read>: it carries date ...,
  monthly ...; corrected, the case gives ...: a person corrects the file in the old system (R93)"), when what the
  robot's entry carries (its type, date, form and monthly amount) differs between the case's calculation before the
  correction and after; a correction the entry does not carry (a surname) adds none (`desk.entered_on_misread`). The case stays with the reviewer,
  and approval is offered on the reads as settled. A member
  number can be confirmed, or corrected only to the number of the record the robot read: the record on the case was
  looked up under the number the model read, so another number is another member, whose record was never read (answer
  by hand or refer). The harness scores the model's read, not the person's (`harness/run.py`, `got_fields`). Tested in
  `tests/test_read_settled.py`, each layer with its mutant. False: approval is offered whatever the reads, as before
  version 3.1.

The setting below is the plan's choice, not a reading of a rule (version 3.1, 2026-12-04): whether the plan keeps a
final sign-off on every case.

- **`SIGN_OFF_EVERY_CASE`** (`.env`, default `0`; `readings.SIGN_OFF_EVERY_CASE`, read strictly: `1` on, `0` or empty
  off, anything else stops the desk at start). On, nothing is entered in the old system or mailed without a person's
  approval. Every case the desk assesses (routed clean, confirm or review) goes to the reviewer with the line "the plan
  keeps a final sign-off: a person approves before anything is entered in the old system or mailed
  (SIGN_OFF_EVERY_CASE)" besides its own reasons (`desk.signed_off`, applied after the rule check, so a termination's
  plan 9.12 gate record is the rules' own). The drafts read the line as a row of its own, "approve" (`sign_off`): alone,
  the computed statement is drafted "approve"; with any other fault, that fault's row decides (R52). The reviewer's
  approval runs the same path as a case that goes straight through: the entry, the status and its read-back (R92),
  the mail. `desk.straight_through_holds` is false for every case, and the desk decides before the robot writes: the
  check n8n calls just before the robot's entry (`enter-check`, `desk.entry_refusal`) sends a case with no decision
  back to the reviewer with the line above, the robot not called, so a case assessed clean before the switch was
  turned on and driven again waits for a person; the release (before the robot's status) and the mailing (before the
  mail) send back a case with no decision (one entered before the switch was turned on goes back at its release);
  the records of an entry, a status and a mailing refuse it again (for the entry, after the robot's write: a
  backstop), and
  `POST /reconcile/straight-through` fails while any case was entered or mailed with no person's decision. That
  includes a case sent before the switch was turned on, so the switch is set before a desk starts. A recompute that
  waits for its final figure, or is recorded as unchanged with nothing mailed (R32 with
  `CONFIRM_UNCHANGED_BY_MAIL` off), enters and mails nothing and keeps its route; the straight-through
  reconciliation still lists such a recorded confirmation as routed with no reviewer, so with both settings so it
  fails (a known limit, pinned in `tests/test_sign_off.py`). Off: the routes are unchanged; the check before the
  entry applies with it off too (the no-reviewer gate, R93). Tested in
  `tests/test_sign_off.py`.

## Rounding (chosen by the author from the project's proposals on 2026-11-26; the exact arithmetic kept as drafted, the author's choice of 2026-11-27)

Money is rounded half up to the cent once, then pieces are derived from the rounded amount, so that every figure
on a statement adds up: the value is rounded first; the s. 143 first payment is the rounded value times the degree
of solvency, rounded; the balance is the rounded value minus the first payment; the cash excess over the s. 8517
limit is the rounded value minus the rounded limit. Rates and factors are not rounded except where the SOP says so
(3540.14). The pension and its early amounts are computed exactly (the figures are decimals; the arithmetic is
rational), so a true half cent rounds up; binary floating point can put it a hair below. This replaced the draft examples' rounding of each piece from unrounded values, which left one example's
two pieces a cent more than its value; four figures in `docs/termination-examples.md` changed by one cent.
