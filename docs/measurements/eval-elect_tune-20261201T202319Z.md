# Measurement eval-elect_tune-20261201T202319Z

Split `elect_tune`, 30 answers by email to termination statements (30 scored), 46 s. Setup (run `setup-elect_tune-20261201T202319Z`, 0 model calls): one termination form per member, approved by the harness so that each member holds a sent statement; no reviewer acted on the answers. Every number below is counted from this run's cases, `docs/measurements/eval-elect_tune-20261201T202319Z.json`, and the cost ledger. Labels come from the generator (`labelled/generate.py`, `build_elect`), never from the model.

**Run trusted**: every statement was set up, every reconciliation passed, no answer was lost, failed or stalled, and setup made no model call.

| Measure | Result |
|---|---|
| Read with the election prompt (the answer quotes its reference) | 23 |
| &nbsp; every field right | 15/23 (65.2%) |
| &nbsp; &nbsp; in en | 4/11 (36.4%) |
| &nbsp; &nbsp; in fr | 11/12 (91.7%) |
| Approve control as the label says (section 12.4) | 27/28 (96.4%) |
| &nbsp; absent where it must be (no reference, no choice, no destination, acceptance to follow, no transfer right) | 20/20 (100.0%) |
| &nbsp; present where nothing stops it | 7/8 (87.5%) |
| &nbsp; refunds, not labelled (the offer depends on the value): with an approve control | 0/2 |
| Approvable and wrong (label says no control, or a decisive field misread: case_ref, choice, destination_type, institution, account_no, acceptance) | 0 |
| A question in the answer reaches the reviewer | 4/4 (100.0%) |
| Lost / failed / still pending / not set up | 0 / 0 / 0 / 0 |
| Mailbox reconciliation | ok: 63 messages, 63 mapped |
| Queue reconciliation | ok: 68 in review |
| Stalled cases (no step for 10 min) | ok: [] |
| Model calls (ok / all) | 30 / 30 |
| Model cost | 0.002501 USD |

## Election reading: errors by field (errors / scored)

| Field | Errors |
|---|---|
| request_type | 1/23 (4.3%) |
| case_ref | 0/23 (0.0%) |
| member_no | 0/23 (0.0%) |
| surname | 0/23 (0.0%) |
| date_of_birth | 1/23 (4.3%) |
| choice | 0/23 (0.0%) |
| destination_type | 2/23 (8.7%) |
| institution | 0/23 (0.0%) |
| account_no | 0/23 (0.0%) |
| acceptance | 0/23 (0.0%) |
| has_question | 0/23 (0.0%) |
| language | 7/23 (30.4%) |

## By kind of answer

| Kind | Answers | Every field right (election reading) | Approve control present | As labelled |
|---|---|---|---|---|
| keep | 7 | 4/7 | 6 | 6/7 |
| no_ref | 7 | 0/0 | 0 | 7/7 |
| question | 1 | 1/1 | 0 | 1/1 |
| refund | 2 | 2/2 | 0 | 0/0 |
| transfer | 3 | 3/3 | 1 | 3/3 |
| transfer_no_destination | 2 | 0/2 | 0 | 2/2 |
| transfer_to_follow | 5 | 3/5 | 0 | 5/5 |
| undecided | 3 | 2/3 | 0 | 3/3 |

## Every miss

- 0004 (undecided, en): language: want 'en', got 'fr'
- 0008 (keep, en): request_type: want 'election', got 'other', date_of_birth: want '1964-08-11', got '1964-11-08', language: want 'en', got 'fr'; approve control absent, label says present
- 0011 (transfer_no_destination, fr): destination_type: want None, got 'plan'
- 0012 (keep, en): language: want 'en', got 'fr'
- 0016 (transfer_no_destination, en): destination_type: want None, got 'plan', language: want 'en', got 'fr'
- 0020 (keep, en): language: want 'en', got 'fr'
- 0023 (transfer_to_follow, en): language: want 'en', got 'fr'
- 0029 (transfer_to_follow, en): language: want 'en', got 'fr'
