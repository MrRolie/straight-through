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
