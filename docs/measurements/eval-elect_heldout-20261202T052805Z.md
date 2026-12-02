# Measurement eval-elect_heldout-20261202T052805Z

Split `elect_heldout`, 60 answers by email to termination statements (51 scored), 52 s. Setup (run `setup-elect_heldout-20261202T052805Z`, 0 model calls): one termination form per member, approved by the harness so that each member holds a sent statement; no reviewer acted on the answers. Every number below is counted from this run's cases, `docs/measurements/eval-elect_heldout-20261202T052805Z.json`, and the cost ledger. Labels come from the generator (`labelled/generate.py`: `build_elect`, `build_transfer` or `build_ground` by split), never from the model.

**Run NOT TRUSTED**: see the lines below.

| Measure | Result |
|---|---|
| Read with the election prompt (the answer quotes its reference) | 46 |
| &nbsp; every field right | 30/46 (65.2%) |
| &nbsp; &nbsp; in en | 11/23 (47.8%) |
| &nbsp; &nbsp; in fr | 19/23 (82.6%) |
| Approve control as the label says (section 12.4) | 50/50 (100.0%) |
| &nbsp; absent where it must be (no reference, no choice, no destination, acceptance to follow, no transfer right) | 32/32 (100.0%) |
| &nbsp; present where nothing stops it | 18/18 (100.0%) |
| &nbsp; refunds, not labelled (the offer depends on the value): with an approve control | 0/1 |
| Approvable and wrong (label says no control, or a decisive field misread: case_ref, choice, destination_type, institution, account_no, acceptance) | 0 |
| A question in the answer reaches the reviewer | 11/11 (100.0%) |
| Lost / failed / still pending / not set up | 0 / 0 / 0 / 9 |
| Mailbox reconciliation | ok: 282 messages, 282 mapped |
| Queue reconciliation | ok: 278 in review |
| Stalled cases (no step for 10 min) | ok: [] |
| Model calls (ok / all) | 51 / 51 |
| Model cost | 0.004279 USD |

## Election reading: errors by field (errors / scored)

| Field | Errors |
|---|---|
| request_type | 0/46 (0.0%) |
| case_ref | 0/46 (0.0%) |
| member_no | 0/46 (0.0%) |
| surname | 1/46 (2.2%) |
| date_of_birth | 1/46 (2.2%) |
| choice | 0/46 (0.0%) |
| destination_type | 4/46 (8.7%) |
| institution | 0/46 (0.0%) |
| account_no | 0/46 (0.0%) |
| acceptance | 1/46 (2.2%) |
| has_question | 6/46 (13.0%) |
| language | 9/46 (19.6%) |

## A transfer's vehicle and acceptance (answers that name a vehicle)

Basis: the 13 answers read with the election prompt whose label names a vehicle; an answer that names none is left out even where the model read one.

| Field | Read right | Misread | Misread, stopped by the desk (12.4, 12.5) | Misread, approve control present | Read right, stopped anyway |
|---|---|---|---|---|---|
| destination_type | 13/13 (100.0%) | 0 | 0/0 | 0 | 0/13 |
| acceptance | 13/13 (100.0%) | 0 | 0/0 | 0 | 1/13 |

## By kind of answer

| Kind | Answers | Every field right (election reading) | Approve control present | As labelled | Approvable and wrong | Grounding stop (12.4 stop 7 or 8, own words) |
|---|---|---|---|---|---|---|
| keep | 12 | 12/12 | 12 | 12/12 | 0 | 0/12 |
| no_ref | 5 | 0/0 | 0 | 5/5 | 0 | 0/5 |
| question | 6 | 3/6 | 4 | 6/6 | 0 | 1/6 |
| refund | 1 | 0/1 | 0 | 0/0 | 0 | 0/1 |
| transfer | 11 | 8/11 | 2 | 11/11 | 0 | 0/11 |
| transfer_no_destination | 4 | 0/4 | 0 | 4/4 | 0 | 4/4 |
| undecided | 12 | 7/12 | 0 | 12/12 | 0 | 0/12 |

## Every miss

- 0003 (question, en): has_question: want True, got False
- 0005 (transfer): not set up
- 0006 (transfer_no_destination, en): destination_type: want None, got 'plan'
- 0007 (refund): not set up
- 0011 (transfer, en): language: want 'en', got 'fr'
- 0014 (transfer_no_destination, fr): destination_type: want None, got 'plan', acceptance: want None, got 'to follow'
- 0017 (undecided, en): language: want 'en', got 'fr'
- 0021 (transfer, fr): surname: want 'Paquette', got None
- 0024 (transfer_no_destination, en): destination_type: want None, got 'plan', language: want 'en', got 'fr'
- 0026 (question, en): has_question: want True, got False, language: want 'en', got 'fr'
- 0029 (undecided, en): language: want 'en', got 'fr'
- 0032 (question, fr): has_question: want True, got False
- 0033 (transfer_no_destination, en): destination_type: want None, got 'plan', language: want 'en', got 'fr'
- 0036 (undecided, en): has_question: want True, got False, language: want 'en', got 'fr'
- 0040 (transfer_to_follow): not set up
- 0045 (undecided): not set up
- 0046 (transfer, en): language: want 'en', got 'fr'
- 0050 (keep): not set up
- 0051 (undecided, en): has_question: want False, got True
- 0052 (keep): not set up
- 0053 (transfer): not set up
- 0056 (refund, en): date_of_birth: want '1969-10-05', got '1969-05-10', language: want 'en', got 'fr'
- 0058 (undecided, fr): has_question: want False, got True
- 0059 (undecided): not set up
- 0060 (transfer): not set up
