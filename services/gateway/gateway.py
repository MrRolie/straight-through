"""Model gateway: the only holder of the model key and the one cost counter.

n8n never sees the key and holds no model credential. It posts text here; the
gateway reads the key from a mounted secret file at the moment of the call,
calls the model, prices the call from the published price table, appends a row
to the cost ledger, and returns the fields.

Before every call it refuses:
- a model that is not in the price table (it could not be counted);
- a run whose measured spend, retries included, has reached RUN_CAP_USD;
- a calendar month whose spend has reached MONTH_CAP_USD.

A run is one evaluation run (its id is given by the harness) or one intake day
(`intake-YYYY-MM-DD`, UTC). The desk decides which and passes it.

Standard library only. The gateway is the only service with a route to the internet.
"""
import json
import os
import time
import urllib.error
import urllib.request
from datetime import datetime, timezone
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from threading import Lock

KEY_FILE = os.environ.get("MODEL_KEY_FILE", "/run/secrets/model_key")
BASE_URL = os.environ.get("MODEL_BASE_URL", "https://api.openai.com/v1").rstrip("/")
MODEL = os.environ.get("MODEL_NAME", "gpt-5-nano")
EFFORT = os.environ.get("MODEL_REASONING_EFFORT", "minimal")
PRICES = json.load(open(os.environ.get("MODEL_PRICES", "/app/prices.json")))
LEDGER = os.environ.get("COST_LEDGER", "/ledger/ledger.jsonl")
RUN_CAP = float(os.environ.get("RUN_CAP_USD", "5"))
MONTH_CAP = float(os.environ.get("MONTH_CAP_USD", "25"))
TRIES = int(os.environ.get("MODEL_TRIES", "3"))
LOCK = Lock()

FIELDS = {
    "request_type": {"type": "string", "enum": ["retirement", "termination", "other"]},
    "member_no": {"type": ["string", "null"]},
    "given_name": {"type": ["string", "null"]},
    "surname": {"type": ["string", "null"]},
    "date_of_birth": {"type": ["string", "null"], "description": "YYYY-MM-DD"},
    "requested_retirement_date": {"type": ["string", "null"], "description": "YYYY-MM-DD"},
    "has_spouse": {"type": "string", "enum": ["yes", "no", "unknown"]},
    "spouse_name": {"type": ["string", "null"]},
    "spouse_date_of_birth": {"type": ["string", "null"], "description": "YYYY-MM-DD"},
    "language": {"type": "string", "enum": ["fr", "en"]},
    "member_questions": {"type": ["string", "null"]},
    "notes": {"type": ["string", "null"]},
}
SCHEMA = {"type": "object", "additionalProperties": False, "required": list(FIELDS), "properties": FIELDS}

SYSTEM = """You read requests sent to a pension plan's administration desk, in French or English.
Return only what the text states. Never guess: a field the text does not state is null (has_spouse: "unknown").
Dates as YYYY-MM-DD. A retirement date stated as a month only means the first day of that month.
A date written with slashes is day/month/year unless the text shows otherwise.
request_type: "retirement" when the member asks to start a retirement pension; "termination" when they leave
employment and ask about their benefits without retiring; anything else is "other".
member_questions: any question or request, beyond starting the pension, that a person must answer; else null.
notes: anything odd (contradictions, corrections in the text); else null.
language: the language the message itself is written in, judged from its sentences, never from names or places.
A field with no value is JSON null, never the string "null"."""


def now():
    return datetime.now(timezone.utc)


def rows():
    if not os.path.exists(LEDGER):
        return []
    with open(LEDGER, encoding="utf-8") as f:
        return [json.loads(x) for x in f if x.strip()]


def spent(run_id):
    month = now().strftime("%Y-%m")
    rs = rows()
    return (sum(r["usd"] for r in rs if r.get("run_id") == run_id),
            sum(r["usd"] for r in rs if r["ts"].startswith(month)))


def price(usage):
    p = PRICES["models"][MODEL]
    cached = (usage.get("prompt_tokens_details") or {}).get("cached_tokens", 0) or 0
    fresh = usage.get("prompt_tokens", 0) - cached
    out = usage.get("completion_tokens", 0)  # reasoning tokens are billed as output
    return (fresh * p["input"] + cached * p["cached_input"] + out * p["output"]) / 1_000_000


def record(run_id, case_id, usage, usd, t0, outcome):
    row = {"ts": now().strftime("%Y-%m-%dT%H:%M:%SZ"), "run_id": run_id, "case_id": case_id, "model": MODEL,
           "outcome": outcome, "usd": round(usd, 8), "in": usage.get("prompt_tokens", 0),
           "out": usage.get("completion_tokens", 0), "seconds": round(time.time() - t0, 2)}
    with LOCK, open(LEDGER, "a", encoding="utf-8") as f:
        f.write(json.dumps(row) + "\n")


def call(text):
    body = {"model": MODEL,
            "messages": [{"role": "system", "content": SYSTEM}, {"role": "user", "content": text}],
            "response_format": {"type": "json_schema",
                                "json_schema": {"name": "desk_request", "strict": True, "schema": SCHEMA}}}
    if EFFORT:
        body["reasoning_effort"] = EFFORT
    with open(KEY_FILE, encoding="utf-8") as f:
        req = urllib.request.Request(f"{BASE_URL}/chat/completions", data=json.dumps(body).encode(),
                                     headers={"Authorization": "Bearer " + f.read().strip(),
                                              "Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=120) as r:
        return json.loads(r.read())


def refusal(run_id):
    if MODEL not in PRICES["models"]:
        return {"error": "unpriced_model", "detail": f"{MODEL} is not in the price table; it would not be counted"}
    run, mon = spent(run_id)
    if run >= RUN_CAP:
        return {"error": "run_cap", "detail": f"run {run_id} has spent {run:.6f} USD, cap {RUN_CAP}"}
    if mon >= MONTH_CAP:
        return {"error": "month_cap", "detail": f"this month has spent {mon:.6f} USD, cap {MONTH_CAP}"}
    return None


class H(BaseHTTPRequestHandler):
    def log_message(self, fmt, *args):
        pass

    def reply(self, status, obj):
        data = json.dumps(obj, ensure_ascii=False).encode()
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def do_GET(self):
        if self.path == "/health":
            return self.reply(200, {"ok": True, "model": MODEL, "priced": MODEL in PRICES["models"]})
        self.reply(404, {"error": "not found"})

    def do_POST(self):
        if self.path != "/extract":
            return self.reply(404, {"error": "not found"})
        req = json.loads(self.rfile.read(int(self.headers.get("Content-Length") or 0)) or b"{}")
        run_id = req.get("run_id") or "intake-" + now().strftime("%Y-%m-%d")
        case_id, text = req.get("case_id"), req.get("text") or ""
        for attempt in range(1, TRIES + 1):
            with LOCK:
                refused = refusal(run_id)
            if refused:
                return self.reply(429, refused)       # refused before the call: no ledger row
            t0 = time.time()
            try:
                resp = call(text)
            except urllib.error.HTTPError as e:
                record(run_id, case_id, {}, 0.0, t0, f"http_{e.code}")
                if e.code == 429 or e.code >= 500:
                    time.sleep(2 ** attempt)
                    continue
                return self.reply(400, {"error": "model_http", "status": e.code})
            except (urllib.error.URLError, TimeoutError) as e:
                record(run_id, case_id, {}, 0.0, t0, "network")
                time.sleep(2 ** attempt)
                continue
            usage = resp.get("usage") or {}
            usd = price(usage)
            record(run_id, case_id, usage, usd, t0, "ok")
            msg = resp["choices"][0]["message"]
            if msg.get("refusal"):
                return self.reply(200, {"fields": None, "refusal": msg["refusal"], "usd": usd})
            return self.reply(200, {"fields": json.loads(msg["content"]), "usd": usd, "model": MODEL,
                                    "run_id": run_id, "attempts": attempt})
        return self.reply(502, {"error": "model_unavailable", "detail": f"no answer after {TRIES} tries"})


if __name__ == "__main__":
    os.makedirs(os.path.dirname(LEDGER), exist_ok=True)
    ThreadingHTTPServer(("0.0.0.0", int(os.environ.get("PORT", "8080"))), H).serve_forever()
