#!/usr/bin/env python3
"""Refuse a commit that would carry a secret or a private detail.

Runs as the pre-commit hook (staged contents) or by hand with --all (every tracked
and untracked-not-ignored file). Exit 1 and name each finding; exit 0 only when
every file was read and nothing matched.

Checks:
- key-shaped strings (OpenAI-style keys, PEM private keys, bearer tokens, generic
  "key = <long value>" assignments);
- addresses that must stay in the untracked .env (tailnet range 100.64.0.0/10);
- local paths that would reveal the machine's layout (home directories, secret folders);
- exported n8n workflow files: stored credential references, pinned sample data,
  and instance identifiers;
- sources that are read at run time and never committed: any spreadsheet file (*.xlsx, *.xlsm, *.xls),
  and any file whose sha256 is one listed in rules/sources.json, whatever its name.
"""
import hashlib
import json
import os
import re
import subprocess
import sys

PATTERNS = [
    ("openai-style key", re.compile(r"(?<![A-Za-z0-9])sk-[A-Za-z0-9_\-]{20,}")),  # not inside a word ("ask-...")
    ("private key block", re.compile(r"-----BEGIN [A-Z ]*PRIVATE KEY-----")),
    ("bearer token", re.compile(r"[Bb]earer\s+[A-Za-z0-9_\-\.=]{24,}")),
    ("assigned secret", re.compile(
        r"(?i)(api[_-]?key|secret|password|token|encryption[_-]?key)\s*[:=]\s*[\"']?[A-Za-z0-9_\-\/+=]{24,}")),
    ("tailnet address", re.compile(r"\b100\.(6[4-9]|[7-9]\d|1[01]\d|12[0-7])\.\d{1,3}\.\d{1,3}\b")),
    ("home path", re.compile(r"/home/(?!node/)[a-z][a-z0-9_\-]*/")),  # /home/node is the n8n image's own user
    ("secrets folder", re.compile(r"~/\.secrets|/\.secrets/")),
    ("private workspace", re.compile(r"ai_system")),
]

# This file names the patterns it looks for; it is the one exemption.
EXEMPT = {"tools/check_secrets.py"}


def run(*args):
    return subprocess.run(args, check=True, capture_output=True).stdout


def staged_files():
    out = run("git", "diff", "--cached", "--name-only", "--diff-filter=ACMR", "-z")
    return [p for p in out.decode().split("\0") if p]


def all_files():
    out = run("git", "ls-files", "-z", "--cached", "--others", "--exclude-standard")
    return [p for p in out.decode().split("\0") if p]


def read(path, staged):
    if staged:
        return run("git", "show", f":{path}")
    with open(path, "rb") as f:
        return f.read()


def check_workflow(path, data, findings):
    try:
        doc = json.loads(data)
    except ValueError:
        return
    docs = doc if isinstance(doc, list) else [doc]
    for wf in docs:
        if not isinstance(wf, dict) or "nodes" not in wf:
            continue
        if wf.get("pinData"):
            findings.append((path, "n8n workflow carries pinned sample data"))
        meta = wf.get("meta") or {}
        if isinstance(meta, dict) and meta.get("instanceId"):
            findings.append((path, "n8n workflow carries an instance identifier"))
        for node in wf.get("nodes", []):
            if not isinstance(node, dict):
                continue
            for ref in (node.get("credentials") or {}).values():
                # A workflow may name only credentials whose names start with "local ": the mail catcher's
                # throwaway values and the token scripts/up.sh generates. Anything else is refused.
                if not (isinstance(ref, dict) and str(ref.get("name", "")).startswith("local ")
                        and set(ref) <= {"id", "name"}):
                    findings.append((path, f"n8n node '{node.get('name')}' references a stored credential"))


NOT_COMMITTED_SUFFIXES = (".xlsx", ".xlsm", ".xls")


def not_committed_hashes():
    """The sha256 of every source rules/sources.json says is read at run time and never committed."""
    try:
        with open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "rules", "sources.json")) as f:
            return {v["sha256"] for v in json.load(f).values() if isinstance(v, dict) and v.get("sha256")}
    except (OSError, ValueError) as e:
        print(f"secret-check: rules/sources.json unreadable ({e.__class__.__name__}); refusing", file=sys.stderr)
        sys.exit(1)


def main():
    staged = "--all" not in sys.argv
    files = staged_files() if staged else all_files()
    findings = []
    hashes = not_committed_hashes()
    for path in files:
        if path in EXEMPT:
            continue
        try:
            data = read(path, staged)
        except (OSError, subprocess.CalledProcessError) as e:
            findings.append((path, f"could not be read ({e.__class__.__name__}); refusing"))
            continue
        if path.lower().endswith(NOT_COMMITTED_SUFFIXES):
            findings.append((path, "a spreadsheet: sources such as the CIA workbook are read at run time, never committed"))
        if hashlib.sha256(data).hexdigest() in hashes:
            findings.append((path, "its sha256 is a source listed in rules/sources.json, which is never committed"))
        text = data.decode("utf-8", errors="replace")
        for name, pat in PATTERNS:
            m = pat.search(text)
            if m:
                line = text.count("\n", 0, m.start()) + 1
                findings.append((path, f"{name} at line {line}"))
        if path.endswith(".json"):
            check_workflow(path, data, findings)
    for path, why in findings:
        print(f"secret-check: {path}: {why}", file=sys.stderr)
    if findings:
        print(f"secret-check: REFUSED, {len(findings)} finding(s) in {len(files)} file(s)", file=sys.stderr)
        return 1
    print(f"secret-check: clean, {len(files)} file(s) read")
    return 0


if __name__ == "__main__":
    sys.exit(main())
