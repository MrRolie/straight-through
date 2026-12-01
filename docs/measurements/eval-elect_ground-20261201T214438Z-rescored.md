# Rescore eval-elect_ground-20261201T214438Z-rescored

**A rescore of the same run, `eval-elect_ground-20261201T214438Z`, after a desk change; not a new held-out result.** The model was not called: each case's recorded reading (what the model returned during that run) was assessed again by the desk at commit 66cf323 (a transfer's vehicle or acceptance not supported by the member's own words is a hard stop, docs/termination.md 12.4 and 12.5). Each answer was judged against a copy of that run's desk database as it stood when the answer was assessed in the run: the cases first assessed after it, by the order of the desk's `assessed` events, are left out of its copy. Check: the reasons naming another open election on the same statement are the run's own on 60 of 60 answers. Labels come from the generator, as in the run. `docs/measurements/eval-elect_ground-20261201T214438Z-rescored.json` has every row.

| Measure | Rescore | The run as recorded |
|---|---|---|
| Approve control as the label says | 56/60 (93.3%) | 56/60 (93.3%) |
| &nbsp; absent where it must be | 30/30 | 30/30 |
| &nbsp; present where nothing stops it | 26/30 | 26/30 |
| Approvable and wrong (label says no control, or a decisive field misread) | 0 | 0 |
| Answers whose approve control changed | 0 | |

Field table basis: the 54 answers whose label names a vehicle, as on the run's own page; an answer that names none is left out even where the model read one.

| Field | Misread | Misread and stopped | Misread with an approve control | Read right but stopped |
|---|---|---|---|---|
| destination_type | 5 | 5/5 | 0 | 1/49 |
| acceptance | 9 | 9/9 | 0 | 0/45 |

## Every answer whose approve control differs from the label or from the run

- 0032 (quoted_attached, fr): label True, run False, rescore False; stopped on ['destination_type']
- 0040 (plain_attached, fr): label True, run False, rescore False; stopped on ['destination_type']
- 0048 (current_plan_to_new_plan, en): label True, run False, rescore False; stopped on ['destination_type']
- 0057 (current_plan_and_vehicle, fr): label True, run False, rescore False; stopped on ['destination_type']
