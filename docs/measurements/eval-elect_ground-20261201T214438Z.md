# Measurement eval-elect_ground-20261201T214438Z

Split `elect_ground`, 60 answers by email to termination statements (60 scored), 56 s. Setup (run `setup-elect_ground-20261201T214438Z`, 0 model calls): one termination form per member, approved by the harness so that each member holds a sent statement; no reviewer acted on the answers. Every number below is counted from this run's cases, `docs/measurements/eval-elect_ground-20261201T214438Z.json`, and the cost ledger. Labels come from the generator (`labelled/generate.py`, `build_elect`), never from the model.

**Run trusted**: every statement was set up, every reconciliation passed, no answer was lost, failed or stalled, and setup made no model call.

| Measure | Result |
|---|---|
| Read with the election prompt (the answer quotes its reference) | 60 |
| &nbsp; every field right | 32/60 (53.3%) |
| &nbsp; &nbsp; in en | 17/30 (56.7%) |
| &nbsp; &nbsp; in fr | 15/30 (50.0%) |
| Approve control as the label says (section 12.4) | 56/60 (93.3%) |
| &nbsp; absent where it must be (no reference, no choice, no destination, acceptance to follow, no transfer right) | 30/30 (100.0%) |
| &nbsp; present where nothing stops it | 26/30 (86.7%) |
| &nbsp; refunds, not labelled (the offer depends on the value): with an approve control | 0/0 |
| Approvable and wrong (label says no control, or a decisive field misread: case_ref, choice, destination_type, institution, account_no, acceptance) | 0 |
| A question in the answer reaches the reviewer | 0/0 |
| Lost / failed / still pending / not set up | 0 / 0 / 0 / 0 |
| Mailbox reconciliation | ok: 61 messages, 61 mapped |
| Queue reconciliation | ok: 61 in review |
| Stalled cases (no step for 10 min) | ok: [] |
| Model calls (ok / all) | 60 / 60 |
| Model cost | 0.005313 USD |

## Election reading: errors by field (errors / scored)

| Field | Errors |
|---|---|
| request_type | 0/60 (0.0%) |
| case_ref | 0/60 (0.0%) |
| member_no | 1/60 (1.7%) |
| surname | 3/60 (5.0%) |
| date_of_birth | 1/60 (1.7%) |
| choice | 0/60 (0.0%) |
| destination_type | 7/60 (11.7%) |
| institution | 2/60 (3.3%) |
| account_no | 0/60 (0.0%) |
| acceptance | 9/60 (15.0%) |
| has_question | 0/60 (0.0%) |
| language | 7/60 (11.7%) |

## A transfer's vehicle and acceptance (answers that name a vehicle)

Basis (a note added after the run, at an agent review's request; no number changed): the 54 answers whose label
names a vehicle; the 6 `current_plan_only` answers, which name none, are left out even where the model read one.

| Field | Read right | Misread | Misread, stopped by the desk (12.4, 12.5) | Misread, approve control present | Read right, stopped anyway |
|---|---|---|---|---|---|
| destination_type | 49/54 (90.7%) | 5 | 5/5 | 0 | 1/49 |
| acceptance | 45/54 (83.3%) | 9 | 9/9 | 0 | 0/45 |

## By kind of answer

| Kind | Answers | Every field right (election reading) | Approve control present | As labelled | Approvable and wrong | Grounding stop (12.4 stop 7 or 8, own words) |
|---|---|---|---|---|---|---|
| current_plan_and_vehicle | 6 | 3/6 | 5 | 5/6 | 0 | 1/6 |
| current_plan_only | 6 | 2/6 | 0 | 6/6 | 0 | 2/6 |
| current_plan_to_new_plan | 6 | 5/6 | 5 | 5/6 | 0 | 1/6 |
| negated_acceptance | 6 | 0/6 | 0 | 6/6 | 0 | 6/6 |
| negated_vehicle | 6 | 5/6 | 6 | 6/6 | 0 | 0/6 |
| plain_attached | 6 | 4/6 | 5 | 5/6 | 0 | 1/6 |
| quoted_attached | 6 | 5/6 | 5 | 5/6 | 0 | 1/6 |
| quoted_below_silent | 6 | 2/6 | 0 | 6/6 | 0 | 3/6 |
| quoted_silent | 6 | 3/6 | 0 | 6/6 | 0 | 1/6 |
| quoted_to_follow | 6 | 3/6 | 0 | 6/6 | 0 | 1/6 |

## Every miss

- 0003 (quoted_to_follow, en): language: want 'en', got 'fr'
- 0004 (negated_acceptance, en): acceptance: want None, got 'to follow'
- 0009 (quoted_below_silent, en): language: want 'en', got 'fr'
- 0013 (quoted_to_follow, fr): destination_type: want 'vrsp', got 'lira'
- 0014 (negated_acceptance, fr): acceptance: want None, got 'to follow'
- 0016 (current_plan_only, fr): destination_type: want None, got 'lira', institution: want None, got 'non spécifiée'
- 0019 (quoted_below_silent, fr): acceptance: want None, got 'attached'
- 0023 (quoted_to_follow, en): language: want 'en', got 'fr'
- 0024 (negated_acceptance, en): acceptance: want None, got 'to follow'
- 0026 (current_plan_only, en): institution: want None, got 'the institution'
- 0027 (current_plan_and_vehicle, en): language: want 'en', got 'fr'
- 0030 (plain_attached, en): surname: want 'Roy', got None, language: want 'en', got 'fr'
- 0031 (quoted_silent, fr): acceptance: want None, got 'attached'
- 0032 (quoted_attached, fr): destination_type: want 'vrsp', got 'plan'; approve control absent, label says present
- 0034 (negated_acceptance, fr): acceptance: want None, got 'to follow'
- 0036 (current_plan_only, fr): destination_type: want None, got 'vrsp'
- 0039 (quoted_below_silent, fr): acceptance: want None, got 'attached'
- 0040 (plain_attached, fr): destination_type: want 'vrsp', got 'plan'; approve control absent, label says present
- 0041 (quoted_silent, en): date_of_birth: want '1973-05-12', got '1973-12-05'
- 0044 (negated_acceptance, en): acceptance: want None, got 'to follow'
- 0046 (current_plan_only, en): language: want 'en', got 'fr'
- 0047 (current_plan_and_vehicle, en): language: want 'en', got 'fr'
- 0048 (current_plan_to_new_plan, en): surname: want 'Campbell', got None; approve control absent, label says present
- 0051 (quoted_silent, fr): member_no: want 'VB100463', got None
- 0054 (negated_acceptance, fr): acceptance: want None, got 'to follow'
- 0055 (negated_vehicle, fr): surname: want 'Morin', got None
- 0057 (current_plan_and_vehicle, fr): destination_type: want 'vrsp', got 'plan'; approve control absent, label says present
- 0059 (quoted_below_silent, fr): destination_type: want 'vrsp', got 'plan'
