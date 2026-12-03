# Sources and their reuse terms

A source is committed to this repository only after its reuse terms are read and recorded here. A source whose
terms are unread or do not allow it is cited by section and URL, and its text is never committed. Rules are
written in this project's own words with the section they come from.

Status on 2026-11-25.

| Source | Supplies | Terms read | Commit | Notes |
|---|---|---|---|---|
| Supplemental Pension Plans Act, CQLR c R-15.1 (LégisQuébec) | the plan's governing law: early retirement (ss. 70-72), refund of small benefits (s. 66), the 50% rule (s. 60), spouse's pension (s. 87), transfers (s. 98) | no: the Québec copyright page did not answer | cite only | read once on 2026-11-25 (text "à jour au 15 octobre 2026"); the site refused an automated fetcher, so the product never fetches it |
| Regulation respecting supplemental pension plans, CQLR c R-15.1, r. 6 | the value basis: s. 67.4 names CIA SOP 3530 and 3540 and the mortality table promulgated 2015-06-09, sex-specific | no (as above) | cite only | read once on 2026-11-25 |
| Income Tax Regulations, C.R.C., c. 945, ss. 8504, 8517 (Justice Laws) | the maximum pension rule; the transfer limit and its factor table | yes: Reproduction of Federal Law Order, SI/97-5 | yes, marked unofficial | "Anyone may, without charge or request for permission, reproduce enactments", with due diligence on accuracy and not "represented as an official version" |
| CRA, "MP, DB, RRSP, DPSP, ALDA, TFSA limits, YMPE and the YAMPE" (canada.ca) | DB limit, YMPE and YAMPE by year | yes: canada.ca terms | yes, with title, URL and "a copy of the version available at" | non-commercial reproduction allowed. YMPE is the same figure as Québec's maximum pensionable earnings; this project takes it from the CRA page because Retraite Québec forbids reproduction without authorisation |
| Retraite Québec, key data pages | the same MPE figure | yes: its copyright page | no | "it is prohibited to reproduce ... without prior authorization"; cited only |
| Statistics Canada table 10-10-0122-01 | Government of Canada bond yields (v122542, v122544, v122553) | yes: Statistics Canada Open Licence | yes, with the licence's notice | `rules/rates-statcan.json`; series named by CIA SOP 3540.05 |
| Bank of Canada website and Valet API | the same yields at the source | yes: bankofcanada.ca/terms | yes, with attribution | request limits must be respected; fetches are cached |
| Canadian Institute of Actuaries, Standards of Practice, pensions (effective 2026-04-01), ss. 3530, 3540 | the value basis named by r. 6 s. 67.4 | read: the site states no terms beyond "All rights reserved" | cite only | summarized in this project's own words in `docs/legal-checks.md` |
| CIA, Canadian Pensioners' Mortality 2014, Tables 1: CPM 2014 Rates (CPM2014, CPM-B) | mortality for the s. 72 value check | as above | never committed | fetched at run time by the author's choice from the project's proposed options (2026-11-25), cached in an ignored folder and mounted read-only into the desk; its publication page, download link and sha256 (of the workbook read on 2026-11-25) are in `rules/sources.json`; `scripts/up.sh` fetches it if absent and refuses a file whose sha256 differs |
| Pension Benefits Standards Act, 1985 | not applicable | n/a | n/a | the fictional plan is registered in Québec, so the federal pension standards act does not govern it; the federal layer is the Income Tax Act and its Regulations |
| n8n `LICENSE.md` | the licence of the tool | yes | not copied | see `docs/n8n-notes.md` |
