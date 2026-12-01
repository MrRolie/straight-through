# Rescore eval-elect_transfer-20261201T205403Z-rescored

**A rescore of the same run, `eval-elect_transfer-20261201T205403Z`, after a desk change; not a new held-out result.** The model was not called: each case's recorded reading (what the model returned during that run) was assessed again by the desk at commit 66cf323 (a transfer's vehicle or acceptance not supported by the member's own words is a hard stop, docs/termination.md 12.4 and 12.5). Each answer was judged against a copy of that run's desk database as it stood when the answer was assessed in the run: the cases first assessed after it, by the order of the desk's `assessed` events, are left out of its copy. Check: the reasons naming another open election on the same statement are the run's own on 60 of 60 answers. Labels come from the generator, as in the run. `docs/measurements/eval-elect_transfer-20261201T205403Z-rescored.json` has every row.

| Measure | Rescore | The run as recorded |
|---|---|---|
| Approve control as the label says | 59/60 (98.3%) | 57/60 (95.0%) |
| &nbsp; absent where it must be | 40/40 | 37/40 |
| &nbsp; present where nothing stops it | 19/20 | 20/20 |
| Approvable and wrong (label says no control, or a decisive field misread) | 0 | 4 |
| Answers whose approve control changed | 4 | |

Field table basis: the 60 answers whose label names a vehicle, as on the run's own page; an answer that names none is left out even where the model read one.

| Field | Misread | Misread and stopped | Misread with an approve control | Read right but stopped |
|---|---|---|---|---|
| destination_type | 6 | 6/6 | 0 | 0/54 |
| acceptance | 4 | 4/4 | 0 | 0/56 |

## Every answer whose approve control differs from the label or from the run

- 0012 (transfer_no_acceptance, en): label False, run True, rescore False; stopped on ['acceptance']
- 0014 (transfer_no_acceptance, en): label False, run True, rescore False; stopped on ['acceptance']
- 0041 (transfer_no_acceptance, en): label False, run True, rescore False; stopped on ['acceptance']
- 0050 (transfer, fr): label True, run True, rescore False; stopped on ['destination_type']
