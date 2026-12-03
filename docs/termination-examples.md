# Termination: worked examples

The project's examples; the author chose among the project's proposed options on 2026-11-26: R2, deferred members
keep the section 5 reduction (plan 9.3); R3, the transfer cutoff is the normal retirement date minus 10 years; R10,
the stated termination date is the last day of active membership, and a stated date the plan's record does not
confirm goes to review; for R1 and R4 to R9 and the four worked examples, the option to keep them as drafted. No
person checked their figures. Four figures were then corrected by one cent each when the rounding
rule below was fixed (2026-11-26): see `docs/termination.md`, Rounding. Section 11 and its four examples (at the end)
were kept as drafted by the author's choice of 2026-11-26; the author's choices of the same day on plan 9.3 (R17, a pension starts after
the day the request is received) and plan 2.4 (R18, only salary paid while a member counts) then moved the figures
of one of them, VB100480, and the start dates of none of the others (the weights by months of membership, and the
average YMPE on the same weights, are the project's drafting of R18, kept as drafted by the author's choice of 2026-11-27:
`docs/termination.md`, Status). The four transfer examples below do not move:
their members have three full years of membership, and their values, the dates searched and the best date are
computed at the termination date (R11), which no received day enters.

FICTIONAL plan and members. Not actuarial advice. Computed by `tools/termination_examples.py` from `docs/termination.md`, separately from the spike's desk code (branch `spike/termination`, never merged); the same session wrote both from the same page, so agreement between them shows the code follows the page, not that the page is right. The author then chose to keep the page's readings R1 to R10 as drafted (above). Figures are shown rounded; each product is computed from the unrounded figures.

Command: `python3 tools/termination_examples.py --members <generated members> --cpm <CIA workbook> --case VB100003:2026-11-01 --case VB100018:2026-10-15 --case VB100020:2026-09-30 --case VB100129:2026-08-21 --out docs/termination-examples.md`

## VB100003 (Luc Gagné, FICTIONAL), termination date 2026-11-01

Record: sex M, born 1975-02-04, joined 2000-09-01, spouse born 1970-05-28.

| Step | Value | Rule |
|---|---|---|
| Credited service S | 314 complete months = 26.1667 years | plan 2.2, 9.1 |
| FAE years and earnings | 2023: 148,240.76, 2024: 150,409.55, 2025: 154,319.73 | plan 2.4 |
| FAE | 150,990.01 | plan 2.4 |
| Average YMPE | 68,800.00 | plan 2.5 |
| Accrual a year | 1.3% × 68,800.00 + 2.0% × 82,190.01 = 2,538.20 | plan 4.1 |
| Section 4 pension | 66,416.24 a year | plan 4.1 |
| s. 8504 cap (termination year) | 102,893.09; binds: no | plan 4.2; R9 |
| Deferred pension P | 66,416.24 a year (5,534.69 a month) from 2040-03-01 | Act s. 69; plan 9.2 |
| Transfer right | termination date on or before 2030-03-01: yes | Act s. 99; R3 |
| Commencement dates searched | 2030-03-01 to 2040-03-01 (121 first-of-month dates) | plan 9.3 |
| Earliest unreduced date U | 2033-12-01 | plan 5.2, 9.3 |
| Rates month | 2026-10: i7 3.7%, iL 4.15% reported; annualized 3.7342%, 4.1931% | SOP 3540.02, .05 |
| Rates at (0, 0) | first 10 years 3.7000%, after 4.4000% | SOP 3540.09, .14 |
| V(NRD) at (0, 0): inputs | start 2040-03-01; T to start = 0.0000 + 160 = 160.0000 months; reduction 0 months; 5,534.69 a month; value of 1 a month in the JS60 form 108.834314; 5,534.69 × 108.834314 = 602,363.83 | spec 5.2 to 5.6 |
| V(first date) at (0, 0): inputs | start 2030-03-01; T to start = 0.0000 + 40 = 40.0000 months; reduction 45 months; 4,912.03 a month; value of 1 a month in the JS60 form 194.394924; 4,912.03 × 194.394924 = 954,874.56 | spec 5.2 to 5.6 |
| V(U) at (0, 0): inputs | start 2033-12-01; T to start = 0.0000 + 85 = 85.0000 months; reduction 0 months; 5,534.69 a month; value of 1 a month in the JS60 form 158.316265; 5,534.69 × 158.316265 = 876,230.93 | spec 5.2 to 5.6 |
| V(NRD) at (0, 0) | 602,363.83 (JS60) | spec 5.6 |
| V at the first date 2030-03-01 at (0, 0) | 954,874.56 (reduction 45 months) | spec 5.6 |
| Highest-value date at (0, 0) | 2030-03-01: 954,874.56 (JS60; reduction 45 months, 4,912.03 a month) | SOP 3530.06 |
| V(U) at (0, 0) | 876,230.93 (JS60) | SOP 3530.06 |
| 3530.06 applies at (0, 0) | yes: some early date is worth more than V(NRD) | SOP 3530.06 |
| Commuted value at (0, 0) | 0.5 × 954,874.56 + 0.5 × 876,230.93 = **915,552.74** | spec 5.7 |
| Rates at (1.5%, 1.5%) | first 10 years 5.2000%, after 5.9000% | SOP 3540.09, .14 |
| V(NRD) at (1.5%, 1.5%): inputs | start 2040-03-01; T to start = 0.0000 + 160 = 160.0000 months; reduction 0 months; 5,534.69 a month; value of 1 a month in the JS60 form 77.648573; 5,534.69 × 77.648573 = 429,760.52 | spec 5.2 to 5.6 |
| V(first date) at (1.5%, 1.5%): inputs | start 2030-03-01; T to start = 0.0000 + 40 = 40.0000 months; reduction 45 months; 4,912.03 a month; value of 1 a month in the JS60 form 154.577200; 4,912.03 × 154.577200 = 759,288.53 | spec 5.2 to 5.6 |
| V(U) at (1.5%, 1.5%): inputs | start 2033-12-01; T to start = 0.0000 + 85 = 85.0000 months; reduction 0 months; 5,534.69 a month; value of 1 a month in the JS60 form 120.835254; 5,534.69 × 120.835254 = 668,785.27 | spec 5.2 to 5.6 |
| V(NRD) at (1.5%, 1.5%) | 429,760.52 (JS60) | spec 5.6 |
| V at the first date 2030-03-01 at (1.5%, 1.5%) | 759,288.53 (reduction 45 months) | spec 5.6 |
| Highest-value date at (1.5%, 1.5%) | 2030-03-01: 759,288.53 (JS60; reduction 45 months, 4,912.03 a month) | SOP 3530.06 |
| V(U) at (1.5%, 1.5%) | 668,785.27 (JS60) | SOP 3530.06 |
| 3530.06 applies at (1.5%, 1.5%) | yes: some early date is worth more than V(NRD) | SOP 3530.06 |
| Commuted value at (1.5%, 1.5%) | 0.5 × 759,288.53 + 0.5 × 668,785.27 = **714,036.90** | spec 5.7 |
| Mixed corners (0, 1.5%), (1.5%, 0) | 814,690.48, 801,406.20; inside the range: yes | spec 6 |
| **Value range** | **714,036.90 to 915,552.74** | spec 6 |
| Degree of solvency (FICTIONAL) | 94%: first payment 671,194.69 to 860,619.58; balance 42,842.21 to 54,933.16 | Act s. 143; plan 9.8 (period of Act s. 146) |
| s. 8517 age and factor B | age 51.7397 at the valuation date; B = 9.7479 (interpolated) | ITR s. 8517(1); R6 |
| s. 8517 limit A × B | 66,416.24 × 9.7479 = 647,421.87 | ITR s. 8517; R5 |
| Paid in cash above the limit | 66,615.03 at the low end, 268,130.87 at the high end | R7 |
| s. 66 refund test | 20% × MPE 74,600.00 = 14,920.00; right to a refund: no | Act s. 66; R8 |

## VB100018 (Stéphane Lévesque, FICTIONAL), termination date 2026-10-15

Record: sex M, born 1971-12-06, joined 1993-07-01, spouse born 1968-04-01.

| Step | Value | Rule |
|---|---|---|
| Credited service S | 399 complete months = 33.2500 years | plan 2.2, 9.1 |
| FAE years and earnings | 2023: 117,349.74, 2024: 118,357.25, 2025: 125,527.68 | plan 2.4 |
| FAE | 120,411.56 | plan 2.4 |
| Average YMPE | 68,800.00 | plan 2.5 |
| Accrual a year | 1.3% × 68,800.00 + 2.0% × 51,611.56 = 1,926.63 | plan 4.1 |
| Section 4 pension | 64,060.49 a year | plan 4.1 |
| s. 8504 cap (termination year) | 130,746.31; binds: no | plan 4.2; R9 |
| Deferred pension P | 64,060.49 a year (5,338.37 a month) from 2037-01-01 | Act s. 69; plan 9.2 |
| Transfer right | termination date on or before 2027-01-01: yes | Act s. 99; R3 |
| Commencement dates searched | 2027-01-01 to 2037-01-01 (121 first-of-month dates) | plan 9.3 |
| Earliest unreduced date U | 2027-01-01 | plan 5.2, 9.3 |
| Rates month | 2026-09: i7 3.77%, iL 4.3% reported; annualized 3.8055%, 4.3462% | SOP 3540.02, .05 |
| Rates at (0, 0) | first 10 years 3.8000%, after 4.6000% | SOP 3540.09, .14 |
| V(NRD) at (0, 0): inputs | start 2037-01-01; T to start = 0.5484 + 122 = 122.5484 months; reduction 0 months; 5,338.37 a month; value of 1 a month in the JS60 form 120.972718; 5,338.37 × 120.972718 = 645,797.58 | spec 5.2 to 5.6 |
| V(first date) at (0, 0): inputs | start 2027-01-01; T to start = 0.5484 + 2 = 2.5484 months; reduction 0 months; 5,338.37 a month; value of 1 a month in the JS60 form 216.647437; 5,338.37 × 216.647437 = 1,156,544.99 | spec 5.2 to 5.6 |
| V(U) at (0, 0): inputs | start 2027-01-01; T to start = 0.5484 + 2 = 2.5484 months; reduction 0 months; 5,338.37 a month; value of 1 a month in the JS60 form 216.647437; 5,338.37 × 216.647437 = 1,156,544.99 | spec 5.2 to 5.6 |
| V(NRD) at (0, 0) | 645,797.58 (JS60) | spec 5.6 |
| V at the first date 2027-01-01 at (0, 0) | 1,156,544.99 (reduction 0 months) | spec 5.6 |
| Highest-value date at (0, 0) | 2027-01-01: 1,156,544.99 (JS60; reduction 0 months, 5,338.37 a month) | SOP 3530.06 |
| V(U) at (0, 0) | 1,156,544.99 (JS60) | SOP 3530.06 |
| 3530.06 applies at (0, 0) | yes: some early date is worth more than V(NRD) | SOP 3530.06 |
| Commuted value at (0, 0) | 0.5 × 1,156,544.99 + 0.5 × 1,156,544.99 = **1,156,544.99** | spec 5.7 |
| Rates at (1.5%, 1.5%) | first 10 years 5.3000%, after 6.1000% | SOP 3540.09, .14 |
| V(NRD) at (1.5%, 1.5%): inputs | start 2037-01-01; T to start = 0.5484 + 122 = 122.5484 months; reduction 0 months; 5,338.37 a month; value of 1 a month in the JS60 form 90.386126; 5,338.37 × 90.386126 = 482,514.93 | spec 5.2 to 5.6 |
| V(first date) at (1.5%, 1.5%): inputs | start 2027-01-01; T to start = 0.5484 + 2 = 2.5484 months; reduction 0 months; 5,338.37 a month; value of 1 a month in the JS60 form 180.340111; 5,338.37 × 180.340111 = 962,722.92 | spec 5.2 to 5.6 |
| V(U) at (1.5%, 1.5%): inputs | start 2027-01-01; T to start = 0.5484 + 2 = 2.5484 months; reduction 0 months; 5,338.37 a month; value of 1 a month in the JS60 form 180.340111; 5,338.37 × 180.340111 = 962,722.92 | spec 5.2 to 5.6 |
| V(NRD) at (1.5%, 1.5%) | 482,514.93 (JS60) | spec 5.6 |
| V at the first date 2027-01-01 at (1.5%, 1.5%) | 962,722.92 (reduction 0 months) | spec 5.6 |
| Highest-value date at (1.5%, 1.5%) | 2027-01-01: 962,722.92 (JS60; reduction 0 months, 5,338.37 a month) | SOP 3530.06 |
| V(U) at (1.5%, 1.5%) | 962,722.92 (JS60) | SOP 3530.06 |
| 3530.06 applies at (1.5%, 1.5%) | yes: some early date is worth more than V(NRD) | SOP 3530.06 |
| Commuted value at (1.5%, 1.5%) | 0.5 × 962,722.92 + 0.5 × 962,722.92 = **962,722.92** | spec 5.7 |
| Mixed corners (0, 1.5%), (1.5%, 0) | 1,070,293.96, 1,037,445.89; inside the range: yes | spec 6 |
| **Value range** | **962,722.92 to 1,156,544.99** | spec 6 |
| Degree of solvency (FICTIONAL) | 94%: first payment 904,959.54 to 1,087,152.29; balance 57,763.38 to 69,392.70 | Act s. 143; plan 9.8 (period of Act s. 146) |
| s. 8517 age and factor B | age 54.8575 at the valuation date; B = 10.3715 (interpolated) | ITR s. 8517(1); R6 |
| s. 8517 limit A × B | 64,060.49 × 10.3715 = 664,403.76 | ITR s. 8517; R5 |
| Paid in cash above the limit | 298,319.16 at the low end, 492,141.23 at the high end | R7 |
| s. 66 refund test | 20% × MPE 74,600.00 = 14,920.00; right to a refund: no | Act s. 66; R8 |

## VB100020 (Isabelle Pelletier, FICTIONAL), termination date 2026-09-30

Record: sex F, born 1975-05-02, joined 2004-04-01, no spouse on record.

| Step | Value | Rule |
|---|---|---|
| Credited service S | 269 complete months = 22.4167 years | plan 2.2, 9.1 |
| FAE years and earnings | 2023: 56,051.07, 2024: 57,932.69, 2025: 57,370.69 | plan 2.4 |
| FAE | 57,118.15 | plan 2.4 |
| Average YMPE | 68,800.00 | plan 2.5 |
| Accrual a year | 1.3% × 57,118.15 + 2.0% × 0.00 = 742.54 | plan 4.1 |
| Section 4 pension | 16,645.18 a year | plan 4.1 |
| s. 8504 cap (termination year) | 88,147.26; binds: no | plan 4.2; R9 |
| Deferred pension P | 16,645.18 a year (1,387.10 a month) from 2040-06-01 | Act s. 69; plan 9.2 |
| Transfer right | termination date on or before 2030-06-01: yes | Act s. 99; R3 |
| Commencement dates searched | 2030-06-01 to 2040-06-01 (121 first-of-month dates) | plan 9.3 |
| Earliest unreduced date U | 2037-05-01 | plan 5.2, 9.3 |
| Rates month | 2026-08: i7 3.4%, iL 4.09% reported; annualized 3.4289%, 4.1318% | SOP 3540.02, .05 |
| Rates at (0, 0) | first 10 years 3.4000%, after 4.5000% | SOP 3540.09, .14 |
| V(NRD) at (0, 0): inputs | start 2040-06-01; T to start = 0.0333 + 164 = 164.0333 months; reduction 0 months; 1,387.10 a month; value of 1 a month in the G060 form 108.798965; 1,387.10 × 108.798965 = 150,914.87 | spec 5.2 to 5.6 |
| V(first date) at (0, 0): inputs | start 2030-06-01; T to start = 0.0333 + 44 = 44.0333 months; reduction 83 months; 1,099.28 a month; value of 1 a month in the G060 form 194.581660; 1,099.28 × 194.581660 = 213,898.85 | spec 5.2 to 5.6 |
| V(U) at (0, 0): inputs | start 2037-05-01; T to start = 0.0333 + 127 = 127.0333 months; reduction 0 months; 1,387.10 a month; value of 1 a month in the G060 form 131.623655; 1,387.10 × 131.623655 = 182,574.96 | spec 5.2 to 5.6 |
| V(NRD) at (0, 0) | 150,914.87 (G060) | spec 5.6 |
| V at the first date 2030-06-01 at (0, 0) | 213,898.85 (reduction 83 months) | spec 5.6 |
| Highest-value date at (0, 0) | 2030-06-01: 213,898.85 (G060; reduction 83 months, 1,099.28 a month) | SOP 3530.06 |
| V(U) at (0, 0) | 182,574.96 (G060) | SOP 3530.06 |
| 3530.06 applies at (0, 0) | yes: some early date is worth more than V(NRD) | SOP 3530.06 |
| Commuted value at (0, 0) | 0.5 × 213,898.85 + 0.5 × 182,574.96 = **198,236.91** | spec 5.7 |
| Rates at (1.5%, 1.5%) | first 10 years 4.9000%, after 6.0000% | SOP 3540.09, .14 |
| V(NRD) at (1.5%, 1.5%): inputs | start 2040-06-01; T to start = 0.0333 + 164 = 164.0333 months; reduction 0 months; 1,387.10 a month; value of 1 a month in the G060 form 77.105100; 1,387.10 × 77.105100 = 106,952.36 | spec 5.2 to 5.6 |
| V(first date) at (1.5%, 1.5%): inputs | start 2030-06-01; T to start = 0.0333 + 44 = 44.0333 months; reduction 83 months; 1,099.28 a month; value of 1 a month in the G060 form 153.857098; 1,099.28 × 153.857098 = 169,131.34 | spec 5.2 to 5.6 |
| V(U) at (1.5%, 1.5%): inputs | start 2037-05-01; T to start = 0.0333 + 127 = 127.0333 months; reduction 0 months; 1,387.10 a month; value of 1 a month in the G060 form 96.472773; 1,387.10 × 96.472773 = 133,817.23 | spec 5.2 to 5.6 |
| V(NRD) at (1.5%, 1.5%) | 106,952.36 (G060) | spec 5.6 |
| V at the first date 2030-06-01 at (1.5%, 1.5%) | 169,131.34 (reduction 83 months) | spec 5.6 |
| Highest-value date at (1.5%, 1.5%) | 2030-06-01: 169,131.34 (G060; reduction 83 months, 1,099.28 a month) | SOP 3530.06 |
| V(U) at (1.5%, 1.5%) | 133,817.23 (G060) | SOP 3530.06 |
| 3530.06 applies at (1.5%, 1.5%) | yes: some early date is worth more than V(NRD) | SOP 3530.06 |
| Commuted value at (1.5%, 1.5%) | 0.5 × 169,131.34 + 0.5 × 133,817.23 = **151,474.28** | spec 5.7 |
| Mixed corners (0, 1.5%), (1.5%, 0) | 173,296.59, 173,069.25; inside the range: yes | spec 6 |
| **Value range** | **151,474.28 to 198,236.91** | spec 6 |
| Degree of solvency (FICTIONAL) | 94%: first payment 142,385.82 to 186,342.70; balance 9,088.46 to 11,894.21 | Act s. 143; plan 9.8 (period of Act s. 146) |
| s. 8517 age and factor B | age 51.4137 at the valuation date; B = 9.6827 (interpolated) | ITR s. 8517(1); R6 |
| s. 8517 limit A × B | 16,645.18 × 9.6827 = 161,170.95 | ITR s. 8517; R5 |
| Paid in cash above the limit | 0.00 at the low end, 37,065.96 at the high end | R7 |
| s. 66 refund test | 20% × MPE 74,600.00 = 14,920.00; right to a refund: no | Act s. 66; R8 |

## VB100129 (Denis Pelletier, FICTIONAL), termination date 2026-08-21

Record: sex M, born 1976-12-01, joined 2005-04-01, no spouse on record.

| Step | Value | Rule |
|---|---|---|
| Credited service S | 256 complete months = 21.3333 years | plan 2.2, 9.1 |
| FAE years and earnings | 2023: 82,463.29, 2024: 83,475.54, 2025: 86,282.35 | plan 2.4 |
| FAE | 84,073.73 | plan 2.4 |
| Average YMPE | 68,800.00 | plan 2.5 |
| Accrual a year | 1.3% × 68,800.00 + 2.0% × 15,273.73 = 1,199.87 | plan 4.1 |
| Section 4 pension | 25,597.32 a year | plan 4.1 |
| s. 8504 cap (termination year) | 83,887.36; binds: no | plan 4.2; R9 |
| Deferred pension P | 25,597.32 a year (2,133.11 a month) from 2042-01-01 | Act s. 69; plan 9.2 |
| Transfer right | termination date on or before 2032-01-01: yes | Act s. 99; R3 |
| Commencement dates searched | 2031-12-01 to 2042-01-01 (122 first-of-month dates) | plan 9.3 |
| Earliest unreduced date U | 2038-12-01 | plan 5.2, 9.3 |
| Rates month | 2026-07: i7 3.33%, iL 3.99% reported; annualized 3.3577%, 4.0298% | SOP 3540.02, .05 |
| Rates at (0, 0) | first 10 years 3.4000%, after 4.4000% | SOP 3540.09, .14 |
| V(NRD) at (0, 0): inputs | start 2042-01-01; T to start = 0.3548 + 184 = 184.3548 months; reduction 0 months; 2,133.11 a month; value of 1 a month in the G060 form 97.439040; 2,133.11 × 97.439040 = 207,848.22 | spec 5.2 to 5.6 |
| V(first date) at (0, 0): inputs | start 2031-12-01; T to start = 0.3548 + 63 = 63.3548 months; reduction 84 months; 1,685.16 a month; value of 1 a month in the G060 form 176.725261; 1,685.16 × 176.725261 = 297,809.83 | spec 5.2 to 5.6 |
| V(U) at (0, 0): inputs | start 2038-12-01; T to start = 0.3548 + 147 = 147.3548 months; reduction 0 months; 2,133.11 a month; value of 1 a month in the G060 form 118.206706; 2,133.11 × 118.206706 = 252,147.94 | spec 5.2 to 5.6 |
| V(NRD) at (0, 0) | 207,848.22 (G060) | spec 5.6 |
| V at the first date 2031-12-01 at (0, 0) | 297,809.83 (reduction 84 months) | spec 5.6 |
| Highest-value date at (0, 0) | 2031-12-01: 297,809.83 (G060; reduction 84 months, 1,685.16 a month) | SOP 3530.06 |
| V(U) at (0, 0) | 252,147.94 (G060) | SOP 3530.06 |
| 3530.06 applies at (0, 0) | yes: some early date is worth more than V(NRD) | SOP 3530.06 |
| Commuted value at (0, 0) | 0.5 × 297,809.83 + 0.5 × 252,147.94 = **274,978.89** | spec 5.7 |
| Rates at (1.5%, 1.5%) | first 10 years 4.9000%, after 5.9000% | SOP 3540.09, .14 |
| V(NRD) at (1.5%, 1.5%): inputs | start 2042-01-01; T to start = 0.3548 + 184 = 184.3548 months; reduction 0 months; 2,133.11 a month; value of 1 a month in the G060 form 67.894709; 2,133.11 × 67.894709 = 144,826.90 | spec 5.2 to 5.6 |
| V(first date) at (1.5%, 1.5%): inputs | start 2031-12-01; T to start = 0.3548 + 63 = 63.3548 months; reduction 84 months; 1,685.16 a month; value of 1 a month in the G060 form 137.481134; 1,685.16 × 137.481134 = 231,677.31 | spec 5.2 to 5.6 |
| V(U) at (1.5%, 1.5%): inputs | start 2038-12-01; T to start = 0.3548 + 147 = 147.3548 months; reduction 0 months; 2,133.11 a month; value of 1 a month in the G060 form 85.154926; 2,133.11 × 85.154926 = 181,644.85 | spec 5.2 to 5.6 |
| V(NRD) at (1.5%, 1.5%) | 144,826.90 (G060) | spec 5.6 |
| V at the first date 2031-12-01 at (1.5%, 1.5%) | 231,677.31 (reduction 84 months) | spec 5.6 |
| Highest-value date at (1.5%, 1.5%) | 2031-12-01: 231,677.31 (G060; reduction 84 months, 1,685.16 a month) | SOP 3530.06 |
| V(U) at (1.5%, 1.5%) | 181,644.85 (G060) | SOP 3530.06 |
| 3530.06 applies at (1.5%, 1.5%) | yes: some early date is worth more than V(NRD) | SOP 3530.06 |
| Commuted value at (1.5%, 1.5%) | 0.5 × 231,677.31 + 0.5 × 181,644.85 = **206,661.08** | spec 5.7 |
| Mixed corners (0, 1.5%), (1.5%, 0) | 237,329.51, 239,260.38; inside the range: yes | spec 6 |
| **Value range** | **206,661.08 to 274,978.89** | spec 6 |
| Degree of solvency (FICTIONAL) | 94%: first payment 194,261.42 to 258,480.16; balance 12,399.66 to 16,498.73 | Act s. 143; plan 9.8 (period of Act s. 146) |
| s. 8517 age and factor B | age 49.7205 at the valuation date; B = 9.2882 (interpolated) | ITR s. 8517(1); R6 |
| s. 8517 limit A × B | 25,597.32 × 9.2882 = 237,753.55 | ITR s. 8517; R5 |
| Paid in cash above the limit | 0.00 at the low end, 37,225.34 at the high end | R7 |
| s. 66 refund test | 20% × MPE 74,600.00 = 14,920.00; right to a refund: no | Act s. 66; R8 |

## Section 11: past the transfer cutoff

FICTIONAL plan and members. Not actuarial advice. Every figure below is the separate calculator's (`verify/termination.py`, `expected_termination`, on the generated member's record and the request shown), laid out by `tools/termination_examples.py` as the r. 6 s. 58(5) statement of `docs/termination.md` section 11 must show it. The author chose to keep section 11, Readings R11 to R15 and the four drafted examples as drafted on 2026-11-26 and chose plan 9.3 (R17: a pension starts after the day the request is received) and plan 2.4 (R18: only salary paid while a member counts) from the project's options the same day; the figures below were then computed again under those choices. The monthly amount is the calculator's exact annual amount divided by 12, rounded half up once.

Command: `python3 tools/termination_examples.py --members <generated members> --cpm <CIA workbook> --immediate VB100480:2026-08-13:2026-11-26 --immediate VB100139:2026-11-02:2026-11-25 --immediate VB100477:2026-11-16:2026-11-20 --immediate VB100074:2026-11-13:2026-11-20 --out docs/termination-examples.md --section11`

**Superseded in two rows (2026-12-02).** The author's choices of 2026-12-02 changed two rows these examples show
as read before them: the 58(2) refund row (the value is now computed and the Act s. 66 test run past the cutoff;
the statement prints the threshold and the answer: `docs/termination.md` section 11, R14 as chosen, R89) and the
58(5)(b) and (g) rows (now read from the old system's register, section 11.1). The other figures are unchanged. The
examples were not regenerated: `tools/termination_examples.py` still lays out the rows as before.

### VB100480 (Patrick Lavoie, FICTIONAL), last day 2026-08-13, request received 2026-11-26

Record: sex M, born 1969-02-09, joined 2024-12-01, spouse born 1972-01-19.

| Step | Value | Rule |
|---|---|---|
| Credited service S | 20 complete months | plan 2.2, 9.1 |
| FAE (2023, 2024, 2025) / average YMPE | 123,549.71 / 71,084.62 (months of membership 0/1/12: each year weighs its months, R18) | plan 2.4, 2.5; R18 |
| Deferred pension P | 3,289.00 a year (s. 8504 limit 6,553.70, binds: no) | plan 4.1, 4.2, 9.2 |
| Normal retirement date NRD; transfer cutoff | 2034-03-01; 2024-03-01 | plan 2.1; Act s. 99, R3 |
| Transfer right | no: the last day is after the cutoff | Act s. 99 |
| Start options | 88: every first of a month after both 2026-08-13 and 2026-11-26, from 2026-12-01 to 2034-03-01 | plan 5.1, 9.3; R11, R15, R17 |
| 58(5)(a): earliest start E | 2026-12-01 | r. 6 s. 58(5)(a); plan 9.3 |
| 58(5)(b): the pension at E | 2,877.88 a year (239.82 a month), reduction 50 months × 0.25% = 12.50% (age 693 months, points 713 months at E) | plan 5.2, 5.3, 9.3 |
| Earliest unreduced date U; earliest unreduced start offered | 2031-02-01; 2031-02-01 | plan 5.2, 9.3 |
| 58(5)(c): start 2026-12-01 | reduction 50 months: 2,877.88 a year | plan 5.3 |
| 58(5)(c): start 2027-01-01 | reduction 49 months: 2,886.10 a year | plan 5.3 |
| 58(5)(c): start 2031-02-01 | reduction 0 months: 3,289.00 a year | plan 5.3 |
| 58(5)(c): start 2034-03-01 | reduction 0 months: 3,289.00 a year | plan 5.3 |
| 58(5)(c): form | joint and survivor, 60% to the spouse, unreduced (6.1); the spouse may waive the survivor pension (Act s. 88.1; R12) | plan 6 |
| 58(5)(d), (f) | none: no member contributions | plan 3.1 |
| 58(5)(g); other 58(5)(b) adjustments | not held by the old system: the reviewer confirms none applies | section 11 |
| 58(2), the refund | not computed past the cutoff (R14): the committee tells the member | Act s. 66; R14 |
| s. 113 statement due | 2027-01-25 (received + 60 days) | Act s. 113 |

### VB100139 (Annie Morin, FICTIONAL), last day 2026-11-02, request received 2026-11-25

Record: sex F, born 1971-10-17, joined 2004-07-01, spouse born 1973-08-13.

| Step | Value | Rule |
|---|---|---|
| Credited service S | 268 complete months | plan 2.2, 9.1 |
| FAE (2023, 2024, 2025) / average YMPE | 94,974.98 / 68,800.00 | plan 2.4, 2.5 |
| Deferred pension P | 31,666.42 a year (s. 8504 limit 87,819.58, binds: no) | plan 4.1, 4.2, 9.2 |
| Normal retirement date NRD; transfer cutoff | 2036-11-01; 2026-11-01 | plan 2.1; Act s. 99, R3 |
| Transfer right | no: the last day is after the cutoff | Act s. 99 |
| Start options | 120: every first of a month after both 2026-11-02 and 2026-11-25, from 2026-12-01 to 2036-11-01 | plan 5.1, 9.3; R11, R15, R17 |
| 58(5)(a): earliest start E | 2026-12-01 | r. 6 s. 58(5)(a); plan 9.3 |
| 58(5)(b): the pension at E | 25,174.81 a year (2,097.90 a month), reduction 82 months × 0.25% = 20.50% (age 661 months, points 929 months at E) | plan 5.2, 5.3, 9.3 |
| Earliest unreduced date U; earliest unreduced start offered | 2033-10-01; 2033-10-01 | plan 5.2, 9.3 |
| 58(5)(c): start 2026-12-01 | reduction 82 months: 25,174.81 a year | plan 5.3 |
| 58(5)(c): start 2027-01-01 | reduction 81 months: 25,253.97 a year | plan 5.3 |
| 58(5)(c): start 2033-10-01 | reduction 0 months: 31,666.42 a year | plan 5.3 |
| 58(5)(c): start 2036-11-01 | reduction 0 months: 31,666.42 a year | plan 5.3 |
| 58(5)(c): form | joint and survivor, 60% to the spouse, unreduced (6.1); the spouse may waive the survivor pension (Act s. 88.1; R12) | plan 6 |
| 58(5)(d), (f) | none: no member contributions | plan 3.1 |
| 58(5)(g); other 58(5)(b) adjustments | not held by the old system: the reviewer confirms none applies | section 11 |
| 58(2), the refund | not computed past the cutoff (R14): the committee tells the member | Act s. 66; R14 |
| s. 113 statement due | 2027-01-24 (received + 60 days) | Act s. 113 |

### VB100477 (Patrick Morin, FICTIONAL), last day 2026-11-16, request received 2026-11-20

Record: sex M, born 1964-10-13, joined 1999-07-01, no spouse on record.

| Step | Value | Rule |
|---|---|---|
| Credited service S | 328 complete months | plan 2.2, 9.1 |
| FAE (2023, 2024, 2025) / average YMPE | 94,076.76 / 68,800.00 | plan 2.4, 2.5 |
| Deferred pension P | 38,264.90 a year (s. 8504 limit 107,480.68, binds: no) | plan 4.1, 4.2, 9.2 |
| Normal retirement date NRD; transfer cutoff | 2029-11-01; 2019-11-01 | plan 2.1; Act s. 99, R3 |
| Transfer right | no: the last day is after the cutoff | Act s. 99 |
| Start options | 36: every first of a month after both 2026-11-16 and 2026-11-20, from 2026-12-01 to 2029-11-01 | plan 5.1, 9.3; R11, R15, R17 |
| 58(5)(a): earliest start E | 2026-12-01 | r. 6 s. 58(5)(a); plan 9.3 |
| 58(5)(b): the pension at E | 38,264.90 a year (3,188.74 a month), reduction 0 months × 0.25% = 0.00% (age 745 months, points 1073 months at E) | plan 5.2, 5.3, 9.3 |
| Earliest unreduced date U; earliest unreduced start offered | 2026-12-01; 2026-12-01 | plan 5.2, 9.3 |
| 58(5)(c): start 2026-12-01 | reduction 0 months: 38,264.90 a year | plan 5.3 |
| 58(5)(c): start 2027-01-01 | reduction 0 months: 38,264.90 a year | plan 5.3 |
| 58(5)(c): start 2029-11-01 | reduction 0 months: 38,264.90 a year | plan 5.3 |
| 58(5)(c): form | life pension guaranteed for 60 months (6.2) | plan 6 |
| 58(5)(d), (f) | none: no member contributions | plan 3.1 |
| 58(5)(g); other 58(5)(b) adjustments | not held by the old system: the reviewer confirms none applies | section 11 |
| 58(2), the refund | not computed past the cutoff (R14): the committee tells the member | Act s. 66; R14 |
| s. 113 statement due | 2027-01-19 (received + 60 days) | Act s. 113 |

### VB100074 (Robert Wilson, FICTIONAL), last day 2026-11-13, request received 2026-11-20

Record: sex M, born 1961-11-16, joined 2006-06-01, spouse born 1962-02-23.

| Step | Value | Rule |
|---|---|---|
| Credited service S | 245 complete months | plan 2.2, 9.1 |
| FAE (2023, 2024, 2025) / average YMPE | 89,224.30 / 68,800.00 | plan 2.4, 2.5 |
| Deferred pension P | 26,600.59 a year (s. 8504 limit 80,282.82, binds: no) | plan 4.1, 4.2, 9.2 |
| Normal retirement date NRD; transfer cutoff | 2026-12-01; 2016-12-01 | plan 2.1; Act s. 99, R3 |
| Transfer right | no: the last day is after the cutoff | Act s. 99 |
| Start options | 1: every first of a month after both 2026-11-13 and 2026-11-20, from 2026-12-01 to 2026-12-01 | plan 5.1, 9.3; R11, R15, R17 |
| 58(5)(a): earliest start E | 2026-12-01 | r. 6 s. 58(5)(a); plan 9.3 |
| 58(5)(b): the pension at E | 26,600.59 a year (2,216.72 a month), reduction 0 months × 0.25% = 0.00% (age 780 months, points 1025 months at E) | plan 5.2, 5.3, 9.3 |
| Earliest unreduced date U; earliest unreduced start offered | 2026-12-01; 2026-12-01 | plan 5.2, 9.3 |
| 58(5)(c): start 2026-12-01 | reduction 0 months: 26,600.59 a year | plan 5.3 |
| 58(5)(c): form | joint and survivor, 60% to the spouse, unreduced (6.1); the spouse may waive the survivor pension (Act s. 88.1; R12) | plan 6 |
| 58(5)(d), (f) | none: no member contributions | plan 3.1 |
| 58(5)(g); other 58(5)(b) adjustments | not held by the old system: the reviewer confirms none applies | section 11 |
| 58(2), the refund | not computed past the cutoff (R14): the committee tells the member | Act s. 66; R14 |
| s. 113 statement due | 2027-01-19 (received + 60 days) | Act s. 113 |

