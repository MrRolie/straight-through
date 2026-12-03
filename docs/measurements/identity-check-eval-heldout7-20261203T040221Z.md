# R91 and R91b on a recorded run, re-judged: eval-heldout7-20261203T040221Z

IN-SAMPLE, RE-JUDGED, no model call. The run's stored readings (split `heldout7`, 50 email cases) judged by `harness/identity_check.py`: R91, the surname and the member number the model read against the member's own lines of the text it read (`calc.name_written`, `calc.number_written`), and R91b, a word near the record's surname in those lines whatever was read (`calc.near_surnames`); calc.py sha256 400ae4552990. Each case is routed again from its recorded reasons plus the new lines. The form's cases are not judged: neither applies to them. R91b settings: within 2 letters, words of 4+ letters, 1 letter for a surname of 0 letters or fewer (0: none).

| Measure | Count |
|---|---|
| Email cases judged | 50 |
| Routed from the recorded reasons alone, the recorded route reproduced | 50 of 50 |
| Clean by the label | 22 |
| &nbsp; routed clean by the run | 19 |
| &nbsp; newly held by R91 or R91b | 0 |
| Cases (any label, any route) given a new line | 5 |
| Needing review by the label, routed clean now | 0 |
| Surname read otherwise than the record | 3 |
| &nbsp; held had the model read it as the record's spelling (counterfactual) | 3 of 3 |

Not reproduced from the recorded reasons alone: none. Cases with no label: none.

## Cases given a new line

- 0001 (surname_typo, label review, recorded review): a name close to the surname on record is written in the request ('Trmeblay'): a person confirms (plan 8.3)
- 0013 (surname_typo, label review, recorded review): a name close to the surname on record is written in the request ('Ggané'): a person confirms (plan 8.3)
- 0017 (termination, label review, recorded review): a name close to the surname on record is written in the request ('Quelles'): a person confirms (plan 8.3)
- 0047 (mid_month, label review, recorded review): a name close to the surname on record is written in the request ('Date'): a person confirms (plan 8.3)
- 0045 (surname_typo, label review, recorded review): a name close to the surname on record is written in the request ('Bregeron'): a person confirms (plan 8.3)
