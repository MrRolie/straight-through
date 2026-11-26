"""The exported workflows are what n8n runs: they must equal what n8n/build_workflows.py builds.

A change to the builder without a regenerated export once sent the robot a case with no date (docs/problem.md,
termination item 8). This test fails when the two differ."""
import os
import subprocess
import sys
import tempfile
import unittest

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")


class ExportMatchesBuild(unittest.TestCase):
    def test_export_equals_build(self):
        with tempfile.TemporaryDirectory() as d:
            subprocess.run([sys.executable, "-I", os.path.join(ROOT, "n8n", "build_workflows.py")], check=True,
                           env={**os.environ, "WORKFLOWS_OUT": d}, capture_output=True)
            built = sorted(os.listdir(d))
            self.assertEqual(built, sorted(f for f in os.listdir(os.path.join(ROOT, "n8n", "workflows")) if f.endswith(".json")))
            for fn in built:
                with open(os.path.join(d, fn), encoding="utf-8") as a, \
                        open(os.path.join(ROOT, "n8n", "workflows", fn), encoding="utf-8") as b:
                    self.assertEqual(a.read(), b.read(), f"{fn}: the export differs from the build; run n8n/build_workflows.py")


if __name__ == "__main__":
    unittest.main()
