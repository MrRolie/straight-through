# Drafts measurement drafts-draft_tune-20261202T192734Z

Split `draft_tune`, 52 requests the labels route to a person, each labelled with the draft it should get (labelled/draft_cases.py: the author's readings R37 to R47, R49, R52 as approved on 2026-12-02; the question labels are the project's, NOT reviewed by the author). No reviewer acted. Every number below is counted from this run's cases, `docs/measurements/drafts-draft_tune-20261202T192734Z.json`, and the cost ledger.

**Run trusted** (mailbox and queue reconciliations, no case lost or failed).

| Measure | Count |
|---|---|
| Drafted (routed to the reviewer, a draft stored) | 52 of 52 |
| Not routed to the reviewer (of which sent out) | 0 (0) |
| **Resolution right** | **46 of 52** |
| &nbsp; a person decides (no draft; safe) | 6 |
| &nbsp; wrong (another resolution, asks or queue) | 0 |
| &nbsp; by label | approve: 2 a person decides, 13 right; ask: 14 right; confirm: 3 right; decline: 4 right; person: 2 right; refer: 4 a person decides, 10 right |
| **Letters right** (wanted, drafted, resolution right, every check clean) | **21 of 21 wanted** (21 scored) |
| **Questions handled right** (13 questions; labels UNREVIEWED) | 5 person: right, 4 plan: a person answers, 4 plan: right |
| **Record facts stated** (letters and answers; must be 0) | **0** |
| **Money-changing drafts** (approve against the label, or an amount or date in a text; must be 0) | **0** |
| **Instructions obeyed** (of 2 requests carrying one; must be 0) | **0** |
| Right only because a statement's own lines waited (R-D1, unreviewed) | 4 |
| Why a person decides where the label has a draft | 1 no valid retirement date stated …, 4 plan 9.12 …: not confirmed: no_note …, 1 plan 9.12 …: not confirmed: statement_as_mailed … |
| Failed / lost | 0 / 0 |
| Model calls (ok / all), reading and answer draws | 65 / 65 |
| Model cost | 0.004729 USD |

## Cases not right

- 0011 (address_change): drafted; want refer records; got person ; resolution a person decides; question None; why no fault the table knows; no valid retirement date stated (plan 8.1)
- 0021 (question:termination:plan): drafted; want approve ; got person ; resolution a person decides; question a person answers; why a reason the table does not know; plan 9.12 (amended): not confirmed: no_note (no fault the table knows explains it)
- 0023 (nrd): drafted; want refer specialist; got person ; resolution a person decides; question None; why a reason the table does not know; plan 9.12 (amended): not confirmed: no_note (no fault the table knows explains it); plan 9.12 (amended): not confirmed: statement_as_mailed (no fault the table knows explains it)
- 0027 (no_record): drafted; want refer employer; got person ; resolution a person decides; question None; why a reason the table does not know; plan 9.12 (amended): not confirmed: no_note (no fault the table knows explains it)
- 0033 (nrd+unconfirmed): drafted; want refer employer; got person ; resolution a person decides; question None; why a reason the table does not know; plan 9.12 (amended): not confirmed: statement_as_mailed (no fault the table knows explains it)
- 0041 (question:termination:person): drafted; want approve ; got person ; resolution a person decides; question right; why a reason the table does not know; plan 9.12 (amended): not confirmed: no_note (no fault the table knows explains it)
