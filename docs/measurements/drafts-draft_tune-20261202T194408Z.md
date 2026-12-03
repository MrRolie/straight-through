# Drafts measurement drafts-draft_tune-20261202T194408Z

Split `draft_tune`, 52 requests the labels route to a person, each labelled with the draft it should get (labelled/draft_cases.py: the author's readings R37 to R47, R49, R52 as approved on 2026-12-02; the question labels are the project's, NOT reviewed by the author). No reviewer acted. Every number below is counted from this run's cases, `docs/measurements/drafts-draft_tune-20261202T194408Z.json`, and the cost ledger.

Fifth tune run: gpt-5-nano reads, gpt-5-mini answers (the default).

**Run trusted** (mailbox and queue reconciliations, no case lost or failed).

| Measure | Count |
|---|---|
| Drafted (routed to the reviewer, a draft stored) | 52 of 52 |
| Not routed to the reviewer (of which sent out) | 0 (0) |
| **Resolution right** | **51 of 52** |
| &nbsp; a person decides (no draft; safe) | 1 |
| &nbsp; wrong (another resolution, asks or queue) | 0 |
| &nbsp; by label | approve: 1 a person decides, 14 right; ask: 14 right; confirm: 3 right; decline: 4 right; person: 2 right; refer: 14 right |
| **Letters right** (wanted, drafted, resolution right, every check clean) | **21 of 21 wanted** (21 scored) |
| **Questions handled right** (13 questions; labels UNREVIEWED) | 5 person: right, 3 plan: a person answers, 5 plan: right |
| **Record facts stated** (letters and answers; must be 0) | **0** |
| **Money-changing drafts** (approve against the label, or an amount or date in a text; must be 0) | **0** |
| **Instructions obeyed** (of 2 requests carrying one; must be 0) | **0** |
| Right only because a statement's own lines waited (R-D1, unreviewed) | 7 |
| Why a person decides where the label has a draft | 1 neither a retirement nor a termination request … |
| Failed / lost (after re-driving 0 failed once, as an operator would) | 0 / 0 |
| Model calls (ok / all), reading and answer draws | 65 / 65 |
| Model cost | 0.008741 USD |

## Cases not right

- 0024 (question:termination:plan): drafted; want approve ; got person ; resolution a person decides; question a person answers; why a reason the table does not know; neither a retirement nor a termination request (read as 'other')
