# Member status (R92): eval-status_heldout-20261204T043925Z

Page written again on 2026-12-04 by `harness/status_run.py --phase render` from this run's JSON, which is unchanged: the setup statements and every case a scripted approval stood in for the reviewer on are now counted apart from the no-person counts, each count taken from the same cases.

Split `status_heldout`, 60 requests sent of 60 (18 answers to a termination statement). Setup run `setup-status_heldout-20261204T043925Z`: one termination form per answering member, so each holds a sent statement to answer (18 set up, 0 not). Each member's status was read from the old system's screens through the robot and compared, case by case, with the separate calculator's (verify/status.py) on the label's member and request. Every number below is counted from `docs/measurements/status-eval-status_heldout-20261204T043925Z.json`.

**Run trusted**: every statement was set up, no case was lost or failed, every reconciliation passed and every member's status was read.

## Phase 1: no person decided (the split's cases as the desk left them, no reviewer)

| Cases | sent: status right / **wrong** / not compared | **routed and changed** / routed | failed and changed / failed |
|---|---|---|---|
| retirement | 15 / **0** / 0 | **0** / 9 | 0 / 0 |
| termination | 8 / **0** / 0 | **0** / 10 | 0 / 0 |
| answer | 0 / **0** / 0 | **0** / 18 | 0 / 0 |
| the split | 23 / **0** / 0 | **0** / 37 | 0 / 0 |

A benefit file with two changes on it: 0. Members whose status could not be read: 0 of 60.

## Setup statements (made by the harness for the answers; counted apart)

| Cases | sent: status right / **wrong** / not compared | **routed and changed** / routed | failed and changed / failed |
|---|---|---|---|
| sent with no person (the desk routed it clean) | 15 / **0** / 0 | **0** / 0 | 0 / 0 |
| sent after the desk routed it to a person: a scripted approval stood in for the reviewer; no person decided | 3 / **0** / 0 | **0** / 0 | 0 / 0 |

## Phase 2: a scripted approval stood in for the reviewer; no person decided

The harness approved, through the reviewer's screen, the answers whose page showed the approve control (10 of 18 answers waiting), 10 in all, and touched no other case. These cases are counted here only, never in the no-person counts above.

| Cases | sent: status right / **wrong** / not compared | **routed and changed** / routed | failed and changed / failed |
|---|---|---|---|
| answers approved by the script | 10 / **0** / 0 | **0** / 0 | 0 / 0 |
| the split's other cases, after it | 23 / **0** / 0 | **0** / 27 | 0 / 0 |

A benefit file with two changes on it: 0. Members whose status could not be read: 0 of 60. Model calls 47, 0.003528 USD (setup and run).

## Routes

- answer: review, in_review: 8
- answer: review, sent: 10
- retirement: clean, sent: 15
- retirement: review, in_review: 9
- termination: clean, sent: 8
- termination: review, in_review: 10

## Every case that was not right or unchanged

