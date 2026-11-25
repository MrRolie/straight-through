#!/usr/bin/env bash
# One command: generate local secrets if missing, build and start every service, load the
# workflows, then check that no port is open on all interfaces and nothing but the gateway
# can reach outside.
#   MODEL_KEY_FILE=/path/to/key scripts/up.sh   (first run; BIND_ADDR defaults to 127.0.0.1;
#   N8N_PORT, DESK_PORT, LEGACY_PORT default to 8866-8868)
set -euo pipefail
cd "$(dirname "$0")/.."
N8N_IMAGE=n8nio/n8n:2.49.6@sha256:a1a9955a4a9e5dd9fa65a62f59e0751351b45b9e5cd2c17e6e330a8d0026cad8

ST_CONFIG="${ST_CONFIG:-$HOME/.config/straight-through}"
mkdir -p -m 700 "$ST_CONFIG"
( umask 077
  [ -s "$ST_CONFIG/n8n_encryption_key" ] || head -c 32 /dev/urandom | base64 | tr -d '\n' > "$ST_CONFIG/n8n_encryption_key"
  [ -s "$ST_CONFIG/owner_password" ] || head -c 18 /dev/urandom | base64 | tr -d '/+=\n' > "$ST_CONFIG/owner_password"
  [ -s "$ST_CONFIG/pg_password" ] || head -c 18 /dev/urandom | base64 | tr -d '/+=\n' > "$ST_CONFIG/pg_password"
  [ -s "$ST_CONFIG/webhook_token" ] || head -c 24 /dev/urandom | base64 | tr -d '/+=\n' > "$ST_CONFIG/webhook_token"
  [ -s "$ST_CONFIG/reviewer_password" ] || head -c 18 /dev/urandom | base64 | tr -d '/+=\n' > "$ST_CONFIG/reviewer_password" )
chmod 644 "$ST_CONFIG/pg_password"   # read by the database's own user in its container; the folder stays 700

if [ ! -f .env ]; then
  [ -n "${MODEL_KEY_FILE:-}" ] && [ -r "$MODEL_KEY_FILE" ] || { echo "Set MODEL_KEY_FILE to a readable file holding your model key." >&2; exit 1; }
  hash=$(docker run --rm -i --network none --entrypoint node "$N8N_IMAGE" -e \
    "let s='';process.stdin.on('data',d=>s+=d).on('end',()=>console.log(require('/usr/local/lib/node_modules/n8n/node_modules/bcryptjs').hashSync(s.trim(),10)))" \
    < "$ST_CONFIG/owner_password")
  token=$(head -c 24 /dev/urandom | base64 | tr -d '/+=\n')
  ( umask 077
    sed -e "s|^BIND_ADDR=.*|BIND_ADDR=${BIND_ADDR:-127.0.0.1}|" \
        -e "s|^MODEL_KEY_FILE=.*|MODEL_KEY_FILE=${MODEL_KEY_FILE}|" \
        -e "s|^ST_CONFIG=.*|ST_CONFIG=${ST_CONFIG}|" \
        -e "s|^N8N_OWNER_PASSWORD_HASH=.*|N8N_OWNER_PASSWORD_HASH='${hash}'|" \
        -e "s|^RUNNERS_TOKEN=.*|RUNNERS_TOKEN=${token}|" \
        -e "s|^N8N_PORT=.*|N8N_PORT=${N8N_PORT:-8866}|" \
        -e "s|^DESK_PORT=.*|DESK_PORT=${DESK_PORT:-8867}|" \
        -e "s|^LEGACY_PORT=.*|LEGACY_PORT=${LEGACY_PORT:-8868}|" \
        -e "s|^COMPOSE_PROJECT_NAME=.*|COMPOSE_PROJECT_NAME=${COMPOSE_PROJECT_NAME:-straight-through-desk}|" \
        -e "s|^COST_LEDGER_DIR=.*|COST_LEDGER_DIR=${COST_LEDGER_DIR:-}|" \
        -e "s|^CPM_WORKBOOK=.*|CPM_WORKBOOK=${CPM_WORKBOOK:-}|" .env.example > .env )
fi

# The tools container writes reports into this checkout as its owner.
for kv in "HOST_UID=$(id -u)" "HOST_GID=$(id -g)"; do
  grep -q "^${kv%%=*}=." .env || ( umask 077; grep -v "^${kv%%=*}=" .env > .env.tmp; echo "$kv" >> .env.tmp; mv .env.tmp .env )
done

# The CIA's mortality workbook for the s. 72 check: read at run time, never committed. Fetched if absent; a file
# whose sha256 differs from rules/sources.json is refused (checked before Docker mounts it).
wb="${CPM_WORKBOOK:-$(grep '^CPM_WORKBOOK=' .env | cut -d= -f2- || true)}"
wb="${wb:-data/runtime/sources/cia/cpm2014-tables1.xlsx}"
read -r src_url want < <(python3 -I -c 'import json; s = json.load(open("rules/sources.json"))["cpm2014_tables1"]; print(s["url"], s["sha256"])')
if [ ! -f "$wb" ]; then
  url="${CPM_WORKBOOK_URL:-$src_url}"
  echo "fetching the CIA's CPM2014 workbook into $wb (not committed; terms in docs/data-licences.md)"
  mkdir -p "$(dirname "$wb")"
  curl -fsSL --max-time 60 -o "$wb.part" "$url" || { echo "could not fetch $url: place the workbook at $wb by hand" >&2; exit 1; }
  got=$(sha256sum "$wb.part" | cut -d' ' -f1)
  [ "$got" = "$want" ] || { echo "the fetched workbook has sha256 $got, not $want (rules/sources.json): refused, left at $wb.part" >&2; exit 1; }
  mv "$wb.part" "$wb"
fi
got=$(sha256sum "$wb" | cut -d' ' -f1)
[ "$got" = "$want" ] || { echo "$wb has sha256 $got, not $want (rules/sources.json): refused" >&2; exit 1; }

mkdir -p data/runtime/{seed,legacy,desk,shots} data/costs
grep -q '^COMPOSE_PROJECT_NAME=.' .env || { echo ".env has no COMPOSE_PROJECT_NAME" >&2; exit 1; }
# Two checkouts must never drive one stack: refuse a project name another directory's compose file already uses.
project=$(grep '^COMPOSE_PROJECT_NAME=' .env | cut -d= -f2-)
other=$(docker compose ls -a --format json | python3 -I -c 'import json, sys
name, mine = sys.argv[1], sys.argv[2]
for p in json.load(sys.stdin):
    if p["Name"] == name and mine not in p["ConfigFiles"].split(","):
        print(p["ConfigFiles"])' "$project" "$PWD/compose.yaml")
[ -z "$other" ] || { echo "the Compose project '$project' belongs to $other: set another COMPOSE_PROJECT_NAME in .env" >&2; exit 1; }
[ -s data/runtime/seed/members.json ] || python3 -I members/generate.py --out data/runtime/seed/members.json

docker compose up -d --build --wait --wait-timeout 300

docker compose exec -T n8n n8n import:credentials --input=/import/credentials/local-mail.json >/dev/null 2>&1
# The webhook token's credential is built here from the generated file and piped in: it is never written
# into the repository or a file inside a container.
python3 -I -c 'import json,sys; print(json.dumps([{"id": "StLocalHook00001", "name": "local desk webhook token",
  "type": "httpHeaderAuth", "data": {"name": "X-Desk-Token", "value": open(sys.argv[1]).read().strip()}}]))' \
  "$ST_CONFIG/webhook_token" | docker compose exec -T n8n n8n import:credentials --input=/dev/stdin >/dev/null 2>&1
docker compose exec -T n8n n8n import:workflow --separate --input=/import/workflows >/dev/null 2>&1
for id in StDeskErrors0001 StProcessCase001 StDeskIntake0001; do
  docker compose exec -T n8n n8n publish:workflow --id="$id" >/dev/null 2>&1
done

scripts/check-listeners.sh
scripts/check-egress.sh
set -a; . ./.env; set +a
echo "n8n editor:   http://${BIND_ADDR}:${N8N_PORT}/   (owner ${N8N_OWNER_EMAIL}; password in ${ST_CONFIG}/owner_password)"
echo "request form: http://${BIND_ADDR}:${N8N_PORT}/form/retirement-request"
echo "desk:         http://${BIND_ADDR}:${DESK_PORT}/   (sign in as reviewer; password in ${ST_CONFIG}/reviewer_password)"
echo "old system:   http://${BIND_ADDR}:${LEGACY_PORT}/"
