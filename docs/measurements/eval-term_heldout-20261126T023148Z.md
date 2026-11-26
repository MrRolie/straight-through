# Measurement eval-term_heldout-20261126T023148Z

Split `term_heldout`, 60 requests, 52 s. No reviewer acted during the run. Every number below is counted from this run's cases, `docs/measurements/eval-term_heldout-20261126T023148Z.json`, and the cost ledger.

**Run trusted**: every reconciliation passed and no case was lost, failed or stalled.

| Measure | Result |
|---|---|
| Straight-through (sent, no human touch) | 6/60 (10.0%) |
| &nbsp; by email | 6/52 through, 46 to review, 0 missed, 0 lost, 0 failed |
| &nbsp; by form | 0/8 through, 8 to review, 0 missed, 0 lost, 0 failed |
| Sent to review | 54/60 (90.0%) |
| of which the label says review was needed | 54/54 (100.0%) |
| Clean by the label but sent to review | 0 |
| Needed review by the label but went clean (missed) | 0 |
| Clean but wrong (missed review, oracle referral, or amount differs) | 0/6 (0.0%) |
| Failed / lost | 0 / 0 |
| Amounts compared with the oracle (label's member and start date) | 6 |
| &nbsp; match / differs / unverified | 6 / 0 / 0 |
| ITR s. 8503(3)(c)(ii), desk: checked / passed / failed | 8 / 8 / 0 |
| Act s. 72 at the four spread corners, desk: checked / passed / failed | 8 / 8 / 0; smallest margin 6682.81; rates of 2026-10 |
| Legal checks that could not run | 0 |
| Legal checks against the oracle (s. 8503; s. 72): pass/fail, dates, rates, money and values to the cent | 6 agree; 6 agree |
| Termination requests: to review (plan 9.12) | 43/43 |
| &nbsp; stated last day flagged exactly when the record does not confirm it | 43/43 |
| &nbsp; transfer right as the label's rule says (s. 99, cutoff NRD - 10 years) | 43/43 |
| &nbsp; valued (a range computed) / refund right / s. 8517 limit inside the range | 15 / 0 / 8 |
| &nbsp; range vs the worked-example calculator (same author: a regression, not the oracle) | 15 True |
| &nbsp; against the oracle (label's member and request): transfer right, service, P, U, rates month, both ends to the cent | 43 agree |
| Mailbox reconciliation | ok: 52 messages, 52 mapped |
| Queue reconciliation | ok: 54 in review, 54 waiting runs, strays [], orphans [] |
| Stalled cases (no step for 10 min) | ok: [] |
| Model calls (ok / all) | 52 / 52 |
| Model cost | 0.003626 USD, 0.006044 USD per 100 cases |

## Extraction error by field (errors / scored)

| Field | Errors |
|---|---|
| request_type | 0/60 (0.0%) |
| member_no | 0/60 (0.0%) |
| surname | 1/60 (1.7%) |
| date_of_birth | 4/60 (6.7%) |
| requested_retirement_date | 0/8 (0.0%) |
| termination_date | 0/51 (0.0%) |
| has_spouse | 0/8 (0.0%) |
| has_question | 0/8 (0.0%) |
| language | 11/60 (18.3%) |

## Cases that went the wrong way

