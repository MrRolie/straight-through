#!/usr/bin/env bash
# The claim: no service can open a connection out of the machine, except the gateway (model calls) and the
# edge forwarder (it must sit on a network with an outbound path to publish ports; its code opens none).
# 1. Structure: every other service is attached only to the internal network.
# 2. Behaviour: the gateway resolves the model host to an IP; a TCP connection to that IP (no DNS involved)
#    is then tried from every service with an interpreter. It must connect from the gateway (the probe is
#    shown to work) and be blocked from every other. A probe that did not run is a failure, never "blocked".
set -euo pipefail
cd "$(dirname "$0")/.."
grep -q '^COMPOSE_PROJECT_NAME=.' .env 2>/dev/null || { echo "egress check FAILED: no .env with COMPOSE_PROJECT_NAME" >&2; exit 1; }
host=$(python3 -I -c 'import urllib.parse,sys; print(urllib.parse.urlparse(sys.argv[1]).hostname)' \
  "$(grep '^MODEL_BASE_URL=' .env | cut -d= -f2- || true)")
[ -n "$host" ] && [ "$host" != None ] || host=api.openai.com
project=$(docker compose config --format json | python3 -I -c 'import json,sys; print(json.load(sys.stdin)["name"])')
bad=0
for svc in $(docker compose ps --services); do
  cid=$(docker compose ps -q "$svc")
  have=$(docker inspect -f '{{range $k, $v := .NetworkSettings.Networks}}{{$k}} {{end}}' "$cid" | tr ' ' '\n' | sed '/^$/d' | sort | tr '\n' ' ' | sed 's/ $//')
  case "$svc" in
    gateway) want="${project}_egress ${project}_internal" ;;
    edge)    want="${project}_front ${project}_internal" ;;
    *)       want="${project}_internal" ;;
  esac
  if [ "$have" != "$want" ]; then echo "egress check FAILED: $svc is on [$have], expected [$want]" >&2; bad=1; fi
done
ip=$(docker compose exec -T gateway python -c "import socket,sys; print(socket.gethostbyname(sys.argv[1]))" "$host" 2>/dev/null || true)
if ! [[ "$ip" =~ ^[0-9]+\.[0-9]+\.[0-9]+\.[0-9]+$ ]]; then
  echo "egress check FAILED: the gateway could not resolve $host, so the behaviour half cannot run" >&2; exit 1
fi
probe() {  # service, kind -> prints the marker line, returns the probe's exit status
  local out rc
  set +e
  if [ "$2" = node ]; then out=$(docker compose exec -T -e EGRESS_IP="$ip" "$1" node - < scripts/egress_probe.js 2>&1)
  else out=$(docker compose exec -T "$1" "$2" - "$ip" < scripts/egress_probe.py 2>&1); fi
  rc=$?
  set -e
  PROBE_OUT=$(echo "$out" | grep '^EGRESS-PROBE' | head -1)
  return $rc
}
check_blocked() {
  if probe "$1" "$2"; then echo "egress check FAILED: $1 reached $ip:443" >&2; bad=1
  elif [ $? -eq 1 ] && [[ "$PROBE_OUT" == "EGRESS-PROBE blocked"* ]]; then echo "egress blocked: $1 ($PROBE_OUT)"
  else echo "egress check FAILED: the probe did not run in $1 (${PROBE_OUT:-no marker})" >&2; bad=1; fi
}
for pair in n8n:node n8n-worker:node desk:python bot:python3 legacy:python; do check_blocked "${pair%%:*}" "${pair##*:}"; done
if probe gateway python && [[ "$PROBE_OUT" == "EGRESS-PROBE connected"* ]]; then echo "egress open: gateway ($PROBE_OUT)"
else echo "egress check FAILED: the gateway did not connect to $ip, so the probe proves nothing (${PROBE_OUT:-no marker})" >&2; bad=1; fi
if probe edge python && [[ "$PROBE_OUT" == "EGRESS-PROBE connected"* ]]; then echo "egress possible: edge (inbound forwarder; its code opens no outbound connection)"
else echo "note: edge could not reach out (${PROBE_OUT:-no marker})"; fi
exit $bad
