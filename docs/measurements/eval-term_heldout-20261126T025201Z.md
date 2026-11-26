# Measurement eval-term_heldout-20261126T025201Z

Split `term_heldout`, 52 requests (8 web forms skipped as already submitted), 42 s. No reviewer acted during the run. Every number below is counted from this run's cases, `docs/measurements/eval-term_heldout-20261126T025201Z.json`, and the cost ledger.

Second run of term_heldout, after two changes not drawn from its results: commencement dates strictly after the last day (R11), and the label's received set to the day each request is sent so the s. 113 due date is compared. Not on an empty stack (the first run's cases are there, so each case also carries a possible-duplicate reason).

**Run trusted**: every reconciliation passed and no case was lost, failed or stalled.

| Measure | Result |
|---|---|
| Straight-through (sent, no human touch) | 0/52 (0.0%) |
| &nbsp; by email | 0/52 through, 52 to review, 0 missed, 0 lost, 0 failed |
| &nbsp; by form | 0/0 through, 0 to review, 0 missed, 0 lost, 0 failed |
| Sent to review | 52/52 (100.0%) |
| of which the label says review was needed | 46/52 (88.5%) |
| Clean by the label but sent to review | 6 |
| Needed review by the label but went clean (missed) | 0 |
| Clean but wrong (missed review, oracle referral, or amount differs) | 0/0 |
| Failed / lost | 0 / 0 |
| Amounts compared with the oracle (label's member and start date) | 6 |
| &nbsp; match / differs / unverified | 6 / 0 / 0 |
| ITR s. 8503(3)(c)(ii), desk: checked / passed / failed | 8 / 8 / 0 |
| Act s. 72 at the four spread corners, desk: checked / passed / failed | 8 / 8 / 0; smallest margin 6682.81; rates of 2026-10 |
| Legal checks that could not run | 0 |
| Legal checks against the oracle (s. 8503; s. 72): pass/fail, dates, rates, money and values to the cent | 6 agree; 6 agree |
| Termination requests: to review (plan 9.12) | 35/35 |
| &nbsp; stated last day flagged exactly when the record does not confirm it | 33/35 |
| &nbsp; transfer right as the label's rule says (s. 99, cutoff NRD - 10 years) | 34/35 |
| &nbsp; valued (a range computed) / refund right / s. 8517 limit inside the range | 10 / 0 / 7 |
| &nbsp; range vs the worked-example calculator (same author: a regression, not the oracle) | 10 True |
| &nbsp; s. 113 statement due (received + 60 days), desk = oracle, with `received` the day each request was sent (2026-11-26) | 34/35 |
| &nbsp; against the oracle (label's member and request, `received` = the day sent): transfer right, s. 113 due date; when in scope also service, P, U, rates month, both ends to the cent | 33 agree, 2 disagree |
| Mailbox reconciliation | ok: 168 messages, 168 mapped |
| Queue reconciliation | ok: 141 in review, 141 waiting runs, strays [], orphans [] |
| Stalled cases (no step for 10 min) | ok: [] |
| Model calls (ok / all) | 52 / 52 |
| Model cost | 0.003597 USD, 0.006916 USD per 100 cases |

## Extraction error by field (errors / scored)

| Field | Errors |
|---|---|
| request_type | 1/52 (1.9%) |
| member_no | 0/52 (0.0%) |
| surname | 0/52 (0.0%) |
| date_of_birth | 1/52 (1.9%) |
| requested_retirement_date | 0/8 (0.0%) |
| termination_date | 2/43 (4.7%) |
| has_spouse | 0/8 (0.0%) |
| has_question | 0/8 (0.0%) |
| language | 14/52 (26.9%) |

## Cases that went the wrong way

- 0010 (retire_clean, email): label clean, desk review; possible duplicate of case #19 (sent) for the same member
- 0037 (retire_clean, email): label clean, desk review; possible duplicate of case #41 (sent) for the same member
- 0048 (retire_clean, email): label clean, desk review; possible duplicate of case #37 (sent) for the same member
- 0057 (retire_clean, email): label clean, desk review; possible duplicate of case #57 (sent) for the same member
- 0058 (retire_clean, email): label clean, desk review; possible duplicate of case #58 (sent) for the same member
- 0060 (retire_clean, email): label clean, desk review; possible duplicate of case #60 (sent) for the same member
