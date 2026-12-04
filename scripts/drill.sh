#!/usr/bin/env bash
# Failure drill against the running stack. Each step checks what it guards and the drill stops at the first
# that does not hold (exit 1).
#   robot down          a request fails, the error path marks THAT case failed; re-driven once back, it is sent
#                       (a web form with no comments, as every step that needs a send with no person: no model reads it)
#   old system down     the robot cannot read the screens: the case fails (never "member not found"); re-drive
#   same second         one message delivered twice within a second: one case, one model call, one statement (or,
#                       routed to a person on the model's reading, none: either holds, and the step says which)
#   finished duplicate  the same message after the case is sent: stopped
#   resend, new id      the member sends the request again: a second case, to review as a possible duplicate
#   foreign reference   a dossier under our reference for another member: the robot refuses
#   lease               a second pass over a case another pass holds is refused (busy); a step from the wrong
#                       state is refused (409) and changes nothing
#   stalled             a case nothing moves on is found by the sweep and marked failed
#   stalled (cont.)     a case held by a live lease is not swept
#   guards              the reviewer's screens answer 401 without the reviewer's sign-in; signed in, an approval
#                       without its token is refused and no API is served; the process-case webhook refuses a
#                       missing or wrong token
#   approve             a reviewer approves: n8n resumes it and it is sent; a second submit is refused
#   status, lost        the old system writes the member's status change, then answers "busy" (R92): the robot reads
#                       the status again, finds its change on the file and writes nothing more; one change, one statement
#   status, busy        every status confirm answers "busy" before its write: the case fails at that step, entered,
#                       its status unchanged and nothing mailed; re-driven once the old system answers: one change, one
#                       statement
#   lost message        a message the trigger skipped makes the mailbox reconciliation refuse, until taken
#   reconcile           mailbox and reviewer's queue match the desk
set -euo pipefail
cd "$(dirname "$0")/.."
grep -q '^COMPOSE_PROJECT_NAME=.' .env 2>/dev/null || { echo "drill: no .env with COMPOSE_PROJECT_NAME; refusing to act on another project" >&2; exit 1; }
t() { echo "== $*"; docker compose run --rm --no-deps -T tools python -I harness/drill.py "$@" 2>&1 | grep -v -E 'Container|^$'; }
up() { docker compose start "$1" >/dev/null 2>&1; docker compose up -d --wait "$1" >/dev/null 2>&1; }
# the old system with the drill's status knob (services/legacy/legacy.py STATUS_CONFIRM_BUSY): "" is off
legacy() { LEGACY_STATUS_CONFIRM_BUSY="$1" docker compose up -d --wait legacy >/dev/null 2>&1; }
trap 'legacy ""; docker compose start bot legacy >/dev/null 2>&1; docker compose run --rm --no-deps -T tools python -I harness/drill.py end >/dev/null 2>&1 || true' EXIT
t begin
docker compose stop bot >/dev/null 2>&1;    t outage-send robot;  up bot;    t outage-redrive robot
docker compose stop legacy >/dev/null 2>&1; t outage-send legacy; up legacy; t outage-redrive legacy
t same-second
t duplicate-finished
t resend-new-id
t foreign-ref
t lease
t stalled
t guards
t approve
legacy after;  t status-lost
legacy before; t status-busy-send
legacy "";     t status-busy-redrive
t lost-message
t reconcile
t end
echo "drill: every step held"
