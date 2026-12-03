# Write-up: a pension desk's retirement and termination requests, a production-shaped prototype orchestrated by n8n

**What is real and what is not.** The plan, its sponsor, its members and their requests are invented, and so is
the old administration system the robot drives: it is a simulation written for this project. The public rules and
figures applied are real and cited (`docs/data-licences.md`). The calculations illustrate an automation; they are
not actuarial or legal advice.

**How it was made.** It was built with Claude Code, an AI coding agent, under the author's direction, in three
days (2026-11-25 to 2026-11-27). Agents wrote the code, the specifications and this page. The author set the
requirements and made the decisions the plan and the law left open, each as a choice among options an agent stated
(section 3 gives examples). No person reviewed the code line by line, and no actuary has reviewed anything here.
What checks it is described in section 5. A behaviour marked *(by reading)* is one an agent stated from reading
the code, which no test, drill step or run has been seen to exercise. The terms used are explained in section 9.

Contents:

1. The process and the plan
2. The architecture
3. Rules and sources
4. Design choices
5. How it is checked
6. Results
7. Limits
8. What production would need
9. Glossary

Appendix: how it got here (the first builds and what they taught, the versions, the reviews).

## 1. The process and the plan

A member of a defined benefit pension plan writes to the plan's administration desk, by email or through a web
form, in French or in English. This project handles two kinds of request.

- **Retirement.** The desk reads the request, finds the member, checks the request against the member's record,
  the plan and the law, calculates the pension, enters the case in the administration system, and sends the member
  a statement.
- **Termination of employment.** The desk works out what the member is entitled to: either a transfer of the
  value of the deferred pension, given as a range, or, close to retirement, a pension with its start options. It
  drafts the statement. Since plan 9.12 was amended (2026-12-02, the author's choice from the project's proposed options), the statement goes out with no
  reviewer only when every fact is confirmed on the old system and a separate calculator, run on the same record and
  request, agrees to the cent; every other termination goes to a reviewer (`docs/termination.md` section 13).

Anything the desk cannot settle goes to a person, with the reasons. **Straight-through** means a request that goes
from arrival to statement sent with no human touch. The author chose, from the project's proposed options, that a clean retirement's
statement goes out untouched; only flagged cases reach the reviewer.

The administration system is old: screens, no API. A clerk signs in, reads field codes, types dates as DDMMYYYY,
confirms, and sometimes meets a "system busy" screen. Here that system (called ENCLUME) is a simulation this project
wrote, so the hard part of real screen automation, screens nobody here controls, is not tested.

**The plan** (`plan/plan-text.md`, invented): the Pension Plan for the Salaried Employees of Ferronnerie Val-Brume
inc., registered in Québec under the Supplemental Pension Plans Act and with the Canada Revenue Agency.

- **Accrual.** 1.3% of final average earnings up to the average YMPE (the public pension plans' earnings ceiling),
  2.0% above it, for each year of service.
- **Final average earnings.** The average over the three calendar years before retirement or termination, counting
  only salary paid while a member (plan 2.4).
- **Early retirement.** From 55. No reduction from age 62 or from 85 points (age plus service). Otherwise 0.25% for
  each complete month to the earlier of those two dates.
- **Forms.** With a spouse, a subsidised 60% joint and survivor pension. Without one, a life pension guaranteed for
  60 months.
- **Termination (section 9).** A deferred pension. A member whose last day is at least ten years before the normal
  retirement date may transfer its value instead. Later than that, the member is entitled to a pension that may
  start at once.

## 2. The architecture

`compose.yaml` holds the whole system. `scripts/up.sh` starts it.

```
 mail (local catcher) ─────┐                                ┌── gateway ── model API
 web forms (n8n) ──────────┼── n8n: intake ── process case ──┤
                           │     (main + worker, Redis)     ├── desk: case state, rules, legal checks, statement
                           │                                ├── robot (Playwright) ── old system's screens
 reviewer's screens ◄── edge ◄── desk's screens (sign-in)   └── mail out (local catcher)
```

**What n8n does.** n8n carries each request through its steps. There are four workflows:

- **Intake:** the mail trigger (IMAP) and the web forms (retirement, termination, and since version 2.0 the answer to a
  termination statement). It turns each arrival into a desk case.
- **Process case:** it calls each service over HTTP in turn, waits for the reviewer when a case is flagged, and
  mails the statement.
- **Error path:** it marks the failing case failed, with the node and the message.
- **Recompute** (since version 2.1): every morning, and on a webhook for tests, it asks the desk which estimated
  retirement statements are due their year-end recompute and hands each case to *Process case*.

The workflows are generated by `n8n/build_workflows.py`, exported as JSON and imported at start; a test fails when
the generator and the exported files differ. The rules and calculations are in Python services, where they can be
unit-tested and compared with a separate calculator. n8n holds no model credential and no rule.

**The steps of one case.**

1. **Intake.**
   - An email's own Message-ID is its key; without one, the key is a fingerprint of its content.
   - A form's fields go to the desk directly. Only a non-empty comment box is sent to the model, which reads it for
     questions and notes: one model call.
   - The form answers "received" only after the desk has recorded the case *(by reading)*.
2. **Process case.** It asks the desk for the case's next step and starts there, so a case can resume after an
   outage, a restart or the reviewer's wait.
   - Read the free text: the model, through the gateway.
   - Look up the member: the robot reads the old system's screens.
   - Assess: the rules and the legal checks, on the desk.
   - For a clean case: the robot enters it in the old system, the desk records that mailing began, n8n mails the
     statement, and the desk records it as sent.
   - For a flagged case: wait in the reviewer's queue, then continue on approval.

**The services.**

- **The desk** (`services/desk/`, Python) holds each case's state, decides what is clean, calculates, runs the
  legal checks, writes the statement and serves the reviewer's screens. It also runs three reconciliations: the
  mailbox, the reviewer's queue and stalled cases (section 4). Since version 2.1 a fourth checks that every
  estimated statement due a recompute has one, and every overdue final figure its alert; the harness does not run
  it.
- **The robot** (`services/bot/`, Playwright driving a browser) reads the member, earnings, employment and (since
  version 2.1) year-end screens of the old system and enters cases through its entry and confirm screens, like a clerk. It also renders the
  statement PDFs.
- **The gateway** (`services/gateway/`) is the only holder of the model key, as a mounted file. It makes every
  model call, prices it and keeps the one cost ledger.
- **The edge** (`services/edge/`) publishes the screens. It and the gateway are the only services on a network with
  a route out: the gateway to call the model, the edge because Docker publishes ports only from such a network. The
  edge's code opens no outbound connection, which is known by reading it, not enforced. Every other service sits
  only on a network with no route out.

**Why it is this size.** Sixty requests do not need it. n8n runs here in queue mode: a main process takes the
triggers and a separate worker runs the executions, joined by Redis, with PostgreSQL for n8n's own data. An agent
proposed that arrangement for the product and the author chose it (`docs/problem.md`), so that the prototype has
a deployment's shape. Only one worker was ever run, and the guard against two passes over one case is incomplete
(section 4), which is where more workers would matter. The code that n8n runs for its nodes (task runners) runs in
separate containers because n8n's documentation says the internal mode "isn't recommended for production"
(`docs/n8n-notes.md`). What production-shaped means here is section 4's failure handling.

**Why a model, and why the smallest.** Emails are free text in two languages, with dates in words, typos and
questions. A form needs no model, and only its comment box reaches one. The project's rule was to use the cheapest
model that passes the labelled set. `gpt-5-nano` with minimal reasoning is the lowest-priced of the four models the
gateway has prices for (`services/gateway/prices.json`, read from the provider's price page on 2026-11-25); it was
tried first, and on the labelled sets no faulty request went out because of it once the checks below were in place.
No other model was tried, so there is no comparison. It costs under half a cent per 60 requests. It makes mistakes,
and the design does not depend on it being right:
- the member number, surname and date of birth it reads are checked against the old system's record;
- every date it reads must be written in the request (the date grounding check): one unbroken run of words names
  its day, month and year, in figures, in words or with an abbreviated month, and no number continues that run. A
  slash date counts as written only in its day-first reading unless words beside it name the other ("08/01/2027,
  soit le 1er août"), so a month-first reading of 05/06/2027 alone is not found and the case goes to review. Words
  beside it are its meaning only when joined to it by a linking word ("(", ",", "i.e.", "soit le", "that is") on the
  same line. A month with a year is its 1st only with no other day near it. Dates are looked for in the lines the
  member did not quote, and a retirement request naming a second possible start date, offering an alternative to
  it ("or a month later") or naming another month alone, quoted lines included, goes to a person (the project's rule from plan 8.1; its reach and its cost are in the README's Limits);
- a question mark in the member's text sends the case to review, whatever the model read;
- its reading of the message's language is not used: statements use the language on the member's record.

## 3. Rules and sources

**Who read what.** Agent sessions read the public sources and drafted from them; the author chose among the options they
proposed. Each source's
reuse terms were read by an agent before anything from it was committed (`docs/data-licences.md`). A source whose
terms were not found, or do not allow copying, is cited and never copied: the Québec act (its copyright page did not
answer) and the Canadian Institute of Actuaries' (CIA) standards. The CIA's mortality workbook is fetched at run time
and never committed. The sources:

- the Supplemental Pension Plans Act (Québec) and its Regulation respecting supplemental pension plans
  (CQLR c R-15.1, r. 6, "r. 6");
- the Income Tax Regulations (ss. 8503, 8504, 8517) and the Canada Revenue Agency's YMPE and defined benefit limits;
- Statistics Canada's Government of Canada bond yields (committed for May to October 2026);
- the CIA's Standards of Practice, Section 3500 (cited), and its CPM2014 mortality tables;
- n8n's documentation and its Sustainable Use License (`docs/n8n-notes.md`).

**The author's part.** The author set the requirements; agents proposed the rest. Where the plan or the law left a
choice, an agent wrote the options, usually with one recommended, and the author chose. For example:

- the two calculators differed by one month on several cases; an agent put counting complete or partial months to
  the author, who chose **complete months** (plan 5.3, 2026-11-25);
- an agent review found drafted statements offering start dates already past; an agent put the options, and the
  author chose that a pension starts on **the first of a month after the request is received** (plan 9.3,
  2026-11-26);
- an agent put the options for which salary counts in final average earnings; the author chose this option, as worded on
  the decision put to the author: "only salary paid while a member, averaged over the membership time in the three
  years" (plan 2.4, 2026-11-26). An agent drafted how to apply it, and the author chose to keep that drafting the next day.

Agents drafted the plan text, worked the examples out step by step and wrote the termination specification's
readings; the author chose among the options stated for them, over the three days, and set the direction. That is a
decision record: it says what the author chose, not that any person reviewed the rules, the arithmetic or the code
line by line.

**The specifications.**

- `docs/legal-checks.md`: the two legal checks on a retirement.
- `docs/termination.md`: the termination rules, with the project's numbered readings (R1 to R18) of what the plan
  or the law leaves open. Each says whether the author chose it from the project's proposals.
- `docs/worked-examples.md` and `docs/termination-examples.md`: worked examples computed by the project, kept as
  drafted by the author's choice; no person checked their figures.
- `verify/README.md`: the separate calculator's own readings (T1 to T14 for termination, and its numbered retirement
  readings), each mapped to the specification.

**The legal checks on a retirement.** These are checks of the project's reading of each rule, not a compliance
opinion.

- **Income Tax Regulations s. 8503(3)(c)(ii)** caps an early pension at X(1 − 0.0025 Y), where Y counts months to
  the earliest of age 60, 30 years of service or 80 points. The plan's own reduction runs to the earlier of 62 and
  85 points, which is never sooner, so the plan's reduction is always at least as large as the rule requires and
  the check never binds on the real plan.
- **The Act's s. 72** requires the early pension to be worth at least the normal pension, valued at the start date.
  The plan's 0.25% a month is smaller than an actuarial reduction, so this passes too. The value uses the basis r. 6
  names: the mortality table the Actuarial Standards Board promulgated on 9 June 2015, which this project takes to be
  CPM2014 with improvement scale CPM-B (a premise resting on secondary sources), and Government of Canada bond yields.
- The CIA standard discounts at bond yields plus two spreads, which come from paid index data and are not used.
  The standard itself floors each spread at 0 and caps it at 1.5% (SOP 3540.07, .08). The check runs
  at the four combinations of the two spreads at 0 and at 1.5% (the four corners) and passes only if it passes at
  all four. That a pass at the corners implies a pass everywhere in between is an argument, not a run
  (`docs/legal-checks.md`). A termination value needs only two of those points, (0, 0) and (1.5%, 1.5%), because a
  single value falls as either rate rises; the s. 72 check compares two values, whose difference need not move
  that way, so it uses all four.
- The normal pension is valued as if both lives reach the normal retirement date. That is the project's bounding
  reading: it can only make the normal pension worth more, so a pass under it is a pass under any reading that
  values a death benefit *(by argument)*.
- A check that fails, or cannot run, sends the case to a person with the rule cited.

**The termination rules** (`docs/termination.md`).

- **The deferred pension** (Act s. 69) and its early start (s. 71), with the plan's reduction kept and points frozen
  at termination.
- **The transfer right** (ss. 98, 99): only for a member who leaves at least ten years before the normal retirement
  date (the cutoff).
- **The value** (s. 61, r. 6 s. 67.4, CIA standards 3520 to 3540) is computed at both ends of the standard's spread
  band, (0, 0) and (1.5%, 1.5%), and shown as a range. It is not a commuted value determined under the standards (SOP
  3550.02), and the statement says so: the reviewer sets the value with the published spreads before payment. Before the
  pension starts there is no mortality discount, because the s. 86 death benefit before retirement equals the value
  itself, so the value only earns interest until then (reading R1).
- **The split of the payment** (s. 143), the tax limit on a transfer (ITR s. 8517), and the small-benefit refund
  (s. 66), applied to the rounded value under the specification's rounding rule.
- **The statements.** A member with a transfer right gets a statement modelled on s. 113 of the Act and r. 6 s. 58.
  A member past the cutoff gets one modelled on r. 6 s. 58(5): every start date from the first month allowed to the
  normal retirement date, each with its reduction and amount; since the author's choices of 2026-12-02 from the project's proposed options also the
  58(5)(b) and (g) lines from the old system's register of early benefits, seizures, transfers, partitions, transfers
  in and purchases of service, and the s. 66 refund answer on a value computed for it (`docs/termination.md`,
  sections 9 and 11).
- **The last day of employment.** The old system holds an employment record, read by the robot. A stated last day
  the record does not confirm is flagged for the reviewer (R10).

## 4. Design choices

Each item is one choice and the reason for it.

- **Routing never uses the model's view of itself.** A retirement is clean only when facts check out:
  - the member number, surname and date of birth the model read match the old system's record (plan 8.3);
  - the request came by the form or from the address on record;
  - every date the model read is written in the request (the date grounding check: the model once turned a stated
    15 July into 1 July);
  - the member asks no question (a question mark in the member's text is enough, because the model once missed
    one);
  - no other request from the same member is open;
  - the plan's dates hold, and the legal checks pass.

  Statements use the language on the member's record, because the model's reading of a message's language proved
  unreliable.
- **The desk, not n8n, owns the state.** Each step is accepted only from the state it expects; otherwise it is
  refused with HTTP 409, so no step is recorded twice. A pass (one run of the process-case workflow over a case)
  takes a lease on its case, and a second pass is refused at its start.
  - This was observed, not hypothetical: the same message delivered twice within a second once ran as two parallel
    passes. The drill now sends a message twice in the same second and requires one case, one model call and one
    statement.
  - The guard is not complete: the steps after the start do not check which pass holds the lease *(by reading)*.
  - A duplicate message resumes a case only when the case has failed, or when it is still at intake and nothing has
    touched it for a full lease period.
- **A rerun searches before it acts.**
  - The robot searches the old system by the case's reference before entering. The reference is derived from the
    request itself, so a rerun finds its own dossier, and a desk whose case numbers restart cannot reuse another
    request's reference.
  - The robot refuses a dossier under that reference that shows another member, amount, type or date.
  - The statement is mailed only after the desk records that mailing began. Sending again from that state needs an
    explicit "resend" *(by reading)*.
- **A lost case is found, not assumed away.**
  - Every message in the desk's mailbox must map to exactly one case. Each is recorded with the mailbox's
    UIDVALIDITY, so a recreated mailbox is not mistaken for the old one *(by reading)*.
  - Every case in review must have a waiting n8n run, and every waiting run a case.
  - The stall sweep marks failed a case with no step for ten minutes and no live lease. A failed case can be
    re-driven (run again from its recorded state).
- **An outage is not an answer.** If the robot cannot read the screens, the lookup is refused, n8n retries and then
  takes the error path. The case is never recorded as "member not found".
- **Spend is capped before the call.**
  - The gateway reserves each call's worst case under a lock, so calls in flight count against the caps, and it
    caps the answer's length.
  - It prices by the model the answer names. An answer it cannot price is booked at the worst case and halts every
    later call.
  - The caps are 5 USD per run and 25 USD per month, summed from the cost ledger.
  - The model and its endpoint are one setting each. Only `gpt-5-nano` has been run.
- **Listeners stay local.** Every listener binds loopback, or one address set in the untracked `.env`.
  `scripts/check-listeners.sh` fails on any listener on all interfaces. It has passed on every start and has never
  been seen to fail, so its failing case is known *by reading*.
- **Only the gateway reaches out.** `scripts/check-egress.sh` probes each service with a TCP connection to the
  model host's address and fails when any service but the gateway connects, or when a probe did not run. It too has
  never been seen to fail on a real start. What leaves the machine is listed in section 7.
- **The published surface.** The edge publishes three ports, on loopback by default: n8n's editor and forms, the
  reviewer's screens, and the old system's screens.
  - n8n's editor needs the owner's sign-in, with a generated password.
  - The reviewer's screens need a sign-in with a generated password, and each action carries a per-case token.
  - The old system's screens have a fixed test sign-in; they hold only invented records.
  - The desk's API is not published, and n8n's process webhook needs a token.
- **The model key never passes through n8n.** It reaches only the gateway, as a mounted file, and never appears in a
  workflow's data (n8n keeps each node's data in its run history). Other local secrets do reach n8n: the webhook
  token is imported into n8n's credential store at start, which n8n encrypts with its own key. A check before every
  commit refuses key-shaped strings, private paths, workflow files that carry credentials or sample data, any
  spreadsheet, and any file with the CIA workbook's fingerprint.

## 5. How it is checked

- **A labelled set** (`labelled/`), generated with its truth from a seeded generator, never from the model under
  test.
  - Requests are written many ways: French and English, dates in words, missing, contradictory or wrong facts,
    typos, questions, other request types, wrong senders.
  - A split is one generated set. The `tune` splits may be used to change the reading prompt; a held-out split never
    is, and one whose results led to any change is retired (`docs/prompt-log.md`).
  - The members are invented too (`members/generate.py`): 500 of them. Retirement splits up to `heldout6` drew from
    members 1 to 200, `heldout7` from 201 to 300, and the termination splits from 301 to 400 and 401 to 500.
- **A separate calculator** (`verify/`; the run pages call it "the oracle") gives the expected amounts and its own
  legal checks. It shares no code with the desk.
  - **Its independence is limited.** It was written by separate agent sessions of the same model family as the
    desk's, from the same written specification, without reading the desk's code. The sessions that wrote the desk
    read the calculator's documented readings (`verify/README.md`), not its code. The two share their training and
    every reading the specification fixes. Their agreement shows that two implementations compute the same
    readings; it does not show that the readings are right.
  - In one case the desk took the calculator's reading (R11, its T3), so their agreement there is not evidence at
    all.
- **The harness** (`harness/run.py`) sends the requests as they would arrive and scores every case:
  - the straight-through rate, by channel;
  - the share sent to review, and how many needed it;
  - the cases that needed review but went out clean;
  - each field the model read, against the label;
  - amounts and legal checks against the separate calculator, on the label's member and start date;
  - the three reconciliations;
  - the model cost.

  A run is **trusted** when every reconciliation passed and no case was lost, failed or stalled; the harness exits
  non-zero otherwise *(by reading: every run reported here was trusted)*.
- **A broken-plan run** (`harness/mutated.py`). On the real plan both legal checks pass with a wide margin, so
  agreement on a pass says nothing about a failure. This run changes plan 5.3 on both sides at once and requires
  both to fail and to agree:
  - with no reduction at all, the plan's reduction falls below what s. 8503 requires, and s. 8503 must fail;
  - with 1% a month, the reduction is heavier than actuarial, and s. 72 must fail.
- **A failure drill** (`scripts/drill.sh`). Each step fails the drill if what it guards does not hold:
  - robot and old-system outages, each re-driven to sent;
  - one message delivered twice in the same second;
  - the same message after the case is sent, and a resend under a new message id;
  - a foreign dossier under the case's reference;
  - a second pass over a case in review;
  - a stalled case, and a case with a live lease that the sweep must leave alone;
  - the reviewer's sign-in and tokens, an approval and a double submit;
  - a message the mail trigger skipped;
  - the reconciliations.
- **Unit tests** (`tests/`, `verify/`), standard library only. The tests that compute a value need the CIA workbook
  and are reported as skipped without it, never as passed.
- **AI agent review.** One reviewer agent, separate from the sessions that wrote the code but of the same model
  family, reviewed it over eight rounds, each followed by a check of its fixes. Its context carried from round to
  round, so it shares the builders' training and its own earlier view. It read the code and ran the tests and its
  own probes. Each round named what had to change before the coordinating agent session merged the branch
  (appendix).

## 6. Results

The results below are a reproduction: a fresh clone of commit f863fc6, started and measured through the README's own
commands on a new stack, on 2026-11-27, with the model's instructions unchanged since 2026-11-25. It differed from a
stranger's first start in three ways: the secrets went to a separate folder, an existing copy of the mortality workbook
was named (so the fetch was not exercised), and the images were already present. The single requests the README suggests
were not typed by hand; the demo capture script sent them inside the stack's network. The results match the reruns made
earlier that day on version 1.3 (`docs/measurements/history.md`). A run's id is the time it started, in UTC; each split
took about a minute.

**Retirement: `heldout7`**
([eval-heldout7-20261127T190508Z](measurements/eval-heldout7-20261127T190508Z.md)). 60 requests: 50 by email, 10
by the form. 56 are retirement requests, 3 are terminations and 1 is another kind. By the label, 27 are clean and 33
carry a fault the desk must catch. Its labels date from 2026-11-25; no change came from its results, so it is still
held out with respect to the reading prompt, but this is its fourth run. Its expected amounts are computed by the
separate calculator at each run, so they follow the rules change.

| Measure | Result |
|---|---|
| Straight-through | 27 of 60: email 22 of 50, form 5 of 10 |
| Sent to review | 33; the label says all 33 needed it |
| Faulty requests that went out clean | 0 of 33 |
| Lost, failed, stalled | 0, 0, 0; all three reconciliations passed |
| Fields the model read wrongly, on the 50 emails | language 3; request type, member number, surname, date of birth, retirement date, spouse, question: 0 |
| Last day of employment, on the 3 terminations | 2 dates invented (below), both caught |
| Pensions equal to the separate calculator, exactly to the cent | 27 of the 27 sent |
| Legal checks on the desk | s. 8503 and s. 72 run on all 56 retirement requests, all pass (bond yields of October 2026) |
| Legal checks equal to the separate calculator's: pass or fail, dates and rates exactly, money and values within one cent | 27 of the 27 sent |
| Model cost | 0.003628 USD for 55 calls: 50 emails and 5 forms with a comment |

That desk, and these labels, predate the old system's register (version 2.6). 4 of the 27 clean requests are on
members the generator has since given a record; since version 2.9 (R90) such a request goes to the reviewer. The desk
in force is measured on `heldout8`, held out and labelled with the register (README, Results), and `heldout7` was run
again on it as a regression.

The 10 forms' fields are not read by the model, and their 5 comment boxes were read without error. The run page
also counts each field over all 60 requests (or the 56 retirement requests), and its "cost per hundred" divides by
the 60 requests, not by the calls. All three terminations say only "leaving at the end of the month" (requests
0017, 0040 and 0060). The model invented a last day for 0017 and 0040 and read 0060 correctly; the date grounding
check flagged both, and they went to review.

**Terminations: `term_heldout2`**
([eval-term_heldout2-20261127T190408Z](measurements/eval-term_heldout2-20261127T190408Z.md)). 60 requests: 46 by
email, 14 by the form. 49 are terminations, 7 retirements, 4 other. This set is no longer held out: after its first
run an agent changed the wording of one statement line from looking at its cases.

| Measure | Result |
|---|---|
| Terminations to review (plan 9.12, as it read before 2026-12-02) | 49 of 49 |
| Stated last day flagged when the old system's record does not confirm it (7), and not flagged when it does (42) | 49 of 49 right |
| Equal to the separate calculator, exactly to the cent: transfer right and s. 113 due date for all 49; service, pension and range for the 12 with a transfer value; every start option for the 37 past the cutoff | 49 of 49; 2,100 start options, each after the day received |
| The 7 retirements | 3 clean, sent, amounts equal; 4 to review, all needing it |
| Requests that could go out with no reviewer, and went out wrong | 0 of the 3 that went out |
| Fields the model read wrongly, on the 46 emails | language 17; date of birth 2 (written day first, read month first; the date grounding check and the record both flagged each, and both cases needed review anyway) |
| Model cost | 0.003164 USD for 46 calls, the 46 emails (no form had a comment) |

A member who left after the normal retirement date gets no start option from either calculator, and the desk
refers the case with no statement. The 12 valued cases also agree on every piece of the rounding rule (the
s. 143 split, the s. 8517 limit and the s. 66 refund right) in an offline comparison of the earlier rerun's records
([term-pieces-term_heldout2-20261127](measurements/term-pieces-term_heldout2-20261127.md)). No reviewer acted during
the run.

**Terminations under plan 9.12 as amended (version 2.4, 2026-12-02).** A new held-out set, `term_heldout3` (60
termination requests from members 501 to 800, generated after the freeze commit and run once,
[eval-term_heldout3-20261202T052542Z](measurements/eval-term_heldout3-20261202T052542Z.md)): of the 47 that need a
person by the labels, 0 went out with no reviewer; of the 13 clean, 8 went out, each equal to the separate calculator
on every printed figure, and 5 went to the reviewer because the model read "please send me my statement" as a
question. The figures and the reasons are in the README's results; the gate is `docs/termination.md` section 13.

**A request for the statement is not a question (version 2.5, 2026-12-02).** On a termination, a reading whose whole
text only asks for the statement, in fixed forms, no longer counts as the member's question (R81 as amended,
the project's reading); the prompt is unchanged. A new held-out set, `term_ask` (60 terminations on members 801 to 1600, each
clean when confirmed, 28 with a real question, 22 of those without a "?"), generated after the freeze and run once
([eval-term_ask-20261202T083338Z](measurements/eval-term_ask-20261202T083338Z.md)): 0 of 28 questions went out; clean
requests sent went from 17 (the desk before the rule, from the same readings) to 22 of 32. After the run the rule was
made stricter: the member's own words must also be that request, and nothing but sentences the desk
accounts for (an allow-list: greetings, sign-off, the name on record, the member's own facts in listed shapes; a reply
that quotes anything goes to a person), since
in one case the model had turned a wording outside the forms into one inside them. Re-judged on the run's readings (no
model call; in-sample, as the shapes were written knowing the set's sentences), the counts stand: 22 of 32 clean sent,
0 of 28 questions sent (README, results).

**The broken-plan run** on heldout7's 27 clean members, at f863fc6
([mutated-heldout7-20261127T190641Z](measurements/mutated-heldout7-20261127T190641Z.md)): with no reduction,
s. 8503 failed on both sides for 5 cases; with 1% a month, s. 72 failed on both sides for 5 cases; all 27 agreed
field by field in both, as on version 1.1.

**The failure drill** at f863fc6 ([drill-20261127T190643Z](measurements/drill-20261127T190643Z.md)) held at every
step, in 170 seconds. It approved a member past the cutoff, whose case the robot entered in the old system as a
termination dossier (T-000034), and whose statement was sent.

**Dates written the hard way (version 2.3, 2026-12-02)**, not part of the reproduction above
([eval-hard_dates-20261202T043855Z](measurements/eval-hard_dates-20261202T043855Z.md)): 60 retirement emails whose
dates use abbreviated months, words in English or French, or a slash date with its meaning in words beside it,
generated after the widened date check was frozen and run once. 37 of 40 clean requests completed with no human
touch and 20 of 20 that need a person went to review; the 37 pensions equal the separate calculator to the cent. The
same readings judged again by the check before version 2.3 would complete 1 of the 40
([date-check-eval-hard_dates-20261202T043855Z](measurements/date-check-eval-hard_dates-20261202T043855Z.md)). The
3 clean ones referred are glossed
slash dates the model read day first against their gloss. The check changed after this run, twice, from agent
reviews of the check, not from the run (a day near a month alone, glosses that are not glosses, two possible start
dates, quoted lines; README, "Dates written the hard way"); the run's 118 recorded readings judged again by the final
check give the same routes: 8 dates flagged, 37 of 40 clean completed, 20 of 20 referred, none sent out wrongly. The
4 requests in it that name more than one possible start date were already referred (3 of them are the misread
glossed dates, whose gloss names the other). The run's page is marked not trusted because one s. 72
check could not run, on a request already referred (the model computed a past date from "the first of the month
after I turn 62"). On the reruns of `heldout7` and `term_heldout2` on version 2.3 the check flags the same dates as
the earlier one would (`docs/measurements/history.md`).

**What these numbers do not show.**

- **The zero is a small sample.** 0 misses in 33 faulty requests is consistent with a true miss rate of up to about
  9% (95% confidence). The rules that catch faults were shaped by what six earlier held-out sets from the same
  generator showed.
- **The set is generated,** so it is only as varied as its generator. 60 requests per set give wide margins.
- **The review share is high by design,** because about half the requests carry a fault.
- **Only clean requests have expected amounts,** so the amount comparison covers the clean cases.
- **Agreement is between two implementations of one specification** (section 5). Several readings are marked
  unverified, and no actuary has checked any of them.
- **Pensions and termination amounts are compared exactly to the cent; the legal checks' money fields, such as
  the s. 72 values, within one cent.**
- **The model is not deterministic.** On the same 60 requests, dates of birth read wrongly went 0, 1, 0 and 0
  across four runs, and language errors 8, 9, 6 and 3. Since the date grounding check and the question-mark rule
  were added (from `heldout4` on), no misreading has sent a faulty request or a wrong amount: a misread fact sends
  the case to review, and a misread language does not change the statement. Before those checks, two misreadings
  went out (`docs/measurements/history.md`).

## 7. Limits

- **A simulated old system.** The robot drives screens this project wrote. A real system's screen changes, access
  rules and rate limits are untested.
- **Generated requests and members.** No real request, member or system was involved.
- **The date check finds a date, not whose date it is,** and reads a month with a year as its 1st unless a day or a
  listed qualifier stands near it (README, "Limits").
- **One model, one worker.** Only `gpt-5-nano` with minimal reasoning was run, and n8n ran one worker.
- **No actuary.** The value basis rests on the project's readings, some marked unverified, and on premises listed
  in section 8.
- **Not everything is built for termination** (section 8).
- **What leaves the machine:**
  - **at run time,** only the gateway's model calls, which carry invented requests and public text;
  - **at start,** pulling the images, the two image builds (which install packages from PyPI), the one-time
    fetch of the CIA workbook, and the egress check: the gateway looks up the model host's address and opens a TCP
    connection to it, sending no data;
  - **n8n's own calls home:** its diagnostics, version notices and templates are turned off. With those off it
    still tried one fetch from its own servers at start, and the network blocked it (`docs/n8n-notes.md`);
  - **the edge** has a route out, as every container that publishes a port does, but its code opens no connection;
  - **mail** goes only to the local catcher.

## 8. What production would need

- **Real mail.** A real mailbox, with its authentication, bounces, attachments, and spam and phishing filtering.
  The mail trigger must survive reconnects: the drill showed that a message marked unseen is taken only on the next
  arrival.
- **Identity.** Matching the member number, surname, date of birth and address on record checks that a request is
  consistent with the record. It does not prove who sent it, and an email address can be forged. A production desk
  needs an authenticated channel (a member portal or a verified sign-in), or a confirmation step before a pension
  starts.
- **A real old system.** Screen automation against a real legacy system needs its own service account with the
  least access, detection of screen changes so the robot fails loudly instead of misreading, rate limits agreed with
  the system's owners, and a test environment. The robot's search by reference and its member-and-amount check are
  the pattern; the screens are not.
- **Monitoring.** The reconciliations and the stall sweep exist, but nothing alerts on them. Production needs
  alerts, a dashboard of the queue and the rates, log retention, backups of the desk's and n8n's databases, and a
  runbook for re-driving failed cases.
- **The rest of termination.**
  - the s. 58(5) lines for a member in the month between the 55th birthday and the cutoff (R3);
  - r. 6 s. 58(3), and Act ss. 144 to 145.1;
  - interest to the payment date and the nine-month recomputation as computed amounts;
  - the actual spreads, which only paid data gives, so that the value is a single figure;
  - the employer's notice of termination as an input, in place of a record given to the old system.
- **The premises of the value basis** (`docs/legal-checks.md`), each needing an actuary's or a primary source's
  confirmation:
  - which table: that the one promulgated on 9 June 2015 is CPM2014 with CPM-B, from secondary sources (no agent
    read the Actuarial Standards Board's own notice);
  - that the four corners suffice: an argument, not a run;
  - two of the agents' readings the author chose to accept: that SOP 3530.06 does not apply to s. 72, and that the
    normal pension may be valued with both lives reaching the normal retirement date (the bounding reading);
  - several readings marked unverified, of how the table and the interest rates are applied.
- **Transport security.** The reviewer's sign-in is HTTP basic authentication over plain HTTP: fine on loopback, not
  on a shared network. Production needs TLS and the organisation's own sign-in.
- **An actuary.** A real plan's calculations would be the plan actuary's to certify.
- **Real data obligations.** Real members' personal information brings obligations this prototype never faced:
  for the mailbox, the model provider and the logs. Which apply is a question for counsel.
- **Licences for real use.** n8n's Sustainable Use License allows internal business use and non-commercial use
  (`docs/n8n-notes.md`). The model provider's terms for member data would also need reading.
- **Scale.** The measured runs are 60 requests with one n8n worker. Production volume would need the worker and
  lease settings tuned, and the reconciliations run on a schedule.

## 9. Glossary

- **Desk.** The administration desk of the plan, and the Python service (`services/desk/`) that does its work.
- **Robot.** The Playwright service that drives the old system's screens.
- **Old system, ENCLUME.** The simulated administration system, screens only.
- **Gateway.** The service that holds the model key and makes every model call.
- **Edge.** The small forwarder that publishes the screens' ports.
- **Separate calculator, oracle.** The second implementation, in `verify/` (section 5). **Worked-example calculator:**
  `tools/termination_examples.py`, written by the desk's own agent sessions; the run pages compare with it as a
  regression only, never as evidence.
- **Pass.** One run of the process-case workflow over a case. **Lease:** a pass's claim on its case, which keeps a
  second pass out. **Stall sweep:** the check that marks failed a case with no step for ten minutes and no live
  lease. **Re-drive:** run a failed case again from its recorded state.
- **In review.** A case waiting in the reviewer's queue.
- **Split.** One labelled set of generated requests. **Held out:** never used to change the reading prompt.
  **Retired:** a held-out split whose results led to a change, no longer cited as held out.
- **Trusted run.** Every reconciliation passed and no case was lost, failed or stalled.
- **Rescore** (used in the run history). The same recorded cases scored again by a later harness, with no request
  sent. **Rerun:** the same split sent again to a later version.
- **Spike.** A first, throwaway build, kept on its own branch and never merged, made to learn the problem.
- **Date grounding check.** Every date the model reads must be written in the request.
- **Readings.** The project's numbered interpretations of what the plan or the law leaves open: R1 to R18 in
  `docs/termination.md`, and the separate calculator's own (T1 to T14 for termination) in `verify/README.md`.
- **Rounding rule.** The specification's rule for rounding the value, then splitting it into its pieces: the
  s. 143 first payment and balance, the s. 8517 limit and cash excess, and the s. 66 refund right.
- **Bounding reading.** A reading chosen because it can only make a check harder to pass.
- **FAE.** Final average earnings. **YMPE:** the year's maximum pensionable earnings (in Québec, the MGA, maximum
  des gains admissibles). **NRD:** the normal retirement date, the first of the month after the member's 65th
  birthday.
- **Points.** Age plus years of service. **Subsidised:** a joint and survivor pension paid at the same amount as a
  life pension, the plan bearing the survivor's cost.
- **`U` and `E`** (used in the specification and the run pages). The earliest start date with no reduction, and the
  earliest start date allowed (the first of a month after the request is received).
- **Queue mode, worker, task runners.** n8n's arrangement in which a main process receives the triggers and a worker
  process runs the executions, passed through Redis; task runners run the code of n8n's Code nodes in a separate
  process.
- **UIDVALIDITY.** The number an IMAP mailbox gives itself, which changes when the mailbox is recreated.
- **Tune split.** A labelled set that may be used to change the reading prompt, unlike a held-out one.
- ***(by argument)*.** A claim that rests on reasoning written down in the specification, not on a run.
- **Cutoff, past the cutoff.** The normal retirement date minus ten years. A member who leaves later has no
  transfer right and may start a pension at once.
- **Valued.** A termination case with a transfer value computed (a range).
- **Band, both ends, four corners.** The CIA standard adds two spreads to the bond yields, each floored at 0 and capped
  at 1.5% (SOP 3540.07, .08). "Both ends" are (0, 0) and (1.5%, 1.5%); "the four corners" add (0, 1.5%) and (1.5%, 0).
- **r. 6, s. 58(5).** The regulation under the Act (CQLR c R-15.1, r. 6), and its section 58, paragraph 5: what
  the statement must give a member entitled to a pension that may start at once.
- **Type T.** The old system's code for a termination dossier.
- **SOP.** The CIA's Standards of Practice. **ITR:** the Income Tax Regulations.

## Appendix: how it got here

### The retirement spike, and what it taught

The first build was a spike: it ran five invented retirement requests end to end (mail and a form in, the model
reading, the robot reading the record and entering the case, a rule check, a PDF statement to the local catcher, a
reviewer's queue, an error workflow), plus an approval, a rejection, a rerun and an outage. An agent wrote what it
learned into `docs/problem.md`, and the product was then written anew from that file, not from the spike's code.
The lessons:

- **The model's self-rated confidence was useless here.** On five requests every field it read was right, yet it
  rated all five "low", with invented reasons. That is five cases on one small model, but it was enough to route
  only on checks a reader can verify.
- **A duplicate key must belong to the message, never to the run.** Two messages arrived in one n8n execution and
  shared a key, so the second request vanished without a trace.
- **A structured form needs no model.** Its fields map directly.
- **The old system can be driven through its screens both ways,** so a rerun must search before it enters.
- **The error path must land on the case,** not only on the failed node.
- **The reviewer's queue must survive a restart.**
- **"Seen before" must not mean "done".** A failed request resent by the member was stopped as a duplicate.
- **The spend caps had two holes:** a run was one execution, so the 5 USD run cap could never fire, and an
  unpriced model would have been called.

### The termination spike

On 2026-11-26 the author asked for termination requests. With no public source for the spreads, an agent put the
options: value at both ends of the standard's 0 to 1.5% band and send every case with a value to the reviewer, use a
public proxy, or license the paid data. The author chose the first. An agent also read SOP 3530.06 as applying to
termination values, and the author chose to keep that reading. Agent sessions read the Act's termination
sections, r. 6 ss. 58 and 67.4, CIA standards 3520 to 3550 and ITR s. 8517 from cached public text, drafted plan section
9 and `docs/termination.md`, and ran five invented requests end to end on a spike. Three lessons shaped the product:

- **SOP 3530.06 sets the size of every transfer.** With the plan's subsidised reduction kept for deferred members,
  the value is 1.3 to 1.8 times the value of the pension at the normal retirement date. The author chose to keep it (R2), from the project's options.
- **The last day of employment had one source,** the request. The product gives the old system an employment record
  and flags a stated last day the record does not confirm (R10).
- **The exported workflow is what runs.** The spike's first entries failed because the generator changed and the
  export did not. A test now fails when they differ.

### The versions

- **1.0 and 1.1 (2026-11-25): retirement.** The product, then the first two reviews' fixes: the broken-plan run, a
  sign-in on the reviewer's screens, the stall sweep sparing a live lease, and `heldout7` on members no split had
  used.
- **1.2 (2026-11-26): termination with a transfer right.** Members past the cutoff went to the reviewer with
  nothing drafted.
- **1.3 (2026-11-26 and 27): past the cutoff.** Every start option and the s. 58(5) statement; exact arithmetic for
  money after an offline comparison found the desk rounding a true half cent down where floating point put it a hair
  below; then the author's choices on plan 9.3 and 2.4, and the reruns cited in section 6.
- **1.4 to 1.7 (2026-11-27): running it.** The author's choices recorded; then a fresh clone, started by an agent
  following the README, showed what the README did not say; then `scripts/up.sh` learned to check every setting
  before writing anything.
- **The public text (2026-11-27).** The documents rewritten for an outside reader, the cost ledger's folder made a
  required setting, the simulated old system renamed to ENCLUME (its earlier name matched a real system's), and the
  headline runs reproduced from a fresh clone (section 6).

Every run, with how to read the changes in method between them, is in `docs/measurements/history.md`.

### The reviews

Eight rounds of AI agent review by one reviewer agent, separate from the sessions that wrote the code and of the
same model family, its context carried from round to round; each round was followed by a check of its fixes.

- **Round 1 (version 1.0).**
  - The README cited a run made of emails only, and one run had no report.
  - One case could run in two parallel passes; fixed with the state checks and the lease.
  - The queue reconciliation had failed unreported; an untrusted run now exits non-zero.
  - A resend under a new message id would have made a second dossier; it now goes to review.
  - The robot accepted any dossier under the same reference; it now checks the member and the amount.
  - A robot outage was recorded as "member not found"; it is now an outage.
  - Stalled cases went unmarked; the sweep finds them.
  - The egress check read any failure as "blocked"; it now probes by address.
  - The gateway's caps missed calls in flight and answers with no usage.

  Smaller items: one cost ledger, the label's inputs fed to the calculator, the desk's API unpublished, a pinned
  driver, the project name from `.env`.
- **Round 2.** The README overstated the independence of the two legal-check implementations, and the paragraph
  was rewritten to say what agreement can and cannot show. The legal comparison had never seen a failure, which led
  to the broken-plan run. The reviewer's screens had no sign-in. The premises of the value basis were listed as
  options for the author to choose among.
- **Round 3 (version 1.1).**
  - The table premise had been stated as a fact; it is now the project's premise.
  - The bounding reading had been called the author's decision; it is the project's reading.
  - The oldest runs had compared amounts by an older method; the history now shows those counts with that caveat.
- **Round 4 (version 1.2).** Two record fixes (the cost ledger's rows, a citation from the drill's own record). Its
  follow-ups went into 1.3:
  - a 29 February birthday crashed the termination path;
  - the guards on the band's ends;
  - two readings (R12, R13);
  - the robot's reuse check also matches type and date.
- **Round 5 (version 1.3).** The statements told most members past the cutoff that their pension "may start" on a
  date already past when the request arrived. That went to the author as a choice and became plan 9.3.
- **Round 6 (version 1.3, after the decisions).**
  - Text the author had not seen, the project's drafting of how plan 2.4 applies, was labelled as the author's; it was
    relabelled, and the author chose to keep it as drafted on 2026-11-27.
  - On a salary record that starts at joining, the desk referred a case the calculator computed; fixed.
- **Round 7 (versions 1.5 to 1.7, the start script).** Five settings inputs broke `scripts/up.sh`, three of them by
  putting a secret where it must not be: a quoted path wrote the generated secrets inside the checkout, a folder
  that already existed left the database password readable by other users, and a key given in place of its path
  was written into `.env`. The settings step now checks every value against the shape its setting allows, and
  refuses before writing anything. The reviewer probed it with a fake `docker`; those probes are not in this
  repository.
- **Round 8 (the public text).**
  - A sentence said every misreading so far had gone to review; two had gone out before the date grounding check
    and the question-mark rule existed. It now says what the run files show.
  - The cost ledger had a default folder, so a new checkout started its own count at zero and the month's cap could
    not see the month. There is no default now.
  - The reviews had been called fresh sessions each round.

In rounds 3, 6 and 8 the reviewer also traced the cited figures to the run files and the cost ledger.
