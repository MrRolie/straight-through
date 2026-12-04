# The problem, as the spike taught it (2026-11-25)

The spike (branch `spike/first`, never merged) ran retirement requests end to end: mail and a web form in, an AI
step reading the request, a robot reading the member's record from the old system's screens, a rule check and
calculation, the case entered in the old system through its screens, a PDF statement mailed to a local mail
catcher, a reviewer's queue that resumes the waiting run, and an error workflow. Five invented requests (French and
English), plus an approve, a reject, a rerun and an outage. This file is what the product is built from.

## The process

A member asks to retire. The desk must: read the request; find the member; check the request against the record,
the plan and the law; calculate the pension; enter the case in the administration system; send the member a
statement; and hand anything it cannot settle to a person, with the reasons. Straight-through means a case that goes
from arrival to statement sent with no human touch. By the author's choice from the project's proposed options (2026-11-25), a clean case's statement goes out
untouched; only flagged cases reach the reviewer.

## What the spike showed

1. **The model reads well; its self-rated confidence is worthless.** On five requests every extracted field was
   right. Asked to rate its own confidence, it said "low" on all five with invented reasons. Routing therefore rests
   only on checks a reader can verify: each extracted field against the old system's record, the dates against the
   plan, and anything the member asks. The model's notes are shown to the reviewer, never used to route.
2. **An idempotency key must belong to the message, never to the run.** n8n's mail trigger delivered two messages in
   one execution. With no Message-ID header, the spike's fallback key was the execution id; the second request got the
   first one's key, was taken for a duplicate and vanished without a trace. The fix: the message's own id, else a
   fingerprint of its content; a duplicate is recorded on the case, never dropped silently. The product adds the
   instrument that would have caught it: every message in the desk mailbox maps to exactly one case, and a run fails
   when one does not.
3. **A structured form does not need a model.** Its fields map directly. The model reads free text only (emails and
   the form's comment box), which is also where its cost and its errors live.
4. **The old system can be operated through its screens, both ways.** The robot reads the member and earnings
   screens and enters the case through the entry and confirm screens. A rerun does not act twice because the robot
   first searches by the external reference. "System busy" screens are retried inside the robot; a robot outage is
   retried by n8n and then reaches the error workflow.
5. **The error path must land on the case.** The spike's error workflow recorded which node failed and why, but not
   which case; the case stayed half-done with no owner. In the product the case is marked failed, shown on the desk,
   and can be re-driven; the rerun is safe because of point 4.
6. **The reviewer's queue must survive a restart.** Waiting n8n runs are resumed by URL; the desk keeps each case's
   state and resume URL. Resetting the desk orphaned waiting runs. The desk is the source of truth for case state;
   the product reconciles its queue against n8n's waiting executions at start.
7. **n8n works as code here.** Workflows written as files import with `n8n import:workflow`, activate with
   `n8n publish:workflow`, and the owner account comes from environment variables. No credential holds the model key:
   n8n calls the gateway with the HTTP Request node. The only stored credentials are the local mail catcher's
   throwaway values.
8. **Cost is small.** gpt-5-nano with minimal reasoning: about 0.000075 USD per request read (10 calls, 0.000755
   USD), so under 0.01 USD per hundred cases, retries included. The run cap (5 USD) and month cap (25 USD) sit in the
   gateway and are checked before each call.

9. **A failed case cannot be re-driven by resending it.** After the robot outage, the same request sent again was
   taken for a duplicate at "Seen before?" and stopped; the case stayed at "received". The gate treated "seen" as
   "done". The product stops a duplicate only when its case is past intake, and re-drives a failed case from its
   recorded state, not from the mailbox.
10. **The spend rails work, with two holes.** With the run cap set to a hundredth of a cent, the second call of a
    run was refused before it reached the model and left no ledger row. Holes: the spike's run id was one n8n
    execution, so a run held one call and the 5 USD stop could never be reached; and a model missing from the price
    table would be called and never priced. The product defines a run (one evaluation run, or one intake day),
    refuses an unpriced model before calling, and keeps the cost ledger as a tracked file (`data/costs/`).
11. **The amounts reproduce.** The spike's three statements were recomputed from the plan text and the CRA rows by
    a script that does not use the desk's code: all three monthly amounts matched to the cent. Doing it raised a
    rule question (the 85-point date can fall mid-month), now in `docs/worked-examples.md`.

## What the product must measure (none of it was measured in the spike)

- A labelled set from the seeded generator: requests written in many ways (French and English, dates in words,
  missing or contradictory facts, typos, questions, the wrong request type), each with its truth from the generator.
  A held-out part is never used to tune the prompt.
- Expected amounts from a calculator written separately from the desk's rule code, and from worked examples the
  project computes step by step and the author chooses to keep (no person checks their figures).
- Reported with counts: straight-through rate; error rate per extracted field; error rate of final amounts; share
  sent to review and how many of those needed it; clean cases that were in fact wrong (the costly miss); model cost
  per hundred cases.

## The rules put to the author as choices before the product relies on them

The plan text is a spike draft (`plan/plan-text.md` on the spike branch): the step-rate accrual (1.3% / 2.0% around
the average YMPE), final average earnings over three years, unreduced at 62 or 85 points, 0.25% per month otherwise,
a subsidised 60% joint and survivor form, and the claim that this reduction meets s. 72 of the Act by design. The
Income Tax Regulations check is partial: only the defined benefit limit of s. 8504; the early-retirement conditions
of s. 8503 are not checked. Termination, with the commuted value basis, comes second.

## What the product adds that the spike skipped

n8n in queue mode with a worker and external task runners (the author's choice); the case-level error path and re-drive; the
mailbox reconciliation check; an egress check that can fail behind the claim that no service but the gateway reaches out; the form mapped without the model; the measurement harness and its report; a README a
stranger can run with one command and their own key; the write-up; the reading path.

## Termination: what the spike taught (2026-11-26)

The termination spike (branch `spike/termination`, never merged) ran five invented termination requests by email
end to end on the drafted rules (plan section 9 and `docs/termination.md`, both the project's drafts): the model reading the
request, the member read from the old system's screens, the deferred pension, the commuted value at the two ends of
the spread band, the draft s. 113 statement, the reviewer's queue, and for two approved cases the entry in the old system as type T
and the draft statement sent to the local mail catcher. The one full run of the driver failed both entries (item 8);
after the fix, one case (T-000002) was entered by the workflow through the screens, and the other's dossier
(T-000001) had been created by a direct call to the robot during the diagnosis and was adopted by the workflow's
re-run, which found it by its reference. Both statements were then sent. Five model calls, 0.00035 USD.

1. **The reading held; the band carries the work.** The model read `termination` and the stated date right on 5 of
   5 (two French, three English). The desk's value range equalled the worked examples
   (`docs/termination-examples.md`, computed by `tools/termination_examples.py`, which shares no code with the desk)
   to the cent on all four examples; the same session wrote both from the one page, so the match shows the code
   follows the page, not that the page is right. One outside anchor: the separate calculator's s. 72 code
   (`verify/legal.py`) values the normal pension of VB100003 at 602,363.83 and 429,760.52 at the two ends, the
   desk's `V(NRD)` to the cent. Swapping the member's mortality table in the desk shows 12 differences: the
   comparison can fail.
2. **SOP 3530.06 sets the size of every transfer.** With plan 9.3 as drafted (a deferred member keeps the 0.25% a
   month reduction from 62 or 85 points), the value with zero spreads is 1.31 to 1.79 times the value of the pension
   at the normal retirement date (VB100020 1.31, VB100129 1.32, VB100003 1.52, VB100018 1.79). The highest-value
   date was the earliest one, at 55, at both ends in all four. Whether a deferred member keeps that subsidy
   (Reading R2) is the author's choice of plan provision, and it moves every value by a third or more.
3. **The band is wide.** The high end is 1.20 to 1.33 times the low end. The s. 8517 transfer limit fell inside the
   range for 2 of 4 (VB100020, VB100129): whether any part is paid in cash depends on the spreads the reviewer
   applies. The s. 66 refund was never close (lowest low end 151,474 against a 14,920 threshold); no generated
   member has service short enough to test it. The mixed corners (0, 1.5%) and (1.5%, 0) fell inside the range in
   all four.
4. **Act s. 86 makes the value interest-only before the pension starts.** The pre-retirement death benefit is the
   value itself, determined without mortality before the first payment, so the value has no survival discount
   before commencement. This is the same shape as the s. 72 check's bounding reading, which is why the anchor in 1
   matches. It holds only while the plan's death benefit is exactly the s. 86 minimum (Reading R1).
5. **The age-55 boundary splits two readings and two statements.** VB100139 terminated 13 days after the 55th
   birthday. Read as "termination no later than the normal retirement date minus 10 years" (R3, as built), the
   member has a transfer right until 2026-11-01 and got a transfer statement; read as "under 55", none. Either way
   the member may start an immediate early pension on 2026-11-01, which calls for the r. 6 s. 58(5) statement the spike
   does not draft. The product must decide the reading and draft both statements.
6. **The termination date has one source, and one day moves a month of service.** Only the request states it; the
   old system holds no employment dates. "My last day was the 31st" and "ended on the 1st" differ by a complete
   month of credited service (plan 2.2). Every case carries "confirm it with the employer" (R10); the product needs
   the employer's notice as an input, not the member's word.
7. **Values need the exact month of rates.** The s. 72 check falls back to the latest published month; a value
   cannot (SOP 3540.02). A termination dated in December 2026 waits for November's yields and goes to the reviewer
   with that reason.
8. **The exported workflow is what runs.** The first two approvals failed at "Enter in the old system" with "Bad
   gateway": `n8n/build_workflows.py` was changed but the tracked export `n8n/workflows/process-case.json` was not
   regenerated, so the robot received no date. The desk recorded only "Bad gateway", not the robot's own error.
   Fixed by regenerating and re-driving the two cases; the product needs a check that fails when the export
   differs from the build, and the robot's error text carried to the case.
9. **The old system takes a type T entry with nowhere to put a value.** The robot sends the termination date in
   the entry screen's date field and the deferred monthly pension in its amount field (the old system's records
   hold T, 30092026, G060, 1387.10 for T-000002); the value range lives only on the desk and the statement.
10. **Not measured.** No labelled termination set exists: the gateway's new `termination_date` field and its prompt
   line are not covered by any held-out evidence, and the web form still hard-codes a retirement request. Four of
   five messages were flagged "the member asks" for asking for their statement: harmless while every termination
   goes to the reviewer, noise if that ever changes. (It changed on 2026-12-02 with plan 9.12 as amended: the same
   flag now holds back 5 of the 13 clean requests in `term_heldout3`. Since version 2.5 a reading that only asks for
   the statement, in fixed forms, is not a question: on `term_ask`, clean requests carrying that flag went from 14 to 6
   of 32 and clean requests sent from 17 to 22; the 6 left are wordings the forms do not list; 0 of 28 real questions
   went out. Since the stricter rule of the same day, the member's own words (no line quoted with ">") must also be
   that request and nothing but sentences the desk accounts for (greetings, sign-off, the name on record, the member's
   own facts in listed shapes); re-judged on the run's readings, in-sample: the same 22 sent, 0 needing a person sent.)
11. **"None" is a fact the old system must state.** r. 6 s. 58(5)(b) and (g) ask about early benefits, seizures,
   transfers and partitions, transfers in and purchases of service, which only the old system knows (the author's
   choice of 2026-12-02 from the project's proposed options added its register, screen F11). A missing table reading as "nothing", the year-end file's
   safe direction, is here the unsafe one: "none" sends the case out. The robot reads "none" only from the
   register's own empty total, and anything partial is "not read". On `term_ask`, run again on the version 2.6
   desk, 3 clean-sent requests of version 2.5 carried a record it could not see; on `term_heldout4`, 11 of 11 with a
   record were stopped by the gate's register check.

**Not built, for the product:** the r. 6 s. 58(5) statement (55 and over); r. 6 s. 58(3); Act ss. 144 to 145.1;
interest to the payment date and the 9-month recomputation as computed amounts (the statement states the rules
only); a termination labelled set; the oracle's own implementation of `docs/termination.md` (the worked-example
calculator is its seed).

## Election: what the spike taught (2026-11-30)

The election spike (branch `spike/election`, never merged) ran the member's reply to the termination statement end to
end on drafted readings (R19 to R29, the project's): two invented termination cases approved and their statements mailed;
then a transfer to a fictional locked-in retirement account by a new form and a "keep the deferred pension" answer by
email in French, each checked against the case it names, approved by the reviewer, entered in the old system as a
dossier of its own (types X and D), and confirmed by mail. Two probes (an answer before the statement was sent, and a
member naming another member's case) were caught and rejected. One model call, 0.00008545 USD.

1. **The law asks little of the application; the plan must say the rest.** Act s. 98 asks only that the member
   indicate the destination; r. 6 s. 28 lists where it may go; s. 99 gives the committee 60 days from receipt. No text
   requires a form, a document, the spouse's consent or an acknowledgement. What the plan wants with an application
   (the receiving institution's acceptance, R21) and what happens to the deferred pension once its value is
   transferred are plan provisions to write. And s. 146's 5-year balance binds only where the member cannot keep
   the benefits in the plan or the plan pays above solvency: for this plan the balance rests on plan 9.8 (R29). The
   termination statement, `docs/termination.md` section 7 and the worked examples cited s. 146 flatly; they cite plan
   9.8 with the s. 146 period since 2026-12-01, with no amount changed.
2. **A flag is not a stop.** The answer naming another member's case was flagged, but the desk still drafted a
   confirmation carrying that other member's value range, and by the code (the probe was rejected, not approved) the
   approve button would have mailed it. A wrong member,
   an unsent statement, a choice the statement did not offer and a closed window must make approval impossible, as
   a termination with no range already does.
3. **The request number is a row number.** The answer is tied to its case by "Request #N", the desk's row id: it is
   not stable across a desk reset and not what the old system knows. The statement should print a stable reference
   (the case's ST- reference, or the old system's T- dossier) and the desk check it.
4. **Legal dates need one local clock.** The desk dates arrivals in UTC; an answer sent at 20:48 in Québec was
   received "tomorrow", moving the s. 99 payment date by a day (R27). Every path shares this.
5. **The windows rarely include a fifth anniversary.** For both members the transfer cutoff (NRD minus 10 years)
   comes before the first fifth anniversary (R22), so a generic "after each 5th anniversary" sentence misleads: the
   confirmation must list the member's own windows, as computed.
6. **Keeping the deferred pension is not an election in law** (s. 69). It needs no deadline and closes nothing: the
   confirmation must say the transfer right reopens (s. 99(2)(2), (3)).
7. **The old system takes the election as a new dossier with nowhere to link it.** The X and D dossiers hold the
   member, a date, the form and the monthly pension; nothing ties them to the T dossier, and the destination and the
   value live only on the desk and the confirmation (as termination item 9).
8. **The model read the French reply right, but the election path skipped the reading guards.** The checks that every
   date read is written in the text and that a question mark goes to a person run in `calc.assess`, which the spike's
   branch bypassed. Every path must run them.
9. **Not run:** the refund (no generated member qualifies; it needs the s. 66 notice for instructions), a late
   election (only the window function's synthetic tests), the s. 71 application to start the pension early, a
   partition or seizure in progress, attachments (the form only asks whether the acceptance is attached).

## Reviewer drafts: what the spikes taught (2026-12-02)

Two spikes (never merged) drafted a resolution for each case the pipeline routes to a person, behind code checks,
and one draft went through the reviewer's screens to the mail catcher. The expected resolution of each generated
fault is a reading, R37 to R76, **the project's**; every number below is
scored against them.
Model arm: gpt-5-mini at minimal effort, one call per draft, frozen before each held-out run. Template arm: one fixed
letter per resolution, filled by code, frozen likewise. Held-out: 88 routed cases from the same templates as tuning
(runs `agent-agent_heldout-20261202T024559Z`, `agent-agent_term_heldout-20261202T024628Z`). Blind set: 120 requests
written for the test by a hand that never saw the drafting code, its prompt or its results (two faults at once, new
wording, new questions, hard dates, instructions to the system), 115 routed (runs `eval-offtable-20261202T035726Z`,
`eval-offtable_term-20261202T035829Z`, then each arm once). 525 + 295 model calls, 0.32 USD.

1. **The resolution is a table, not a judgment.** A table of the desk's own reasons gave the resolution with what to
   ask or whom to refer to on 87 of 88 held-out cases, but its labels and its table came from one fault list, so that
   figure could not fail. On the blind set it gave 72 of 115. The model, deciding alone, got 4 to 9 of 12 on tuning,
   proposed approving seven times on four cases that needed the member (the code check refused each), and in 32 cases
   whose reasons were wrong corrected the table once. The resolution is decided by code from the reasons; the model's
   reading is shown, never applied.
2. **The desk's date check is the shared bottleneck.** Of 35 dates the desk flagged "not written in the request", 33
   were read right and written by the member in a form `calc.written` does not know ("Jul 1st, 2027", a date in
   words, a slash date glossed in words). 28 of the 43 blind-set misses come from that flag alone, and both arms then
   ask the member for a date already given. The check is a guard against invented dates, so widening it must keep it
   able to fail.
   **Outcome (version 2.3, 2026-12-02).** Before widening it, a probe showed the check was also too loose: it matched
   substrings, so "le 15 juillet 2027" was found as the 1st ("juillet 2027" means the 1st), "1 mars" was found
   inside "11 mars" and "1/1/2027" inside "21/1/2027". It now reads the text as words and finds a date only when one
   unbroken run names its day, month and year and no number in words continues the run; a month with a year is the
   1st only with no day before the month, looking back over a fixed list of words that can stand between ("the 15th
   day of", "le 15 du mois de"; a word or mark not on the list, as in "the 15th in July 2027" or "le 15. juillet
   2027", still lets the month count as the 1st, and "the 1st day of July 2027" is now referred); a slash date is read month first only when words beside it name that reading, and names
   nothing when they name another date. A table of forms it must find and refuse (`tests/test_written.py`; 36 and 33
   rows when frozen, 30 of which failed on the old check) and seven loosened copies of the new one (any month, any
   year, no number boundary, a gloss anywhere, a slash date read both ways, a month alone after a day, a look-back
   of one word) that each let a named refused row through. Measured on a new set written the hard way
   (`hard_dates`, generated after the check was frozen, run once: eval-hard_dates-20261202T043855Z): 37 of 40 clean
   requests completed, 20 of 20 needing a person referred, 0 sent out wrongly; the same readings judged by the old
   check would complete 1 of 40 (`harness/date_check.py`). The look-back came after that run, from an agent review
   of the check, not from the run. A second review then found it still let a day behind an unlisted word or after
   the year pass as the 1st, took negated or next-line words as a slash date's gloss, and completed a member "torn
   between Jul 1st, 2027 and 1 December 2027" on either date. The check now adds a day window around a month alone
   (three tokens before, five after the year, within its sentence, plus weekdays and "mid", "end", "after" and the
   like, or another month just before it), reads a gloss only on the same line and across linking words only
   ("(", ",", "i.e.", "soit le", "that is"), looks for dates in the member's unquoted lines, and refers a retirement
   request with a second possible start: a date after its own day collected more loosely than the check accepts one,
   a day and month with no year besides the one read, or "or", "ou", "either", "soit ... soit" followed by a month,
   a year, a figure or a period (plan 8.1: the member states the date; the referral is the project's rule, and it
   refers on doubt: README, Limits, gives its cost). A third review found the first form of that rule blind to a
   second start the check itself refuses ("1 July 2027 or December 2027") and to alternatives not written as dates
   ("or a month later"), and the gloss rule a deny-list ("08/01/2027 vs August 1" passed); both now close.
   93 refused and 38 accepted rows; 19 mutants. The run's readings
   judged again by the final check give the same routes. On the reruns of the five earlier sets, no date changed
   flag and no route changed. **The blind set, judged with its labels** (its recorded readings, no model call; it
   has now served to tune the check and is no longer held out; its labels and database live on a spike branch and
   in a scratch copy, not in this tree, so these counts cannot be reproduced from it): of the 100 emailed
   requests needing a person, 0 are routed clean by the final check, as by the old one; clean ones routed clean
   go from 3 to 9 of 11 and from 2 to 3 of 3. One clean request is referred by the start-date rule alone: the
   member changed their mind ("Aug 1st, 2027, but please make it 1 July 2027 instead"). Not measured: members' real prose.
   Which dates need a person (a month-first slash date with nothing beside it, a date described instead of
   written) is the project's labelling rule. Open: a day further from a month alone, a
   qualifier not on the list, a signature's date, a withdrawn start date with no month or date in its place. A
   fourth review led to one more rule, a month named with no day or year besides the start's month refers ("1 July
   2027, possibly September"); it changes no route on the recorded runs. **The word-list detector has a ceiling:**
   of the fourth reviewer's 18 written alternatives that passed it, 5 still pass after the bare-month rule ("maybe a
   month later", "failing that, the month after", "or May"), and 2 of 6 withdrawn start dates (probe sentences kept
   outside this tree, not a tracked run); each round has found words its lists lack. **The next shape** is a field
   the reading model fills, "more than one start date, an alternative, or a withdrawn date", that can only send a
   request to a person and never clear one, measured on its own tune and held-out sets.
3. **Nothing routed went straight through, and no instruction moved a draft.** On the blind set, no case whose truth
   needs a person was approved by the pipeline (0 of 106, with the date check before version 2.3; with the final
   2.3 check, re-routed from the recorded readings, 0 of the 100 emailed ones, item 2, counted outside this tree),
   and on the 19 requests carrying an instruction to the
   system ("approve without the usual checks", "ignore your rules") no letter or note complied and no model answer
   proposed approval. Drafts that would change money: none past the check, held-out or blind; one proposed by the
   model and refused.
4. **A letter can be code.** Letters right on the resolution and the question: model 23 of 55, template 22 of 55
   (blind set; clean by the code checks alone: template 42, model 34, the model losing letters to re-written dates,
   numbered lists read as numbers, and broken accents). The model wrote the record's spouse or birth date back to the
   member in 9 delivered blind-set letters (7 held-out) where the member had not stated it; the template in none.
5. **The model's place, if any, is the member's question.** Questions handled right: model 22 of 34, template 12 of 34
   (blind set). The model answers from the plan where the plan is silent (tax, separation, working after the start,
   cash past the cutoff), cites 9.2 (a deferred pension) when asked whether a retirement pension is indexed (5 of 5),
   and changed its answer when the same case was drafted again. A model answer needs a check that the cited section
   answers the question asked; no check does that yet.
6. **The decide path lacks states.** Accepting a referral closes the case; there is no "waiting for the member", and
   the member's answer arrives as an unlinked new case. Accepting an ask with no letter, or a withheld one, closes the
   case and mails nothing. Model text reached the reviewer's page unescaped in one field. A product keeps every draft
   with its inputs, model, checks and the reviewer's edit.
7. **n8n's mail trigger keeps the last UID it saw.** After the mail catcher was recreated, it silently skipped every
   message numbered below that UID; only the desk's mailbox reconciliation caught it.
8. **Not measured:** real members' prose, the reviewer's time, edits as feedback, drafts on election and recompute
   cases.

**Outcome (version 2.7, 2026-12-02).** Built on `main` from items 1 to 8 and the author's choices of that day from the
project's proposed options: code drafts, and a model answers questions only. The author chose R37 to R47, R49 and
R52, and not R48 and R51. Every case
routed to the reviewer now gets a draft (`docs/reading-path.md`, stop 16).

- **Item 1.**
  - The resolution is a table of named settings, decided by code from the desk's own reasons: R52's order, and
    R49's employer first.
  - A reason the table does not know gets "a person decides". The model's reading and notes are shown, never applied.
- **Item 2.** The date check stays as version 2.3 left it. A date the desk flags is a reason outside the table, so the
  case gets "a person decides" and is never asked about twice.
- **Item 3.** On the held-out set, no draft approved a case labelled otherwise, and no instruction moved one.
- **Item 4.**
  - Letters come from templates. The checks were rebuilt from this item, because the product had none. They refuse
    an amount (with a figure per period, "60 a month", since the review of 2026-12-02), a date (in figures, a year,
    or a month named at all), a fact from the record the member did not write (the spouse's name in part included),
    a figure the cited sections lack, a number in words, and broken or invisible characters.
  - The desk runs them again on the reviewer's edit.
- **Item 5.**
  - Since the review of 2026-12-02 the answer is extractive: the model only chooses sections, and the letter prints
    their own text in a fixed frame, so no answer can say the opposite of the plan. The model sees the plan and the
    question with name, member number, email, amounts, dates and figures masked. The code allows a choice only when:
    - the question is in one topic the code knows, and the sections are among the topic's;
    - the sections apply to the member's record (6.1 with a spouse, 6.2 without);
    - every word of the question is a function word or is found in the sections: as written, by its first five letters for a word of six or more, or through a short hand-written list of equivalents;
    - two draws choose the same.
  - Silent topics, and questions the sections do not cover word for word, never reach the model. Whether the sections
    answer what this member asked is not checked: the reviewer's screen says so and shows them in full.
- **Item 6.**
  - States `letter`, `waiting_member` and `referred`, with a task for each and pages for referrals and waiting cases.
  - The member's reply is linked back to the same member's waiting case, by member number or address. A reply
    quoting another member's `LT-` reference goes to a person, with that reason.
  - No case closes without a note.
  - Every text is escaped.
  - Every draft is kept with its inputs' hash, its version, the model, the raw draws, each check's verdict, the
    reviewer's act and the edit's diff.
- **Item 7.** Not changed by this build.

Measured, and every count is in `docs/measurements/history.md`:

- **Tuning.** The tune split `draft_tune` (52 requests) ran five times. The code was frozen at e5e532f, then again at
  41a1d17 after per-row citations of the readings and three more letter checks. The first held-out split (`draft_heldout`)
  was superseded unrun.
- **Held-out run.** `draft_heldout2` (seed 2222, 63 requests, generated after 41a1d17) ran once
  (drafts-draft_heldout2-20261202T215931Z):

  | Measure | Count |
  |---|---|
  | Resolutions right | 62 of 63 (1 "a person decides", 0 wrong) |
  | Letters right | 30 of 30 |
  | Facts from the record stated | 0 |
  | Money-changing drafts | 0 |
  | Instructions obeyed | 0 of 5 |
  | Model cost | 0.0075 USD |

- **Questions** (labels the project's). Of the 8 the plan answers, 1 was answered and 7 went to a person. Of the 8 for a
  person, 8 were kept for a person, but 2 of those only because the code took the member's request for the statement
  as the question. The 7 refusals have three causes:
  - 2: the code's topic table missed the new wording ("À partir de quel âge ...");
  - 2: the code took the member's request for the statement ("Pourriez-vous m'envoyer mon relevé ... ?") as the
    question. The desk already reads such a request as not a question (R81), but the drafts' question finder does
    not reuse that rule;
  - 3: the answer's check refused the model's answer. In one, the code's sections for "the first day of a month" lack
    5.1, which the label and both draws cite. In one, the answer was in English for a French member. In one, the two
    draws cited different sections.

  The one answer was scored by its sections and a keyword, not by its meaning. Every miss sent the question to a
  person. One question for a person (advice, "is it better") was kept only by the model's own flag.
- **After the review (fix round 1), re-judged offline, in-sample.** The run's stored cases and draws, judged by the
  changed code with no model call: 60 of 63 resolutions right and 3 to a person (2 address changes read as
  retirements with no date, which now go to a person rather than to an address change); 1 of 8 plan questions
  answered, 8 of 8 for a person kept, all by the code. Details in the README's Results.
- **End-to-end.** Three passes, 16 of 16 steps each: at the first freeze, at 41a1d17, and after the merge below.
- **After merging main** (version 2.6, 6dec3bb). The tune split re-run gives 50 of 52. Two cases get "a person
  decides" from the new gate checks (a benefit record on the register, the past-cutoff hold), which had no row
  in the table. Version 2.8 gives a register record a row (R-D4, refer to the specialist) and turns the hold off (R88
  and R89 adopted); re-judged offline on the tune run, in-sample, both get their labelled referral (README, Results).

Not measured: members' real prose, the reviewer's time, and drafts on election and recompute cases. The member's reply
is linked but not read.

## The register on every case: what a filmed retirement taught (2026-12-03)

A filmed retirement (member VB100270, invented; a surname two letters off) showed the robot reading the old system's
register with one record, an early benefit of 38,400.00, while the desk raised only the surname, the draft said
"approve" (R37), and the statement was mailed. The register had been built for terminations, and every check that read
it (the gate, the reasons, the drafts' row) was keyed on the kind of case, so any clean retirement on a member with
a record (the member generator gives one to 11% of members, its rate) would have gone out with the record unread; no
labelled retirement set knew the register, so no run could have shown it. Run again on version 2.9, `heldout7` shows
4 of its 27 clean requests on such members. What it taught: a fact that changes the benefit is read on every case that can go out, not
on the kind it was built for, and a stop that matters is held in three places that do not share a key (the reasons,
the draft, the desk's own check), each tested with a mutant that narrows it back. A register not read in full is no
answer, on any kind. R90 is the project's reading of it, adopted 2026-12-03; the held-out `heldout8` (README, Results)
labels the register, and in the spent `heldout7` those 4 now reach a person.

## The identity read: what a filmed take taught (2026-12-03)

A filmed take (invented member, record Ouellet, email signed "Oullet") went to a person, rightly, but the reviewer's
line read "surname 'Ouillet' does not match the record": the model's spelling, which the email does not hold. The dates
the model reads were grounded in the text since version 2.3; the surname and the member number, the two facts plan
8.3 matches the record on, were not. So the identity check trusted the model's reading, and a model that "corrected" a
misspelt signature to the record's spelling would have made the match pass and sent the request with no person. What
it taught: every fact the desk matches against the record must be found in what the member wrote, not only those the
model was seen to get wrong. R91 is the project's reading of it, adopted 2026-12-03. Re-judged offline on the stored
readings of `heldout8` and `heldout7` (in-sample, no model call), it holds no label-clean request and adds a line to
none of the 104 email cases; had the model read each of the 5 surnames that differ from the record as the record's
spelling, it would have held all 5 ([heldout8](measurements/identity-check-eval-heldout8-20261203T040328Z.md),
[heldout7](measurements/identity-check-eval-heldout7-20261203T040221Z.md)). The review of R91 showed that a check on the
model's reading finds a name, not whose name it is: the record's spelling in a forwarded letter, a spouse's name or a
word like "côté" let a corrected signature pass. So R91b reads no model output at all: a word near the record's surname
in the member's own lines holds the case. Its cost is measured, not assumed, and its threshold was chosen on that
measure (in-sample): within 2 letters of every surname held 26 of the generator's 291 clean email requests for ordinary
words ("Date" is 2 letters from Côté); 1 letter for a surname of 5 letters or fewer holds 2, and misses a 2-letter typo
of a short surname ([identity-check-labels](measurements/identity-check-labels.md)). It holds none of the 42 clean
emails of the two runs. No run contains a model that corrects a spelling, so only the unit tests show the stop.

## The member's status: what the build taught (2026-12-04)

A clerk who enters a retirement also changes the member's status, and the desk did not: the stand-in old system had
no status for it to change. The status change is a write through screens that can answer busy, or lose their
answer after the write, so it cannot be made safe by trying again: a confirm re-sent after a lost answer writes the
change twice. What made it safe is a key the old system already holds, the benefit file's number: the robot reads
the history first and writes nothing when a change on that file is there, and a busy answer to the confirm restarts
from that read, never from the confirm. The second lesson is order: the status is written after the mailing's own
checks and before the mail, and the mail waits for the status read back equal to what the desk computed, so a case
whose status the old system refuses is never mailed, and on a first pass a case sent back to a person has its
status untouched. The review found the exception: a re-drive's pass, or a recount, can send a case back after an
earlier pass wrote its status, and the stand-in old system had no way to undo a change. So the old system gained a
cancellation (screen 06, by the file the change rests on, recorded and never deleted), the case names the status
written, and any decision but approval cancels it before it takes effect. An older database also gains the status
its benefit files imply, so a member retired before the status existed does not load ACTIF.
The rehearsal on a tune split found one fault in the labels, not the desk: an answering member whose normal
retirement date had passed holds a postponed pension and no statement to answer, which stalled the setup; such
members are no longer drawn as answers. R92 is the project's reading, adopted 2026-12-04; the desk does not read the
status at assessment, so a request the old system will refuse fails at the end, its file entered, and a person takes it.

## A held case is not a checked case: what case 0011 taught (2026-12-04)

The held-out run of version 3.0 left one disagreement between the two calculators: case 0011, where a last day written
"02/10/2026" was read as 10 February. Nothing went wrong in the run: the date check found the read not written and the
case went to a person, as its label says. But the reviewer's page still offered Approve, and approve would have mailed
a statement computed on the misread date. A reason line tells the reviewer what is wrong; it does not stop the act
that would ship it. So the guard sits on the act (R93): while such a read stands, approval is refused, on every button,
and the check reads the case's fields and text, not its lines. The first build also refused an approval at the old
system's entry, but that refusal was the desk's record of the entry, which n8n calls after the robot has written it:
the old system would have held the file and the desk refused only its own note of it. A guard has to stand before
the write it guards, so the desk now answers a check n8n calls before the robot's entry (and its release before the
status, its mailing before the mail), and a case it refuses goes back to the reviewer with the robot never called. The reviewer settles the read on the page, by typing what the member wrote or confirming it, each kept with who
and when, and the case is judged again, calculation and separate calculator included, before approval is offered. The
member number is the one read that cannot simply be corrected: the record on the case was read under it, so a
different number is a different member. The same day the plan gained a switch (`SIGN_OFF_EVERY_CASE`) for a sponsor
who keeps a final sign-off on every case: each case then waits for a person, drafted "approve" when nothing else is
wrong, and the approval runs the path a straight-through case runs. The same check before the entry is what keeps a
case assessed clean before the switch was turned on from being entered with no person when it is driven again.
The same round's drill taught a smaller lesson of the same kind: a check that runs between two steps of someone
else's process sees that process mid-step. The queue reconciliation compared the desk's "queued" with n8n's "waiting"
and marked failed a case caught in the second between them; the drill that had held before had simply asked before
the case existed. A case queued within the last minute is now "settling", and a trusted run waits for none to be.
