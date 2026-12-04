"""Unit checks of how the harness compares the desk's legal checks with the oracle's (fields as verify/README.md
names them): never a match while the oracle gives no result or refuses, and a difference in pass/fail or in any
mapped value is reported as a disagreement."""
import contextlib
import copy
import io
import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "harness"))
import run  # noqa: E402

CORNERS = [{"s1": a, "s2": b, "rate_10y": 0.037, "rate_after": 0.044, "value_early": 1000.0, "value_normal": 900.0,
            "pass": True} for a in (0.0, 0.015) for b in (0.0, 0.015)]
DESK = {"s8503": {"pass": True, "y_months": 7, "end": "2027-10-17", "limit_annual": 10189.18, "annual": 9566.94},
        "s72": {"pass": True, "rates_month": "2026-10", "corners": CORNERS}}
ORACLE = {"s8503": {"pass": True, "y_months": 7, "earliest_date": "2027-10-17", "limit": "10189.1834", "annual": "9566.94"},
          "s72": {"applicable": True, "pass": True, "rates_month": "2026-10",
                  "corners": [{"member_table": "M", "s1": str(c["s1"]), "s2": str(c["s2"]), "i_first_10": "0.037",
                               "i_after_10": "0.044", "early_value": "1000.004", "normal_value": "899.996", "pass": True}
                              for c in CORNERS]}}


class CompareLegal(unittest.TestCase):
    def test_no_oracle_result_is_not_compared(self):
        self.assertEqual(run.compare_legal(DESK, {"monthly": "797.24"}), {"s8503": "not compared", "s72": "not compared"})

    def test_oracle_refusal_is_not_compared(self):
        o = copy.deepcopy(ORACLE)
        o["s72"].update(**{"pass": None, "refused": "workbook absent"})
        self.assertTrue(run.compare_legal(DESK, o)["s72"].startswith("not compared"))

    def test_agreement(self):
        self.assertEqual(run.compare_legal(DESK, ORACLE), {"s8503": "agree", "s72": "agree"})

    def test_disagreements(self):
        o = copy.deepcopy(ORACLE)
        o["s8503"]["limit"] = "10189.21"
        o["s72"]["corners"][2]["normal_value"] = "900.50"        # 5.6e-4 relative: a real difference
        r = run.compare_legal(DESK, o)
        self.assertEqual(r["s8503"], "disagree: limit_annual")
        self.assertEqual(r["s72"], "disagree: value_normal at 0.015/0.0")
        o = copy.deepcopy(ORACLE)
        o["s8503"]["pass"], o["s72"]["rates_month"] = False, "2026-09"
        r = run.compare_legal(DESK, o)
        self.assertTrue(r["s8503"].startswith("disagree: pass") and r["s72"].startswith("disagree: rates_month"))

    def test_a_field_absent_on_one_side_is_a_difference(self):
        d = copy.deepcopy(DESK)
        del d["s8503"]["limit_annual"]
        self.assertEqual(run.compare_legal(d, ORACLE)["s8503"], "disagree: limit_annual")
        o = copy.deepcopy(ORACLE)
        del o["s8503"]["earliest_date"]
        self.assertEqual(run.compare_legal(DESK, o)["s8503"], "disagree: end")
        o = copy.deepcopy(ORACLE)
        del o["s72"]["corners"][0]["normal_value"]
        self.assertTrue(run.compare_legal(DESK, o)["s72"].startswith("disagree: value_normal"))

    def test_desk_without_the_check(self):
        self.assertTrue(run.compare_legal({}, ORACLE)["s8503"].startswith("disagree"))
        o = copy.deepcopy(ORACLE)
        o["s72"]["applicable"] = False
        self.assertEqual(run.compare_legal({"s8503": DESK["s8503"]}, o)["s72"], "agree")


class CompareStartOptions(unittest.TestCase):
    """Past the transfer cutoff: every start option's date, reduction, annual and monthly amounts. The calculator
    gives no monthly amount: its exact annual / 12, rounded half up once (README fields `annual`, `annual_cents`)."""
    DESK = [{"commencement": "2026-12-01", "reduction_months": 82, "annual": 25174.81, "monthly": 2097.90}]
    ORACLE = [{"commencement": "2026-12-01", "reduction_months": 82, "annual": "25174.807398",
               "annual_cents": "25174.81"}]

    def test_agreement(self):
        self.assertFalse(run.options_differ(self.DESK, self.ORACLE))

    def test_a_monthly_amount_a_cent_off(self):
        desk = [dict(self.DESK[0], monthly=2097.91)]
        self.assertTrue(run.options_differ(desk, self.ORACLE))

    def test_an_annual_amount_a_cent_off(self):
        desk = [dict(self.DESK[0], annual=25174.80)]
        self.assertTrue(run.options_differ(desk, self.ORACLE))


class SendDay(unittest.TestCase):
    """The label's `received` is the day the desk dates the receipt: the Québec calendar date (R27)."""

    def test_evening_on_the_last_day_of_a_month(self):
        from datetime import date, datetime, timezone
        self.assertEqual(run.send_day(datetime(2026, 12, 1, 1, 48, tzinfo=timezone.utc)), date(2026, 11, 30))
        self.assertEqual(run.send_day(datetime(2026, 12, 1, 5, 0, tzinfo=timezone.utc)), date(2026, 12, 1))


class RescoreAsOfArrival(unittest.TestCase):
    """A rescore judges each answer against the desk as it stood when the run assessed that answer: an answer
    assessed later is not yet there (an agent review of 3af6625 found 32 of 60 rows given "another election open"
    reasons the run never saw)."""

    def test_an_answer_does_not_see_one_assessed_after_it(self):
        import importlib.util
        import json
        import tempfile
        # by its path: harness/run.py puts verify/ first on the path, and verify/ has a test_election of its own
        spec = importlib.util.spec_from_file_location("tests_test_election",
                                                      os.path.join(os.path.dirname(__file__), "test_election.py"))
        te = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(te)
        import elections
        import desk
        saved, cwd = desk.DB, os.getcwd()
        with tempfile.TemporaryDirectory() as tmp:
            try:
                desk.DB = os.path.join(tmp, "run.sqlite")
                desk.init()
                con = desk.db()
                cur = con.execute("INSERT INTO cases (request_id, ref, source, sender, text, received, state, member, "
                                  "extracted, calc, created, updated) VALUES ('t',?,'form',?,'','2026-11-10','sent',?,?,?,"
                                  "'t','t')", (te.REF, te.MEMBER["email"], json.dumps(te.MEMBER),
                                               json.dumps({"request_type": "termination"}), json.dumps(te.K)))
                con.execute("INSERT INTO events VALUES (?,?,?,?)", (cur.lastrowid, "2026-12-01T18:00:00Z", "sent", ""))
                con.commit()
                rows = []
                for n in (1, 2):                         # answer 1 is assessed before answer 2 is registered
                    cur = con.execute(
                        "INSERT INTO cases (request_id, source, sender, subject, text, received, state, member, "
                        "extracted, created, updated) VALUES (?,?,?,?,?,?,?,?,?,?,?)",
                        (f"<a{n}@members.example.test>", "email", te.MEMBER["email"], f"Answer {te.REF}",
                         "Please transfer my value to my LIRA, account 88-1. The acceptance letter is attached.",
                         "2026-12-02", "looked_up", json.dumps(te.MEMBER), json.dumps(te.answer(date_of_birth=None)),
                         "t", "t"))
                    cid = cur.lastrowid
                    con.commit()
                    route, reasons, k = desk.assess_case(desk.get(cid))
                    desk.update(cid, route=route, reasons=reasons, calc=k, state="in_review").commit()
                    con.execute("INSERT INTO events VALUES (?,?,?,?)", (cid, "2026-12-02T12:00:00Z", "assessed", route))
                    con.commit()
                    rows.append({"id": f"{n:04d}", "kind": "transfer", "language": "en", "reading": "election",
                                 "expect_approvable": True, "transfer_right": True, "case": cid, "approvable": True,
                                 "reasons": reasons, "errors": {}})
                self.assertFalse(any("another election" in r for r in rows[0]["reasons"]))
                self.assertTrue(any("another election" in r for r in rows[1]["reasons"]))
                os.makedirs(os.path.join(tmp, "docs", "measurements"))
                with open(os.path.join(tmp, "docs", "measurements", "eval-x.json"), "w", encoding="utf-8") as f:
                    json.dump({"split": "x", "rows": rows}, f)
                os.chdir(tmp)
                with contextlib.redirect_stdout(io.StringIO()):
                    elections.rescore("eval-x", os.path.join(tmp, "run.sqlite"))
                got = json.load(open(os.path.join(tmp, "docs", "measurements", "eval-x-rescored.json")))["rows"]
                self.assertFalse(any("another election" in r for r in got[0]["reasons"]), got[0]["reasons"])
                self.assertTrue(any("another election" in r for r in got[1]["reasons"]), got[1]["reasons"])
                # The field table counts the answers whose label names a vehicle, as the run's own page does, and says
                # so (an agent review of 4abb929, L4): answer 2 names none, and the model read one there.
                rows[1]["errors"] = {"destination_type": {"want": None, "got": "lira"}}
                with open(os.path.join(tmp, "docs", "measurements", "eval-x.json"), "w", encoding="utf-8") as f:
                    json.dump({"split": "x", "rows": rows}, f)
                os.makedirs(os.path.join(tmp, "labelled"))
                with open(os.path.join(tmp, "labelled", "x.json"), "w", encoding="utf-8") as f:
                    json.dump({"requests": [{"id": "0001", "expect_fields": {"destination_type": "lira"}},
                                            {"id": "0002", "expect_fields": {"destination_type": None}}]}, f)
                with contextlib.redirect_stdout(io.StringIO()):
                    elections.rescore("eval-x", os.path.join(tmp, "run.sqlite"))
                res = json.load(open(os.path.join(tmp, "docs", "measurements", "eval-x-rescored.json")))
                self.assertEqual((res["transfer_fields"]["destination_type"]["answers"],
                                  res["transfer_fields"]["destination_type"]["misread"]), (1, 0))
                page = open(os.path.join(tmp, "docs", "measurements", "eval-x-rescored.md"), encoding="utf-8").read()
                self.assertIn("Field table basis: the 1 answers whose label names a vehicle", page)
            finally:
                os.chdir(cwd)
                desk.DB = saved


if __name__ == "__main__":
    unittest.main()
