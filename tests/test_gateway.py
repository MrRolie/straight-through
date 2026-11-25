"""The gateway refuses before any model call: unpriced model, run cap, month cap. No network is used."""
import importlib
import json
import os
import sys
import tempfile
import unittest
from datetime import datetime, timezone

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "services", "gateway"))


def load(model, rows):
    d = tempfile.mkdtemp()
    ledger = os.path.join(d, "ledger.jsonl")
    with open(ledger, "w") as f:
        for r in rows:
            f.write(json.dumps(r) + "\n")
    os.environ.update(MODEL_NAME=model, COST_LEDGER=ledger, RUN_CAP_USD="5", MONTH_CAP_USD="25",
                      MODEL_PRICES=os.path.join(HERE, "..", "services", "gateway", "prices.json"))
    import gateway
    return importlib.reload(gateway)


def row(run, usd):
    return {"ts": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"), "run_id": run, "usd": usd}


class Refusals(unittest.TestCase):
    def test_unpriced_model_refused(self):
        self.assertEqual(load("some-new-model", []).refusal("r")["error"], "unpriced_model")

    def test_run_cap(self):
        g = load("gpt-5-nano", [row("r", 4.0), row("r", 1.0)])
        self.assertEqual(g.refusal("r")["error"], "run_cap")
        self.assertIsNone(g.refusal("other"))

    def test_month_cap(self):
        g = load("gpt-5-nano", [row(f"r{i}", 4.99) for i in range(6)])
        self.assertEqual(g.refusal("new")["error"], "month_cap")

    def test_under_caps_allowed(self):
        self.assertIsNone(load("gpt-5-nano", [row("r", 0.01)]).refusal("r"))


if __name__ == "__main__":
    unittest.main()
