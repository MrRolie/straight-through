"""The gateway's spend rails, exercised through its HTTP handler with the provider replaced by a fake
(no network): refusals before the call, reservation of calls in flight, pricing by the model the
response names, and the halt on a response whose cost cannot be counted."""
import importlib
import io
import json
import os
import sys
import tempfile
import threading
import time
import unittest
import urllib.error
import urllib.request
from datetime import datetime, timezone

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "services", "gateway"))
REAL_URLOPEN = urllib.request.urlopen


def load(model="gpt-5-nano", rows=(), run_cap="5", month_cap="25"):
    d = tempfile.mkdtemp()
    ledger = os.path.join(d, "ledger.jsonl")
    keyf = os.path.join(d, "key")
    with open(keyf, "w") as f:
        f.write("test-key-not-real\n")
    with open(ledger, "w") as f:
        for r in rows:
            f.write(json.dumps(r) + "\n")
    os.environ.update(MODEL_NAME=model, COST_LEDGER=ledger, RUN_CAP_USD=run_cap, MONTH_CAP_USD=month_cap,
                      MODEL_KEY_FILE=keyf, MODEL_TRIES="1",
                      MODEL_PRICES=os.path.join(HERE, "..", "services", "gateway", "prices.json"))
    import gateway
    g = importlib.reload(gateway)
    srv = g.ThreadingHTTPServer(("127.0.0.1", 0), g.H)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    g._url = f"http://127.0.0.1:{srv.server_address[1]}/extract"
    return g


class Fake:
    """Stands in for the provider: records each request body, answers with a canned response."""
    def __init__(self, g, response, gate=None):
        self.bodies, self.response, self.gate = [], response, gate
        g.urllib.request.urlopen = self

    def __call__(self, req, timeout=None):
        if not req.full_url.startswith("http://127.0.0.1"):
            self.bodies.append(json.loads(req.data))
            if self.gate:
                self.gate.wait(5)
            outer = self

            class R(io.BytesIO):
                def __enter__(s):
                    return s

                def __exit__(s, *a):
                    return False
            return R(json.dumps(outer.response).encode())
        return REAL_URLOPEN(req, timeout=timeout)


def post(g, run="r"):
    req = urllib.request.Request(g._url, data=json.dumps({"run_id": run, "case_id": 1, "text": "hello"}).encode())
    try:
        with REAL_URLOPEN(req, timeout=10) as r:
            return r.status, json.loads(r.read())
    except urllib.error.HTTPError as e:
        return e.code, json.loads(e.read())


def ok(model="gpt-5-nano-2025-08-07", usage=True):
    r = {"model": model, "choices": [{"message": {"content": json.dumps({"request_type": "retirement"})}}]}
    if usage:
        r["usage"] = {"prompt_tokens": 1000, "completion_tokens": 100}
    return r


def ledger(g):
    return [json.loads(x) for x in open(g.LEDGER) if x.strip()]


def row(run, usd):
    return {"ts": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"), "run_id": run, "usd": usd}


class Rails(unittest.TestCase):
    def test_priced_by_the_model_the_response_names_and_output_capped(self):
        g = load()
        fake = Fake(g, ok("gpt-5-nano-2025-08-07"))
        st, body = post(g)
        self.assertEqual(st, 200)
        self.assertEqual(fake.bodies[0]["max_completion_tokens"], g.MAX_OUT)
        self.assertAlmostEqual(ledger(g)[-1]["usd"], (1000 * 0.05 + 100 * 0.40) / 1e6)
        self.assertEqual(ledger(g)[-1]["model"], "gpt-5-nano-2025-08-07")

    def test_missing_usage_records_worst_case_and_halts(self):
        g = load()
        Fake(g, ok(usage=False))
        st, body = post(g)
        self.assertEqual((st, body["error"]), (502, "unpriced_response"))
        self.assertGreater(ledger(g)[-1]["usd"], 0)
        self.assertTrue(os.path.exists(g.HALT))
        st, body = post(g)
        self.assertEqual((st, body["error"]), (429, "halted"))

    def test_unpriced_response_model_halts(self):
        g = load()
        Fake(g, ok("some-other-model"))
        st, body = post(g)
        self.assertEqual((st, body["error"]), (502, "unpriced_response"))
        self.assertTrue(os.path.exists(g.HALT))

    def test_unpriced_configured_model_refused_before_the_call(self):
        g = load(model="some-new-model")
        fake = Fake(g, ok())
        st, body = post(g)
        self.assertEqual((st, body["error"]), (429, "unpriced_model"))
        self.assertEqual(fake.bodies, [])

    def test_calls_in_flight_count_against_the_cap(self):
        g0 = load()
        cap = g0.worst_case("hello") * 1.5         # room for one call in flight, not two
        g = load(run_cap=str(cap))
        gate = threading.Event()
        fake = Fake(g, ok(), gate)
        first = threading.Thread(target=post, args=(g,))
        first.start()
        time.sleep(0.5)                              # the first call is in flight, its cost reserved
        st, body = post(g)
        gate.set()
        first.join()
        self.assertEqual((st, body["error"]), (429, "run_cap"))
        self.assertEqual(len(fake.bodies), 1)

    def test_month_cap(self):
        g = load(rows=[row(f"r{i}", 4.99) for i in range(6)])
        fake = Fake(g, ok())
        st, body = post(g, run="new")
        self.assertEqual((st, body["error"]), (429, "month_cap"))
        self.assertEqual(fake.bodies, [])


class TwoReadings(unittest.TestCase):
    """The answer to a termination statement is read with its own prompt and schema (docs/termination.md section 12);
    every other request keeps the measured prompt, sent unchanged."""

    def send(self, g, extra):
        req = urllib.request.Request(g._url, data=json.dumps({"run_id": "r", "case_id": 1, "text": "hello", **extra}).encode())
        try:
            with REAL_URLOPEN(req, timeout=10) as r:
                return r.status, json.loads(r.read())
        except urllib.error.HTTPError as e:
            return e.code, json.loads(e.read())

    def test_default_is_the_measured_prompt(self):
        g = load()
        fake = Fake(g, ok())
        self.assertEqual(self.send(g, {})[0], 200)
        body = fake.bodies[0]
        self.assertEqual(body["messages"][0]["content"], g.SYSTEM)
        self.assertEqual(body["response_format"]["json_schema"]["name"], "desk_request")
        self.assertEqual(body["response_format"]["json_schema"]["schema"], g.SCHEMA)
        self.assertNotIn("case_ref", g.SCHEMA["properties"])

    def test_election_reading(self):
        g = load()
        fake = Fake(g, ok())
        self.assertEqual(self.send(g, {"kind": "election"})[0], 200)
        fmt = fake.bodies[0]["response_format"]["json_schema"]
        self.assertEqual((fmt["name"], fake.bodies[0]["messages"][0]["content"]), ("desk_election", g.ELECTION_SYSTEM))
        self.assertIn("case_ref", fmt["schema"]["properties"])

    def test_unknown_reading_refused_before_the_call(self):
        g = load()
        fake = Fake(g, ok())
        st, body = self.send(g, {"kind": "anything"})
        self.assertEqual((st, body["error"], fake.bodies), (400, "unknown_kind", []))


if __name__ == "__main__":
    unittest.main()
