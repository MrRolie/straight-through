# Every run, in order

Each run's page and JSON file are in this folder. The reason each run led to the next is in `docs/prompt-log.md`.
The README shows only the current runs. The project was built and measured over three days, 2026-11-25 to
2026-11-27, so many runs are minutes apart.

## Terms used here

- **Run id:** `eval-<split>-<time>`, where the time is when the harness run started, in UTC. A run of 60 requests
  takes about a minute, so runs on one stack can be a minute apart.
- **Split:** a labelled set of requests generated from one seed. A held-out split is never used to change the
  reading prompt. A split whose results led to any change is retired.
- **Separate calculator:** the code in `verify/`. The run pages call it "the oracle".
- **Trusted run:** every reconciliation passed and no case was lost, failed or stalled.
- **Rescore:** the same recorded cases scored again by a later harness, with no request sent.
- **Rerun:** the same split sent again to a later version. It is not a new held-out measurement.
- **"Same author"** on the run pages: the worked-example calculator (`tools/termination_examples.py`) was written
  by the same agent sessions as the desk, so its agreement is a regression check, not evidence.

## Retirement runs

| Run | Requests | Straight-through | To review (needed) | Needed review, went clean | Amounts vs calculator | Cost USD |
|---|---|---|---|---|---|---|
| [tune 204150Z](eval-tune-20261125T204150Z.md) | 6 | 2 | 4 (4) | 0 | 4 on the desk's inputs, older harness: 2 one month apart, 0 other | 0.000361 |
| [heldout 204545Z](eval-heldout-20261125T204545Z.md) | 60 | 30 | 30 (30) | 1 | 51 on the desk's inputs, older harness: 17 one month apart, 0 other | 0.003256 |
| [heldout2 204754Z](eval-heldout2-20261125T204754Z.md) | 60 | 26 | 34 (34) | 1 (a labelling error) | 52 on the desk's inputs, older harness: 17 one month apart, 0 other | 0.003568 |
| [heldout2 204928Z](eval-heldout2-20261125T204928Z.md) | 54, email | 22 | 32 (32) | 0 | 14 match, 8 one month apart | 0.003390 |
| [heldout2 210009Z](eval-heldout2-20261125T210009Z.md) | 54, email | 22 | 32 (32) | 0 | 46 on the desk's inputs, older harness: 15 one month apart, 0 other | 0.003410 |
| [heldout3 213307Z](eval-heldout3-20261125T213307Z.md) | 60: 50 email, 10 form | 23 | 37 (37) | 1 | 16 match, 6 one month apart | 0.003357 |
| [heldout4 213843Z](eval-heldout4-20261125T213843Z.md) | 60: 51 email, 9 form | 31 | 29 (28) | 0 | 22 match, 10 one month apart | 0.003327 |
| [heldout5 215536Z](eval-heldout5-20261125T215536Z.md) | 60: 52 email, 8 form | 26 | 34 (34) | 0 | 26 match | 0.003262 |
| [heldout6 220228Z](eval-heldout6-20261125T220228Z.md) | 60: 53 email, 7 form | 22 | 38 (38) | 0 | 22 match | 0.003521 |
| [heldout7 224005Z](eval-heldout7-20261125T224005Z.md) | 60: 50 email, 10 form | 27 | 33 (33) | 0 | 27 match | 0.003412 |
| [heldout7 023826Z](eval-heldout7-20261126T023826Z.md), version 1.2 | 60: 50 email, 10 form | 27 | 33 (33) | 0 | 27 match | 0.003634 |
| [heldout7 022435Z](eval-heldout7-20261127T022435Z.md), rerun after the rules change | 60: 50 email, 10 form | 27 | 33 (33) | 0 | 27 match | 0.003637 |
| [heldout7 190508Z](eval-heldout7-20261127T190508Z.md), reproduction from a fresh clone at f863fc6 | 60: 50 email, 10 form | 27 | 33 (33) | 0 | 27 match | 0.003628 |
| [heldout7 043638Z](eval-heldout7-20261202T043638Z.md), version 2.3 (the date check widened), on a new stack | 60: 50 email, 10 form | 27 | 33 (33) | 0 | 27 match | 0.003653 |
| [hard_dates 043855Z](eval-hard_dates-20261202T043855Z.md), version 2.3, a new set of hard-written dates, run once, after heldout7 and term_heldout2 on the same stack; not trusted: one legal check could not run (below) | 60, email | 37 | 23 (20) | 0 | 37 match | 0.003977 |
| [heldout7 051631Z](eval-heldout7-20261202T051631Z.md), version 2.4 (plan 9.12 as amended), a regression | 60: 50 email, 10 form | 27 | 33 (33) | 0 | 27 match | 0.003661 |
| [heldout7 083602Z](eval-heldout7-20261202T083602Z.md), version 2.5 (R81 as amended: a request for the statement alone is not a question), a regression, after term_ask on the same stack (disjoint members); the prompt unchanged, the rule cleared no reading here: same route and question reasons as 051631Z on 60 of 60 | 60: 50 email, 10 form | 27 | 33 (33) | 0 | 27 match | 0.003664 |
| [heldout7 040221Z](eval-heldout7-20261203T040221Z.md), version 2.9 (R90: every case reads the register), a regression on a fresh stack; its labels predate the register: the 4 clean ones on a member with a record (0014, 0026, 0033, 0054) went to the reviewer, 9 of 9 such requests reached a person | 60: 50 email, 10 form | 23 | 37 (33) | 0 | 27 match | 0.003630 |
| [heldout8 040328Z](eval-heldout8-20261203T040328Z.md), version 2.9, a new set (seed 2929, members 2401-2800) labelled with the register, generated after the freeze (599dbfa), run once, after heldout7 040221Z on the same stack (disjoint members); 13 of 13 requests on a member with a record to the reviewer | 60: 54 email, 6 form | 23 | 37 (37) | 0 | 23 match | 0.003626 |

How to read the table:

- **The amounts column changed method.** The four runs marked "desk's inputs, older harness" compared every case
  that had a calculation, feeding the calculator the desk's own retirement date and the member as the desk read
  it. From 204928Z on, the harness feeds it the label's member and start date and compares clean cases only. The
  two kinds of count are not comparable.
- **heldout 204545Z** missed one case: the model rewrote a stated 15 July as 1 July. That led to the date
  grounding check (every date the model reads must be written in the request), and the split was retired.
- **heldout2 204754Z**'s miss was the generator's fault: a surname "typo" that changed nothing.
- **heldout2 204928Z** stalled on a duplicate form. Its report was written afterwards from its recorded cases,
  and the harness was changed to skip a form already submitted.
- **The queue reconciliation failed** on heldout 204545Z, heldout2 204754Z and heldout2 210009Z, and the harness
  did not yet report it. The cause was one n8n run left waiting by a fault that let two passes work one case at
  once. The agent session developing the desk cancelled that run by hand. 204928Z's report, written afterwards,
  shows the reconciliation passing.
- **heldout3** missed a question in a form's comment box. That led to the rule that a question mark in the
  member's text sends the case to review, and the split was retired.
- **The "one month apart" amounts** were the open question on plan 5.3, the early-retirement reduction. The author
  decided for complete months. Recomputed offline with that decision, heldout4's 10 became matches. That
  recompute is recorded in `docs/prompt-log.md`, not as a tracked run.
- **heldout5** came before the calculator had legal checks. Comparing the two on its members found a rounding
  fault in a desk change before that change was measured, so heldout5 was retired.
- **heldout7** is the first set whose members (201 to 300) no earlier split used. Its labels were generated on
  2026-11-25 and have not changed since. It was run four times:
  - on version 1.1, from an empty stack;
  - on version 1.2, on a stack that was not empty;
  - on version 1.3, after the author's rules change of 2026-11-26, on a stack started empty, after `term_heldout2`;
  - from a fresh clone of commit f863fc6, through the README's commands, on a new stack, after `term_heldout2`.
    It named a separate secrets folder and an existing copy of the workbook (so the fetch was not exercised), with
    the images already present. The run pages carry no note saying so, because the README's commands pass none.

  No change came from its results, so it is still held out on the reading prompt; the rules change came from an
  agent review and the author's decisions. Its routes and amounts were the same in all four runs. Its reading
  errors varied:

  | Run | Dates of birth | Language | Last days invented |
  |---|---|---|---|
  | version 1.1 | 0 / 60 | 8 / 60 | not scored |
  | version 1.2 | 1 / 60 | 9 / 60 | 3 |
  | version 1.3 | 0 / 60 | 6 / 60 | 2 |
  | reproduction | 0 / 60 | 3 / 60 | 2 |

  Three of its requests are terminations that say only "leaving at the end of the month" (requests 0017, 0040 and
  0060). The model invented a last day for all three in the version 1.2 run (2024-11-30), for 0040 and 0060 in the
  version 1.3 run (2026-11-30), and for 0017 and 0040 in the reproduction (2022-11-30 and 2024-11-30). The date
  grounding check flagged every invented date, and those cases went to review.

- **Version 2.3 (2026-12-02)** widened the desk's date check (`calc.written`): dates in words, abbreviated months,
  ordinal suffixes, a slash date glossed in words; and a month with a year counts as its first day only when no day
  stands right before it (widened after the hard_dates run: see below). Every split the README cites was run again on it (heldout7, term_heldout2 and the three election
  sets). On each run's recorded readings, the earlier check and the new one flag the same dates (0 of 325 dates
  read in the emails changed flag; `harness/date_check.py`, one `date-check-<run id>` page per run), so every
  difference from the earlier runs is the model's. heldout7's routes and amounts
  are the same as in its four earlier runs.
- **hard_dates** (seed 1616, members 1 to 200) was generated after the new check was frozen, with the generator's
  own words for numbers and months, and run once. Its 3 clean requests sent to review are glossed slash dates
  ("10/01/2027, soit le 1er octobre") that the model read day first, against the gloss; the check refused each date.
  Its page says not trusted because the s. 72 check could not run on one case: the model turned "the first of the
  month after I turn 62" into 2026-01-01, before any published bond yields; the case went to review on two other
  reasons. On the same recorded readings, the earlier check would have completed 1 of the 40 clean requests (it
  would have flagged 96 of the 118 dates read, 92 of them read right); the new one completes 37 and flags 8 (1 read
  right: an unglossed 08/01/2027, refused by design because a reader cannot tell 1 August from 8 January):
  [date-check-eval-hard_dates-20261202T043855Z](date-check-eval-hard_dates-20261202T043855Z.md).
- **After the hard_dates run**, an agent review of the check (not the run's results) found that a month with a year
  still counted as the 1st when words stood between a day and the month ("the 15th day of July 2027", "le 15 du
  mois de juillet 2027", "le 15ème juillet 2027"). The check now looks back over such words. A second review found
  that the look-back still missed a day behind an unlisted word or after the year ("the 15th in July 2027", "July
  2027, on the 15th"), that words beside a slash date counted as its meaning when negated or on another line, and
  that a request naming two possible start dates went through on either. The check now also refuses a month alone
  with another day within three tokens before it or five after its year in its sentence, another month, a weekday, "mid",
  "end", "after" just before it; reads a gloss only on the same line and across linking words only; refers a
  retirement request with a second possible start date (collected loosely, yearless days included) or an
  alternative beside it ("or a month later") or a month named with no day or year besides the start's (plan
  8.1); and looks for dates in the lines the member did not quote. The `date-check-` pages judge every run with the final check: no
  recorded route changes; hard_dates flags 8 of 118 dates and completes 37 of 40 clean requests, as recorded.

The broken-plan run on heldout7's 27 clean members and dates changes plan 5.3 on both the desk and the separate
calculator at once. It ran on version 1.1
([mutated-heldout7-20261125T224054Z](mutated-heldout7-20261125T224054Z.md)) and again in the reproduction at
f863fc6 ([mutated-heldout7-20261127T190641Z](mutated-heldout7-20261127T190641Z.md)), with the same result:

| Plan 5.3 changed to | Check that failed | Cases where both sides failed | Agreement on both checks |
|---|---|---|---|
| no reduction | s. 8503 | 5 | 27 of 27 |
| 1% a month | s. 72 | 5 | 27 of 27 |

## Termination runs

| Run | Requests | Terminations | Against the separate calculator | Cost USD |
|---|---|---|---|---|
| [term_tune 022737Z](eval-term_tune-20261126T022737Z.md), version 1.2 | 40: 35 email, 5 form | 31 | tuning split; led to no prompt change | 0.002438 |
| [term_heldout 023148Z](eval-term_heldout-20261126T023148Z.md), version 1.2 | 60: 52 email, 8 form | 43 | 43 of 43 agree; 15 valued; for the 28 past the cutoff the calculator then compared only the transfer right | 0.003626 |
| [term_heldout 025201Z](eval-term_heldout-20261126T025201Z.md), second run | 52, email (forms skipped as already submitted) | 35 | due date 34 of 35; 33 of 35 agree on every field (2 model misreadings, both sent to review); its 6 clean retirements went to review as possible duplicates of the first run's sent cases on the same stack | 0.003597 |
| [term_heldout2 032542Z](eval-term_heldout2-20261126T032542Z.md), version 1.3 | 60: 46 email, 14 form | 49 | 49 of 49 agree; 2,176 start options (counted by its rescore) | 0.003138 |
| [term_heldout2 022332Z](eval-term_heldout2-20261127T022332Z.md), rerun after the rules change | 60: 46 email, 14 form | 49 | 49 of 49 agree; 2,100 start options, every one after the day received | 0.003136 |
| [term_heldout2 190408Z](eval-term_heldout2-20261127T190408Z.md), reproduction from a fresh clone at f863fc6 | 60: 46 email, 14 form | 49 | 49 of 49 agree; 2,100 start options | 0.003164 |
| [term_heldout2 043736Z](eval-term_heldout2-20261202T043736Z.md), version 2.3, after heldout7 on the same new stack | 60: 46 email, 14 form | 49 | 48 of 49 agree; 2,061 start options (sent on 2026-12-01: fewer than 2,100, as the README's "Over time" says); the other, 0039, was read as a retirement and went to review with no termination drafted | 0.003247 |
| [term_tune 051253Z](eval-term_tune-20261202T051253Z.md), version 2.4 (plan 9.12 as amended), scored by the amended rule from its truth fields: tune | 40: 35 email, 5 form | 31 | 31 of 31 agree; 0 of 29 needing a person sent with no reviewer; 0 of 2 clean sent (both "the member asks") | 0.002458 |
| [term_heldout 051414Z](eval-term_heldout-20261202T051414Z.md), version 2.4, tune for the amended rule | 60: 52 email, 8 form | 43 | 0 of 38 needing a person sent; 3 of 5 clean sent, each equal to the calculator on every printed figure | 0.003608 |
| [term_heldout2 051519Z](eval-term_heldout2-20261202T051519Z.md), version 2.4, tune for the amended rule | 60: 46 email, 14 form | 49 | 0 of 46 needing a person sent; 3 of 3 clean sent, each equal on every printed figure | 0.003178 |
| [term_heldout3 052542Z](eval-term_heldout3-20261202T052542Z.md), version 2.4, a new set (seed 1717, members 501-800) generated after the freeze commit 12fcafd, held out, run once | 60: 48 email, 12 form | 60 | **0 of 47** needing a person sent; 8 of 13 clean sent (5 "the member asks"), each equal on every printed figure; 58 of 60 agree on the label's inputs (2 misread dates, both to review) | 0.003283 |
| [term_heldout2 074003Z](eval-term_heldout2-20261202T074003Z.md), the final version 2.4 desk (commit 70f0544: ten confirmations, the statement read back), on a fresh desk database; a spent set, tune | 60: 46 email, 14 form | 49 | 0 of 46 needing a person sent; 3 of 3 clean sent, each read back and equal on all 35 figures; NOT TRUSTED: one request needing a person failed visibly on the old system's simulated "busy" | 0.003206 |
| [term_heldout2 074708Z](eval-term_heldout2-20261202T074708Z.md), the same final desk, run again (the only rerun, after 074003Z was not trusted), on another fresh desk database; tune | 60: 46 email, 14 form | 49 | 0 of 46 needing a person sent; 3 of 3 clean sent, each read back and equal on all 35 figures; trusted | 0.003186 |
| [term_ask 083338Z](eval-term_ask-20261202T083338Z.md), version 2.5 (R81 as amended, frozen at b9be2fb), a new set (seed 1818, members 801-1600, a new pool) generated after the freeze, held out, run once on a fresh stack; before and after from its recorded readings in [r81-check-eval-term_ask-20261202T083338Z](r81-check-eval-term_ask-20261202T083338Z.md) | 60: 56 email, 4 form | 60 | **0 of 28** needing a person sent (28 real questions, 22 without a "?", each stopped by the question check); 22 of 32 clean sent (17 by the desk before the change), each equal on every printed figure; the 10 held back: a reading not cleared alone 3, with another stop 3, a note alone 1, a misread date 3. Re-judged with the stricter rule (member's own words, an allow-list; after the run, no model call, in-sample): 7 of 8 readings still cleared, the same 22 sent, 0 needing a person sent | 0.004172 |
| [term_heldout3 192904Z](eval-term_heldout3-20261202T192904Z.md), version 2.6 (the author's rulings of 2026-12-02), a spent set run again on a new stack (st-v26) and scored by today's rule from its truth fields (`--truth-now`): tune | 60: 48 email, 12 form | 60 | **0 of 35** needing a person sent; 18 of 25 clean sent (8 by 052542Z's desk on the same truth: 3 more past the cutoff, 6 held there by the s. 8517 reason, 4 by "send me my statement" read as a question; 3 held this time by a model note); 59 of 60 agree on the label's inputs (0048, to review, as in 052542Z) | 0.003321 |
| [term_ask 193143Z, rescored](eval-term_ask-20261202T193143Z-rescored-truth-now.md), version 2.6, a spent set run again, same stack; its own scoring stopped on a harness fault (`--truth-now` did not map term_ask's kinds; fixed), so this rescore of the same run, no model call, is its report; tune | 60: 56 email, 4 form | 60 | **0 of 31** needing a person sent (083338Z's desk sent 3, each with a register record it could not see); 17 of 29 clean sent (19 by 083338Z's desk on the same truth: the model's question or note held 3 this time, 1 the other way); 59 of 60 agree on the label's inputs (0018, to review) | 0.004142 |
| [term_heldout4 194333Z](eval-term_heldout4-20261202T194333Z.md), version 2.6, a new set (seed 1919, members 1601-2400, a new pool) generated after the freeze commit d0adf0f (labels e0d5d39), held out, run once, same stack | 60: 47 email, 13 form | 60 | **0 of 35** needing a person sent (11 of 11 with a register record stopped by the gate's register check); 20 of 25 clean sent (6 of 9 past the cutoff, 14 of 16 with a transfer right), each read back as mailed and equal on every printed figure; the 5 held: a model note alone (R86); 60 of 60 agree on the label's inputs (38 past the cutoff, 2,080 start options) | 0.003329 |
| [r88-hold of term_heldout4 194333Z](r88-hold-eval-term_heldout4-20261202T194333Z.md), the run's own cases assessed again by the desk after fix round 1 (`harness/r88_hold.py`, no model call), with `PAST_CUTOFF_STRAIGHT_THROUGH_R88` on (reproduces every recorded route) and off (in force until the author approves R88 and R89); a re-judge, not a run | 60: 47 email, 13 form | 60 | **0 of 35** needing a person sent both ways; clean sent 20 of 25 on, **14 of 25 off** (the 6 past the cutoff held: 0012, 0013, 0022, 0049, 0055, 0060) | 0 |
| [term_heldout4 203915Z](eval-term_heldout4-20261202T203915Z.md), version 2.6 after fix round 1 (commit 4e2ff10), the desk in force (R88 setting off), a regression on a spent set, fresh desk database: **NOT TRUSTED**, 14 failed: every clean case failed at "Prepare mail" ("invalid syntax": the new register step's n8n expression closed early on "}}"); none mailed | 60: 47 email, 13 form | 60 | 0 of 35 needing a person sent; 0 sent (14 routed clean, all failed before the mail) | 0.003337 |
| [term_heldout4 204215Z](eval-term_heldout4-20261202T204215Z.md), the same desk with the expression fixed, a regression on a spent set, fresh desk database: the desk in force | 60: 47 email, 13 form | 60 | **0 of 35** needing a person sent; 10 of 25 clean sent (the 9 past the cutoff held by the R88 setting, 6 with a transfer right by a model note), each mailed after the register's second read found it unchanged | 0.003291 |

Notes:

- **term_tune's rescore** is marked not trusted. It is the only place the tuning split's one refund case had its
  range compared. That case's refund right agrees with the separate calculator in the offline comparison of the
  pieces (`term-pieces-20261126.md`).
- **The second run of term_heldout** followed two changes not drawn from its results:
  - a deferred pension may not start on the last day of employment, even when that day is the first of a month
    (Reading R11, then the project's and later approved by the author);
  - the label's received day became the day each request was sent, so the s. 113 due date could be compared.

  For R11 the desk took the separate calculator's reading (its T3), so their agreement on that case is not
  independent evidence. On the built boundary case the desk's range moved from 864,879.11 to 1,063,797.85 to the
  calculator's 863,826.37 to 1,063,027.43.
- **term_heldout2 032542Z's report file** was overwritten by a rescore and then restored from the run's printed
  output. They differ only in the elapsed time, the note and one row's label. A rescore now always writes its own
  `-rescored` file.
- **Between the two term_heldout2 runs:**
  - an agent review found that 27 of the 35 drafted statements past the cutoff offered a start date already past
    when the request arrived;
  - the author decided that a pension starts on the first of a month after the request is received (plan 9.3,
    R17);
  - the author decided that only salary paid while a member counts in final average earnings (plan 2.4, R18).

  R18 moved the deferred pension of the 9 members who joined during their final-average-earnings years.
- **term_heldout2 is no longer held out.** After its first run an agent rendered its drafted statements to look at
  them and changed the wording of one line (`docs/prompt-log.md`). Its later runs are reruns of a spent set.
- **The rounding rule's pieces** are compared offline in [term-pieces-20261126](term-pieces-20261126.md) (24 of 24
  valued cases from the two version 1.2 runs) and
  [term-pieces-term_heldout2-20261126](term-pieces-term_heldout2-20261126.md) and
  [term-pieces-term_heldout2-20261127](term-pieces-term_heldout2-20261127.md) (12 of 12 in each run). Those pieces are:
  - the s. 143 first payment and balance;
  - the s. 8517 limit and cash excess;
  - the s. 66 refund right.
- **No reviewer acted** during any termination run; before version 2.4 no termination was entered or sent in a
  run. The drill approves one.
- **Since version 2.4** (plan 9.12 as amended on 2026-12-02) a termination can go out with no reviewer, so the
  four version 2.4 runs of 05:12 to 05:25Z entered and sent 14 terminations between them (`docs/termination.md` section 13). Their
  "Against the separate calculator" column compares every printed figure, and the separate calculator also ran
  inside the desk on every termination, so that comparison tests the inputs and the routing more than the
  arithmetic.
- **Which desk each version 2.4 run measured.** The four runs of 05:12 to 05:25Z (term_tune, term_heldout,
  term_heldout2, term_heldout3) measured the gate's first form, the desk of commit f4bdc2b with seven
  confirmations. After an agent review the gate gained R85, R86 and a wider R82, every figure required, and the
  read-back of the statement as mailed; each only adds a stop, so no case those runs sent to a person could go out
  under the final desk. Re-assessed offline by the final desk's code from that stack's own database (no model
  call; not a run): 0 of the 233 terminations it held changed route, each with the member's other cases as they
  stood at its assessment (with every case the reused stack later held, 3 of the 16 sent would go to a person).
  The final desk ran in the stack on the tune set term_heldout2: 074003Z (not trusted) and, once more, 074708Z
  (trusted), both above. A first attempt at that
  run, on its own fresh database, stopped at its first form when n8n had not yet registered the form's webhook:
  4 emails were read (4 model calls, 0.000267 USD, run id `intake-2026-12-02`) and that stack was torn down.

## Election runs (answers to the termination statement, version 2.2)

`harness/elections.py`. Before the answers, the harness sends each member's termination form and approves it, so the
member holds a sent statement (its own run id, `setup-...`, with 0 model calls in each run); no reviewer acts on the
answers. "Fields right": the answers that quote a reference, read with the election prompt; the others are read with
the request prompt and scored only for the approve control. One stack (st-v22), in this order; the tune runs reuse
the statements of the first.

| Run | Answers | Every field right | Approve control as labelled | Approvable and wrong | Cost USD |
|---|---|---|---|---|---|
| [elect_tune 202103Z](eval-elect_tune-20261201T202103Z.md), the prompt as first written | 30 | 13/23 | 26/28 | 1 | 0.002322 |
| [elect_tune 202319Z](eval-elect_tune-20261201T202319Z.md), after change 1 | 30 | 15/23 | 27/28 | 0 | 0.002501 |
| [elect_tune 202508Z](eval-elect_tune-20261201T202508Z.md), after change 2 | 30 | 19/23 | 28/28 | 0 | 0.002510 |
| [elect_heldout 202604Z](eval-elect_heldout-20261201T202604Z.md), held out, run once | 60 | 32/55 | 58/58 | 0 | 0.005046 |
| [elect_transfer 205403Z](eval-elect_transfer-20261201T205403Z.md), transfers only, held out, run once, on a new stack, with the desk's grounding of the vehicle and acceptance | 60 | 41/60 | 57/60 | 4, each with a grounding reason | 0.005224 |
| [elect_transfer 205403Z, rescored](eval-elect_transfer-20261201T205403Z-rescored.md): a rescore of the same run's recorded readings by the desk at 66cf323 (the grounding a stop, on the member's own words), each answer against the run's database as of its own assessment; not a new held-out result, no model call | 60 | 41/60 | 59/60 | 0 | 0 |
| [elect_ground 214438Z](eval-elect_ground-20261201T214438Z.md), quoted replies, negations and the plan being left, held out, run once, on a new stack, desk at d4cd6ac | 60 | 32/60 | 56/60 | 0 | 0.005313 |
| [elect_ground 214438Z, rescored](eval-elect_ground-20261201T214438Z-rescored.md): a rescore of the same run's recorded readings by the desk at 66cf323 (French no-break spaces in quote headers; negations to the clause start; more quote styles; pasted desk text); not a new held-out result, no model call | 60 | 32/60 | 56/60 | 0 | 0 |
| [elect_heldout 044256Z](eval-elect_heldout-20261202T044256Z.md), version 2.3 (the date check widened), a rerun on a new stack (st-v23) | 60 | 33/55 | 58/58 | 0 | 0.005098 |
| [elect_transfer 044515Z](eval-elect_transfer-20261202T044515Z.md), version 2.3, a rerun, same stack | 60 | 47/60 | 60/60 | 0 | 0.005225 |
| [elect_ground 044631Z](eval-elect_ground-20261202T044631Z.md), version 2.3, a rerun, same stack | 60 | 36/60 | 56/60 | 0 | 0.005348 |
| [elect_heldout 052805Z](eval-elect_heldout-20261202T052805Z.md), version 2.4, a regression of the setup (which now accepts a statement already sent), on a reused stack: NOT TRUSTED, 9 members not set up (each one whose termination form an earlier run on the same stack had submitted; the cause is inferred from that overlap, not read from the stack); a spent set | 51 scored | 30/46 | 50/50 | 0 | 0.004279 |
| [elect_heldout 083710Z](eval-elect_heldout-20261202T083710Z.md), version 2.5 (R81 as amended), a regression, after term_ask and heldout7 on the same stack (disjoint members; 60 of 60 set up); the election prompt and its path unchanged, the rule cleared no reading here. Against 044256Z (the last trusted run): routes the same on 60, 6 answers differ in a question reason or a `has_question` error (the model's own variation; the one labelled a question, 0026, reaches the reviewer in both); 12 of 12 questions reach the reviewer in both | 60 | 35/55 | 58/58 | 0 | 0.005095 |

A first start of the tune run was stopped during its setup, before any answer was sent: four of its members had a
last day on or after their normal retirement date, so no statement could be sent to them. The generator now leaves
such members out, and both splits were made again before any answer went out. That stopped setup's run id also
counts one model call: a probe email of the arrival-date check, registered while it ran. Before elect_ground, one
probe email in wording of its own (run id `probe-quoted-20261201T214426Z`, 1 model call, 0.000081 USD) showed that
">" lines, attribution lines and a forwarded header reach the desk exactly as sent. After it, on a fresh stack, two
form probes (run ids `probe-formdate-20261201T220703Z` and `probe-formdate-20261201T220732Z`, 10 answer forms, 10
model calls, 0.000728 USD) posted a false submission time in every place a submitter controls; the desk recorded
n8n's server time each time (docs/termination.md 12.3).

## Reviewer-draft runs (version 2.7)

Each run sends a split of requests that the labels route to the reviewer, and scores each stored draft against its
label (`harness/drafts.py`). No reviewer acts. The question labels are the project's, and the author has NOT
reviewed them. The model calls of a run made after a reset count under its run id in the cost ledger.

| Run | Split | Code | Result |
|---|---|---|---|
| [drafts-draft_tune-20261202T192734Z](drafts-draft_tune-20261202T192734Z.md) | draft_tune | first draft | 46 of 52 resolutions right, 6 a person decides, 0 wrong; led to R-D3 and two patterns |
| [drafts-draft_tune-20261202T193330Z](drafts-draft_tune-20261202T193330Z.md) | draft_tune | 2e35a7d | 51 of 51 drafted right, 1 failed (an outage of the old system); led to the language check |
| [drafts-draft_tune-20261202T193708Z](drafts-draft_tune-20261202T193708Z.md) | draft_tune | 93bcf7e | 51 of 52; gpt-5-nano's French answers garbled; led to gpt-5-mini for the answer |
| [drafts-draft_tune-20261202T193919Z](drafts-draft_tune-20261202T193919Z.md) | draft_tune | 93bcf7e, answers on gpt-5-mini | 52 of 52; led to the quotes rule and the transfer topic |
| [drafts-draft_tune-20261202T194408Z](drafts-draft_tune-20261202T194408Z.md) | draft_tune | e5e532f (first freeze) | 51 of 52, 1 a person decides; 21 of 21 letters |
| `draft_heldout` (seed 2020) | superseded, never run | | generated after the first freeze. The drafting code then changed (41a1d17: per-row citations, three more letter checks), so it was superseded unrun and is kept as committed |
| [drafts-draft_heldout2-20261202T215931Z](drafts-draft_heldout2-20261202T215931Z.md) | **draft_heldout2** (seed 2222), held out, run once | 41a1d17 (frozen) | 62 of 63 right, 1 a person decides, 0 wrong; 30 of 30 letters; 0 record facts, 0 money-changing, 0 of 5 instructions obeyed; questions: 1 of 8 answerable answered (scored by its sections and a keyword), 8 of 8 for a person kept, 1 of them (0046) only by the model's own flag |
| [drafts-draft_tune-20261202T221527Z](drafts-draft_tune-20261202T221527Z.md) | draft_tune (spent) | after merging main, 6dec3bb | 50 of 52, 2 a person decides (the register and the unapproved past-cutoff reading: no row in the table); a regression, not a held-out result |

End-to-end passes through the reviewer's screens to the mail catcher (`harness/drafts_e2e.py`):
[drafts-e2e-20261202T195111Z](drafts-e2e-20261202T195111Z.json) after the tune runs, at e5e532f;
[drafts-e2e-20261202T220046Z](drafts-e2e-20261202T220046Z.json) after the held-out run, at 41a1d17; and
[drafts-e2e-20261202T224736Z](drafts-e2e-20261202T224736Z.json) after the merge, at f69d81d, on the cases of
[drafts-draft_tune-20261202T224631Z](drafts-draft_tune-20261202T224631Z.md) (a spent split, 50 of 52 as before). All three passed
16 of 16 steps.

After the review of 2026-12-02 (fix round 1) the answer became extractive and a retirement request with no start
date goes to a person. No split was run again: the stored cases and draws of `draft_heldout2` and of the tune run
224631Z were judged again offline by the changed code, in-sample (README, Results). `draft_heldout2` is spent; a new
held-out split would be needed to measure the changed code out of sample. The changed code then ran live once on the
spent tune split, [drafts-draft_tune-20261202T233225Z](drafts-draft_tune-20261202T233225Z.md) (49 of 52, 0 wrong; 6
of 8 plan questions answered with the plan's text), and an end-to-end pass on its cases,
[drafts-e2e-20261202T233330Z](drafts-e2e-20261202T233330Z.json), passed 16 of 16 steps.

## Start time and memory

Measured once, in the reproduction of 2026-11-27 (UTC) from a fresh clone of commit f863fc6, on the machine the
project was built on. These are single observations, not tracked run files.

- **Start time: 63 seconds.** The wall-clock time of `scripts/up.sh`, from the shell's `date +%s` before and after,
  on the first start of the clone. Every image was already on the machine (pulled for earlier stacks), and both
  builds (`services/desk`, `services/bot`) took every step from Docker's build cache, so neither the 5 GB pull nor
  the PyPI installs were timed. The secrets folder was new and the mortality workbook was an existing copy named in
  `CPM_WORKBOOK`, so the fetch was not timed either. The start after the reset, under the same conditions, took 56
  seconds.
- **Memory: about 1,600 MiB idle, at most about 2,570 MiB.** The sum of `docker stats --no-stream` memory use over
  the stack's 12 containers: once right after `up.sh` finished (1,602 MiB), then every few seconds while
  `term_heldout2` and `heldout7` ran, 38 samples, of which the largest was 2,566 MiB. A short peak between samples
  would not be seen.

## Failure drills

| Drill | Stack | Result |
|---|---|---|
| [drill-20261125T214250Z](drill-20261125T214250Z.md) | after heldout4 | every step held; an earlier attempt stopped at the stalled step, and the desk was fixed |
| [drill-20261125T221731Z](drill-20261125T221731Z.md) | after heldout6 | every step held, after two attempts that stopped (see the file) |
| [drill-20261125T224059Z](drill-20261125T224059Z.md) | after heldout7 224005Z, version 1.1 | every step held |
| [drill-20261126T024554Z](drill-20261126T024554Z.md) | version 1.2 | every step held; approved a valued termination, entered as T-000041 |
| [drill-20261126T033409Z](drill-20261126T033409Z.md) | version 1.3 | every step held; approved a case past the cutoff, T-000007 |
| [drill-20261127T022552Z](drill-20261127T022552Z.md) | version 1.3 after the rules change | every step held; approved a case past the cutoff, T-000034 |
| [drill-20261127T190643Z](drill-20261127T190643Z.md) | the reproduction from a fresh clone at f863fc6 | every step held; approved a case past the cutoff, T-000034 |
| [drill-20261202T204352Z](drill-20261202T204352Z.md) | version 2.6 after fix round 1, after term_heldout4 204215Z | every step held; approved a case past the cutoff through the register's second read, T-000075 |
