# Reading path

The order to read this repository in, and for each stop what it does and why it is shaped that way.
**`docs/write-up.md`** tells the whole story once, from the process as it was to what production would still
need; this page is the map for reading the code behind it.

1. **`docs/problem.md`**: the process and what a first, throwaway version taught. Everything after it is
   built from it; each design choice below answers one of its findings.
2. **`plan/plan-text.md`**: the invented plan's rules, approved by the author on 2026-11-25. Every calculation and
   check cites a section of it. **`docs/worked-examples.md`**: four cases with every intermediate number, and the
   author's choices on the questions they raised. **`docs/legal-checks.md`**: the specification of the two legal
   checks and the premises they rest on.
3. **`docs/data-licences.md`**, **`rules/figures.json`**: which public sources are used, what their reuse terms
   allow, and the published figures (YMPE, defined benefit limit) with their attribution.
4. **`compose.yaml`**: the whole system on one page. Every service sits on a network with no route out; only the
   gateway can reach the model; the edge forwarder publishes three screens on one address (it must sit on a
   network with a route out to publish ports, and its code opens none). The desk's screens are served on their
   own port, so the edge never reaches the desk's API. n8n runs as a main process and a worker joined by Redis
   (queue mode), each with an external task runner. The project name and the ledger's folder come from `.env`,
   so two checkouts never act on each other's stack or keep two ledgers; `up.sh` refuses a project name another
   checkout's stack already uses.
5. **`services/gateway/gateway.py`**: the only holder of the model key and the one cost counter. It refuses
   before the call (unpriced model, run cap, month cap), so a refusal costs nothing and leaves no ledger row. The
   call's worst case is reserved under the lock first, so calls in flight count against the caps; an answer it
   cannot price (no usage, or a model it has no price for) is booked at the worst case and halts it, because a
   cap that reads such an answer as free could never fire. `tests/test_gateway.py` drives it against a fake
   provider.
6. **`n8n/build_workflows.py`** and **`n8n/workflows/`**: the three workflows. *Intake* turns mail and form
   submissions into cases. *Process case* asks the desk for the case's next step and starts there, so any case
   can resume after an outage or a reviewer's wait. *Error path* marks the failed case. The workflow files are
   written by the builder and imported by `scripts/up.sh`. The statement is mailed only after the desk records
   that mailing began, so a re-drive cannot mail twice without saying so.
7. **`services/desk/desk.py`**: the case register. It owns each case's state, and each step is accepted only
   from the state it expects (a 409 otherwise), so no step is recorded twice, and a per-case lease taken in
   `/start` refuses a second pass (steps do not yet check which pass holds the lease). It decides what "duplicate" means (a message's own id, else a fingerprint of its content; a
   failed case is resumed, a case in hand or finished is not), and reconciles the mailbox (by UIDVALIDITY and
   uid), the reviewer's queue (against n8n's waiting runs) and stalled cases against itself, so a lost case is
   found; a case whose lease is live is still being worked and is never called stalled. A robot status other than
   found or not found is an outage, never "member not found". Its reviewer's screens (class `UI`) are served on
   their own port, behind a sign-in with a generated local password, and each action carries a per-case token.
8. **`services/desk/calc.py`**: the rules. *What is clean* (plan 8.3) is checked against the old system's record,
   never against the model's confidence; every date the model read must be written in the request; a question
   mark in the member's text, or a second open request for the same member, sends the case to a person. The
   Income Tax Regulations s. 8504 limit applies to the unreduced pension, before the early-retirement
   reduction. Plan 5.3 counts complete months to the earlier of the 62nd birthday and the 85-point date (the
   author's ruling); both dates are computed, then counted.
   **`services/desk/statutes.py`**: the two legal checks of `docs/legal-checks.md`, written from that page; the
   readings the page leaves open are the same as the calculator's, whose documented readings its author read
   before finishing it (the README says what that means for the comparison).
   Income Tax Regulations s. 8503(3)(c)(ii) caps the early pension; Act s. 72 compares the value of the early
   pension with the value of the normal pension at the start date, at the four corners of the unknown spreads,
   with the CIA's mortality table read at run time (its sha256 checked, its layout checked, none of its values
   kept here) and Statistics Canada's bond yields (`rules/rates-statcan.json`). A check that fails, or cannot
   run, sends the case to a person with the rule cited; the statement names the month of rates used. Every
   reading the page leaves open is listed in `READINGS`. `tests/test_statutes.py` uses synthetic tables.
9. **`services/legacy/legacy.py`** and **`services/bot/bot.py`**: the old system, which has screens and no API,
   and the robot that reads and writes through those screens. The robot searches by the external reference
   before entering a case, so a rerun never enters it twice, and refuses a dossier under that reference whose
   member or amount differ.
10. **`verify/`**: the separate calculator that gives the expected amounts and its own legal checks. It shares
    no code with the desk, and refuses a CIA workbook whose sha256 differs from `rules/sources.json`.
11. **`labelled/generate.py`**, **`harness/run.py`**, **`docs/measurements/`**: the labelled requests with their
    truth, the harness that scores a run, and the reports. The harness gives the calculator the label's member
    and start date, never the desk's; a difference in amount is a difference, and the
    calculator refusing is counted as unverified, never as a match; the desk's legal checks are counted, and
    compared with the calculator's once it gives them, "not compared" until then (`tests/test_harness.py`); it
    prints every reconciliation and exits non-zero unless the run can be trusted; a field present on one side
    only is a difference. **`harness/mutated.py`**: the same members and dates on a deliberately broken plan
    (no reduction; 1% a month), where both sides must fail the targeted check and agree, because on the real plan
    every case passes and agreement on a pass says nothing about a failure. **`members/generate.py`**: 300
    invented members; held-out splits up to `heldout6` drew from the first 200, `heldout7` only from the other
    100. **`docs/prompt-log.md`**: each change to the reading prompt or the desk prompted by a measurement, and
    which split it spent.
12. **`scripts/`**: `up.sh` (one command), `check-listeners.sh`, `check-egress.sh` (structure, then a TCP probe
    by address from each service; a probe that did not run fails), `drill.sh` (failure drill, with
    `harness/drill.py`); **`tools/check_secrets.py`**: the pre-commit secret check, which also refuses any
    spreadsheet and any file with the CIA workbook's sha256.
13. **Termination (versions 1.2 and 1.3).** Read the section "Termination: what the spike taught" in `docs/problem.md`
    first: it is why the product has this shape. Then plan section 9 and **`docs/termination.md`**, the
    specification the desk and the separate calculator each follow, approved by the author on 2026-11-26 with its
    readings (R1 to R10) and the Rounding rule; section 11 (past the transfer cutoff), its four examples and readings R11 to R15
    were approved on 2026-11-26, R17 (plan 9.3) and R18 (plan 2.4) ruled the same day, and their drafting and the page's last items approved on 2026-11-27; **`docs/termination-examples.md`**,
    four approved worked cases with every intermediate number (from `tools/termination_examples.py`) and, after
    them, the section 11 examples, whose figures the tool takes from the separate calculator; `plan/plan-data.json`, the plan's FICTIONAL degree of
    solvency; `rules/itr-8517.json`, the transfer limit's factor table.
    - **`services/legacy/legacy.py`** gained the employment screen (F9=EMPLOI, its own table so an older database
      gains it), and **`services/bot/bot.py`** reads it: the desk can only check a stated last day against a record
      the robot can see on a screen.
    - **`services/desk/calc.py`** `assess_termination`: every termination goes to review (plan 9.12) with its
      reasons, including a last day the record does not confirm (R10); a retirement request from a member whose
      employment has ended also goes to review, because the retirement path would credit service to the
      retirement date.
    - **`services/desk/termination.py`**: the transfer cutoff, the frozen-points reduction, the commencement dates,
      the value at each date (interest only before it, Act s. 86), SOP 3530.06, the two ends of the band, then the
      Rounding rule's pieces (s. 143, s. 8517, s. 66). Rates must be the exact month before (no fallback, unlike the
      s. 72 check). The pension comes from `calc.accrual`, the one implementation of plan 4.1, as an exact
      fraction, so a true half cent rounds up (binary floats put some a hair below); the retirement path uses it
      too. Two guards refuse a range the band ends do not bound (a SOP 3530.06
      branch that differs between them, or a high end above the low): no range, no statement. A member past the
      cutoff gets no value: `immediate()` lists every start date with its reduction and amount for the r. 6
      s. 58(5) statement: the dates offered are after the day the request was received (plan 9.3, R17), while the
      value stays at the termination date. `calc.accrual` weighs each FAE year by its months of membership (plan
      2.4, R18). `drafted()` in
      `desk.py` decides whether the reviewer's screen offers approval: a range,
      or those options.
    - **`services/desk/termination_statement.py`**: the s. 113 statement, each line citing r. 6 s. 58 or the SOP
      3550 disclosure it answers; `render_immediate` is the 58(5) statement for a member past the cutoff (start date,
      amount and reduction, the choices, the items that are none for this plan).
    - **`n8n/build_workflows.py`**: a second form (termination), the type T entry, and the robot's own error text
      carried to the case; `tests/test_workflows.py` fails when the export differs from the build (the spike's
      failure).
    - **`labelled/generate.py`** `build_term` and **`harness/run.py`** `termination_row`: the termination splits
      (members 301 to 400 and, from version 1.3, 401 to 500, new by design: some recent joiners, many with a last day
      on record), each request with
      the contract the separate calculator takes; the harness compares on the label's member and request, never the
      desk's inputs (past the cutoff: the pension, the dates and every start option), and keeps the desk's figures in the measurement file so a later calculator can be compared
      without resending.
