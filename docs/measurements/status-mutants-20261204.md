# Mutants of the member-status update (version 3.0, R92), 2026-12-04

Each mutant changes one guarded line of the code at 27ae2d5 (the four marked f726673: of that commit, run on it), the named test modules run on it, and the file is put
back by copy (checked equal byte for byte) before the next. A mutant counts as caught when at least one test fails.
Run outside the stack, standard library and the robot's Playwright as the unit tests use them. Every mutant was caught.

| Mutant | File: the line as it stands → as mutated | Modules run | Failing tests |
|---|---|---|---|
| A wrong status: a termination sets DIFFERE | `services/desk/member_status.py`: `"T": "TERMINE"` → `"T": "DIFFERE"` | test_status | test_each_kind, test_terminations |
| A wrong status: a retirement's form left out | `member_status.py`: `"form": k.get("form") if status == "RETRAITE" else None` → `"form": None` | test_status | test_each_kind, test_retirements, test_nothing_is_mailed_before_the_status_is_read_back |
| A wrong status: an answer dated from the last day, not the day it was received | `member_status.py`: `"effective": k.get("entry_date") or k.get("retirement_date")` → `k.get("retirement_date") or k.get("termination_date") or k.get("entry_date")` | test_status | test_each_kind |
| A double update: the robot does not look for the file's change first | `services/bot/bot.py` `update_status`: `mine = [r for r in before["history"] if r["file"] == s["file"]]` → `mine = []` | test_status | test_the_same_file_again_changes_nothing, test_the_same_file_with_other_values_is_not_ours, test_an_answer_lost_after_the_write_is_never_sent_again, test_lost_on_every_confirm_still_one_change, test_a_revised_pension_twice_is_one_change |
| Mail before the read-back: the mailing's guard removed | `services/desk/desk.py`: `if d and not member_status.confirmed(c.get("status_read"), d):` → `if False:` | test_status, test_straight, test_register_every_case | test_status: test_nothing_is_mailed_before_the_status_is_read_back, test_a_read_back_that_differs_is_kept_and_refused; test_straight: test_the_register_is_read_again_before_mailing; test_register_every_case: test_mailing_refused_with_no_decision_and_a_record |
| Mail on the file's own row, not the current status | `member_status.py` `confirmed`: `matches(read.get("row"), d) and matches(read.get("read_back"), d)` → `matches(read.get("row"), d)` | test_status | test_confirmed_needs_the_row_and_the_current_status, test_a_read_back_that_differs_is_kept_and_refused |
| A read-back that differs is recorded as set | `desk.py` status step: `ok = member_status.confirmed(read, d)` → `ok = True` | test_status | test_a_read_back_that_differs_is_kept_and_refused |
| A busy confirm sent again: the robot reloads it | `bot.py`: after the confirm, on `SYS-503`, `page.reload()` before raising `Busy` | test_status | test_a_busy_confirm_before_the_write_then_one_change, test_an_answer_lost_after_the_write_is_never_sent_again, test_busy_on_every_confirm_gives_up_and_writes_nothing, test_lost_on_every_confirm_still_one_change |
| A busy confirm sent again: the robot enters the change a second time, without reading | `bot.py`: after the confirm, on `SYS-503`, open screen 05 again, fill F21-F26, submit and confirm `O` | test_status | test_an_answer_lost_after_the_write_is_never_sent_again, test_busy_on_every_confirm_gives_up_and_writes_nothing, test_lost_on_every_confirm_still_one_change |
| Mail before the status in n8n: the register's second read goes straight to the mail | `n8n/workflows/process-case.json`: the connection from "Read the register again (screens)" to "Check before the status" → to "Prepare mail" | test_recompute (Workflows), test_workflows | test_the_desk_decides_where_a_case_goes, test_export_equals_build |
| The status reconciliation always passes (f726673) | `desk.py` `reconcile_status`: `return not bad, ...` → `return True, ...` | test_status | test_the_reconciliation_lists_a_file_with_no_status |
| A re-drive from the entry's state enters the case again (f726673) | `desk.py` `next_step`: `"entered": "send"` → `"entered": "enter"` | test_status | test_a_refused_status_redrives_without_a_second_file_or_change |
| The desk's assessment reads the status (f726673) | `desk.py` `assess_case`: a line `_ = c.get("status_read")` added | test_status | test_only_the_statement_leg_reads_it |
| The robot's record of the member carries the status (f726673) | `bot.py` `read_member`: screen 01's status read and its effective date taken as the last day of employment when not ACTIF | test_status | test_the_lookup_never_carries_the_status |
| The setting off | `services/desk/readings.py`: `STATUS_UPDATE = True` → `False` | test_status | 9: test_each_kind, test_retirements, test_terminations, test_confirmed_needs_the_row_and_the_current_status, test_nothing_is_mailed_before_the_status_is_read_back, test_a_read_back_that_differs_is_kept_and_refused, test_a_sent_back_case_keeps_its_file, test_release_sends_back_before_the_status, test_status_only_from_the_mailings_states |

Before this run, one mutant survived and one was rewritten:
- The answer's date survived: the desk-table fixtures gave no termination date, so the mutant changed nothing they
  could see. They now carry the linked termination's last day, as the election's calculation does.
- The second entry of the change was first written as a call to `update_status` again, which reads the history
  before writing and so is not "without reading" (it was caught by one test). It is now the screen's own steps
  written again.

## After the review: the cancellation (screen 06), the older database, the separate calculator's rows

The code of the review's fix round, before its commit. Every mutant above was run again on it, its anchors moved
where the code moved (the robot's idempotency now reads `on_file`; a busy confirm's lines appear twice, the first
being `update_status`'s), and each was caught. M5, the setting off, now fails 18 tests. The new mutants:

| Mutant | File: the line as it stands → as mutated | Modules run | Failing tests |
|---|---|---|---|
| A send-back names no status written | `desk.py` `status_written_reason`: its guard → `if True: return []` | test_status | test_a_send_back_names_the_status_written, test_a_released_case_with_no_read_names_a_status_that_may_be_written, test_a_recount_send_back_names_it_too |
| A decision other than approval takes effect with the status standing | `desk.py` `decide`: `if state not in ("approved", "confirmed") and cancel_due(c):` → `if False:` | test_status | test_any_decision_but_approval_cancels_first, test_a_failed_cancellation_redrives_to_the_cancellation |
| The desk records a cancellation with a change still standing | `desk.py` step `cancelled`: `ok = ... not standing ...` → `ok = True` | test_status | test_any_decision_but_approval_cancels_first |
| The robot cancels without reading the file first | `bot.py` `cancel_status`: `if not on_file(...)` → `if False:` | test_status | test_a_cancellation_again_changes_nothing, test_nothing_set_nothing_cancelled, test_a_busy_cancellation_is_never_sent_again |
| The robot sends a busy cancellation's confirm again | `bot.py` `cancel_status`: `page.reload()` on `SYS-503` | test_status | test_a_busy_cancellation_is_never_sent_again |
| An older database loads every member ACTIF | `legacy.py` `init`: `code = FICHIER_STATUT.get(d[1])` → `code = None` | test_status | test_an_older_database_gains_the_status_its_files_imply |
| A cancellation written as a plain change | `legacy.py` `cancel_status`: the row's `annule` `"O"` → `""` | test_status | 6, among them test_a_cancellation_in_two_steps, test_cancel_and_read_back, test_what_the_cancellation_refuses |
| Screen 06 cancels a change the current status does not rest on | `legacy.py` `annul_errors`: `if stack[-1]["dossier"] != dos or len(stack) < 2:` → `if len(stack) < 2:` | test_status | test_what_the_cancellation_refuses (2) |
| n8n: the reviewer's cancel goes straight to the statement's leg | `process-case.json`: the first edge into "Cancel the status (screens)" → "Read the register again (screens)" | test_status (TheWorkflowsCancellation) | test_the_edges |
| The harness counts a cancelled change as standing | `harness/run.py` `standing`: returns every change | test_status (TheHarnessScore) | test_a_change_set_then_cancelled_is_counted_apart |
| Separate calculator: a transfer or refund keeps the deferred pension (the review's R7) | `verify/status.py` `answer` | verify/test_status, test_status (AgreesWithTheSeparateCalculator) | test_answers_from_the_day_received; test_answers_and_recomputes |
| Separate calculator: a recompute never changes the status (R8) | `verify/status.py` `recompute`: `if not changed:` → `if True:` | the same | test_recompute; test_answers_and_recomputes |
| Separate calculator: an answer dated the first of its month (R12) | `verify/status.py` `answer`: effective → the 1st | the same | test_answers_from_the_day_received, test_same; test_answers_and_recomputes |

## The reconciliation, made to fail on a written status in any state but sent

After the round above, the status reconciliation was changed so that a status written and not cancelled fails in
every state but sent, a case held by a person included (before, a person holding it made it pass). Two mutants,
run on that code before its commit:

| Mutant | File: the line as it stands → as mutated | Modules run | Failing tests |
|---|---|---|---|
| A written status passes while a person holds the case | `desk.py` `reconcile_status`: `elif written:` → `elif written and not held:` | test_status (TheDesksLeg) | test_a_written_status_fails_the_reconciliation_in_every_state_but_sent |
| A written status, read back, then closed uncancelled passes | `desk.py` `reconcile_status`: `elif written:` → `elif written and c["state"] not in DONE:` | test_status (TheDesksLeg) | test_a_written_status_fails_the_reconciliation_in_every_state_but_sent, test_the_reconciliation_lists_a_file_with_no_status |

## The drill's choice of request

After a whole drill failed because a step that guards a re-drive depended on a model's reading
([drill-20261204T071523Z](drill-20261204T071523Z.md)), the drill's sends with no person became web forms no model
reads, and its email steps accept a case routed to a person on a field the model read otherwise. Three mutants of
`harness/drill.py`, run against `tests/test_drill.py` before the commit:

| Mutant | The line as it stands → as mutated | Failing tests |
|---|---|---|
| The drill picks a form a model reads | `pick`: a form with no comments → any clean form | test_a_form_by_default_and_never_one_with_comments |
| An email step holds on any case routed to a person | `email_outcome`: `... and bad:` → without `bad` | test_to_a_person_with_every_field_read_right_does_not_hold |
| An email step holds on a failed case | `email_outcome`: `c["state"] == "sent" and not c["failed"]` → `c["state"] == "sent"` | test_failed_or_lost_does_not_hold |
