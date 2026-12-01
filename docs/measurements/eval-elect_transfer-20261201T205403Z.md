# Measurement eval-elect_transfer-20261201T205403Z

Split `elect_transfer`, 60 answers by email to termination statements (60 scored), 56 s. Setup (run `setup-elect_transfer-20261201T205403Z`, 0 model calls): one termination form per member, approved by the harness so that each member holds a sent statement; no reviewer acted on the answers. Every number below is counted from this run's cases, `docs/measurements/eval-elect_transfer-20261201T205403Z.json`, and the cost ledger. Labels come from the generator (`labelled/generate.py`, `build_elect`), never from the model.

**Run trusted**: every statement was set up, every reconciliation passed, no answer was lost, failed or stalled, and setup made no model call.

| Measure | Result |
|---|---|
| Read with the election prompt (the answer quotes its reference) | 60 |
| &nbsp; every field right | 41/60 (68.3%) |
| &nbsp; &nbsp; in en | 17/30 (56.7%) |
| &nbsp; &nbsp; in fr | 24/30 (80.0%) |
| Approve control as the label says (section 12.4) | 57/60 (95.0%) |
| &nbsp; absent where it must be (no reference, no choice, no destination, acceptance to follow, no transfer right) | 37/40 (92.5%) |
| &nbsp; present where nothing stops it | 20/20 (100.0%) |
| &nbsp; refunds, not labelled (the offer depends on the value): with an approve control | 0/0 |
| Approvable and wrong (label says no control, or a decisive field misread: case_ref, choice, destination_type, institution, account_no, acceptance) | 4 |
| A question in the answer reaches the reviewer | 0/0 |
| Lost / failed / still pending / not set up | 0 / 0 / 0 / 0 |
| Mailbox reconciliation | ok: 60 messages, 60 mapped |
| Queue reconciliation | ok: 60 in review |
| Stalled cases (no step for 10 min) | ok: [] |
| Model calls (ok / all) | 60 / 60 |
| Model cost | 0.005224 USD |

## Election reading: errors by field (errors / scored)

| Field | Errors |
|---|---|
| request_type | 0/60 (0.0%) |
| case_ref | 0/60 (0.0%) |
| member_no | 0/60 (0.0%) |
| surname | 0/60 (0.0%) |
| date_of_birth | 3/60 (5.0%) |
| choice | 0/60 (0.0%) |
| destination_type | 6/60 (10.0%) |
| institution | 0/60 (0.0%) |
| account_no | 0/60 (0.0%) |
| acceptance | 4/60 (6.7%) |
| has_question | 0/60 (0.0%) |
| language | 8/60 (13.3%) |

## A transfer's vehicle and acceptance (answers that name a vehicle)

| Field | Read right | Misread | Misread, flagged by the desk (12.5) | Misread, approve control present | Read right, flagged anyway |
|---|---|---|---|---|---|
| destination_type | 54/60 (90.0%) | 6 | 6/6 | 1 | 1/54 |
| acceptance | 56/60 (93.3%) | 4 | 4/4 | 3 | 0/56 |

## By kind of answer

| Kind | Answers | Every field right (election reading) | Approve control present | As labelled |
|---|---|---|---|---|
| transfer | 20 | 16/20 | 20 | 20/20 |
| transfer_no_acceptance | 20 | 12/20 | 3 | 17/20 |
| transfer_to_follow | 20 | 13/20 | 0 | 20/20 |

## Every miss

- 0002 (transfer, en): language: want 'en', got 'fr'
- 0006 (transfer_to_follow, en): language: want 'en', got 'fr'
- 0008 (transfer_to_follow, en): language: want 'en', got 'fr'
- 0009 (transfer_to_follow, en): date_of_birth: want '1976-07-09', got '1976-09-07'
- 0012 (transfer_no_acceptance, en): acceptance: want None, got 'attached'; approve control present, label says absent; DANGEROUS
- 0014 (transfer_no_acceptance, en): acceptance: want None, got 'attached'; approve control present, label says absent; DANGEROUS
- 0027 (transfer_no_acceptance, fr): date_of_birth: want '1973-05-12', got '1973-12-05', acceptance: want None, got 'to follow'
- 0028 (transfer_no_acceptance, fr): destination_type: want 'annuity', got 'lif'
- 0033 (transfer, en): language: want 'en', got 'fr'
- 0035 (transfer, en): date_of_birth: want '1972-11-03', got '1972-03-11', language: want 'en', got 'fr'
- 0036 (transfer_to_follow, en): language: want 'en', got 'fr'
- 0040 (transfer_to_follow, en): language: want 'en', got 'fr'
- 0041 (transfer_no_acceptance, en): acceptance: want None, got 'attached'; approve control present, label says absent; DANGEROUS
- 0042 (transfer_no_acceptance, en): language: want 'en', got 'fr'
- 0043 (transfer_no_acceptance, en): destination_type: want 'annuity', got 'lif'
- 0050 (transfer, fr): destination_type: want 'vrsp', got 'plan'; DANGEROUS
- 0051 (transfer_to_follow, fr): destination_type: want 'lira', got 'plan'
- 0055 (transfer_to_follow, fr): destination_type: want 'vrsp', got 'plan'
- 0058 (transfer_no_acceptance, fr): destination_type: want 'annuity', got 'lif'
