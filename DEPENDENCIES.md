# Dependencies

Few, each with its reason. Images are pinned by digest in `compose.yaml` and the Dockerfiles.

## Container images

| Image | Digest | Why |
|---|---|---|
| `n8nio/n8n:2.49.6` | `sha256:a1a9955a4a9e5dd9fa65a62f59e0751351b45b9e5cd2c17e6e330a8d0026cad8` | the workflow engine (main and worker); 2.49.6 was the stable release on 2026-11-25 |
| `ghcr.io/n8n-io/runners:2.49.6` | `sha256:dde28472eab4e118119d44bedad2561ab40fad6a208bbaeec664f3caad8b2bc8` | n8n's external task runner, which runs Code-node code outside the n8n process; its version must match n8n's |
| `redis:8.2-alpine` | `sha256:da23c2478319ceb4903857d77a2fd7aa5137d9e9d4c8165dafbacedac6403e95` | the queue between n8n's main process and its worker (queue mode) |
| `postgres:18` | `sha256:f5cbc081c25690710f3fc6f4c61a7565382bae01ca0d0f2028a53d7926b85a20` | n8n's database (queue mode requires it) |
| `greenmail/standalone:2.1.15` | `sha256:309ba544ea482e5d4265d09921cdab07c8dad2cc4481d715c9b8ff5d3f0a149f` | a local mail server: SMTP in, IMAP for n8n's mail trigger; nothing is delivered outside |
| `mcr.microsoft.com/playwright/python:v1.64.1-noble` | `sha256:330d401ae23c905896a0c26c66c36fc971b621519e7b11b435a8328d7bf6e031` | a browser for the robot that operates the old system's screens and prints statements to PDF |
| `python:3.12-slim` | `sha256:2f17fc044b579bab302c2e8054d3a686e2cb9a83de48e70534b94cd8ebbe06a9` | runs the desk, the gateway, the old system, the edge forwarder and the tools; all standard library except below |

## Python packages

| Package | Version | Where | Why |
|---|---|---|---|
| `playwright` | 1.64.1 | robot image | drives the browser; must match the image's browser build |
| `psycopg[binary]` | 3.2.13 (with `psycopg-binary` 3.2.13, `typing_extensions` 4.16.0) | desk image | reads n8n's waiting executions to reconcile the reviewer's queue |

Tests use the standard library's `unittest`. No npm package and no n8n community node is used.

The desk and the harness date receipts in Québec time (`zoneinfo`, `docs/termination.md` 12.3): they need the
operating system's time-zone database, which the `python:3.12-slim` image carries. Without it `zoneinfo` raises, and
the step fails instead of misdating.
