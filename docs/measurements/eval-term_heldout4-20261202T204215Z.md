# Measurement eval-term_heldout4-20261202T204215Z

Split `term_heldout4`, 60 requests, 59 s. No reviewer acted during the run. Every number below is counted from this run's cases, `docs/measurements/eval-term_heldout4-20261202T204215Z.json`, and the cost ledger.

Version 2.6 after fix round 1, the desk in force: cases past the cutoff held until the author approves R88 and R89 (PAST_CUTOFF_STRAIGHT_THROUGH_R88 off), the register read again before every mailing (its n8n expression fixed after 203915Z failed every mailing). A regression on a spent set (term_heldout4 was run once, held out, at 194333Z), on a fresh desk database; the model's readings are its own.

**Run trusted**: every reconciliation passed and no case was lost, failed or stalled.

| Measure | Result |
|---|---|
| Straight-through (sent, no human touch) | 10/60 (16.7%) |
| &nbsp; by email | 6/47 through, 41 to review, 0 missed, 0 lost, 0 failed |
| &nbsp; by form | 4/13 through, 9 to review, 0 missed, 0 lost, 0 failed |
| Sent to review | 50/60 (83.3%) |
| of which the label says review was needed | 35/50 (70.0%) |
| Clean by the label but sent to review | 15 |
| Needed review by the label but went clean (missed) | 0 |
| Clean but wrong (missed review, oracle referral, or amount differs) | 0/10 (0.0%) |
| Failed / lost | 0 / 0 |
| Amounts compared with the oracle (label's member and start date) | 0 |
| &nbsp; match / differs / unverified | 0 / 0 / 0 |
| ITR s. 8503(3)(c)(ii), desk: checked / passed / failed | 0 / 0 / 0 |
| Act s. 72 at the four spread corners, desk: checked / passed / failed | 0 / 0 / 0; smallest margin None; rates of - |
| Legal checks that could not run | 0 |
| Legal checks against the oracle (s. 8503; s. 72): pass/fail, dates, rates, money and values to the cent | none; none |
| Termination requests: to review / straight through (plan 9.12 as amended 2026-12-02) | 50 / 10 of 60 |
| &nbsp; truth: the split's committed label | 25 clean, 35 need a person |
| &nbsp; **needing a person but sent straight through (the headline)** | **0 of 35** |
| &nbsp; needing a person, routed to the reviewer | 35 of 35 |
| &nbsp; clean, straight through / to the reviewer | 10 / 15 of 25 |
| &nbsp; reasons on the clean ones sent to the reviewer | 9 past the transfer cutoff: the s. 66 answer rests on the valu, 7 plan 9.12 (amended) lines |
| &nbsp; straight through: sent / every printed figure equal to the oracle on the label's inputs / both calculators agreed at run time | 10 / 10 / 10 of 10 |
| &nbsp; the desk's run-time second calculator: ran / agreed / with a figure differing | 60 / 54 / 0 of 60 |
| Straight-through reconciliation (every termination sent with no reviewer carries its confirmations and both calculators' agreement) | ok: 10 routed clean, without the gate [], without the second calculator [] |
| &nbsp; stated last day flagged exactly when the record does not confirm it | 60/60 |
| &nbsp; transfer right as the label's rule says (s. 99, cutoff NRD - 10 years) | 60/60 |
| &nbsp; valued (a range computed) / refund right / s. 8517 limit inside the range | 59 / 0 / 13 |
| &nbsp; range vs the worked-example calculator (written by the desk's agent sessions: a regression, not the oracle) | 22 True |
| &nbsp; s. 113 statement due (received + 60 days), desk = oracle, with `received` the day each request was sent (2026-12-02) | 60/60 compared (0 not compared) |
| &nbsp; against the oracle (label's member and request, `received` = the day sent): every figure the statement prints and the dates that drive them (since 2.4), money to the cent; past the cutoff (38 cases) also service, P, U, NRD and every start option's date, reduction and annual and monthly amounts to the cent (2080 options) | 60 agree |
| Mailbox reconciliation | ok: 47 messages, 47 mapped |
| Queue reconciliation | ok: 50 in review, 50 waiting runs, strays [], orphans [] |
| Stalled cases (no step for 10 min) | ok: [] |
| Model calls (ok / all) | 47 / 47 |
| Model cost | 0.003291 USD, 0.005486 USD per 100 cases |

## Extraction error by field (errors / scored)

| Field | Errors |
|---|---|
| request_type | 0/60 (0.0%) |
| member_no | 0/60 (0.0%) |
| surname | 0/60 (0.0%) |
| date_of_birth | 0/60 (0.0%) |
| requested_retirement_date | 0/0 |
| termination_date | 0/60 (0.0%) |
| has_spouse | 0/0 |
| has_question | 0/0 |
| language | 10/60 (16.7%) |

## Cases that went the wrong way

- 0002 (term_past_cutoff, email): label clean, desk review; past the transfer cutoff: the s. 66 answer rests on the value's basis (Reading R88) and the 58(2) line on Reading R89, neither yet approved by the author: the reviewer confirms both (PAST_CUTOFF_STRAIGHT_THROUGH_R88 off)
- 0012 (term_past_cutoff, email): label clean, desk review; past the transfer cutoff: the s. 66 answer rests on the value's basis (Reading R88) and the 58(2) line on Reading R89, neither yet approved by the author: the reviewer confirms both (PAST_CUTOFF_STRAIGHT_THROUGH_R88 off)
- 0013 (term_past_cutoff_form, form): label clean, desk review; past the transfer cutoff: the s. 66 answer rests on the value's basis (Reading R88) and the 58(2) line on Reading R89, neither yet approved by the author: the reviewer confirms both (PAST_CUTOFF_STRAIGHT_THROUGH_R88 off)
- 0015 (term_past_cutoff, email): label clean, desk review; past the transfer cutoff: the s. 66 answer rests on the value's basis (Reading R88) and the 58(2) line on Reading R89, neither yet approved by the author: the reviewer confirms both (PAST_CUTOFF_STRAIGHT_THROUGH_R88 off)
- 0022 (term_past_cutoff, email): label clean, desk review; past the transfer cutoff: the s. 66 answer rests on the value's basis (Reading R88) and the 58(2) line on Reading R89, neither yet approved by the author: the reviewer confirms both (PAST_CUTOFF_STRAIGHT_THROUGH_R88 off)
- 0023 (term_confirmed, email): label clean, desk review; plan 9.12 (amended): not confirmed: the model notes: Terminated; spouse information provided (R86)
- 0029 (term_confirmed, email): label clean, desk review; plan 9.12 (amended): not confirmed: the model notes: No de participant fourni; not needed beyond. (R86)
- 0033 (term_confirmed, email): label clean, desk review; plan 9.12 (amended): not confirmed: the model notes: No de participant et date de naissance fournis; fin d'emploi le 18 novembre 2026. (R86)
- 0045 (term_confirmed, email): label clean, desk review; plan 9.12 (amended): not confirmed: the model notes: The user states last day of work was October 9, 2026. (R86)
- 0049 (term_past_cutoff, email): label clean, desk review; past the transfer cutoff: the s. 66 answer rests on the value's basis (Reading R88) and the 58(2) line on Reading R89, neither yet approved by the author: the reviewer confirms both (PAST_CUTOFF_STRAIGHT_THROUGH_R88 off); plan 9.12 (amended): not confirmed: the model notes: Quitted employment; last working day 2026-10-08; asking for cessation statement (R86)
- 0054 (term_confirmed, email): label clean, desk review; plan 9.12 (amended): not confirmed: the model notes: The user is terminating employment and requested the statement; spouse information provided. Date of birth format in input for spouse is DD/MM/YYYY; converted to 1980-12-24. (R86)
- 0055 (term_past_cutoff_form, form): label clean, desk review; past the transfer cutoff: the s. 66 answer rests on the value's basis (Reading R88) and the 58(2) line on Reading R89, neither yet approved by the author: the reviewer confirms both (PAST_CUTOFF_STRAIGHT_THROUGH_R88 off)
- 0057 (term_past_cutoff, email): label clean, desk review; past the transfer cutoff: the s. 66 answer rests on the value's basis (Reading R88) and the 58(2) line on Reading R89, neither yet approved by the author: the reviewer confirms both (PAST_CUTOFF_STRAIGHT_THROUGH_R88 off)
- 0059 (term_confirmed, email): label clean, desk review; plan 9.12 (amended): not confirmed: the model notes: last day of employment with Ferronnerie Val-Brume was October 18, 2026 (R86)
- 0060 (term_past_cutoff, email): label clean, desk review; past the transfer cutoff: the s. 66 answer rests on the value's basis (Reading R88) and the 58(2) line on Reading R89, neither yet approved by the author: the reviewer confirms both (PAST_CUTOFF_STRAIGHT_THROUGH_R88 off)
