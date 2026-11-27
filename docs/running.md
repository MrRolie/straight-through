# Running it: settings and operations

The README has the steps. This page is the reference behind them.

## Requirements

- Linux: the scripts use `bash`, `sha256sum` and `ss`.
- Docker with Compose, Python 3 and `curl`.
- A file holding an OpenAI API key on one line, with access to `gpt-5-nano`. That is the only model that was run.
  `MODEL_BASE_URL` and `MODEL_NAME` name another endpoint or model, and the gateway refuses a model it has no price
  for (`services/gateway/gateway.py`).
- About 5 GB of disk for the images. Their sizes as stored on the author's machine:

  | Image | Size |
  |---|---|
  | Playwright with Chromium (the robot's base) | 2.43 GB |
  | n8n | 1.32 GB |
  | n8n's task runners | 0.60 GB |
  | PostgreSQL | 0.47 GB |
  | GreenMail | 0.31 GB |
  | Python slim | 0.12 GB |
  | Redis | 0.07 GB |

  Every image is pinned by digest in `compose.yaml` and the two Dockerfiles. The build time has not been measured
  on a clean machine.
- The unit tests need only Python's standard library.

## Settings: `.env`

Settings live in `.env`, which is never committed. Copy `.env.example` to `.env` and edit it, or let
`scripts/up.sh` make it. `.env.example` says what each setting is.

What `up.sh` does with `.env`:

- **Filling.** It fills each empty setting with its default, and each empty generated value: the n8n owner's
  password hash, the task runners' token, `HOST_UID` and `HOST_GID`.
- **Overrides.** It never replaces a value that is set, except with one set in its own environment. A variable on
  its command line, or one exported in your shell profile, wins and is written into `.env`.
- **`ST_CONFIG`**, the folder of generated secrets, is set once. `up.sh` refuses:
  - a different `ST_CONFIG` in the environment;
  - a relative one;
  - one inside the checkout;
  - the home folder;
  - a folder that holds anything but its secrets.
- **The shape of each value.** Each value must match its setting:
  - a path, in printable ASCII without spaces or quotes;
  - a port number;
  - a project name, of `[a-z0-9_-]`;
  - a bind address, which must be an IPv4 or IPv6 address (not `0.0.0.0` or `::`) or a host name.

  Anything else is refused, and nothing is written until every value passes.
- **Keys.** `.env` holds only `KEY=value` lines with the keys `.env.example` names, each once. An `export` line is
  refused by its line number; an unknown key, or a key set twice, by name.
- **The project's volumes.** With no `.env`, `up.sh` refuses to start while the Compose project's volumes exist.
  They hold data encrypted or protected by the old secrets.
- **Symlinks.** `up.sh` rewrites `.env` as a regular file, so a symlinked `.env` stops being shared with the file
  it pointed to.

`scripts/up.sh` refuses a Compose project name that another checkout's stack already uses. This settings step has
no unit test; agent reviewers probed it with a fake `docker` (those probes are not in this repository).

## The cost ledger

The gateway writes one row per model call to `ledger.jsonl` in `COST_LEDGER_DIR`. The default is
`data/runtime/costs/`, which git ignores. The month's cap counts every row of the current month in that file, so
point every checkout that shares one API key at the same folder. The tracked `data/costs/ledger.jsonl` is the record
of the author's own runs of this project.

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
`rules/sources.json`, and checks its sha256. If the download fails, or the sha256 differs, `up.sh` stops and says
where to place the file by hand. There is no degraded mode. `CPM_WORKBOOK` names another copy.

## Network and ports

Everything binds `127.0.0.1` unless `BIND_ADDR` names another address. Three ports are published, all by the edge:

| Port | Serves |
|---|---|
| 8866 | n8n: the editor and the two forms |
| 8867 | the reviewer's screens |
| 8868 | the old system's screens, with a fixed test sign-in (`services/legacy/legacy.py`); they hold only invented records |

`scripts/check-listeners.sh` fails on any listener on `0.0.0.0`, `::` or `*`. `scripts/check-egress.sh` probes
each service with a TCP connection to the model host's address. It must connect only from the gateway, and it
fails when a probe did not run. Neither check has failed on a real start, so their failure paths are known by
reading the scripts, not by a run.

What leaves the machine:

- **At run time:** only the gateway's model calls.
- **At start:**
  - pulling the images;
  - the two image builds, which install packages from PyPI;
  - the one-time workbook fetch;
  - the egress check: the gateway looks up the model host's address and opens a TCP connection to it on port 443,
    sending no data.
- **Blocked by the network:** n8n's one fetch from its own servers at start, which it tries even with its
  diagnostics, version notices and templates turned off (`docs/n8n-notes.md`).
- **The edge:** it has a route out, as every container that publishes a port does, but its code opens no
  connection.

## Requests by hand

The invented members are in `data/runtime/seed/members.json`, generated by `members/generate.py`, with their member
number, names, date of birth, email and spouse. The desk checks stated facts against that record.

- **Retirement form:** `http://127.0.0.1:8866/form/retirement-request`.
- **Termination form:** `http://127.0.0.1:8866/form/termination-request`.

The form's fields go to the desk directly. Only a non-empty comment box is sent to the model, which reads it for
questions and notes: one call.

The mail catcher publishes no port. Email requests come from the harness, which sends them from inside the stack.

The desk's list is at `http://127.0.0.1:8867/`. Each case's statement is at
`http://127.0.0.1:8867/cases/<n>/statement`.

## Measuring

```
docker compose run --rm tools python -I harness/run.py --split heldout7 --n 60      # retirement
docker compose run --rm tools python -I harness/run.py --split term_heldout2 --n 60 # terminations
docker compose run --rm tools python -I harness/mutated.py --split heldout7         # legal checks on a broken plan
scripts/drill.sh                                                                    # failure drill
scripts/check-listeners.sh; scripts/check-egress.sh                                 # the two checks again
```

- **Model calls.** Each harness run makes up to one model call per email request, plus one per form with a comment.
- **Reports.** The harness writes its report into `docs/measurements/`, as a page and a JSON file. A rerun skips
  forms already submitted on the same stack.
- **The drill.** It prints its steps to the terminal and writes no file. The drill reports in
  `docs/measurements/` were saved from that output. The drill approves one case in the reviewer's queue.

## Stopping

- `docker compose down` stops the stack and keeps its data.
- `docker compose down -v` also deletes the named volumes: the n8n database (PostgreSQL), n8n's own data and Redis.
  The desk's case database and the old system's files live under `data/runtime/` and stay. Move them aside for an
  empty start.

## Unit tests

```
RULES=rules python3 -I -m unittest discover -s tests
python3 -I -m unittest discover -s verify
```

The value tests read the workbook from `CPM_WORKBOOK`, by default `data/runtime/sources/cia/cpm2014-tables1.xlsx`
(where `up.sh` puts it). Without it, the five that compute a commuted value are reported as skipped, never as passed.
`tools/check_secrets.py` runs before every commit (`.githooks/pre-commit`). Use `--all` to check every file.

## Over time

The labelled requests carry dates in late 2026 and 2027:

- **Retirement dates.** A requested retirement date that is not after the day the request is sent is referred.
- **Termination values.** A value needs the bond yields of the month before the last day. The committed yields
  (`rules/rates-statcan.json`) run from May to October 2026.

A rerun later than those dates therefore sends more requests to review than the published tables show.
