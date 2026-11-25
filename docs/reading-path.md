# Reading path

The order to read this repository in, and for each stop what it does and why it is shaped that way.

1. **`docs/problem.md`**: the process and what a first, throwaway version taught. Everything after it is
   built from it; each design choice below answers one of its findings.
2. **`plan/plan-text.md`**: the invented plan's rules (an unreviewed draft). Every calculation and check cites a
   section of it. **`docs/worked-examples.md`**: four cases with every intermediate number, and the open questions.
3. **`docs/data-licences.md`**, **`rules/figures.json`**: which public sources are used, what their reuse terms
   allow, and the published figures (YMPE, defined benefit limit) with their attribution.
4. **`compose.yaml`**: the whole system on one page. Every service sits on a network with no route out; only the
   gateway can reach the model; the edge forwarder publishes three screens on one address. n8n runs as a main
   process and a worker joined by Redis (queue mode), each with an external task runner.
5. **`services/gateway/gateway.py`**: the only holder of the model key and the one cost counter. It refuses
   before the call (unpriced model, run cap, month cap), so a refusal costs nothing and leaves no ledger row.
6. **`n8n/build_workflows.py`** and **`n8n/workflows/`**: the three workflows. *Intake* turns mail and form
   submissions into cases. *Process case* asks the desk for the case's next step and starts there, so any case
   can resume after an outage or a reviewer's wait. *Error path* marks the failed case. The workflow files are
   written by the builder and imported by `scripts/up.sh`.
7. **`services/desk/desk.py`**: the case register. It owns each case's state, decides what "duplicate" means (a
   message's own id, else a fingerprint of its content; a stalled case is resumed, a finished one is not), and
   reconciles the mailbox and the reviewer's queue against itself so a lost case is found.
8. **`services/desk/calc.py`**: the rules. *What is clean* (plan 8.3) is checked against the old system's record,
   never against the model's confidence; every date the model read must be written in the request.
9. **`services/legacy/legacy.py`** and **`services/bot/bot.py`**: the old system, which has screens and no API,
   and the robot that reads and writes through those screens. The robot searches by the external reference
   before entering a case, so a rerun never enters it twice.
10. **`verify/`**: the separate calculator that gives the expected amounts. It shares no code with the desk.
11. **`labelled/generate.py`**, **`harness/run.py`**, **`docs/measurements/`**: the labelled requests with their
    truth, the harness that scores a run, and the reports. **`docs/prompt-log.md`**: each change to the reading
    prompt or the desk prompted by a measurement, and which split it spent.
12. **`scripts/`**: `up.sh` (one command), `check-listeners.sh`, `check-egress.sh`, `drill.sh` (failure drill);
    **`tools/check_secrets.py`**: the pre-commit secret check.
