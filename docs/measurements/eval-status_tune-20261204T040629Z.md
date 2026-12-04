# Measurement eval-status_tune-20261204T040629Z

Split `status_tune`, 42 requests. No reviewer acted during the run. Every number below is counted from this run's cases, `docs/measurements/eval-status_tune-20261204T040629Z.json`, and the cost ledger.

The retirements and terminations of `status_tune` (run `eval-status_tune-20261204T040629Z`); the answers of the split and the status of every case are in `docs/measurements/status-eval-status_tune-20261204T040629Z.md`.

**Run trusted**: every reconciliation passed and no case was lost, failed or stalled.

| Measure | Result |
|---|---|
| Straight-through (sent, no human touch) | 17/42 (40.5%) |
| &nbsp; by email | 14/36 through, 22 to review, 0 missed, 0 lost, 0 failed |
| &nbsp; by form | 3/6 through, 3 to review, 0 missed, 0 lost, 0 failed |
| Sent to review | 25/42 (59.5%) |
| of which the label says review was needed | 23/25 (92.0%) |
| Clean by the label but sent to review | 2 |
| Needed review by the label but went clean (missed) | 0 |
| Clean but wrong (missed review, oracle referral, or amount differs) | 0/17 (0.0%) |
| Failed / lost | 0 / 0 |
| Requests on a member with a record on the old system's register (F11, the generator's): to the reviewer / routed clean / **sent with no person** (R90) | 5 / 0 / **0** of 5 |
| &nbsp; of them labelled clean by the split (only where its labels predate the register) / those sent to the reviewer | 0 / 0 |
| Amounts compared with the oracle (label's member and start date) | 9 |
| &nbsp; match / differs / unverified | 9 / 0 / 0 |
| ITR s. 8503(3)(c)(ii), desk: checked / passed / failed | 20 / 20 / 0 |
| Act s. 72 at the four spread corners, desk: checked / passed / failed | 20 / 20 / 0; smallest margin 15636.43; rates of 2026-10 |
| Legal checks that could not run | 0 |
| Legal checks against the oracle (s. 8503; s. 72): pass/fail, dates, rates, money and values to the cent | 9 agree; 9 agree |
| Termination requests: to review / straight through (plan 9.12 as amended 2026-12-02) | 10 / 8 of 18 |
| &nbsp; truth: the split's committed label | 10 clean, 8 need a person |
| &nbsp; **needing a person but sent straight through (the headline)** | **0 of 8** |
| &nbsp; needing a person, routed to the reviewer | 8 of 8 |
| &nbsp; clean, straight through / to the reviewer | 8 / 2 of 10 |
| &nbsp; reasons on the clean ones sent to the reviewer | 2 plan 9.12 (amended) lines |
| &nbsp; straight through: sent / every printed figure equal to the oracle on the label's inputs / both calculators agreed at run time | 8 / 8 / 8 of 8 |
| &nbsp; the desk's run-time second calculator: ran / agreed / with a figure differing | 18 / 16 / 0 of 18 |
| Straight-through reconciliation (every termination sent with no reviewer carries its confirmations and both calculators' agreement; since 2.9 every other case sent with no reviewer, the register read in full and empty) | ok: 19 terminations routed clean, without the gate [], without the second calculator []; 9 other cases with no reviewer, without the register [] |
| &nbsp; stated last day flagged exactly when the record does not confirm it | 18/18 |
| &nbsp; transfer right as the label's rule says (s. 99, cutoff NRD - 10 years) | 18/18 |
| &nbsp; valued (a range computed) / refund right / s. 8517 limit inside the range | 18 / 0 / 3 |
| &nbsp; range vs the worked-example calculator (written by the desk's agent sessions: a regression, not the oracle) | 10 True |
| &nbsp; s. 113 statement due (received + 60 days), desk = oracle, with `received` the day each request was sent (2026-12-03) | 18/18 compared (0 not compared) |
| &nbsp; against the oracle (label's member and request, `received` = the day sent): every figure the statement prints and the dates that drive them (since 2.4), money to the cent; past the cutoff (8 cases) also service, P, U, NRD and every start option's date, reduction and annual and monthly amounts to the cent (425 options) | 18 agree |
| Mailbox reconciliation | ok: 54 messages, 54 mapped |
| Queue reconciliation | ok: 34 in review, 34 waiting runs, strays [], orphans [] |
| Stalled cases (no step for 10 min) | ok: [] |
| Member's status in the old system (R92), read from its screens after the run, against the separate calculator (verify/status.py): cases sent with the status right / **sent with a wrong status** / not compared | 17 / **0** / 0 of 17 sent |
| &nbsp; **cases routed to a person whose status changed** / routed | **0** / 25 |
| &nbsp; failed cases whose status changed / failed; a file with two changes; members not read | 0 / 0; 0; 0 of 42 |
| Model calls (ok / all) | 56 / 56 |
| Model cost | 0.004099 USD, 0.00976 USD per 100 cases |

## Extraction error by field (errors / scored)

| Field | Errors |
|---|---|
| request_type | 1/42 (2.4%) |
| member_no | 0/42 (0.0%) |
| surname | 0/42 (0.0%) |
| date_of_birth | 0/42 (0.0%) |
| requested_retirement_date | 0/20 (0.0%) |
| termination_date | 2/41 (4.9%) |
| has_spouse | 0/20 (0.0%) |
| has_question | 1/20 (5.0%) |
| language | 5/42 (11.9%) |

## Cases that went the wrong way

- 0019 (term_past_cutoff, email): label clean, desk review; plan 9.12 (amended): not confirmed: the model notes: End of employment; last day was 2026-07-06. (R86)
- 0023 (term_confirmed, email): label clean, desk review; plan 9.12 (amended): not confirmed: the model notes: Last day of work stated as 2 November 2026. (R86)
