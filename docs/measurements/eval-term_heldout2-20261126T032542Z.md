# Measurement eval-term_heldout2-20261126T032542Z

*Restored, not as written by the run: a rescore of this run (before the harness wrote rescores to their own file) overwrote this report. It was rebuilt from the rescore's output, whose rows (scored from the same desk records) equal the run's, with the three things that differed put back from the run's printed output: the elapsed time, the note, and the label of the oracle row. The rescore itself is `eval-term_heldout2-20261126T032542Z-rescored`.*

Split `term_heldout2`, 60 requests, 42 s. No reviewer acted during the run. Every number below is counted from this run's cases, `docs/measurements/eval-term_heldout2-20261126T032542Z.json`, and the cost ledger.

version 1.3 on an empty stack: members 401-500, never used before

**Run trusted**: every reconciliation passed and no case was lost, failed or stalled.

| Measure | Result |
|---|---|
| Straight-through (sent, no human touch) | 3/60 (5.0%) |
| &nbsp; by email | 3/46 through, 43 to review, 0 missed, 0 lost, 0 failed |
| &nbsp; by form | 0/14 through, 14 to review, 0 missed, 0 lost, 0 failed |
| Sent to review | 57/60 (95.0%) |
| of which the label says review was needed | 57/57 (100.0%) |
| Clean by the label but sent to review | 0 |
| Needed review by the label but went clean (missed) | 0 |
| Clean but wrong (missed review, oracle referral, or amount differs) | 0/3 (0.0%) |
| Failed / lost | 0 / 0 |
| Amounts compared with the oracle (label's member and start date) | 3 |
| &nbsp; match / differs / unverified | 3 / 0 / 0 |
| ITR s. 8503(3)(c)(ii), desk: checked / passed / failed | 7 / 7 / 0 |
| Act s. 72 at the four spread corners, desk: checked / passed / failed | 7 / 7 / 0; smallest margin 5344.47; rates of 2026-10 |
| Legal checks that could not run | 0 |
| Legal checks against the oracle (s. 8503; s. 72): pass/fail, dates, rates, money and values to the cent | 3 agree; 3 agree |
| Termination requests: to review (plan 9.12) | 49/49 |
| &nbsp; stated last day flagged exactly when the record does not confirm it | 49/49 |
| &nbsp; transfer right as the label's rule says (s. 99, cutoff NRD - 10 years) | 49/49 |
| &nbsp; valued (a range computed) / refund right / s. 8517 limit inside the range | 12 / 0 / 6 |
| &nbsp; range vs the worked-example calculator (same author: a regression, not the oracle) | 12 True |
| &nbsp; s. 113 statement due (received + 60 days), desk = oracle, with `received` the day each request was sent (2026-11-26) | 49/49 compared (0 not compared) |
| &nbsp; against the oracle (label's member and request, `received` = the day sent): transfer right, s. 113 due date; when in scope also service, P, U, rates month, both ends to the cent | 49 agree |
| Mailbox reconciliation | ok: 46 messages, 46 mapped |
| Queue reconciliation | ok: 57 in review, 57 waiting runs, strays [], orphans [] |
| Stalled cases (no step for 10 min) | ok: [] |
| Model calls (ok / all) | 46 / 46 |
| Model cost | 0.003138 USD, 0.00523 USD per 100 cases |

## Extraction error by field (errors / scored)

| Field | Errors |
|---|---|
| request_type | 0/60 (0.0%) |
| member_no | 0/60 (0.0%) |
| surname | 0/60 (0.0%) |
| date_of_birth | 2/60 (3.3%) |
| requested_retirement_date | 0/7 (0.0%) |
| termination_date | 0/56 (0.0%) |
| has_spouse | 0/7 (0.0%) |
| has_question | 0/7 (0.0%) |
| language | 15/60 (25.0%) |

## Cases that went the wrong way

