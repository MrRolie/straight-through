#!/usr/bin/env bash
# Fail if any port this project publishes listens on all interfaces (0.0.0.0, ::, *),
# by Docker's own record and by the host's socket table.
set -euo pipefail
cd "$(dirname "$0")/.."
command -v ss >/dev/null || { echo "listener check FAILED: ss is not installed, the host half cannot run" >&2; exit 1; }
grep -q '^COMPOSE_PROJECT_NAME=.' .env 2>/dev/null || { echo "listener check FAILED: no .env with COMPOSE_PROJECT_NAME" >&2; exit 1; }
pubs=$(docker compose ps --format json | python3 -I scripts/published_ports.py)
[ -n "$pubs" ] || { echo "listener check FAILED: nothing published, nothing to check" >&2; exit 1; }
bad=0
while IFS='|' read -r addr port; do
  case "$addr" in
    0.0.0.0|::|"*"|"") echo "listener check FAILED: :$port published on all interfaces ($addr)" >&2; bad=1 ;;
    *) echo "listener ok: $addr:$port" ;;
  esac
  if ss -ltnH "sport = :$port" | awk '{print $4}' | grep -qE '^(0\.0\.0\.0|\*|\[::\]):'; then
    echo "listener check FAILED: host socket table shows :$port on all interfaces" >&2; bad=1
  fi
done <<< "$pubs"
exit $bad
