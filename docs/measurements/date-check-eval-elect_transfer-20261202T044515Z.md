# Date check before and after version 2.3: eval-elect_transfer-20261202T044515Z

The run's recorded readings (split `elect_transfer`, 60 email cases), judged again by `harness/date_check.py` with no model call: by the date check as it was before version 2.3 and by `calc.written` as it is now (calc.py sha256 52a83f315d1e). Each case is routed again from its recorded reasons; "now" also applies the rule that a retirement request naming more than one possible start date, offering an alternative to it or naming another month, goes to a person (`calc.other_start_dates`, `calc.start_alternatives`, `calc.bare_months`). A rescore of a recorded run, not a new measurement.

| Measure | Before 2.3 | Now |
|---|---|---|
| Dates read by the model, flagged as not written | 1 of 43 | 1 of 43 |
| &nbsp; of which read right (the label's value) | 0 | 0 |
| Dates read wrong but accepted as written | 0 | 0 |
| Clean requests (by the label) routed clean | 0 of 0 | 0 of 0 |
| Requests needing review (by the label) routed clean | 0 | 0 |

Dates whose flag differs between the two checks: 0. Cases routed now otherwise than the run recorded: none. Cases naming more than one possible start date: none. Offering an alternative to it: none. Naming another month: none. Needing review by the label but routed clean now: none.

## Dates read wrong but accepted, or read right but flagged

