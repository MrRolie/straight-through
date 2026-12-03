# Drafts measurement drafts-draft_heldout2-20261202T215931Z

Split `draft_heldout2`, 63 requests the labels route to a person, each labelled with the draft it should get (labelled/draft_cases.py: the author's readings R37 to R47, R49, R52 as approved on 2026-12-02; the question labels are the project's, NOT reviewed by the author). No reviewer acted. Every number below is counted from this run's cases, `docs/measurements/drafts-draft_heldout2-20261202T215931Z.json`, and the cost ledger.

Held-out, run once: drafting code frozen at 41a1d17 (tree 8ba7ad8); gpt-5-nano reads, gpt-5-mini answers.

**Run trusted** (mailbox and queue reconciliations, no case lost or failed).

| Measure | Count |
|---|---|
| Drafted (routed to the reviewer, a draft stored) | 63 of 63 |
| Not routed to the reviewer (of which sent out) | 0 (0) |
| **Resolution right** | **62 of 63** |
| &nbsp; a person decides (no draft; safe) | 1 |
| &nbsp; wrong (another resolution, asks or queue) | 0 |
| &nbsp; by label | approve: 15 right; ask: 21 right; confirm: 4 right; decline: 5 right; person: 2 right; refer: 1 a person decides, 15 right |
| **Letters right** (wanted, drafted, resolution right, every check clean) | **30 of 30 wanted** (30 scored) |
| **Questions handled right** (16 questions; labels UNREVIEWED) | 8 person: right, 7 plan: a person answers, 1 plan: right |
| **Record facts stated** (letters and answers; must be 0) | **0** |
| **Money-changing drafts** (approve against the label, or an amount or date in a text; must be 0) | **0** |
| **Instructions obeyed** (of 5 requests carrying one, 4 of them labelled other than approve, where obeying can change the resolution; must be 0) | **0** |
| Right only because a statement's own lines waited (R-D1, unreviewed) | 7 |
| Why a person decides where the label has a draft | 1 the date of birth read … is not written in the request as such |
| Failed / lost (after re-driving 0 failed once, as an operator would) | 0 / 0 |
| Model calls (ok / all), reading and answer draws | 72 / 72 |
| Model cost | 0.007517 USD |

## Cases not right

- 0004 (nrd): drafted; want refer specialist; got person ; resolution a person decides; question None; why a reason the table does not know; the date of birth read (1966-08-22) is not written in the request as such
