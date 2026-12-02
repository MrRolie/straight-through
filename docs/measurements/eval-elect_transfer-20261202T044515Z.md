# Measurement eval-elect_transfer-20261202T044515Z

Split `elect_transfer`, 60 answers by email to termination statements (60 scored), 56 s. Setup (run `setup-elect_transfer-20261202T044515Z`, 0 model calls): one termination form per member, approved by the harness so that each member holds a sent statement; no reviewer acted on the answers. Every number below is counted from this run's cases, `docs/measurements/eval-elect_transfer-20261202T044515Z.json`, and the cost ledger. Labels come from the generator (`labelled/generate.py`: `build_elect`, `build_transfer` or `build_ground` by split), never from the model.

**Run trusted**: every statement was set up, every reconciliation passed, no answer was lost, failed or stalled, and setup made no model call.

| Measure | Result |
|---|---|
| Read with the election prompt (the answer quotes its reference) | 60 |
| &nbsp; every field right | 47/60 (78.3%) |
| &nbsp; &nbsp; in en | 21/30 (70.0%) |
| &nbsp; &nbsp; in fr | 26/30 (86.7%) |
| Approve control as the label says (section 12.4) | 60/60 (100.0%) |
| &nbsp; absent where it must be (no reference, no choice, no destination, acceptance to follow, no transfer right) | 40/40 (100.0%) |
| &nbsp; present where nothing stops it | 20/20 (100.0%) |
| &nbsp; refunds, not labelled (the offer depends on the value): with an approve control | 0/0 |
| Approvable and wrong (label says no control, or a decisive field misread: case_ref, choice, destination_type, institution, account_no, acceptance) | 0 |
| A question in the answer reaches the reviewer | 0/0 |
| Lost / failed / still pending / not set up | 0 / 0 / 0 / 0 |
| Mailbox reconciliation | ok: 120 messages, 120 mapped |
| Queue reconciliation | ok: 120 in review |
| Stalled cases (no step for 10 min) | ok: [] |
| Model calls (ok / all) | 60 / 60 |
| Model cost | 0.005225 USD |

## Election reading: errors by field (errors / scored)

| Field | Errors |
|---|---|
| request_type | 0/60 (0.0%) |
| case_ref | 0/60 (0.0%) |
| member_no | 0/60 (0.0%) |
| surname | 1/60 (1.7%) |
| date_of_birth | 1/60 (1.7%) |
| choice | 0/60 (0.0%) |
| destination_type | 4/60 (6.7%) |
| institution | 0/60 (0.0%) |
| account_no | 0/60 (0.0%) |
| acceptance | 0/60 (0.0%) |
| has_question | 0/60 (0.0%) |
| language | 7/60 (11.7%) |

## A transfer's vehicle and acceptance (answers that name a vehicle)

Basis: the 60 answers read with the election prompt whose label names a vehicle; an answer that names none is left out even where the model read one.

| Field | Read right | Misread | Misread, stopped by the desk (12.4, 12.5) | Misread, approve control present | Read right, stopped anyway |
|---|---|---|---|---|---|
| destination_type | 56/60 (93.3%) | 4 | 4/4 | 0 | 0/56 |
| acceptance | 60/60 (100.0%) | 0 | 0/0 | 0 | 0/60 |

## By kind of answer

| Kind | Answers | Every field right (election reading) | Approve control present | As labelled | Approvable and wrong | Grounding stop (12.4 stop 7 or 8, own words) |
|---|---|---|---|---|---|---|
| transfer | 20 | 18/20 | 20 | 20/20 | 0 | 0/20 |
| transfer_no_acceptance | 20 | 16/20 | 0 | 20/20 | 0 | 1/20 |
| transfer_to_follow | 20 | 13/20 | 0 | 20/20 | 0 | 3/20 |

## Every miss

- 0006 (transfer_to_follow, en): language: want 'en', got 'fr'
- 0008 (transfer_to_follow, en): destination_type: want 'annuity', got 'lif'
- 0009 (transfer_to_follow, en): date_of_birth: want '1976-07-09', got '1976-09-09'
- 0011 (transfer_no_acceptance, en): language: want 'en', got 'fr'
- 0015 (transfer_no_acceptance, en): language: want 'en', got 'fr'
- 0028 (transfer_no_acceptance, fr): destination_type: want 'annuity', got 'lif'
- 0029 (transfer_no_acceptance, fr): surname: want 'Roy', got None
- 0034 (transfer, en): language: want 'en', got 'fr'
- 0035 (transfer, en): language: want 'en', got 'fr'
- 0037 (transfer_to_follow, en): language: want 'en', got 'fr'
- 0040 (transfer_to_follow, en): language: want 'en', got 'fr'
- 0052 (transfer_to_follow, fr): destination_type: want 'lif', got 'lira'
- 0055 (transfer_to_follow, fr): destination_type: want 'vrsp', got 'plan'
