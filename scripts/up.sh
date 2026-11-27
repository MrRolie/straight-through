#!/usr/bin/env bash
# One command: settle .env and the local secrets, build and start every service, load the workflows, then check
# that no port is open on all interfaces and nothing but the gateway can reach outside.
#   MODEL_KEY_FILE=/path/to/key scripts/up.sh
set -euo pipefail
cd "$(dirname "$0")/.."
N8N_IMAGE=n8nio/n8n:2.49.6@sha256:a1a9955a4a9e5dd9fa65a62f59e0751351b45b9e5cd2c17e6e330a8d0026cad8
envget() { grep -m1 "^$1=" .env | cut -d= -f2- || true; }     # .env is read, never run as shell

# .env and the secrets. Every value is checked before anything is written; a refused value is never written.
# A setting comes from the environment, else .env, else its default; ST_CONFIG, once set, never changes.
# A generated value or secret is made only when missing and never replaced; a missing secret is refused, not
# made, while the project's volumes exist (they hold data encrypted or protected by the old one).
N8N_IMAGE="$N8N_IMAGE" python3 -I - <<'PY'
import os, re, secrets, subprocess, sys
def refuse(msg):
    sys.exit(f"up.sh: {msg}; nothing was changed.")
def read(path):
    return [x.rstrip("\n") for x in open(path, encoding="utf-8")]
had = os.path.exists(".env")
lines = read(".env" if had else ".env.example")
cur = {x.split("=", 1)[0]: x.split("=", 1)[1] for x in lines if "=" in x and not x.startswith("#")}
defaults = {"COMPOSE_PROJECT_NAME": "straight-through-desk", "BIND_ADDR": "127.0.0.1", "N8N_PORT": "8866",
            "DESK_PORT": "8867", "LEGACY_PORT": "8868", "MODEL_KEY_FILE": "",
            "ST_CONFIG": os.path.expanduser("~/.config/straight-through"), "COST_LEDGER_DIR": "", "CPM_WORKBOOK": ""}
new = dict(cur)
for k, d in defaults.items():
    new[k] = os.environ.get(k) or cur.get(k) or d
if had and cur.get("ST_CONFIG") and new["ST_CONFIG"] != cur["ST_CONFIG"]:
    refuse("ST_CONFIG in the environment differs from the one in .env; it is set once (a new folder would mean new "
           "secrets for the existing data)")
for k, v in new.items():
    if k != "N8N_OWNER_PASSWORD_HASH" and re.search(r"[\s'\"#$`]", v):
        refuse(f"{k} holds a quote, '#', whitespace, '$' or a backtick, which .env cannot carry as is")
cfg, here = new["ST_CONFIG"], os.path.realpath(".")
if not os.path.isabs(cfg):
    refuse("ST_CONFIG must be an absolute path")
if os.path.commonpath([os.path.realpath(cfg), here]) == here:
    refuse("ST_CONFIG must be outside this checkout")
key = new["MODEL_KEY_FILE"]
if not (key and os.path.isfile(key) and os.access(key, os.R_OK)):
    refuse("set MODEL_KEY_FILE (in .env or the environment) to the path of a readable file holding your model key")
new["RUNNERS_TOKEN"] = new.get("RUNNERS_TOKEN") or secrets.token_urlsafe(24)
new["HOST_UID"] = new.get("HOST_UID") or str(os.getuid())
new["HOST_GID"] = new.get("HOST_GID") or str(os.getgid())

names = ["n8n_encryption_key", "owner_password", "pg_password", "webhook_token", "reviewer_password"]
missing = [n for n in names if not os.path.isfile(os.path.join(cfg, n)) or not os.path.getsize(os.path.join(cfg, n))]
if missing:
    vols = subprocess.run(["docker", "volume", "ls", "-q", "--filter",
                           f"label=com.docker.compose.project={new['COMPOSE_PROJECT_NAME']}"],
                          capture_output=True, text=True, check=True).stdout.split()
    if vols:
        refuse(f"{', '.join(missing)} missing from ST_CONFIG while the project's volumes exist; restore the files, "
               "or remove the volumes (docker compose down -v) to start empty")
os.makedirs(cfg, mode=0o700, exist_ok=True)
os.chmod(cfg, 0o700)
old = os.umask(0o077)
for n in missing:
    with open(os.path.join(cfg, n), "w") as f:
        f.write(secrets.token_urlsafe(32 if n == "n8n_encryption_key" else 18))
os.umask(old)
for n in names:   # the database's own user reads pg_password in its container; the folder keeps it from others
    os.chmod(os.path.join(cfg, n), 0o644 if n == "pg_password" else 0o600)
if not re.match(r"'?\$2", new.get("N8N_OWNER_PASSWORD_HASH", "")):
    with open(os.path.join(cfg, "owner_password"), "rb") as pw:
        h = subprocess.run(["docker", "run", "--rm", "-i", "--network", "none", "--entrypoint", "node", os.environ["N8N_IMAGE"],
                            "-e", "let s='';process.stdin.on('data',d=>s+=d).on('end',()=>console.log(require("
                            "'/usr/local/lib/node_modules/n8n/node_modules/bcryptjs').hashSync(s.trim(),10)))"],
                           stdin=pw, capture_output=True, text=True, check=True).stdout.strip()
    if not h.startswith("$2"):
        sys.exit("up.sh: the n8n image gave no password hash")
    new["N8N_OWNER_PASSWORD_HASH"] = f"'{h}'"

out = [f"{x.split('=', 1)[0]}={new[x.split('=', 1)[0]]}" if "=" in x and not x.startswith("#") else x for x in lines]
out += [f"{k}={v}" for k, v in new.items() if k not in cur]
old = os.umask(0o077)
with open(".env.tmp", "w", encoding="utf-8") as f:
    f.write("\n".join(out) + "\n")
os.umask(old)
os.chmod(".env.tmp", 0o600)
os.replace(".env.tmp", ".env")
PY
ST_CONFIG="$(envget ST_CONFIG)"

# The CIA's mortality workbook for the s. 72 check: read at run time, never committed. Fetched if absent; a file
# whose sha256 differs from rules/sources.json is refused (checked before Docker mounts it).
wb="$(envget CPM_WORKBOOK)"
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
# Two checkouts must never drive one stack: refuse a project name another directory's compose file already uses.
project=$(envget COMPOSE_PROJECT_NAME)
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
a=$(envget BIND_ADDR); n=$(envget N8N_PORT)
echo "n8n editor:   http://$a:$n/   (owner $(envget N8N_OWNER_EMAIL); password in $ST_CONFIG/owner_password)"
echo "request form: http://$a:$n/form/retirement-request"
echo "termination:  http://$a:$n/form/termination-request"
echo "desk:         http://$a:$(envget DESK_PORT)/   (sign in as reviewer; password in $ST_CONFIG/reviewer_password)"
echo "old system:   http://$a:$(envget LEGACY_PORT)/"
