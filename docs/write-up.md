# Write-up: a pension desk's retirement requests, from discovery to production

**Everything here is invented: the plan, its sponsor, its members and their requests.** The public rules and
figures applied are real and cited (`docs/data-licences.md`). The calculations illustrate an automation; they are
not actuarial or legal advice.

**How it was made.** It was built with Claude Code (an AI coding agent) under the author's direction. The author
chose the process, set the requirements, and judged the pension rules: the plan text, the worked examples and
every ruling cited below are the author's. No person reviewed the code line by line. What validates it are the
checks described in section 5, each of which can fail. A behaviour that no test, drill step or run has been seen
to exercise is marked *(by reading)*: the code says so, but nothing has yet shown it. Agent reviewers with fresh context reviewed the product five times (section 6); no person reviewed the code.

Contents:
1. The process as it was
2. Discovery: what was read, the first build, what it taught
3. The process as built
4. Why each part has the shape it has
5. What was measured, and how
6. What the reviews found and what changed
7. What a production run would still need

## 1. The process as it was

A member of a defined benefit pension plan writes to the plan's administration desk to retire, by email or
through a web form, in French or in English. The desk must then:
- read the request;
- find the member;
- check the request against the member's record, the plan and the law;
- calculate the pension;
- enter the case in the administration system;
- send the member a statement;
- hand anything it cannot settle to a person, with the reasons.

The administration system is old. It has screens and no API: a clerk logs in, reads field codes, types dates as
DDMMYYYY, confirms, and sometimes meets a "system busy" screen.

"Straight-through" is the share of requests that go from arrival to statement sent with no human touch. The
author decided (2026-11-25) that a clean case's statement goes out untouched. Only flagged cases reach the
reviewer.

The plan is invented: the Pension Plan for the Salaried Employees of Ferronnerie Val-Brume inc.
(`plan/plan-text.md`).
- **Registration.** The plan is registered in Québec under the Supplemental Pension Plans Act and with the
  Canada Revenue Agency.
- **Accrual.** Its formula is a step rate: 1.3% of final average earnings up to the average YMPE, and 2.0% above
  it.
- **Final average earnings.** They are averaged over the three calendar years before retirement.
- **Reductions.** There is no reduction from age 62 or from 85 points (age plus service). Otherwise the pension
  is reduced by 0.25% for each complete month to the earlier of those two dates.
- **Forms.** With a spouse, the pension is a subsidised 60% joint and survivor pension. Without one, it is a life
  pension guaranteed for 60 months.

The author approved the plan text and the four worked examples (`docs/worked-examples.md`) on 2026-11-25 by
choosing among stated options: plan 5.3 counts complete months; the two legal checks are built; section 8.3
stands as drafted; the rest is accepted as drafted.

## 2. Discovery: what was read, the first build, what it taught

### What was read

- **The law and public figures.** Each source's reuse terms were read before anything from it was committed
  (`docs/data-licences.md`):
  - the Supplemental Pension Plans Act and its regulation;
  - the Income Tax Regulations (ss. 8503, 8504);
  - the Canada Revenue Agency's YMPE and defined benefit limits;
  - Statistics Canada's bond yields;
  - the Canadian Institute of Actuaries' Standards of Practice (ss. 3530, 3540);
  - the CIA's CPM2014 mortality table.

  A source whose terms are unread or do not allow copying is cited and never copied. The Québec act (its
  copyright page did not answer) and the CIA standards fall in that group. The CIA workbook is read at run time and never committed.
- **n8n's own documentation and its licence** (`docs/n8n-notes.md`):
  - which features the free edition has (queue mode, yes; external secrets and Git integration, no);
  - how to set the owner account from the environment;
  - how to import and publish workflows from files;
  - what the Sustainable Use License allows.

### The first build

The first build was a spike: a throwaway end-to-end version, kept on its own branch and never merged. It ran
five invented requests end to end:
- mail and a web form in;
- an AI step reading the request;
- a robot reading the member's record from the old system's screens;
- a rule check and a calculation;
- the case entered through the screens;
- a PDF statement mailed to a local mail catcher;
- a reviewer's queue that resumes the waiting run;
- an error workflow.

It also ran an approval, a rejection, a rerun and an outage.

### What it taught

What it taught is `docs/problem.md`, and the product was built from that file, not from the spike's code. The
lessons that shaped the product:
- **The model's self-rated confidence is worthless.** It rated all five correct readings "low", with invented
  reasons. Routing rests only on checks a reader can verify.
- **A duplicate key must belong to the message, never to the run.** Two messages arrived in one n8n execution and
  shared a key, so the second request vanished without a trace.
- **A structured form needs no model.** Its fields map directly.
- **The old system can be operated through its screens both ways.** A rerun must search before it enters.
- **The error path must land on the case.** In the spike it recorded the failed node but not the case.
- **The reviewer's queue must survive a restart.**
- **"Seen before" must not mean "done".** A failed request resent by the member was stopped as a duplicate.
- **The spend rails had two holes.** A run was one execution, so the 5 USD run cap could never fire, and an
  unpriced model would have been called.
- **The amounts reproduce from the plan text,** and the rule questions they raised went to the author.

## 3. The process as built

`compose.yaml` holds the whole system on one page. It starts with one command (`scripts/up.sh`).

```
 mail (GreenMail, local) ──┐                              ┌── gateway ── model API (the only outbound call)
 web form (n8n) ───────────┼── n8n: intake ── process case ┤
                           │      (main + worker, Redis)   ├── desk: case state, rules, legal checks, statement
                           │                               ├── robot (Playwright) ── old system's screens
 reviewer's screens ◄── edge ◄── desk UI (sign-in)         └── mail out (local catcher)
```

1. **Intake (n8n).** The mail trigger and the web form turn each arrival into a desk case.
   - An email's own Message-ID is its key; without one, the key is a fingerprint of its content.
   - The form's fields are mapped directly. Only its comment box goes to the model.
   - The form answers "received" only after the desk has recorded the case *(by reading)*.
2. **Process case (n8n).** It asks the desk for the case's next step and starts there, so any case can resume
   after an outage, a restart or a reviewer's wait. The steps:
   - read the free text: the AI step, through the gateway;
   - look up the member through the robot;
   - assess: the rules and the legal checks, on the desk;
   - for a clean case: enter it in the old system through the robot, record that mailing began, mail the
     statement, record it as sent;
   - for a flagged case: wait in the reviewer's queue, then continue on approval.
3. **The gateway** holds the model key, as a mounted file. It makes every model call and keeps the one cost ledger.
   - The model is called through n8n's HTTP Request node. n8n's AI nodes are not used, and n8n holds no model
     credential.
4. **The desk** owns each case's state and keeps three reconciliations: the mailbox, the reviewer's queue and
   stalled cases.
   - It decides what is clean (plan 8.3) and calculates.
   - It runs the two legal checks, writes the statement in the language on the member's record, and serves the
     reviewer's screens.
5. **The old system** (SAGIR-R, invented) and **the robot.** The old system has screens only. The robot reads the
   member and earnings screens and enters the case through the entry and confirm screens.
6. **The error workflow** marks the failing case failed, with its node and message. The desk shows the case, and
   it can be re-driven from its recorded state.
7. **The network.** Every service is on a Docker network with no route out, except two. The gateway reaches the
   model. The edge forwarder publishes the screens on one address; it has an outbound path because Docker gives
   one to a container that publishes ports, but its code opens no outbound connection.

## 4. Why each part has the shape it has

Each item is one design choice and the reason for it.

- **Routing never uses the model's view of itself.** A case is clean only when facts check out:
  - the member number, surname and date of birth the model read match the old system's record (plan 8.3);
  - the request came by the form or from the address on record;
  - every date the model read is written in the request (the model once turned a stated 15 July into 1 July);
  - the member asks no question (a question mark in the text is enough, because the model once missed one);
  - no other request from the same member is open;
  - the plan's dates hold;
  - the legal checks pass.

  The model's reading of the message's language proved unreliable, so statements use the language on the
  member's record.
- **The desk, not n8n, owns the state.** Each step is accepted only from the state it expects; otherwise it is
  refused with 409, so no step is recorded twice. A pass takes a lease on its case, and a second pass is refused
  at its start. Steps do not yet check which pass holds the lease *(by reading)*.
  - This was observed, not hypothetical: the same message delivered twice within a second once ran twice in
    parallel.
  - A duplicate resumes a case only when the case has failed, or when it is still at intake and nothing has
    touched it for a full lease period.
- **A rerun never acts twice.**
  - The robot searches the old system by the case's reference before entering. The reference is derived from the
    request itself, so a rerun of the same request finds its own dossier, and a desk whose case numbers restart
    cannot reuse another request's reference.
  - The robot refuses a dossier under that reference that shows another member or amount.
  - The statement is mailed only after the desk records that mailing began. Re-sending from that state needs an
    explicit "resend" *(by reading)*.
- **A lost case is found, not assumed away.**
  - Every message in the desk's mailbox must map to exactly one case, or the mailbox reconciliation fails. Each
    message is recorded with the mailbox's UIDVALIDITY, so a recreated mailbox is not mistaken for the old one
    *(by reading)*.
  - Every case in review must have a waiting n8n run, and every waiting run a case.
  - A case with no step for ten minutes, and no live lease, is marked failed.
- **An outage is not an answer.** If the robot cannot read the screens, the lookup is refused. n8n then retries
  and takes the error path; the case is never recorded as "member not found".
- **The plan's months are counted the way the author ruled.** Plan 5.3 counts complete months. Both end dates (the
  62nd birthday and the 85-point date) are computed as dates and then counted.
- **The two legal checks** (`docs/legal-checks.md`, `services/desk/statutes.py`):
  - **Income Tax Regulations s. 8503(3)(c)(ii)** caps an early pension at X(1 − 0.0025 Y).
  - **The Act's s. 72** requires the early pension to be worth at least the normal pension, valued at the start
    date. The value uses the basis its regulation names: the mortality table the Actuarial Standards Board
    promulgated on 9 June 2015, which this project takes to be CPM2014 with improvement scale CPM-B (a premise
    resting on secondary sources: `docs/legal-checks.md`), and Government of Canada bond yields from Statistics
    Canada.
  - The bond spreads the CIA standard needs are not public. The check therefore runs at the four corners of their
    allowed range and passes only if it passes at all four. That a pass at the corners implies a pass everywhere
    in between is an argument, not a run *(by argument, `docs/legal-checks.md`)*.
  - The normal pension is valued as if both lives reach the normal retirement date: the project's reading (bounding), not a ruling of the author's. It
    can only make the normal pension worth more, so a pass under it would be a pass under any reading that values
    a death benefit *(by argument)*.
  - A check that fails, or cannot run, sends the case to a person with the rule cited.
- **The model is a swappable part, and spend is capped before the call.**
  - The gateway reserves each call's worst case under a lock, so calls in flight count against the caps. It also
    caps the answer's length.
  - It prices by the model the answer names.
  - An answer it cannot price is booked at the worst case and halts every later call.
  - The caps are 5 USD per run and 25 USD per month.
- **Nothing leaves the machine but model calls.**
  - Every listener binds loopback, or one address set outside the repository, and a check fails on any port open
    on all interfaces (it has run green on every start; its failing case is *by reading*).
  - An egress check probes each service with a TCP connection by address. It fails when a probe did not run.
- **The published surface is the reviewer's screens only.**
  - They sit behind a sign-in with a generated local password, and each action carries a per-case token.
  - The desk's API is not published.
  - n8n's process webhook needs a token.
- **Secrets never pass through n8n.**
  - The model key reaches only the gateway, as a mounted file.
  - The webhook token is piped into n8n's credential store at start and never written to the repository.
  - A check before every commit refuses key-shaped strings, private paths, workflow files that carry credentials or
    sample data, any spreadsheet, and any file with the CIA workbook's fingerprint.

## 5. What was measured, and how

### The instruments

- **A labelled set** (`labelled/`), generated with its truth from a seeded generator, never from the model under
  test.
  - Requests are written many ways: French and English, dates in words, missing, contradictory or wrong facts,
    typos, questions, other request types, wrong senders.
  - Splits are by seed. The `tune` split may be used to change the reading prompt; a held-out split never is.
  - A held-out split whose results led to any change is retired and replaced by a new one (`docs/prompt-log.md`).
  - The members are invented too (`members/generate.py`): 300 of them. Every split up to `heldout6` drew from the
    first 200; `heldout7` draws only from the other 100.
- **A separate calculator** (`verify/`) gives the expected amounts and its own legal checks. It was written from
  the plan text and the specification and shares no code with the desk.
- **The harness** (`harness/run.py`) sends the requests as they would arrive and scores every case. It reports
  with counts:
  - the straight-through rate, by channel;
  - the share sent to review, and how many needed it;
  - the cases that needed review but went out clean;
  - the error of each extracted field;
  - amounts against the calculator, on the label's member and start date;
  - the legal checks, field by field, against the calculator's;
  - the three reconciliations;
  - the model cost.

  It exits non-zero unless the run can be trusted *(by reading: every cited run was trusted)*.
- **A broken-plan run** (`harness/mutated.py`). On the real plan every legal check passes with a wide margin, so
  agreement on a pass says nothing about a failure. This run changes plan 5.3 on both sides at once and requires
  both sides to fail and to agree:
  - with no reduction, s. 8503 must fail;
  - with 1% a month, s. 72 must fail.
- **A failure drill** (`scripts/drill.sh`). Each step fails the drill if what it guards does not hold:
  - robot and old-system outages, each re-driven to sent;
  - one message delivered twice in the same second;
  - the same message after the case is sent;
  - a resend under a new id;
  - a foreign dossier under the case's reference;
  - a second pass over a held case;
  - a stalled case, and a case with a live lease that must not be swept;
  - the published screens' sign-in and tokens;
  - a reviewer's approval and a double submit;
  - a message the trigger skipped;
  - the reconciliations.

### Every run, in order

All of them are in `docs/measurements/`; the reason each one led to the next is in `docs/prompt-log.md`.

| Run | Requests | Straight-through | To review (needed) | Needed review, went clean | Amounts vs calculator | Cost USD |
|---|---|---|---|---|---|---|
| [tune 204150Z](measurements/eval-tune-20261125T204150Z.md) | 6 | 2 | 4 (4) | 0 | 4 on the desk's inputs, older harness: 2 one month apart, 0 other | 0.000361 |
| [heldout 204545Z](measurements/eval-heldout-20261125T204545Z.md) | 60 | 30 | 30 (30) | 1 | 51 on the desk's inputs, older harness: 17 one month apart, 0 other | 0.003256 |
| [heldout2 204754Z](measurements/eval-heldout2-20261125T204754Z.md) | 60 | 26 | 34 (34) | 1 (a labelling error) | 52 on the desk's inputs, older harness: 17 one month apart, 0 other | 0.003568 |
| [heldout2 204928Z](measurements/eval-heldout2-20261125T204928Z.md) | 54, email | 22 | 32 (32) | 0 | 14 match, 8 one month apart | 0.003390 |
| [heldout2 210009Z](measurements/eval-heldout2-20261125T210009Z.md) | 54, email | 22 | 32 (32) | 0 | 46 on the desk's inputs, older harness: 15 one month apart, 0 other | 0.003410 |
| [heldout3 213307Z](measurements/eval-heldout3-20261125T213307Z.md) | 60: 50 email, 10 form | 23 | 37 (37) | 1 | 16 match, 6 one month apart | 0.003357 |
| [heldout4 213843Z](measurements/eval-heldout4-20261125T213843Z.md) | 60: 51 email, 9 form | 31 | 29 (28) | 0 | 22 match, 10 one month apart | 0.003327 |
| [heldout5 215536Z](measurements/eval-heldout5-20261125T215536Z.md) | 60: 52 email, 8 form | 26 | 34 (34) | 0 | 26 match | 0.003262 |
| [heldout6 220228Z](measurements/eval-heldout6-20261125T220228Z.md) | 60: 53 email, 7 form | 22 | 38 (38) | 0 | 22 match | 0.003521 |
| [heldout7 224005Z](measurements/eval-heldout7-20261125T224005Z.md) | 60: 50 email, 10 form | 27 | 33 (33) | 0 | 27 match | 0.003412 |

How to read the table:
- **The amounts column changed method.** The four runs marked "desk's inputs, older harness" compared every case
  that had a calculation, feeding the calculator the desk's own retirement date and the member as the desk read
  it. From 204928Z on, the harness feeds it the label's member and start date and compares clean cases only. The
  two kinds of count are not comparable.
- **The first heldout run** missed one case: the model rewrote a stated 15 July as 1 July. That led to the date
  grounding rule, and the split was retired.
- **heldout2 204754Z**'s miss was the generator's fault: a surname "typo" that changed nothing.
- **heldout2 204928Z** stalled on a duplicate form. Its report was written afterwards from its recorded cases, and
  the harness was changed to skip a form already submitted.
- **The queue reconciliation failed** on heldout 204545Z, heldout2 204754Z and heldout2 210009Z, and the harness
  did not yet report it. The cause was one n8n run left waiting by the parallel-pass fault (section 6); it was
  cancelled by hand. 204928Z's report, written after that, shows the reconciliation passing.
- **heldout3** missed a question in a form's comment box. That led to the question-mark rule, and the split was
  retired.
- **The "one month apart" amounts** were the open question on plan 5.3. The author ruled for complete months.
  Recomputed offline with the ruling, heldout4's 10 became matches; that recompute is recorded in
  `docs/prompt-log.md`, not as a tracked run.
- **heldout5** came before the calculator had legal checks. Comparing the two on its members found a rounding
  fault in a desk change before that change was measured, so heldout5 was retired.

### The cited run

The cited run is
[eval-heldout7-20261125T224005Z](measurements/eval-heldout7-20261125T224005Z.md). Its split is new (seed 808)
and so are its members (201 to 300). It ran on a stack started from empty, and no reviewer acted during it.

| Measure | Result |
|---|---|
| Straight-through | 27 / 60 (45%): email 22 / 50, form 5 / 10 |
| Sent to review | 33; the label says all 33 needed it |
| Needed review but went out clean | 0 |
| Failed, lost, stalled | 0, 0, 0; all three reconciliations passed |
| Extraction errors | request type, member number, surname, date of birth, retirement date, spouse: 0; question 1 / 56; language 8 / 60 |
| Amounts against the calculator | 27 of 27 match |
| Legal checks, desk | s. 8503: 56 cases, all pass; s. 72: 56 cases, all pass (rates of October 2026) |
| Legal checks against the calculator | 27 of 27 agree on both, field by field, to the cent |
| Model cost | 0.003412 USD, about 0.0057 USD per hundred requests |

The broken-plan run on the same 27 members and dates is
[mutated-heldout7-20261125T224054Z](measurements/mutated-heldout7-20261125T224054Z.md):
- with no reduction, s. 8503 failed on both sides for 5 cases;
- with 1% a month, s. 72 failed on both sides for 5 cases;
- all 27 agreed field by field in both.

The drill on that stack, [drill-20261125T224059Z](measurements/drill-20261125T224059Z.md), held at every step.

### What these numbers do not show

- **The labelled set is generated.** It is only as varied as its generator, and 60 requests give wide margins.
- **The review share is high by design,** because about half the requests carry a fault.
- **Only clean requests have expected figures,** so the calculator comparison covers the clean cases.
- **The legal agreement shows two code paths computing the same readings, not that the readings are right.**
  - Every reading the specification left open is shared with the calculator.
  - The desk's author read the calculator's documented readings before finishing the desk's checks.
  - Several readings are marked unverified, and no actuary has checked any of them.
- **The comparison allows one cent.**
- **No real request, member or system was involved.**

## 6. What the reviews found and what changed

Five reviews were done by agents with fresh context, reading the code and the live stack; no person reviewed the
code.

### The first review: 1 blocking, 9 important, 8 minor

- **Blocking.** The README cited a run made of emails only, and one run had no report. The README now names the
  channels and cites only the newest run; every run has a report.
- **Important.**
  - One case could run in two parallel passes, as observed with a message delivered twice in a second. Fixed with
    the compare-and-set and the lease; the drill sends the same message twice in the same second and requires one
    case, one model call and one statement.
  - The queue reconciliation had failed and nothing reported it. It is now printed, and an untrusted run exits
    non-zero.
  - A resend under a new message id would create a second dossier. It now goes to review as a possible duplicate.
  - The robot accepted any dossier with the same reference. It now checks the member and the amount.
  - A robot outage was recorded as "member not found". It is now an outage that takes the error path.
  - Some cases could stall with no mark. The stall sweep now finds them.
  - The egress check read any failure as "blocked". It now probes by address, and a probe that did not run is a
    failure.
  - The instrument labelling amount differences could not fail. It was replaced, then removed once plan 5.3 was
    ruled.
  - The gateway's caps were blind to an answer with no usage and to calls in flight. It now reserves before the
    call and halts on an answer it cannot price.
- **Minor.**
  - The cost ledger had one copy per checkout. It now has one home.
  - The harness fed the calculator the desk's inputs. It now feeds the label's.
  - The desk's API was published, with no CSRF tokens. Now only the screens are published, with tokens.
  - Smaller error-path gaps were closed: a mailing state, a decision under the lock, UIDVALIDITY.
  - The listeners check could pass silently. It now refuses to run without its tools.
  - A database driver was not pinned. It is now pinned exactly.
  - The Compose project name could collide with another checkout's. It now comes from `.env`.
  - One wording nit in the n8n notes was corrected.

### The second review: merge after two fixes, plus seven minor findings

- **The two fixes before merge.**
  - The README overstated the independence of the two legal-check implementations. The paragraph was rewritten
    to say what agreement can and cannot show.
  - The cost ledger needed one committed home. It was committed in the main line.
- **The minor findings, fixed in version 1.1.**
  - The legal comparison never saw a failure. The broken-plan run now requires both sides to fail and agree.
  - The stall sweep could mark a slow live pass failed. It now leaves a case with a live lease alone.
  - The cited split's members recurred from earlier splits. `heldout7` uses members no split had seen.
  - The reviewer's screens had no sign-in. They now sit behind one (the drill shows 401 without it; that they
    were open before is *by reading*).
  - Only `.gitignore` kept the CIA workbook out of a commit, and the calculator did not check the workbook's
    fingerprint. Both are fixed.
  - The default project name was the first build's. It is now distinct, and `up.sh` refuses a name another
    checkout uses.
  - The comparison skipped a field missing on one side. That is now a difference.
- **What the review noted for the author** (`docs/legal-checks.md`, "Premises"):
  - the premise of which mortality table is promulgated;
  - why SOP 3530.06 is not applied to s. 72;
  - why the four spread corners suffice.

### The third review: version 1.1, merge after three fixes

- It found the minor findings done, apart from the second half of the lease fix (steps still accept a write
  from any pass). It checked every number on this page against the run files and the cost ledger.
- **The three fixes, made:**
  - the table premise was stated as a fact; it is now stated as the project's premise;
  - this page said the oldest runs had not compared amounts; they had, by an older method, and the table now
    shows those counts with that caveat;
  - the bounding reading for s. 72 was called the author's ruling; it is the project's reading, and it is now
    listed among the premises below.
- **Wording, also corrected:** what resumes a duplicate; what the request-derived reference guarantees; that the
  corner sufficiency is an argument; that the edge has a route out; that the Québec act's terms are unread;
  where heldout4's recompute is recorded; that "approved" (a choice among stated options), not "reviewed",
  describes the author's part in the plan text.

### The fourth review: version 1.2, merge after two fixes

An agent review of the termination version. The two fixes: the cost ledger's rows committed, and the type T
approval cited from the drill's own record. Its follow-ups were taken into version 1.3 (section 7a): the
29 February crash, the guards on the band's ends, two readings (R12, R13), the robot's reuse check, the rescore's
due date, and wording.

### The fifth review: version 1.3, merge after eight named fixes

An agent review of the r. 6 s. 58(5) statement. The substantive fix: the statement told most of the held-out
members past the cutoff that their pension "may start" on a date already past when the request arrived; the desk
now says so beside the date and gives the reviewer a reason, and Reading R17 puts the choice to the author. The
others: what is approved and what waits, said in the page and the code; the annuity-purchase line read from the
plan data; no statement of a record the robot did not read; what the 29 February test checks; this count of
reviews; and the restored run report marked as restored. Its follow-ups were made too: a reason for the member in
the month between 55 and the cutoff, one implementation of plan 4.1, exact rounding of the retirement annual, the
spouse's waiver named, French number format, the 58(5) monthly amount compared, and worked examples for section 11.

## 7. Termination, version 1.2

**Discovery and the spike.** The author's decision of 2026-11-26 asked for termination requests: commuted values at
both ends of the spread band (the FTSE index data behind the spreads is paid and not used), every case with a
transfer value to the reviewer, and SOP 3530.06 applied to termination values. The Act's termination sections, its
regulation's statement contents (r. 6 s. 58) and value basis (s. 67.4), SOP 3520 to 3550 and ITR s. 8517 were read
from cached public text. A spike on a branch never merged drafted plan section 9 and `docs/termination.md`, ran
five invented requests end to end, and taught the problem file (`docs/problem.md`, "Termination: what the spike
taught"). Three of its lessons shaped the product:
- **SOP 3530.06 sets the size of every transfer.** With the plan's subsidised reduction kept for deferred members,
  the value is 1.3 to 1.8 times the value of the pension at the normal retirement date. The author kept it (R2).
- **The termination date had one source.** Only the request stated it. The product gives the old system an
  employment record (a new screen the robot reads), and a stated last day it does not confirm goes to review (R10).
- **The exported workflow is what runs.** The spike's first entries failed because the builder changed and the
  export did not. A test now fails when they differ, and the robot's own error text reaches the case.

**What was built.** The author approved plan section 9, the page's readings R1 to R10 and four worked examples
on 2026-11-26 (what was added later was approved on 2026-11-26 and 2026-11-27: see the page's Status), and a Rounding rule was added the same day. The desk's termination code was written anew from the page (the
spike's code was not copied): the transfer cutoff (the normal retirement date minus 10 years), the deferred
pension, the reduction with points frozen at termination, every commencement date from 55 with the value at each
(interest only before it, because the Act's s. 86 death benefit is the value itself), SOP 3530.06 at each end of
the band, then the s. 143 split, the s. 8517 limit and the s. 66 test on the rounded value. A termination form
joins the email path. Every termination goes to review (plan 9.12). A member past the cutoff is entitled to an
immediate pension; its statement (r. 6 s. 58(5)) is not drafted, so the reviewer answers by hand and the screen
offers no approval. The labelled set grew two termination splits from members 301 to 400, a pool new by design
(some recent joiners, many with a last day on record), each request carrying the contract the separate
calculator takes.

**What was measured.** The tuning split ([eval-term_tune-20261126T022737Z](measurements/eval-term_tune-20261126T022737Z.md),
40 requests) led to no prompt change. The held-out split
([eval-term_heldout-20261126T023148Z](measurements/eval-term_heldout-20261126T023148Z.md), 60 requests from
members 341 to 400, stack started from empty) is the cited run:

| Measure | Result |
|---|---|
| Terminations to review | 43 / 43 |
| Last day flagged exactly when the record does not confirm it | 43 / 43 |
| Against the separate calculator (`verify/termination.py`, on the label's member and request) | 43 / 43 agree: transfer right; and for the 15 with one, service, deferred pension, earliest unreduced date, rates month and both ends to the cent |
| Retirement requests | 6 / 6 clean and matching the calculator; 2 from members whose employment had ended, both to review |
| Needed review but went clean | 0 / 60 |
| Extraction | last day of employment 0 / 51 errors; date of birth 4 / 60 (slash dates read month first, each caught as a mismatch) |
| Model cost | 0.0036 USD |

**What these do not show.** The two implementations follow one page and agree; the page's figures were judged by
the author on four examples, not by an actuary. The desk's author wrote the worked-example calculator too, so its
agreement with the desk is a regression only; the separate calculator is the comparison that counts, and its
readings were compared through its documented fields, not its code. No refund case arose in the held-out split.
One did in the tuning split: its refund right agrees with the separate calculator (pieces comparison, below), and its
range was compared only in a rescore whose report is marked not trusted. No reviewer acted during the run, so no termination was entered or sent
in it. The failure drill (`docs/measurements/drill-20261126T024554Z.md`) approved a termination case with a value;
it was entered as type T through the screens (T-000041) and its statement sent, and a second submit was refused (409).
The desk also refuses to approve a case past the cutoff (409). On the tuning stack, before
that refusal existed, such a case was approved, entered, and then failed at printing because it has no statement;
that is why the refusal was added.

**After the cited run.** The Rounding rule's pieces were compared offline with the separate calculator's output on
every valued case of both termination runs: 24 of 24 agree on the s. 143 first payment and balance, the s. 8517
limit and cash excess, and the s. 66 right, to the cent ([term-pieces-20261126](measurements/term-pieces-20261126.md)).
Retirement was measured again on version 1.2 by a second run of heldout7
([eval-heldout7-20261126T023826Z](measurements/eval-heldout7-20261126T023826Z.md)): the same 27 of 60
straight-through, 0 missed, 27 of 27 amounts and legal checks agreeing. The new field had one effect there: on the
three messages that say only "leaving at the end of the month", the model invented a last day (2024-11-30); the
date grounding check flagged each. The drill held at every step
([drill-20261126T024554Z](measurements/drill-20261126T024554Z.md)).

A boundary case then showed a reading the page left open: whether a deferred pension can start on the last day of
active membership, when that day is the first of a month. The project now reads that it cannot (R11, then pending; the
author approved it on 2026-11-26), as the separate calculator does (its T3); the desk changed to that reading, so the
agreement on this case is not independent evidence. On the built case the desk's range moved from
864,879.11 to 1,063,797.85 to the calculator's 863,826.37 to 1,063,027.43. A second run of term_heldout
([eval-term_heldout-20261126T025201Z](measurements/eval-term_heldout-20261126T025201Z.md)) compared the s. 113 due
date with `received` set to the day each request was sent: 34 of 35 agree, and 33 of 35 cases agree on every compared field (for a case past the cutoff that was two fields,
the transfer right and the due date: the calculator then stopped before the pension); the
two others are the model's misreadings (a request read as "other", a slash date read month first), both sent to
review.

## 7a. Termination, version 1.3: past the transfer cutoff

**What was built.** A member whose last day is after the normal retirement date minus 10 years has no transfer
right and is entitled to a pension that may start at once. Version 1.2 sent that case to the reviewer with nothing
drafted. Version 1.3 specifies it first (`docs/termination.md` section 11, from r. 6 s. 58 read in the cached
public text) and then builds it: every start date from the first of the month after the last day to the normal
retirement date, each with its reduction and amount, and the r. 6 s. 58(5) statement (the start date, the amount
and its reduction, the choices, and the items that are none for this plan). Section 11 and readings R12 to R15, R17 and R18 were
then the project's and waited for the author (approved on 2026-11-26 and 2026-11-27: section 7b). The separate calculator was extended to the same cases by its own author,
and the harness compares every start option with it.

Four smaller changes came from the agent review of version 1.2 (the fourth), none from a held-out result: a 29 February
birthday crashed the desk's termination path and now reaches an age on 28 February in a common year, the reading
the author approved for the separate calculator on 2026-11-25 (R16); the desk drafts no range when SOP
3530.06 would apply at one end of the band and not the other, or when the high end exceeds the low; the robot's
reuse check also matches the dossier's type and date; a rescore no longer compares the s. 113 due date unless the
run recorded the send days. An offline comparison of the two calculators then showed the desk rounding a true half
cent down where binary floating point put the amount a hair below it; the pension is now an exact fraction
(`tests/test_desk_termination.py` works one case by hand).

**What was measured.** A fresh held-out split, `term_heldout2`
([eval-term_heldout2-20261126T032542Z](measurements/eval-term_heldout2-20261126T032542Z.md)), from members 401 to
500, added for it and never used before, on a stack started from empty: 49 terminations (35 by email, 14 by the
form), all 49 to review, all 49 agreeing with the separate calculator; 37 were past the cutoff, and for the 35 with a
start date every option (2,176 in all) agreed to the cent. The other 2 had left after the normal retirement date:
both calculators give no option, and the desk refers them with no statement. The 12 valued cases agree on the range
and on every Rounding piece ([term-pieces-term_heldout2-20261126](measurements/term-pieces-term_heldout2-20261126.md)).
The counts of past-cutoff cases and options come from the same records scored again
([...-rescored](measurements/eval-term_heldout2-20261126T032542Z-rescored.md)); that rescore first replaced the
as-run report file, which was restored from the run's printed output (they differ only in the elapsed time, the
note and that row's label), and a rescore now always writes its own file.

**What these do not show.** The page's section 11 has not been judged by the author; two calculators following one
page agree, which is not the same as being right. The generator draws birthdays from days 1 to 28, so a
29 February birthday is checked only by a constructed test case, which runs the separate calculator on the same
record and compares all 78 start options (date, reduction and amount). The calculator's rounding of some exact half cents down was found offline only, and none occurred in the
run; the calculator now computes exactly and rounds half up once, and the offline comparison rerun on it found no
difference. No reviewer acted during the run;
afterwards the failure drill ([drill-20261126T033409Z](measurements/drill-20261126T033409Z.md)) approved one 58(5)
case from it, which was entered as type T (T-000007) and its one statement sent, and every other step held.

## 7b. The author's rulings of 2026-11-26, and a rerun

The author accepted section 11, its four examples and readings R11 to R15 as drafted, and ruled on the two
questions the reviews had raised. **R17** became plan 9.3: a pension starts on the first of a month after the day
the committee receives the request. The statements now offer only such dates (the value is still determined at the
termination date, which is the project's drafting), so the past-start note of the fifth review could no longer fire and was removed. **R18** became
plan 2.4: in the author's words, "only salary paid while a member, averaged over the membership time in the three
years". The project drafted how: each FAE year weighted by its months of membership, the average YMPE on the same
weights, salary taken as paid evenly, a referral when no year has a month of membership, for retirement and
termination alike; that drafting, R17's "the value is unchanged" and the statements' "earliest unreduced start
offered" (the later of `U` and `E`) were accepted as drafted by the author on 2026-11-27, with the specification's
last waiting items and the separate calculator's readings 12 to 29 (its reading 23 staying the project's bounding reading). The desk and the separate calculator were changed apart, each from the ruling's text, and
compared offline before any run; the four approved termination examples and the approved retirement examples did
not move, and one section 11 example (VB100480) did.

So that no stored case predates the rulings, the stack was started again from empty and two splits were **rerun
after the rules change**, with the prompt unchanged: `term_heldout2`
([eval-term_heldout2-20261127T022332Z](measurements/eval-term_heldout2-20261127T022332Z.md)), 49 of 49
terminations agreeing with the separate calculator, 2,100 start options all after the day received, 9 members
with R18 weights; and `heldout7` ([eval-heldout7-20261127T022435Z](measurements/eval-heldout7-20261127T022435Z.md)),
27 of 60 straight-through and 27 of 27 amounts equal, as before. These are reruns, not new held-out measurements:
both splits had been run before, and the earlier reports stay as dated history. The failure drill on the same stack held at every step
([drill-20261127T022552Z](measurements/drill-20261127T022552Z.md)) and approved a 58(5) case, entered as type T and
sent.

## 8. What a production run would still need

- **Real mail.** The mailbox here is a local catcher. A production desk needs a real mailbox, with its own
  authentication, bounces, attachments, and spam and phishing filtering. Its mail trigger must survive
  reconnects; the drill showed that a message marked unseen is taken only on the next arrival.
- **Identity.** Plan 8.3 matching (member number, surname, date of birth, address on record) checks that a request
  is consistent with the record. It does not prove who sent it. An email address can be forged. A production desk
  needs an authenticated channel (a member portal or a verified sign-in), or a confirmation step before a pension
  starts.
- **A real old system.** Screen automation against a real legacy system needs:
  - its own service account with the least access;
  - detection of screen changes, so the robot fails loudly instead of misreading;
  - rate limits agreed with the system's owners;
  - a test environment.

  The robot's reference search and its member-and-amount check are the pattern. The screens are not.
- **Monitoring.** The reconciliations and the stall sweep exist, but nothing alerts on them. Production needs:
  - alerts when a reconciliation fails or a case stalls;
  - a dashboard of the queue and the rates;
  - log retention;
  - backups of the desk's database and of n8n's;
  - a runbook for re-driving failed cases.
- **Termination, what is left.** The author's look at the parts the page's Status still lists; the s. 66 refund test
  past the transfer cutoff (R14); a record of early benefits, seizures and partitions for r. 6 s. 58(5)(b); the
  58(5) lines for a member in the month between the 55th birthday and the cutoff (R3); r. 6 s. 58(3); Act ss. 144 to 145.1; interest to the payment date and the 9-month recomputation as
  computed amounts; the actual spreads, which only paid data gives, so a reviewer sets the value paid; the
  employer's notice of termination as an input in place of a record the old system was given.
- **The legal premises of the value basis.** Four premises in `docs/legal-checks.md` rest on reading, not on a
  primary source or a ruling:
  - that the table promulgated on 9 June 2015 is CPM2014 with CPM-B (the Actuarial Standards Board's own notice was
    not read);
  - that SOP 3530.06 does not apply to s. 72;
  - that the normal pension may be valued with both lives reaching the normal retirement date (the project's
    bounding reading);
  - several unverified readings of how the table and the interest rates are applied.

  Each needs a primary source or a ruling.
- **Transport security.** The reviewer's sign-in is HTTP basic authentication over plain HTTP. That is fine on
  loopback or a private tailnet address, and not on a shared LAN address without TLS. Production needs TLS and
  the organisation's own sign-in.
- **An actuary's review.** No actuary has reviewed the plan, the readings or the checks. A real plan's
  calculations would be the plan actuary's to certify.
- **Real data obligations.** Real members' personal information brings obligations this demonstration never
  faced. Which ones apply, and what they require of the mailbox, the model provider and the logs, is a question
  for counsel, not for this repository.
- **Licences for real use.** n8n's Sustainable Use License allows internal business use and non-commercial use
  (`docs/n8n-notes.md`). The model provider's terms for member data would also need reading.
- **Scale and concurrency.** The measured runs are 60 requests with one n8n worker. Production volume would need
  the worker and lease settings tuned, and the reconciliations run on a schedule.
