"""A pass of the exported workflow "Desk: process case" (n8n/workflows/process-case.json), walked as n8n would walk it,
against the desk's own handlers on a test desk (not a test module: the suites that drive a whole pass import it).

What the walk takes from the export, so a change to the workflow changes the walk:
- the edges between nodes, and each Switch's outputs (a value matched against `next_step`, in the export's order);
- each HTTP node's method, URL, retries (`maxTries` when `retryOnFail`) and `neverError`.

What it does at each node:
- a desk node is called on the desk (`post`, the test's step handler);
- a robot node (the old system's screens and the PDF printer) and the Send Email node are recorded in `calls` and
  answered as a working robot and mail server would: every one of them writes to the old system or sends;
- the walk stops where n8n stops: a non-2xx answer from a node without `neverError`, after its retries (the error
  workflow then posts /errors, as "Desk: error path" does), the reviewer's Wait, or a node with no edge out.

What it does not do:
- evaluate n8n expressions: a desk node's body is the one the step needs, built here from the facts the case holds;
- model the If node "Free text to read?" (the walk starts on cases already looked up).
"""
import json
import os
import re

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
EXPORT = os.path.join(ROOT, "n8n", "workflows", "process-case.json")
DESK, BOT = "http://desk:8080", "http://bot:8080"
# the robot's and the mail server's nodes: the old system written (an entry, a status, a cancellation), read (the
# register, a record), a PDF printed, a statement mailed
WRITES = ("POST /case", "POST /status", "POST /status/cancel", "MAIL")


def load(path=EXPORT):
    with open(path, encoding="utf-8") as f:
        wf = json.load(f)
    nodes = {n["name"]: n for n in wf["nodes"]}
    edges = {src: [[t["node"] for t in (branch or [])] for branch in c.get("main", [])]
             for src, c in wf["connections"].items()}
    return nodes, edges


def path_of(url):
    """The path an HTTP node calls, its templates replaced by "{}": "=http://desk:8080/cases/{{ ... }}/entered" gives
    ("desk", "/cases/{}/entered")."""
    u = re.sub(r"\{\{.*?\}\}", "{}", url.lstrip("="))
    for host, base in (("desk", DESK), ("bot", BOT)):
        if u.startswith(base):
            return host, u[len(base):]
    return "other", u


class Walk:
    """`Walk(test, cid, ex).run()` from the pass's start; `.resume()` after the reviewer's decision (n8n's Wait)."""

    def __init__(self, test, cid, ex, graph=None, register=None):
        self.t, self.cid, self.ex = test, cid, ex
        self.nodes, self.edges = graph or load()
        self.register = register or (lambda c: {"statusCode": 200, "body": {
            "member_no": c["member"]["member_no"], "records": c["member"].get("records") or [], "records_note": None}})
        self.calls, self.trail, self.stopped, self.json, self.by_node = [], [], None, {}, {}
        self.n = 0

    def writes(self):
        return [c for c in self.calls if c in WRITES]

    def run(self):
        return self.go("Start")

    def resume(self):
        return self.go("Reload case")

    def go(self, name):
        while name:
            self.trail.append(name)
            node = self.nodes[name]
            out = self.node(name, node)
            if out is None:
                return self
            branches = self.edges.get(name) or []
            nxt = branches[out] if out < len(branches) else []
            if not nxt:
                self.stopped = ("end", name)
                return self
            name = nxt[0]
        return self

    def node(self, name, node):
        kind, p = node["type"].rsplit(".", 1)[-1], node["parameters"]
        if kind == "switch":
            keys = [r["outputKey"] for r in p["rules"]["values"]]
            got = self.json.get("next_step")
            if got not in keys:
                self.stopped = ("no_output", f"{name}: {got}")
                return None
            return keys.index(got)
        if kind == "if":
            if name == "Status to set?":
                return 0 if self.json.get("status_due") else 1
            raise AssertionError(f"the walk does not model the If node {name!r}")
        if kind == "wait":
            self.stopped = ("waiting", name)
            return None
        if kind == "emailSend":
            self.calls.append("MAIL")
            self.by_node[name] = self.json
            return 0
        if kind != "httpRequest":
            raise AssertionError(f"the walk does not model the node {name!r} ({node['type']})")
        host, path = path_of(p["url"])
        method = p.get("method", "GET")
        never_error = ((p.get("options") or {}).get("response") or {}).get("response", {}).get("neverError")
        tries = node.get("maxTries", 3) if node.get("retryOnFail") else 1
        for _ in range(tries):
            status, body = self.call(host, method, path)
            if 200 <= status < 300 or never_error:
                break
        self.json = body if isinstance(body, dict) else {}
        self.by_node[name] = self.json
        if not (200 <= status < 300 or never_error):
            self.stopped = ("error", name, status, body)
            self.t.post("/errors", {"execution_id": self.ex, "workflow": "Desk: process case", "node": name,
                                    "message": (body or {}).get("detail") if isinstance(body, dict) else str(body)})
            return None
        return 0

    def call(self, host, method, path):
        if host == "bot":
            c = self.t.desk.get(self.cid)
            head = re.sub(r"/member/[^/]+", "/member/{}", path)
            self.calls.append(f"{method} {head}")
            if head == "/case":
                self.n += 1
                return 200, {"legacy_no": f"R-{900000 + self.n}", "created": True}
            if head == "/member/{}/register":
                return 200, self.register(c)
            if head == "/status":
                due = self.json.get("status_due") or {}
                row = dict(due, seq=2, changed="2026-12-04", user="DESKBOT")
                return 200, {"row": row, "read_back": row, "created": True}
            return 200, {}
        if host != "desk":
            raise AssertionError(f"the walk does not model a call to {host}{path}")
        if method == "GET":
            return 200, self.t.desk.get(self.cid)
        step = path.rsplit("/", 1)[-1]
        reg = self.by_node.get("Read the register again (screens)") or {}
        enter = self.by_node.get("Enter in the old system (screens)") or {}
        status = self.by_node.get("Set the status (screens)") or {}
        body = {"start": {"execution_id": self.ex},
                "queue": {"resume_url": "http://n8n:5678/webhook-waiting/1"},
                "entered": {"legacy_no": enter.get("legacy_no"), "created": enter.get("created")},
                "release": {"register": {"status": reg.get("statusCode"), "body": reg.get("body")}},
                "mailing": {"register": {"status": reg.get("statusCode"), "body": reg.get("body")}},
                "status": status,
                "sent": {"to": (self.by_node.get("Prepare mail") or {}).get("to")}}.get(step, {})
        return self.t.post(path.replace("{}", str(self.cid)), body)
