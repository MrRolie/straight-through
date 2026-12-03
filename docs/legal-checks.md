# Legal checks on a retirement pension: s. 8503 and s. 72

The author's choice of 2026-11-25 from the project's proposed options: both checks are built now. This page is the specification. The desk
(`services/desk`) and the separate calculator (`verify/`) each implement it on their own; neither reads the
other's code. A case that fails either check goes to the reviewer with the rule cited. The separate calculator's
readings 12 to 27 for these checks (`verify/README.md`) are the project's, kept as drafted by the author's choice of 2026-11-27; its reading
23, survival to the normal retirement date (below), stays the project's bounding reading.

## 1. Income Tax Regulations, s. 8503(3)(c)(ii): early retirement

Source: C.R.C., c. 945, s. 8503(3)(c), Justice Laws Website (reproduced under SI/97-5; unofficial).

The annualized lifetime pension may not exceed `X × (1 − 0.0025 × Y)`, where:
- `X` is the pension with no reduction for age or service (plan section 4, after the s. 8504 cap);
- `Y` is the number of months from the day the pension starts to the earliest of the day the member
  (A) reaches age 60, (B) has 30 years of early retirement eligibility service, (C) has age plus service equal to
  80 (age in years including any fraction), each counted as if the member stayed employed;
- early retirement eligibility service is the plan's credited service, from the date of joining.
- Reading taken: `Y` counts complete months, as the author chose for plan section 5.3 from the project's options
  (2026-11-25).

Expected: never binding for this plan, whose own reduction runs to the earlier of age 62 and 85 points, both later than the dates this rule names. The check
exists so that a change to the plan that breaks the rule is caught.

## 2. Supplemental Pension Plans Act, s. 72: value of the early pension

Source: CQLR c R-15.1, s. 72 (cited, not reproduced): the value of the early retirement pension must be equal to or
greater than the value of the normal pension, discounted to the date the early pension starts.

Test: at the start date, value(early pension as calculated) ≥ value(unreduced section-4 pension starting at the
normal retirement date). Both are valued in the member's own form (plan section 6: 60% joint and survivor with a
spouse, else life with 60 months guaranteed), paid monthly in advance, not indexed.

Basis (regulation r. 6, s. 67.4: CIA Standards of Practice subsections 3530 and 3540, and the mortality table the
Actuarial Standards Board promulgated on 9 June 2015, sex-specific):
- **Mortality.** CPM2014 (composite) with improvement scale CPM-B, generational from the table's base year 2014,
  the member's own sex. The record holds no spouse sex: blended 50% male, 50% female for the spouse (SOP 3530.01).
  Source file: the CIA's "Canadian Pensioners' Mortality 2014, Tables 1: CPM 2014 Rates" workbook, fetched at run
  time and cached outside version control, never committed (the CIA states no reuse terms beyond "All rights
  reserved"; see `docs/data-licences.md`).
- **Interest.** SOP 3540.05 to .09 and .14: i7, iL from Statistics Canada series v122542 and v122544
  (`rules/rates-statcan.json`), annualized from the reported semi-annual yields; first 10 years `i7 + s1`, after
  `iL + 0.5 × (iL − i7) + s2`, floored at 0, rounded to the nearest 0.10%.
- **Spreads.** s1 and s2 come from FTSE Canada bond indexes, which are not public. Each is floored at 0 and capped at
  1.5% (SOP 3540.07, .08). The check runs at the four corners (s1, s2) ∈ {0, 1.5%}² and passes only if it passes at
  all four. A pass at all four holds whatever the spreads are (the argument is under Premises); a fail at any
  corner sends the case to review.
- **Month of rates.** SOP 3540.02 uses the month before the valuation date. For a start date whose preceding month
  is not yet published, the latest published month is used, and the statement says which month.

Expected: passes with a wide margin for this plan, whose reduction (3% a year) is smaller than an actuarial one.

## Premises and readings recorded after review (2026-11-25)

- **Which table.** Regulation r. 6 s. 67.4 names "the mortality table promulgated by the Actuarial Standards Board of
  the Institute on 9 June 2015, whose date of coming into force is 1 October 2015"; the CIA's April 2026 standard
  names no table. This project takes that table to be CPM2014 projected with improvement scale CPM-B. Basis: secondary
  sources describing CPM2014 with CPM-B as the commuted-value table from 1 October 2015, with Québec, Ontario and New
  Brunswick needing a regulation amendment to adopt it (s. 67.4 was amended in 2015). The ASB's own promulgation
  notice has not been read.
- **SOP 3530.06 is not applied.** It sets how to value a deferred pension that carries a right to retire early (50%
  at the highest-value age). Section 72 compares, at the start date, an early pension the member has elected with the
  normal pension; no retirement age is being assumed. The project's reading, which the author chose to keep on
  2026-11-26. It applies to the
  termination work, where deferred pensions are valued.
- **The four corners suffice (an argument, not a run).** Let D be the early pension's value minus the normal
  pension's, both at the start date. Every term of D before the normal retirement date is at least 0 and every term
  from it on is at most 0, and a later payment is at least as sensitive to the discount rate as an earlier one. So
  wherever D = 0, raising either rate cannot lower D: D cannot turn negative as a rate rises from a pass. A pass at
  zero spreads therefore implies a pass everywhere in the spread box, and the four corners include it.
- **The margin a report prints.** The smallest dollar margin in a report is the smallest over the four corners.
  Higher rates shrink both values, so it is usually found at another corner than zero spreads; it is a dollar
  figure, not a distance to failing.
- **Survival to the normal retirement date (the project's reading, bounding).** The normal pension is valued with
  the member and the spouse surviving to the normal retirement date with certainty: before that date the only
  discount is interest. This value is at least as large as under any reading that values a pre-retirement death
  benefit (SOP 3520.05), so a pass under it holds under all of them. It stays the project's bounding reading, not a
  choice of how such a benefit is valued; the author chose to keep it as drafted on 2026-11-27.
