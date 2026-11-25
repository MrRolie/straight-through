"""Print 'address|port' for each port the compose project publishes (stdin: docker compose ps --format json)."""
import json
import sys

raw = sys.stdin.read().strip()
rows = json.loads(raw) if raw.startswith("[") else [json.loads(x) for x in raw.splitlines() if x.strip()]
if not rows:
    sys.exit("no running services found")
for d in rows:
    for p in d.get("Publishers") or []:
        if p.get("PublishedPort"):
            print(f"{p.get('URL') or '*'}|{p['PublishedPort']}")
