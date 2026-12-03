# R91 and R91b on a recorded run, re-judged: eval-heldout8-20261203T040328Z

IN-SAMPLE, RE-JUDGED, no model call. The run's stored readings (split `heldout8`, 54 email cases) judged by `harness/identity_check.py`: R91, the surname and the member number the model read against the member's own lines of the text it read (`calc.name_written`, `calc.number_written`), and R91b, a word near the record's surname in those lines whatever was read (`calc.near_surnames`); calc.py sha256 400ae4552990. Each case is routed again from its recorded reasons plus the new lines. The form's cases are not judged: neither applies to them. R91b settings: within 2 letters, words of 4+ letters, 1 letter for a surname of 0 letters or fewer (0: none).

| Measure | Count |
|---|---|
| Email cases judged | 54 |
| Routed from the recorded reasons alone, the recorded route reproduced | 54 of 54 |
| Clean by the label | 20 |
| &nbsp; routed clean by the run | 20 |
| &nbsp; newly held by R91 or R91b | 0 |
| Cases (any label, any route) given a new line | 4 |
| Needing review by the label, routed clean now | 0 |
| Surname read otherwise than the record | 2 |
| &nbsp; held had the model read it as the record's spelling (counterfactual) | 2 of 2 |

Not reproduced from the recorded reasons alone: none. Cases with no label: none.

## Cases given a new line

- 0032 (no_dob, label review, recorded review): a name close to the surname on record is written in the request ('born'): a person confirms (plan 8.3)
- 0021 (surname_typo, label review, recorded review): a name close to the surname on record is written in the request ('Campebll'): a person confirms (plan 8.3)
- 0013 (clean, label review, recorded review): a name close to the surname on record is written in the request ('Date'): a person confirms (plan 8.3)
- 0038 (surname_typo, label review, recorded review): a name close to the surname on record is written in the request ('Ouelelt'): a person confirms (plan 8.3)
