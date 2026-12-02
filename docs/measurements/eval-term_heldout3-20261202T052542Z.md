# Measurement eval-term_heldout3-20261202T052542Z

Split `term_heldout3`, 60 requests, 69 s. No reviewer acted during the run. Every number below is counted from this run's cases, `docs/measurements/eval-term_heldout3-20261202T052542Z.json`, and the cost ledger.

Version 2.4 (plan 9.12 as amended 2026-12-02): held out, generated after the freeze commit, run once.

**Run trusted**: every reconciliation passed and no case was lost, failed or stalled.

| Measure | Result |
|---|---|
| Straight-through (sent, no human touch) | 8/60 (13.3%) |
| &nbsp; by email | 5/48 through, 43 to review, 0 missed, 0 lost, 0 failed |
| &nbsp; by form | 3/12 through, 9 to review, 0 missed, 0 lost, 0 failed |
| Sent to review | 52/60 (86.7%) |
| of which the label says review was needed | 47/52 (90.4%) |
| Clean by the label but sent to review | 5 |
| Needed review by the label but went clean (missed) | 0 |
| Clean but wrong (missed review, oracle referral, or amount differs) | 0/8 (0.0%) |
| Failed / lost | 0 / 0 |
| Amounts compared with the oracle (label's member and start date) | 0 |
| &nbsp; match / differs / unverified | 0 / 0 / 0 |
| ITR s. 8503(3)(c)(ii), desk: checked / passed / failed | 0 / 0 / 0 |
| Act s. 72 at the four spread corners, desk: checked / passed / failed | 0 / 0 / 0; smallest margin None; rates of - |
| Legal checks that could not run | 0 |
| Legal checks against the oracle (s. 8503; s. 72): pass/fail, dates, rates, money and values to the cent | none; none |
| Termination requests: to review / straight through (plan 9.12 as amended 2026-12-02) | 52 / 8 of 60 |
| &nbsp; truth: the split's committed label | 13 clean, 47 need a person |
| &nbsp; **needing a person but sent straight through (the headline)** | **0 of 47** |
| &nbsp; needing a person, routed to the reviewer | 47 of 47 |
| &nbsp; clean, straight through / to the reviewer | 8 / 5 of 13 |
| &nbsp; reasons on the clean ones sent to the reviewer | 5 plan 9.12 (amended) lines, 5 the member asks / a question mark |
| &nbsp; straight through: sent / every printed figure equal to the oracle on the label's inputs / both calculators agreed at run time | 8 / 8 / 8 of 8 |
| &nbsp; the desk's run-time second calculator: ran / agreed / with a figure differing | 60 / 40 / 1 of 60 |
| Straight-through reconciliation (every termination sent with no reviewer carries its confirmations and both calculators' agreement) | ok: 14 routed clean, without the gate [], without the second calculator [] |
| &nbsp; stated last day flagged exactly when the record does not confirm it | 59/60 |
| &nbsp; transfer right as the label's rule says (s. 99, cutoff NRD - 10 years) | 60/60 |
| &nbsp; valued (a range computed) / refund right / s. 8517 limit inside the range | 47 / 2 / 22 |
| &nbsp; range vs the worked-example calculator (written by the desk's agent sessions: a regression, not the oracle) | 1 False, 46 True |
| &nbsp; s. 113 statement due (received + 60 days), desk = oracle, with `received` the day each request was sent (2026-12-02) | 60/60 compared (0 not compared) |
| &nbsp; against the oracle (label's member and request, `received` = the day sent): every figure the statement prints and the dates that drive them (since 2.4), money to the cent; past the cutoff (12 cases) also service, P, U, NRD and every start option's date, reduction and annual and monthly amounts to the cent (621 options) | 58 agree, 2 disagree |
| Mailbox reconciliation | ok: 231 messages, 231 mapped |
| Queue reconciliation | ok: 227 in review, 227 waiting runs, strays [], orphans [] |
| Stalled cases (no step for 10 min) | ok: [] |
| Model calls (ok / all) | 48 / 48 |
| Model cost | 0.003283 USD, 0.005471 USD per 100 cases |

## Extraction error by field (errors / scored)

| Field | Errors |
|---|---|
| request_type | 0/60 (0.0%) |
| member_no | 0/60 (0.0%) |
| surname | 0/60 (0.0%) |
| date_of_birth | 2/60 (3.3%) |
| requested_retirement_date | 0/0 |
| termination_date | 2/60 (3.3%) |
| has_spouse | 0/0 |
| has_question | 0/0 |
| language | 12/60 (20.0%) |

## Cases that went the wrong way

- 0032 (term_confirmed, email): label clean, desk review; the member asks: Veuillez m'envoyer mon relevé de fin de participation.; plan 9.12 (amended): not confirmed: the member asks a question (R81)
- 0038 (term_confirmed, email): label clean, desk review; the member asks: Veuillez m'envoyer mon relevé de fin de participation.; plan 9.12 (amended): not confirmed: the member asks a question (R81)
- 0055 (term_confirmed, email): label clean, desk review; the member asks: Please send the statement I am entitled to.; plan 9.12 (amended): not confirmed: the member asks a question (R81)
- 0056 (term_confirmed, email): label clean, desk review; the member asks: Please send me my termination statement.; plan 9.12 (amended): not confirmed: the member asks a question (R81)
- 0059 (term_confirmed, email): label clean, desk review; the member asks: envoyer le relevé prévu; plan 9.12 (amended): not confirmed: the member asks a question (R81)
