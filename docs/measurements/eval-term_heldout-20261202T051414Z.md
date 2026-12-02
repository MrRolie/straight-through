# Measurement eval-term_heldout-20261202T051414Z

Split `term_heldout`, 60 requests, 52 s. No reviewer acted during the run. Every number below is counted from this run's cases, `docs/measurements/eval-term_heldout-20261202T051414Z.json`, and the cost ledger.

Version 2.4 (plan 9.12 as amended), tune: an older split scored by the amended rule from its truth fields.

**Run trusted**: every reconciliation passed and no case was lost, failed or stalled.

| Measure | Result |
|---|---|
| Straight-through (sent, no human touch) | 9/60 (15.0%) |
| &nbsp; by email | 6/52 through, 46 to review, 0 missed, 0 lost, 0 failed |
| &nbsp; by form | 3/8 through, 5 to review, 0 missed, 0 lost, 0 failed |
| Sent to review | 51/60 (85.0%) |
| of which the label says review was needed | 49/51 (96.1%) |
| Clean by the label but sent to review | 2 |
| Needed review by the label but went clean (missed) | 0 |
| Clean but wrong (missed review, oracle referral, or amount differs) | 0/9 (0.0%) |
| Failed / lost | 0 / 0 |
| Amounts compared with the oracle (label's member and start date) | 6 |
| &nbsp; match / differs / unverified | 6 / 0 / 0 |
| ITR s. 8503(3)(c)(ii), desk: checked / passed / failed | 8 / 8 / 0 |
| Act s. 72 at the four spread corners, desk: checked / passed / failed | 8 / 8 / 0; smallest margin 6740.5; rates of 2026-10 |
| Legal checks that could not run | 0 |
| Legal checks against the oracle (s. 8503; s. 72): pass/fail, dates, rates, money and values to the cent | 6 agree; 6 agree |
| Termination requests: to review / straight through (plan 9.12 as amended 2026-12-02) | 40 / 3 of 43 |
| &nbsp; truth: plan 9.12 as amended, at scoring, from the label's truth fields (tune) | 5 clean, 38 need a person |
| &nbsp; **needing a person but sent straight through (the headline)** | **0 of 38** |
| &nbsp; needing a person, routed to the reviewer | 38 of 38 |
| &nbsp; clean, straight through / to the reviewer | 3 / 2 of 5 |
| &nbsp; reasons on the clean ones sent to the reviewer | 1 not written in the request, 5 plan 9.12 (amended) lines, 2 the member asks / a question mark, 1 the stated last day 2026-05-09 differs from the plan's recor, 1 the value cannot be computed: the bond yields of 2026-04 are |
| &nbsp; straight through: sent / every printed figure equal to the oracle on the label's inputs / both calculators agreed at run time | 3 / 3 / 3 of 3 |
| &nbsp; the desk's run-time second calculator: ran / agreed / with a figure differing | 43 / 9 / 6 of 43 |
| Straight-through reconciliation (every termination sent with no reviewer carries its confirmations and both calculators' agreement) | ok: 3 routed clean, without the gate [], without the second calculator [] |
| &nbsp; stated last day flagged exactly when the record does not confirm it | 42/43 |
| &nbsp; transfer right as the label's rule says (s. 99, cutoff NRD - 10 years) | 43/43 |
| &nbsp; valued (a range computed) / refund right / s. 8517 limit inside the range | 14 / 0 / 8 |
| &nbsp; range vs the worked-example calculator (written by the desk's agent sessions: a regression, not the oracle) | 14 True |
| &nbsp; s. 113 statement due (received + 60 days), desk = oracle, with `received` the day each request was sent (2026-12-02) | 43/43 compared (0 not compared) |
| &nbsp; against the oracle (label's member and request, `received` = the day sent): every figure the statement prints and the dates that drive them (since 2.4), money to the cent; past the cutoff (28 cases) also service, P, U, NRD and every start option's date, reduction and annual and monthly amounts to the cent (1480 options) | 42 agree, 1 disagree |
| Mailbox reconciliation | ok: 87 messages, 87 mapped |
| Queue reconciliation | ok: 88 in review, 88 waiting runs, strays [], orphans [] |
| Stalled cases (no step for 10 min) | ok: [] |
| Model calls (ok / all) | 52 / 52 |
| Model cost | 0.003608 USD, 0.006014 USD per 100 cases |

## Extraction error by field (errors / scored)

| Field | Errors |
|---|---|
| request_type | 0/60 (0.0%) |
| member_no | 0/60 (0.0%) |
| surname | 0/60 (0.0%) |
| date_of_birth | 0/60 (0.0%) |
| requested_retirement_date | 0/8 (0.0%) |
| termination_date | 1/51 (2.0%) |
| has_spouse | 0/8 (0.0%) |
| has_question | 0/8 (0.0%) |
| language | 13/60 (21.7%) |

## Cases that went the wrong way

- 0006 (term_confirmed, email): label clean, desk review; the member asks: Please send me my termination statement.; plan 9.12 (amended): not confirmed: the member asks a question (R81)
- 0032 (term_confirmed, email): label clean, desk review; the last day of employment read (2026-05-09) is not written in the request as such; the member asks: Please send the statement I am entitled to.; the stated last day 2026-05-09 differs from the plan's record (2026-09-05); the value cannot be computed: the bond yields of 2026-04 are not yet published (SOP 3540.02); plan 9.12 (amended): not confirmed: the stated last day 2026-05-09 is not the old system's 2026-09-05 (R78); plan 9.12 (amended): not confirmed: the member asks a question (R81); plan 9.12 (amended): the separate calculator refers the case: R10: the stated termination date differs from the record's last day (2026-09-05); confirm with the employer (r. 6 s. 58(1)); plan 9.12 (amended): the separate calculator refers the case: value not computable: bond yields for 2026-04 are not published in the rates held
