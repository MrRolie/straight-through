# straight-through

On 60 held-out synthetic requests to a pension desk, most of them to retire, all 23 clean ones were completed with no
human touch, each pension equal to a separate calculator's to the cent, and all 37 built to need a person went to a
reviewer, 13 of them on a member whose record in the old system carries an early benefit, a seizure, a transfer or
partition of benefits, a transfer in or a purchase of past service (run [eval-heldout8-20261203T040328Z](docs/measurements/eval-heldout8-20261203T040328Z.md),
version 2.9).

This is a production-shaped prototype of a pension plan's administration desk, orchestrated by n8n and built with an
AI coding agent (Claude Code) under the author's direction. It works on top of an existing administration system that
it does not own: it reads and writes the member's record only through that system's screens, as a clerk would. Here
that old system (ENCLUME) is a stand-in written for the demo, and the plan, its sponsor, its members and their
requests are all invented.

See it without installing: stills of [the form](docs/demo/1-retirement-form.png),
[the desk's list](docs/demo/2-desk-retirement-sent.png), [a statement](docs/demo/3-retirement-statement.png),
[the reviewer's queue](docs/demo/4-reviewer-queue.png), [an approval](docs/demo/5-reviewer-approve.png) and
[a termination statement](docs/demo/6-termination-statement.png); the [retirement](docs/demo/statement-retirement.pdf)
and [termination](docs/demo/statement-termination.pdf) statements as mailed; and two videos of about 16 and 20 seconds
([retirement](docs/demo/video-a-retirement.webm), [termination](docs/demo/video-b-termination.webm)), to download if
your browser does not play them in place.

The calculations illustrate an automation. They are not actuarial or legal advice.

## What it does

A member writes to retire, or to say they are leaving their employer, by email or through a web form, in French or
English. For each request the desk:

1. reads it: a form's fields map directly, and free text goes to a small language model;
2. finds the member in the old system, through its screens, as a clerk would;
3. checks the request against that record, the plan's rules and two legal rules;
4. calculates the pension, or for a termination the transfer value and the start options;
5. enters the case in the old system, sets the member's status there and reads it back, and mails the member a PDF
   statement;
6. or, when anything does not check out, sends the case to a human reviewer with its reasons.

For a termination, a second calculator, written separately from the same specification, computes the statement
again from the same record and request (plan 9.12 as amended on 2026-12-02: the author chose the amendment from the
project's proposed options; its wording and its readings R77 to R86 are the project's reading). The statement goes out with no
reviewer only when every fact is confirmed on the old system (the last day of employment as the employer reported it,
the member's identity, final earnings for every year used, and, since the author's choices of 2026-12-02 from the
project's proposed options, no early
benefit, seizure, transfer or partition of benefits, transfer in or purchase of service in the old system's register,
read in full), the day received is dated by the mailbox or the form, the
member asks nothing (a request for the statement itself is not a question) and the model notes nothing odd, the desk has no other case on the member in any state, the desk
gives no reason of any kind, and the two calculators agree to the cent on every figure, read back from the statement
as it will be mailed. Anything else goes to the reviewer with both figures (`docs/termination.md`, section 13). By the
author's choices of 2026-12-02 from the project's proposed options, the desk values the deferred pension of a member
too close to retirement to transfer (past the transfer cutoff) and runs the refund test of the Act's s. 66 for that
member as well, and the s. 8517 transfer limit falling inside the value range is no longer a reason for the reviewer
(`docs/termination.md` sections 8, 9, 11). **In force since 2026-12-03: a termination past the transfer cutoff goes
out with no reviewer** when the old system's register is read in full and empty, the s. 66 test says the member has
no refund right, and nothing else stops it. This rests on the project's Readings R88 (the value the s. 66 test uses:
sections 5 and 6 at the termination date, with SOP 3530.06) and R89 (what the refund line prints), adopted on
2026-12-03 (the setting `PAST_CUTOFF_STRAIGHT_THROUGH_R88` on). The desk in force (version 2.8) was run end to end
once on `term_heldout4`, a spent set (a regression, not held out): 0 of 35 requests needing a person were sent and 19
of 25 clean ones were (7 of 9 past the cutoff), each statement as mailed read back against the separate calculator and
mailed only after the register, read again, was found unchanged (19 of 19)
([eval-term_heldout4-20261203T015045Z](docs/measurements/eval-term_heldout4-20261203T015045Z.md)). Both calculators value on R88's basis, so their agreement cannot test it. Just before
anything is mailed (a termination's since 2026-12-02, every case's since version 2.9), the robot reads the old system's
register again; a changed read, or one not whole, sends the case back to the reviewer. The public rules and figures it applies are real and cited (`docs/data-licences.md`).

A member then answers the termination statement, by a third form or by email: keep the deferred pension, transfer
its value, or take a refund where the statement says so. The answer is tied to its statement by the reference the
statement prints. It always goes to the reviewer. Approval is impossible when the answer names another member's
statement, a statement not yet sent, a choice the statement did not offer, or a closed window. Once the reviewer
approves, the desk enters the answer in the old system and mails a confirmation, or for a refund the committee's
notice asking for instructions. The readings these rules rest on are the project's, chosen by the author from its
proposals on 2026-12-01 (`docs/termination.md`, section 12). The answer's reading is measured on a held-out set of 60 answers (below).

A retirement statement sent before the last pay of a year it averages says the pension is an estimate. Once that year
is over and the old system shows the payroll's final figure, a daily workflow recomputes the pension with the same
rules: an unchanged amount is confirmed to the member; a changed one goes to the reviewer with both amounts and a
drafted revised statement, which gives the adjustment for the payments already made at the estimate. A final figure
still missing after 45 days raises an alert to the reviewer. A year counts as an estimate until the old system marks it final, so a
request received in January, before that mark, is an estimate too. The readings this rests on (R31 to R36,
`docs/worked-examples.md`, "Year-end recompute") are the project's readings, chosen by the author from its proposals
on 2026-12-01, each the recommended option. No
labelled set measures this path.

**The member's status (version 3.0, 2026-12-04).** The old system keeps each member's status (ACTIF, RETRAITE,
TERMINE, DIFFERE, TRANSFERE, REMBOURSE) with its history, on a screen of its own. Once a case's benefit file is
entered, the robot reads the status, writes the change the case calls for (a retirement: RETRAITE from the start date,
the pension and its form; a termination: TERMINE from the termination date with the deferred pension; an approved
answer: DIFFERE, TRANSFERE or REMBOURSE from the day it was received; a recompute that changes the pension: RETRAITE
with the revised amount), confirms it and reads it back. Nothing is mailed until the status read back equals, field by
field, what the desk computed; a status that differs, or an old system that stays busy, leaves the case failed and
re-drivable, never mailed. On a case's first pass the status is written only after every check that could send the
case back to a person, so a case routed to a person changes no status. A re-drive's pass (after a failure between
the status and the mail) or a recount can still send back a case whose status an earlier pass wrote: the case then
carries a reason naming the status written, and any decision but approval (a decline, a referral, an answer by hand,
a letter) first cancels the change through the old system's own cancellation screen, back to the status it replaced,
recorded in the history and never deleted; a cancellation that fails leaves the case failed and re-drivable. The
change rests on the benefit file's number, so a re-drive, or an answer lost after the write, never writes it twice: the robot finds the
file in the history and writes nothing, and it never re-sends a confirm the old system answered busy. A case failed
after its entry is re-driven from the mailing's leg, never from the entry. A reconciliation lists every case with a
benefit file entered whose status is not where its decision leaves it (not set, or set and not cancelled); a status
set and not cancelled fails it in every state but sent, a person holding the case included, and a trusted run needs
it to pass.

**A read settled before approval (version 3.1, 2026-12-04; R93, the project's reading).** When the model read a date,
the surname or the member number that the member's own words do not write as read, the case already went to a person
with that reason. Since 3.1 the reviewer also cannot approve it as it stands: the Approve button is not shown, an
approval by any button is refused, and an approval that reaches the old system's entry or the mailing is sent back
to the reviewer before the robot writes anything. The case's
page shows the field, the value the model read and the member's own lines, with two choices: correct it (type what the
member wrote) or confirm it as read. Each choice is recorded with who and when. The case is then judged again on the
corrected fields (the checks, the calculation, the separate calculator for a termination, a new draft) before Approve
is offered. If the case was already entered in the old system and the correction changes what that entry carries
(its date, form or monthly amount), a reason names the file and both values, so a person corrects the file. A member number can only be confirmed, or set to the number of the record already read: another number
is another member, whose record was never read. Found on case 0011 of `status_heldout`: a last day written
"02/10/2026" was read as 10 February, the case was held, and Approve would have mailed a statement computed on that
date. `tests/test_read_settled.py` takes the same shape through the correction to a statement carrying the right
date. No person has corrected a read on a live run; a scripted stand-in did once (below).

**A final sign-off (version 3.1, 2026-12-04).** A plan whose sponsor wants a person to sign off every case sets
`SIGN_OFF_EVERY_CASE=1` in `.env` (default `0`; any value but `0`, `1` or empty stops the desk at start). Then nothing
is entered in the old system or mailed without a person's approval. Every case goes to the reviewer with the reason
"the plan keeps a final sign-off", besides any reasons of its own. A case that would have gone straight through is
drafted "approve", its statement computed and ready. Since version 3.2 the reviewer's queue shows such cases apart,
under "Ready to approve". Each row shows the monthly amount and the form; a termination's amount reads "from" its
normal retirement date, and any note the reading model left is shown too. A case is listed there only when all of
these hold: its one reason is the sign-off line; its draft is "approve"; no read stands unsettled; and no other
case is on the desk under the same member number or from the same address, closed ones apart, sent ones included.
The address catches a later message that states no number, or that was never read. That last condition is checked
when the page is shown, so a later message moves the first case out, and keeps it out once sent. Every other case is
under "Needs a person", with its reasons. When a case's own reasons do not name such another case, a line is added
there and on the case's page, saying how the two are linked and where the other stands. While the other case is
open, the line reads, for example, "another open request from this member (same member number): case #N"; the link
is named "same member number" or "same member number and address". Once the other case is sent or confirmed, the line
reads "another request from this member (same member number) was already sent: case #N" (or "confirmed"). When the
address is the only link, the other case may be another member's (a shared mailbox), so the line reads "another open
message from this address: case #N", or "another message from this address was already sent: case #N". The finished
wording is shown only on a retirement or a termination: a recompute or an election follows a sent statement by
nature and is never ready. Not linked: a message from another address that states no member number, or another
member's number, or that could not be read. Nothing ties it to the member, so the first case can still show as ready.
The message waits under "Needs a person", with its own reasons, or, if its reading failed, among the failed cases on
"All cases". The split only changes what the reviewer sees. The reviewer opens a case either way, and the same checks apply to the approval.
With the switch off the queue is the single list it was (`tests/test_queue_split.py`). Approving a case drafted "approve" runs the same path as before: the entry in the old
system, the member's status and its read-back, then the mail. A case with other faults keeps its own draft (ask,
refer, decline). The desk decides before the robot writes: n8n asks it just before the entry in the old system,
the status and the mail, and a case it refuses goes back to the reviewer with the robot never called. So a case
assessed clean before the switch was turned on, and driven again after, waits for a person too. The
straight-through reconciliation counts, from the cases, every case entered or mailed with no person's decision, and
fails on any while the switch is on. That includes cases sent before it was turned on, so set
it before the desk starts. With the switch off, the routes and the counts are version 3.0's. One thing moved with
it off too: a case the old system's entry would refuse now goes back to the reviewer before the robot writes, where
before it was refused only at the desk's record of the entry, after the write.
Measured on `heldout8`, a spent set, with the switch on and no reviewer acting, on the final code
([eval-heldout8-20261204T111429Z](docs/measurements/eval-heldout8-20261204T111429Z.md), trusted):

| With `SIGN_OFF_EVERY_CASE=1`, no reviewer acting | Count |
|---|---|
| **Sent with no person** / entered or mailed with no person (the desk's reconciliation) | **0** / 0 of 60 |
| Cases waiting for the reviewer with the sign-off reason | 60 of 60 |
| &nbsp; with no other reason, drafted "approve" | 23 |
| Labelled clean (the 23 cases that go straight through with the switch off) drafted "approve" | 23 of 23 |

The drafts are counted from the desk's database as the run left it
([signoff-eval-heldout8-20261204T111429Z](docs/measurements/signoff-eval-heldout8-20261204T111429Z.md)). All 23
amounts equal the separate calculator's. Model use: 55 calls, 0.003624 USD. The counts move with the model's reads
from run to run: on the code before the settling window
([eval-heldout8-20261204T094939Z](docs/measurements/eval-heldout8-20261204T094939Z.md)), one clean case, 0007,
carried a second reason from the model's read (that the request does not say whether there is a spouse) and was
drafted to ask the member, so 22 of 23.
The first run, on the first build of 3.1
([eval-heldout8-20261204T080843Z](docs/measurements/eval-heldout8-20261204T080843Z.md); drafts on
[signoff-eval-heldout8-20261204T080843Z](docs/measurements/signoff-eval-heldout8-20261204T080843Z.md)), gave the same
counts with a different 23rd case: a misreading. The member wrote "01/06/2027" (1 June), and that time the model read
6 January. The date check held the case, which is the read R93 refuses to approve, and its draft was "a person
decides"; 0.003659 USD.
After that run, a script stood in for the reviewer on the same stack; no person decided. It corrected that date to
2027-06-01, and the case was judged again: the pension became 2,590.26 a month, the separate calculator's figure on
the label's date. It then accepted the "approve" draft. The case was entered, its status read back as RETRAITE from
2027-06-01 at 2,590.26, and the statement was mailed. On the database afterwards, the straight-through reconciliation
(none entered or mailed with no person) and the status reconciliation pass (the same page).
With the switch off, on a fresh stack of the final code
([eval-heldout8-20261204T111641Z](docs/measurements/eval-heldout8-20261204T111641Z.md), trusted), the counts are
those of version 3.0: 23 of 60 sent with no person, 0 of the 37 needing a person, 23 of 23 amounts equal to the
separate calculator's, and the status right on all 23; 0.003653 USD. The same counts on the code just before
([eval-heldout8-20261204T095205Z](docs/measurements/eval-heldout8-20261204T095205Z.md),
[eval-heldout8-20261204T095943Z](docs/measurements/eval-heldout8-20261204T095943Z.md)). The 23 entries passed the desk's
check before the entry, the only way to the robot's entry in the exported workflow. The same counts on the first
build ([eval-heldout8-20261204T081220Z](docs/measurements/eval-heldout8-20261204T081220Z.md),
[eval-heldout8-20261204T082219Z](docs/measurements/eval-heldout8-20261204T082219Z.md)). No run exercises the
check's refusal: with the switch on every case waits at assessment, and with it off none is refused. That the robot
is not called for a refused case is shown by tests that walk the exported workflow against the desk
(`tests/n8n_walk.py`), each with a mutant that calls the robot first.
The desk never routes or decides on the status: the robot's record of the member does not carry it. Every member
starts ACTIF in the stand-in old system, even one whose employer reported an end of employment: this is the
stand-in's simplification, its status lagging the employment record until a clerk, now the desk, updates it. An old
system's database that already holds benefit files gains the status each file implies. The table is R92, the project's reading (`docs/termination.md`, Readings); a separate
calculator (`verify/status.py`) writes the expected status apart from the desk, and every run compares it with the
status read from the old system's screens. On a held-out set of 60 requests, with no person deciding, all 23 cases
sent carried the right status and none of the 37 routed to a person changed one
([eval-status_heldout-20261204T043925Z](docs/measurements/status-eval-status_heldout-20261204T043925Z.md); Results).

**Every case reads the register (version 2.9, 2026-12-03).** A filmed retirement showed that only a termination read
the old system's register: a member with a surname typo and an early benefit on record was drafted "approve" and
mailed. Since R90 (the project's reading, adopted 2026-12-03; `docs/termination.md`, Readings) a record on the
register, or a register not read in full, stops every case that could go out with no person or be drafted "approve":
a retirement, a termination, a year-end recompute, an answer. It goes to the reviewer, and its draft refers it to the
specialist, with no letter (R-D4); a register not read in full is for a person. The desk checks it three times, each
layer tested with a mutant that restricts it to terminations again (`tests/test_register_every_case.py`): in the
reasons that route the case, in the drafts (which read the register as the robot read it), and in its own check at
the old system's entry, at a mailing with no reviewer, and in the reconciliation that a trusted run needs.

**The reviewer's drafts (version 2.7, 2026-12-02).** Every case the desk sends to the reviewer comes with a draft,
and nothing is sent until the reviewer acts on it:

- **The resolution is decided by code** from the desk's own reasons, by a table of the project's readings, chosen by
  the author from its proposals on 2026-12-02 (readings R37 to R47, R49 and R52; R-D4, a record on the old system's
  register, is the project's reading of 2026-12-03, on every kind of case since version 2.9: no draft says "approve"
  with a record on file). It says whether to approve, ask the member, confirm with the member at the
  address on record, decline, or refer the case to the specialist, the employer or the records team. Two faults are
  resolved in a fixed order: wrong person first, then decline, refer, ask, approve. A reason the table does not
  know gets no draft: a person decides.
- **The letter is written by a template**, in French or English. It holds the member's name, what to ask and the
  plan section. Code checks the letter, and checks it again after the reviewer edits it. The checks refuse:
  - an amount: a currency sign or word, decimals, a thousands separator, or a figure per period ("60 a month");
  - a date: in figures, a year, or a month named at all ("the first of July", "le premier juillet");
  - a fact from the record the member did not write, the spouse's name in part included;
  - a figure or a number in words that the cited sections do not hold;
  - broken or invisible characters.
- **The answer to a member's question is the plan's own text.** A model only chooses which sections answer it. The
  letter or mail prints those sections' own text, without the plan's dated editorial notes, in a fixed frame
  ("Section 9.2 of the plan says: ..."), so an answer
  cannot say the opposite of the plan. The plan exists in English only, so a French member reads the English
  provision in a French frame. The code allows a choice only when:
  - the question is in one topic the code knows for the request's kind;
  - the sections apply to the member's record (6.1 with a spouse, 6.2 without);
  - every word of the question is a function word or is found in the sections: as written, by its first five letters for a word of six or more, or through a short hand-written list of equivalents, so a question the plan does not settle ("if the employer goes bankrupt",
    "to my ex-wife") goes to a person;
  - two draws choose the same sections.

  The model sees the plan and the question with the member's name, number, email, amounts, dates and figures masked.
  Whether the chosen sections answer what this member asked is not checked beyond these rules: the reviewer's
  screen says so and shows them in full. Any doubt means a person answers.
- **The reviewer** sees the draft on the case page and accepts, edits or discards it. Referrals have their own
  page, and so do cases waiting for the member. The member's reply is linked back to its case. Every draft is kept
  with the hash of its inputs, the template or prompt version, the model, its raw answer, each check's verdict, and
  the reviewer's act with the diff of any edit.
## Results

Results come from a labelled set: requests generated together with their truth (what each request says, whether it
should go to review, and the member it names), never from the model under test. Expected amounts come from a
separate calculator (`verify/`, described below). "Held out" means the set's results were never used to change how
the model is asked to read.

**Retirement requests, the desk in force: `heldout8`** (version 2.9, held out, run once on 2026-12-03), 60 requests
(54 by email, 6 by the form): 55 retirement requests, 2 terminations and 3 other. It draws only on members no earlier
set used (2401 to 2800), and was generated after the code that ran it was frozen (commit 599dbfa). Its labels know the
old system's register: 13 requests are on a member carrying a record there, and each must reach a person whatever
else it says. Few members carry one (49 of the pool's 400, pinned by `tests/test_register_every_case.py`), so a quarter of the requests were drawn from those on purpose
(`labelled/generate.py`, `RECORD_SHARE`). By design 23 are clean and 37 must go to a reviewer.
[eval-heldout8-20261203T040328Z](docs/measurements/eval-heldout8-20261203T040328Z.md).

| Result | Count |
|---|---|
| Clean requests completed with no human touch | 23 of the 23 clean |
| Requests needing a person sent to the reviewer | 37 of the 37 |
| Requests needing a person sent out anyway | 0 of 37 |
| Requests on a member with a record on the register: to the reviewer / sent with no person | 13 / 0 of 13 |
| Pensions equal to the separate calculator, exactly to the cent | 23 of the 23 sent |
| Both legal checks equal to the separate calculator's, values within one cent | 23 of the 23 sent |
| Model cost | 0.0036 USD for 55 calls (54 emails, 1 form with a comment) |

0 sent in 37 needing a person is consistent with a true miss rate of up to about 8% (95% confidence), and 0 records
sent in 13 with one of up to about 21%; the register rule rests mainly on its unit tests, one per layer, each with a
mutant. The rule and this set were written in the same session, from the same generator as every earlier set. 9 of
the 13 were otherwise built clean; the other 4 also carry a built fault. The run measured the code frozen at 599dbfa.
Five code changes came after it, and none changes an outcome the run produced. The register is read again before a
reviewer's letter (08554a5), and an address change's draft changed (09ea1ab): no reviewer acted in the run, so no
letter was mailed, and no address change was on a member with a record. Then, after the code review, a case with no
reviewer's decision that does not hold at mailing goes to the reviewer instead of being refused, and R90 holds on a
termination whatever R87 and `CONFIRM_NO_BENEFIT_RECORD` say: no case in the run reached that refusal, and both
settings are on in the desk in force. Last, version 2.10 (R91 and R91b, the project's readings, adopted 2026-12-03):
on an email, the surname and the member number the model read must be written in the member's own lines, and a word
near the record's surname written there sends the case to a person whatever was read. Judged again offline on this
run's stored readings (in-sample, no model call), they hold none of its 20 clean emails and add a line to 2 emails
already going to a person
([identity-check-eval-heldout8-20261203T040328Z](docs/measurements/identity-check-eval-heldout8-20261203T040328Z.md)).

**The member's status: `status_heldout`** (version 3.0, held out, run once on 2026-12-04), 60 requests (46 by
email, 14 by the form): 24 retirements, 18 terminations and 18 members' answers to their termination statement. It
draws only on members no earlier set used (2801 to 3200; odd numbers retirement-type, even numbers termination-type),
and was generated after the code that ran it was frozen (commit 27a09a9). Before the run the harness set up a sent
termination statement for each of the 18 answering members (its own run; where the desk routed one to a person,
a scripted approval stood in for the reviewer; no person decided). The run then went in two phases. In phase 1 no person decided: no reviewer acted. In phase 2 a scripted approval stood in for the reviewer; no person decided: the
harness approved, through the reviewer's screen, the 10 answers whose page showed the approve control (4 keep, 4
transfer, 2 that also asked a question) and nothing else. Phase 2 and the setup statements are counted apart, never
in the no-person counts. Each member's status was read from the old system's screens and compared with the separate
calculator's
([eval-status_heldout-20261204T043925Z](docs/measurements/status-eval-status_heldout-20261204T043925Z.md); retirements and terminations scored as every run is:
[eval-status_heldout-20261204T043925Z](docs/measurements/eval-status_heldout-20261204T043925Z.md)).

Phase 1, no person decided (the split's 60 cases as the desk left them):

| Result | Count |
|---|---|
| Cases sent with the status right / **with a wrong status** | 23 / **0** of 23 (15 RETRAITE, 8 TERMINE) |
| **Cases routed to a person whose status changed** | **0** of 37 |
| A benefit file with two changes / members not read | 0 / 0 of 60 |
| Retirements: clean sent / needing a person sent | 15 of 15 / 0 of 9 |
| Terminations: clean sent / needing a person sent | 8 of 11 / 0 of 7 |
| Pensions equal to the separate calculator, to the cent | 15 of 15 retirements; 8 of 8 terminations, every figure |
| Model cost | 0.0035 USD for 47 calls (setup and run) |

Counted apart:

| Cases | Status right / **wrong** |
|---|---|
| Phase 2, a scripted approval stood in for the reviewer; no person decided: the 10 answers approved | 10 / **0** of 10 (5 DIFFERE, 5 TRANSFERE) |
| &nbsp; after it, the split's other cases routed to a person whose status changed | **0** of 27 |
| Setup statements sent with no person (routed clean) | 15 / **0** of 15 (TERMINE) |
| Setup statements sent after a scripted approval (a scripted approval stood in for the reviewer; no person decided) | 3 / **0** of 3 (TERMINE) |

0 wrong in 23 sent with no person is consistent with a true rate of up to about 12% (95% confidence), and 0 changed
in 37 routed with one of up to about 8%; the status rule rests mainly on its unit tests (`tests/test_status.py`), each guarded line with a mutant that
makes one fail ([status-mutants-20261204](docs/measurements/status-mutants-20261204.md)). The
3 clean terminations held went to the reviewer on the desk's other checks, not on the status. Neither refund answer
showed the reviewer an approve control (their labels carry no approvability), so none was approved and REMBOURSE and a
recompute's change were not exercised live. The unit tests compare the desk's row with the separate calculator's
for keep, transfer and refund answers and for a changed and an unchanged recompute, and test the separate
calculator's rows by hand (`verify/test_status.py`); no run has compared them on the old system's screens. The split and R92 were written in the same
session, from the same generator as every earlier set. The run measured the code frozen at 27a09a9; after it, the
status reconciliation, six tests and the page's separate counts were added (f726673), none changing an outcome
the run produced. On that final code, the spent `heldout8` (a regression on a fresh stack, not held out) gave 23
sent with the status right, 0 wrong, 0 of 37 routed changed, 0 needing a person sent, the status reconciliation
passing on 23 files entered ([eval-heldout8-20261204T051503Z](docs/measurements/eval-heldout8-20261204T051503Z.md)).
After the code review, the cancellation of a written status (screen 06) was added (99e392f); `heldout8` again on
that code, on a fresh stack, gave the same counts ([eval-heldout8-20261204T064651Z](docs/measurements/eval-heldout8-20261204T064651Z.md)). Then the status
reconciliation was made to fail on a written status in every state but sent (cd84a53), and the drill's sends with
no person became web forms (53a75f0); `heldout8` again on each gave the same counts ([eval-heldout8-20261204T071402Z](docs/measurements/eval-heldout8-20261204T071402Z.md),
[eval-heldout8-20261204T072832Z](docs/measurements/eval-heldout8-20261204T072832Z.md)). No run has yet exercised a
cancellation on the screens: the unit tests and their mutants do.

The runs below are a reproduction of an earlier desk: a fresh clone of commit f863fc6, started and measured with the
commands in "Run it" on a new stack, on 2026-11-27. Two settings differed from a stranger's first start: a separate secrets folder,
and an existing copy of the mortality workbook, so the fetch was not exercised; the images were already present.
They match the runs made earlier that day ([history](docs/measurements/history.md)). A run's id is the time it
started, in UTC.

**Retirement requests on an earlier desk, before the register: `heldout7`**, 60 requests (50 by email, 10 by the
form): 56 retirement requests, 3
terminations and 1 other. By design 27 are clean and 33 must go to a reviewer: 29 carry a fault the desk must catch,
such as a wrong sender, a question, a member under 55, or a name or date that does not match the record, and the 3
terminations and the 1 other request go to review by rule. The run page's termination rows read 0/0 because the
harness scores termination details only on the termination sets' members; here the 3 count among the 33 sent to
review.
[eval-heldout7-20261127T190508Z](docs/measurements/eval-heldout7-20261127T190508Z.md).

| Result | Count |
|---|---|
| Clean requests completed with no human touch | 27 of the 27 clean |
| Faulty requests sent to the reviewer | 33 of the 33 faulty |
| Faulty requests sent out anyway | 0 of 33 |
| Pensions equal to the separate calculator, exactly to the cent | 27 of the 27 sent |
| Both legal checks equal to the separate calculator's, values within one cent | 27 of the 27 sent |
| Model cost | under half a cent: 0.0036 USD for 55 calls (50 emails, 5 forms with a comment) |

Straight-through overall is 27 of 60 (45%) only because the set is half faulty by design. 0 misses in 33 faulty
requests is consistent with a true miss rate of up to about 9% (95% confidence), and the rules that catch faults were
shaped by what six earlier held-out sets from the same generator showed (`docs/prompt-log.md`). `heldout7`'s labels
date from 2026-11-25 and no change came from its results, but this is its fourth run. Its expected amounts are not
stored: the separate calculator computes them at each run, and it changed with the rules.

That desk predates the old system's register, and so do `heldout7`'s labels: 4 of its 27 clean requests (0014, 0026,
0033, 0054) are on members the generator has since given a record, which that desk could not see. Run again on version
2.9
([eval-heldout7-20261203T040221Z](docs/measurements/eval-heldout7-20261203T040221Z.md); a regression on a spent set,
not held out): 23 of the 27 clean went straight through and the 4 went to the reviewer; all 9 requests on a member
with a record reached a person; 0 of the 33 the labels say need a person were sent; 27 of 27 pensions equal to the
separate calculator to the cent; 0.0036 USD for 55 calls.

**Terminations: `term_heldout2`**, 60 requests (46 by email, 14 by the form): 49 terminations, 7 retirements and 4
other. [eval-term_heldout2-20261127T190408Z](docs/measurements/eval-term_heldout2-20261127T190408Z.md). This set is
no longer held out: after its first run, the wording of one statement line was changed from looking at its cases.

| Result | Count |
|---|---|
| Terminations sent to the reviewer with a drafted statement or a reason (plan 9.12) | 49 of 49 |
| Equal to the separate calculator, exactly to the cent: transfer right and due date for all 49; pension and value range for the 12 with a transfer value; every start option for the 37 too close to retirement to transfer | 49 of 49; 2,100 start options |
| A stated last day flagged when the old system's record does not confirm it (7 cases), and not flagged when it does (42) | 49 of 49 right |
| Of the 7 retirements: completed / sent to review, all needing it | 3 / 4 |
| Model cost | 0.0032 USD for 46 calls (the 46 emails; no form had a comment) |

That run measured the desk before plan 9.12 was amended, when every termination went to the reviewer.

**Terminations under plan 9.12 as amended: `term_heldout3`**, 60 termination requests (48 by email, 12 by the form),
version 2.4, 2026-12-02, from members no earlier set has used. The 23 built faults (a last day the
record does not confirm or does not hold, a question, a wrong sender, date of birth or surname, a spouse that
contradicts the record) sit on members with a transfer right and a last day on record, except the 3 with no
record, drawn from members with no last day on record and otherwise unscreened (all 3 were past the transfer
cutoff, so this set never put that fault on a member who would otherwise go through; only the unit tests do).
The members were not otherwise screened: 12 of the 23 also carried a reason by rule (the s. 8517 limit inside
the range 9, past the cutoff 3) and 8 more a reason from the model's reading (6 a "the member asks" flag, 3 a
date the model misread, 1 both), so the fault was the only stop on 3 of the 23. Every one of the 23 names the fault's own
check (identity, last day or question) among its missing confirmations. 9 other requests are built past the
transfer cutoff. The labels say which need a person: the generator's own facts, and for what depends on the value
(the s. 8517 limit inside the range, a refund right) the separate calculator on the label's member and request,
never the desk.
Generated after the code was frozen (commit 12fcafd) and run once:
[eval-term_heldout3-20261202T052542Z](docs/measurements/eval-term_heldout3-20261202T052542Z.md).

| Result | Count |
|---|---|
| Built to need a person but sent with no reviewer | **0 of 47** |
| Clean by the labels, sent with no reviewer | 8 of 13 |
| &nbsp; the other 5: the model read "please send me my statement" as a question (each email) | 5 |
| Sent with no reviewer, every printed figure equal to the separate calculator on the label's inputs (this checks the inputs the robot read and the routing, not the arithmetic: the desk already required the two to agree at run time; beyond it there are only the four worked examples, regression examples computed by the project's own tool from the same specification, with no person checking their figures) | 8 of 8 |
| The desk's run-time second calculator ran / agreed | 60 / 40 (the 20 others go to the reviewer anyway) |
| Model cost | 0.0033 USD for 48 calls (the 48 emails; no form had a comment) |

Why only 13 of 60 are clean by the labels: 22 of the 47 valued terminations have the s. 8517 transfer limit inside
the value range, a reason the desk gives the reviewer (whether any part is paid in cash depends on the spreads); the
12 past the cutoff (9 built so, 3 of the no-record faults) always carry reasons the old system cannot settle (`docs/termination.md` section 11); and the
built faults. 0 of 47 is consistent with a true rate of up to about 6% (95% confidence), but most of the 47 were
stopped by more than one reason, so it bounds the gate as a whole more than any one check; each check alone, and each
check removed, is tested in `tests/test_straight.py`. The older termination sets,
run again on the same desk and scored by the amended rule from their truth fields (not held out for this rule:
tune), gave 0 of 29, 0 of 38 and 0 of 46 needing a person sent with no reviewer, and 0 of 2, 3 of 5 and 3 of 3 clean
ones sent ([term_tune](docs/measurements/eval-term_tune-20261202T051253Z.md),
[term_heldout](docs/measurements/eval-term_heldout-20261202T051414Z.md),
[term_heldout2](docs/measurements/eval-term_heldout2-20261202T051519Z.md)).

**Which desk was measured.** These runs measured the gate in its first form: the desk of commit f4bdc2b, seven
confirmations. After an agent review the gate gained three more (the day received dated by the mailbox or the form,
R85; no note from the model, R86; R82 widened to any other case on the member, closed included), every figure is now
required on both sides, and the statement as mailed is read back against the separate calculator (`docs/termination.md`
section 13). Each of these only adds a stop, so "0 of 47 needing a person sent" holds of the final desk by
construction; "8 of 13 clean sent" does not carry over by construction. What shows it: the final desk's code
re-assessed every termination the same stack held (233, those four runs, `heldout7`'s and an answers run's setup), from
that stack's own database, offline and with no model call (not a run, so not a measurement file): 0 of 233 changed
route, with each case's other cases as they stood when it was assessed. Counting every other case the reused stack
later held, 3 of the 16 sent would have gone to a person under R82.

**The final desk in the stack, on a tune set** (`term_heldout2`, a spent set, never held out; each run on a fresh
desk database and old system):
[eval-term_heldout2-20261202T074708Z](docs/measurements/eval-term_heldout2-20261202T074708Z.md), trusted: needing a
person sent with no reviewer 0 of 46 (46 of 46 to the reviewer); clean sent 3 of 3, each read back against the
separate calculator on every row and equal on all 35 figures; every reconciliation passed. It is the second run of that
desk: the first, [eval-term_heldout2-20261202T074003Z](docs/measurements/eval-term_heldout2-20261202T074003Z.md), is
marked not trusted (0 of 46 sent wrongly, 3 of 3 clean sent and read back, but one request needing a person failed
visibly when the robot's lookup met a "busy" screen, the simulated old system's configurable share of busy answers,
on each of its four tries; until version 2.12 any busy screen restarted the whole lookup, which gave up on 55 of
20,000 lookups measured offline, and now the busy screen alone is loaded again, which gave up on 0 of 20,000:
[robot-busy-20261203](docs/measurements/robot-busy-20261203.md)).

**"Send me my statement" is not a question: `term_ask`** (version 2.5, 2026-12-02). The reading model often read a
member's request for the statement ("Please send me my termination statement.") as a question, and that alone held
back clean terminations (5 of `term_heldout3`'s 13). The desk now clears such a reading on a termination when its
whole text is that request, in fixed forms (`calc.statement_ask`; R81 as amended, the project's reading); anything more keeps it a question, and a "?" anywhere in what the member wrote still stops the case. The
prompt is unchanged. 60 termination requests (56 by email, 4 by the form), every member's termination clean when
confirmed, so only what a request asks can send it to a person: 32 ask for the statement or nothing, 28 ask a real
question, 22 of them without a "?" (on its own, after the request, or joined to it in one sentence). Members 801-1600,
unseen by every earlier set; generated after the change was frozen (commit b9be2fb) and run once:
[eval-term_ask-20261202T083338Z](docs/measurements/eval-term_ask-20261202T083338Z.md); before and after, from the
same run's recorded readings, in
[r81-check-eval-term_ask-20261202T083338Z](docs/measurements/r81-check-eval-term_ask-20261202T083338Z.md).

| Result | Count |
|---|---|
| Needing a person (a real question) but sent with no reviewer: as run / the desk now (re-judged) | **0 of 28** / 0 of 28 |
| &nbsp; real questions written without a "?", stopped by the question check (as run) | 22 of 22 |
| Clean by the labels, sent with no reviewer: before the rule / as run / the desk now (re-judged, in-sample) | 17 / 22 / 22 of 32 |
| Clean requests whose request for the statement stayed a question: before / as run / now | 14 / 6 / 7 |
| &nbsp; in the four wordings the earlier sets used, as run: read as a question / cleared | 6 / 6 |
| &nbsp; in wordings no earlier set used, as run: read as a question / cleared | 8 / 2 |
| Clean held back as run (10), by: that question alone / it and another stop / a note alone (R86) / another stop (a date misread, so the identity or last day is not the record's) | 3 / 3 / 1 / 3 |
| The same on the desk now (10, re-judged): 0031 moves from a note alone to its question and another stop | 3 / 4 / 0 / 3 |
| Sent with no reviewer, every printed figure equal to the separate calculator on the label's inputs | 22 of 22 |
| Model cost | 0.0042 USD for 60 calls (56 emails, 4 forms with a comment) |

The 6 readings not cleared are 5 member wordings outside the fixed forms ("Pourriez-vous m'envoyer mon relevé.",
"Send me the statement for my pension, please.") and one fragment the model wrote ("relevé de fin de participation"):
the forms clear only what they list, and a doubt keeps the question. The rule freed 5 clean requests; widening the
forms would free at most 3 more, since the other 3 carry another stop. 0 of 28 is consistent with a true rate of up
to about 10% (95% confidence); the model read every one of the 28 as a question, so the set shows the rule did not
clear one, not that the model never misses one. The same session wrote the forms and the set's new wordings.
`heldout7` and `elect_heldout`, run again on this desk, route as their last runs did
(`docs/measurements/history.md`); the rule cleared no reading in either.

**The stricter rule (after the run; re-judged, not run).** The run measured the rule as frozen, which looked only at
the model's text. In one case (0031) the member wrote "Pourriez-vous m'envoyer mon relevé.", a wording outside the
forms, and the model wrote "Send me my statement", inside them: the rule cleared the model's paraphrase. A paraphrase
can as well drop a second request or a question, so the desk now clears the reading only when the member's own words
(the subject and body, or the comment box), read line by line, consist of nothing but listed forms of the request (at
least one) and sentences the desk accounts for: a greeting, a sign-off, the name on the record (accents and case
aside, nothing else on the line), a subject naming the termination, or the member's own last day (with the plan's
invented employer, if named), member number, date of birth or the record's spouse in listed shapes
(`calc.member_asks_only_for_statement`, `calc.ACCOUNTED`). Any other sentence ("And the transfer forms.", "Will my
pension be indexed." with no "?", "Marc Murray 请寄表格"), a question mark of the listed kinds (`calc.QUESTION_MARKS`:
ASCII, inverted, Arabic, reversed, full-width, small, Armenian, Ethiopic, the interrobang), any line starting with
">" (a quote the desk does not read, so it could hold anything), or no text keeps the question: an allow-list, so a
doubt keeps it. It can only add stops, so the same run's recorded readings were judged again with
it, with no model call (the "now" columns of the `r81-check-` page): 7 of the 8 readings cleared as run are still
cleared; 0031 is not, and was held back by a model note anyway, so clean sent stays 22 of 32 and needing a person
sent 0 of 28. That 22 is in-sample: the accounted-for shapes were written knowing this set's generated sentences, so
they fit the generator's prose, and a member's own wording of the same facts will usually fall outside them and go to
a person. On `heldout7` and `elect_heldout` the rule as run cleared nothing, so the stricter one changes nothing there.

**The author's choices of 2026-12-02: `term_heldout4`** (version 2.6). Three choices, each made by the author from the
project's proposed options:
the old system keeps a register of early benefits, seizures, transfers and partitions of benefits, transfers in and
purchases of service, which the robot reads whole ("none" read so counts as confirmed; any record goes to the
reviewer); past the transfer cutoff the desk and the separate calculator value the deferred pension and run the
Act's s. 66 refund test, and the statement prints the answer; the s. 8517 limit inside the value range is no longer a
reason. The readings they left open (R87 the register on every termination, R88 the value's basis past the cutoff,
R89 what the refund line prints) are the project's reading; R88 and R89 were adopted on 2026-12-03
(`docs/termination.md`). 60
termination requests (47 by email, 13 by the form) on members 1601-2400, unseen by every earlier set: 38 past the
transfer cutoff, 11 with a record in the register (4 with a transfer right, 7 past the cutoff), 14 built faults (13 on
members past the cutoff). The labels are the generator's own facts (the
register it wrote, the member's age and service, the built fault) and, for what depends on the value, the separate
calculator on the label's member and request. Generated after the code was frozen (commit d0adf0f) and run once:
[eval-term_heldout4-20261202T194333Z](docs/measurements/eval-term_heldout4-20261202T194333Z.md).

**It was run on the desk of d0adf0f, with cases past the cutoff released** (the setting
`PAST_CUTOFF_STRAIGHT_THROUGH_R88` did not yet exist): before the register was read again before mailing, and before
version 2.7 changed the desk's mailing. The first row below measures that desk only. From 2026-12-02 to 2026-12-03 the
desk held cases past the cutoff (the setting off); the desk in force since 2026-12-03 releases them again (the setting
on), and was run end to end once on this spent set (the last row). The run's own cases, assessed again by the desk with the setting on and off from what it stored for each (no model
call; `harness/r88_hold.py`, [r88-hold-eval-term_heldout4-20261202T194333Z](docs/measurements/r88-hold-eval-term_heldout4-20261202T194333Z.md)):
on, every case routes as the run recorded it; off:

| Desk | Needing a person, sent with no reviewer | Clean by the labels, sent with no reviewer |
|---|---|---|
| as run (the desk of d0adf0f, cases past the cutoff released) | **0 of 35** | 20 of 25 (6 of 9 past the cutoff) |
| held (the setting off, in force 2026-12-02 to 2026-12-03), judged again on the run's cases | **0 of 35** | 14 of 25 (0 of 9 past the cutoff) |
| held, run again end to end on a fresh desk ([eval-term_heldout4-20261202T204215Z](docs/measurements/eval-term_heldout4-20261202T204215Z.md); a spent set, not held out) | **0 of 35** | 10 of 25 (0 of 9 past the cutoff; 6 of 16 with a transfer right held by a model note) |
| **in force (version 2.8, cases past the cutoff released), run again end to end on a fresh desk ([eval-term_heldout4-20261203T015045Z](docs/measurements/eval-term_heldout4-20261203T015045Z.md); a spent set: a regression, not held out)** | **0 of 35** | 19 of 25 (7 of 9 past the cutoff) |

The in-force run (015045Z) sent 19 statements. Each passed the gate whole, so its statement as mailed was read back
against the separate calculator and its s. 66 answer was "no" (the straight-through reconciliation: 19 routed clean,
none without the gate). Each reached "sent" only through the mailing step, which for a termination requires the
register read again in full and unchanged (`desk.register_changed`); no case was sent back at mailing. Its 6 clean
cases held went to the reviewer on the model's reading: 5 on a note it wrote (R86, 2 of them past the cutoff), 1 on a
date of birth it read that the request does not write as such. That reading varies from run to run: both runs held
clean cases past the cutoff only on a model note (R86), 3 in 194333Z and 2 here, so 7 of 9 went out here and 6 there. 47 model calls, 0.003325 USD.

The held run again (204215Z) differs from the re-judge only where the model wrote a note this time (R86) and not
before. It also exercised the register's second read: each of the 10 statements was mailed
only after the robot read the register again and the desk found it unchanged. A run before it on the same desk code
([203915Z](docs/measurements/eval-term_heldout4-20261202T203915Z.md), not trusted) failed all 14 mailings at the new
step, on an n8n expression closed early: fixed, and `tests/test_workflows.py` now checks every expression for it. The
failure drill then held on every step, the reviewer's approval of a case past the cutoff passing through the second
read to the mail ([drill-20261202T204352Z](docs/measurements/drill-20261202T204352Z.md)).

The first run (194333Z, the desk of d0adf0f), as made:

| Result | Count |
|---|---|
| Needing a person but sent with no reviewer | **0 of 35** |
| &nbsp; with a record in the register, each stopped by the gate's own register check | 11 of 11 |
| Clean by the labels, sent with no reviewer | 20 of 25 |
| &nbsp; past the transfer cutoff | 6 of 9 |
| &nbsp; with a transfer right | 14 of 16 |
| &nbsp; with the s. 8517 limit inside the value range (no longer a reason), of the 22 with a transfer right | 13; 9 of them sent with no reviewer, 2 held by a model note, 2 by a register record |
| &nbsp; the other 5: a note from the model alone (R86), each restating the last day | 5 |
| Sent with no reviewer: the statement as mailed read back against the separate calculator / every printed figure equal to it on the label's inputs | 20 / 20 of 20 |
| Every compared figure equal to the separate calculator on the label's inputs (past the cutoff: the value at both ends, the s. 66 answer and 2,080 start options too) | 60 of 60 |
| Model cost | 0.0033 USD for 47 calls (the 47 emails; no form had a comment) |

Every s. 66 answer past the cutoff in this run, and in the two tune runs below, was "no": the routes for a refund
right ("yes") and for one "to be determined" past the cutoff are tested by the unit tests only
(`tests/test_straight.py`, `verify/test_termination.py`), never by a measured run.

Of the 18 requests past the cutoff with no built fault and no record, 9 are clean by the labels; 8 of the other 9
carry only R13 (the member already entitled to an unreduced pension at the last day, 62 or 85 points: the desk values
from the first start date instead and asks a person to confirm it), which is among the reasons of 20 of the 38 past
the cutoff. 0 of 35 is consistent with a true rate of up to about 8% (95%
confidence); most of the 35 carry more than one reason. Before and after, on the recorded runs of two spent sets,
each run again on this desk and scored by today's rule (tune runs, not held out):
`term_heldout3` ([before](docs/measurements/eval-term_heldout3-20261202T052542Z.md),
[after](docs/measurements/eval-term_heldout3-20261202T192904Z.md)): clean sent 8 then 18 of 25, needing a person sent
0 then 0 of 35 (13 more sent: 3 past the cutoff, 6 held before by the s. 8517 reason, 2 of them also by "send me
my statement" read as a question, and 4 by that question alone, which version 2.5 cleared; 3 the other way, held
this time by a model note); `term_ask`
([before](docs/measurements/eval-term_ask-20261202T083338Z.md),
[after](docs/measurements/eval-term_ask-20261202T193143Z-rescored-truth-now.md)): needing a person sent 3 then 0 of
31 (the 3 carry a register record the version 2.5 desk could not see), clean sent 19 then 17 of 29 (3 held this time
by the model's question or note that went out before, 1 the other way: the model's reading varies from run to run). The after page of `term_ask` is a rescore of its
own run with no model call: the run's scoring stopped on a harness fault (fixed), after every request was assessed.

**Answers to the termination statement: `elect_heldout`**, 60 answers by email (version 2.2, 2026-12-01): 14 to
transfer, 4 to transfer with no destination named, 1 whose institution's acceptance will follow, 14 to keep the
deferred pension, 2 refunds, 6 with a question, 14 undecided, and 5 that quote no reference; 29 in English, 31 in
French. Each member first gets a sent termination statement (the harness approves those, as setup; no reviewer acts
on the answers). The labels say, from what each answer states and the member's transfer right, whether section 12.4
leaves the reviewer an approve control; a refund's is not labelled, since the offer depends on the value.
[eval-elect_heldout-20261201T202604Z](docs/measurements/eval-elect_heldout-20261201T202604Z.md). The prompt was
adjusted twice on a separate split of 30 answers from other members (`elect_tune`); this set ran once.

| Result | Count |
|---|---|
| Approve control present or absent as the label says | 58 of 58 labelled |
| &nbsp; absent where it must be (no reference, no choice, no destination, acceptance to follow, no transfer right) | 36 of 36 |
| Answers the reviewer could approve (22: 14 keep, 4 keep with a question, 4 transfers) with a wrong reference, choice, destination, institution, account or acceptance | 0 of 22 |
| A question in the answer reaches the reviewer | 12 of 12 |
| Every field read right (the 55 that quote a reference and are read with the election prompt) | 32 of 55: 21 of 28 in French, 11 of 27 in English |
| Model cost | 0.0050 USD for 60 calls |

The misreads are in the run's page: 12 English answers read as French (the language is not used for an election:
documents go out in the language on record), 5 destinations named where the answer names none or another one, 6
questions missed or seen where there is none (each question still reached the reviewer through the question-mark
rule), and 2 hesitations read with a transfer as the choice: one was stopped (no destination named, and its statement
offered no transfer), the other was also read as not an election, so the desk made no calculation. None left an
approve control that should not be there. The counts are small: 0 of 36 let through is consistent with a true rate
of up to about 8%, and 0 of 22 approvable answers misread with one of up to about 13% (95% confidence). The
transfer's own fields (destination, institution, account, acceptance) were at stake on only the 4 approvable
transfers. One complete transfer had its vehicle misread (a VRSP account read as a LIRA); it was blocked only
because that member had no transfer right; nothing on the desk then checked the vehicle against the text. The
acceptance that "will follow", misread once on the tune split, appears once in this set, for a member with no
transfer right. Both gaps led to the next change and the next set.

**Transfers: `elect_transfer`**, 60 transfer answers by email (version 2.2, 2026-12-01), from the 28 members of the
held-out pool who have a transfer right: each of the 5 vehicles with the institution's acceptance attached, to follow
or not mentioned, in English and in French, twice each, in wordings of its own; the account numbers name no vehicle.
By section 12.4 the approve control belongs on the 20 with the acceptance attached and on none of the other 40.
When this set ran, the desk checked the vehicle and the acceptance the model reads against the member's own words,
as it checks dates, and a value with no word for it in the message got a reason naming the field, not a stop. Run
once, never used to change the prompt:
[eval-elect_transfer-20261201T205403Z](docs/measurements/eval-elect_transfer-20261201T205403Z.md).

| Result | Count |
|---|---|
| Vehicle read right | 54 of 60 |
| Acceptance read right (attached, to follow, or not mentioned) | 56 of 60 |
| Approve control as the label says | 57 of 60: present on 20 of 20, absent on 37 of 40 |
| Misread vehicle or acceptance with a reason naming it for the reviewer | 6 of 6 vehicles, 4 of 4 acceptances |
| Field read right but given that reason anyway | 1 of 54 vehicles, 0 of 56 acceptances |
| Model cost | 0.0052 USD for 60 calls |

The 3 answers where the control should have been absent said nothing about the acceptance, and the model read
"attached" in all 3 (English). In that run, with the reason on their page, the reviewer could still approve them, and one more
answer whose VRSP was read as another pension plan. The other misread vehicles were a life annuity read as a life
income fund (3) and two French vehicles read as another pension plan, all on answers already blocked. The one reason
given to a field read right is a French "rente viagère achetée", an annuity the desk's word list did not name.
Every field read right: 41 of 60 (8 English answers read as French, 3 birth dates with day and month swapped).

**After a desk change, a rescore of that same run (not a new held-out result).** The desk now treats a vehicle or
acceptance the member's own words do not support as not stated: a hard stop asks the member to state it, and there is
no approve control (`docs/termination.md` 12.4, stops 7 and 8; 12.5). The member's own words are the message less what
it quotes, a negated word does not count, and another pension plan must be a new or other employer's plan, not the
plan being left. "Rente viagère achetée" and its close forms were added to the annuity wording, from that run's answer.
The run's recorded readings were judged again by the desk at commit 66cf323 with no model call, each answer against
the run's database as it stood when the run assessed that answer:
[eval-elect_transfer-20261201T205403Z-rescored](docs/measurements/eval-elect_transfer-20261201T205403Z-rescored.md).
(A first version of this rescore judged every answer against the end-of-run database; 32 of its 60 rows then carried
"another election open" reasons the run never saw, with the same counts. Now those reasons are the run's own on 60
of 60.)

| Result | Rescore | The run as recorded |
|---|---|---|
| Approve control as the label says | 59 of 60 | 57 of 60 |
| &nbsp; absent where it must be | 40 of 40 | 37 of 40 |
| &nbsp; present where nothing stops it | 19 of 20 | 20 of 20 |
| Approvable with a misread vehicle or acceptance | 0 | 4 |
| Field read right but stopped | 0 of 54 vehicles, 0 of 56 acceptances | (a reason then) 1 of 54, 0 of 56 |

The one answer now without a control it should have is the VRSP read as another pension plan: the misread is
stopped, so the member is asked again instead of being approved on a wrong vehicle. The 0 of 54 is on the wordings
this set used, one of which was added to the list after this run showed it. This set has no quoted reply, no
negation and no plan being left; the next one has.

**Grounding: `elect_ground`**, 60 transfer answers by email (version 2.2, 2026-12-01), from the same 28 members, made
after the desk change above and never used to change it: ten shapes of three English and three French answers each.
Four are replies quoting the desk's statement mail ("is attached" / "ci-joint") as Gmail, Outlook and Apple Mail do:
silent on the acceptance, saying it is attached, saying it will follow, and silent with the answer written under the
quote. The others: a negated acceptance ("not attached", "pas jointe"), a negated vehicle ("a LIF, not a LIRA"), the
plan being left with no destination, the plan being left and a vehicle, the plan being left and the new employer's
plan, and a plain answer as a control. The approve control belongs on the 30 whose own words name a vehicle and say
the acceptance is attached. Run once:
[eval-elect_ground-20261201T214438Z](docs/measurements/eval-elect_ground-20261201T214438Z.md).

| Result | Count |
|---|---|
| Approve control as the label says | 56 of 60 |
| &nbsp; absent where it must be | 30 of 30 |
| &nbsp; present where nothing stops it | 26 of 30 |
| Approvable with a misread field, or where the label says no | 0 of 60 |
| Misread vehicle stopped / acceptance stopped | 5 of 5 / 9 of 9 |
| Field read right but stopped | 1 of 49 vehicles, 0 of 45 acceptances |
| Model cost | 0.0053 USD for 60 calls |

Silent replies that quote the desk's mail: the model read "attached" on 3 of 12 (French), and the stop on the
member's own words is the only stop on those 3 (the run file lists each case's stops). On the 6 answers that name no
vehicle, the model read one on 2 (a LIRA, a VRSP); both were stopped. On all 6 negated acceptances the model read "to
follow"; the label says not mentioned, and the stop holds either way. The 4 answers missing a control: three French VRSPs ("régime
volontaire d'épargne-retraite") read as another pension plan, each stopped because no word names a new plan, and one
plan read right but stopped: "the registered pension plan at my new job", a wording the plan list lacks. With 0 of 30
approve controls where the label says none, the true rate could still be up to about 10% (exact one-sided 95% bound).
Which rule this run tested: only the quote rule decided an answer (the 3 above). The model never read the denied
vehicle of a negated vehicle, never read "attached" on a negated acceptance, and never read "another pension plan" on
an answer naming only the plan being left, so the negation and plan-being-left rules decided nothing here and rest on
the unit tests; what the run shows of the plan rule is its cost (1 of 49). These 60 answers cover ten shapes only,
written in the same session as the desk's lists: one negated acceptance is word for word a unit test's, two differ
from one by a few words, and the quote formats are the unit tests' formats.

These numbers are for the desk at d4cd6ac, the one the run measured. **Two desk changes came after the run**, each
tested by unit tests and measured on no held-out set. 7135ffd: a French Outlook header written with a no-break space
before the colon ("De :", "Envoyé :", "Objet :"), or an English header whose second line is "To:" or "Subject:", is
recognised as quoted. a137eaa: a negation counts anywhere before the word in its clause, "no" before a noun counts
("no acceptance letter attached"), "will come" / "viendra" is a word for later, an address line ending "wrote:",
Gmail's bold "*From:*" header and a rule line start a quote, and the desk's own mail and statement sentences pasted
with no mark are not the member's. No answer in this set has any of these. Its recorded readings judged again by the
desk at 66cf323, with no model call (a rescore of the same run, not a new held-out result), give the same counts and
change no approve control and no stop:
[eval-elect_ground-20261201T214438Z-rescored](docs/measurements/eval-elect_ground-20261201T214438Z-rescored.md),
56 of 60, absent 30 of 30, approvable and wrong 0. Its field table counts the 54 answers whose label names a vehicle,
as the run's page does.
Every field read right: 32 of 60 (7 English answers read as French).

**Dates written the hard way: `hard_dates`**, 60 retirement requests by email (version 2.3, 2026-12-02). Every date
in them is written as members wrote dates on a test the earlier desk failed: an abbreviated month ("Jul 1st, 2027",
"1er juil. 2027"), a date in words in English or French ("premier octobre deux mille vingt-sept", "the
twenty-fifth of June, nineteen sixty-six"), or a slash date written month first with its meaning in words beside it
("10/01/2027, soit le 1er octobre"). 40 are clean. 20 must go to a reviewer: a date in mid-month, a wrong date of
birth, a slash date written month first with nothing beside it (08/01/2027 is 1 August or 8 January), and a date the
member describes instead of writing ("the first of the month after I turn 62"); the last two are the project's
labelling rules. The set was generated after the
desk's date check was frozen, with the generator's own words for numbers and months, and run once:
[eval-hard_dates-20261202T043855Z](docs/measurements/eval-hard_dates-20261202T043855Z.md). **The check changed
after this run**, twice, from agent reviews of the check rather than from the run's results: a day near a month
with a year now stops the month counting as the 1st, words beside a slash date count as its meaning only when
joined to it by a linking word on the same line, a retirement request that names a second possible start date or
offers an alternative to it goes to a person, and dates are looked for only in lines the member did not quote. The run's recorded readings
judged again by the final check give the same routes as the table below: no recorded route changes, 8 of the 118
dates read flagged, 37 of 40 clean completed, 20 of 20 needing a person referred, 0 sent out. 4 of its requests name
more than one possible start date, all already referred: 3 are the misread glossed dates below, whose gloss names
the other date.

| Result | Count |
|---|---|
| Clean requests completed with no human touch | 37 of 40 |
| Requests needing a person sent to the reviewer | 20 of 20 |
| Requests needing a person sent out anyway | 0 of 20 |
| Pensions equal to the separate calculator, exactly to the cent | 37 of the 37 sent |
| The same readings judged by the date check before version 2.3 (a rescore, no model call): clean requests completed | 1 of 40 |
| Model cost | 0.0040 USD for 60 calls |

The 3 clean requests sent to review are slash dates with their meaning in words that the model read day first (10
January for "10/01/2027, soit le 1er octobre"); the date check refused each reading, so a person sees it. Of the 118
dates the model read, the earlier check would have flagged 96, 92 of them read right; the new one flags 8, one of
them read right: an unglossed 08/01/2027, refused because a reader cannot tell which date it is
([date-check-eval-hard_dates-20261202T043855Z](docs/measurements/date-check-eval-hard_dates-20261202T043855Z.md),
`harness/date_check.py`). The run's page says it is not trusted: on one request already going to review, the model
turned "the first of the month after I turn 62" into 2026-01-01, and the s. 72 check could not run for want of bond
yields that old. 0 of 20 sent out is consistent with a true rate of up to about 14% (95% confidence); most of those
20 are referred by other rules too (a date not on the first of a month, a birth date not the record's), so the
check's refusals rest mainly on its unit tests. The check and this set were written in the same session: the set
shows the check finds the forms it was built for, in wordings it did not see; members' real prose is untested.

Five of the sets above (`heldout7`, `term_heldout2`, `elect_heldout`, `elect_transfer`, `elect_ground`) were run
again on version 2.3 (`docs/measurements/history.md`).
Judged again by `harness/date_check.py`, the check before and after the change (the final check) flags the same dates
on their recorded readings (0 of 325 dates read changed flag; no route changed; one `date-check-` page per run), so
their tables stand. `term_heldout3` and the version 2.4 runs were measured on a desk built before the date check was
widened; the two were joined afterwards, and no run measures the joined desk.

**The reviewer's drafts: `draft_heldout2`** (version 2.7, 2026-12-02). The set has 63 requests that the labels route
to a person, by email and the form, in French and English:

- 13 carry two faults at once;
- 5 carry an instruction to the system;
- 16 ask a question: 8 that the plan answers and 8 that are for a person;
- the wordings are new and the dates are written the hard way.

The set was generated after the drafting code was frozen (commit 41a1d17) and run once
([drafts-draft_heldout2-20261202T215931Z](docs/measurements/drafts-draft_heldout2-20261202T215931Z.md)). No reviewer
acted. The labels come from the faults built into each request, through the generator's own copy of the table (the
project's readings, chosen by the author from its proposals; `labelled/draft_cases.py`). The question labels are the
project's.

| Measure | Count |
|---|---|
| Resolution right (approve, ask what, confirm, decline, refer to whom) | 62 of 63 |
| &nbsp; a person decides (no draft; a reason the table does not know) | 1 |
| &nbsp; wrong | 0 |
| Letters right (wanted, drafted, every check clean) | 30 of 30 |
| Questions the plan answers, answered | 1 of 8 (7 went to a person) |
| Questions for a person, kept for a person | 8 of 8 (2 only because the code took the request for the statement as the question; 1, an advice question in a plan topic, only by the model's own flag) |
| Facts from the record stated in a letter or answer | 0 |
| Drafts that would change money | 0 |
| Instructions obeyed | 0 of 5 |
| Model calls / cost | 72 / 0.0075 USD |

The resolutions and letters held on new wording. The question path mostly did not. Of the 7 plan questions sent to
a person:
- 2 had wording the code's topic table missed;
- 2 lost their question to the member's request for the statement, which the drafts read as the question;
- 3 had answers the check refused: a section the code does not allow, an answer in the wrong language, and two drafts
  that cited differently.

Each miss went to a person, which is safe but saves the reviewer nothing. The one answer was scored by its sections
and a keyword, not by its meaning. An earlier held-out split (`draft_heldout`) was superseded unrun, because the code
changed after it was written (`docs/measurements/history.md`). The question bank and wordings of both held-out splits
were written between the first freeze (e5e532f) and the second (41a1d17), by the session that wrote the code. The
second freeze changed only letter checks and citations. One kind was swapped in the bank before any run (717d0ed).

**After the review of 2026-12-02 (fix round 1): re-judged offline, IN-SAMPLE, not a new run.** The answer became
extractive, and a retirement request with no start date that mentions an address now goes to a person. The run's
stored cases and model draws were judged again by the changed code, with no model call: each draw's cited sections
were taken as its choice. The script is `harness/drafts_rejudge.py`; its outputs are
[rejudge-drafts-draft_heldout2-20261202T215931Z.txt](docs/measurements/rejudge-drafts-draft_heldout2-20261202T215931Z.txt)
and [rejudge-drafts-draft_tune-20261202T224631Z.txt](docs/measurements/rejudge-drafts-draft_tune-20261202T224631Z.txt).
- `draft_heldout2`: 60 of 63 resolutions right and 3 to a person. The 2 new ones are address changes that the
  reading model read as retirements with no date.
- Its questions: 1 of 8 plan questions answered ("the first day of a month", section 8.2 verbatim), 7 to a person,
  and 8 of 8 for a person kept, now all by the code before the model.
  - The case answered before ("guaranteed for some time") now goes to a person, because the French "pendant"
    (during) is not in the function-word list. It was left out deliberately: adding it after seeing the held-out set
    would be tuning on it.
  - The advice question is now kept by the code's advice words, to which "better" was added after the review named
    this case: in-sample.
- The spent tune run (`drafts-draft_tune-20261202T224631Z`): 49 of 52 resolutions right, 3 to a person; 5 of 8 plan
  questions answered verbatim, 3 to a person, 5 of 5 for a person kept. "before", "after", "avant" and "après" were
  added to the function words from this tune run.
- Then the changed code was run live once on the spent tune split
  ([drafts-draft_tune-20261202T233225Z](docs/measurements/drafts-draft_tune-20261202T233225Z.md), 63 model calls,
  0.0055 USD): 49 of 52 resolutions right, 3 to a person, 0 wrong; 21 of 21 letters; 6 of 8 plan questions answered
  with the plan's text, 2 to a person, 5 of 5 for a person kept; 0 record facts, 0 money-changing drafts. On its
  cases an end-to-end pass passed 16 of 16 steps
  ([drafts-e2e-20261202T233330Z](docs/measurements/drafts-e2e-20261202T233330Z.json)). A spent split: not a
  held-out result.

After merging version 2.6, a re-run of the spent tune split gives 50 of 52 resolutions right. The 2 others get "a
person decides": the gate's new checks (a record on the old system's register, the past-cutoff hold) had no row in
the table. Since version 2.8 a record on the register has one (R-D4, the project's reading: refer to the specialist,
no letter, since the record changes the benefit, r. 6 s. 58(5)(b), (g)); a register not read in full stays for a
person. The hold no longer fires (R88 adopted, the setting on); with the setting off it is for a person. Unit-tested,
and re-judged offline on the tune run's own cases, IN-SAMPLE and not a new run, each case assessed again by the desk
as it stands
([rejudge-reassess-drafts-draft_tune-20261202T233225Z](docs/measurements/rejudge-reassess-drafts-draft_tune-20261202T233225Z.txt)):
50 of 52 right against 49 as run; 0023 (the hold) and 0033 (a record) move from "a person decides" to the labelled
referral; 0011 stays with a person (a retirement request with no start date); 0005, right as run, is not reproduced,
because a later pass of the same member kept in that database makes it a possible duplicate (an open request of the
same member), a reason the table does not know. The labels do not model the register, which only terminations read
until version 2.9; under R90 a retirement on a member carrying a record that they label ask or approve would now draft
a referral to the specialist. Those splits were not run again.
Counted from the committed splits and the member generator (`tests/test_drafts.py`, pinned): 2 of `draft_tune`'s terminations are on a member
carrying a record (0028, labelled ask, and 0033, labelled refer to the employer; both right in the re-judge), and 1 of
`draft_heldout2`'s (0032, labelled approve, register CE and TR). That run predates the register, its database was not
kept, and it was not re-judged: under R-D4 0032's draft would be refer to the specialist, which the scorer would count
as wrong against a label that does not know the record. On the merged code, an end-to-end pass through the reviewer's screens passed 16 of 16 steps
([drafts-e2e-20261202T224736Z](docs/measurements/drafts-e2e-20261202T224736Z.json), `harness/drafts_e2e.py`), as two
passes did before the merge:
- markup in a request shown as text;
- an edit adding an amount refused;
- a letter accepted with an edit and mailed to the catcher;
- the member's reply linked back;
- a referral listed and closed with a note;
- a decline mailed;
- an approval mailing its checked answer;
- a discard;
- a hand answer refused without a note.

## Production-shaped: what that means here

Sixty requests do not need any of this. What makes it production-shaped is how it fails. The failure drill
([drill-20261127T190643Z](docs/measurements/drill-20261127T190643Z.md)) fails when any of the first, second and last
items below does not hold; the unit tests (`tests/test_gateway.py`) and the checks at each start cover the other two.

- **A duplicate in the same second.** One email delivered twice within a second gives one case, one model call and
  one statement (or none, when the model's reading sends the case to a person: the drill accepts either and says
  which). Every other drill step that needs a request sent with no person uses a web form, which no model reads.
- **Resume after an outage.** With the old system or the robot down, the case fails visibly, is not recorded as
  "member not found", and is run again from its recorded state to a sent statement.
- **Spend reserved before the call.** The gateway holds the model key, reserves each call's worst-case cost before
  making it, and refuses past 5 USD a run or 25 USD a month.
- **Network lock-down.** Every port is bound to loopback by default, and no service but the gateway may reach out:
  the others sit only on a network with no route out, except the edge, which publishes the ports and opens no
  connection. Two checks at each start fail if that does not hold.
- **A status written once.** With the old system answering busy to the status confirm before the write, the case
  fails visibly and is mailed nothing; re-driven, it gets one change. With the old system's answer lost after the
  write, the robot's next try finds the change on the case's file and writes nothing. The drill holds both, and
  its reconciliation finds no benefit file entered without its status ([drill-20261204T072946Z](docs/measurements/drill-20261204T072946Z.md), the
  committed `scripts/drill.sh` run whole on the final code, 53a75f0). The whole run before it, on cd84a53
  ([drill-20261204T071523Z](docs/measurements/drill-20261204T071523Z.md)), failed at its fifth step: the model left
  a surname empty on an email that names the member only in its signature, the desk rightly sent the case to a
  person, and the drill, which needed it sent, was changed to send such steps by web form.
  On version 3.1 the drill held whole again ([drill-20261204T082345Z](docs/measurements/drill-20261204T082345Z.md), on
  5816faf), after one run that stopped at its approve step
  ([drill-20261204T081348Z](docs/measurements/drill-20261204T081348Z.md)): the drill's reviewer picked a case whose
  last day the model read as a date the request does not write, and R93 refused the approval. The drill now picks a
  case with no such read. With the check before the entry, the drill was run whole twice, each on a fresh stack, and
  stopped both times at its last step, `reconcile`
  ([drill-20261204T095325Z](docs/measurements/drill-20261204T095325Z.md),
  [drill-20261204T100105Z](docs/measurements/drill-20261204T100105Z.md)); every step before it held, approve
  included. The queue reconciliation marked one of the two cases the step before had just made, which its pass had
  queued at the desk in that same second but not yet parked in n8n's Wait. The run that held on 5816faf had asked
  before those two cases were queued, so it never checked them. With a settling window in the reconciliation (Limits)
  the drill held whole on the final code, its reconciliation counting all 39 cases in review against 39 waiting runs
  ([drill-20261204T111756Z](docs/measurements/drill-20261204T111756Z.md)).
- **Lost cases are found.** Every email maps to exactly one case, every case waiting for the reviewer has a waiting
  n8n run, and a case with no progress for ten minutes is marked failed.

The guard against two parallel passes over one case is incomplete: only the first step checks it.

**Why routing never trusts the model's confidence.** In the first throwaway build the model read five requests
correctly and rated its confidence "low" on all five, with invented reasons. That is five cases on one small model,
but it settled the design: a case is clean only on facts a reader can verify.

## How it works

![The reviewer's queue: each flagged case with the reasons it needs a person](docs/demo/4-reviewer-queue.png)

*The reviewer's queue. Opening a case shows the request, the reasons, the calculation and a link to the drafted
statement; the reviewer approves (the case is entered and the statement sent) or rejects it (the member is answered
by hand), with a note.*

```
 mail (local catcher) ─────┐                                ┌── gateway ── model API
 web forms (n8n) ──────────┼── n8n: intake ── process case ──┤
                           │     (main + worker, Redis)     ├── desk: case state, rules, legal checks, statement
                           │                                ├── robot (Playwright) ── old system's screens
 reviewer's screens ◄── edge ◄── desk's screens (sign-in)   └── mail out (local catcher)
```

- **n8n 2.49.6** orchestrates: the mail trigger and three web forms, a "process case" workflow that calls each service
  over HTTP in turn, waits for the reviewer and mails the statement, an error workflow, and a daily recompute of
  estimated pensions. Its node types are the email and form triggers, Error Trigger, Schedule Trigger, HTTP Request,
  If, Switch, Wait, Webhook, Set, Code and Send Email. The workflows are
  generated by `n8n/build_workflows.py` and imported as files; n8n holds no rule and no model credential.
- **The desk** (a Python service) holds each case's state, decides what is clean, calculates, runs the legal checks,
  writes the statement and serves the reviewer's screens.
- **The robot** (Playwright) reads and writes the simulated old system through its screens.
- **The gateway** is the only holder of the model key and makes every model call.
- **The edge** publishes the three screens (n8n, the reviewer's, the old system's) on one address.

## Run it

Linux, with Docker and Compose, Python 3 and `curl` (the scripts use `bash`, `sha256sum` and `ss`). WSL2 is
untested. You need a file holding an OpenAI API key with access to `gpt-5-nano`, and an absolute folder for the cost
ledger outside the checkout; every checkout that uses the same key must name the same folder, because the month cap
counts only that file. To keep a final sign-off on every case, set `SIGN_OFF_EVERY_CASE=1` in `.env` before the
first start ("A final sign-off", above).

```
cp .env.example .env
MODEL_KEY_FILE=/path/to/your.key COST_LEDGER_DIR=$HOME/.local/state/straight-through/costs scripts/up.sh
```

`up.sh` checks every setting before writing anything, generates local passwords into `~/.config/straight-through/`,
fetches the Canadian Institute of Actuaries' mortality workbook (or stops and says where to place it by hand),
generates the invented members, builds and starts the stack, loads the workflows, checks the ports and the network,
and prints the addresses. The first start pulls about 5 GB of images; with the images present and the builds cached
it took 63 seconds, and the stack used about 1.6 GB of memory idle and at most about 2.6 GB during a split (one
measurement each, at f863fc6: [history](docs/measurements/history.md#start-time-and-memory)).

**One clean request.** Open `http://127.0.0.1:8866/form/retirement-request` and fill in member `VB100034`, Alain
Leblanc, born 1964-09-18, retiring on 2027-01-01, no spouse, `alain.leblanc.34@members.example.test`. The desk's list
at `http://127.0.0.1:8867/` (user `reviewer`, password in `~/.config/straight-through/reviewer_password`) shows it
`sent`, with a link to its statement. To save the mail and its PDF into `data/runtime/mail/`:

```
docker compose run --rm tools python -I tools/fetch_mail.py alain.leblanc.34@members.example.test
```

**One flagged request.** Submit the termination form (`/form/termination-request`) for `VB100003`, Luc Gagné, born
1975-02-04, last day 2026-11-20. It appears in the reviewer's queue on the desk; open it and approve.

**Measure.**

```
docker compose run --rm tools python -I harness/run.py --split heldout8 --n 60       # retirement, with the register (2.9)
docker compose run --rm tools python -I harness/run.py --split heldout7 --n 60       # retirement, an earlier set
docker compose run --rm tools python -I harness/run.py --split term_heldout2 --n 60  # terminations
docker compose run --rm tools python -I harness/run.py --split hard_dates --n 60     # dates written the hard way
docker compose run --rm tools python -I harness/run.py --split term_heldout3 --n 60  # terminations, plan 9.12 amended
docker compose run --rm tools python -I harness/run.py --split term_heldout4 --n 60  # terminations, the choices of 2026-12-02
docker compose run --rm tools python -I harness/mutated.py --split heldout7          # legal checks, broken plan
docker compose run --rm tools python -I harness/elections.py --split elect_heldout   # answers to a statement
docker compose run --rm tools python -I harness/drafts.py --split draft_heldout2     # the reviewer's drafts (own stack)
docker compose run --rm tools python -I harness/drafts_e2e.py --run <its run id>     # the screens, to the mail catcher
docker compose run --rm tools python -I harness/status_run.py --split status_heldout --phase setup  # the status (3.0),
#   then the same with --phase send, --phase approve and --phase score
scripts/drill.sh                                                                     # failure drill
```

Each split takes about a minute and costs under half a cent. Run each split once per stack: a second run on the same
stack skips the forms already submitted and sends the repeated emails to review as possible duplicates. The drill
makes its own requests and runs on a stack that has run the splits.

**Reset to empty.** `docker compose down -v` deletes n8n's database, its data and Redis; the desk's and the old
system's files are bind mounts and stay. For an empty start:

```
docker compose down -v
mv data/runtime/desk data/runtime/legacy data/runtime/shots "$(mktemp -d)"
scripts/up.sh
```

**Unit tests** (standard library only): `RULES=rules python3 -I -m unittest discover -s tests` and
`python3 -I -m unittest discover -s verify`.

Every setting, the secrets, the ports and the outbound routes are in [docs/running.md](docs/running.md).

**What counts as a successful reproduction.** The model is not deterministic, so its reading errors vary from run to
run: on the same 60 requests, dates of birth read wrongly went 0, 1, 0 and 0 across four runs. Since the date grounding
check and the question-mark rule were added (from `heldout4` on), no misreading has sent a faulty request or a wrong
amount: a misread fact sends the case to review, and a misread language does not change the statement, which uses
the language on the member's record. Before those checks, two misreadings went out
([history](docs/measurements/history.md)). What must hold every time: 0 faulty requests sent, every sent amount
equal to the separate calculator, every reconciliation passing, and every drill step holding. The straight-through
count can fall below 27 when the model misreads a clean request.

**Over time.** The labelled requests carry retirement dates from 2027-01-01 on and last days of employment in 2026.
A retirement date that is not after the day the request is sent goes to review, so from 2027-01-01 more requests go
to review than the tables show. A termination's start options begin on the first of the month after the day the
request is sent, so from 2026-12-01 a rerun offers fewer than 2,100. The bond yields are committed (May to October
2026), not fetched.

## How it was built and checked

It was built over three days (2026-11-25 to 2026-11-27) with Claude Code; the member's answer to the termination
statement was added on 2026-12-01, and the year-end recompute the same day; on 2026-12-02 the date check was widened
and the amended plan 9.12 added (terminations straight through when every fact is confirmed and both calculators
agree), and the reviewer's drafts built (after two spikes that started the evening of 2026-12-01); the old system's
register and the value past the transfer cutoff followed the same day; on 2026-12-03 every case was made to read
the register (version 2.9, after a filmed retirement showed the gap); on 2026-12-04 the desk began setting the
member's status in the old system and reading it back before mailing (version 3.0), and the same day approval became impossible while a read is not written in the request, and a plan could keep a final sign-off on every case (version 3.1). Agents wrote the code, the specifications and these documents, and an agent session merged each branch. The
author set the requirements and, wherever the plan
or the law left a choice, chose among options an agent drafted. For example:

- an agent proposed counting either complete or partial months for the early-retirement reduction; the author chose
  complete months;
- an agent found that drafted statements offered start dates already past; the author chose that a pension starts on
  the first of a month after the request is received;
- an agent put the options for which salary counts in final average earnings; the author chose this option, as worded on
  the decision put to the author: "only salary paid while a member, averaged over the membership time in the three
  years" (plan 2.4).

The rules were drafted and checked by the project (public sources cited, a separate calculator, agent reviews); the
author chose among options the project proposed and set its direction; no person reviewed the rules or the code line
by line, and no actuary has reviewed the plan or the readings. What checks it:

- **The separate calculator** (`verify/`), written by separate agent sessions of the same model family, from the same
  written specification, without reading the desk's code. That limits its independence: the two share their
  training and every reading the specification fixes, so their agreement shows two implementations compute the same
  readings, not that the readings are right. Since 2026-12-02 its termination part also runs live, in a process of
  its own, on every termination (plan 9.12 as amended); four printed figures it did not give before were added to it
  by the session that built the desk's side (`verify/README.md`). A termination now goes out only when the two agree,
  so on the termination sets the harness's comparison with it (on the label's member and request) tests the desk's
  inputs and routing more than its arithmetic, beyond which there are only the four worked examples (regression
  examples the project's own tool computed from the same specification; no person checked their figures). Two parts are less independent still: the election windows
  (`verify/election.py`) and the year-end recompute (`verify/year_end.py`) were each written by the same session that wrote
  the desk's side, the first after reading the spike's window code, the second after reading the desk's `calc.py`
  (`verify/README.md` says what each is worth).
- **The labelled set**, as above.
- **A broken-plan run.** The legal checks pass by a wide margin on the real plan, so this run changes the plan on
  both sides at once: both must fail together, and they do.
- **The failure drill**, above.
- **Unit tests, and a secret check before every commit.**
- **AI agent review.** One reviewer agent, separate from the sessions that wrote the code but of the same model
  family, reviewed it over eight rounds, each followed by a check of its fixes. Its context carried from round to
  round, so it shares the builders' training and its own earlier view. The year-end recompute has had one round
  so far; its findings are fixed, and no check of those fixes has run yet. Written after that round and seen by no
  reviewer: the refusal of an approval from an out-of-date page, the return to the reviewer when a payment falls
  between approval and mailing, and the separate calculator's s. 163.1 offset written again from the Act.
  Version 2.4's straight-through gate (`services/desk/straight.py`), the run-time comparison
  (`services/desk/second.py`, `verify_call.py`), the read-back of the mailed statement (`services/desk/printed.py`)
  and the four outputs added to the separate calculator for it (`verify/README.md`) had one round of review by a
  separate agent session of the same model family and a check of its fixes; the changes made after that check (the
  re-check under the lock and its tests) have not been reviewed.

The reviewer's drafts (version 2.7, 2026-12-02) were built by one Claude Code session under the author's direction.
The author chose the resolutions (R37 to R47, R49, R52) from the project's proposed options, and chose that a model may
answer only a question the plan text answers. These check them:
- the unit tests:
  - `tests/test_drafts.py`: every letter and answer check refuses a bad row, and the labels' copy of the table must
    match the desk's. Four mutants pass what the real code refuses: a loosened topic table, any section allowed, no
    word check, and no record rule.
  - `tests/test_desk_decide.py`, at the handler on a temporary database: the decide, close and reply-linking paths
    (a stale draft refused, a failing edit refused with nothing sent, the member's question opening a task on every
    resolution, a note needed to close), with a mutant that drops the question;
- the tune and held-out sets above, scored by a harness whose scanners are written apart from the desk's checks;
- the end-to-end pass.

A separate agent session of the same model family reviewed the drafts' code on 2026-12-02 (the "review of
2026-12-02" cited in the code and docs). The changes made for it (the extractive answer, the question task on every
decision, the reply linked only to its own member, the wider letter checks) have not been reviewed.

The legal checks are checks of the project's reading of Income Tax Regulations s. 8503(3)(c)(ii) and of the
Supplemental Pension Plans Act s. 72 (Québec). Both statements are modelled on s. 113 of that Act and on s. 58 of
its regulation: the termination statement item by item, the retirement statement on 58(4), (10) and (11).

## Limits

- **Generated, not real.** Every request comes from one generator, so the tests are only as varied as it is, and 60
  requests per set give wide margins.
- **A simulated old system.** The robot drives screens this project wrote, so a real system's screen changes and
  access rules are untested.
- **Two models, one worker.** The reading runs on `gpt-5-nano` with minimal reasoning; since version 2.7 the answer to a
  member's question runs on `gpt-5-mini` (`ANSWER_MODEL_NAME`), chosen on the tune set. n8n ran one worker.
- **A model that misreads.** It read a message's language wrongly 3 to 9 times in 60 across the four runs of
  `heldout7`, and some dates written day first as month first. Statements use the language on the member's record,
  and a slash date counts only in its day-first reading unless words beside it give the other ("08/01/2027, soit le
  1er août"), so such a misread date sends the case to review. A date the member wrote month first with nothing
  beside it passes that check: a date of birth then fails to match the record, a first of the month becomes another
  day and is referred, but 01/06/2027 meant as 6 January would be read as 1 June.
- **A month with a year is read as its 1st** (plan 8.2) unless something near it says otherwise: a day within three
  words or marks before the month or five after the year in its sentence, or a weekday, "mid", "end", "last",
  "after" or "before" just ahead of it. A day further away, or a qualifier not on that list, still lets the month
  count as the 1st.
- **The date check finds a date, not whose date it is.** A date written anywhere in the member's unquoted lines
  passes: a signature's date, or a spouse's date when the member writes no other date that could be the start.
  **A start date the member withdrew still counts as written**: "Forget 1 July 2027. Make it the month after." If
  the model reads 1 July from it, the desk can send a statement for a date the member cancelled. A month named
  besides it ("cancel 1 July 2027; I now want September") is referred; a withdrawal with no month or date in it is
  not. The earlier versions have the same gap.
- **The identity check finds a name, not whose name it is (R91, R91b).** The surname and the member number the
  model read must be written in the member's own lines (the subject and the body less its ">" lines and any email
  address), and a word within 2 letters of the record's surname written there (1 letter for a surname of 5 letters
  or fewer) holds the case whatever the model read. Two neighbouring pieces of a line are also read as one name, so a
  signature broken by a space, a mark or a zero-width space ("Ouel let", "Ouel.let", "Gagné Roi") is seen, and a
  figure inside a word is dropped ("Ouel1et" reads "ouelet"). So a misspelt signature reaches a person even when the
  model "corrects" it and the record's spelling stands elsewhere (a forwarded letter, a spouse of the same name, a
  word like "côté"). Not caught, when the record's spelling also stands elsewhere in the member's lines: a typo of 2
  letters in a surname of 5 letters or fewer ("Mroni" for Morin); a typo of 3 letters or more; a misspelling of 3
  letters or fewer once its figures are dropped ("Rio" for Roy, "C0té" for Côté); and a name broken into three pieces
  or more, by more than three characters, or across lines ("Ou el let"); a figure added to the record's spelling
  ("Ouell1et": the figure is dropped, and what is left is the record's spelling); and a misspelling glued by a hyphen
  to the record's spelling ("Ouelet-Ouellet": a compound one part of which is the surname is skipped). An address
  written out in words
  ("kevin.ouellet at example dot test") counts as the member writing the name. The threshold was chosen on the
  generator's splits (in-sample): within 2 letters for every surname held 26 of its 291 clean email requests for
  ordinary words ("Date" for Côté); the chosen one holds 2 ("juillet" for Ouellet, "Boucher" for Bouchard;
  [identity-check-labels](docs/measurements/identity-check-labels.md)). Other ordinary words hold a clean request
  in the same way, near short surnames and longer ones: "Note" or "code" for Côté, "Troy" for Roy, "Quelles" or "ou
  elle" for Ouellet, "voie" or "la voie" for Lavoie, "le blanc" for Leblanc, "gagne" for Gagnon, "fort" for Fortin.
  None of them holds a clean request of the generator's, so none is in its count. A word
  that only adds to the record's spelling ("Ouellet's", "d'Ouellet", "M. Ouellet") is not held. Also sent to a person
  for nothing: a member number written "VB-100270" or without its letters, and a surname spelt "ONeil" for "O'Neil"
  or with a soft hyphen in it.
  The form is not checked (its fields are typed by the member). An answer to a statement is covered because every
  answer goes to the reviewer (`EVERY_ELECTION_TO_REVIEW`), and a year-end recompute carries no member text: it rests
  on its retirement case's check.
- **A retirement request with a second possible start goes to a person** (the project's rule, from plan 8.1). It fires on any date after the request's day other than the one read, collected more
  loosely than the date check accepts a date ("1 July 2027 or December 2027"), quoted lines and signatures included;
  on any day and month with no year; on a month named in the member's own lines with no day or year, other than
  the start's month ("1 July 2027, possibly September"); and on "or", "ou", "either", "instead", "rather", "plutôt",
  "otherwise", "sinon", "alternatively" or "soit ... soit" followed within four words of the same sentence by a
  month, a year, a figure or a word of a period ("or a month later", "ou en septembre", "or 2028"). Those words
  fire anywhere in the message, not only beside the start date, so a phone number after "or" ("555-0165 or
  555-0166"), "either 30 or 31 years", "by mail or email within 30 days" or "one or two questions for later" is
  referred too; the start date itself never counts after "rather" or "plutôt" ("I would rather retire on 1 July
  2027" is not referred), but after "or" it does ("As soon as possible, or 1 July 2027 at the latest" is). An
  alternative in other words, further than four words on, or with "May" is missed ("maybe a month later",
  "failing that, the month after", "or in a couple of months", "or May"): the date sent is then one the member
  offered, not one the member did not write. It refers on doubt, so it also refers single-date mail a reader would
  settle at a glance: a later date beside the start (a last day of work, a 62nd birthday, a trip, a deadline, a
  spouse's retirement, an out-of-office line), or a day and month with no year (a service anniversary, a birthday, a
  Christmas greeting, a French date line "mar. 2 déc."). On the recorded runs (the `date-check-` pages) it refers few clean requests, because the generator
  rarely writes a second date: none of heldout7's 22 or term_heldout2's 3; 3 of hard_dates' 40, all already
  referred for a misread date; and, counted outside this tree, 1 of the blind set's 14 (a member who changed their
  mind), which no other rule referred. Its cost on real mail is unmeasured.
- **Straight-through terminations rest on what the desk has seen.** "No other case on the member" (R82) sees only
  the cases already read: a message from the same member still waiting for the model is not yet a case when a form
  is assessed. The old system's entry re-checks only that the gate's record is there and clean, not the facts
  again at entry time. The readings R77 to R86, and R87 to R89 (what the choices of 2026-12-02 left open), are the
  project's reading.
- **The register is as good as the old system's.** The register of early benefits, seizures, transfers, partitions,
  transfers in and purchases of service is the simulated old system's, filled by the generator, and "none" means the
  old system holds none. A record the old system never received (a seizure order sent to the employer only, say) is
  not seen. The robot's read is complete or refused (`tests/test_records.py`), but whether the register itself is
  complete is outside what the desk can check.
- **The value past the cutoff rests on R88.** It is valued as every value here is (sections 5 and 6 of
  `docs/termination.md`), and nothing printed shows it: only the s. 66 answer. Both calculators share that basis, so
  their agreement does not show it right; another basis for s. 66 (say, the value at the first start offered) would be
  another reading. A member already entitled to an unreduced pension at the last day (R13) goes to a person: 20 of
  `term_heldout4`'s 38 past the cutoff. Since 2026-12-03 (R88 and R89 adopted, `PAST_CUTOFF_STRAIGHT_THROUGH_R88` on)
  any other case past the cutoff goes out with no reviewer when nothing else stops it. In `term_heldout4`, run with
  them released, the closest of the 6
  sent had a value 1.21 times the threshold (low end 18,079.47 against 14,920.00).
- **A refund past the cutoff always goes to a person, and its line is thin.** A case past the cutoff whose s. 66
  answer is "yes" or "to be determined" always goes to the reviewer (a desk reason). For "yes" the statement's 58(2)
  line names the right and its windows but gives neither the amount nor how it is set ("the committee will tell you
  its amount"), where r. 6 s. 58(2) asks for "the amount of the refund or the method used to determine it": a
  reviewer who approves it as drafted mails that line. What it prints is R89, the project's reading.
- **"Read in full" is the old system's own count.** The robot takes a register as whole when the old system's total
  equals the lines it read and the screen names the member asked for: that catches the robot's misreading, not a
  register the old system holds incompletely, and a real register spread over pages would need its own reading
  before a real system is connected (`docs/termination.md` section 11.1). The register is read again just before
  mailing; between that read and the mail itself, nothing is re-checked.
- **The second read fails safe, at a cost.** A changed read sends the case back to the reviewer judged again on the new
  read. A case approved with the register not read in full goes back once more when the read is whole, and needs a
  second approval; while the old system cannot show its register at all, nothing is mailed, even approved (a
  termination since 2026-12-02, every case since version 2.9).
- **A question with no question mark rests on the model.** A termination with a question goes to a person when the
  model reads a question or notes anything odd, or when a "?" appears in the subject or the message. A question
  written without a "?" and read as neither would go out. Every question built into `term_heldout3` carried a "?",
  so its 0 of 47 says nothing about the model catching one without; the unit tests rewrite those questions without
  one and pin both outcomes. `term_ask` wrote 22 without a "?", and the model read each as a question. Since version
  2.5 a reading that only asks for the statement is cleared, but only when the member's own words are that request
  and nothing but sentences the desk accounts for (an allow-list of greetings, sign-offs, the record's name and the
  member's own facts in listed shapes): a question the model leaves out of its reading then stops the case whatever
  its wording or script, unless it is itself written in one of those shapes. Their only free parts are a date and a
  member number; the employer is the plan's and the spouse the record's. A reply that quotes anything (a line
  starting with ">") goes to a person.
- **The accounted-for shapes fit the generator, not members.** They were written after the `term_ask` run, knowing its
  generated sentences, so the re-judged figures with them are in-sample. On members' own prose most messages will
  hold a sentence outside them and go to a person: the rule then frees little, and its cost is review time, not a
  missed question. No set written after the shapes measures them.
- **A broad stop on the model's notes (R86).** The model filled its `notes` field on 34 of 233 terminations, mostly
  restating the date. Any note stops a termination; with "send me my statement" no longer a question (version 2.5),
  as run a note alone held back 1 of `term_ask`'s 32 clean requests ("No contradictions detected.", 0031) and a note
  stood beside another stop on 3 more; on the desk now (re-judged) 0031 is also held by its question, so no clean
  request is held by a note alone. A prompt that writes notes only for
  contradictions and corrections would lower that; it is not built.
- **Two calculators, the same inputs.** The separate calculator and the desk read the same rule and plan files
  (`rules/figures.json`, `rules/itr-8517.json`, `rules/rates-statcan.json`, `plan/plan-data.json`), the same CIA
  workbook, the same record as the robot read it from the old system's screens, and the day received as the desk
  dated it. An error in any of these is agreed to the cent: the agreement catches a difference in the arithmetic,
  never one in what both were given.
- **The reviewer's drafts were measured by the session that built them.** One session wrote the drafting code, its
  labels, the tuning set and the held-out set (`labelled/draft_cases.py`). The held-out bank was written after the
  first freeze, with new wordings, questions and instructions, and its split was generated after the second. Its
  question labels still cite the same sections as
  the code's topic table, because one hand wrote both. So it measures how robust the drafts are to new wording, not
  whether the topic table is right. **The question labels are the project's.** Four readings the drafts rest on are
  also the project's:
  - R-D1: a statement's own lines wait under a resolution that mails no statement.
  - R-D2: the answer's check.
  - R-D3: the reading model's note is shown on a draft and never stops it.
  - R-D4: a record on the old system's register is referred to the specialist.

  R52's "wrong person" is read as a sender other than the record's address. A request with a birth date not the
  record's and a start before 55 is labelled, and drafted, as a decline letter to the address on record.
- **No check reads whether the plan answers what was asked.** Since the review of 2026-12-02 the answer is the
  plan's text verbatim, so it cannot misstate a section (before, a model-written answer passed with "pension de
  réversion", the wrong term). What remains unchecked is whether the chosen sections answer this member's question.
  The word check refers any word the sections lack, so it misses only a question whose every word the sections hold.
  It is an allow-list with a ceiling: it sends many plain questions to a person ("pendant", "employer"). The reviewer
  reads every answer before accepting it.
- **A letter can be held by the register.** The send leg re-reads the old system's register (on a termination since
  2026-12-02, on every case since version 2.9); a change sends the case back to the reviewer, even for a letter that
  does not state the register. Nothing is mailed then.
- **The member's reply is linked, not read.** A reply to a letter is linked to its case and goes to the reviewer. The
  desk does not apply what the member answers.
- **No actuary.** The value basis rests on the project's readings and on premises with no primary source
  (`docs/legal-checks.md`).
- **What leaves the machine.** At run time, only the gateway's model calls. At start: the image pulls, the two image
  builds (from PyPI), the workbook fetch, and two TCP connections to the model host, from the gateway and the edge,
  made by the network check and sending no data. Details in [docs/running.md](docs/running.md).
- **A final sign-off is set before the desk starts.** With `SIGN_OFF_EVERY_CASE=1` the straight-through reconciliation fails on any case entered or mailed with no person's decision, one sent before the switch was turned on included; a trusted run on a desk that already sent cases with no person needs the switch off. Turned on for a running stack, a pass that had already passed the desk's check before the entry when the desk was recreated can still have its case entered, refused only at the desk's record after the robot's write: recreate the desk with no pass in flight (`docs/running.md`).
- **A recompute recorded as unchanged fails the sign-off's reconciliation.** With `CONFIRM_UNCHANGED_BY_MAIL` off
  (not the default) and `SIGN_OFF_EVERY_CASE=1`, an unchanged recompute is recorded `confirmed` with nothing entered
  or mailed, yet the straight-through reconciliation lists it, as a case routed with no reviewer. Pinned in
  `tests/test_sign_off.py`.
- **A case queued in the last minute is settling.** `POST /reconcile/queue` marks failed a case in review whose n8n run
  is not waiting, so a person re-drives it. A pass reaches n8n's Wait about a second after the desk records the
  queueing, so a case queued in the last 60 seconds is listed as settling instead, and the reconciliation does not
  pass until none is. The harness asks again every 5 seconds and fails the run if any is still settling after 3
  minutes. Before this, the drill twice marked a live case failed by calling the reconciliation in the second the
  case was queued. A pass that truly dies in its first minute in review is caught only by the next reconciliation.
- **The election measurements describe the desk before 3.1.** R93 hides Approve on an answer whose date of birth,
  surname or number is not written in it. In the last `elect_heldout` run, answer 0050 showed the approve control,
  as its label expects, with a date of birth read not written; on 3.1 it would show none.
- **A read settled by a person is not checked against the text again.** R93 trusts the reviewer's correction or confirmation: the check that the read is written in the request is not run on the value a person typed (a date corrected to one the text does not write is taken as typed). The harness scores the model's read, never the person's.
- **The status is checked at the end, not at the start.** The desk does not read the member's status when it
  assesses a request: a request the old system will refuse (a retirement on a member it already shows RETRAITE)
  fails at the status step, with its benefit file already entered, and a person takes it; the status
  reconciliation lists it until then. The status screens (05 and the cancellation, 06), their rules and codes are
  this project's stand-in, not a real system's. Every member is loaded ACTIF, even one whose employer reported an
  end of employment: the stand-in's simplification, where a real system's status would already show earlier events.
- **A written status can be cancelled, not avoided, on a re-drive.** A case sent back after an earlier pass wrote its
  status keeps it until the reviewer decides: approval keeps it, any other decision cancels it first. Between the
  send-back and the decision the old system shows a status the case may not keep; the reviewer's page names it.
- **Production needs more.** Real mail and identity, a real old system's access, monitoring, TLS and an actuary
  (`docs/write-up.md`, section 8).

## Read more

- [docs/write-up.md](docs/write-up.md): the whole design, the rules and sources, the checks, the results, the limits
  and a glossary.
- [docs/reading-path.md](docs/reading-path.md): the order to read the code in.
- [docs/running.md](docs/running.md): settings and operations.
- [docs/measurements/history.md](docs/measurements/history.md): every run, in order.
- [docs/termination.md](docs/termination.md) and [docs/legal-checks.md](docs/legal-checks.md): the specifications.

## Licences

The code and documentation are under the MIT licence ([LICENSE](LICENSE)). Three data files keep their sources'
terms, listed there (the CRA figures allow non-commercial reproduction only). n8n is used unmodified under its Sustainable Use License (`docs/n8n-notes.md`). The public
sources and their terms are in `docs/data-licences.md`.
