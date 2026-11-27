# straight-through

A pension plan's administration desk, automated end to end on n8n: retirement requests arrive by email and by a
web form, an AI step reads the free text, the member's record is read from an old administration system through
its screens (it has no API), the request is checked against the plan's rules and the record, the pension is
calculated, the case is entered in the old system through its screens, and a PDF statement is mailed. Anything the
automation cannot settle goes to a reviewer's queue with its reasons. "Straight-through" is the share of requests
that go from arrival to statement with no human touch.

Since version 1.2 the desk also handles a member who leaves employment before retirement (plan section 9): it
checks the stated last day against the old system's employment record, computes the deferred pension and, for a
member with a transfer right, the commuted value as a range at the two ends of the credit-spread band, and drafts
the statement the Act requires (s. 113). Every termination goes to the reviewer, as the plan says (9.12).

**Everything here is invented: the plan, its sponsor, its members and their requests.** The public rules and
figures it applies are real and cited (`docs/data-licences.md`). The calculations illustrate an automation; they
are not actuarial or legal advice. The plan's rules (`plan/plan-text.md`) were approved by the author on 2026-11-25 (`docs/worked-examples.md`);
section 9, termination, on 2026-11-26 (`docs/termination.md`, `docs/termination-examples.md`).

## Run it

Needs Docker with Compose, Python 3, `curl`, `sha256sum` and `ss`, and a file holding your own OpenAI API key on one line.

```
MODEL_KEY_FILE=/path/to/your.key scripts/up.sh
```

Settings live in `.env` (never committed). Copy `.env.example` to `.env` and edit it, or let `up.sh` make it;
either way `up.sh` fills each empty setting with its default and each empty generated value (the n8n owner's
password hash, the task runners' token, `HOST_UID` and `HOST_GID`), and never replaces a value that is set, except
with one set in its environment: a variable on its command line, as `MODEL_KEY_FILE` above, or one exported in your
shell profile, wins and is written into `.env`. `ST_CONFIG`, the folder of generated secrets, is set once: a
different one in the environment is refused, as is a relative one, one inside the checkout, the home folder, or
a folder holding anything but its secrets. Each value must have its setting's shape: a path in printable ASCII
without spaces or quotes, a port number, a project name of `[a-z0-9_-]`, a bind address that is an IPv4 or IPv6
address (not `0.0.0.0` or `::`) or a host name. Anything else is refused, and nothing is written until every
value passes.
`.env` holds only `KEY=value` lines with the keys `.env.example` names, each once. `up.sh` rewrites it as a
regular file, so a symlinked `.env` stops being shared with the file it pointed to.
`.env.example` says what each setting is.

This generates local secrets (in `~/.config/straight-through/`, or `ST_CONFIG`; mode 700), fetches the CIA's
workbook (below) into `data/runtime/sources/cia/`, generates the invented members into
`data/runtime/seed/members.json`, builds and starts the services, loads
the workflows, then runs two checks that can fail: no port listens on all interfaces, and no service but the
gateway can open a connection out (the edge forwarder is the one other container with a route out; see below).
It prints the addresses: the two request forms, the reviewer's screens (sign in as `reviewer` with the generated local
password), the old system's screens, and the n8n editor (owner account with a generated local password).
Everything binds `127.0.0.1` unless you set `BIND_ADDR`. `up.sh` refuses a Compose project name that another
checkout's stack already uses. The cost ledger defaults to `data/costs/ledger.jsonl`, a tracked file that holds
the author's own runs; the gateway's monthly cap counts every row of the current month, so set `COST_LEDGER_DIR`
to a folder of your own to count only your spend.
The reviewer's sign-in is HTTP basic authentication over plain HTTP: fine on loopback or a tailnet address, not
on a shared LAN address without TLS.

**One request by hand.** Take a member from `data/runtime/seed/members.json` (member number, given name, surname,
date of birth, email, spouse): the desk checks the stated facts against the record. Retirement:
`http://127.0.0.1:8866/form/retirement-request`; termination: `http://127.0.0.1:8866/form/termination-request`
A clean retirement goes straight through: the desk's list
(`http://127.0.0.1:8867/`) shows it `sent` with the old system's number, and `http://127.0.0.1:8867/cases/<n>/statement`
shows the statement mailed. Every termination waits in the reviewer's queue, its statement drafted at the same
address. The mail catcher publishes no port: email requests come from the harness (below), which sends them inside
the stack. The forms make no model call.

Then (each harness run makes up to 60 model calls, one per email request, through the gateway):

```
docker compose run --rm tools python -I harness/run.py --split heldout7 --n 60   # measure
docker compose run --rm tools python -I harness/run.py --split term_heldout2 --n 60  # measure terminations
docker compose run --rm tools python -I harness/mutated.py --split heldout7       # legal checks on a broken plan
scripts/drill.sh                                                                  # failure drill
scripts/check-listeners.sh; scripts/check-egress.sh                               # the two checks again
docker compose down                                                               # stop (-v also deletes the data)
```

The harness writes its reports into `docs/measurements/`; the drill prints its steps to the terminal (the drill
reports in `docs/measurements/` were saved from that output) and approves one case in the reviewer's queue. The
desk's and the old system's files sit under `data/runtime/` and survive `docker compose down -v`: move them aside
for an empty start.

## How it is built

- **n8n** (free self-hosted edition, 2.49.6) runs the process: a main process and a worker in queue mode (Redis,
  PostgreSQL), each with an external task runner. Three workflows: intake, process case, error path. The model is
  called with n8n's HTTP Request node through a small gateway; n8n's AI nodes are not used and n8n holds no model
  credential.
- **The gateway** holds the model key (a mounted file), prices every call, keeps the ledger
  (`data/costs/ledger.jsonl`), and refuses a call past 5 USD for a run or 25 USD for a month, or for a model it
  cannot price. Before each call it reserves the call's worst case (the input plus the output limit it sets), so
  calls in flight count against the caps. It prices by the model the answer names; an answer with no usage or
  from a model it cannot price is booked at the worst case and stops every later call until a person looks.
- **The desk** owns each case's state, so a case can resume from where it stood after an outage, a restart or a
  reviewer's wait. Each step is accepted only from the state it expects, and a pass holds a lease on its case,
  so a message delivered twice is processed once. It decides what is clean (plan 8.3: member number, surname and
  date of birth match the record; the request came by the form or from the address on record; no question, no
  second open request for the same member), calculates, runs two legal checks (below), writes the statement, and
  runs the reviewer's queue.
- **Legal checks** (`docs/legal-checks.md`, `services/desk/statutes.py`): Income Tax Regulations s. 8503(3)(c)(ii)
  on the early pension, and Supplemental Pension Plans Act s. 72, which compares the value of the early pension
  with that of the normal pension, on the basis its regulation names: the mortality table the Actuarial
  Standards Board promulgated on 9 June 2015, which this project takes to be the Canadian Institute of Actuaries'
  CPM2014 table with scale CPM-B (a premise resting on secondary sources: `docs/legal-checks.md`), and Government
  of Canada bond yields from Statistics Canada, at the four corners of the spreads that are not public. A check that fails or cannot run sends the case to a person
  with the rule cited. The CIA's workbook is not redistributed: `scripts/up.sh` fetches it on first run and
  refuses a file whose sha256 differs from `rules/sources.json`.
- **Termination** (`docs/termination.md`, `services/desk/termination.py`): the request comes by email or by its own
  web form (the last day of employment); the robot reads the old system's employment screen, and a stated last
  day the record does not confirm is a review reason. A member whose last day is no later than the normal
  retirement date minus 10 years (Act s. 99) has a transfer right: the desk values the deferred pension on the
  basis of Act s. 61 and its regulation (CIA SOP 3520 to 3540, including 3530.06, with a death benefit before the
  pension starts that leaves only interest before it, Act s. 86), at the two ends of the spread band, and shows
  the range with the degree of solvency (s. 143), the tax limit (ITR s. 8517) and the small-benefit refund test
  (s. 66). The range is not a commuted value under the standards (SOP 3550.02), and the statement says so. A member
  past that date is entitled to an immediate pension: the desk lists every start date with its reduction and
  amount and drafts the r. 6 s. 58(5) statement (`docs/termination.md` section 11, approved by the author). Every
  termination goes to the reviewer before anything is entered or sent.
- **The old system** (SAGIR-R, invented) has only screens: login, cryptic field codes, DDMMYYYY dates, a confirm
  step, and occasional "system busy" errors. **The robot** (Playwright) operates it like a clerk would. It
  refuses to treat a dossier found under the case's reference as already entered unless it is the same member
  and amount.
- **The network**: every service is on a Docker network with no route out, with two exceptions. The gateway
  reaches the model. The edge forwarder publishes the screens on one address, and Docker gives a container that
  publishes ports a network with a route out; its code opens no outbound connection. Edge serves the reviewer's
  screens only, behind a sign-in (approve and re-drive also carry a per-case token), not the desk's API; n8n's
  process webhook needs a token.

The story from discovery to production is `docs/write-up.md`; read the code in the order of `docs/reading-path.md`.

## How it is checked

- **A labelled set** (`labelled/`), generated with its truth from a seeded generator: requests in French and
  English, written many ways, with missing, contradictory or wrong facts, questions, other request types and wrong
  senders. Split by seed into a tuning set and held-out sets; held-out sets are never used to change the prompt,
  and a held-out set whose results led to a change is retired (`docs/prompt-log.md`).
- **Expected amounts from a separate calculator** (`verify/oracle.py`) written from the plan text and the public
  figures, sharing no code with the desk.
- **The harness** (`harness/run.py`) sends the requests as they would arrive and reports, with counts, the
  straight-through rate, the error of each extracted field, the share sent to review and how many needed it, the
  clean cases that were wrong, amount differences against the calculator, the legal checks, and the model cost
  per hundred cases (`docs/measurements/`).
- **A failure drill** (`scripts/drill.sh`), each step failing the drill if what it guards does not hold: robot
  outage and old-system outage (the case fails and is re-driven to sent); one message delivered twice in the same
  second (one case, one model call, one statement); the same message after the case is sent (stopped); the
  request sent again under a new message id (to review as a possible duplicate); a dossier under the case's
  reference for another member (the robot refuses); a second pass over a held case and steps from the wrong
  state (refused); a stalled case (the sweep marks it failed, and leaves a case whose lease is live alone); the
  published screens refusing anyone not signed in as the reviewer, an approval without its token, and the
  desk's API; the webhook refusing a missing or wrong token; a reviewer's approval and a double submit; a message
  the trigger skipped (the mailbox reconciliation refuses); queue reconciliation. Last run:
  `docs/measurements/drill-20261127T022552Z.md` (version 1.3), every step held.
- **The egress check** (`scripts/check-egress.sh`): every service but the gateway and edge must be attached to
  the internal network only, and a connection to the model host's address, resolved by the gateway, is tried
  from every service. It must connect from the gateway and be blocked from the others; a probe that did not run
  fails the check.
- **Before every commit** (`tools/check_secrets.py`): key-shaped strings, private addresses and paths, workflow
  files carrying credentials, pinned data or instance identifiers, any spreadsheet, and any file whose sha256 is
  the CIA workbook's are refused. The desk and the separate calculator both refuse a workbook whose sha256
  differs from `rules/sources.json`.
- **Termination** is compared, case by case, with the separate calculator's own implementation of
  `docs/termination.md` (`verify/termination.py`), on the label's member and request, never the desk's inputs: the
  transfer right, credited service, the deferred pension, the earliest unreduced date, the month of rates and both
  ends of the range, to the cent. `tests/test_desk_termination.py` holds the desk to the four worked examples the author
  accepted; without the CIA workbook those tests are reported skipped, not passed.
- **The workflow export** must equal what `n8n/build_workflows.py` builds (`tests/test_workflows.py`).
- **Unit tests**: `RULES=rules python3 -I -m unittest discover -s tests` (the value tests read the workbook from
  `CPM_WORKBOOK`, by default `data/runtime/sources/cia/cpm2014-tables1.xlsx`, where `up.sh` puts it: without it,
  the five that compute a commuted value are reported as skipped, never as passed), and the separate
  calculator's, `python3 -I -m unittest discover -s verify` (retirement, legal checks and termination).

## Measured

From `docs/measurements/eval-heldout7-20261125T224005Z.md`: held-out split `heldout7` (seed 808, never used
before), 60 requests, 50 by email and 10 by the web form, drawn only from members 201 to 300, whom no earlier
split used; run on a stack started from empty, 2026-11-25, model gpt-5-nano with minimal reasoning. No reviewer
acted during the run. Every reconciliation passed.

| Measure | Result |
|---|---|
| Straight-through: statement sent with no human touch | 27 / 60 (45.0%): email 22 / 50, form 5 / 10 |
| Sent to the reviewer | 33 / 60; the label says all 33 needed it |
| Needed review but went out clean | 0 |
| Failed, lost or stalled | 0 / 0 / 0; every mailbox message maps to one case; 33 cases in review, 33 waiting n8n runs |
| Extraction errors, by field | request type, member number, surname, date of birth, retirement date, spouse: 0; question 1 / 56; language 8 / 60 |
| Clean statements whose amount differs from the separate calculator | 0 / 27 (27 compared, 0 unverified) |
| Legal checks run by the desk | s. 8503: 56 cases, all passed; s. 72 at four spread corners: 56 cases, all passed (rates of October 2026); 0 could not run |
| Legal checks against the separate calculator | 27 of 27 clean cases agree on s. 8503 and on s. 72: pass or fail, dates, rates, amounts and values to the cent (one cent allowed) |
| The same 27 members and dates on a deliberately broken plan (`docs/measurements/mutated-heldout7-20261125T224054Z.md`) | no reduction: s. 8503 fails on both sides for 5; 1% a month: s. 72 fails on both sides for 5; all 27 agree on both checks in both cases |
| Model cost | 0.0034 USD for the run, about 0.0057 USD per hundred requests |

Read these with their limits. The set is generated, so it is only as varied as the generator, and 60 requests
give wide margins. The share sent to review is high by design, because about half of these requests carry a
fault. Plan section 5.3 counts complete months of reduction, as the author ruled. The legal checks are expected
to pass for this plan (its reduction is milder than s. 8503's and than an actuarial one); they are there to catch
a plan change that breaks a rule, and the value check takes the project's bounding reading (both lives reach the
normal retirement date; a reading, not a ruling of the author's: `docs/legal-checks.md`), which can only make the
normal pension's value larger. Only clean requests carry expected
figures in the labelled set, so the comparison with the calculator covers those 27.

What that agreement can and cannot show. Both sides run the same readings of the specification: every reading
the specification left open is shared, and the desk's author read the calculator's documented readings before
finishing the desk's legal checks, so the two are not independent on those readings. Several readings are
marked unverified, and none has been checked by an actuary. On the real plan every case passes with a wide
margin, so no case near a legal limit is compared there; the broken-plan run is where both sides are seen to fail
together. The comparison allows one cent of difference. This held-out set's members are new to every earlier set,
so the comparison is held out on the member as well as the request. Agreement shows the two code paths compute
the same readings, not that the readings are right.

The model's reading of the message's language is unreliable (8 / 60), so statements use the language on the
member's record. Every run, including the ones whose results changed the desk, is in `docs/measurements/` and
`docs/prompt-log.md`; the failure drill's last run is `docs/measurements/drill-20261125T224059Z.md`.

### Terminations (version 1.3)

**After the author's rulings of 2026-11-26** (section 11 approved; plan 9.3, R17: a pension starts after the day
the request is received; plan 2.4, R18: only salary paid while a member counts, each FAE year weighted by its
months of membership). From `docs/measurements/eval-term_heldout2-20261127T022332Z.md`: `term_heldout2` (seed
1111, members 401 to 500) **run a second time, as a rerun after a rules change**: the prompt and the model are
unchanged, so this is not a new held-out measurement of the model's reading; the split was first run on
2026-11-26 (below, kept as dated history). Stack started from empty, 2026-11-27 (UTC), model gpt-5-nano with
minimal reasoning; no reviewer acted; every reconciliation passed.

| Measure | Result |
|---|---|
| Terminations sent to the reviewer (plan 9.12) | 49 / 49 |
| Stated last day flagged exactly when the record does not confirm it | 49 / 49 |
| Transfer right as the label's rule gives it | 49 / 49; 12 valued, 37 past the cutoff |
| Past the cutoff: a r. 6 s. 58(5) statement drafted | 35 of 37; the other 2 left employment after the normal retirement date (postponed, plan 7.1), and the separate calculator also gives them no option |
| Against the separate calculator (its version with the same rulings), on the label's member and request: transfer right and s. 113 due date; in scope also service, deferred pension, earliest unreduced date, rates month and both ends; past the cutoff also service, deferred pension, earliest unreduced date, normal retirement date and every start option's date, reduction, annual and monthly amount | 49 / 49 agree, to the cent; 2,100 start options compared, every one after the day the request was received (2026-11-27) |
| Terminations whose FAE years include months before joining (R18 weights) | 9, all agreeing with the separate calculator |
| The Rounding rule's pieces against the separate calculator (`docs/measurements/term-pieces-term_heldout2-20261127.md`) | 12 of 12 valued cases agree on all eight figures |
| Retirement requests | 3 / 3 clean and sent, amounts and both legal checks equal to the separate calculator |
| Needed review but went out clean | 0 / 60 |
| Extraction errors, by field | last day of employment 0 / 56; date of birth 2 / 60 (day first read month first, each a mismatch, so review); language 13 / 60 |
| Model cost | 0.0031 USD for the run |

`heldout7` was also rerun after the rules change, on the same stack (`docs/measurements/eval-heldout7-20261127T022435Z.md`,
the prompt unchanged): 27 / 60 straight-through as before, 0 missed, 27 of 27 amounts and both legal checks equal to
the separate calculator; its members joined long before their FAE years, so R18 moves none of them. The two
"leaving at the end of the month" messages now get an invented last day of 2026-11-30 (the model's reading, not
in the text); the date grounding check flagged both, and both went to review. The failure drill on this stack (`docs/measurements/drill-20261127T022552Z.md`) held at every step; it approved a
58(5) case from the rerun, entered as type T (T-000034), one statement to the member.

**The first run of `term_heldout2`** (`docs/measurements/eval-term_heldout2-20261126T032542Z.md`, 2026-11-26,
before the rulings; kept as dated history, and the file says it was restored after a rescore overwrote it): 46
emails and 14 forms, never used before; 49 / 49 terminations to review and agreeing with the separate calculator
as it then stood (2,176 start options); 3 / 3 retirements clean and equal; date of birth 2 / 60, language 15 / 60;
0.0031 USD. Between that run and the rulings an agent review found that its 58(5) statements offered 27 of 35
members a start date already past when the request arrived; the author's R17 settled it (plan 9.3), and R18 moved
the deferred pension of the 9 members who joined during their FAE years. Other changes since that run, none drawn
from a held-out result: plan 4.1 implemented once, exactly, so the retirement annual also rounds half up exactly
(a true half cent such as 24,190.435 had printed as .43); a 29 February birthday reaches an age on 28 February
(R16); the annuity-purchase line read from the plan data; the spouse's waiver (Act s. 88.1) named; French
termination statements write numbers the French way (20,50 %, 2 849,29 $); the harness compares each start
option's monthly amount. Four section 11 worked examples, figures from the separate calculator, are in
`docs/termination-examples.md`. A 29 February birthday cannot occur in the labelled sets (the generator draws days
1 to 28); a test holds a constructed one and compares all its start options with the separate calculator.

Every termination waits for the reviewer, so no statement was entered or sent in a run; the drill approves one.
The 58(5) statement says "none" for early benefits, seizures, partitions, transfers in and purchases of service
because the old system holds no such record; the reviewer confirms it on each case.

### Terminations (version 1.2)

From `docs/measurements/eval-term_heldout-20261126T023148Z.md`: held-out split `term_heldout` (seed 1010, never
used before), 60 requests (52 by email, 8 by the termination form), drawn only from members 341 to 400, whom no
earlier split used, including the termination tuning split; 43 terminations, 6 retirement requests from active
members, 2 retirement requests from members whose employment had ended, 9 other requests. Run on a stack started
from empty, 2026-11-26, model gpt-5-nano with minimal reasoning. No reviewer acted during the run. Every
reconciliation passed.

| Measure | Result |
|---|---|
| Terminations sent to the reviewer (plan 9.12) | 43 / 43; straight-through for terminations is 0 by the plan's rule |
| Stated last day flagged exactly when the record does not confirm it | 43 / 43 (13 not confirmed: 7 differ from the record, 6 with no end on record) |
| Transfer right as the label's rule gives it (last day no later than the normal retirement date minus 10 years) | 43 / 43; 15 with a transfer right, all 15 valued |
| Against the separate calculator: transfer right, service, deferred pension, earliest unreduced date, rates month, both ends of the range, to the cent | 43 / 43 agree (for the 28 past the cutoff the calculator stops before the pension, so only the transfer right is compared) |
| s. 8517 limit inside the range / small-benefit refund right | 8 of 15 / 0 of 15 |
| The Rounding rule's pieces against the separate calculator (s. 143 first payment and balance, s. 8517 limit and cash excess, s. 66), offline on both termination runs (`docs/measurements/term-pieces-20261126.md`) | 24 of 24 valued cases agree on all eight figures, to the cent |
| Retirement requests | 6 / 6 clean and sent, amounts equal to the separate calculator; both from members whose employment had ended went to review |
| Needed review but went out clean | 0 / 60 |
| Extraction errors, by field | request type, member number, last day of employment (51 scored), retirement date: 0; surname 1 / 60; date of birth 4 / 60 (dates written 09/02/1967 read month first); language 11 / 60 |
| Model cost | 0.0036 USD for the run, about 0.006 USD per hundred requests |

The same limits apply, plus these. The agreement with the separate calculator shows two implementations of one
page agree; the four worked examples are what the author looked at. The separate calculator's author read the
same page, and its readings (`verify/README.md`, T1 to T14) were not compared with the desk's by reading code.
No refund case arose here: the short-service members with a transfer right were all above the threshold (the
nearest, 11 months of service, at 15,792.94 against 14,920.00). The tuning split had one (term_tune 0015): its
refund right agrees with the separate calculator in the offline pieces comparison; its range was compared with the
calculator only in a rescore whose report is marked not trusted.
Every termination case waits for the reviewer, so no termination statement was entered or sent during the run;
the failure drill below approved one with a value, which was entered as type T and sent (T-000041).

**Retirement on version 1.2.** `heldout7` was run a second time on this version
(`docs/measurements/eval-heldout7-20261126T023826Z.md`; no change came from its first run, so it is still held out,
but the stack was not empty): 27 / 60 straight-through as before, 0 missed, 27 of 27 amounts and both legal checks
equal to the separate calculator. New with the termination field: for the three requests that only say "leaving at
the end of the month", the model wrote a last day of 2024-11-30 that the text does not contain; the date grounding
check flagged each, and they went to review as before. Date of birth 1 / 60. The failure drill on this version held
at every step (`docs/measurements/drill-20261126T024554Z.md`).

**Second run of `term_heldout`** (`docs/measurements/eval-term_heldout-20261126T025201Z.md`), after two changes not
drawn from its results: commencement dates strictly after the last day (`docs/termination.md` R11, the project's
reading, then pending and approved by the author on 2026-11-26; a case built on the boundary, `tests/test_desk_termination.py`, now
equals the separate calculator: 863,826.37 to 1,063,027.43; the desk took the calculator's reading there, so that
agreement is not independent evidence), and the label's `received` set to the day each request
was sent, so the s. 113 due date is compared. 52 requests (the 8 forms were skipped as already submitted), on the
same stack. The due date agreed for 34 of 35 terminations (the 35th has no calculation, see next). Against the
separate calculator 33 of 35 agree (for the cases past the cutoff that meant two fields, the transfer right and
the due date, since the calculator then stopped before the pension); the 2 others trace to the model's reading, not to either calculator: one
message read as "other", and one last day written 05/09/2026 read month first (the date grounding check flagged it).
Both went to review. Model cost 0.0036 USD.

## How it was made

Built with Claude Code (an AI coding agent) under the author's direction, who chose the process, set the
requirements and judges the pension rules. The checks above are what validates it; it was not reviewed line by
line by a person. Tools used: n8n, Docker, Python, Playwright, PostgreSQL, Redis, GreenMail, OpenAI's API.

## Licences

This repository's code is the author's. n8n is used unmodified under its Sustainable Use License
(`docs/n8n-notes.md`). Public sources and their terms: `docs/data-licences.md`.
