#!/usr/bin/env bash
# The claim: nothing leaves the machine except the gateway's model calls.
# 1. Structure: every service except `gateway` (egress) and `edge` (inbound forwarder) is attached
#    only to the internal network.
# 2. Behaviour: a connection attempt to the model host fails from n8n, its worker, the desk, the
#    robot and the old system, and succeeds from the gateway (so the probe itself is shown to work).
set -euo pipefail
cd "$(dirname "$0")/.."
project=$(docker compose config --format json | python3 -I -c 'import json,sys; print(json.load(sys.stdin)["name"])')
bad=0
for svc in $(docker compose ps --services); do
  cid=$(docker compose ps -q "$svc")
  nets=$(docker inspect -f '{{range $k, $v := .NetworkSettings.Networks}}{{$k}} {{end}}' "$cid")
  case "$svc" in
    gateway) want="${project}_egress ${project}_internal" ;;
    edge)    want="${project}_front ${project}_internal" ;;
    *)       want="${project}_internal" ;;
  esac
  have=$(echo $nets | tr ' ' '\n' | sort | tr '\n' ' ' | sed 's/ $//')
  if [ "$have" != "$want" ]; then echo "egress check FAILED: $svc is on [$have], expected [$want]" >&2; bad=1; fi
done
probe() {  # service, interpreter
  docker compose exec -T "$1" "$2" - < scripts/egress_probe.py >/dev/null 2>&1
}
for pair in n8n:node n8n-worker:node desk:python bot:python3 legacy:python; do
  svc=${pair%%:*}; interp=${pair##*:}
  if [ "$interp" = node ]; then
    if docker compose exec -T "$svc" node -e "require('net').connect({host:'api.openai.com',port:443,timeout:5000}).on('connect',()=>process.exit(0)).on('error',()=>process.exit(1)).on('timeout',()=>process.exit(1))" >/dev/null 2>&1; then
      echo "egress check FAILED: $svc reached the internet" >&2; bad=1
    else echo "egress blocked: $svc"; fi
  else
    if probe "$svc" "$interp"; then echo "egress check FAILED: $svc reached the internet" >&2; bad=1
    else echo "egress blocked: $svc"; fi
  fi
done
if probe gateway python; then echo "egress open: gateway (model calls only)"
else echo "egress check FAILED: the gateway cannot reach the model host, so the probe proves nothing" >&2; bad=1; fi
exit $bad
