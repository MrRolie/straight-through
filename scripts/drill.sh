#!/usr/bin/env bash
# Failure drill against the running stack. Exits non-zero at the first step that does not hold.
#  1. the robot is down: a clean request fails, and the error path marks THAT case failed;
#  2. the robot is back: a re-drive resumes the case from its recorded state and it is sent;
#  3. the same message again: stopped as a duplicate, nothing entered twice;
#  4. a reviewer approves a queued case: n8n resumes it and it is sent;
#  5. a message the trigger skipped makes the mailbox reconciliation refuse, until it is taken;
#  6. the mailbox and the reviewer's queue reconcile with the desk.
set -euo pipefail
cd "$(dirname "$0")/.."
mid="<drill-$(date -u +%Y%m%dT%H%M%SZ)@harness.example.test>"
t() { docker compose run --rm --no-deps -T tools python -I harness/drill.py "$@" 2>&1 | grep -v -E 'Container|^$'; }
docker compose stop bot >/dev/null 2>&1
trap 'docker compose start bot >/dev/null 2>&1' EXIT
t send "$mid"
t expect-failed "$mid"
docker compose start bot >/dev/null 2>&1
docker compose exec -T bot python3 -c "import urllib.request,time
for i in range(60):
    try: urllib.request.urlopen('http://localhost:8080/health'); break
    except Exception: time.sleep(2)"
t redrive "$mid"
t duplicate "$mid"
t approve "$mid"
t lost-message "<lost-$(date -u +%Y%m%dT%H%M%SZ)@harness.example.test>"
t reconcile "$mid"
echo "drill: all steps held"
