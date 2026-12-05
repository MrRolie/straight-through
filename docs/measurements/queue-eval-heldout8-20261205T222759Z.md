# The reviewer's queue after the run eval-heldout8-20261205T222759Z

Version 3.2, SIGN_OFF_EVERY_CASE on. A regression run on heldout8, which was spent by its one held-out run
(eval-heldout8-20261203T040328Z). The run's report is [eval-heldout8-20261205T222759Z](eval-heldout8-20261205T222759Z.md).

[queue-eval-heldout8-20261205T222759Z.html](queue-eval-heldout8-20261205T222759Z.html) is the `/queue` page as
the desk renders it (`page("Queue", queue_split_page())`), from the run's database once every case was waiting in
review. No reviewer had acted.

| Section | Cases | Heldout8 requests |
|---|---|---|
| Ready to approve | 23 of 60 | 0003-0011, 0016, 0018, 0020, 0023-0025, 0028, 0029, 0035, 0039, 0046, 0049, 0054, 0055 |
| Needs a person | 37 of 60 | the other 37 |

- The counts come from the desk's own `ready_to_approve`, run over every case in review. The page's headings show
  the same counts.
- The 23 ready cases are the 23 whose only reason is the sign-off line, and the 23 the split labels clean. They are
  the same 23 as in the run eval-heldout8-20261204T111429Z (version 3.1, switch on).
