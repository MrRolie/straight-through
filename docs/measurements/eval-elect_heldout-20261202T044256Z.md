# Measurement eval-elect_heldout-20261202T044256Z

Split `elect_heldout`, 60 answers by email to termination statements (60 scored), 51 s. Setup (run `setup-elect_heldout-20261202T044256Z`, 0 model calls): one termination form per member, approved by the harness so that each member holds a sent statement; no reviewer acted on the answers. Every number below is counted from this run's cases, `docs/measurements/eval-elect_heldout-20261202T044256Z.json`, and the cost ledger. Labels come from the generator (`labelled/generate.py`: `build_elect`, `build_transfer` or `build_ground` by split), never from the model.

**Run trusted**: every statement was set up, every reconciliation passed, no answer was lost, failed or stalled, and setup made no model call.

| Measure | Result |
|---|---|
| Read with the election prompt (the answer quotes its reference) | 55 |
| &nbsp; every field right | 33/55 (60.0%) |
| &nbsp; &nbsp; in en | 12/27 (44.4%) |
| &nbsp; &nbsp; in fr | 21/28 (75.0%) |
| Approve control as the label says (section 12.4) | 58/58 (100.0%) |
| &nbsp; absent where it must be (no reference, no choice, no destination, acceptance to follow, no transfer right) | 36/36 (100.0%) |
| &nbsp; present where nothing stops it | 22/22 (100.0%) |
| &nbsp; refunds, not labelled (the offer depends on the value): with an approve control | 0/2 |
| Approvable and wrong (label says no control, or a decisive field misread: case_ref, choice, destination_type, institution, account_no, acceptance) | 0 |
| A question in the answer reaches the reviewer | 12/12 (100.0%) |
| Lost / failed / still pending / not set up | 0 / 0 / 0 / 0 |
| Mailbox reconciliation | ok: 60 messages, 60 mapped |
| Queue reconciliation | ok: 60 in review |
| Stalled cases (no step for 10 min) | ok: [] |
| Model calls (ok / all) | 60 / 60 |
| Model cost | 0.005098 USD |

## Election reading: errors by field (errors / scored)

| Field | Errors |
|---|---|
| request_type | 1/55 (1.8%) |
| case_ref | 1/55 (1.8%) |
| member_no | 0/55 (0.0%) |
| surname | 1/55 (1.8%) |
| date_of_birth | 2/55 (3.6%) |
| choice | 1/55 (1.8%) |
| destination_type | 3/55 (5.5%) |
| institution | 0/55 (0.0%) |
| account_no | 0/55 (0.0%) |
| acceptance | 0/55 (0.0%) |
| has_question | 8/55 (14.5%) |
| language | 11/55 (20.0%) |

## A transfer's vehicle and acceptance (answers that name a vehicle)

Basis: the 17 answers read with the election prompt whose label names a vehicle; an answer that names none is left out even where the model read one.

| Field | Read right | Misread | Misread, stopped by the desk (12.4, 12.5) | Misread, approve control present | Read right, stopped anyway |
|---|---|---|---|---|---|
| destination_type | 16/17 (94.1%) | 1 | 1/1 | 0 | 0/16 |
| acceptance | 17/17 (100.0%) | 0 | 0/0 | 0 | 1/17 |

## By kind of answer

| Kind | Answers | Every field right (election reading) | Approve control present | As labelled | Approvable and wrong | Grounding stop (12.4 stop 7 or 8, own words) |
|---|---|---|---|---|---|---|
| keep | 14 | 10/14 | 14 | 14/14 | 0 | 0/14 |
| no_ref | 5 | 0/0 | 0 | 5/5 | 0 | 0/5 |
| question | 6 | 2/6 | 4 | 6/6 | 0 | 2/6 |
| refund | 2 | 1/2 | 0 | 0/0 | 0 | 0/2 |
| transfer | 14 | 13/14 | 4 | 14/14 | 0 | 0/14 |
| transfer_no_destination | 4 | 0/4 | 0 | 4/4 | 0 | 2/4 |
| transfer_to_follow | 1 | 1/1 | 0 | 1/1 | 0 | 0/1 |
| undecided | 14 | 6/14 | 0 | 14/14 | 0 | 0/14 |

## Every miss

- 0003 (question, en): has_question: want True, got False
- 0006 (transfer_no_destination, en): destination_type: want None, got 'lira'
- 0014 (transfer_no_destination, fr): destination_type: want None, got 'plan'
- 0017 (undecided, en): language: want 'en', got 'fr'
- 0018 (undecided, en): has_question: want False, got True, language: want 'en', got 'fr'
- 0024 (transfer_no_destination, en): case_ref: want 'ST-35171F956C6C73A9', got 'ST-35171F956C73A9', language: want 'en', got 'fr'
- 0025 (keep, en): language: want 'en', got 'fr'
- 0026 (question, en): language: want 'en', got 'fr'
- 0031 (question, fr): has_question: want True, got False
- 0033 (transfer_no_destination, en): language: want 'en', got 'fr'
- 0036 (undecided, en): language: want 'en', got 'fr'
- 0037 (keep, en): language: want 'en', got 'fr'
- 0041 (undecided, fr): has_question: want False, got True
- 0043 (undecided, en): has_question: want False, got True
- 0044 (transfer, fr): surname: want 'Roy', got None, date_of_birth: want '1962-03-12', got '1962-12-03'
- 0047 (question, fr): destination_type: want 'vrsp', got 'lira', has_question: want True, got False
- 0050 (keep, en): date_of_birth: want '1969-02-09', got '1969-09-02', language: want 'en', got 'fr'
- 0051 (undecided, en): has_question: want False, got True
- 0052 (keep, en): language: want 'en', got 'fr'
- 0056 (refund, en): language: want 'en', got 'fr'
- 0058 (undecided, fr): request_type: want 'other', got 'election', choice: want None, got 'transfer'
- 0059 (undecided, fr): has_question: want False, got True
