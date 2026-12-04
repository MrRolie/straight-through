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
import ipaddress, os, re, secrets, subprocess, sys
PATHS = r"[A-Za-z0-9._/+,:@%=~-]*"          # printable ASCII path characters; empty means the default
SHAPES = {                                  # what each setting may hold: an allowlist, matched whole
    "COMPOSE_PROJECT_NAME": (r"[a-z0-9][a-z0-9_-]*", "lower-case letters, digits, '_' and '-'"),
    "N8N_PORT": (r"[1-9][0-9]{0,4}", "a port number"), "DESK_PORT": (r"[1-9][0-9]{0,4}", "a port number"),
    "LEGACY_PORT": (r"[1-9][0-9]{0,4}", "a port number"),
    "MODEL_KEY_FILE": (PATHS, "a path"), "ST_CONFIG": (PATHS, "a path"), "COST_LEDGER_DIR": (PATHS, "a path"),
    "CPM_WORKBOOK": (PATHS, "a path"),
    "MODEL_BASE_URL": (r"https?://[A-Za-z0-9._~:/?&=%+-]+", "an http(s) URL"),
    "MODEL_NAME": (r"[A-Za-z0-9._:-]+", "a model name"), "MODEL_REASONING_EFFORT": (r"[a-z]+", "a lower-case word"),
    "ANSWER_MODEL_NAME": (r"[A-Za-z0-9._:-]*", "a model name, or empty"),
    "SIGN_OFF_EVERY_CASE": (r"[01]?", "0 or 1 (empty: 0)"),
    "N8N_OWNER_EMAIL": (r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+", "an email address"),
    "RUNNERS_TOKEN": (r"[A-Za-z0-9_-]*", "a token"), "HOST_UID": (r"[0-9]*", "a number"),
    "HOST_GID": (r"[0-9]*", "a number"),
}
BCRYPT = r"'?\$2[aby]?\$[0-9]{2}\$[./A-Za-z0-9]+'?"
HOST = r"(?=.{1,253}$)[A-Za-z0-9]([A-Za-z0-9-]{0,61}[A-Za-z0-9])?(\.[A-Za-z0-9]([A-Za-z0-9-]{0,61}[A-Za-z0-9])?)*"


def bind_ok(v):
    """An IPv4 or IPv6 address (IPv6 bare or in brackets) that is not the unspecified one, or a host name."""
    try:
        return not ipaddress.ip_address(v[1:-1] if v.startswith("[") and v.endswith("]") else v).is_unspecified
    except ValueError:
        return re.fullmatch(HOST, v) is not None and not re.fullmatch(r"[0-9.]+", v)
NAMES = ["n8n_encryption_key", "owner_password", "pg_password", "webhook_token", "reviewer_password"]


class Refused(Exception):
    pass


def refuse(msg):
    raise Refused(msg + "; nothing was changed")


def parse(path):
    """KEY=value lines, comments and blank lines; anything else, or a key set twice, is refused by name."""
    try:
        lines = open(path, encoding="utf-8").read().splitlines()
    except FileNotFoundError:
        refuse(f"{path} is missing")
    except UnicodeDecodeError:
        refuse(f"{path} is not UTF-8 text")
    vals = {}
    for i, x in enumerate(lines, 1):
        if not x.strip() or x.startswith("#"):
            continue
        m = re.fullmatch(r"([A-Z_][A-Z0-9_]*)=(.*)", x)
        if not m:
            refuse(f"{path} line {i} is not KEY=value (no 'export', no space before '=')")
        if m[1] in vals:
            refuse(f"{path} sets {m[1]} twice")
        vals[m[1]] = m[2]
    return lines, vals


def volumes(project):
    r = subprocess.run(["docker", "volume", "ls", "-q", "--filter", f"label=com.docker.compose.project={project}"],
                       capture_output=True, text=True)
    if r.returncode:
        refuse("could not list the project's Docker volumes (is Docker running?)")
    return r.stdout.split()


def main():
    _, known = parse(".env.example")
    had = os.path.lexists(".env")
    lines, cur = parse(".env" if had else ".env.example")
    unknown = sorted(set(cur) - set(known))
    if unknown:
        refuse(f".env sets {', '.join(unknown)}, which .env.example does not name")
    defaults = {"COMPOSE_PROJECT_NAME": "straight-through-desk", "BIND_ADDR": "127.0.0.1", "N8N_PORT": "8866",
                "DESK_PORT": "8867", "LEGACY_PORT": "8868", "MODEL_KEY_FILE": "",
                "ST_CONFIG": os.path.expanduser("~/.config/straight-through"), "COST_LEDGER_DIR": "", "CPM_WORKBOOK": ""}
    new = dict(cur)
    for k, d in defaults.items():
        new[k] = os.environ.get(k) or cur.get(k) or d
    project = new["COMPOSE_PROJECT_NAME"]
    if had and cur.get("ST_CONFIG") and new["ST_CONFIG"] != cur["ST_CONFIG"]:
        refuse("ST_CONFIG in the environment differs from the one in .env; it is set once (a new folder would mean "
               "new secrets for the existing data)")
    for k, v in new.items():                 # the owner hash has its own check below: refilled unless bcrypt
        if k == "BIND_ADDR":
            if not bind_ok(v):
                refuse("BIND_ADDR must be an IPv4 or IPv6 address, not 0.0.0.0 or ::, or a host name")
        elif k != "N8N_OWNER_PASSWORD_HASH":
            shape, what = SHAPES.get(k, (PATHS, "printable ASCII without spaces or quotes"))
            if not re.fullmatch(shape, v) or (shape.startswith("[1-9]") and int(v) > 65535):
                refuse(f"{k} must be {what}")
    cfg, here = new["ST_CONFIG"], os.path.realpath(".")
    if not os.path.isabs(cfg):
        refuse("ST_CONFIG must be an absolute path")
    if os.path.commonpath([os.path.realpath(cfg), here]) == here:
        refuse("ST_CONFIG must be outside this checkout")
    if os.path.realpath(cfg) == os.path.realpath(os.path.expanduser("~")):
        refuse("ST_CONFIG must not be the home folder")
    if os.path.exists(cfg) and not os.path.isdir(cfg):
        refuse("ST_CONFIG names a file, not a folder")
    others = sorted(set(os.listdir(cfg)) - set(NAMES)) if os.path.isdir(cfg) else []
    if others:
        refuse(f"ST_CONFIG already holds {len(others)} other entr{'y' if len(others) == 1 else 'ies'} "
               f"({', '.join(others[:3])}); give the secrets a folder of their own")
    key = new["MODEL_KEY_FILE"]
    if not (key and os.path.isfile(key) and os.access(key, os.R_OK)):
        refuse("set MODEL_KEY_FILE (in .env or the environment) to the path of a readable file holding your model key")
    led = new["COST_LEDGER_DIR"]        # no default: the month's cap sees only the ledger it is given
    if not os.path.isabs(led):
        refuse("set COST_LEDGER_DIR (in .env or the environment) to an absolute folder for the cost ledger, outside "
               "this checkout; every checkout that uses the same model key must name the same folder")
    if not had and volumes(project):
        refuse(f"there is no .env, but the Compose project {project} has volumes; restore the .env they were made "
               f"with, or remove them (docker compose -p {project} down -v) to start empty")
    missing = [n for n in NAMES if not os.path.isfile(os.path.join(cfg, n)) or not os.path.getsize(os.path.join(cfg, n))]
    if missing and volumes(project):
        refuse(f"{', '.join(missing)} missing from ST_CONFIG while the project's volumes exist; restore the files, "
               "or remove the volumes (docker compose down -v) to start empty")
    new["RUNNERS_TOKEN"] = new.get("RUNNERS_TOKEN") or secrets.token_urlsafe(24)
    new["HOST_UID"] = new.get("HOST_UID") or str(os.getuid())
    new["HOST_GID"] = new.get("HOST_GID") or str(os.getgid())

    # Every check has passed: from here on, write.
    os.makedirs(cfg, mode=0o700, exist_ok=True)
    os.chmod(cfg, 0o700)
    old = os.umask(0o077)
    for n in missing:
        with open(os.path.join(cfg, n), "w") as f:
            f.write(secrets.token_urlsafe(32 if n == "n8n_encryption_key" else 18))
    os.umask(old)
    for n in NAMES:   # the database's own user reads pg_password in its container; the folder keeps it from others
        os.chmod(os.path.join(cfg, n), 0o644 if n == "pg_password" else 0o600)
    if not re.fullmatch(BCRYPT, new.get("N8N_OWNER_PASSWORD_HASH", "")):
        with open(os.path.join(cfg, "owner_password"), "rb") as pw:
            h = subprocess.run(["docker", "run", "--rm", "-i", "--network", "none", "--entrypoint", "node",
                                os.environ["N8N_IMAGE"], "-e", "let s='';process.stdin.on('data',d=>s+=d).on('end',"
                                "()=>console.log(require('/usr/local/lib/node_modules/n8n/node_modules/bcryptjs')"
                                ".hashSync(s.trim(),10)))"], stdin=pw, capture_output=True, text=True).stdout.strip()
        if not h.startswith("$2"):
            raise Refused("the n8n image gave no password hash; the secrets are in place, .env is not yet written")
        new["N8N_OWNER_PASSWORD_HASH"] = f"'{h}'"
    out = [f"{x.split('=', 1)[0]}={new[x.split('=', 1)[0]]}" if "=" in x and not x.startswith("#") else x
           for x in lines]
    out += [f"{k}={v}" for k, v in new.items() if k not in cur]
    old = os.umask(0o077)
    with open(".env.tmp", "w", encoding="utf-8") as f:
        f.write("\n".join(out) + "\n")
    os.umask(old)
    os.chmod(".env.tmp", 0o600)
    os.replace(".env.tmp", ".env")


try:
    main()
except Refused as e:
    sys.exit(f"up.sh: {e}.")
except OSError as e:
    sys.exit(f"up.sh: stopped: {e.strerror or e} ({e.filename or 'no file named'}).")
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

mkdir -p data/runtime/{seed,legacy,desk,shots} "$(envget COST_LEDGER_DIR)"   # made as you, before Docker would make it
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
for id in StDeskErrors0001 StProcessCase001 StDeskIntake0001 StDeskRecompute1; do
  docker compose exec -T n8n n8n publish:workflow --id="$id" >/dev/null 2>&1
done
# n8n registers a published workflow's forms some seconds after publish:workflow returns; a form submitted before
# then gets 404 (seen on a fresh stack, the harness's first request). Wait until each form answers 200 on GET,
# every 2 s for at most 90 s, so up.sh returns only once the forms take requests.
fa=$(envget BIND_ADDR); fn=$(envget N8N_PORT)
case "$fa" in *:*) [ "${fa#[}" != "$fa" ] || fa="[$fa]" ;; esac     # a bare IPv6 address goes in brackets
deadline=$((SECONDS + 90))
for form in retirement-request termination-request election-reply; do
  until [ "$(curl -s -o /dev/null -w '%{http_code}' --max-time 5 "http://$fa:$fn/form/$form" || true)" = 200 ]; do
    if [ "$SECONDS" -ge "$deadline" ]; then
      echo "up.sh: the form $form (http://$fa:$fn/form/$form) does not answer 200 after 90 s: not ready" >&2
      exit 1
    fi
    sleep 2
  done
done

scripts/check-listeners.sh
scripts/check-egress.sh
a=$(envget BIND_ADDR); n=$(envget N8N_PORT)
echo "n8n editor:   http://$a:$n/   (owner $(envget N8N_OWNER_EMAIL); password in $ST_CONFIG/owner_password)"
echo "request form: http://$a:$n/form/retirement-request"
echo "termination:  http://$a:$n/form/termination-request"
echo "answer:       http://$a:$n/form/election-reply"
echo "desk:         http://$a:$(envget DESK_PORT)/   (sign in as reviewer; password in $ST_CONFIG/reviewer_password)"
echo "old system:   http://$a:$(envget LEGACY_PORT)/"
