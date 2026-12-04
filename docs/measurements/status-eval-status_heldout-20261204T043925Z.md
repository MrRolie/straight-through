# Member status (R92): eval-status_heldout-20261204T043925Z

Split `status_heldout`, 60 requests sent of 60 (18 answers to a termination statement). Setup run `setup-status_heldout-20261204T043925Z`: one termination form per answering member, approved by the harness where the desk routed it, so each holds a sent statement (18 set up, 0 not). Each member's status was read from the old system's screens through the robot and compared, case by case, with the separate calculator's (verify/status.py) on the label's member and request. Every number below is counted from `docs/measurements/status-eval-status_heldout-20261204T043925Z.json`.

**Run trusted**: every statement was set up, no case was lost or failed, every reconciliation passed and every member's status was read.

## With no reviewer (phase 1: as every case was left by the desk)

| Family | sent: status right / **wrong** / not compared | **routed and changed** / routed | failed and changed / failed |
|---|---|---|---|
| retirement | 15 / **0** / 0 | **0** / 9 | 0 / 0 |
| termination | 8 / **0** / 0 | **0** / 10 | 0 / 0 |
| answer | 0 / **0** / 0 | **0** / 18 | 0 / 0 |
| setup statement | 18 / **0** / 0 | **0** / 0 | 0 / 0 |
| all | 41 / **0** / 0 | **0** / 37 | 0 / 0 |

## After the harness approved, as the reviewer, the answers whose page showed the approve control (phase 2)

Answers in review 18, with the approve control 10, approved 10; no other case was touched.

| Family | sent: status right / **wrong** / not compared | **routed and changed** / routed | failed and changed / failed |
|---|---|---|---|
| retirement | 15 / **0** / 0 | **0** / 9 | 0 / 0 |
| termination | 8 / **0** / 0 | **0** / 10 | 0 / 0 |
| answer | 10 / **0** / 0 | **0** / 8 | 0 / 0 |
| setup statement | 18 / **0** / 0 | **0** / 0 | 0 / 0 |
| all | 51 / **0** / 0 | **0** / 27 | 0 / 0 |

A benefit file with two changes on it: 0. Members whose status could not be read: 0 of 60. Model calls 47, 0.003528 USD (setup and run).

## Routes

- answer: review, in_review: 8
- answer: review, sent: 10
- retirement: clean, sent: 15
- retirement: review, in_review: 9
- termination: clean, sent: 8
- termination: review, in_review: 10

## Every case that was not right or unchanged

