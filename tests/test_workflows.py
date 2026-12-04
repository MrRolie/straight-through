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


class Expressions(unittest.TestCase):
    """n8n closes an expression at the first "}}": an object literal ending "...}}" inside "{{ ... }}" cuts the
    expression short, and the node fails at run time with "invalid syntax" (fix round 1 of version 2.6: the register's
    second read, "{register: {status: ..., body: $json.body}})", failed every mailing on the stack; no unit test saw it).
    Every expression in every exported workflow opens and closes its templates in pairs, none nested."""

    def test_no_template_closes_early(self):
        import json
        import re
        wfdir = os.path.join(ROOT, "n8n", "workflows")
        bad = []

        def walk(where, v):
            if isinstance(v, dict):
                for k, x in v.items():
                    walk(f"{where}.{k}", x)
            elif isinstance(v, list):
                for i, x in enumerate(v):
                    walk(f"{where}[{i}]", x)
            elif isinstance(v, str) and v.startswith("=") and "{{" in v:
                parts = re.findall(r"\{\{|\}\}", v)
                if parts != ["{{", "}}"] * (len(parts) // 2) or len(parts) % 2:
                    bad.append(f"{where}: {v[:120]}")
        for fn in sorted(os.listdir(wfdir)):
            if fn.endswith(".json"):
                with open(os.path.join(wfdir, fn), encoding="utf-8") as f:
                    wf = json.load(f)
                for n in wf["nodes"]:
                    walk(f"{fn}:{n['name']}", n.get("parameters"))
        self.assertEqual(bad, [])


class SubmissionTime(unittest.TestCase):
    """A form's arrival is n8n's own `submittedAt` (docs/termination.md 12.3). n8n sets it on the server; a live probe
    on 2026-12-01 posted a false date as an extra multipart part, as `field-submittedAt`, as `field-13` and in the
    query string, and the desk recorded the server's time each time. The one way a submitter's text could reach that
    key is a form field labelled with it: no form has one, and the code reads the time from nowhere else."""

    def test_no_form_field_can_shadow_the_submission_time(self):
        import contextlib
        import importlib.util
        import io
        spec = importlib.util.spec_from_file_location("build_workflows_t", os.path.join(ROOT, "n8n", "build_workflows.py"))
        b = importlib.util.module_from_spec(spec)
        saved = os.environ.get("WORKFLOWS_OUT")
        with tempfile.TemporaryDirectory() as d, contextlib.redirect_stdout(io.StringIO()):
            os.environ["WORKFLOWS_OUT"] = d                      # the builder writes its exports when loaded
            try:
                spec.loader.exec_module(b)
            finally:
                if saved is None:
                    os.environ.pop("WORKFLOWS_OUT", None)
                else:
                    os.environ["WORKFLOWS_OUT"] = saved
        for form in (b.FORM, b.TFORM, b.EFORM):
            for key, label, _, _ in form:
                self.assertNotIn(label.strip().lower(), ("submittedat", "formmode"), label)
        for code in (b.FORM_CODE, b.TFORM_CODE, b.EFORM_CODE):
            self.assertEqual(code.count("submittedAt"), 1, code)
            self.assertIn("submitted_at: item.json.submittedAt ?? null", code)


class WritesBehindTheirChecks(unittest.TestCase):
    """Version 3.1: the desk decides before the robot writes. In "Desk: process case", every path from the trigger to
    the robot's entry passes the desk's check before the entry; to the robot's status, the desk's release; to the mail,
    the desk's mailing. Each check is a node that stops the run on the desk's refusal (no neverError). Taken out of the
    graph, the check leaves its write unreachable. (tests/n8n_walk.py walks the same export against the desk.)"""

    GUARDS = {"Enter in the old system (screens)": ("Check before the entry", "/enter-check"),
              "Set the status (screens)": ("Check before the status", "/release"),
              "Mail statement": ("Prepare mail", "/mailing")}

    def graph(self):
        sys.path.insert(0, os.path.join(ROOT, "tests"))
        import n8n_walk
        return n8n_walk.load()

    def reachable(self, edges, without):
        seen, todo = set(), ["Case to process"]
        while todo:
            n = todo.pop()
            if n in seen or n == without:
                continue
            seen.add(n)
            todo += [t for br in edges.get(n, []) for t in br]
        return seen

    def test_each_write_is_reached_only_through_its_check(self):
        nodes, edges = self.graph()
        for write, (check, path) in self.GUARDS.items():
            self.assertIn(write, self.reachable(edges, None), write)
            self.assertNotIn(write, self.reachable(edges, check), f"{write} is reached without {check}")
            p = nodes[check]["parameters"]
            self.assertTrue(p["url"].startswith("=http://desk:8080/cases/") and p["url"].endswith(path), check)
            self.assertFalse(((p.get("options") or {}).get("response") or {}).get("response", {}).get("neverError"),
                             check)

    def test_no_other_workflow_calls_the_robot(self):
        """The guarded writes above are the only ones: no other exported workflow calls the robot at all."""
        wfdir = os.path.join(ROOT, "n8n", "workflows")
        calls = {fn: open(os.path.join(wfdir, fn), encoding="utf-8").read().count("http://bot:8080")
                 for fn in sorted(os.listdir(wfdir)) if fn.endswith(".json")}
        self.assertEqual({fn: n for fn, n in calls.items() if n}, {"process-case.json": calls["process-case.json"]})
        self.assertGreater(calls["process-case.json"], 0)

    def test_mutant_the_entry_before_its_check_is_caught(self):
        nodes, edges = self.graph()
        edges = {a: [[("Enter in the old system (screens)" if t == "Check before the entry" else t) for t in br]
                     for br in out] for a, out in edges.items()}
        self.assertIn("Enter in the old system (screens)", self.reachable(edges, "Check before the entry"))


if __name__ == "__main__":
    unittest.main()
