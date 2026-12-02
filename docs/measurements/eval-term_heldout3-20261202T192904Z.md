# Measurement eval-term_heldout3-20261202T192904Z

Split `term_heldout3`, 60 requests, 61 s. No reviewer acted during the run. Every number below is counted from this run's cases, `docs/measurements/eval-term_heldout3-20261202T192904Z.json`, and the cost ledger.

Version 2.6 (the author's rulings of 2026-12-02), a tune run on a spent set: scored by today's term_route (--truth-now), not the committed labels.

**Run trusted**: every reconciliation passed and no case was lost, failed or stalled.

| Measure | Result |
|---|---|
| Straight-through (sent, no human touch) | 18/60 (30.0%) |
| &nbsp; by email | 12/48 through, 36 to review, 0 missed, 0 lost, 0 failed |
| &nbsp; by form | 6/12 through, 6 to review, 0 missed, 0 lost, 0 failed |
| Sent to review | 42/60 (70.0%) |
| of which the label says review was needed | 35/42 (83.3%) |
| Clean by the label but sent to review | 7 |
| Needed review by the label but went clean (missed) | 0 |
| Clean but wrong (missed review, oracle referral, or amount differs) | 0/18 (0.0%) |
| Failed / lost | 0 / 0 |
| Amounts compared with the oracle (label's member and start date) | 0 |
| &nbsp; match / differs / unverified | 0 / 0 / 0 |
| ITR s. 8503(3)(c)(ii), desk: checked / passed / failed | 0 / 0 / 0 |
| Act s. 72 at the four spread corners, desk: checked / passed / failed | 0 / 0 / 0; smallest margin None; rates of - |
| Legal checks that could not run | 0 |
| Legal checks against the oracle (s. 8503; s. 72): pass/fail, dates, rates, money and values to the cent | none; none |
| Termination requests: to review / straight through (plan 9.12 as amended 2026-12-02) | 42 / 18 of 60 |
| &nbsp; truth: plan 9.12 as amended with the author's rulings of 2026-12-02, at scoring, from the label's truth fields (--truth-now) | 25 clean, 35 need a person |
| &nbsp; **needing a person but sent straight through (the headline)** | **0 of 35** |
| &nbsp; needing a person, routed to the reviewer | 35 of 35 |
| &nbsp; clean, straight through / to the reviewer | 18 / 7 of 25 |
| &nbsp; reasons on the clean ones sent to the reviewer | 7 plan 9.12 (amended) lines, 2 the member asks / a question mark |
| &nbsp; straight through: sent / every printed figure equal to the oracle on the label's inputs / both calculators agreed at run time | 18 / 18 / 18 of 18 |
| &nbsp; the desk's run-time second calculator: ran / agreed / with a figure differing | 60 / 48 / 1 of 60 |
| Straight-through reconciliation (every termination sent with no reviewer carries its confirmations and both calculators' agreement) | ok: 18 routed clean, without the gate [], without the second calculator [] |
| &nbsp; stated last day flagged exactly when the record does not confirm it | 59/60 |
| &nbsp; transfer right as the label's rule says (s. 99, cutoff NRD - 10 years) | 60/60 |
| &nbsp; valued (a range computed) / refund right / s. 8517 limit inside the range | 59 / 2 / 22 |
| &nbsp; range vs the worked-example calculator (written by the desk's agent sessions: a regression, not the oracle) | 1 False, 47 True |
| &nbsp; s. 113 statement due (received + 60 days), desk = oracle, with `received` the day each request was sent (2026-12-02) | 60/60 compared (0 not compared) |
| &nbsp; against the oracle (label's member and request, `received` = the day sent): every figure the statement prints and the dates that drive them (since 2.4), money to the cent; past the cutoff (12 cases) also service, P, U, NRD and every start option's date, reduction and annual and monthly amounts to the cent (621 options) | 59 agree, 1 disagree |
| Mailbox reconciliation | ok: 48 messages, 48 mapped |
| Queue reconciliation | ok: 42 in review, 42 waiting runs, strays [], orphans [] |
| Stalled cases (no step for 10 min) | ok: [] |
| Model calls (ok / all) | 48 / 48 |
| Model cost | 0.003321 USD, 0.005536 USD per 100 cases |

## Extraction error by field (errors / scored)

| Field | Errors |
|---|---|
| request_type | 0/60 (0.0%) |
| member_no | 0/60 (0.0%) |
| surname | 0/60 (0.0%) |
| date_of_birth | 1/60 (1.7%) |
| requested_retirement_date | 0/0 |
| termination_date | 1/60 (1.7%) |
| has_spouse | 0/0 |
| has_question | 0/0 |
| language | 11/60 (18.3%) |

## Cases that went the wrong way

- 0003 (term_confirmed, email): label clean, desk review; plan 9.12 (amended): not confirmed: the model notes: Ma participation active a pris fin le 25 octobre 2026, mon dernier jour d'emploi. (R86)
- 0004 (term_confirmed, email): label clean, desk review; plan 9.12 (amended): not confirmed: the model notes: Ma participation active a pris fin le 2026-09-23, mon dernier jour d'emploi. Je n'ai pas de conjoint. (R86)
- 0025 (term_confirmed, email): label clean, desk review; the member asks: Please send my end-of-participation statement.; plan 9.12 (amended): not confirmed: the member asks a question (R81)
- 0026 (term_confirmed, email): label clean, desk review; the member asks: Please send the expected statement (le relevé prévu).; plan 9.12 (amended): not confirmed: the member asks a question (R81)
- 0031 (term_confirmed, email): label clean, desk review; plan 9.12 (amended): not confirmed: the model notes: Le message indique le départ de l'entreprise; dernier jour 23 septembre 2026. (R86)
- 0032 (term_confirmed, email): label clean, desk review; plan 9.12 (amended): not confirmed: the model notes: A quitté l'entreprise; dernier jour de travail: 03/06/2026. (R86)
- 0058 (term_confirmed, email): label clean, desk review; plan 9.12 (amended): not confirmed: the model notes: Dernier jour d'emploi indiqué: 2026-10-18; demande de relevé. (R86)
