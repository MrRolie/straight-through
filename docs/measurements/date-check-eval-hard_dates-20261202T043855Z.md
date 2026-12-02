# Date check before and after version 2.3: eval-hard_dates-20261202T043855Z

The run's recorded readings (split `hard_dates`, 60 email cases), judged again by `harness/date_check.py` with no model call: by the date check as it was before version 2.3 and by `calc.written` as it is now (calc.py sha256 d7946328792e). Each case is routed again from its recorded reasons; "now" also applies the rule that a retirement request naming more than one possible start date, offering an alternative to it or naming another month, goes to a person (`calc.other_start_dates`, `calc.start_alternatives`, `calc.bare_months`). A rescore of a recorded run, not a new measurement.

| Measure | Before 2.3 | Now |
|---|---|---|
| Dates read by the model, flagged as not written | 96 of 118 | 8 of 118 |
| &nbsp; of which read right (the label's value) | 92 | 1 |
| Dates read wrong but accepted as written | 8 | 5 |
| Clean requests (by the label) routed clean | 1 of 40 | 37 of 40 |
| Requests needing review (by the label) routed clean | 0 | 0 |

Dates whose flag differs between the two checks: 94. Cases routed now otherwise than the run recorded: none. Cases naming more than one possible start date: 0003, 0020, 0022, 0014. Offering an alternative to it: none. Naming another month: none. Needing review by the label but routed clean now: none.

## Dates read wrong but accepted, or read right but flagged

- 0001 (hard_mid_month) requested_retirement_date: read 2027-10-11, label 2027-10-11; before flags, now accepts
- 0001 (hard_mid_month) date_of_birth: read 1966-11-11, label 1966-11-11; before flags, now accepts
- 0007 (slash_unglossed) requested_retirement_date: read 2027-01-12, label 2027-12-01; before accepts, now accepts
- 0007 (slash_unglossed) date_of_birth: read 1966-03-04, label 1966-03-04; before flags, now accepts
- 0003 (slash_glossed) requested_retirement_date: read 2027-01-10, label 2027-10-01; before accepts, now flags
- 0003 (slash_glossed) date_of_birth: read 1971-04-16, label 1971-04-16; before flags, now accepts
- 0004 (hard_clean) date_of_birth: read 1964-09-18, label 1964-09-18; before flags, now accepts
- 0006 (relative_date) date_of_birth: read 1964-10-24, label 1964-10-24; before flags, now accepts
- 0002 (slash_unglossed) requested_retirement_date: read 2027-01-06, label 2027-06-01; before accepts, now accepts
- 0002 (slash_unglossed) date_of_birth: read 1972-02-13, label 1972-02-13; before flags, now accepts
- 0005 (relative_date) date_of_birth: read 1962-04-09, label 1962-04-09; before flags, now accepts
- 0008 (hard_clean) date_of_birth: read 1967-01-19, label 1967-01-19; before flags, now accepts
- 0021 (hard_wrong_dob) requested_retirement_date: read 2027-02-01, label 2027-02-01; before flags, now accepts
- 0021 (hard_wrong_dob) date_of_birth: read 1971-12-14, label 1971-12-14; before flags, now accepts
- 0018 (hard_mid_month) requested_retirement_date: read 2027-05-04, label 2027-05-04; before flags, now accepts
- 0018 (hard_mid_month) date_of_birth: read 1970-10-04, label 1970-10-04; before flags, now accepts
- 0020 (slash_unglossed) requested_retirement_date: read 2027-08-01, label 2027-08-01; before flags, now flags
- 0020 (slash_unglossed) date_of_birth: read 1967-09-25, label 1967-09-25; before flags, now accepts
- 0015 (hard_clean) requested_retirement_date: read 2027-06-01, label 2027-06-01; before flags, now accepts
- 0015 (hard_clean) date_of_birth: read 1962-07-16, label 1962-07-16; before flags, now accepts
- 0019 (slash_unglossed) requested_retirement_date: read 2027-01-02, label 2027-02-01; before accepts, now accepts
- 0019 (slash_unglossed) date_of_birth: read 1962-04-20, label 1962-04-20; before flags, now accepts
- 0016 (hard_clean) requested_retirement_date: read 2027-01-01, label 2027-01-01; before flags, now accepts
- 0016 (hard_clean) date_of_birth: read 1964-11-26, label 1964-11-26; before flags, now accepts
- 0017 (hard_month_only) requested_retirement_date: read 2027-12-01, label 2027-12-01; before flags, now accepts
- 0023 (slash_glossed) requested_retirement_date: read 2027-06-01, label 2027-06-01; before flags, now accepts
- 0023 (slash_glossed) date_of_birth: read 1971-07-24, label 1971-07-24; before flags, now accepts
- 0025 (hard_clean) requested_retirement_date: read 2027-05-01, label 2027-05-01; before flags, now accepts
- 0025 (hard_clean) date_of_birth: read 1964-09-12, label 1964-09-12; before flags, now accepts
- 0022 (slash_glossed) requested_retirement_date: read 2027-01-10, label 2027-10-01; before accepts, now flags
- 0027 (hard_clean) requested_retirement_date: read 2027-02-01, label 2027-02-01; before flags, now accepts
- 0024 (slash_unglossed) requested_retirement_date: read 2027-01-05, label 2027-05-01; before accepts, now accepts
- 0024 (slash_unglossed) date_of_birth: read 1967-12-08, label 1967-12-08; before flags, now accepts
- 0034 (slash_glossed) requested_retirement_date: read 2027-04-01, label 2027-04-01; before flags, now accepts
- 0034 (slash_glossed) date_of_birth: read 1970-11-21, label 1970-11-21; before flags, now accepts
- 0026 (hard_clean) date_of_birth: read 1971-08-24, label 1971-08-24; before flags, now accepts
- 0028 (hard_wrong_dob) requested_retirement_date: read 2027-09-01, label 2027-09-01; before flags, now accepts
- 0028 (hard_wrong_dob) date_of_birth: read 1971-04-19, label 1971-04-19; before flags, now accepts
- 0013 (hard_clean) requested_retirement_date: read 2027-02-01, label 2027-02-01; before flags, now accepts
- 0013 (hard_clean) date_of_birth: read 1968-10-10, label 1968-10-10; before flags, now accepts
- 0009 (hard_mid_month) requested_retirement_date: read 2027-08-27, label 2027-08-27; before flags, now accepts
- 0009 (hard_mid_month) date_of_birth: read 1966-06-25, label 1966-06-25; before flags, now accepts
- 0012 (hard_clean) requested_retirement_date: read 2027-01-01, label 2027-01-01; before flags, now accepts
- 0012 (hard_clean) date_of_birth: read 1971-02-12, label 1971-02-12; before flags, now accepts
- 0014 (slash_glossed) requested_retirement_date: read 2027-01-11, label 2027-11-01; before accepts, now flags
- 0010 (hard_clean) requested_retirement_date: read 2027-06-01, label 2027-06-01; before flags, now accepts
- 0010 (hard_clean) date_of_birth: read 1963-04-21, label 1963-04-21; before flags, now accepts
- 0011 (hard_month_only) requested_retirement_date: read 2027-08-01, label 2027-08-01; before flags, now accepts
- 0011 (hard_month_only) date_of_birth: read 1962-07-18, label 1962-07-18; before flags, now accepts
- 0035 (hard_wrong_dob) requested_retirement_date: read 2027-08-01, label 2027-08-01; before flags, now accepts
- 0035 (hard_wrong_dob) date_of_birth: read 1964-09-17, label 1964-09-17; before flags, now accepts
- 0036 (hard_clean) requested_retirement_date: read 2027-03-01, label 2027-03-01; before flags, now accepts
- 0036 (hard_clean) date_of_birth: read 1962-04-11, label 1962-04-11; before flags, now accepts
- 0032 (hard_clean) requested_retirement_date: read 2027-01-01, label 2027-01-01; before flags, now accepts
- 0032 (hard_clean) date_of_birth: read 1964-04-02, label 1964-04-02; before flags, now accepts
- 0030 (hard_clean) requested_retirement_date: read 2027-10-01, label 2027-10-01; before flags, now accepts
- 0030 (hard_clean) date_of_birth: read 1971-02-18, label 1971-02-18; before flags, now accepts
- 0031 (hard_month_only) requested_retirement_date: read 2027-08-01, label 2027-08-01; before flags, now accepts
- 0031 (hard_month_only) date_of_birth: read 1969-11-04, label 1969-11-04; before flags, now accepts
- 0029 (hard_wrong_dob) date_of_birth: read 1968-07-05, label 1968-07-05; before flags, now accepts
- 0033 (hard_clean) requested_retirement_date: read 2027-03-01, label 2027-03-01; before flags, now accepts
- 0033 (hard_clean) date_of_birth: read 1967-09-16, label 1967-09-16; before flags, now accepts
- 0037 (relative_date) date_of_birth: read 1967-10-12, label 1967-10-12; before flags, now accepts
- 0038 (hard_mid_month) requested_retirement_date: read 2027-08-24, label 2027-08-24; before flags, now accepts
- 0038 (hard_mid_month) date_of_birth: read 1964-06-27, label 1964-06-27; before flags, now accepts
- 0041 (hard_clean) date_of_birth: read 1969-08-07, label 1969-08-07; before flags, now accepts
- 0042 (hard_clean) requested_retirement_date: read 2027-11-01, label 2027-11-01; before flags, now accepts
- 0042 (hard_clean) date_of_birth: read 1963-10-25, label 1963-10-25; before flags, now accepts
- 0043 (hard_clean) requested_retirement_date: read 2027-11-01, label 2027-11-01; before flags, now accepts
- 0043 (hard_clean) date_of_birth: read 1963-03-17, label 1963-03-17; before flags, now accepts
- 0044 (hard_clean) date_of_birth: read 1966-02-11, label 1966-02-11; before flags, now accepts
- 0039 (hard_clean) requested_retirement_date: read 2027-04-01, label 2027-04-01; before flags, now accepts
- 0039 (hard_clean) date_of_birth: read 1962-04-15, label 1962-04-15; before flags, now accepts
- 0046 (slash_glossed) requested_retirement_date: read 2027-10-01, label 2027-10-01; before flags, now accepts
- 0046 (slash_glossed) date_of_birth: read 1972-01-22, label 1972-01-22; before flags, now accepts
- 0040 (hard_wrong_dob) date_of_birth: read 1970-09-09, label 1970-09-09; before flags, now accepts
- 0059 (hard_clean) requested_retirement_date: read 2027-02-01, label 2027-02-01; before flags, now accepts
- 0059 (hard_clean) date_of_birth: read 1963-07-21, label 1963-07-21; before flags, now accepts
- 0060 (hard_clean) requested_retirement_date: read 2027-09-01, label 2027-09-01; before flags, now accepts
- 0060 (hard_clean) date_of_birth: read 1969-11-18, label 1969-11-18; before flags, now accepts
- 0055 (hard_month_only) requested_retirement_date: read 2027-01-01, label 2027-01-01; before flags, now accepts
- 0055 (hard_month_only) date_of_birth: read 1970-12-11, label 1970-12-11; before flags, now accepts
- 0053 (hard_clean) requested_retirement_date: read 2027-05-01, label 2027-05-01; before flags, now accepts
- 0054 (hard_clean) requested_retirement_date: read 2027-04-01, label 2027-04-01; before flags, now accepts
- 0054 (hard_clean) date_of_birth: read 1962-05-21, label 1962-05-21; before flags, now accepts
- 0056 (relative_date) date_of_birth: read 1962-11-27, label 1962-11-27; before flags, now accepts
- 0058 (hard_clean) requested_retirement_date: read 2027-02-01, label 2027-02-01; before flags, now accepts
- 0058 (hard_clean) date_of_birth: read 1965-06-23, label 1965-06-23; before flags, now accepts
- 0049 (slash_unglossed) requested_retirement_date: read 2027-01-11, label 2027-11-01; before accepts, now accepts
- 0057 (hard_clean) requested_retirement_date: read 2027-03-01, label 2027-03-01; before flags, now accepts
- 0057 (hard_clean) date_of_birth: read 1962-04-24, label 1962-04-24; before flags, now accepts
- 0052 (hard_clean) date_of_birth: read 1969-01-09, label 1969-01-09; before flags, now accepts
- 0048 (hard_clean) requested_retirement_date: read 2027-09-01, label 2027-09-01; before flags, now accepts
- 0048 (hard_clean) date_of_birth: read 1965-07-08, label 1965-07-08; before flags, now accepts
- 0050 (hard_month_only) requested_retirement_date: read 2027-04-01, label 2027-04-01; before flags, now accepts
- 0050 (hard_month_only) date_of_birth: read 1963-01-11, label 1963-01-11; before flags, now accepts
- 0045 (hard_mid_month) requested_retirement_date: read 2027-03-23, label 2027-03-23; before flags, now accepts
- 0045 (hard_mid_month) date_of_birth: read 1971-07-18, label 1971-07-18; before flags, now accepts
- 0051 (hard_clean) requested_retirement_date: read 2027-09-01, label 2027-09-01; before flags, now accepts
- 0051 (hard_clean) date_of_birth: read 1970-11-03, label 1970-11-03; before flags, now accepts
