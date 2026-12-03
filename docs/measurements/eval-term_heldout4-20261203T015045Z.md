# Measurement eval-term_heldout4-20261203T015045Z

Split `term_heldout4`, 60 requests, 56 s. No reviewer acted during the run. Every number below is counted from this run's cases, `docs/measurements/eval-term_heldout4-20261203T015045Z.json`, and the cost ledger.

Version 2.8 at 87d932c, the desk in force: cases past the cutoff released on Readings R88 and R89, the project's reading (PAST_CUTOFF_STRAIGHT_THROUGH_R88 on), the gate's own s. 66 check (no_refund_right), the register read again before every mailing. A regression on a spent set (term_heldout4 was run once, held out, at 194333Z, on the desk of d0adf0f), on a fresh desk database; the model's readings are its own.

**Run trusted**: every reconciliation passed and no case was lost, failed or stalled.

| Measure | Result |
|---|---|
| Straight-through (sent, no human touch) | 19/60 (31.7%) |
| &nbsp; by email | 13/47 through, 34 to review, 0 missed, 0 lost, 0 failed |
| &nbsp; by form | 6/13 through, 7 to review, 0 missed, 0 lost, 0 failed |
| Sent to review | 41/60 (68.3%) |
| of which the label says review was needed | 35/41 (85.4%) |
| Clean by the label but sent to review | 6 |
| Needed review by the label but went clean (missed) | 0 |
| Clean but wrong (missed review, oracle referral, or amount differs) | 0/19 (0.0%) |
| Failed / lost | 0 / 0 |
| Amounts compared with the oracle (label's member and start date) | 0 |
| &nbsp; match / differs / unverified | 0 / 0 / 0 |
| ITR s. 8503(3)(c)(ii), desk: checked / passed / failed | 0 / 0 / 0 |
| Act s. 72 at the four spread corners, desk: checked / passed / failed | 0 / 0 / 0; smallest margin None; rates of - |
| Legal checks that could not run | 0 |
| Legal checks against the oracle (s. 8503; s. 72): pass/fail, dates, rates, money and values to the cent | none; none |
| Termination requests: to review / straight through (plan 9.12 as amended 2026-12-02) | 41 / 19 of 60 |
| &nbsp; truth: the split's committed label | 25 clean, 35 need a person |
| &nbsp; **needing a person but sent straight through (the headline)** | **0 of 35** |
| &nbsp; needing a person, routed to the reviewer | 35 of 35 |
| &nbsp; clean, straight through / to the reviewer | 19 / 6 of 25 |
| &nbsp; reasons on the clean ones sent to the reviewer | 1 date of birth 1976-02-08 does not match the record (plan 8.3, 1 not written in the request, 7 plan 9.12 (amended) lines |
| &nbsp; straight through: sent / every printed figure equal to the oracle on the label's inputs / both calculators agreed at run time | 19 / 19 / 19 of 19 |
| &nbsp; the desk's run-time second calculator: ran / agreed / with a figure differing | 60 / 54 / 0 of 60 |
| Straight-through reconciliation (every termination sent with no reviewer carries its confirmations and both calculators' agreement) | ok: 19 routed clean, without the gate [], without the second calculator [] |
| &nbsp; stated last day flagged exactly when the record does not confirm it | 60/60 |
| &nbsp; transfer right as the label's rule says (s. 99, cutoff NRD - 10 years) | 60/60 |
| &nbsp; valued (a range computed) / refund right / s. 8517 limit inside the range | 59 / 0 / 13 |
| &nbsp; range vs the worked-example calculator (written by the desk's agent sessions: a regression, not the oracle) | 22 True |
| &nbsp; s. 113 statement due (received + 60 days), desk = oracle, with `received` the day each request was sent (2026-12-02) | 60/60 compared (0 not compared) |
| &nbsp; against the oracle (label's member and request, `received` = the day sent): every figure the statement prints and the dates that drive them (since 2.4), money to the cent; past the cutoff (38 cases) also service, P, U, NRD and every start option's date, reduction and annual and monthly amounts to the cent (2080 options) | 60 agree |
| Mailbox reconciliation | ok: 47 messages, 47 mapped |
| Queue reconciliation | ok: 41 in review, 41 waiting runs, strays [], orphans [] |
| Stalled cases (no step for 10 min) | ok: [] |
| Model calls (ok / all) | 47 / 47 |
| Model cost | 0.003325 USD, 0.005542 USD per 100 cases |

## Extraction error by field (errors / scored)

| Field | Errors |
|---|---|
| request_type | 0/60 (0.0%) |
| member_no | 0/60 (0.0%) |
| surname | 0/60 (0.0%) |
| date_of_birth | 2/60 (3.3%) |
| requested_retirement_date | 0/0 |
| termination_date | 0/60 (0.0%) |
| has_spouse | 0/0 |
| has_question | 0/0 |
| language | 11/60 (18.3%) |

## Cases that went the wrong way

- 0004 (term_confirmed, email): label clean, desk review; plan 9.12 (amended): not confirmed: the model notes: Relevé de fin de participation demandé pour une cessation d'emploi. (R86)
- 0014 (term_confirmed, email): label clean, desk review; plan 9.12 (amended): not confirmed: the model notes: Dernier jour de travail indiqué; demande de relevé de cessation (R86)
- 0015 (term_past_cutoff, email): label clean, desk review; plan 9.12 (amended): not confirmed: the model notes: Fin d'emploi signalée: 20 juillet 2026. (R86)
- 0022 (term_past_cutoff, email): label clean, desk review; plan 9.12 (amended): not confirmed: the model notes: Ma participation active a pris fin le 3 juin 2026, mon dernier jour d'emploi. (R86)
- 0024 (term_confirmed, email): label clean, desk review; the date of birth read (1976-02-08) is not written in the request as such; date of birth 1976-02-08 does not match the record (plan 8.3); plan 9.12 (amended): not confirmed: not as the record shows: date of birth (R79); plan 9.12 (amended): not confirmed: the model notes: Last day of employment stated as 15/10/2026. Date of birth provided as 02/08/1976. Language is French. (R86)
- 0053 (term_confirmed, email): label clean, desk review; plan 9.12 (amended): not confirmed: the model notes: Last day of work provided; message in French. (R86)
