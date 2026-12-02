"""Runs the separate calculator (verify/termination.py) on one termination, in a process of its own: JSON in on stdin
(the record as the robot read it, and the request), JSON out on stdout. Started by second.py with `python -I`, so
neither the environment nor this file's folder is on the module path: the only code it can import is the separate
calculator's, from the folder named on the command line. Never imports the desk's code.
"""
import json
import sys


def main():
    folder = sys.argv[1]
    if any(p.rstrip("/").endswith("services/desk") or p.rstrip("/") == "/app" for p in sys.path):
        raise SystemExit("the desk's own folder is on the module path: refused")
    sys.path.insert(0, folder)
    import termination                       # verify/termination.py, the separate calculator
    if not termination.__file__.startswith(folder.rstrip("/") + "/"):
        raise SystemExit(f"imported {termination.__file__}, not the separate calculator: refused")
    q = json.load(sys.stdin)
    out = termination.expected_termination(q["member"], q["termination_date"], q["request"])
    json.dump(out, sys.stdout)


if __name__ == "__main__":
    main()
