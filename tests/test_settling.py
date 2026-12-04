"""The queue reconciliation's settling window (version 3.1). A case in review whose n8n run is not waiting is orphaned:
marked failed, for a person to re-drive. But n8n reaches its Wait a moment after the desk records the queueing, and a
reconciliation called in that moment (the failure drill called it in the same second, twice) marked a live case failed.
Now a case the desk queued within QUEUE_SETTLE_SECONDS is listed as settling: not marked, and the reconciliation does
not pass while any is settling. The harness (run.reconcile_queue) asks again until none is settling, and at its timeout
the last answer, a 409, fails the run.

Each layer has a mutant, so each can fail: the window at 0 (the old behaviour: the live case is marked failed), the
settling cases passed silently, the harness asking once, the harness passing a run at its timeout. No n8n and no
PostgreSQL: the desk's query of n8n's waiting runs is answered by a stub. Every case is FICTIONAL."""
import json
import os
import sys
import tempfile
import types
import unittest
from datetime import datetime, timedelta, timezone
from unittest import mock

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import test_straight as ts  # noqa: E402,F401  (its environment: the desk's modules on the path)

sys.path.insert(0, os.path.join(ts.ROOT, "harness"))
import run as harness  # noqa: E402


def ago(seconds):
    return (datetime.now(timezone.utc) - timedelta(seconds=seconds)).strftime("%Y-%m-%dT%H:%M:%SZ")


class Desk(unittest.TestCase):
    def setUp(self):
        import desk
        self.desk = desk
        self.tmp = tempfile.TemporaryDirectory()
        self.saved = desk.DB
        desk.DB = os.path.join(self.tmp.name, "desk.sqlite")
        desk.init()
        pw = os.path.join(self.tmp.name, "pg")
        with open(pw, "w") as f:
            f.write("test-only")
        pg = mock.patch.dict(desk.PG, {"password_file": pw})
        pg.start()
        self.addCleanup(pg.stop)
        self.waiting = set()

    def tearDown(self):
        self.desk.DB = self.saved
        self.tmp.cleanup()

    def n8n(self):
        """A stand-in for the psycopg module: n8n's executions with status 'waiting' are self.waiting."""
        waiting = self.waiting

        class Conn:
            def __enter__(self):
                return self

            def __exit__(self, *a):
                return False

            def execute(self, sql, args):
                return types.SimpleNamespace(fetchall=lambda: [(x,) for x in sorted(waiting)])
        return mock.patch.dict(sys.modules, {"psycopg": types.SimpleNamespace(connect=lambda **k: Conn())})

    def queued(self, ex, at):
        """A case in review, its pass `ex`, queued at the desk at `at`."""
        con = self.desk.db()
        cur = con.execute("INSERT INTO cases (request_id, ref, source, state, route, member, extracted, execution_id, "
                          "created, updated) VALUES (?,?,?,?,?,?,?,?,?,?)",
                          (f"r-{ex}", f"ST-{ex}", "form", "in_review", "review", json.dumps({"member_no": "VB100303"}),
                           json.dumps({}), ex, at, at))
        con.execute("INSERT INTO events VALUES (?,?,?,?)", (cur.lastrowid, at, "queued", ""))
        con.commit()
        return cur.lastrowid

    def reconcile(self):
        with self.n8n():
            return self.desk.reconcile_queue()

    def test_a_case_just_queued_is_settling_not_orphaned_and_the_reconciliation_waits(self):
        fresh = self.queued("91", ago(1))
        old = self.queued("92", ago(600))
        parked = self.queued("93", ago(600))
        self.waiting.add("93")
        ok, rep = self.reconcile()
        self.assertEqual((ok, rep["settling"], rep["cases_without_run"]), (False, [fresh], [old]))
        self.assertEqual((self.desk.get(fresh)["failed"], self.desk.get(old)["failed"],
                          self.desk.get(parked)["failed"]), (0, 1, 0))
        con = self.desk.update(old, state="closed")                  # a person dealt with it
        con.commit()
        ok, rep = self.reconcile()
        self.assertEqual((ok, rep["settling"], rep["cases_without_run"]), (False, [fresh], []))
        self.waiting.add("91")                                       # n8n's Wait reached
        ok, rep = self.reconcile()
        self.assertEqual((ok, rep["settling"], rep["cases_without_run"]), (True, [], []))
        self.assertEqual(self.desk.get(fresh)["failed"], 0)

    def test_a_case_that_never_settles_is_orphaned_once_the_window_has_passed(self):
        cid = self.queued("94", ago(1))
        self.assertEqual(self.reconcile()[1]["settling"], [cid])
        with mock.patch.object(self.desk, "QUEUE_SETTLE_SECONDS", 0):
            ok, rep = self.reconcile()
        self.assertEqual((ok, rep["settling"], rep["cases_without_run"]), (False, [], [cid]))
        self.assertEqual(self.desk.get(cid)["failed"], 1)

    def test_a_case_queued_again_settles_from_its_last_queueing(self):
        cid = self.queued("95", ago(600))
        con = self.desk.db()
        con.execute("INSERT INTO events VALUES (?,?,?,?)", (cid, ago(2), "queued", ""))
        con.commit()
        self.assertEqual(self.reconcile()[1]["settling"], [cid])

    def test_mutant_the_window_at_zero_marks_the_live_case_failed(self):
        cid = self.queued("96", ago(1))
        with mock.patch.object(self.desk, "QUEUE_SETTLE_SECONDS", 0):
            ok, rep = self.reconcile()
        self.assertEqual((rep["cases_without_run"], self.desk.get(cid)["failed"]), ([cid], 1))   # the drill's failure


class Harness(unittest.TestCase):
    """run.reconcile_queue: asked again while cases are settling; a trusted run needs none at its end."""

    def answers(self, *seq):
        seq, asked = list(seq), []

        def ask(method, url):
            asked.append((method, url))
            return seq.pop(0) if len(seq) > 1 else seq[0]
        return ask, asked

    SETTLING = (409, {"ok": False, "settling": [70], "cases_without_run": [], "runs_without_case": []})
    PASSED = (200, {"ok": True, "settling": [], "cases_without_run": [], "runs_without_case": []})

    def test_asked_again_until_none_is_settling(self):
        ask, asked = self.answers(self.SETTLING, self.SETTLING, self.PASSED)
        st, body = harness.reconcile_queue(ask, timeout=180, sleep=lambda s: None)
        self.assertEqual((st, len(asked), asked[0]), (200, 3, ("POST", f"{harness.DESK}/reconcile/queue")))

    def test_at_the_timeout_the_run_fails(self):
        ask, asked = self.answers(self.SETTLING)
        clock = iter(range(0, 10000, 30))
        st, body = harness.reconcile_queue(ask, timeout=180, sleep=lambda s: None, clock=lambda: next(clock))
        self.assertEqual((st, body["settling"]), (409, [70]))
        self.assertGreater(len(asked), 1)

    def test_an_orphaned_case_fails_at_once(self):
        orphan = (409, {"ok": False, "settling": [70], "cases_without_run": [12], "runs_without_case": []})
        ask, asked = self.answers(orphan, self.PASSED)
        self.assertEqual(harness.reconcile_queue(ask, timeout=180, sleep=lambda s: None)[0], 409)
        self.assertEqual(len(asked), 1)

    def test_every_caller_uses_it(self):
        """run.py, drafts.py, elections.py and drill.py ask the queue reconciliation only through it."""
        for fn in ("run.py", "drafts.py", "elections.py", "drill.py"):
            with open(os.path.join(ts.ROOT, "harness", fn), encoding="utf-8") as f:
                src = f.read()
            self.assertEqual(src.count('"/reconcile/queue"') + src.count("/reconcile/queue\")"),
                             1 if fn == "run.py" else 0, fn)
            self.assertIn("reconcile_queue(", src, fn)


if __name__ == "__main__":
    unittest.main()
