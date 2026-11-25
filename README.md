# straight-through

A pension plan's administration desk, automated end to end on n8n: retirement requests arrive by email and by a
web form, an AI step reads the free text, the member's record is read from an old administration system through
its screens (it has no API), the request is checked against the plan's rules and the record, the pension is
calculated, the case is entered in the old system through its screens, and a PDF statement is mailed. Anything the
automation cannot settle goes to a reviewer's queue with its reasons. "Straight-through" is the share of requests
that go from arrival to statement with no human touch.

**Everything here is invented: the plan, its sponsor, its members and their requests.** The public rules and
figures it applies are real and cited (`docs/data-licences.md`). The calculations illustrate an automation; they
are not actuarial or legal advice. The plan's rules are an unreviewed draft (`plan/plan-text.md`).

## Run it

Needs Docker with Compose, Python 3, and a file holding your own OpenAI API key on one line.

```
MODEL_KEY_FILE=/path/to/your.key scripts/up.sh
```

This generates local secrets (in `~/.config/straight-through/`, mode 700), builds and starts the services, loads
the workflows, then runs two checks that can fail: no port listens on all interfaces, and nothing but the gateway
can reach the internet. It prints the addresses: the request form, the desk and its reviewer's queue, the old
system's screens, and the n8n editor (owner account with a generated local password). Everything binds
`127.0.0.1` unless you set `BIND_ADDR`.

Then:

```
docker compose run --rm tools python -I harness/run.py --split heldout2 --n 60   # measure
scripts/drill.sh                                                                  # failure drill
```

## How it is built

- **n8n** (free self-hosted edition, 2.49.6) runs the process: a main process and a worker in queue mode (Redis,
  PostgreSQL), each with an external task runner. Three workflows: intake, process case, error path. The model is
  called with n8n's HTTP Request node through a small gateway; n8n's AI nodes are not used and n8n holds no model
  credential.
- **The gateway** holds the model key (a mounted file), prices every call, keeps the ledger
  (`data/costs/ledger.jsonl`), and refuses a call past 5 USD for a run or 25 USD for a month, or for a model it
  cannot price.
- **The desk** owns each case's state, so a case can resume from where it stood after an outage, a restart or a
  reviewer's wait. It decides what is clean (plan 8.3: member number, surname and date of birth match the record;
  the request came by the form or from the address on record), calculates, writes the statement, and runs the
  reviewer's queue.
- **The old system** (SAGIR-R, invented) has only screens: login, cryptic field codes, DDMMYYYY dates, a confirm
  step, and occasional "system busy" errors. **The robot** (Playwright) operates it like a clerk would.
- **The network**: every service is on a Docker network with no route out; only the gateway can reach the model.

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
  clean cases that were wrong, amount differences against the calculator, and the model cost per hundred cases
  (`docs/measurements/`).
- **A failure drill** (`scripts/drill.sh`): robot outage, re-drive, duplicate message, reviewer approval, a
  message the trigger skipped (the mailbox reconciliation must refuse), queue reconciliation.
- **Before every commit** (`tools/check_secrets.py`): key-shaped strings, private addresses and paths, and workflow
  files carrying credentials, pinned data or instance identifiers are refused.
- **Unit tests**: `python3 -I tests/test_calc.py`, `python3 -I tests/test_gateway.py`,
  `python3 -I verify/test_oracle.py`.

## Measured

From `docs/measurements/eval-heldout2-20261125T210009Z.md` (held-out split `heldout2`, 54 requests, 2026-11-25,
model gpt-5-nano with minimal reasoning). No reviewer acted during the run.

| Measure | Result |
|---|---|
| Straight-through: statement sent with no human touch | 22 / 54 (40.7%) |
| Sent to the reviewer | 32 / 54; the label says all 32 needed it |
| Needed review but went out clean | 0 |
| Failed or lost | 0 / 0; mailbox reconciliation: every message maps to one case |
| Extraction errors, by field | request type, member number, surname, retirement date, spouse, question: 0; date of birth 1 / 54; language 8 / 54 |
| Clean statements whose amount differs from the separate calculator | 8 / 22, every one on an open rule question (below); 0 otherwise |
| Model cost | 0.0034 USD for the run, about 0.006 USD per hundred requests |

Read these with their limits. The set is generated, so it is only as varied as the generator; the share sent to
review is high by design, because about half the requests carry a fault. The amount differences all fall on one
reading of plan section 5.3 that the author has not yet ruled on (`docs/worked-examples.md`, question 1): when the
date that ends the early-retirement reduction falls part-way through a month, the desk counts that part month and
the calculator does not. The model's reading of the message's language is unreliable (8 / 54), so statements use
the language on the member's record instead. Every run, including the ones whose results changed the desk, is in
`docs/measurements/` and `docs/prompt-log.md`.

## How it was made

Built with Claude Code (an AI coding agent) under the author's direction, who chose the process, set the
requirements and judges the pension rules. The checks above are what validates it; it was not reviewed line by
line by a person. Tools used: n8n, Docker, Python, Playwright, PostgreSQL, Redis, GreenMail, OpenAI's API.

## Licences

This repository's code is the author's. n8n is used unmodified under its Sustainable Use License
(`docs/n8n-notes.md`). Public sources and their terms: `docs/data-licences.md`.
