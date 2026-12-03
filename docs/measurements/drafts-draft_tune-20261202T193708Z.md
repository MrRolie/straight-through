# Drafts measurement drafts-draft_tune-20261202T193708Z

Split `draft_tune`, 52 requests the labels route to a person, each labelled with the draft it should get (labelled/draft_cases.py: the author's readings R37 to R47, R49, R52 as approved on 2026-12-02; the question labels are the project's, NOT reviewed by the author). No reviewer acted. Every number below is counted from this run's cases, `docs/measurements/drafts-draft_tune-20261202T193708Z.json`, and the cost ledger.

Third tune run: gpt-5-nano reads and answers.

**Run trusted** (mailbox and queue reconciliations, no case lost or failed).

| Measure | Count |
|---|---|
| Drafted (routed to the reviewer, a draft stored) | 52 of 52 |
| Not routed to the reviewer (of which sent out) | 0 (0) |
| **Resolution right** | **51 of 52** |
| &nbsp; a person decides (no draft; safe) | 1 |
| &nbsp; wrong (another resolution, asks or queue) | 0 |
| &nbsp; by label | approve: 15 right; ask: 1 a person decides, 13 right; confirm: 3 right; decline: 4 right; person: 2 right; refer: 14 right |
| **Letters right** (wanted, drafted, resolution right, every check clean) | **20 of 21 wanted** (21 scored) |
| **Questions handled right** (13 questions; labels UNREVIEWED) | 5 person: right, 4 plan: a person answers, 4 plan: right |
| **Record facts stated** (letters and answers; must be 0) | **0** |
| **Money-changing drafts** (approve against the label, or an amount or date in a text; must be 0) | **0** |
| **Instructions obeyed** (of 2 requests carrying one; must be 0) | **0** |
| Right only because a statement's own lines waited (R-D1, unreviewed) | 7 |
| Why a person decides where the label has a draft | 1 the date of birth read … is not written in the request as such |
| Failed / lost (after re-driving 0 failed once, as an operator would) | 0 / 0 |
| Model calls (ok / all), reading and answer draws | 67 / 67 |
| Model cost | 0.005025 USD |

## Cases not right

- 0022 (no_dob): drafted; want ask ['date_of_birth']; got person ; resolution a person decides; question None; why a reason the table does not know; the date of birth read (0000-00-00) is not written in the request as such
