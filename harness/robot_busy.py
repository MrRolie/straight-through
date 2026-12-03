"""How often the robot's member lookup gives up on "system busy", measured offline: services/bot/bot.py's own
retrying(read_member) against services/legacy/legacy.py's own screens (the simulated old system, its members from
the generator), at a given busy rate, many times. No stack, no browser, no model call: the robot's page is the
tests' stand-in that fetches the old system's HTML (tests/test_recompute.py, ScreenPage), the robot's back-off
sleeps are skipped. Prints the lookups that ended "old system busy after N tries", the tries each lookup used and
the screens it loaded, beside the rate the retry design predicts.

    RULES=rules python3 -I harness/robot_busy.py --lookups 20000 --rate 0.05
"""
import argparse
import os
import sys
import time
import unittest
import urllib.error

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "tests"))
import test_records  # noqa: E402
from test_recompute import ScreenPage  # noqa: E402

SCREENS = 5          # the busy-guarded screens of one lookup: member, year-end, earnings, employment, register
MEMBER = "VB100006"  # in the tests' old system, a member with no register entry


class Measure(test_records.Register):
    lookups, rate = 0, 0.0

    def runTest(self):
        self.legacy.BUSY_RATE = self.rate

        def fetch(url):
            try:
                return self.web.open(url).read().decode("latin-1")
            except urllib.error.HTTPError as e:            # the busy screen comes with status 503
                return e.read().decode("latin-1")

        sleep, time.sleep = time.sleep, (lambda s: None)    # the robot's back-off, skipped
        try:
            gave_up, tries, loads = 0, {}, []
            for _ in range(self.lookups):
                page = ScreenPage(fetch)
                self.bot.page = page
                used = [0]

                def counted(no, _used=used):
                    _used[0] += 1
                    return self.bot.read_member(no)
                try:
                    self.bot.retrying(counted, MEMBER)
                except RuntimeError as e:
                    if "busy after" not in str(e):
                        raise
                    gave_up += 1
                tries[used[0]] = tries.get(used[0], 0) + 1
                loads.append(len(page.visits))
        finally:
            time.sleep = sleep
        n, t = self.lookups, self.bot.TRIES
        print(f"busy rate {self.rate}; lookups {n}; gave up ('old system busy after {t} tries') {gave_up} "
              f"({gave_up / n:.4%})")
        whole = 1 - (1 - self.rate) ** SCREENS
        each = 1 - (1 - self.rate ** t) ** SCREENS
        print(f"predicted, a busy screen restarting the whole read: a whole try fails 1-(1-r)^{SCREENS} = {whole:.4%}, "
              f"the lookup gives up {whole ** t:.4%}")
        print(f"predicted, each screen loaded again up to {t} times: a whole try fails 1-(1-r^{t})^{SCREENS} = "
              f"{each:.6%}, the lookup gives up {each ** t:.2e}")
        print("whole-read tries used per lookup:", dict(sorted(tries.items())))
        print(f"screens loaded per lookup: mean {sum(loads) / n:.2f}, max {max(loads)}")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--lookups", type=int, default=20000)
    ap.add_argument("--rate", type=float, default=0.05)
    a = ap.parse_args()
    Measure.lookups, Measure.rate = a.lookups, a.rate
    r = unittest.TextTestRunner(verbosity=0, stream=sys.stderr).run(Measure())
    return 0 if r.wasSuccessful() else 1


if __name__ == "__main__":
    sys.exit(main())
