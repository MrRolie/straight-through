# The robot's member lookup against "system busy": before and after version 2.12

`harness/robot_busy.py --lookups 20000 --rate 0.05`, run on 2026-12-03, offline: services/bot/bot.py's own
`retrying(read_member)` against services/legacy/legacy.py's own screens at the old system's shipped busy rate (5%),
20,000 lookups of member VB100006 (the tests' old system, 40 generated members). No stack, no browser, no model call;
the robot's back-off sleeps skipped. The busy draws are not seeded, so the counts differ from run to run.

**Before** (the robot of commit aea3406: any busy screen gave up the whole read, and the whole read was tried again
up to 4 times):

```
busy rate 0.05; lookups 20000; gave up ('old system busy after 4 tries') 55 (0.2750%)
predicted, a busy screen restarting the whole read: a whole try fails 1-(1-r)^5 = 22.6219%, the lookup gives up 0.2619%
predicted, each screen loaded again up to 4 times: a whole try fails 1-(1-r^4)^5 = 0.003125%, the lookup gives up 9.54e-19
whole-read tries used per lookup: {1: 15483, 2: 3507, 3: 804, 4: 206}
screens loaded per lookup: mean 5.83, max 20
```

**After** (version 2.12: a busy screen is loaded again, with the same back-off, up to 4 times before the read is
given up; the whole read is still tried up to 4 times):

```
busy rate 0.05; lookups 20000; gave up ('old system busy after 4 tries') 0 (0.0000%)
predicted, a busy screen restarting the whole read: a whole try fails 1-(1-r)^5 = 22.6219%, the lookup gives up 0.2619%
predicted, each screen loaded again up to 4 times: a whole try fails 1-(1-r^4)^5 = 0.003125%, the lookup gives up 9.54e-19
whole-read tries used per lookup: {1: 19998, 2: 2}
screens loaded per lookup: mean 5.26, max 11
```

Before: 55 of 20,000 lookups gave up (0.275%; predicted 0.262%). Two earlier runs of the same measurement on the same
code gave 47 and 54 of 20,000. After: 0 of 20,000 gave up; 2 of 20,000 whole tries failed (predicted 0.003125% of
whole tries, about 0.6 in 20,000), each recovered by the next whole try.

In the stack the same failure reached a case in the eval run marked not trusted,
[eval-term_heldout2-20261202T074003Z](eval-term_heldout2-20261202T074003Z.md), and in one trial of 2026-12-03 (not a
measurement run, not committed). The case is never recorded as "member not found" either way: a lookup that gives up
is an outage and takes the error path, and the case waits for a person to re-drive it.

The entry (a POST) is not changed: a busy answer to the confirm is never sent again in place; the entry is given up
as busy and the whole entry tried again from its search by reference, so a confirm that did go through is found and
not entered twice. `tests/test_records.py` `TheOldSystemBusy` checks both.
