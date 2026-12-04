# Running it: settings and operations

The README has the steps. This page is the reference behind them.

## Requirements

- Linux: the scripts use `bash`, `sha256sum` and `ss`. WSL2 and macOS are untested.
- Docker with Compose, Python 3 and `curl`.
- A file holding an OpenAI API key on one line, with access to `gpt-5-nano`. That is the only model that was run.
  `MODEL_BASE_URL` and `MODEL_NAME` name another endpoint or model, and the gateway refuses a model it has no price
  for (`services/gateway/prices.json`). Since version 2.7, `ANSWER_MODEL_NAME` names the model that drafts an answer
  to a member's question for the reviewer: empty means `gpt-5-mini`, so the key also needs access to it.
- About 5 GB of disk for the images. Their sizes as stored on the machine the project was built on:

  | Image | Size |
  |---|---|
  | Playwright with Chromium (the robot's base) | 2.43 GB |
  | n8n | 1.32 GB |
  | n8n's task runners | 0.60 GB |
  | PostgreSQL | 0.47 GB |
  | GreenMail | 0.31 GB |
  | Python slim | 0.12 GB |
  | Redis | 0.07 GB |

  Every image is pinned by digest in `compose.yaml` and the two Dockerfiles.
- Memory: the running stack used about 1,600 MiB idle and at most about 2,570 MiB during a measured run.
- Time: from a fresh clone, with the images already pulled and the two builds cached, `scripts/up.sh` took
  63 seconds. A first start also pulls about 5 GB and runs the two builds; that was not timed.

  Both were measured once, at commit f863fc6 on 2026-11-27; how is in `docs/measurements/history.md`, "Start time
  and memory".
- The unit tests need only Python's standard library.

## Settings: `.env`

Settings live in `.env`, which is never committed. Copy `.env.example` to `.env` and edit it, or give the settings
to `scripts/up.sh` in its environment. `.env.example` says what each setting is.

What `up.sh` does with `.env`:

- **Required.** `MODEL_KEY_FILE`, the path of a readable file holding the key, and `COST_LEDGER_DIR`, an absolute
  folder (below). `up.sh` refuses to start without them.
- **Filling.** It fills each other empty setting with its default, and each empty generated value: the n8n owner's
  password hash, the task runners' token, `HOST_UID` and `HOST_GID`.
- **Overrides.** It never replaces a value that is set, except with one set in its own environment. A variable on
  its command line, or one exported in your shell profile, wins and is written into `.env`.
- **`ST_CONFIG`**, the folder of generated secrets (default `~/.config/straight-through`), is set once. `up.sh`
  refuses:
  - a different `ST_CONFIG` in the environment;
  - a relative one;
  - one inside the checkout;
  - the home folder;
  - a folder that holds anything but its secrets.
- **The shape of each value.** Each value must match its setting:
  - a path, in printable ASCII without spaces or quotes;
  - a port number;
  - a project name, of `[a-z0-9_-]`;
  - a bind address, which must be an IPv4 or IPv6 address (not `0.0.0.0` or `::`) or a host name;
  - `SIGN_OFF_EVERY_CASE`, `0`, `1` or empty.

  Anything else is refused, and nothing is written until every value passes.
- **`SIGN_OFF_EVERY_CASE`** (version 3.1, default `0`): `1` keeps a final sign-off on every case, so nothing is entered
  in the old system or mailed without the reviewer's approval (README, "A final sign-off"; `docs/termination.md`,
  Readings). The desk reads it at start and refuses to start on any other value. Set it before the desk takes its
  first case: the straight-through reconciliation fails on any case entered or mailed with no person's decision,
  one sent before the switch included. To change it on a running stack, edit `.env` and recreate the desk
  (`docker compose up -d desk`). Turned on that way, the cases already under way go as follows (tested in
  `tests/test_sign_off.py`, walking the exported workflow):
  - assessed clean and not yet entered: the desk's check before the entry sends it back to the reviewer with the
    sign-off line, drafted "approve"; the robot is not called;
  - entered and not yet mailed: the release, before the robot sets the status, sends it back with its file kept; no
    status is set and nothing is mailed; its draft is for a person, since it was entered with no one's approval;
  - already mailed, or entered with no person: stays as it is, and the straight-through reconciliation lists it, so a
    run on that desk is not trusted (set the switch before the desk takes its first case to avoid this);
  - a pass that had passed the check before the entry when the desk was recreated: the robot may still enter its
    case, and the desk refuses only its record after the write (the case fails, its file stands in the old system).
    So recreate the desk with no pass in flight: stop the intake and let the running passes reach the reviewer or
    their end first.
- **Keys.** `.env` holds only `KEY=value` lines with the keys `.env.example` names, each once. An `export` line is
  refused by its line number; an unknown key, or a key set twice, by name.
- **The project's volumes.** With no `.env`, `up.sh` refuses to start while the Compose project's volumes exist.
  They hold data encrypted or protected by the old secrets.
- **Symlinks.** `up.sh` rewrites `.env` as a regular file, so a symlinked `.env` stops being shared with the file
  it pointed to.

`scripts/up.sh` refuses a Compose project name that another checkout's stack already uses. This settings step has
no unit test; the reviewer agent probed it with a fake `docker` (those probes are not in this repository).

## The cost ledger

The gateway writes one row per model call to `ledger.jsonl` in `COST_LEDGER_DIR`, and keeps its halt flag there.
There is no default: the month's cap counts only the rows of that one file, so every checkout that uses the same
API key must name the same folder, or each would start its own count at zero. Give an absolute folder outside the
checkout, for example `/home/<you>/.local/state/straight-through/costs` (`~` is not expanded in `.env`). Both `up.sh`
and Compose refuse an empty value; `up.sh` also refuses a relative one.

The tracked `data/costs/ledger.jsonl` holds the model calls made for this project on the machine it was built on,
in runs and outside them, except the first spike's 11, which that throwaway build counted in a file of its own.

## Secrets and passwords

`up.sh` generates these local values in `ST_CONFIG`. The folder is mode 700 and the files are 600.

| File | What it is |
|---|---|
| `n8n_encryption_key` | n8n's encryption key |
| `owner_password` | the n8n editor's owner account (`desk-owner@example.test`) |
| `pg_password` | the database password. It is mode 644 because the database's own user reads it inside its container; the 700 folder keeps it from other local users |
| `webhook_token` | the token n8n's process webhook requires |
| `reviewer_password` | the reviewer's sign-in on the desk's screens, user `reviewer` |

`up.sh` prints where each password is kept. The model key reaches only the gateway, as a mounted file. It never
passes through n8n. The webhook token is different: it is imported into n8n's credential store, which n8n
encrypts with its own key.

The reviewer's sign-in is HTTP basic authentication over plain HTTP. That is fine on loopback, and not on a shared
network without TLS.

## The CIA's mortality workbook

The s. 72 value check and the termination values use the Canadian Institute of Actuaries' CPM2014 tables. That
workbook is not redistributed. On first start `up.sh` fetches it into `data/runtime/sources/cia/` from the URL in
`rules/sources.json` (`cpm2014_tables1`), and checks its sha256. If the download fails, or the sha256 differs,
`up.sh` stops and says where to place the file. There is no degraded mode.

**By hand:** download "Canadian Pensioners' Mortality 2014, Tables 1: CPM 2014 Rates" from the CIA's site (the URL in
`rules/sources.json`), save it as `data/runtime/sources/cia/cpm2014-tables1.xlsx`, or anywhere and name it in
`CPM_WORKBOOK`. `up.sh` checks its sha256 either way.

## The separate calculator at run time (plan 9.12 as amended, 2026-12-02)

The desk runs `verify/termination.py` on every termination it computes, to decide whether the case may go out with no
reviewer (`docs/termination.md` section 13). `compose.yaml` mounts `./verify` read-only at `/verify` in the desk
container, beside `/rules` and `/plan`, which it reads as it reads them in the checkout; it reads the workbook from
`CPM2014_XLSX` (the same file as `CPM_WORKBOOK`). It runs in a process of its own, with a 40-second limit
(`SECOND_CALCULATOR_TIMEOUT`); a run that fails or times out sends the case to the reviewer. The rule check that
starts it runs outside the desk's lock, so a slow run holds up no other request (the reviewer's pages included); its
result is kept only if the case has not changed meanwhile, else the check runs again. `VERIFY_DIR` names
another folder for it (the mutant tests use this). `POST /reconcile/straight-through` fails while a termination routed
clean lacks its confirmations or the agreement, or a computed termination lacks the separate calculator's record;
the harness counts a run as trusted only when it passes.

## Network and ports

Everything binds `127.0.0.1` unless `BIND_ADDR` names another address. Three ports are published, all by the edge:

| Port | Serves |
|---|---|
| 8866 | n8n: the editor (owner's sign-in), the three forms and the recompute's test webhook (token) |
| 8867 | the reviewer's screens (sign-in) |
| 8868 | the old system's screens, with a fixed test sign-in (`services/legacy/legacy.py`); they hold only invented records |

Every service except the gateway and the edge sits only on a Docker network with no route out. The gateway also sits
on a network with a route out, for the model calls. The edge also sits on one because Docker publishes ports only
from a container on such a network; its code opens no outbound connection, which is known by reading it
(`services/edge/edge.py`), not enforced.

`up.sh` runs two checks at every start:

- `scripts/check-listeners.sh` fails on any listener on `0.0.0.0`, `::` or `*`.
- `scripts/check-egress.sh` checks each service's networks, then tries a TCP connection to the model host's address
  from n8n, its worker, the desk, the robot and the old system (each must be blocked), from the gateway (it must
  connect, which shows the probe works) and from the edge (it connects, and is reported as possible, not as a
  failure). A probe that did not run is a failure.

Neither check has failed on a real start, so their failure paths are known by reading the scripts, not by a run.

What leaves the machine:

- **At run time:** only the gateway's model calls, carrying invented requests and public text.
- **At start:**
  - pulling the images;
  - the two image builds, which install packages from PyPI;
  - the one-time workbook fetch;
  - the egress check: a lookup of the model host's address and two TCP connections to it, from the gateway and the
    edge, on port 443, sending no data.
- **Blocked by the network:** n8n's one fetch from its own servers at start, which it tries even with its
  diagnostics, version notices and templates turned off (`docs/n8n-notes.md`).

## Requests by hand

The invented members are in `data/runtime/seed/members.json`, generated by `members/generate.py` from a fixed seed,
so every checkout has the same ones. The desk checks stated facts against the old system's copy of that record.

- **Retirement form:** `http://127.0.0.1:8866/form/retirement-request`. A member who gets a clean result:
  `VB100034`, Alain Leblanc, born 1964-09-18, no spouse, `alain.leblanc.34@members.example.test`, retiring on
  2027-01-01 (any first of a month after the day you send it). A member under 55 at the date asked for, or any
  mismatch with the record, sends the request to review, which is the desk working, not failing.
- **Termination form:** `http://127.0.0.1:8866/form/termination-request`. For example `VB100003`, Luc Gagné, born
  1975-02-04, last day 2026-11-20, spouse Isabelle Ouellet born 1970-05-28, `luc.gagne.3@members.example.test`.
- **Answer form:** `http://127.0.0.1:8866/form/election-reply`, the member's answer to a termination statement
  that was sent (keep the deferred pension, transfer the value, or a refund where the statement says so), quoting
  the reference printed at the foot of the statement (`ST-` and 16 characters). An email to the desk that quotes the
  reference is read as an answer too. Every answer goes to the reviewer; a wrong member, an unsent statement, a
  choice not offered or a closed window leave no approve control (`docs/termination.md`, section 12).

The form's fields go to the desk directly. Only a non-empty comment box is sent to the model, which reads it for
questions and notes: one call.

The desk's list is at `http://127.0.0.1:8867/`. Each case's statement is at
`http://127.0.0.1:8867/cases/<n>/statement`. A flagged case is in the queue (`/queue`): open it, add a note, and
approve (the desk's check passes it, the robot enters it in the old system and the statement is mailed) or reject (the case is closed, to be
answered by hand).

The mail catcher publishes no port. `tools/fetch_mail.py` saves one member's mail and PDF statements into
`data/runtime/mail/<address>/`:

```
docker compose run --rm tools python -I tools/fetch_mail.py alain.leblanc.34@members.example.test
```

## The year-end recompute

A retirement statement whose final-average-earnings year was not yet marked final in the old system when the request
was assessed says the pension is an estimate (plan 2.4; R36). The workflow *Desk: recompute* asks the desk every morning at 06:00 (Québec time) which of those
statements are due, and hands each case to *Process case* (`docs/worked-examples.md`, "Year-end recompute"; its
readings R31 to R36, the project's, chosen by the author from its proposals on 2026-12-01). It can also be started on the webhook `recompute-scan` on the n8n port, with the
header `X-Desk-Token` carrying the token in `${ST_CONFIG}/webhook_token`. Scanning twice opens nothing new.

- **The final figures.** A year counts as closed only once the old system marks it final. Post the payroll's
  year-end file for 2026 on the old system's screen 04 (`http://127.0.0.1:8868/paie/cloture`): it posts every
  member in the file at once and only once. Each member's F10 screen then shows the year, the base salary paid,
  the bonus apart and DEFINITIF. Members missing from the file stay without a final figure: their recompute waits,
  and an alert case goes to the reviewer 45 days after the year ends.
- **Before the year is over** a scan opens nothing. To see the recompute before 2027, a test stack can run the desk
  with `DESK_CLOCK_SETTABLE=1`: `POST /clock` with `{"today": "2027-01-20"}` (or `null` to go back to the real day)
  sets the desk's "today" for every legal date, and `GET /clock` shows it. The desk's API is not published, so this
  is called from a container on the internal network. Without the setting, `POST /clock` answers 403. The old
  system's own dates stay on the real clock.
- **What comes out.** An unchanged amount is confirmed by mail with nothing entered in the old system. A changed one
  waits in the queue with both amounts and the drafted revised statement, its payments at the estimate counted to
  the desk's day (an approval from a page opened before the first of a month is refused: reload it); on approval the robot enters a dossier of
  type M and the revised statement is mailed. An alert case has no approve control: reject it once the figure is
  dealt with by hand. `POST /reconcile/recompute` fails while a due statement has no recompute or an overdue one has
  no alert.

## Measuring

```
docker compose run --rm tools python -I harness/run.py --split heldout8 --n 60      # retirement, with the register (2.9)
docker compose run --rm tools python -I harness/run.py --split heldout7 --n 60      # retirement, an earlier set
docker compose run --rm tools python -I harness/run.py --split term_heldout2 --n 60 # terminations
docker compose run --rm tools python -I harness/mutated.py --split heldout7         # legal checks on a broken plan
docker compose run --rm tools python -I harness/status_run.py --split status_heldout --phase setup  # the status (3.0)
docker compose run --rm tools python -I harness/status_run.py --split status_heldout --phase send
docker compose run --rm tools python -I harness/status_run.py --split status_heldout --phase approve
docker compose run --rm tools python -I harness/status_run.py --split status_heldout --phase score
scripts/drill.sh                                                                    # failure drill
scripts/check-listeners.sh; scripts/check-egress.sh                                 # the two checks again
```

- **Duration and cost.** Each split took about a minute (62 and 58 seconds in the reproduction, container start
  included) and cost under half a cent. The broken-plan run makes no model call. The drill took 170 seconds.
- **Model calls.** Each split makes one model call per email request, plus one per form with a comment.
- **Reports.** The harness writes its report into `docs/measurements/`, as a page and a JSON file named
  `eval-<split>-<start time in UTC>`.
- **Once per stack.** A second run of a split on the same stack skips the forms already submitted and sends the
  repeated emails to review as possible duplicates, so its counts differ. Reset (below) before running a split again.
- **`heldout8` needs members 2401 to 2800** (version 2.9). A members file generated before it holds 2400, and the
  old system is seeded from it: move `data/runtime/seed/members.json` aside with the rest in an empty start (below),
  so `up.sh` generates it again. Members 1 to 2400 are unchanged.
- **The old system's status** (version 3.0): an old system's database from before it (`data/runtime/legacy`) gains
  the status table at the next start. For each member it writes ACTIF, effective the day the member joined, then
  one change per benefit file already entered, in the order the files were entered: a retirement (R) or a revised
  pension (M) gives RETRAITE with the file's pension and form; a termination (T) TERMINE, a deferral (D) DIFFERE,
  each with the file's pension; a transfer (X) TRANSFERE and a refund (B) REMBOURSE, with no pension. Each change
  is effective the file's own date, rests on the file's number, and is recorded by the load (CHARGEMENT), so the
  member's current status is the last file's. A fresh start is not needed; a member already in the table is left
  as it is (`services/legacy/legacy.py`, `init`; the test
  `test_an_older_database_gains_the_status_its_files_imply`).
- **The status splits need members 2801 to 3200** (version 3.0), generated the same way; members 1 to 2800 are
  unchanged. `harness/status_run.py` runs in four phases, each a separate command under ten minutes, its facts kept
  in `data/runtime/status-run-<split>.json` between them: `setup` (a sent termination statement for each answering
  member, no model call), `send` (the split, no reviewer, then every member's status read), `approve` (a scripted approval stood in for the reviewer; no person decided:
  the harness approves the answers whose page shows the approve control; counted apart) and `score` (the reports
  `eval-<split>-<time>` and `status-eval-<split>-<time>`). A split is sent once per stack; `send` refuses a second.
  `--phase render --report docs/measurements/status-<run>.json` writes the page again from a run's JSON, with no
  stack.
- **The drill** makes its own requests, approves one case in the reviewer's queue, and runs on a stack that has run
  the splits; it does not need an empty one. A step that needs a request sent with no person posts a web form with
  no comments, so no model reads it; the email steps (a message delivered twice, sent again, under a new id) hold
  with the case sent or routed to a person on a field the model read otherwise than the label, and print which. It prints its steps to the terminal and writes no file. The drill
  reports in `docs/measurements/` were saved from that output.

## Stopping and resetting

- `docker compose down` stops the stack and keeps its data.
- `docker compose down -v` also deletes the named volumes: n8n's database (PostgreSQL), n8n's own data and Redis.
  The desk's case database and the old system's files live under `data/runtime/` as bind mounts and stay.
- An empty start:

  ```
  docker compose down -v
  mv data/runtime/desk data/runtime/legacy data/runtime/shots "$(mktemp -d)"
  scripts/up.sh
  ```

  The generated members (`data/runtime/seed/`), the workbook and `.env` are kept.

## Unit tests

```
RULES=rules python3 -I -m unittest discover -s tests
python3 -I -m unittest discover -s verify
```

The value tests read the workbook from `CPM_WORKBOOK`, by default `data/runtime/sources/cia/cpm2014-tables1.xlsx`
(where `up.sh` puts it). Without it, the five that compute a commuted value are reported as skipped, never as passed.
`tools/check_secrets.py` runs before every commit (`.githooks/pre-commit`). Use `--all` to check every file.

## Over time

The labelled requests carry retirement dates from 2027-01-01 to 2027-12-15 and last days of employment from June to
November 2026:

- **Retirement dates.** A requested retirement date that is not after the day the request is sent goes to review.
  The earliest is 2027-01-01, so from that day on a rerun sends more requests to review than the published tables
  show, and the number grows through 2027.
- **Termination values.** A value needs the bond yields of the month before the last day. The committed yields
  (`rules/rates-statcan.json`) run from May to October 2026, which covers every labelled last day; they are not
  fetched.
- **Start dates.** A termination's start options are counted from the first of the month after the day the request
  is sent, so a later run offers fewer options than the tables show.
