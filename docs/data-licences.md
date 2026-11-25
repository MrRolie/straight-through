# Sources and their reuse terms

A source is committed to this repository only after its reuse terms are read and recorded here. A source whose
terms are unread or do not allow it is cited by section and URL, and its text is never committed. Rules are
written in this project's own words with the section they come from.

Status on 2026-11-25.

| Source | Supplies | Terms read | Commit | Notes |
|---|---|---|---|---|
| Supplemental Pension Plans Act, CQLR c R-15.1 (LégisQuébec) | the plan's governing law: early retirement (ss. 70-72), refund of small benefits (s. 66), the 50% rule (s. 60), spouse's pension (s. 87), transfers (s. 98) | no: the Québec copyright page did not answer | cite only | read once on 2026-11-25 (text "à jour au 15 octobre 2026"); the site refused an automated fetcher, so the product never fetches it |
| Regulation respecting supplemental pension plans, CQLR c R-15.1, r. 6 | how values are reported; the actuarial basis it points to | no (as above) | cite only | the section fixing the value of benefits is still to be located |
| Income Tax Regulations, C.R.C., c. 945, ss. 8504, 8517 (Justice Laws) | the maximum pension rule; the transfer limit and its factor table | yes: Reproduction of Federal Law Order, SI/97-5 | yes, marked unofficial | "Anyone may, without charge or request for permission, reproduce enactments", with due diligence on accuracy and not "represented as an official version" |
| CRA, "MP, DB, RRSP, DPSP, ALDA, TFSA limits, YMPE and the YAMPE" (canada.ca) | DB limit, YMPE and YAMPE by year | yes: canada.ca terms | yes, with title, URL and "a copy of the version available at" | non-commercial reproduction allowed. YMPE is the same figure as Québec's maximum pensionable earnings; this project takes it from the CRA page because Retraite Québec forbids reproduction without authorisation |
| Retraite Québec, key data pages | the same MPE figure | yes: its copyright page | no | "it is prohibited to reproduce ... without prior authorization"; cited only |
| Statistics Canada table 10-10-0122-01 | Government of Canada bond yields | yes: Statistics Canada Open Licence | yes, with the licence's notice | series identifiers not yet confirmed |
| Bank of Canada website and Valet API | the same yields at the source | yes: bankofcanada.ca/terms | yes, with attribution | request limits must be respected; fetches are cached |
| Canadian Institute of Actuaries, Standards of Practice, pensions (effective 2026-04-01) and its mortality table | the commuted value basis | no: only "All rights reserved" was found | cite only | needed by any value calculation (s. 60, s. 72, s. 98) unless the plan's design avoids it |
| Pension Benefits Standards Act, 1985 | not applicable | n/a | n/a | the fictional plan is registered in Québec, so the federal pension standards act does not govern it; the federal layer is the Income Tax Act and its Regulations |
| n8n `LICENSE.md` | the licence of the tool | yes | not copied | see `docs/n8n-notes.md` |
