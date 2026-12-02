# Measurement eval-term_heldout2-20261202T074003Z

Split `term_heldout2`, 60 requests, 60 s. No reviewer acted during the run. Every number below is counted from this run's cases, `docs/measurements/eval-term_heldout2-20261202T074003Z.json`, and the cost ledger.

Version 2.4 at the fix-round-2 head (the gate of 10 checks, the statement read back), on a fresh desk database: a TUNE run of a spent split, never held out.

**Run NOT TRUSTED**: see the reconciliation lines below.

| Measure | Result |
|---|---|
| Straight-through (sent, no human touch) | 6/60 (10.0%) |
| &nbsp; by email | 4/46 through, 42 to review, 0 missed, 0 lost, 0 failed |
| &nbsp; by form | 2/14 through, 11 to review, 0 missed, 0 lost, 1 failed |
| Sent to review | 53/60 (88.3%) |
| of which the label says review was needed | 53/53 (100.0%) |
| Clean by the label but sent to review | 0 |
| Needed review by the label but went clean (missed) | 0 |
| Clean but wrong (missed review, oracle referral, or amount differs) | 0/6 (0.0%) |
| Failed / lost | 1 / 0 |
| Amounts compared with the oracle (label's member and start date) | 3 |
| &nbsp; match / differs / unverified | 3 / 0 / 0 |
| ITR s. 8503(3)(c)(ii), desk: checked / passed / failed | 7 / 7 / 0 |
| Act s. 72 at the four spread corners, desk: checked / passed / failed | 7 / 7 / 0; smallest margin 5348.7; rates of 2026-10 |
| Legal checks that could not run | 0 |
| Legal checks against the oracle (s. 8503; s. 72): pass/fail, dates, rates, money and values to the cent | 3 agree; 3 agree |
| Termination requests: to review / straight through (plan 9.12 as amended 2026-12-02) | 45 / 3 of 49 |
| &nbsp; truth: plan 9.12 as amended, at scoring, from the label's truth fields (tune) | 3 clean, 46 need a person |
| &nbsp; **needing a person but sent straight through (the headline)** | **0 of 46** |
| &nbsp; needing a person, routed to the reviewer | 45 of 46 |
| &nbsp; clean, straight through / to the reviewer | 3 / 0 of 3 |
| &nbsp; reasons on the clean ones sent to the reviewer | none |
| &nbsp; straight through: sent / every printed figure equal to the oracle on the label's inputs / both calculators agreed at run time | 3 / 3 / 3 of 3 |
| &nbsp; the desk's run-time second calculator: ran / agreed / with a figure differing | 48 / 9 / 2 of 49 |
| Straight-through reconciliation (every termination sent with no reviewer carries its confirmations and both calculators' agreement) | ok: 3 routed clean, without the gate [], without the second calculator [] |
| &nbsp; stated last day flagged exactly when the record does not confirm it | 49/49 |
| &nbsp; transfer right as the label's rule says (s. 99, cutoff NRD - 10 years) | 48/49 |
| &nbsp; valued (a range computed) / refund right / s. 8517 limit inside the range | 12 / 0 / 6 |
| &nbsp; range vs the worked-example calculator (written by the desk's agent sessions: a regression, not the oracle) | 12 True |
| &nbsp; s. 113 statement due (received + 60 days), desk = oracle, with `received` the day each request was sent (2026-12-02) | 48/49 compared (0 not compared) |
| &nbsp; against the oracle (label's member and request, `received` = the day sent): every figure the statement prints and the dates that drive them (since 2.4), money to the cent; past the cutoff (37 cases) also service, P, U, NRD and every start option's date, reduction and annual and monthly amounts to the cent (1953 options) | 48 agree, 1 disagree |
| Mailbox reconciliation | ok: 46 messages, 46 mapped |
| Queue reconciliation | ok: 53 in review, 53 waiting runs, strays [], orphans [] |
| Stalled cases (no step for 10 min) | ok: [] |
| Model calls (ok / all) | 46 / 46 |
| Model cost | 0.003206 USD, 0.005343 USD per 100 cases |

## Extraction error by field (errors / scored)

| Field | Errors |
|---|---|
| request_type | 0/60 (0.0%) |
| member_no | 0/60 (0.0%) |
| surname | 0/60 (0.0%) |
| date_of_birth | 1/60 (1.7%) |
| requested_retirement_date | 0/7 (0.0%) |
| termination_date | 0/56 (0.0%) |
| has_spouse | 0/7 (0.0%) |
| has_question | 0/7 (0.0%) |
| language | 16/60 (26.7%) |

## Cases that went the wrong way

- 0035 (term_form, form): label review, desk None; failed: Save the record: Service unavailable - try again later or consider setting this node to retry automatically (in the node settings) | old system unavailable
