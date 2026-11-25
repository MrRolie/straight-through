# Worked examples

**Status: approved by the author on 2026-11-25.** The author's choices: question 1, complete months; question 2, build the s. 72
and s. 8503 checks now (`docs/legal-checks.md`); question 4, section 8.3 as drafted; questions 5 and 6, accepted
as drafted. The tables below show B and C under the count-up reading the author did not choose; the amounts that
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
   A and D are unreduced and the same either way. The tables below show the count-up reading. Until this is ruled
   on, the two implementations disagree on every reduced case whose end date falls mid-month. Which reading?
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

