# Measurement eval-term_tune-20261126T022737Z, rescored

Rescored from the desk's records after the separate calculator's termination landed (`--rescore`). Before this
rescore, two of the run's cases were approved by hand to check the type T entry; one of them, past the transfer
cutoff, failed at printing (it has no statement; approval of such a case is now refused). That failure is why this
rescore reads NOT TRUSTED. The run as it was scored at the time is `eval-term_tune-20261126T022737Z.md`.

Split `term_tune`, 40 requests. No reviewer acted during the run. Every number below is counted from this run's cases, `docs/measurements/eval-term_tune-20261126T022737Z.json`, and the cost ledger.

**Run NOT TRUSTED**: see the reconciliation lines below.

| Measure | Result |
|---|---|
| Straight-through (sent, no human touch) | 3/40 (7.5%) |
| &nbsp; by email | 3/35 through, 32 to review, 0 missed, 0 lost, 0 failed |
| &nbsp; by form | 0/5 through, 5 to review, 0 missed, 0 lost, 1 failed |
| Sent to review | 37/40 (92.5%) |
| of which the label says review was needed | 37/37 (100.0%) |
| Clean by the label but sent to review | 0 |
| Needed review by the label but went clean (missed) | 0 |
| Clean but wrong (missed review, oracle referral, or amount differs) | 0/3 (0.0%) |
| Failed / lost | 1 / 0 |
| Amounts compared with the oracle (label's member and start date) | 3 |
| &nbsp; match / differs / unverified | 3 / 0 / 0 |
| ITR s. 8503(3)(c)(ii), desk: checked / passed / failed | 4 / 4 / 0 |
| Act s. 72 at the four spread corners, desk: checked / passed / failed | 4 / 4 / 0; smallest margin 80165.62; rates of 2026-10 |
| Legal checks that could not run | 0 |
| Legal checks against the oracle (s. 8503; s. 72): pass/fail, dates, rates, money and values to the cent | 3 agree; 3 agree |
| Termination requests: to review (plan 9.12) | 31/31 |
| &nbsp; stated last day flagged exactly when the record does not confirm it | 31/31 |
| &nbsp; transfer right as the label's rule says (s. 99, cutoff NRD - 10 years) | 31/31 |
| &nbsp; valued (a range computed) / refund right / s. 8517 limit inside the range | 9 / 1 / 4 |
| &nbsp; range vs the worked-example calculator (same author: a regression, not the oracle) | 9 True |
| &nbsp; against the oracle (label's member and request): transfer right, service, P, U, rates month, both ends to the cent | 31 agree |
| Mailbox reconciliation | ok: 35 messages, 35 mapped |
| Queue reconciliation | ok: 35 in review, 35 waiting runs, strays [], orphans [] |
| Stalled cases (no step for 10 min) | ok: [] |
| Model calls (ok / all) | 35 / 35 |
| Model cost | 0.002438 USD, 0.006095 USD per 100 cases |

## Extraction error by field (errors / scored)

| Field | Errors |
|---|---|
| request_type | 0/40 (0.0%) |
| member_no | 0/40 (0.0%) |
| surname | 0/40 (0.0%) |
| date_of_birth | 0/40 (0.0%) |
| requested_retirement_date | 0/4 (0.0%) |
| termination_date | 0/35 (0.0%) |
| has_spouse | 0/4 (0.0%) |
| has_question | 0/4 (0.0%) |
| language | 10/40 (25.0%) |

## Cases that went the wrong way

- 0008 (term_form, form): label review, desk review; termination: every termination case goes to the reviewer (plan 9.12); the last day 2026-08-07 is after the transfer cutoff 2022-10-01 (Act s. 99): the member is entitled to an immediate pension, whose statement (r. 6 s. 58(5)) is not drafted by the desk; failed: Print statement: Bad gateway - the service failed to handle your request | Page.goto: net::ERR_EMPTY_RESPONSE at http://desk:8080/cases/2/statement
Call log:
  - navigating to "http://desk:8080/cases/2/statement", waiting until "load"

