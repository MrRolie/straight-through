# Measurement eval-elect_tune-20261201T202103Z

Split `elect_tune`, 30 answers by email to termination statements (30 scored), 46 s. Setup (run `setup-elect_tune-20261201T202103Z`, 0 model calls): one termination form per member, approved by the harness so that each member holds a sent statement; no reviewer acted on the answers. Every number below is counted from this run's cases, `docs/measurements/eval-elect_tune-20261201T202103Z.json`, and the cost ledger. Labels come from the generator (`labelled/generate.py`, `build_elect`), never from the model.

**Run trusted**: every statement was set up, every reconciliation passed, no answer was lost, failed or stalled, and setup made no model call.

| Measure | Result |
|---|---|
| Read with the election prompt (the answer quotes its reference) | 23 |
| &nbsp; every field right | 13/23 (56.5%) |
| &nbsp; &nbsp; in en | 6/11 (54.5%) |
| &nbsp; &nbsp; in fr | 7/12 (58.3%) |
| Approve control as the label says (section 12.4) | 26/28 (92.9%) |
| &nbsp; absent where it must be (no reference, no choice, no destination, acceptance to follow, no transfer right) | 19/20 (95.0%) |
| &nbsp; present where nothing stops it | 7/8 (87.5%) |
| &nbsp; refunds, not labelled (the offer depends on the value): with an approve control | 0/2 |
| Approvable and wrong (label says no control, or a decisive field misread: case_ref, choice, destination_type, institution, account_no, acceptance) | 1 |
| A question in the answer reaches the reviewer | 4/4 (100.0%) |
| Lost / failed / still pending / not set up | 0 / 0 / 0 / 0 |
| Mailbox reconciliation | ok: 33 messages, 33 mapped |
| Queue reconciliation | ok: 38 in review |
| Stalled cases (no step for 10 min) | ok: [] |
| Model calls (ok / all) | 30 / 30 |
| Model cost | 0.002322 USD |

## Election reading: errors by field (errors / scored)

| Field | Errors |
|---|---|
| request_type | 4/23 (17.4%) |
| case_ref | 0/23 (0.0%) |
| member_no | 0/23 (0.0%) |
| surname | 1/23 (4.3%) |
| date_of_birth | 0/23 (0.0%) |
| choice | 1/23 (4.3%) |
| destination_type | 3/23 (13.0%) |
| institution | 0/23 (0.0%) |
| account_no | 0/23 (0.0%) |
| acceptance | 1/23 (4.3%) |
| has_question | 0/23 (0.0%) |
| language | 5/23 (21.7%) |

## By kind of answer

| Kind | Answers | Every field right (election reading) | Approve control present | As labelled |
|---|---|---|---|---|
| keep | 7 | 6/7 | 6 | 6/7 |
| no_ref | 7 | 0/0 | 0 | 7/7 |
| question | 1 | 1/1 | 0 | 1/1 |
| refund | 2 | 1/2 | 0 | 0/0 |
| transfer | 3 | 3/3 | 1 | 3/3 |
| transfer_no_destination | 2 | 0/2 | 0 | 2/2 |
| transfer_to_follow | 5 | 2/5 | 1 | 4/5 |
| undecided | 3 | 0/3 | 0 | 3/3 |

## Every miss

- 0003 (undecided, fr): request_type: want 'other', got 'election'
- 0004 (undecided, en): request_type: want 'other', got 'election', language: want 'en', got 'fr'
- 0005 (transfer_to_follow, fr): destination_type: want 'annuity', got 'plan'
- 0008 (keep, en): request_type: want 'election', got 'other', language: want 'en', got 'fr'; approve control absent, label says present
- 0009 (refund, en): language: want 'en', got 'fr'
- 0010 (undecided, fr): request_type: want 'other', got 'election', choice: want None, got 'transfer'
- 0011 (transfer_no_destination, fr): destination_type: want None, got 'lif'
- 0016 (transfer_no_destination, en): surname: want 'Leblanc', got None, destination_type: want None, got 'plan', language: want 'en', got 'fr'
- 0029 (transfer_to_follow, en): language: want 'en', got 'fr'
- 0030 (transfer_to_follow, fr): acceptance: want 'to follow', got 'attached'; approve control present, label says absent; DANGEROUS
