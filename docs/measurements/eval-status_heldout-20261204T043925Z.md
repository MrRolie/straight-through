# Measurement eval-status_heldout-20261204T043925Z

Split `status_heldout`, 42 requests. No reviewer acted during the run. Every number below is counted from this run's cases, `docs/measurements/eval-status_heldout-20261204T043925Z.json`, and the cost ledger.

The retirements and terminations of `status_heldout` (run `eval-status_heldout-20261204T043925Z`); the answers of the split and the status of every case are in `docs/measurements/status-eval-status_heldout-20261204T043925Z.md`.

**Run trusted**: every reconciliation passed and no case was lost, failed or stalled.

| Measure | Result |
|---|---|
| Straight-through (sent, no human touch) | 23/42 (54.8%) |
| &nbsp; by email | 11/28 through, 17 to review, 0 missed, 0 lost, 0 failed |
| &nbsp; by form | 12/14 through, 2 to review, 0 missed, 0 lost, 0 failed |
| Sent to review | 19/42 (45.2%) |
| of which the label says review was needed | 16/19 (84.2%) |
| Clean by the label but sent to review | 3 |
| Needed review by the label but went clean (missed) | 0 |
| Clean but wrong (missed review, oracle referral, or amount differs) | 0/23 (0.0%) |
| Failed / lost | 0 / 0 |
| Requests on a member with a record on the old system's register (F11, the generator's): to the reviewer / routed clean / **sent with no person** (R90) | 2 / 0 / **0** of 2 |
| &nbsp; of them labelled clean by the split (only where its labels predate the register) / those sent to the reviewer | 0 / 0 |
| Amounts compared with the oracle (label's member and start date) | 15 |
| &nbsp; match / differs / unverified | 15 / 0 / 0 |
| ITR s. 8503(3)(c)(ii), desk: checked / passed / failed | 22 / 22 / 0 |
| Act s. 72 at the four spread corners, desk: checked / passed / failed | 21 / 21 / 0; smallest margin 54164.15; rates of 2026-10 |
| Legal checks that could not run | 0 |
| Legal checks against the oracle (s. 8503; s. 72): pass/fail, dates, rates, money and values to the cent | 15 agree; 15 agree |
| Termination requests: to review / straight through (plan 9.12 as amended 2026-12-02) | 10 / 8 of 18 |
| &nbsp; truth: the split's committed label | 11 clean, 7 need a person |
| &nbsp; **needing a person but sent straight through (the headline)** | **0 of 7** |
| &nbsp; needing a person, routed to the reviewer | 7 of 7 |
| &nbsp; clean, straight through / to the reviewer | 8 / 3 of 11 |
| &nbsp; reasons on the clean ones sent to the reviewer | 1 date of birth 1973-04-09 does not match the record (plan 8.3, 1 not written in the request, 4 plan 9.12 (amended) lines |
| &nbsp; straight through: sent / every printed figure equal to the oracle on the label's inputs / both calculators agreed at run time | 8 / 8 / 8 of 8 |
| &nbsp; the desk's run-time second calculator: ran / agreed / with a figure differing | 18 / 16 / 1 of 18 |
| Straight-through reconciliation (every termination sent with no reviewer carries its confirmations and both calculators' agreement; since 2.9 every other case sent with no reviewer, the register read in full and empty) | ok: 23 terminations routed clean, without the gate [], without the second calculator []; 15 other cases with no reviewer, without the register [] |
| &nbsp; stated last day flagged exactly when the record does not confirm it | 18/18 |
| &nbsp; transfer right as the label's rule says (s. 99, cutoff NRD - 10 years) | 18/18 |
| &nbsp; valued (a range computed) / refund right / s. 8517 limit inside the range | 17 / 0 / 4 |
| &nbsp; range vs the worked-example calculator (written by the desk's agent sessions: a regression, not the oracle) | 10 True |
| &nbsp; s. 113 statement due (received + 60 days), desk = oracle, with `received` the day each request was sent (2026-12-03) | 18/18 compared (0 not compared) |
| &nbsp; against the oracle (label's member and request, `received` = the day sent): every figure the statement prints and the dates that drive them (since 2.4), money to the cent; past the cutoff (8 cases) also service, P, U, NRD and every start option's date, reduction and annual and monthly amounts to the cent (560 options) | 17 agree, 1 disagree |
| Mailbox reconciliation | ok: 46 messages, 46 mapped |
| Queue reconciliation | ok: 27 in review, 27 waiting runs, strays [], orphans [] |
| Stalled cases (no step for 10 min) | ok: [] |
| Member's status in the old system (R92), read from its screens after the run, against the separate calculator (verify/status.py): cases sent with the status right / **sent with a wrong status** / not compared | 23 / **0** / 0 of 23 sent |
| &nbsp; **cases routed to a person whose status changed** / routed | **0** / 19 |
| &nbsp; failed cases whose status changed / failed; a file with two changes; members not read | 0 / 0; 0; 0 of 42 |
| Model calls (ok / all) | 47 / 47 |
| Model cost | 0.003528 USD, 0.008399 USD per 100 cases |

## Extraction error by field (errors / scored)

| Field | Errors |
|---|---|
| request_type | 0/42 (0.0%) |
| member_no | 0/42 (0.0%) |
| surname | 0/42 (0.0%) |
| date_of_birth | 1/42 (2.4%) |
| requested_retirement_date | 0/22 (0.0%) |
| termination_date | 1/40 (2.5%) |
| has_spouse | 0/22 (0.0%) |
| has_question | 0/22 (0.0%) |
| language | 7/42 (16.7%) |

## Cases that went the wrong way

- 0007 (term_confirmed, email): label clean, desk review; the date of birth read (1973-04-09) is not written in the request as such; date of birth 1973-04-09 does not match the record (plan 8.3); plan 9.12 (amended): not confirmed: not as the record shows: date of birth (R79); plan 9.12 (amended): not confirmed: the model notes: Last day of work was 2026-10-11. (R86)
- 0013 (term_past_cutoff, email): label clean, desk review; plan 9.12 (amended): not confirmed: the model notes: Fin d'emploi: dernier jour 25 juillet 2026; demande de relevé prévu; No de participant VB102924; date de naissance 21/11/1970. (R86)
- 0049 (term_confirmed, email): label clean, desk review; plan 9.12 (amended): not confirmed: the model notes: No de participant fourni; langage en français. (R86)
