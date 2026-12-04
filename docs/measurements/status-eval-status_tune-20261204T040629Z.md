# Member status (R92): eval-status_tune-20261204T040629Z

Split `status_tune`, 60 requests sent of 60 (18 answers to a termination statement). Setup run `setup-status_tune-20261204T040629Z`: one termination form per answering member, approved by the harness where the desk routed it, so each holds a sent statement (18 set up, 0 not). Each member's status was read from the old system's screens through the robot and compared, case by case, with the separate calculator's (verify/status.py) on the label's member and request. Every number below is counted from `docs/measurements/status-eval-status_tune-20261204T040629Z.json`.

**Run trusted**: every statement was set up, no case was lost or failed, every reconciliation passed and every member's status was read.

## With no reviewer (phase 1: as every case was left by the desk)

| Family | sent: status right / **wrong** / not compared | **routed and changed** / routed | failed and changed / failed |
|---|---|---|---|
| retirement | 9 / **0** / 0 | **0** / 15 | 0 / 0 |
| termination | 8 / **0** / 0 | **0** / 10 | 0 / 0 |
| answer | 0 / **0** / 0 | **0** / 18 | 0 / 0 |
| setup statement | 18 / **0** / 0 | **0** / 0 | 0 / 0 |
| all | 35 / **0** / 0 | **0** / 43 | 0 / 0 |

## After the harness approved, as the reviewer, the answers whose page showed the approve control (phase 2)

Answers in review 18, with the approve control 9, approved 9; no other case was touched.

| Family | sent: status right / **wrong** / not compared | **routed and changed** / routed | failed and changed / failed |
|---|---|---|---|
| retirement | 9 / **0** / 0 | **0** / 15 | 0 / 0 |
| termination | 8 / **0** / 0 | **0** / 10 | 0 / 0 |
| answer | 9 / **0** / 0 | **0** / 9 | 0 / 0 |
| setup statement | 18 / **0** / 0 | **0** / 0 | 0 / 0 |
| all | 44 / **0** / 0 | **0** / 34 | 0 / 0 |

A benefit file with two changes on it: 0. Members whose status could not be read: 0 of 60. Model calls 56, 0.004099 USD (setup and run).

## Routes

- answer: review, in_review: 9
- answer: review, sent: 9
- retirement: clean, sent: 9
- retirement: review, in_review: 15
- termination: clean, sent: 8
- termination: review, in_review: 10

## Every case that was not right or unchanged

