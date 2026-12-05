# Reading path

The order to read this repository in, and for each stop what it does and why it is shaped that way.
**`docs/write-up.md`** describes the whole system once, with a glossary of the terms used here; this page is the
map for reading the code behind it. To see it working without installing anything, start with `docs/demo/`: two
short videos, six stills and the two statements as mailed.

1. **`docs/problem.md`**: the process, and what the first, throwaway builds (the spikes) showed. The product was
   written from this file, not from the spikes' code; each design choice below answers one of its findings.
2. **`plan/plan-text.md`**: the invented plan's rules, the project's text, the author choosing among its options on
   2026-11-25. Every calculation and
   check cites a section of it. **`docs/worked-examples.md`**: four cases with every intermediate number, and the
   author's choices on the questions they raised. **`docs/legal-checks.md`**: the specification of the two legal
   checks and the premises they rest on.
3. **`docs/data-licences.md`**, **`rules/figures.json`**: which public sources are used, what their reuse terms
   allow, and the published figures (YMPE, defined benefit limit) with their attribution.
4. **`compose.yaml`**: the whole system on one page. Every service but the gateway and the edge sits only on a network
   with no route out; only the gateway can reach the model. The edge, a small forwarder, publishes three ports on one
   address: it must sit on a network with a route out to publish ports, and its code opens no connection. The desk's
   screens are served on their own port, so the edge never reaches the desk's API. n8n runs as a main process and a
   worker joined by Redis (queue mode), each with an external task runner. The project name and the ledger's folder come
   from `.env`; `up.sh` refuses a project name another checkout's stack already uses. **`docs/running.md`** is the
   reference for every setting, port and secret.
5. **`services/gateway/gateway.py`**: the only holder of the model key and the one cost counter. It refuses
   before the call (unpriced model, run cap, month cap), so a refusal costs nothing and leaves no ledger row. The
   call's worst case is reserved under the lock first, so calls in flight count against the caps. An answer it
   cannot price (no usage, or a model it has no price for) is booked at the worst case and halts it, because a
   cap that reads such an answer as free could never fire. `tests/test_gateway.py` drives it against a fake
   provider.
6. **`n8n/build_workflows.py`** and **`n8n/workflows/`**: the four workflows. *Intake* turns mail and form
   submissions into cases; a form's fields go to the desk directly, and only a non-empty comment box reaches the
   model. *Process case* asks the desk for the case's next step and starts there, so any case can resume after an
   outage or a reviewer's wait. *Error path* marks the failed case. *Recompute* asks the desk each morning which
   estimated statements are due a year-end recompute and hands each case to *Process case* (stop 15). The
   workflow files are written by the builder and imported by `scripts/up.sh`. The statement is mailed only after the desk records that mailing began, so
   running a failed case again cannot mail twice without saying so.
7. **`services/desk/desk.py`**: the case register.
   - It owns each case's state, and each step is accepted only from the state it expects (HTTP 409 otherwise), so
     no step is recorded twice.
   - A per-case lease taken in `/start` refuses a second pass over a case. Steps after the start do not yet check
     which pass holds the lease.
   - It decides what "duplicate" means: a message's own id, else a fingerprint of its content. A failed case is
     resumed; a case in hand or finished is not.
   - It reconciles the mailbox (by UIDVALIDITY and uid), the reviewer's queue (against n8n's waiting runs) and
     stalled cases, so a lost case is found. A case whose lease is live is still being worked and is never called
     stalled.
   - A robot status other than found or not found is an outage, never "member not found".
   - Its reviewer's screens (class `UI`) are served on their own port, behind a sign-in with a generated local
     password, and each action carries a per-case token.
8. **`services/desk/calc.py`**: the rules. *What is clean* (plan 8.3) is checked against the old system's record,
   never against the model's confidence. Every date the model read must be written in the request (`written`):
   the text is read as words, and a date counts only when one unbroken run names its day, month and year, in
   figures, in words or with an abbreviated month, and no number continues the run. It is shaped this way because
   the first version matched substrings and both missed dates written in words and found a 15 July as a 1 July
   (`docs/problem.md`, "Reviewer drafts", item 2). A month with a year stands for its 1st only when no other day is
   near it (`month_alone`: a look-back over the words that join a day to its month, and a window of a few tokens on
   both sides); the look-back alone, the first fix, still read "the 15th in July 2027" as 1 July, so the two are
   kept as separate parts, each with a mutant. Words beside a slash date count as its meaning only on the same line
   and across linking words (`glosses`, `GLOSS_LINKS`): an allow-list, because a list of words to refuse ("not",
   "or") kept missing the next one ("vs", "unless"). `assess` looks for dates in the lines the member did not quote
   (`member_words`) and refers a retirement request with a second possible start date (`other_start_dates`), an
   alternative beside it (`start_alternatives`) or another month named alone (`bare_months`), because the check
   finds that a date is written, not whose it is. These are word lists, and `docs/problem.md` (item 2) says where
   they stop.
   `other_start_dates` collects more loosely than `written` accepts (`named_in_words(..., strict=False)`): a rule
   that refers must not inherit the refusals of a rule that accepts.
   `tests/test_written.py` is its table, with the loosened copies it must catch. A question
   mark in the member's text, or a second open request for the same member, sends the case to a person. The
   Income Tax Regulations s. 8504 limit applies to the unreduced pension, before the early-retirement reduction.
   Plan 5.3 counts complete months to the earlier of the 62nd birthday and the 85-point date (the author's
   choice from the project's options); both dates are computed, then counted.
   **`services/desk/statutes.py`**: the two legal checks of `docs/legal-checks.md`, written from that specification.
   - The readings it leaves open are the same as the separate calculator's. The agent sessions that wrote the desk
     read the calculator's documented readings, not its code, before finishing this file. The README and
     the write-up say what that means for the comparison.
   - Income Tax Regulations s. 8503(3)(c)(ii) caps the early pension. Act s. 72 compares the value of the early
     pension with the value of the normal pension at the start date, at the four corners of the unknown spreads.
   - The CIA's mortality table is read at run time: its sha256 and layout are checked, and none of its values is
     kept here. Statistics Canada's bond yields are committed (`rules/rates-statcan.json`).
   - A check that fails, or cannot run, sends the case to a person with the rule cited; the statement names the
     month of rates used. Every reading the specification leaves open is listed in `READINGS`. `tests/test_statutes.py`
     uses synthetic tables.
9. **`services/legacy/legacy.py`** and **`services/bot/bot.py`**: the simulated old system (ENCLUME, an invented
   name), which has screens and no API, and the robot that reads and writes through those screens. The robot
   searches by the case's reference before entering a case, so a rerun finds the dossier it already entered, and
   refuses a dossier under that reference whose member, amount, type or date differ. A "system busy" screen
   (SYS-503) on a screen it only reads (a GET) is loaded again after a back-off of 0.5, 1 and 2 s, up to four loads
   (`goto`); then the whole read or entry is started again, up to four times (`retrying`), before the robot answers
   "old system busy after 4 tries", an outage. A busy answer to the entry's confirm (a POST) is never sent again in
   place: the entry starts again from its search by reference. Shaped so because restarting the whole read on any
   busy screen gave up on 55 of 20,000 lookups at the shipped 5% busy rate, and 0 of 20,000 now
   (`harness/robot_busy.py`, `docs/measurements/robot-busy-20261203.md`); `tests/test_records.py` `TheOldSystemBusy`.
10. **`verify/`**: the separate calculator that gives the expected amounts and its own legal checks. Separate agent
    sessions of the same model family wrote it from the same specification, without reading the desk's code. It
    shares no code with the desk, and refuses a CIA workbook whose sha256 differs from `rules/sources.json`.
11. **`labelled/generate.py`**, **`harness/run.py`**, **`docs/measurements/`**: the labelled requests with their
    truth, the harness that scores a run, and the reports.
    - The harness gives the calculator the label's member and start date, never the desk's. A difference in amount
      is a difference, and the calculator refusing is counted as unverified, never as a match.
    - A field present on one side only is a difference (`tests/test_harness.py`).
    - It prints every reconciliation and exits non-zero unless the run can be trusted.
    - `build_hard` (version 2.3) writes the `hard_dates` split: every date abbreviated, in words or glossed, with the
      generator's own words for numbers and months, kept apart from the desk's so that a form the date check lacks
      shows as a referral. It was generated after the check was frozen.
    - **`harness/date_check.py`**: a run's recorded readings judged by the date check before version 2.3 (a verbatim
      copy, kept only for this) and as it is now, each case routed again from its recorded reasons, with no model
      call. It shows what the check changed apart from what the model did differently between runs.
    - **`harness/statement_ask.py`** (version 2.5): the same shape for R81 as amended. The rule can only clear a
      question, so the desk before it is computed exactly from a run's records (any reading in `member_questions`
      sends the case to a person), and the page counts clean requests held back by a false question before and
      after, and every real question the gate let through. `build_ask` writes its split, `term_ask`, on members
      clean when confirmed, so a missed question goes out rather than hiding behind another reason.
    - **`harness/mutated.py`**: the same members and dates on a deliberately broken plan (no reduction; 1% a
      month), where both sides must fail the targeted check and agree, because on the real plan every case passes
      and agreement on a pass says nothing about a failure.
    - **`members/generate.py`**: 2,800 invented members. Retirement splits up to `heldout6` drew from members 1 to
      200, `heldout7` from 201 to 300, `heldout8` from 2401 to 2800 (version 2.9, drawn as 1 to 300 are: active members
      with no last day, since the termination pools' shape would send most retirements to a person by plan 9.3); the
      termination splits draw from 301 to 400 and 401 to 500, `term_heldout3` from 501 to 800, `term_ask` from 801 to
      1600, and `term_heldout4` and the drafts' splits from 1601 to 2400. Each pool was added after the ones before,
      which stay byte for byte as they were (`tests/test_recompute.py` pins 1-500 and 1-800; `tests/test_splits.py`
      regenerates every committed split from them).
    - **`docs/prompt-log.md`**: each change to the reading prompt or the desk prompted by a measurement, and which
      split it spent. **`docs/measurements/history.md`**: every run in order, and how to read the changes of method
      between them.
12. **`scripts/`**: `up.sh` (one command, with the settings checks `docs/running.md` lists), `check-listeners.sh`,
    `check-egress.sh` (structure, then a TCP probe by address from each service; a probe that did not run fails),
    `drill.sh` (the failure drill, with `harness/drill.py`: its sends with no person are web forms no model reads,
    so a model's reading never fails a step that guards something else; `tests/test_drill.py`). **`tools/check_secrets.py`**: the pre-commit secret
    check, which also refuses any spreadsheet and any file with the CIA workbook's sha256.
    **`tools/demo_capture.py`**: the script that recorded `docs/demo/` on a fresh stack. **`tools/fetch_mail.py`**:
    saves one member's mail and PDF statements from the local mail catcher.
13. **Termination (versions 1.2 and 1.3).** Read the section "Termination: what the spike taught" in
    `docs/problem.md` first: it is why the product has this shape. Then plan section 9 and
    **`docs/termination.md`**, the specification the desk and the separate calculator each follow. It is the
    project's; the author chose among its proposed options: to keep it with its readings R1 to R10 and its rounding
    rule as drafted on 2026-11-26, and section 11 (past the transfer cutoff), its four examples and readings R11 to
    R15 the same day; R17 (plan 9.3) and R18 (plan 2.4) that day; and to keep their drafting and the specification's
    last items as drafted on 2026-11-27. No person checked its readings or figures line by line.
    **`docs/termination-examples.md`**: four worked cases with every intermediate number (from
    `tools/termination_examples.py`), then the section 11 examples, whose figures the tool takes from the separate
    calculator. `plan/plan-data.json`: the plan's FICTIONAL degree of solvency. `rules/itr-8517.json`: the
    transfer limit's factor table.
    - **`services/legacy/legacy.py`** gained the employment screen (F9=EMPLOI, its own table so an older database
      gains it), and **`services/bot/bot.py`** reads it: the desk can only check a stated last day against a record
      the robot can see on a screen.
    - **`services/desk/calc.py`** `assess_termination`: the termination's reasons, including a last day the
      record does not confirm (R10), then the two steps of plan 9.12 as amended on 2026-12-02 (below): the
      separate calculator's run and the gate. A retirement request from a member whose employment has ended goes
      to review, because the retirement path would credit service to the retirement date.
    - **`services/desk/second.py`** and **`services/desk/verify_call.py`**: the second calculator at run time.
      `verify/termination.py` runs in a process of its own (`python -I`, from its own folder, so the desk's code
      cannot be imported there), given only the record the robot read and the request, never a figure the desk
      computed; `second.pairs` lists every figure the statement prints and the dates behind them, each brought to
      the precision printed. A difference, an error or a reason of its own is not agreement. Shaped this way
      because the agreement is only worth something while the two stay apart: the module names even collide
      (both have a `termination.py`), so an import in the desk's process could have run the wrong one.
    - **`services/desk/straight.py`**: the gate (readings R77 to R86 in `readings.py`, the project's reading). Each check
      reads the facts (the record, the fields read, the member's other cases), not the desk's reasons, and the case
      is clean only when every name in `REQUIRED` is present and holds, so a check removed by mistake sends cases
      to the reviewer instead of letting them through (`tests/test_straight.py` drops each in turn). The desk's
      `entered` step refuses a clean termination without that record, and `POST /reconcile/straight-through`
      lists any.
      Its question check (R81) and `calc.assess` decide "does the member ask something" by one function,
      `calc.asks_a_question` (version 2.5): on a termination, a reading whose whole text only asks for the statement
      the desk drafts anyway (`calc.statement_ask`, fixed forms) is not a question. It is a code rule on the model's
      text, not a prompt change, because it measured better on the tune splits (a prompt line left 14 of 78 such
      readings, the rule 0) and leaves every other reading as it was; it is whole-text and fixed-form so that it can
      only clear the request itself and a doubt keeps the question (`tests/test_statement_ask.py`: the table, the
      loosened copies it must catch, the whole case). It must be applied in both places: clearing it in one alone
      frees nothing, since the other's reason or stop remains. The model's text is not enough on its own: the
      member's own words must hold a listed form too, and nothing else but sentences the desk accounts for
      (`member_asks_only_for_statement`, the allow-list `ACCOUNTED`), because the model once turned a wording outside
      the forms into one inside them, and a paraphrase can drop what else was asked. An allow-list, not a list of
      asking words: a list of what may be refused kept missing the next wording (as the date check's gloss rule had).
      Nothing in it deletes characters (`name_key` sets aside only accents and case, so a name followed by another
      script is not the name), its slots take only the plan's employer and the record's spouse, and a ">" line, which
      it does not read, keeps the question (`own_lines`). A rule that clears a stop rests on the member's words.
    - **`services/desk/printed.py`** (added after the review of 2026-12-02): the statement as mailed, read back. The
      comparison in `second.py` works on the stored calculation, before rendering; this renders it with the code that
      mails it and checks each row's printed figures against the separate calculator's. It knows a row only by the
      section its label cites and a figure only by its printed shape, so it does not share the renderer's mistakes;
      `tests/golden/termination-statement-*.html` pins the rendering itself.
    - **Version 2.6: the author's choices of 2026-12-02 from the project's proposed options** (`docs/termination.md`
      sections 8, 9, 11 and 11.1; the settings in `readings.py`; R87 to R89 the project's reading, R88 and R89
      adopted on 2026-12-03). Read in this order:
      - **`services/legacy/legacy.py`** F11 (`/mbr/inscr`) and **`services/bot/bot.py`** `read_register`: the old
        system's register of early benefits, seizures, transfers and partitions, transfers in and purchases of
        service, seeded from `members/generate.py` `benefit_records` (a stream of its own per member, so every member
        is as before). The robot returns `[]` only when the register's own total of 0 and its AUCUNE INSCRIPTION line
        say so; anything it cannot read whole is null with a note. Shaped so because the year-end screen's fail-safe
        (a missing table reads as "nothing final") would here read as "none, confirmed": the one direction the choice
        forbids. `tests/test_records.py` alters the screen in each way and checks a record is never read as none.
      - **`termination.py`** `record_reasons`, `band_value`, `refund_test` and `immediate`: the register's reasons on
        every termination (R87); the value computed once, the same way, before and past the cutoff (R88), and the
        s. 66 test run on it past the cutoff too; the s. 8517 reason now behind a setting, off. **`straight.py`**
        `no_benefit_record`, the gate's own check of the register, apart from the desk's reasons (R83 overlaps it on
        purpose).
      - **`termination_statement.py`** `adjustments`, `transfers_in`, `refund_past_cutoff`: the 58(5)(b), (g) and
        58(2) lines past the cutoff, from the register and the test, never the value (R15, R89). **`printed.py`**
        `LABELS_PAST`, `expected_past`: the 58(5) statement read back, the register rows against the register read;
        `tests/golden/termination-past-cutoff-*.html` pins its prose.
      - **`second.py`** `valued`: past the cutoff the value at both ends, the rates and the form are compared too,
        though not printed, because the s. 66 answer rests on them. **`verify/termination.py`**: the same value past
        the cutoff (T16), no blanket reason there any more.
      - **`labelled/generate.py`** `term_route` (the register and the value past the cutoff decide the label;
        `attach_records`) and `term_heldout4`; **`harness/run.py`** `--truth-now` scores a spent split by today's rule.
        The rule is versioned (`RULES`, `SPLIT_RULE`): `term_heldout3` and `term_ask` keep rule "2.5", the one they were
        labelled (and `term_ask`'s members chosen) with, so **`tests/test_splits.py`** can regenerate every committed
        split byte for byte; a label rule changed without keeping the old one fails it.
      - **`readings.PAST_CUTOFF_STRAIGHT_THROUGH_R88`**, on since 2026-12-03 (version 2.8): the release of a case past
        the cutoff rests on R88 and R89, the project's reading, adopted that day, so such a case goes out with no
        reviewer when the register is read in full and empty, the s. 66 test says no, and nothing else stops it. Off,
        every such case goes to the reviewer (`termination.immediate` adds the reason, and the gate's own check
        `straight.no_unapproved_reading` holds it even with every desk reason off); the check keeps its name because
        run records carry it. Both calculators value on R88's basis, so their agreement cannot test it. The gate's
        own `straight.no_refund_right` (2.8) holds any s. 66 answer but "no" apart from the desk's reason, so a
        refund right past the cutoff is held twice, as the register is.
        **`harness/r88_hold.py`** judges a run's recorded cases again with it on and off, no model call; on must
        reproduce the run.
      - **The register read again before mailing**: `bot.py` `read_register_screen` (also `GET /member/<no>/register`),
        the n8n node "Read the register again (screens)" on every route into "Prepare mail", and `desk.register_changed`
        at the mailing step (the read must be the case's own member, `same_member`): a changed or partial read sends
        the case back to the reviewer judged again on the new read (`desk.judged_again`: new reasons, gate, draft and
        read-back, so the stale draft cannot be approved), its entry kept; the desk's
        `error` handler then starts the pass to the reviewer instead of marking a failure. Shaped so because a case
        that waits days for the reviewer was decided on a register read days before its mail.
    - **`services/desk/termination.py`**:
      - the transfer cutoff, the reduction with points frozen at termination, and the start dates;
      - the value at each date. Before the pension starts there is no mortality discount, because the Act's s. 86
        death benefit equals the value itself;
      - SOP 3530.06, the two ends of the spread band, then the pieces of the rounding rule (s. 143, s. 8517,
        s. 66). Rates must be those of the exact month before; there is no fallback, unlike the s. 72 check;
      - the pension comes from `calc.accrual`, the one implementation of plan 4.1, as an exact fraction, so a true
        half cent rounds up (binary floating point puts some a hair below). `calc.accrual` weighs each year of
        final average earnings by its months of membership (plan 2.4, R18). The retirement path uses it too;
      - two guards refuse a range the band's ends do not bound (a SOP 3530.06 branch that differs between them, or
        a high end above the low): no range, no statement;
      - a member past the cutoff gets no value. `immediate()` lists every start date with its reduction and amount
        for the r. 6 s. 58(5) statement. The dates offered are after the day the request was received (plan 9.3,
        R17), while the value stays at the termination date.

      `drafted()` in `desk.py` decides whether the reviewer's screen offers approval: a range, or those options.
    - **`services/desk/termination_statement.py`**: the s. 113 statement, each line citing r. 6 s. 58 or the SOP
      3550 disclosure it answers. `render_immediate` is the s. 58(5) statement for a member past the cutoff: start
      date, amount and reduction, the choices, and the items that are none for this plan. `member_rows` holds the
      lines every statement carries, the retirement statement included: the information used (58(10)), the annuity
      purchasing policy (58(11)) and the member's rights to the data used and the plan's documents (Act ss. 113,
      114). The retirement statement (`statement()` in `desk.py`) also gives the survivor amount (58(4)(c.2)) and
      the spouse's waiver (Act s. 88.1) where there is a spouse, and, when a final-average-earnings year was not yet
      marked final in the old system, that the pension is an estimate confirmed after that year's last pay (plan 2.4,
      R30; `calc.estimated_years`, R36). The recomputation once that year closes is stop 15.
    - **`n8n/build_workflows.py`**: a second form (termination), the termination entry in the old system, and the
      robot's own error text carried to the case. `tests/test_workflows.py` fails when the export differs from the
      build (the spike's failure).
    - **`labelled/generate.py`** `build_term` and **`harness/run.py`** `termination_row`: the termination splits,
      drawn from members new by design (some recent joiners, many with a last day on record). Each labelled request
      carries the inputs the separate calculator needs. The harness compares on the label's member and request,
      never on the desk's inputs (past the cutoff: the pension, the dates and every start option), and keeps the
      desk's figures in the measurement file so that a later calculator can be compared without sending the
      requests again.
14. **The member's answer to the termination statement (version 2.0).** Read the section "Election: what
    the spike taught" in `docs/problem.md` first, then **`docs/termination.md` section 12**, the specification, whose
    readings R19 to R28 are the project's, kept as drafted by the author's choice of 2026-12-01.
    - **`services/desk/readings.py`**: every reading the answer rests on, one named setting each with its R number (the
      local clock, receipt of the statement, day counting, the acceptance, the windows, the spouse, the "keep"
      confirmation, the refund formulas, and open question 4, whether every answer goes to the reviewer). A different
      reading is a one-line change there. It is shaped this way because the code was built before the author chose
      among the readings (2026-12-01: all kept as drafted, plan 9.13 adopted, every answer to the reviewer); the choice
      changed no setting.
    - **`services/desk/election.py`**: the windows (a pure function of dates), the check, and the document mailed.
      `assess` is called from `calc.assess` after the checks every request goes through (plan 8.3, each date read
      must be written in the message, a question mark goes to a person), so no path can skip them: the spike's answer
      path skipped them. A stop (a wrong member, an unsent statement, a choice not offered, a closed window, a transfer
      with no destination or acceptance, a value already being paid) leaves the calculation with the reasons and no
      figure from the statement. `drafted()` is then false, so the reviewer's screen has no approve control and no
      confirmation. `decide` in `desk.py` refuses an approval anyway and checks the stops again. The spike's flag
      showed the reviewer a confirmation carrying another member's figures.
    - **The reference.** The termination statement prints the case's `ST-` reference (`reference_line` in
      `termination_statement.py`). The desk matches the answer on it, never on its own row number, which a desk
      reset renumbers. The retirement statement is unchanged (`tests/golden/`).
    - **One local clock.** `desk.arrival_date` and `first_event` give every legal date as the Québec calendar date
      (R27). The spike's answer sent at 20:48 local time was received "tomorrow" in UTC.
    - **When it arrived (version 2.2).** `desk.arrival` dates a request by its own channel's time: an email by the
      mail server's receipt time (`mailbox_facts` reads its INTERNALDATE), a form by n8n's `submittedAt`. Only when
      neither can be read does it fall back to when the desk registered it, and it records that on the case
      (`received_from`, `received_note`; `received_line` on the reviewer's page). The desk's own time was the wrong
      instant: a day-90 answer that arrived at 23:50 and was registered after midnight was refused as day 91.
      `tests/test_arrival.py`.
    - **A transfer's vehicle and acceptance must be the member's own words (version 2.2).** `election.unsupported`
      checks what the model read against `own_words(text)`: the message less what it quotes (">" lines, the original
      under an attribution line, a forwarded header or a rule line), because the desk's own statement mail says
      "is attached" and a reply quotes it, and less any of the desk's own sentences pasted without a mark
      (`desk.desk_texts`: its mails and the statement the answer names). `says` skips a word with a negation before
      it in its clause ("not attached", "no acceptance letter attached", "a LIF, not a LIRA"); another pension plan needs a new or other employer's plan, never the plan being
      left. A field with no support is a stop (12.4, stops 7 and 8), so the model alone cannot put an approve control
      on the reviewer's screen. The model still reads the whole message, quote included, since the reference may only
      be there. Measured on `elect_ground`, a held-out split of quoted replies, negations and the plan being left
      (README, "Transfers").
    - **The gateway's second reading** (`ELECTION_SYSTEM`), chosen by the desk (`model_kind`), so the measured prompt
      is sent unchanged for every other request. Measured from version 2.2: `labelled/generate.py` (`build_elect`)
      writes answers with their labels, `harness/elections.py` sends them to a stack and scores the fields and the
      reviewer's approve control (`docs/prompt-log.md`, 2026-12-01).
    - **`n8n/build_workflows.py`**: the answer form (`election-reply`) and the reading's kind. **`services/legacy/legacy.py`**
      takes the answer as a dossier of type X, D or B; nothing links it to the T dossier.
    - **`verify/election.py`** writes the window arithmetic again, from section 12.2.
      `tests/test_election.py` compares the two at every edge of every generated member's windows and shows a mutant
      failing. Agreement cannot catch an error both copies share, so one test also checks each side against the page:
      an answer within 90 days of the statement is in the first window, even where the cutoff window holds it too.
      The known limits are in section 12.10.
15. **The year-end recompute of an estimated pension (version 2.1).** Read the last section of
    `docs/worked-examples.md`, "Year-end recompute", first: the specification and readings R31 to R36, the project's,
    chosen by the author from its proposals on 2026-12-01, each the recommended option (R36 built: a year is an estimate until the old system marks it final).
    - **`members/generate.py`** `year_end`: the payroll's year-end file, invented and seeded per member so that
      members 1 to 500 are unchanged (`tests/test_recompute.py` checks their hash). It gives the base salary paid, a
      bonus apart, and the reason (leave, a raise paid back, nothing), and leaves a few members out.
    - **`services/legacy/legacy.py`** screen 04 and F10, **`services/bot/bot.py`** `read_member`: the old system
      posts the year-end file for a whole year at once, and the robot reads the year-end screen into the record
      (`year_end`). The desk never reads the payroll file itself: a figure counts only once the old system shows it.
    - **`services/desk/readings.py`**, R31 to R36: one named setting each, as for the election.
    - **`calc.estimated_years`** (R36): which years are an estimate, from the year-end screen the robot read (F10;
      the simulated old system shows the years before the payroll file's year final), not from the calendar; a record
      without that screen makes every year an estimate. A mark counts only when it is True and shows the earnings
      screen's figure to the cent (`mark_disagrees`; else an estimate, and the reviewer sees both figures), and the
      robot reads F10 before F8 (`services/bot/bot.py`, tested against the simulated old system's own pages in
      `RobotReadsTheYearEnd`). `desk.retirement_rows` words the Estimate row for a year that
      is over but not final; `tests/golden/retirement-estimate-november-*.html`, written with the code before R36,
      shows the November statement unchanged. `verify/year_end.open_years` says the same from the plan sentence.
    - **`services/desk/recompute.py`**: when a year counts as closed, the payments made at the estimate (`recount`:
      the reviewer's page and the unmailed statement are counted to the desk's day, `desk.shown`; an approval carries
      the count it saw and is refused once a payment has been made since; a payment between approval and mailing sends
      the case back to the reviewer, so what is approved is what is mailed), the s. 163.1
      offset (its limit cut to the cent, never rounded up past the Act's ceiling), the check (`assess`) and the two
      documents (the revised statement, the confirmation). `assess` is
      reached from `calc.assess`, so the checks every request goes through run first. It recomputes from the record
      the statement used with only the estimated years' earnings replaced, so a change elsewhere in the record (a
      corrected date of birth, another year's earnings) is a reason for the reviewer and never a silent new amount.
    - **`services/desk/desk.py`**: `recompute_scan` opens one case per due statement, under a request id built from
      the statement's reference and years, so a second scan or a resumed run finds it instead of opening another; an
      overdue final figure opens an alert case apart (no approve control), so the recompute itself keeps waiting.
      `reconcile_recompute` fails while a due statement has no recompute or an overdue one has no alert. `expected`
      lets only a confirmation be mailed with no entry in the old system; every other case is mailed only once
      entered, whatever `next_step` says. `today()` is the one legal "today",
      settable only when the desk runs with `DESK_CLOCK_SETTABLE=1` (the end-to-end run). The retirement statement is
      split into `retirement_rows` so that the revised statement reuses its lines; `tests/golden/` shows the first
      statement unchanged.
    - **`n8n/build_workflows.py`**: the *Recompute* workflow (a Schedule Trigger at 06:00 and a webhook for tests),
      and *Process case*'s two IF nodes replaced by switches on the desk's next step (enter, queue, send).
    - **`verify/year_end.py`** writes the payments, the offset and the recompute again from the specification, on the
      separate calculator's own pension (`verify/oracle.py`). `tests/test_recompute.py` compares the two over 7,134
      cases: each member in the payroll file at two retirement dates and three recompute days (one of its own,
      through 2028), and, on groups of 120 members, a long unpaid leave counted late, two estimated years, pensions
      that started in 2026, a base salary a few cents off the rate (the annual moves, the monthly not) and R31's
      fixed date; each case is counted again 1 to 75 days later. Every branch of the s. 163.1 limit occurs; seven
      mutants fail it; the hand-worked example R and three s. 163.1 figures worked by hand are checked against both. Agreement cannot catch an error both copies share, and the same
      session wrote both: the hand-worked figures are the check on the page.
16. **The reviewer's drafts (version 2.7).** Read the section "Reviewer drafts: what the spikes taught" in
    `docs/problem.md` first: items 1 to 8 are the requirements, and its outcome gives the counts. Every case the desk
    routes to the reviewer gets a draft. Code decides the resolution, a template writes the letter, and a model only
    chooses which plan sections answer a member's question; the letter prints their text. Nothing is sent without the
    reviewer's act.
    - **`services/desk/readings.py`**, "The reviewer's drafts": the table (`FAULT_RESOLUTIONS`), one named setting per
      fault. It holds the resolution, what the letter asks and whether a letter is mailed, from the project's readings
      R37 to R47, chosen by the author from its proposals on 2026-12-02, and R-D4 (version 2.8, the project's reading:
      a record on the old system's register is referred to the specialist, no letter, since the record changes the
      benefit, r. 6 s. 58(5)(b), (g)). `RESOLUTION_ORDER` is R52 (two faults: wrong person first, then decline, refer,
      ask, approve) and `REFER_ORDER` is R49 (an unconfirmed last day goes to the employer before the specialist). Three
      settings are the project's own reading:
      - `STATEMENT_REASONS_WAIT` (R-D1): a statement's own lines wait under a resolution that mails no statement.
      - `MODEL_NOTE_STOPS_DRAFT` (R-D3): the reading model's note is shown on the draft, never a stop for it.
      - `MODEL_ANSWERS_QUESTIONS` and `ANSWER_DRAWS` (R-D2): the answer's check, below.
    - **`services/desk/drafts.py`**: pure functions, no I/O but the plan's text.
      - `faults` sorts the desk's reasons (`calc.assess`'s free-text lines) into the table's faults by anchored
        patterns, plus a termination gate's unconfirmed checks. It does this from the desk's own reasons, never from a
        model's reading. A reason no pattern knows is `unknown`, and an unknown reason gives no draft: "a person
        decides".
      - `resolve` applies R52 and R49. An approval needs a drafted statement and nothing waiting.
      - `letter` fills the template in the record's language. It holds the member's name, what to ask and the plan
        section, never an amount, a date or a fact from the record the member did not write (the author's choice from the
        project's options).
        `letter_checks` refuses each of these, and the desk runs it again on the reviewer's edit. The checks were
        rebuilt from `docs/problem.md` items 3 and 4, because main had none: an amount; a date in figures, a year, or
        a month named at all; a figure per period ("60 a month"); a fact from the record the member did not write
        (the spouse's name in part included); a figure the cited sections do not
        hold; a number written in words that the cited sections do not write themselves; and broken text (mojibake, a
        replacement character, a control or invisible character, accents not composed). An answer must also grant
        nothing.
      - A reason outside the table (a surname more than two letters from the record's, a member number whose record
        names someone else, a member number not found) is "a person decides". This is the project's fail-safe. A register not read
        in full, and the past-cutoff hold with its setting off, are for a person too; a record on the register is
        R-D4's row, read from the desk's reason or, where the termination path wrote none (a postponed pension), from
        the register as the robot read it. R41's "wrong person", first under R52, is the sender only.
      - The letter's reference is `LT-`, never `ST-`, because a message quoting an `ST-` reference is read as an
        answer to a termination statement.
      - `question_plan` and `answer_checks` are the question's path. The code decides the topic of the member's own
        question sentence and the sections that answer it, per request kind. A topic the plan is silent on (tax,
        an amount, advice, separation, working after the start, the government's pensions) goes to a person, and so do
        two topics or none. The model is not called for these.
      - Before the model: `SECTION_APPLIES` drops a section that does not apply to the record (6.1 needs a spouse,
        6.2 none), and `uncovered` refers a question with a word that is neither a function word (`FRAME_WORDS`) nor
        found in the sections (by stem or `EQUIVALENTS`). This is an allow-list: a question about something the plan
        does not settle (bankruptcy, a former spouse, creditors) goes to a person, and so do many plain ones.
      - The model gets the plan's numbered sections and the question, masked by `mask` (name, member number, email,
        amounts, dates, figures). It returns only `{answerable, sections}`. The code passes the choice only when every
        section is allowed, the model says the plan answers it, two draws choose the same, and the printed text
        (`answer_text`: each section's own words from `provision`, in a fixed frame) passes the letter checks. It
        cannot say the opposite of the plan; whether it answers what was asked is the reviewer's to read.

        Any doubt means "a person answers".
    - **`services/gateway/gateway.py`**: the answer's prompt (`ANSWER_SYSTEM`) and strict schema, with their hash
      (`ANSWER_PROMPT_VERSION`) kept on every draft. `ANSWER_MODEL_NAME`
      picks the answer's model (gpt-5-mini), apart from the reading's (gpt-5-nano). Every call goes through the same
      cost counter and ledger.
    - **`services/desk/desk.py`**:
      - `make_draft` builds the draft outside the lock when a case is queued, and `store_draft` keeps it with its
        inputs' hash, the template or prompt version, the model, each draw's raw answer and each check's verdict.
      - `draft_card` shows the draft on the case page, every text escaped, with accept, edit and discard.
      - `decide` accepts the draft only for the hash the page showed, and checks an edited letter or answer again.
        On every decision but a discard (whose note is the hand answer), a question with no checked answer in what is
        mailed opens a question task for a person (`answered`).
      - `waiting_case_for` links a reply only to a waiting case of the same member; a reply quoting another member's
        letter reference goes to a person with that reason.
      - `tests/test_desk_decide.py` drives `decide`, `close` and the reply link at the handler on a temporary
        database.
        Approving by hand never drops a question: it opens a task for a person. Answering by hand needs a note.
      - `act_on_draft` records the reviewer's act and the edit's diff.
      - The new states:
        - `letter`: mailed on the existing send leg.
        - `waiting_member`: after an ask or confirm letter. A reply on the same member number, the record's email or
          the `LT-` reference is linked back and routed to the reviewer (`waiting_case_for`).
        - `referred`: a task on the specialist, employer or records queue.
      - Pages `/referrals` and `/waiting`. `close` closes a task with a note, and the last task closes a referred or
        waiting case. No case closes silently.
    - **`labelled/draft_cases.py`**: the labels. Each request carries the faults built into it, and the expected
      draft follows from them through this file's own copy of the table (`tests/test_drafts.py` fails if the copy and
      the desk's differ). The question labels are the project's; each row says so. `draft_tune` (seed 1919) tuned the drafts. `draft_heldout2` (seed 2222, members 2001 to 2400) was generated
      after the last freeze (41a1d17) and run once. `draft_heldout` (seed 2020) came after the first freeze; the code
      changed after it, so it was superseded and never run.
    - **`harness/drafts.py`**: sends a split, waits, and scores each stored draft against its label. It has its own
      scanners for record facts, amounts, dates and granting words, written apart from the desk's checks.
      **`harness/drafts_e2e.py`**: one pass through the signed-in screens to the mail catcher.
      **`tests/test_drafts.py`**: the table from the desk's real reasons, R52 and R49, each letter check refusing its
      fault, and each answer check failing on its mutant.
17. **The register on every case (version 2.9, R90).** Read the section "The register on every case: what a filmed
    retirement taught" in `docs/problem.md`, then R90 in `docs/termination.md` (Readings) and in `readings.py`. A filmed
    retirement was drafted "approve" and mailed with an early benefit on the register, because only a termination read
    it. The fix is three layers, each tested apart with a mutant that restricts it to terminations again, so one layer
    cannot hide a fault in another:
    - **`services/desk/calc.py`** `register_reasons` and `REGISTER_KINDS`: a retirement, a recompute and an answer get
      one reason line per record, or one for a register not read in full, before any of `assess`'s returns, so the
      record is named on every route. **`straight.py`** `register_read` is the one test of "read in full and empty",
      shared with the termination gate's `no_benefit_record`.
    - **`services/desk/drafts.py`** `faults` and `resolve`: R-D4 is read from the register as the robot read it, not
      only from the reasons, on the kinds that read the register; "approve" is refused on any register not read in
      full and empty. An address change keeps its referral to the records team.
    - **`services/desk/desk.py`** `straight_through_holds` (`register_gate_holds`): the desk's own check at the old
      system's entry, at a mailing with no reviewer's decision (not mailed: back to the reviewer, judged again, as a
      changed register sends it), and in `reconcile_straight_through`, which a trusted run needs. A termination's
      gate reads the register whatever R87 and `CONFIRM_NO_BENEFIT_RECORD` say, while R90 is on. `register_read_at_mailing`: the register is read again before every mailing, letters included, as a
      termination's was.
    - **`tests/test_register_every_case.py`**: the filmed retirement itself (VB100270, the generator's member with an early benefit;
      surname two letters off), a typo alone on an empty register still drafted "approve", a register not read in full,
      each layer's mutant, and the setting off, which reproduces the filmed retirement. **`tests/test_recompute.py`**
      `test_a_record_on_the_register_holds_the_confirmation` does the same for the recompute's confirmation.
    - **`labelled/generate.py`** `REGISTER_SPLITS`, `RECORD_SHARE` and **`harness/run.py`** `register`: `heldout8`
      labels a member carrying a record as needing a person, draws a quarter of its requests from those members, and
      the run counts them from the generator's facts, never the desk's read. Earlier splits keep their labels.
18. **The identity read is written in the request (version 2.10, R91).** Read the section "The identity read: what a
    filmed take taught" in `docs/problem.md`, then R91 in `docs/termination.md` (Readings) and in `readings.py`. Plan
    8.3 matches the surname and the member number with the record; the desk took both from the model's reading, so a
    model that "corrected" a misspelt signature to the record's spelling would have passed the match.
    - **`services/desk/calc.py`** `name_written`, `number_written`, called in `assess` next to the date grounding, on
      the same `member_words`: the surname as a run of whole words through `name_key` (accents and case only), the
      number with case and spaces set aside, neither found inside an email address. Shaped as the dates are: the reason
      names the model's reading and says it is not written, and the case goes to the reviewer; the line is in no draft
      row, so a person decides, while a typo the model read as written keeps its row (R37). The form is not checked:
      its fields are typed by the member.
    - **`tests/test_identity_written.py`**: the matchers by table (accepted and refused spellings, numbers, quotes,
      addresses), the corrected typo on a retirement and on a termination's gate, the filmed take itself, a clean
      email and the form unchanged, each with the setting off as its mutant.
    - **`calc.near_surnames`** (R91b, after review): a word near the record's surname in the member's own lines holds
      the case whatever the model read, because R91 finds a name, not whose name it is (a forwarded letter, a spouse,
      "côté"); two neighbouring pieces of a line are read joined, so a broken signature ("Ouel let") is seen whole, and a
      compound that only adds to the record's spelling ("Ouellet's") is skipped. Shares `calc.osa` with the drafts' typo
      row, which reads its line. The threshold is three settings in
      `readings.py`, and its over-hold is measured on the generator's requests.
    - **`harness/identity_check.py`**: R91 and R91b on a past run's stored readings, offline and in-sample (no model
      call), and on the generator's own requests for every split, counting only the fields a label carries.
      **`harness/date_check.py`** now takes only the three dates' lines as its own, since R91's lines use the same
      words.
19. **The member's status in the old system (version 3.0, R92).** Read the section "The member's status: what the
    build taught" in `docs/problem.md`, then R92 in `docs/termination.md` (Readings). Each case that goes out writes
    one status change in the old system, resting on its benefit file, and nothing is mailed until it reads back.
    - **`services/legacy/legacy.py`** `statut`, `SUIT`, `statut_errors`, `set_status`: the old system's own table and
      screen 05 (two steps, then CONFIRMER O/N), loaded ACTIF from the seed, refusing a change that does not follow
      from the current status (ERR 07x), and busy before the write or with the answer lost after it, like every
      screen. Screen 01 shows the current status and its history. `LEGACY_STATUS_CONFIRM_BUSY` is the drill's knob.
      `annul_errors`, `standing_changes`, `cancel_status`: screen 06 cancels the change the current status rests on,
      by its file, back to the status it replaced, as a row of its own (ANNULATION O), in two steps, busy like the
      rest (ERR 075 to 077). `init`'s `FICHIER_STATUT`: an older database gains the status its files imply.
    - **`services/bot/bot.py`** `read_status`, `update_status`: reads first and writes nothing when the history
      already holds a change on the same file (a re-drive, an answer lost after the write); otherwise fills the
      screen, confirms, and reads back. A busy answer to the confirm raises `Busy` and is never sent again: the retry
      starts over from the read, which is what makes it safe. `on_file`, `cancel_status`: a change cancelled on its
      file no longer stands; the cancellation reads first, writes nothing when no change stands, and reads back.
    - **`services/desk/member_status.py`** `due`, `confirmed`: R92's table, from the case's own calculation and file.
      A figure missing gives a row that can never be confirmed. **`desk.py`**: the `release` step runs the mailing's
      checks before the status (on a first pass, a case sent back keeps its status untouched; `status_written_reason`
      names a status an earlier pass wrote, and `cancel_due` makes any decision but approval wait in `cancelling`
      until the `cancelled` step records no change standing on the file), the `status` step keeps the read and
      refuses one that differs (409), and the mailing refuses while a due status is not confirmed. A case failed after
      its entry re-drives from the statement's leg (`next_step` "send"), never the entry. `reconcile_status` lists
      every benefit file entered whose status is not where its decision leaves it; a status set and not cancelled fails
      it in every state but sent, a person holding the case included; `harness/run.py`
      needs it for a trusted run. The status is the stand-in's simplification (every member starts ACTIF) and the desk
      never routes on it: `TheDeskNeverDecidesOnTheStatus` lists every function that names it.
    - **`n8n/build_workflows.py`**: after the register's second read, "Check before the status", then "Set the status
      (screens)" and "Save status" when one is due, then the mail. After the reviewer (or on a re-drive), "cancel" goes
      to "Cancel the status (screens)" and "Save cancellation"; a letter then goes on to the statement's leg.
    - **`verify/status.py`**: the expected status, written from R92's text apart from the desk, with amounts from
      `oracle.py` and `termination.py`. **`tests/test_status.py`**: the screen, the robot under busy and lost answers,
      the desk's table against the separate calculator, the desk's leg, and the harness's score; each guarded line
      has a mutant that makes a test fail ([status-mutants-20261204](measurements/status-mutants-20261204.md)).
    - **`harness/status_run.py`**, **`harness/run.py`** `score_status`: every case's status read after the run and
      compared with the separate calculator's: right, wrong, routed and changed, a file changed twice, a member not
      read. Phase 2 (a scripted approval stood in for the reviewer; no person decided) and the setup statements are counted apart from the no-person counts; `--phase render`
      writes the page again from a run's JSON. **`labelled/generate.py`** `build_status_split`: retirements,
      terminations and answers on members 2801 to 3200 ([eval-status_heldout-20261204T043925Z](measurements/status-eval-status_heldout-20261204T043925Z.md)).
20. **A read settled before approval, and a final sign-off (version 3.1).** Read the section "A held case is not a checked
    case" in `docs/problem.md`, then R93 and `SIGN_OFF_EVERY_CASE` in `docs/termination.md` (Readings).
    - **`services/desk/calc.py`** `unwritten_reads` (with `GROUNDED_READS`, `read_line`): the one function that finds a
      read not written in the member's own lines (the three dates, the surname and the number). `assess` writes its
      reason lines from it, and the desk's guard calls it on the case's facts. A read a person settled (`settled`) is
      not grounded again while the field holds the settled value. Shaped this way so the guard cannot drift from the
      lines, and so that a case whose lines predate a check is still caught.
    - **`services/desk/desk.py`**: `reads_standing` (R93's guard) in `decide` (Approve and an "approve" draft's
      Accept); `entry_refusal`, the desk's answer to `enter-check`, which n8n calls just before the robot's entry
      (**`n8n/build_workflows.py`**, the node "Check before the entry"), so a refused case goes back to the reviewer
      with the robot never called, and which `entered` repeats after the write as a backstop; `release` (before the
      robot's status) and `mailing` sending back an approval with a read standing; `reads_card` on the case's
      page (the field, what the member wrote, correct or confirm, each a form of its own outside the decision's form);
      `settle` (`POST /queue/<id>/read`, on the reviewer's port and the internal one) with `settle_value` (a date as
      YYYY-MM-DD, a member number only the record's) and `rejudged` (outside the lock, kept only if the case did not
      move; the corrected value written into the fields; the lines the desk added and `entered_as` kept; a new draft;
      on a case already entered, `entered_on_misread`, the line naming the file and what its entry carries, when the
      correction changes it).
      Each act is kept in `read_acts`, with who and when.
    - **`services/desk/readings.py`** `SIGN_OFF_EVERY_CASE` (`_switch`: `1`, `0` or empty, anything else stops the
      desk) and the drafts' row `sign_off`; **`desk.signed_off`**, applied in `assess_case` after the rule check, so
      the termination gate's record is the rules' own; **`straight_through_holds`** false for every case while it is
      on, so the check before the entry, the release and the mailing send a case with no decision back to the
      reviewer before the robot writes; **`reconcile_straight_through`** counts every case
      entered or mailed with no person's decision from the cases themselves (`out_with_no_person`), not from routes,
      since with every route overridden a count by route would pass whatever happened.
    - **`harness/run.py`**: the sign-off line on each case, and the cases sent with no person, counted from the cases;
      `got_fields` scores the model's read, never a person's correction. **`harness/drill.py`** `approvable`: the drill's
      reviewer approves only a case with no read standing (each case lists its own, `reads_standing`), because the
      first drill on 3.1 picked a case whose last day the request does not write, and R93 refused it
      ([drill-20261204T081348Z](measurements/drill-20261204T081348Z.md)). **`harness/signoff_page.py`**: the sign-off
      run's page from the desk's database as the run left it (each case's draft during the run, the acts recorded
      after it, the reconciliations computed again), so the drafts it counts come from a tracked page.
    - **`tests/test_read_settled.py`**, **`tests/test_sign_off.py`**: case 0011's shape on a generated member (a last
      day "06/10/2026" read 2026-06-10), the correction that re-judges it and the statement that then carries the right
      date, a confirmation, the member number, the page; the switch on a clean retirement, a clean termination and a
      recompute's confirmation, the approval's path, the reconciliation; each layer with its mutant.
    - **`services/desk/desk.py`** `reconcile_queue` with `QUEUE_SETTLE_SECONDS`: a case queued in the last minute
      whose n8n run is not yet waiting is settling, not orphaned, and the check does not pass until none is;
      **`harness/run.py`** `reconcile_queue` asks again until none is settling, and fails the run at its timeout
      (`tests/test_settling.py`). The failure drill had marked a live case failed in the second it was queued.
    - **`tests/n8n_walk.py`**: a pass of the exported workflow walked against the desk, the robot's writes and the mail
      recorded, so "the robot is never called" is a test, not an argument (a workflow that calls the robot before the
      desk's check is its mutant); **`tests/test_workflows.py`** `WritesBehindTheirChecks`: each robot write is
      unreachable once its check is taken out of the graph.
21. **The queue split in two (version 3.2).** With `SIGN_OFF_EVERY_CASE` on, every case waits for the reviewer, so the
    queue mixes cases only the sign-off holds with cases that need someone's judgement.
    - **`services/desk/desk.py`** `ready_to_approve`, a predicate that decides only what the page shows. A case is ready
      when all of these hold: it is in review and not failed; its one reason is the sign-off line; its live draft,
      made on the case as it stands, is "approve"; a statement is drafted; R93 has no read standing; and `other_linked` is
      empty. `other_linked` finds every other case that is not closed, in any state, linked by member number (`history`,
      the lookup of the rule check's own duplicate test) or by the sender's address as stored at intake.
      - Why the last condition: the reasons and the draft were fixed when the case was assessed. With the switch on
        every case waits, so a second request from the same member can arrive while the first is still in the queue.
        The review found such a first case still listed as ready.
      - Why sent ones count too: a later request approved and sent would otherwise put the first back under "Ready",
        and approving it would send the member a second statement. A round of this build counted only open cases
        and did exactly that; the rule check's own duplicate test counts sent ones as well.
      - Why the address too: a follow-up often states no member number, and an unread message has none, so matching
        by number alone left the first case ready. The fix came after three patches of the same question ("is anything
        else on the desk about this member?"), so the question was put again as one function. What remains unlinked:
        a message from another address that states no number, or another member's, or that could not be read. It
        waits under "Needs a person", or, unread, among the failed cases on "All cases" (the README says so).
      - `queue_split_page` shows the ready cases under "Ready to approve", with amount, form, a termination's start
        date and the reading model's note. Every other case goes under "Needs a person", as the queue showed it before,
        plus `other_open_lines`: for each case `other_linked` finds that no reason names, "another open request from
        this member (<link>): case #N" while it is open (not sent, confirmed or closed), or "another request from this
        member (<link>) was already sent (confirmed): case #N" once finished, the link being "same member number" or
        "same member number and address". When the address is the only link the other case may be another member's
        (a shared mailbox), so the line names no member: "another open message from this address: case #N", "another
        message from this address was already sent: case #N". The finished wording appears only on a
        retirement or a termination (`drafts_for`), so a recompute or an election, which follows a sent statement by
        nature and is never ready, carries no line. The case's page shows the same lines while the switch is on.
      - With the switch off, `/queue` runs version 3.1's code unchanged, and so does the case page.
    - **`tests/test_queue_split.py`**: each condition is tested alone on a case that is otherwise ready. With the switch
      off, the page is compared with main's rendering of the same cases, copied out apart from the desk. Showing the
      page writes nothing and changes no reconciliation, and approval runs the path it ran. Also tested: a ready
      case, then the same member's second request, open and then sent; the other case in each state; a later message
      from the same address with no number, and one never read; a link by number alone; another address with no
      number, unlinked; a recompute and an election after a sent statement, with no line; a failed case, an unescaped
      sender, and the cases the page lists after an approval.
