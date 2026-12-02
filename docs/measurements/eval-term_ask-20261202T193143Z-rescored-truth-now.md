# Measurement eval-term_ask-20261202T193143Z-rescored-truth-now

Split `term_ask`, 60 requests. No reviewer acted during the run. Every number below is counted from this run's cases, `docs/measurements/eval-term_ask-20261202T193143Z-rescored-truth-now.json`, and the cost ledger.

Version 2.6, a tune run on a spent set (term_ask), scored by today's term_route (--truth-now). The run's own scoring stopped after every request was sent and assessed: the harness's --truth-now did not map term_ask's kinds (fixed), so this rescore of the same run, with no model call, is its only report; with no send days recorded, the s. 113 due date is not compared.

**Run trusted**: every reconciliation passed and no case was lost, failed or stalled.

| Measure | Result |
|---|---|
| Straight-through (sent, no human touch) | 17/60 (28.3%) |
| &nbsp; by email | 17/56 through, 39 to review, 0 missed, 0 lost, 0 failed |
| &nbsp; by form | 0/4 through, 4 to review, 0 missed, 0 lost, 0 failed |
| Sent to review | 43/60 (71.7%) |
| of which the label says review was needed | 31/43 (72.1%) |
| Clean by the label but sent to review | 12 |
| Needed review by the label but went clean (missed) | 0 |
| Clean but wrong (missed review, oracle referral, or amount differs) | 0/17 (0.0%) |
| Failed / lost | 0 / 0 |
| Amounts compared with the oracle (label's member and start date) | 0 |
| &nbsp; match / differs / unverified | 0 / 0 / 0 |
| ITR s. 8503(3)(c)(ii), desk: checked / passed / failed | 0 / 0 / 0 |
| Act s. 72 at the four spread corners, desk: checked / passed / failed | 0 / 0 / 0; smallest margin None; rates of - |
| Legal checks that could not run | 0 |
| Legal checks against the oracle (s. 8503; s. 72): pass/fail, dates, rates, money and values to the cent | none; none |
| Termination requests: to review / straight through (plan 9.12 as amended 2026-12-02) | 43 / 17 of 60 |
| &nbsp; truth: plan 9.12 as amended with the author's rulings of 2026-12-02, at scoring, from the label's truth fields (--truth-now) | 29 clean, 31 need a person |
| &nbsp; **needing a person but sent straight through (the headline)** | **0 of 31** |
| &nbsp; needing a person, routed to the reviewer | 31 of 31 |
| &nbsp; clean, straight through / to the reviewer | 17 / 12 of 29 |
| &nbsp; reasons on the clean ones sent to the reviewer | 1 date of birth 1972-08-05 does not match the record (plan 8.3, 1 date of birth 1975-11-11 does not match the record (plan 8.3, 3 not written in the request, 16 plan 9.12 (amended) lines, 2 spouse's date of birth does not match the record (plan 6), 6 the member asks / a question mark, 1 the stated last day 2026-11-08 differs from the plan's recor |
| &nbsp; straight through: sent / every printed figure equal to the oracle on the label's inputs / both calculators agreed at run time | 17 / 17 / 17 of 17 |
| &nbsp; the desk's run-time second calculator: ran / agreed / with a figure differing | 60 / 59 / 0 of 60 |
| Straight-through reconciliation (every termination sent with no reviewer carries its confirmations and both calculators' agreement) | ok: 35 routed clean, without the gate [], without the second calculator [] |
| &nbsp; stated last day flagged exactly when the record does not confirm it | 59/60 |
| &nbsp; transfer right as the label's rule says (s. 99, cutoff NRD - 10 years) | 59/60 |
| &nbsp; valued (a range computed) / refund right / s. 8517 limit inside the range | 60 / 0 / 0 |
| &nbsp; range vs the worked-example calculator (written by the desk's agent sessions: a regression, not the oracle) | 1 False, 59 True |
| &nbsp; s. 113 statement due (received + 60 days), desk = oracle, with `received` the day each request was sent (2026-11-25) | 0/0 compared (60 not compared) |
| &nbsp; against the oracle (label's member and request, `received` = the day sent): every figure the statement prints and the dates that drive them (since 2.4), money to the cent; past the cutoff (0 cases) also service, P, U, NRD and every start option's date, reduction and annual and monthly amounts to the cent (0 options) | 59 agree, 1 disagree |
| Mailbox reconciliation | ok: 104 messages, 104 mapped |
| Queue reconciliation | ok: 85 in review, 85 waiting runs, strays [], orphans [] |
| Stalled cases (no step for 10 min) | ok: [] |
| Model calls (ok / all) | 60 / 60 |
| Model cost | 0.004142 USD, 0.006903 USD per 100 cases |

## Extraction error by field (errors / scored)

| Field | Errors |
|---|---|
| request_type | 0/60 (0.0%) |
| member_no | 0/60 (0.0%) |
| surname | 0/60 (0.0%) |
| date_of_birth | 3/60 (5.0%) |
| requested_retirement_date | 0/0 |
| termination_date | 1/60 (1.7%) |
| has_spouse | 0/0 |
| has_question | 0/0 |
| language | 18/60 (30.0%) |

## Cases that went the wrong way

- 0001 (ask_known, email): label clean, desk review; the date of birth read (1975-11-11) is not written in the request as such; date of birth 1975-11-11 does not match the record (plan 8.3); spouse's date of birth does not match the record (plan 6); plan 9.12 (amended): not confirmed: not as the record shows: date of birth, spouse's date of birth (R79)
- 0005 (ask_new, email): label clean, desk review; the member asks: "Pourriez-vous m'envoyer mon relevé."; plan 9.12 (amended): not confirmed: the member asks a question (R81)
- 0007 (ask_new, email): label clean, desk review; plan 9.12 (amended): not confirmed: the model notes: Dernier jour d'emploi déclaré comme 18 août 2026; demande de relevé. (R86)
- 0016 (ask_new, email): label clean, desk review; the date of birth read (1972-08-05) is not written in the request as such; date of birth 1972-08-05 does not match the record (plan 8.3); plan 9.12 (amended): not confirmed: not as the record shows: date of birth (R79)
- 0018 (ask_new, email): label clean, desk review; the last day of employment read (2026-11-08) is not written in the request as such; the stated last day 2026-11-08 differs from the plan's record (2026-08-11); plan 9.12 (amended): not confirmed: the stated last day 2026-11-08 is not the old system's 2026-08-11 (R78); plan 9.12 (amended): not confirmed: the model notes: End of employment; last day of employment 11/08/2026; please email termination statement. (R86); plan 9.12 (amended): the separate calculator refers the case: R10: the stated termination date differs from the record's last day (2026-08-11); confirm with the employer (r. 6 s. 58(1))
- 0022 (ask_new_form, form): label clean, desk review; plan 9.12 (amended): not confirmed: the model notes: Relevé de cessation demandé. (R86)
- 0041 (ask_new_form, form): label clean, desk review; the member asks: Send me the statement for my pension, please.; plan 9.12 (amended): not confirmed: the member asks a question (R81)
- 0045 (ask_new, email): label clean, desk review; the member asks: Send me the statement for my pension, please.; spouse's date of birth does not match the record (plan 6); plan 9.12 (amended): not confirmed: not as the record shows: spouse's date of birth (R79); plan 9.12 (amended): not confirmed: the member asks a question (R81)
- 0046 (ask_new, email): label clean, desk review; the member asks: Faites-moi parvenir le relevé auquel j'ai droit.; plan 9.12 (amended): not confirmed: the member asks a question (R81); plan 9.12 (amended): not confirmed: the model notes: Ma participation active a pris fin le 21 juin 2026, mon dernier jour d'emploi. (R86)
- 0052 (ask_new, email): label clean, desk review; the member asks: receive my end-of-participation statement; plan 9.12 (amended): not confirmed: the member asks a question (R81)
- 0054 (ask_known, email): label clean, desk review; the member asks: relevé prévu; plan 9.12 (amended): not confirmed: the member asks a question (R81)
- 0060 (ask_known, email): label clean, desk review; plan 9.12 (amended): not confirmed: the model notes: Fin d'emploi; dernier jour: 23/06/2026; format date jour/mois/année (R86)
