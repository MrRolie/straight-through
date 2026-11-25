# n8n: what its own pages say (read 2026-11-25)

Each line was read on n8n's public pages on the date above. Re-read a page before relying on it after an upgrade.

## Licence

- Source: `LICENSE.md` in the n8n repository (https://github.com/n8n-io/n8n/blob/master/LICENSE.md), the
  Sustainable Use License v1.0.
- Grant: "a non-exclusive, royalty-free, worldwide, non-sublicensable, non-transferable license to use, copy,
  distribute, make available, and prepare derivative works of the software, in each case subject to the
  limitations below."
- Limitation: "You may use or modify the software only for your own internal business purposes or for
  non-commercial or personal use. You may distribute the software or provide it to others only if you do so free
  of charge for non-commercial purposes."
- Files with `.ee.` in the name or `.ee` in a directory name are under n8n's Enterprise licence, not this one.
- What this project does with it: runs the unmodified official image for a personal, non-commercial demonstration. The
  repository holds its own workflow files and its own code, and a compose file that pulls n8n's image; it does not
  copy or redistribute n8n. This is a reading of the licence text, not legal advice.

## Version and images

- Stable on 2026-11-25: 2.49.6 (docs banner "Current `stable`: 2.49.6", GitHub `stable` tag). The 3.x line is
  "currently available as an early access release" (v3.0 breaking-changes page).
- Official compose file (`docker/get-n8n-compose.yml`): `docker.io/n8nio/n8n:${N8N_VERSION}`, with the note to
  pin "the latest stable release". Task runner sidecar `ghcr.io/n8n-io/runners:${N8N_VERSION}` ("Runs user code
  from Code nodes"); its version must match n8n's.
- Task runners: internal mode is "deprecated from n8n 3.0" and "isn't recommended for production". This project
  runs the external sidecar.

## Workflows as files

- `n8n export:workflow --id=<ID> --output=file.json` (also `--all`, `--pretty`, `--separate`, `--backup`).
- `n8n import:workflow --input=file.json` or `--separate --input=<dir>`. IDs are kept: "If you have workflows and
  credentials with the same IDs in your existing database, they will be overwritten."
- "By default, `import:workflow` deactivates every imported workflow." Activation: `n8n publish:workflow --id=<ID>`
  (`update:workflow --active` is deprecated from 2.0). Applied without a restart while the publication service
  is on (the default; it checks every 15 seconds).
- Free edition: Git version control is not included, so the exported files in this repository are the version
  control.

## Credentials and the model key

- `import:credentials --input=file.json` exists, and `CREDENTIALS_OVERWRITE_DATA` / `_FILE` pre-fills credential
  fields. Neither is used for the model key.
- The OpenAI credential page lists only an API key and an organization ID; a custom base URL is not documented.
- Decision: no model credential exists in n8n at all. Workflows call a local gateway container with the HTTP
  Request node; the gateway reads the key from a mounted secret file, makes the model call and counts its cost.
  Consequence for the write-up: this project does not use n8n's built-in AI nodes, and the README must not say
  it does.

## Settings from files, owner account, quiet instance

- "You can append `_FILE` to individual environment variables to provide their configuration in a separate
  file". Named on the page: `DB_POSTGRESDB_PASSWORD_FILE`, `CREDENTIALS_OVERWRITE_DATA_FILE` and the other
  `DB_POSTGRESDB_*_FILE`. `N8N_ENCRYPTION_KEY_FILE` is not named; it rests on the general sentence and is checked
  at first start.
- Owner from environment (from 2.17.0): `N8N_INSTANCE_OWNER_MANAGED_BY_ENV`, `N8N_INSTANCE_OWNER_EMAIL`,
  `N8N_INSTANCE_OWNER_FIRST_NAME`, `N8N_INSTANCE_OWNER_LAST_NAME`, `N8N_INSTANCE_OWNER_PASSWORD_HASH` (bcrypt;
  "Setting a plaintext password breaks login").
- Off: `N8N_DIAGNOSTICS_ENABLED=false`, `N8N_VERSION_NOTIFICATIONS_ENABLED=false`, `N8N_TEMPLATES_ENABLED=false`,
  `N8N_PERSONALIZATION_ENABLED=false`, `N8N_HIRING_BANNER_ENABLED=false`.
- `N8N_LISTEN_ADDRESS` defaults to `::` (all interfaces); the published port is bound by Docker to one address.
  `N8N_SECURE_COOKIE` defaults to `true` (HTTPS only); plain HTTP on a private address needs `false`.

## Evaluations

- Light evaluations: "Self-hosted: Registered Community, Business, Enterprise". Metric-based: Enterprise, or one
  workflow on Registered Community. Registration needs an email, which this project does not give.
- Decision: the labelled-set measurement is this repository's own harness, outside n8n.

## Building blocks used

- Queue mode is in the free edition; it needs Redis and Postgres, `EXECUTIONS_MODE=queue` on main and workers,
  and the same encryption key everywhere.
- Error workflow: set per workflow in Workflow Settings, starts with the Error Trigger. Node settings: Retry On
  Fail; On Error: Stop Workflow, Continue, or Continue (using error output).
- Form Trigger (Form Path in `parameters.options.path` from node version 2.2) and Email Trigger (IMAP) are core
  nodes. Wait node resumes On Webhook Call (`$execution.resumeUrl`) or On Form Submitted, with no outside service.
- Execution data is saved in the database by default (`EXECUTIONS_DATA_SAVE_ON_SUCCESS=all`), which is why no
  secret may pass through a node's data.

## Observed: an outbound call the switches do not cover (2026-11-25)

With every switch above off, n8n 2.49.6 still tried to fetch `https://api.n8n.io/api/mcp-servers` at start
("Error fetching from Strapi API"). On this project's internal network the lookup failed (`EAI_AGAIN`), and n8n
logged "A system task run failed" and carried on. This is why the claim that nothing leaves the machine rests on
the network (`scripts/check-egress.sh`), not on settings.
