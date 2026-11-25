# straight-through

A pension plan's administration desk, automated end to end on n8n: retirement requests arrive by email and by a
web form, an AI step reads the free text, the member's record is read from an old administration system through
its screens (it has no API), the request is checked against the plan's rules and the record, the pension is
calculated, the case is entered in the old system through its screens, and a PDF statement is mailed. Anything the
automation cannot settle goes to a reviewer's queue with its reasons. "Straight-through" is the share of requests
that go from arrival to statement with no human touch.

**Everything here is invented: the plan, its sponsor, its members and their requests.** The public rules and
figures it applies are real and cited (`docs/data-licences.md`). The calculations illustrate an automation; they
are not actuarial or legal advice. The plan's rules (`plan/plan-text.md`) were reviewed by the author on 2026-11-25 (`docs/worked-examples.md`).

## Run it

Needs Docker with Compose, Python 3, `curl`, `sha256sum` and `ss`, and a file holding your own OpenAI API key on one line.

```
MODEL_KEY_FILE=/path/to/your.key scripts/up.sh
```

This generates local secrets (in `~/.config/straight-through/`, mode 700), builds and starts the services, loads
the workflows, then runs two checks that can fail: no port listens on all interfaces, and no service but the
gateway can open a connection out (the edge forwarder is the one other container with a route out; see below).
It prints the addresses: the request form, the reviewer's screens, the old system's screens, and the n8n editor
(owner account with a generated local password). Everything binds `127.0.0.1` unless you set `BIND_ADDR`. The
Compose project name and the cost ledger's folder come from `.env` (`.env.example`).

Then:

```
docker compose run --rm tools python -I harness/run.py --split heldout6 --n 60   # measure
scripts/drill.sh                                                                  # failure drill
```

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
  with that of the normal pension, on the basis its regulation names: the Canadian Institute of Actuaries'
  CPM2014 mortality table with scale CPM-B, and Government of Canada bond yields from Statistics Canada, at the
  four corners of the spreads that are not public. A check that fails or cannot run sends the case to a person
  with the rule cited. The CIA's workbook is not redistributed: `scripts/up.sh` fetches it on first run and
  refuses a file whose sha256 differs from `rules/sources.json`.
- **The old system** (SAGIR-R, invented) has only screens: login, cryptic field codes, DDMMYYYY dates, a confirm
  step, and occasional "system busy" errors. **The robot** (Playwright) operates it like a clerk would. It
  refuses to treat a dossier found under the case's reference as already entered unless it is the same member
  and amount.
- **The network**: every service is on a Docker network with no route out, with two exceptions. The gateway
  reaches the model. The edge forwarder publishes the screens on one address, and Docker gives a container that
  publishes ports a network with a route out; its code opens no outbound connection. Edge serves the reviewer's
  screens only (approve and re-drive carry a per-case token), not the desk's API; n8n's process webhook needs a
  token.

Read it in the order of `docs/reading-path.md`.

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
  reference for another member (the robot refuses); a stalled case (the sweep marks it failed); the published
  screens and the webhook refusing requests without their token; a reviewer's approval and a double submit; a
  message the trigger skipped (the mailbox reconciliation refuses); queue reconciliation. Last run:
  `docs/measurements/drill-20261125T221731Z.md`, every step held.
- **The egress check** (`scripts/check-egress.sh`): every service but the gateway and edge must be attached to
  the internal network only, and a connection to the model host's address, resolved by the gateway, is tried
  from every service. It must connect from the gateway and be blocked from the others; a probe that did not run
  fails the check.
- **Before every commit** (`tools/check_secrets.py`): key-shaped strings, private addresses and paths, and workflow
  files carrying credentials, pinned data or instance identifiers are refused.
- **Unit tests**: `python3 -I tests/test_calc.py`, `python3 -I tests/test_statutes.py`,
  `python3 -I tests/test_gateway.py`, `python3 -I tests/test_harness.py`, `python3 -I verify/test_oracle.py`.

## Measured

From `docs/measurements/eval-heldout6-20261125T220228Z.md`: held-out split `heldout6` (seed 707, never used
before), 60 requests, 53 by email and 7 by the web form, run on a stack reset from empty, 2026-11-25, model
gpt-5-nano with minimal reasoning. No reviewer acted during the run. Every reconciliation passed.

| Measure | Result |
|---|---|
| Straight-through: statement sent with no human touch | 22 / 60 (36.7%): email 19 / 53, form 3 / 7 |
| Sent to the reviewer | 38 / 60; the label says all 38 needed it |
| Needed review but went out clean | 0 |
| Failed, lost or stalled | 0 / 0 / 0; every mailbox message maps to one case; 38 cases in review, 38 waiting n8n runs |
| Extraction errors, by field | member number, surname, date of birth, retirement date, spouse, question: 0; request type 1 / 60; language 11 / 60 |
| Clean statements whose amount differs from the separate calculator | 0 / 22 (22 compared, 0 unverified) |
| Legal checks run by the desk | s. 8503: 54 cases, all passed; s. 72 at four spread corners: 53 cases, all passed (rates of October 2026); 0 could not run |
| Legal checks against the separate calculator | 22 of 22 clean cases agree on s. 8503 and on s. 72: pass or fail, dates, rates, amounts and values to the cent |
| Model cost | 0.0035 USD for the run, about 0.0059 USD per hundred requests |

Read these with their limits. The set is generated, so it is only as varied as the generator, and 60 requests
give wide margins. The share sent to review is high by design, because more than half of these requests carry a
fault. Plan section 5.3 counts complete months of reduction, as the author ruled. The legal checks are expected
to pass for this plan (its reduction is milder than s. 8503's and than an actuarial one); they are there to catch
a plan change that breaks a rule, and the value check takes a bounding reading (both lives reach the normal
retirement date), which can only make the normal pension's value larger. Only clean requests carry
expected figures in the labelled set, so the comparison with the calculator covers those 22. What that agreement can and cannot show. Both sides run the same readings of the specification: every reading the specification left open is shared, and the desk's author read the calculator's documented readings before finishing the desk's legal checks, so the two are not independent on those readings. Several readings are marked unverified, and none has been checked by an actuary. Every case passes with a wide margin, so no case near a legal limit has been compared; failures are exercised only by tests on deliberately altered plans and synthetic tables. The comparison allows one cent of difference. The 22 clean members of this held-out set also appear in earlier sets (21 of the 22 member and start-date pairs are new), so it is weakly held out for the legal checks. Agreement shows the two code paths compute the same readings, not that the readings are right. The model's reading
of the message's language is unreliable (11 / 60), so statements use the language on the member's record. Every
run, including the ones whose results changed the desk, is in `docs/measurements/` and `docs/prompt-log.md`; the
failure drill's last run is `docs/measurements/drill-20261125T221731Z.md`.

## How it was made

Built with Claude Code (an AI coding agent) under the author's direction, who chose the process, set the
requirements and judges the pension rules. The checks above are what validates it; it was not reviewed line by
line by a person. Tools used: n8n, Docker, Python, Playwright, PostgreSQL, Redis, GreenMail, OpenAI's API.

## Licences

This repository's code is the author's. n8n is used unmodified under its Sustainable Use License
(`docs/n8n-notes.md`). Public sources and their terms: `docs/data-licences.md`.
