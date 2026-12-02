# Measurement eval-term_heldout4-20261202T203915Z

Split `term_heldout4`, 60 requests, 60 s. No reviewer acted during the run. Every number below is counted from this run's cases, `docs/measurements/eval-term_heldout4-20261202T203915Z.json`, and the cost ledger.

Version 2.6 after fix round 1 (commit 4e2ff10), the desk in force: cases past the cutoff held until the author approves R88 and R89 (PAST_CUTOFF_STRAIGHT_THROUGH_R88 off), the register read again before every mailing. A regression on a spent set (term_heldout4 was run once, held out, at 194333Z), on a fresh desk database; the model's readings are its own, not 194333Z's.

**Run NOT TRUSTED**: see the reconciliation lines below.

| Measure | Result |
|---|---|
| Straight-through (sent, no human touch) | 0/60 (0.0%) |
| &nbsp; by email | 0/47 through, 37 to review, 0 missed, 0 lost, 10 failed |
| &nbsp; by form | 0/13 through, 9 to review, 0 missed, 0 lost, 4 failed |
| Sent to review | 46/60 (76.7%) |
| of which the label says review was needed | 35/46 (76.1%) |
| Clean by the label but sent to review | 11 |
| Needed review by the label but went clean (missed) | 0 |
| Clean but wrong (missed review, oracle referral, or amount differs) | 0/14 (0.0%) |
| Failed / lost | 14 / 0 |
| Amounts compared with the oracle (label's member and start date) | 0 |
| &nbsp; match / differs / unverified | 0 / 0 / 0 |
| ITR s. 8503(3)(c)(ii), desk: checked / passed / failed | 0 / 0 / 0 |
| Act s. 72 at the four spread corners, desk: checked / passed / failed | 0 / 0 / 0; smallest margin None; rates of - |
| Legal checks that could not run | 0 |
| Legal checks against the oracle (s. 8503; s. 72): pass/fail, dates, rates, money and values to the cent | none; none |
| Termination requests: to review / straight through (plan 9.12 as amended 2026-12-02) | 46 / 14 of 60 |
| &nbsp; truth: the split's committed label | 25 clean, 35 need a person |
| &nbsp; **needing a person but sent straight through (the headline)** | **0 of 35** |
| &nbsp; needing a person, routed to the reviewer | 35 of 35 |
| &nbsp; clean, straight through / to the reviewer | 14 / 11 of 25 |
| &nbsp; reasons on the clean ones sent to the reviewer | 9 past the transfer cutoff: the s. 66 answer rests on the valu, 5 plan 9.12 (amended) lines |
| &nbsp; straight through: sent / every printed figure equal to the oracle on the label's inputs / both calculators agreed at run time | 0 / 14 / 14 of 14 |
| &nbsp; the desk's run-time second calculator: ran / agreed / with a figure differing | 60 / 54 / 0 of 60 |
| Straight-through reconciliation (every termination sent with no reviewer carries its confirmations and both calculators' agreement) | ok: 14 routed clean, without the gate [], without the second calculator [] |
| &nbsp; stated last day flagged exactly when the record does not confirm it | 60/60 |
| &nbsp; transfer right as the label's rule says (s. 99, cutoff NRD - 10 years) | 60/60 |
| &nbsp; valued (a range computed) / refund right / s. 8517 limit inside the range | 59 / 0 / 13 |
| &nbsp; range vs the worked-example calculator (written by the desk's agent sessions: a regression, not the oracle) | 22 True |
| &nbsp; s. 113 statement due (received + 60 days), desk = oracle, with `received` the day each request was sent (2026-12-02) | 60/60 compared (0 not compared) |
| &nbsp; against the oracle (label's member and request, `received` = the day sent): every figure the statement prints and the dates that drive them (since 2.4), money to the cent; past the cutoff (38 cases) also service, P, U, NRD and every start option's date, reduction and annual and monthly amounts to the cent (2080 options) | 60 agree |
| Mailbox reconciliation | ok: 47 messages, 47 mapped |
| Queue reconciliation | ok: 46 in review, 46 waiting runs, strays [], orphans [] |
| Stalled cases (no step for 10 min) | ok: [] |
| Model calls (ok / all) | 47 / 47 |
| Model cost | 0.003337 USD, 0.005562 USD per 100 cases |

## Extraction error by field (errors / scored)

| Field | Errors |
|---|---|
| request_type | 0/60 (0.0%) |
| member_no | 0/60 (0.0%) |
| surname | 1/60 (1.7%) |
| date_of_birth | 1/60 (1.7%) |
| requested_retirement_date | 0/0 |
| termination_date | 0/60 (0.0%) |
| has_spouse | 0/0 |
| has_question | 0/0 |
| language | 10/60 (16.7%) |

## Cases that went the wrong way

- 0002 (term_past_cutoff, email): label clean, desk review; past the transfer cutoff: the s. 66 answer rests on the value's basis (Reading R88) and the 58(2) line on Reading R89, neither yet approved by the author: the reviewer confirms both (PAST_CUTOFF_STRAIGHT_THROUGH_R88 off)
- 0004 (term_confirmed, email): label clean, desk review; plan 9.12 (amended): not confirmed: the model notes: La demande concerne une cessation d'emploi et un relevé de fin de participation; dernière journée: 05/11/2026; date de naissance du participant au format French; conjointe nom et date de naissance fou (R86)
- 0012 (term_past_cutoff, email): label clean, desk review; past the transfer cutoff: the s. 66 answer rests on the value's basis (Reading R88) and the 58(2) line on Reading R89, neither yet approved by the author: the reviewer confirms both (PAST_CUTOFF_STRAIGHT_THROUGH_R88 off)
- 0013 (term_past_cutoff_form, form): label clean, desk review; past the transfer cutoff: the s. 66 answer rests on the value's basis (Reading R88) and the 58(2) line on Reading R89, neither yet approved by the author: the reviewer confirms both (PAST_CUTOFF_STRAIGHT_THROUGH_R88 off)
- 0015 (term_past_cutoff, email): label clean, desk review; past the transfer cutoff: the s. 66 answer rests on the value's basis (Reading R88) and the 58(2) line on Reading R89, neither yet approved by the author: the reviewer confirms both (PAST_CUTOFF_STRAIGHT_THROUGH_R88 off); plan 9.12 (amended): not confirmed: the model notes: Ma participation active a pris fin le 20 juillet 2026, mon dernier jour d'emploi. (R86)
- 0022 (term_past_cutoff, email): label clean, desk review; past the transfer cutoff: the s. 66 answer rests on the value's basis (Reading R88) and the 58(2) line on Reading R89, neither yet approved by the author: the reviewer confirms both (PAST_CUTOFF_STRAIGHT_THROUGH_R88 off); plan 9.12 (amended): not confirmed: the model notes: Ma participation active a pris fin le 3 juin 2026, mon dernier jour d'emploi. Veuillez m'envoyer mon relevé de fin de participation. (R86)
- 0024 (term_confirmed, email): label clean, desk review; plan 9.12 (amended): not confirmed: the model notes: Dernier jour d'emploi précisé comme 15/10/2026. Relevé de fin de participation demandé. (R86)
- 0049 (term_past_cutoff, email): label clean, desk review; past the transfer cutoff: the s. 66 answer rests on the value's basis (Reading R88) and the 58(2) line on Reading R89, neither yet approved by the author: the reviewer confirms both (PAST_CUTOFF_STRAIGHT_THROUGH_R88 off); plan 9.12 (amended): not confirmed: the model notes: Client a quitté son emploi; dernier jour: 2026-10-08; demande le relevé de cessation. (R86)
- 0055 (term_past_cutoff_form, form): label clean, desk review; past the transfer cutoff: the s. 66 answer rests on the value's basis (Reading R88) and the 58(2) line on Reading R89, neither yet approved by the author: the reviewer confirms both (PAST_CUTOFF_STRAIGHT_THROUGH_R88 off)
- 0057 (term_past_cutoff, email): label clean, desk review; past the transfer cutoff: the s. 66 answer rests on the value's basis (Reading R88) and the 58(2) line on Reading R89, neither yet approved by the author: the reviewer confirms both (PAST_CUTOFF_STRAIGHT_THROUGH_R88 off)
- 0060 (term_past_cutoff, email): label clean, desk review; past the transfer cutoff: the s. 66 answer rests on the value's basis (Reading R88) and the 58(2) line on Reading R89, neither yet approved by the author: the reviewer confirms both (PAST_CUTOFF_STRAIGHT_THROUGH_R88 off)
- 0007 (term_confirmed, email): label clean, desk clean; failed: Prepare mail: invalid syntax
- 0008 (term_form, form): label clean, desk clean; failed: Prepare mail: invalid syntax
- 0014 (term_confirmed, email): label clean, desk clean; failed: Prepare mail: invalid syntax
- 0020 (term_form, form): label clean, desk clean; failed: Prepare mail: invalid syntax
- 0023 (term_confirmed, email): label clean, desk clean; failed: Prepare mail: invalid syntax
- 0029 (term_confirmed, email): label clean, desk clean; failed: Prepare mail: invalid syntax
- 0031 (term_confirmed, email): label clean, desk clean; failed: Prepare mail: invalid syntax
- 0033 (term_confirmed, email): label clean, desk clean; failed: Prepare mail: invalid syntax
- 0040 (term_form, form): label clean, desk clean; failed: Prepare mail: invalid syntax
- 0042 (term_form, form): label clean, desk clean; failed: Prepare mail: invalid syntax
- 0045 (term_confirmed, email): label clean, desk clean; failed: Prepare mail: invalid syntax
- 0053 (term_confirmed, email): label clean, desk clean; failed: Prepare mail: invalid syntax
- 0054 (term_confirmed, email): label clean, desk clean; failed: Prepare mail: invalid syntax
- 0059 (term_confirmed, email): label clean, desk clean; failed: Prepare mail: invalid syntax
