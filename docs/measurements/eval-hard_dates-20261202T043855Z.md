# Measurement eval-hard_dates-20261202T043855Z

Split `hard_dates`, 60 requests, 76 s. No reviewer acted during the run. Every number below is counted from this run's cases, `docs/measurements/eval-hard_dates-20261202T043855Z.json`, and the cost ledger.

Version 2.3: the desk's date check widened (calc.written).

**Run NOT TRUSTED**: see the reconciliation lines below.

| Measure | Result |
|---|---|
| Straight-through (sent, no human touch) | 37/60 (61.7%) |
| &nbsp; by email | 37/60 through, 23 to review, 0 missed, 0 lost, 0 failed |
| &nbsp; by form | 0/0 through, 0 to review, 0 missed, 0 lost, 0 failed |
| Sent to review | 23/60 (38.3%) |
| of which the label says review was needed | 20/23 (87.0%) |
| Clean by the label but sent to review | 3 |
| Needed review by the label but went clean (missed) | 0 |
| Clean but wrong (missed review, oracle referral, or amount differs) | 0/37 (0.0%) |
| Failed / lost | 0 / 0 |
| Amounts compared with the oracle (label's member and start date) | 40 |
| &nbsp; match / differs / unverified | 37 / 3 / 0 |
| ITR s. 8503(3)(c)(ii), desk: checked / passed / failed | 57 / 57 / 0 |
| Act s. 72 at the four spread corners, desk: checked / passed / failed | 55 / 55 / 0; smallest margin 5337.95; rates of 2026-10 |
| Legal checks that could not run | 1 |
| Legal checks against the oracle (s. 8503; s. 72): pass/fail, dates, rates, money and values to the cent | 37 agree, 3 disagree; 37 agree, 3 disagree |
| Termination requests: to review (plan 9.12) | 0/0 |
| &nbsp; stated last day flagged exactly when the record does not confirm it | 0/0 |
| &nbsp; transfer right as the label's rule says (s. 99, cutoff NRD - 10 years) | 0/0 |
| &nbsp; valued (a range computed) / refund right / s. 8517 limit inside the range | 0 / 0 / 0 |
| &nbsp; range vs the worked-example calculator (written by the desk's agent sessions: a regression, not the oracle) | none |
| &nbsp; s. 113 statement due (received + 60 days), desk = oracle, with `received` the day each request was sent (-) | 0/0 compared (0 not compared) |
| &nbsp; against the oracle (label's member and request, `received` = the day sent): transfer right, s. 113 due date; when in scope also service, P, U, rates month, both ends to the cent; past the cutoff (0 cases) also service, P, U, NRD and every start option's date, reduction and annual and monthly amounts to the cent (0 options) | none |
| Mailbox reconciliation | ok: 156 messages, 156 mapped |
| Queue reconciliation | ok: 113 in review, 113 waiting runs, strays [], orphans [] |
| Stalled cases (no step for 10 min) | ok: [] |
| Model calls (ok / all) | 60 / 60 |
| Model cost | 0.003977 USD, 0.006628 USD per 100 cases |

## Extraction error by field (errors / scored)

| Field | Errors |
|---|---|
| request_type | 0/60 (0.0%) |
| member_no | 0/60 (0.0%) |
| surname | 0/60 (0.0%) |
| date_of_birth | 2/60 (3.3%) |
| requested_retirement_date | 10/60 (16.7%) |
| termination_date | 0/60 (0.0%) |
| has_spouse | 0/60 (0.0%) |
| has_question | 0/60 (0.0%) |
| language | 4/60 (6.7%) |

## Cases that went the wrong way

- 0003 (slash_glossed, email): label clean, desk review; the retirement date read (2027-01-10) is not written in the request as such; retirement date 2027-01-10 is not the first of a month (plan 8.2)
- 0014 (slash_glossed, email): label clean, desk review; the retirement date read (2027-01-11) is not written in the request as such; retirement date 2027-01-11 is not the first of a month (plan 8.2)
- 0022 (slash_glossed, email): label clean, desk review; the retirement date read (2027-01-10) is not written in the request as such; the date of birth read (1967-03-19) is not written in the request as such; date of birth 1967-03-19 does not match the record (plan 8.3); retirement date 2027-01-10 is not the first of a month (plan 8.2)
