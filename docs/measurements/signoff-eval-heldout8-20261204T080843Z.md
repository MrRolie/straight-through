# The sign-off run eval-heldout8-20261204T080843Z, from the desk's database

Written by `harness/signoff_page.py` from the desk's database as the run left it (a copy), and the run's report [eval-heldout8-20261204T080843Z](eval-heldout8-20261204T080843Z.md) for the labels. 60 cases of the run. No model call.

## Each case's draft as the desk made it during the run (its first draft), by the case's label

| Label | Draft | Cases |
|---|---|---|
| clean | approve | 22 |
| clean | person | 1 |
| review | approve | 5 |
| review | ask | 11 |
| review | confirm | 3 |
| review | person | 2 |
| review | refer | 16 |

Cases whose only reason was the sign-off line (from the run's report): 22.

## Reads not written in the request (R93) on the run's cases, from the run's report

- case 20 (0025, label clean, first draft person): the retirement date read (2027-01-06) is not written in the request as such
- case 22 (0022, label review, first draft person): the last day of employment read (2024-12-31) is not written in the request as such
- case 32 (0014, label review, first draft person): the last day of employment read (2023-?) is not written in the request as such

## Acts recorded on the run's cases after the run

No reviewer acted during the run (the run's report). Every act below came after it. A script stood in for the reviewer, and no person decided.

- case 20 (0025): now sent, old system R-000001
  - 2026-12-04T08:10:34Z read_corrected: {"field": "requested_retirement_date", "act": "correct", "read": "2027-01-06", "value": "2027-06-01", "by": "the desk's internal API", "at": "2026-12-04T08:10:34Z"}
  - 2026-12-04T08:10:38Z decided: {"decision": "approve", "note": "", "at": "2026-12-04T08:10:38Z", "via": "draft", "draft": 61}
  - 2026-12-04T08:10:39Z entered: {"legacy_no": "R-000001", "created": true}
  - 2026-12-04T08:10:40Z status_set: {"due": {"member_no": "VB102457", "status": "RETRAITE", "effective": "2027-06-01", "monthly": 2590.26, "form": "G060", "file": "R-000001"}, "read": {"row": {"seq": 2, "status": "RETRAITE", "effective": "2027-06-01", "monthly": 2590.26, "form": "G060", "file": "R-000001", "changed": "2026-12-04", "us
  - 2026-12-04T08:10:40Z mailing: 
  - 2026-12-04T08:10:41Z sent: {"to": "daniel.bergeron.2457@members.example.test"}
  - status read back: {"seq": 2, "status": "RETRAITE", "effective": "2027-06-01", "monthly": 2590.26, "form": "G060", "file": "R-000001", "changed": "2026-12-04", "user": "DESKBOT", "cancels": false}; confirmed True
  - calculation now: start 2027-06-01, 2590.26 a month

## Reconciliations computed again on the copy

- straight-through: ok: SIGN_OFF_EVERY_CASE on (as in the run), entered or mailed with no person 0 []
- status: ok: 1 files entered, listed [], failing []
