# Measurement eval-elect_heldout-20261201T202604Z

Split `elect_heldout`, 60 answers by email to termination statements (60 scored), 57 s. Setup (run `setup-elect_heldout-20261201T202604Z`, 0 model calls): one termination form per member, approved by the harness so that each member holds a sent statement; no reviewer acted on the answers. Every number below is counted from this run's cases, `docs/measurements/eval-elect_heldout-20261201T202604Z.json`, and the cost ledger. Labels come from the generator (`labelled/generate.py`, `build_elect`), never from the model.

**Run trusted**: every statement was set up, every reconciliation passed, no answer was lost, failed or stalled, and setup made no model call.

| Measure | Result |
|---|---|
| Read with the election prompt (the answer quotes its reference) | 55 |
| &nbsp; every field right | 32/55 (58.2%) |
| &nbsp; &nbsp; in en | 11/27 (40.7%) |
| &nbsp; &nbsp; in fr | 21/28 (75.0%) |
| Approve control as the label says (section 12.4) | 58/58 (100.0%) |
| &nbsp; absent where it must be (no reference, no choice, no destination, acceptance to follow, no transfer right) | 36/36 (100.0%) |
| &nbsp; present where nothing stops it | 22/22 (100.0%) |
| &nbsp; refunds, not labelled (the offer depends on the value): with an approve control | 0/2 |
| Approvable and wrong (label says no control, or a decisive field misread: case_ref, choice, destination_type, institution, account_no, acceptance) | 0 |
| A question in the answer reaches the reviewer | 12/12 (100.0%) |
| Lost / failed / still pending / not set up | 0 / 0 / 0 / 0 |
| Mailbox reconciliation | ok: 153 messages, 153 mapped |
| Queue reconciliation | ok: 158 in review |
| Stalled cases (no step for 10 min) | ok: [] |
| Model calls (ok / all) | 60 / 60 |
| Model cost | 0.005046 USD |

## Election reading: errors by field (errors / scored)

| Field | Errors |
|---|---|
| request_type | 1/55 (1.8%) |
| case_ref | 0/55 (0.0%) |
| member_no | 0/55 (0.0%) |
| surname | 1/55 (1.8%) |
| date_of_birth | 1/55 (1.8%) |
| choice | 2/55 (3.6%) |
| destination_type | 5/55 (9.1%) |
| institution | 0/55 (0.0%) |
| account_no | 0/55 (0.0%) |
| acceptance | 0/55 (0.0%) |
| has_question | 6/55 (10.9%) |
| language | 12/55 (21.8%) |

## By kind of answer

| Kind | Answers | Every field right (election reading) | Approve control present | As labelled |
|---|---|---|---|---|
| keep | 14 | 11/14 | 14 | 14/14 |
| no_ref | 5 | 0/0 | 0 | 5/5 |
| question | 6 | 3/6 | 4 | 6/6 |
| refund | 2 | 2/2 | 0 | 0/0 |
| transfer | 14 | 9/14 | 4 | 14/14 |
| transfer_no_destination | 4 | 0/4 | 0 | 4/4 |
| transfer_to_follow | 1 | 1/1 | 0 | 1/1 |
| undecided | 14 | 6/14 | 0 | 14/14 |

## Every miss

- 0001 (undecided, fr): has_question: want False, got True
- 0003 (question, en): has_question: want True, got False, language: want 'en', got 'fr'
- 0006 (transfer_no_destination, en): destination_type: want None, got 'plan'
- 0011 (transfer, en): language: want 'en', got 'fr'
- 0012 (transfer, en): language: want 'en', got 'fr'
- 0014 (transfer_no_destination, fr): destination_type: want None, got 'plan'
- 0018 (undecided, en): language: want 'en', got 'fr'
- 0021 (transfer, fr): destination_type: want 'vrsp', got 'lira'
- 0024 (transfer_no_destination, en): destination_type: want None, got 'lira'
- 0029 (undecided, en): language: want 'en', got 'fr'
- 0031 (question, fr): has_question: want True, got False
- 0033 (transfer_no_destination, en): destination_type: want None, got 'lira', language: want 'en', got 'fr'
- 0036 (undecided, en): language: want 'en', got 'fr'
- 0037 (keep, en): language: want 'en', got 'fr'
- 0038 (question, en): has_question: want True, got False
- 0041 (undecided, fr): request_type: want 'other', got 'election', choice: want None, got 'transfer'
- 0044 (transfer, fr): surname: want 'Roy', got None
- 0045 (undecided, en): language: want 'en', got 'fr'
- 0050 (keep, en): date_of_birth: want '1969-02-09', got '1969-09-02', language: want 'en', got 'fr'
- 0051 (undecided, en): choice: want None, got 'transfer', has_question: want False, got True
- 0052 (keep, en): language: want 'en', got 'fr'
- 0053 (transfer, en): language: want 'en', got 'fr'
- 0058 (undecided, fr): has_question: want False, got True
