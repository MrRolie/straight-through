"""The member's status in the old system (version 3.0, docs/termination.md R92).

- The old system's screen 05 (services/legacy/legacy.py, FICTIONAL): every member starts ACTIF; a change rests on a
  benefit file of the type the change needs, in two steps, and only a change that follows from the current status is
  written; screen 01 shows the current status and its history; "system busy" before or after the write.
- The robot's update_status (services/bot/bot.py), the code the stack runs, against those screens: reads first, never
  makes the same file's change twice (a re-drive, an answer lost after the write), never posts a busy confirm again,
  reads the change back.
- The desk's table (services/desk/member_status.py) for every kind of case, and its agreement with the separate calculator's
  (verify/status.py) on generated members, each side computed by its own code.
- The desk's statement leg (desk.py): nothing is mailed until the status read back is the one due; a read-back that
  differs is refused and kept; the checks that send a case back run before the status is set; a case failed at the
  status (refused, or the old system busy) re-drives with no second benefit file and no second change; the status
  reconciliation lists every benefit file entered with no status change.
- The desk never routes or decides on the old system's status: the robot's record of the member does not carry it,
  and no function of the desk's modules but the statement leg's reads it.
"""
import ast
import copy
import glob
import json
import re
import os
import sys
import tempfile
import unittest
from datetime import date
from unittest import mock

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import test_records  # noqa: E402
from test_recompute import ROOT, _Row, _Tables, generated  # noqa: E402
from test_register_every_case import FILMED, member, request  # noqa: E402

sys.path.insert(0, os.path.join(ROOT, "services", "desk"))
sys.path.insert(0, os.path.join(ROOT, "verify"))
import calc  # noqa: E402
import readings  # noqa: E402
import member_status as desk_status  # noqa: E402

import importlib.util  # noqa: E402

_spec = importlib.util.spec_from_file_location("verify_status", os.path.join(ROOT, "verify", "status.py"))
verify_status = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(verify_status)

MEMBER = "VB100006"


class Page(test_records.FormPage):
    """The tests' form page (test_records.FormPage) that also reads a screen's tables as the robot does."""

    def query_selector_all(self, sel):
        if sel.startswith("#"):
            return [_Row(r) for r in _Tables(self.html).tables.get(sel.split()[0].lstrip("#"), [])]
        return super().query_selector_all(sel)


class Screens(test_records.Register):
    """The simulated old system, its first 40 generated members, and the robot's page as the tests' form reader."""

    def setUp(self):
        super().setUp()
        sleep = mock.patch.object(self.bot.time, "sleep")
        self.slept = sleep.start()
        self.addCleanup(sleep.stop)
        self.page = Page(self.web, self.base)
        self.bot.page = self.page

    def dossier(self, no=MEMBER, kind="R"):
        """A benefit file entered on screen 02 (written straight to the old system's table: screen 02 is not tested
        here); its number as screen 02 shows it."""
        con = self.legacy.db()
        cur = con.execute("INSERT INTO dossier (no,type,dretr,forme,rente,refext,cree) VALUES (?,?,?,?,?,?,?)",
                          (no, kind, "01032027", "JS60", 1234.56, f"T-{os.urandom(6).hex()}", "04122026"))
        con.commit()
        return f"{kind}-{cur.lastrowid:06d}"

    def rows(self, no=MEMBER):
        return [tuple(r) for r in self.legacy.db().execute(
            "SELECT seq, code, deff, rente, forme, dossier FROM statut WHERE no=? ORDER BY seq", (no,))]

    def screen05(self, **f):
        """Screen 05 filled by hand (the tests' page): the input, then the confirm unless `confirm` is None."""
        conf = f.pop("confirm", "O")
        self.page.goto(self.base + "/statut/new")
        for k, v in f.items():
            self.page.fill(f"input[name={k}]", v)
        self.page.click("input[type=submit]")
        if conf is None or 'name="CONF"' not in self.page.content():
            return self.page.content()
        self.page.fill("input[name=CONF]", conf)
        self.page.click("input[type=submit]")
        return self.page.content()

    def change(self, status="RETRAITE", file=None, no=MEMBER, effective="2027-03-01", monthly=1234.56, form="JS60"):
        return {"member_no": no, "status": status, "effective": effective, "monthly": monthly,
                "form": form if status == "RETRAITE" else None, "file": file or self.dossier(no)}


class TheOldSystemsScreen(Screens):

    def test_every_member_starts_actif_from_the_day_joined(self):
        r = self.bot.read_status(MEMBER)
        joined = next(m for m in self.ms if m["member_no"] == MEMBER)["joined"]
        self.assertEqual(len(r["history"]), 1)
        self.assertEqual({k: r["current"][k] for k in ("seq", "status", "effective", "monthly", "form", "file", "user")},
                         {"seq": 1, "status": "ACTIF", "effective": joined, "monthly": 0.0, "form": None, "file": None,
                          "user": "CHARGEMENT"})
        n = self.legacy.db().execute("SELECT COUNT(DISTINCT no) FROM statut").fetchone()[0]
        self.assertEqual(n, len(self.ms))
        self.assertIn("05  <a href=\"/statut/new\">MISE A JOUR STATUT PARTICIPANT</a>", self.get("/menu"))

    def test_an_older_database_gains_the_table_and_a_second_load_adds_nothing(self):
        con = self.legacy.db()
        con.execute("DROP TABLE statut")
        con.commit()
        self.legacy.init()
        self.legacy.init()
        self.assertEqual(self.legacy.db().execute("SELECT COUNT(*) FROM statut").fetchone()[0], len(self.ms))

    def test_a_change_in_two_steps(self):
        f = self.dossier()
        shown = self.screen05(F21=MEMBER, F22="RETRAITE", F23="01032027", F24="1 234,56", F25="JS60", F26=f,
                              confirm=None)
        self.assertIn("CONFIRMER LE CHANGEMENT DE STATUT", shown)
        self.assertEqual(len(self.rows()), 1)                       # nothing written before the confirm
        self.page.fill("input[name=CONF]", "N")
        self.page.click("input[type=submit]")
        self.assertIn("CHANGEMENT ANNULE", self.page.content())
        self.assertEqual(len(self.rows()), 1)
        out = self.screen05(F21=MEMBER, F22="RETRAITE", F23="01032027", F24="1 234,56", F25="JS60", F26=f)
        self.assertIn('STATUT <span id="statno">RETRAITE-2</span> ENREGISTRE', out)
        self.assertEqual(self.rows()[-1], (2, "RETRAITE", "01032027", 1234.56, "JS60", f))
        screen = self.get(f"/mbr?MBRNO={MEMBER}")
        self.assertIn("STATUT ACTUEL", screen)
        self.assertIn("HISTORIQUE DES STATUTS", screen)
        r = self.bot.read_status(MEMBER)
        self.assertEqual((r["current"]["status"], len(r["history"]), r["current"]["user"]), ("RETRAITE", 2, "DESKBOT"))

    def test_what_the_screen_refuses(self):
        other = self.dossier("VB100007")
        r_file, t_file = self.dossier(), self.dossier(kind="T")
        cases = [
            (dict(F22="RETRAIT", F26=r_file), "ERR 070"),
            (dict(F23="31022027", F26=r_file), "ERR 017"),
            (dict(F24="abc", F26=r_file), "ERR 030"),
            (dict(F25="", F26=r_file), "ERR 021"),
            (dict(F22="TERMINE", F25="JS60", F26=t_file), "ERR 022"),
            (dict(F22="TRANSFERE", F25="", F26=t_file), "ERR 031"),
            (dict(F22="TERMINE", F24="0,00", F25="", F26=t_file), "ERR 032"),
            (dict(F26="R-999999"), "ERR 071"),
            (dict(F26=other), "ERR 072"),
            (dict(F22="TERMINE", F25="", F26=r_file), "ERR 074"),            # a termination on a retirement file
            (dict(F22="DIFFERE", F25="", F26=t_file), "ERR 073"),            # ACTIF does not go to DIFFERE
            (dict(F21="VB999999"), "ERR 004"),
        ]
        for change, err in cases:
            f = dict(F21=MEMBER, F22="RETRAITE", F23="01032027", F24="1 234,56", F25="JS60", F26=r_file)
            f.update(change)
            with self.subTest(err=err):
                out = self.screen05(**f)
                self.assertIn(err, out)
                self.assertNotIn("CONFIRMER", out)
                self.assertEqual(len(self.rows()), 1)

    def test_only_a_change_that_follows(self):
        """RETRAITE on a member already RETRAITE is refused on a retirement file and accepted on a revised pension's
        (M); TERMINE goes on to an answer's status, which does not go back."""
        self.screen05(F21=MEMBER, F22="RETRAITE", F23="01032027", F24="1 234,56", F25="JS60", F26=self.dossier())
        self.assertIn("ERR 073 CHANGEMENT NON PERMIS (RETRAITE -&gt; RETRAITE : DOSSIER M SEULEMENT)",
                      self.screen05(F21=MEMBER, F22="RETRAITE", F23="01032027", F24="1 300,00", F25="JS60",
                                    F26=self.dossier()))
        m = self.dossier(kind="M")
        self.assertIn("ENREGISTRE", self.screen05(F21=MEMBER, F22="RETRAITE", F23="01032027", F24="1 240,10",
                                                  F25="JS60", F26=m))
        self.assertEqual([r[1] for r in self.rows()], ["ACTIF", "RETRAITE", "RETRAITE"])
        no = "VB100007"
        for st, kind, money in (("TERMINE", "T", "500,00"), ("TRANSFERE", "X", "0,00")):
            self.assertIn("ENREGISTRE", self.screen05(F21=no, F22=st, F23="15082026", F24=money, F25="",
                                                      F26=self.dossier(no, kind)))
        self.assertIn("ERR 073", self.screen05(F21=no, F22="DIFFERE", F23="15082026", F24="500,00", F25="",
                                               F26=self.dossier(no, "D")))
        self.assertEqual([r[1] for r in self.rows(no)], ["ACTIF", "TERMINE", "TRANSFERE"])

    def test_busy_before_the_write_and_after_it(self):
        f = self.dossier()
        with mock.patch.object(self.legacy.H, "busy", lambda h: h.send("ERREUR", "SYS-503", status=503) or True):
            out = self.screen05(F21=MEMBER, F22="RETRAITE", F23="01032027", F24="1 234,56", F25="JS60", F26=f)
        self.assertIn("SYS-503", out)
        self.assertEqual(len(self.rows()), 1)                       # busy before the write: nothing written
        with mock.patch.object(self.legacy.H, "answer_lost", lambda h: True):
            out = self.screen05(F21=MEMBER, F22="RETRAITE", F23="01032027", F24="1 234,56", F25="JS60", F26=f)
        self.assertIn("SYS-503", out)
        self.assertEqual(len(self.rows()), 2)                       # after it: written, the answer lost

    def test_the_drill_knob(self):
        f = self.dossier()
        for knob, rows in (("before", 1), ("after", 2)):
            with mock.patch.object(self.legacy, "STATUS_CONFIRM_BUSY", knob):
                out = self.screen05(F21=MEMBER, F22="RETRAITE", F23="01032027", F24="1 234,56", F25="JS60", F26=f)
            self.assertIn("SYS-503", out, knob)
            self.assertEqual(len(self.rows()), rows, knob)


class TheRobot(Screens):

    def posts(self):
        return [p for p in self.page.posts]

    def test_set_and_read_back(self):
        s = self.change()
        out = self.bot.retrying(self.bot.update_status, s)
        self.assertTrue(out["created"])
        self.assertTrue(self.bot.status_matches(out["row"], s))
        self.assertEqual(out["read_back"], out["row"])
        self.assertEqual(self.posts(), ["/statut/new", "/statut/confirm"])
        self.assertEqual(self.rows()[-1], (2, "RETRAITE", "01032027", 1234.56, "JS60", s["file"]))
        self.assertTrue(desk_status.confirmed(out, dict(s, monthly=1234.56)))

    def test_the_same_file_again_changes_nothing(self):
        s = self.change()
        self.bot.retrying(self.bot.update_status, s)
        before = self.posts()
        out = self.bot.retrying(self.bot.update_status, dict(s))
        self.assertFalse(out["created"])
        self.assertEqual(self.posts(), before)                     # no screen 05 at all
        self.assertEqual(len(self.rows()), 2)
        self.assertEqual(out["read_back"], out["row"])

    def test_the_same_file_with_other_values_is_not_ours(self):
        s = self.change()
        self.bot.retrying(self.bot.update_status, s)
        before = self.posts()
        with self.assertRaisesRegex(ValueError, "already holds 1 change"):
            self.bot.retrying(self.bot.update_status, dict(s, monthly=1300.0))
        self.assertEqual(self.posts(), before)
        self.assertEqual(len(self.rows()), 2)

    def test_a_busy_confirm_before_the_write_then_one_change(self):
        hits = {"n": 0}
        real = self.legacy.H.busy

        def busy(h):
            if h.path == "/statut/confirm" and hits["n"] < 1:
                hits["n"] += 1
                h.send("ERREUR", '<p class="err">SYS-503 SYSTEME OCCUPE</p>', status=503)
                return True
            return False
        self.legacy.H.busy = busy
        self.addCleanup(setattr, self.legacy.H, "busy", real)
        s = self.change()
        out = self.bot.retrying(self.bot.update_status, s)
        self.assertTrue(out["created"])
        self.assertEqual(self.posts(), ["/statut/new", "/statut/confirm"] * 2)   # each sent once per whole try
        self.assertEqual(len(self.rows()), 2)

    def test_an_answer_lost_after_the_write_is_never_sent_again(self):
        """The confirm wrote the change and answered busy: the robot gives the try up, reads the status again, finds
        the change on its file and writes nothing more. One change, the confirm posted once."""
        lost = {"n": 0}

        def answer_lost(h):
            lost["n"] += 1
            return lost["n"] == 1
        with mock.patch.object(self.legacy.H, "answer_lost", answer_lost):
            s = self.change()
            out = self.bot.retrying(self.bot.update_status, s)
        self.assertFalse(out["created"])
        self.assertTrue(self.bot.status_matches(out["row"], s))
        self.assertEqual(self.posts(), ["/statut/new", "/statut/confirm"])
        self.assertEqual(len(self.rows()), 2)
        self.assertEqual(lost["n"], 1)

    def test_busy_on_every_confirm_gives_up_and_writes_nothing(self):
        with mock.patch.object(self.legacy, "STATUS_CONFIRM_BUSY", "before"):
            with self.assertRaisesRegex(RuntimeError, f"busy after {self.bot.TRIES} tries"):
                self.bot.retrying(self.bot.update_status, self.change())
        self.assertEqual(len(self.rows()), 1)
        self.assertEqual(self.posts().count("/statut/confirm"), self.bot.TRIES)

    def test_lost_on_every_confirm_still_one_change(self):
        with mock.patch.object(self.legacy, "STATUS_CONFIRM_BUSY", "after"):
            out = self.bot.retrying(self.bot.update_status, self.change())
        self.assertFalse(out["created"])
        self.assertEqual(len(self.rows()), 2)
        self.assertEqual(self.posts().count("/statut/confirm"), 1)

    def test_a_change_the_old_system_refuses(self):
        self.bot.retrying(self.bot.update_status, self.change())
        with self.assertRaisesRegex(ValueError, "ERR 073"):
            self.bot.retrying(self.bot.update_status, self.change())
        with self.assertRaisesRegex(ValueError, "ERR 004"):
            self.bot.update_status(self.change(no="VB999999", file="R-000001"))
        self.assertEqual(len(self.rows()), 2)

    def test_a_refused_change_redriven_writes_nothing(self):
        """The case failed because the old system refused its change (a retirement on a member it shows RETRAITE,
        ERR 073): its re-drive asks again and is refused again, at the input step: no confirm is posted, the history
        and the benefit files are as they were."""
        self.bot.retrying(self.bot.update_status, self.change())
        refused = self.change()
        files = self.legacy.db().execute("SELECT count(*) FROM dossier WHERE no=?", (MEMBER,)).fetchone()[0]
        confirms = self.posts().count("/statut/confirm")
        for _ in ("the pass that failed", "its re-drive"):
            with self.assertRaisesRegex(ValueError, "ERR 073"):
                self.bot.retrying(self.bot.update_status, dict(refused))
        self.assertEqual(self.posts().count("/statut/confirm"), confirms)
        self.assertEqual(len(self.rows()), 2)
        self.assertEqual(self.legacy.db().execute("SELECT count(*) FROM dossier WHERE no=?", (MEMBER,)).fetchone()[0],
                         files)

    def test_the_lookup_never_carries_the_status(self):
        """The record the robot reads for the desk (read_member: all the desk assesses a case on) is the same before
        and after the member's status changes: the status cannot reach a route or a decision."""
        before = self.bot.read_member(MEMBER)
        self.bot.retrying(self.bot.update_status, self.change())
        self.assertEqual(self.rows()[-1][1], "RETRAITE")
        after = self.bot.read_member(MEMBER)
        self.assertEqual(before, after)
        self.assertNotIn("RETRAITE", json.dumps(after))

    def test_a_revised_pension_twice_is_one_change(self):
        """On a revised pension (M) the old system itself would accept the same change twice (RETRAITE to RETRAITE):
        only the robot's read keeps it to one."""
        self.bot.retrying(self.bot.update_status, self.change())
        m = self.change(file=self.dossier(kind="M"), monthly=1240.1)
        self.assertTrue(self.bot.retrying(self.bot.update_status, m)["created"])
        self.assertFalse(self.bot.retrying(self.bot.update_status, dict(m))["created"])
        self.assertEqual([r[1] for r in self.rows()], ["ACTIF", "RETRAITE", "RETRAITE"])


class TheDesksTable(unittest.TestCase):
    """status.due for each kind of case (R92), and None where no file is entered."""

    def c(self, calc_, legacy_no="R-000012", **kw):
        return dict({"calc": calc_, "legacy_no": legacy_no, "member": {"member_no": "VB100006"}}, **kw)

    def test_each_kind(self):
        rows = {
            "retirement": self.c({"retirement_date": "2027-03-01", "monthly": 1234.56, "form": "JS60"}),
            "termination": self.c({"kind": "termination", "entry_type": "T", "entry_date": "2026-08-15",
                                   "termination_date": "2026-08-15", "statement_due": "2027-02-01",
                                   "monthly": 512.34, "deferred_monthly": 512.34, "form": "G060"}, "T-000013"),
            "keep": self.c({"kind": "election", "choice": "deferred", "entry_type": "D", "entry_date": "2026-12-04",
                            "termination_date": "2026-08-15", "received": "2026-12-04",
                            "monthly": 512.34, "deferred_monthly": 512.34, "form": "G060"}, "D-000014"),
            "transfer": self.c({"kind": "election", "choice": "transfer", "entry_type": "X", "entry_date": "2026-12-04",
                                "termination_date": "2026-08-15", "monthly": 512.34, "deferred_monthly": 512.34},
                               "X-000015"),
            "refund": self.c({"kind": "election", "choice": "refund", "entry_type": "B", "entry_date": "2026-12-04",
                              "termination_date": "2026-08-15", "monthly": 20.1, "deferred_monthly": 20.1},
                             "B-000016"),
            "revised": self.c({"kind": "recompute", "entry_type": "M", "entry_date": "2027-03-01", "no_entry": False,
                               "retirement_date": "2027-03-01", "monthly": 1240.1, "form": "JS60"}, "M-000017"),
        }
        want = {
            "retirement": ("RETRAITE", "2027-03-01", 1234.56, "JS60", "R-000012"),
            "termination": ("TERMINE", "2026-08-15", 512.34, None, "T-000013"),
            "keep": ("DIFFERE", "2026-12-04", 512.34, None, "D-000014"),
            "transfer": ("TRANSFERE", "2026-12-04", 0.0, None, "X-000015"),
            "refund": ("REMBOURSE", "2026-12-04", 0.0, None, "B-000016"),
            "revised": ("RETRAITE", "2027-03-01", 1240.1, "JS60", "M-000017"),
        }
        for k, c in rows.items():
            d = desk_status.due(c)
            self.assertEqual((d["status"], d["effective"], d["monthly"], d["form"], d["file"]), want[k], k)
            self.assertEqual(d["member_no"], "VB100006")

    def test_no_file_no_change(self):
        self.assertIsNone(desk_status.due(self.c({"kind": "recompute", "no_entry": True, "entry_type": None,
                                                  "retirement_date": "2027-03-01", "monthly": 1.0}, None)))
        self.assertIsNone(desk_status.due(self.c({"retirement_date": "2027-03-01", "monthly": 1.0, "form": "G060"},
                                                 None)))
        self.assertIsNone(desk_status.due(self.c({"retirement_date": "2027-03-01", "monthly": 1.0, "form": "G060"}),
                                          letter=True))
        self.assertIsNone(desk_status.due(self.c({"kind": "election", "stops": ["x"]})))
        with mock.patch.object(readings, "STATUS_UPDATE", False):
            self.assertIsNone(desk_status.due(self.c({"retirement_date": "2027-03-01", "monthly": 1.0,
                                                      "form": "G060"})))

    def test_a_sent_back_case_keeps_its_file(self):
        d = desk_status.due(self.c({"retirement_date": "2027-03-01", "monthly": 1.0, "form": "G060",
                                    "entered_as": "R-000020"}, None))
        self.assertEqual(d["file"], "R-000020")

    def test_confirmed_needs_the_row_and_the_current_status(self):
        d = desk_status.due(self.c({"retirement_date": "2027-03-01", "monthly": 1234.56, "form": "JS60"}))
        row = dict(d, seq=2)
        self.assertTrue(desk_status.confirmed({"row": row, "read_back": row}, d))
        for bad in ({"monthly": 1234.57}, {"form": "G060"}, {"effective": "2027-04-01"}, {"status": "TERMINE"},
                    {"file": "R-000013"}):
            self.assertFalse(desk_status.confirmed({"row": dict(row, **bad), "read_back": row}, d), bad)
            self.assertFalse(desk_status.confirmed({"row": row, "read_back": dict(row, **bad)}, d), bad)
        self.assertFalse(desk_status.confirmed({"row": row}, d))
        self.assertFalse(desk_status.confirmed(None, d))
        # a figure missing from the calculation stays missing: nothing can confirm it, so nothing is mailed
        d = desk_status.due(self.c({"retirement_date": "2027-03-01", "form": "JS60"}))
        self.assertIsNone(d["monthly"])
        self.assertFalse(desk_status.confirmed({"row": dict(d, monthly=0.0), "read_back": dict(d, monthly=0.0)}, d))


class AgreesWithTheSeparateCalculator(unittest.TestCase):
    """The desk's row (its calculation, its table) and the separate calculator's (its oracle, its table) for the same
    generated members: retirements on the first of March 2027 and terminations on the record's last day. Each side
    runs its own code; nothing is copied from one to the other."""

    def test_retirements(self):
        import oracle
        os.environ.setdefault("FIGURES", os.path.join(ROOT, "rules", "figures.json"))
        n = 0
        for m in generated()["members"][:60]:
            k, _ = calc.calculate(m, date(2027, 3, 1))
            o = oracle.expected({"dob": m["dob"], "joined": m["joined"], "earnings": m["earnings"],
                                 "spouse": m["spouse"], "sex": m["sex"]}, "2027-03-01")
            if not k or o["monthly"] is None:
                continue
            k = dict(k, form="JS60" if m.get("spouse") else "G060")          # as calc.assess adds it (plan 6)
            d = desk_status.due({"calc": k, "legacy_no": "R-000001", "member": m})
            v = verify_status.retirement("2027-03-01", o["monthly"], o["form_code"])
            self.assertTrue(verify_status.same(v, d), (m["member_no"], v, d))
            n += 1
        self.assertGreater(n, 20)

    def test_terminations(self):
        cpm = os.environ.get("CPM2014_XLSX") or os.environ.get("CPM_WORKBOOK")
        if not cpm or not os.path.exists(cpm):
            self.skipTest("the CIA's CPM2014 workbook is not here (CPM2014_XLSX)")
        import termination as desk_term
        spec = importlib.util.spec_from_file_location("verify_termination", os.path.join(ROOT, "verify", "termination.py"))
        vt = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(vt)
        os.environ.setdefault("RULES", os.path.join(ROOT, "rules"))
        n = 0
        for m in generated()["members"][300:420]:
            last = m.get("employment_last_day")
            if not last:
                continue
            accrued, _ = calc.calculate(m, date.fromisoformat(last))
            if not accrued:
                continue
            accrued = dict(accrued, capped_fraction=calc.exact_pension(m, date.fromisoformat(last),
                                                                        accrued["service_months"]))
            try:
                k, _ = desk_term.assess(m, date.fromisoformat(last), date(2026, 12, 1), accrued)
                o = vt.expected_termination({"dob": m["dob"], "joined": m["joined"], "earnings": m["earnings"],
                                             "spouse": m["spouse"], "sex": m["sex"]}, last,
                                            {"termination_date": last, "received": "2026-12-01", "channel": "form",
                                             "record_last_day": last})
            except Exception as e:                      # a case one side cannot value is not compared
                print(f"not compared: {m['member_no']}: {e.__class__.__name__}: {e}")
                continue
            if o.get("deferred_monthly_cents") is None:
                continue
            d = desk_status.due({"calc": k, "legacy_no": "T-000001", "member": m})
            v = verify_status.termination(last, o["deferred_monthly_cents"])
            self.assertTrue(verify_status.same(v, d), (m["member_no"], v, d))
            n += 1
        self.assertGreater(n, 10)


class TheDesksLeg(unittest.TestCase):
    """desk.py: release, status, mailing (R92)."""

    def setUp(self):
        import desk
        self.desk = desk
        self.tmp = tempfile.TemporaryDirectory()
        self.saved = desk.DB
        desk.DB = os.path.join(self.tmp.name, "desk.sqlite")
        desk.init()
        mail = mock.patch.object(self.desk.H, "mail", lambda h, c: {"case_id": c["id"]}, create=True)
        mail.start()
        self.addCleanup(mail.stop)

    def tearDown(self):
        self.desk.DB = self.saved
        self.tmp.cleanup()

    def post(self, path, body=None):
        import test_register_every_case as t
        return t.Backstop.post(self, path, body)

    def add(self, state="entered", decision=None, calc_=None, legacy_no="R-000001"):
        m = copy.deepcopy(member(records=[]))
        con = self.desk.db()
        n = con.execute("SELECT count(*) FROM cases").fetchone()[0]
        cur = con.execute(
            "INSERT INTO cases (request_id, ref, source, sender, subject, text, received, received_from, state, route, "
            "member, extracted, calc, decision, legacy_no, execution_id, lease_exec, created, updated) "
            "VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
            (f"r-{n}", f"ST-{n:016d}", "form", m["email"], None, "", "2026-12-02", "form", state, "clean", json.dumps(m),
             json.dumps(request(m)), json.dumps(calc_ or {"monthly": 1000.0, "retirement_date": "2027-03-01",
                                                          "form": "JS60"}),
             json.dumps(decision) if decision else None, legacy_no, f"e{n}", f"e{n}", "2026-12-02T15:00:00Z",
             "2026-12-02T15:00:00Z"))
        con.commit()
        return cur.lastrowid

    REG = {"register": {"status": 200, "body": {"member_no": FILMED, "records": [], "records_note": None}}}

    def read(self, cid, **change):
        row = dict(self.desk.get(cid)["status_due"], seq=2, changed="2026-12-04", user="DESKBOT", **change)
        return {"row": row, "read_back": row, "created": True}

    def test_nothing_is_mailed_before_the_status_is_read_back(self):
        cid = self.add()
        c = self.desk.get(cid)
        self.assertEqual(c["status_due"], {"member_no": FILMED, "status": "RETRAITE", "effective": "2027-03-01",
                                           "monthly": 1000.0, "form": "JS60", "file": "R-000001"})
        self.assertFalse(c["status_confirmed"])
        st, out = self.post(f"/cases/{cid}/mailing", self.REG)
        self.assertEqual((st, out["error"]), (409, "status"))
        self.assertEqual(self.desk.get(cid)["state"], "entered")
        st, out = self.post(f"/cases/{cid}/release", self.REG)
        self.assertEqual((st, out["state"], out["status_due"]["status"]), (200, "entered", "RETRAITE"))
        self.assertEqual(self.post(f"/cases/{cid}/status", self.read(cid))[0], 200)
        self.assertTrue(self.desk.get(cid)["status_confirmed"])
        self.assertEqual(self.post(f"/cases/{cid}/mailing", self.REG)[0], 200)
        self.assertEqual(self.desk.get(cid)["state"], "mailing")

    def test_a_read_back_that_differs_is_kept_and_refused(self):
        for change in ({"monthly": 1000.01}, {"status": "TERMINE"}, {"file": "R-000002"}, {"form": "G060"}):
            cid = self.add()
            st, out = self.post(f"/cases/{cid}/status", self.read(cid, **change))
            self.assertEqual((st, out["error"]), (409, "status"), change)
            c = self.desk.get(cid)
            self.assertEqual(c["status_read"]["row"][list(change)[0]], list(change.values())[0])
            self.assertFalse(c["status_confirmed"])
            self.assertEqual(self.post(f"/cases/{cid}/mailing", self.REG)[0], 409, change)
        cid = self.add()
        r = self.read(cid)
        r["read_back"] = dict(r["row"], status="TRANSFERE", file="X-000003")   # the file's row, not the current status
        self.assertEqual(self.post(f"/cases/{cid}/status", r)[0], 409)

    def test_a_case_with_no_file_needs_no_status(self):
        cid = self.add(calc_={"kind": "recompute", "no_entry": True, "monthly": 1.0, "retirement_date": "2027-03-01",
                              "changed": False}, legacy_no=None, state="approved",
                       decision={"decision": "approve"})
        self.assertIsNone(self.desk.get(cid)["status_due"])
        self.assertEqual(self.post(f"/cases/{cid}/status", {"row": {}, "read_back": {}})[0], 409)
        letter = {"decision": "letter", "resolution": "ask", "letter": {"subject": "s", "text": "t"}}
        cid = self.add(state="letter", decision=letter)
        self.assertIsNone(self.desk.get(cid)["status_due"])
        self.assertEqual(self.post(f"/cases/{cid}/release", self.REG)[0], 200)
        self.assertEqual(self.post(f"/cases/{cid}/mailing", self.REG)[0], 200)

    def test_release_sends_back_before_the_status(self):
        """A record on the register at the second read: the case goes back to the reviewer at release, before any
        status is set, and the status step is then refused (the case is no longer entered)."""
        cid = self.add()
        pa = {"register": {"status": 200, "body": {"member_no": FILMED, "records": [
            {"code": "PA", "label": "PRESTATION ANTICIPEE", "date": "2025-05-10", "amount": 38400.0}],
            "records_note": None}}}
        st, _ = self.post(f"/cases/{cid}/release", pa)
        self.assertEqual(st, 409)
        c = self.desk.get(cid)
        self.assertEqual((c["state"], c["route"]), ("assessed", "review"))
        self.assertEqual(self.post(f"/cases/{cid}/status", self.read(cid))[0], 409)
        self.assertIsNone(self.desk.get(cid)["status_read"])

    def test_status_only_from_the_mailings_states(self):
        for state in ("assessed", "in_review", "mailing", "sent"):
            cid = self.add(state=state)
            self.assertEqual(self.post(f"/cases/{cid}/status", self.read(cid))[0], 409, state)
            self.assertIsNone(self.desk.get(cid)["status_read"], state)

    def failed(self, cid, why="Set the status (screens): ERR 073 STATUT DEJA RETRAITE (RETRAITE -> RETRAITE : DOSSIER M SEULEMENT)"):
        con = self.desk.update(cid, failed=1, last_error=why)
        con.commit()

    def test_a_refused_status_redrives_without_a_second_file_or_change(self):
        """A case failed after its entry because the old system refused the status change: the re-drive resumes at the
        statement's leg ("send"), never at the entry, so no second benefit file can be made; the entry step is refused,
        no status is recorded, and nothing is mailed. The robot's side: TheRobot.test_a_refused_change_redriven_..."""
        cid = self.add()
        self.failed(cid)
        hooked = []
        with mock.patch.object(self.desk, "hook", hooked.append):
            st, _ = self.post(f"/cases/{cid}/redrive", {})
        self.assertEqual((st, hooked), (202, [cid]))
        c = self.desk.get(cid)
        self.assertEqual((c["state"], bool(c["failed"]), c["next_step"], c["legacy_no"]),
                         ("entered", False, "send", "R-000001"))
        self.assertEqual(self.post(f"/cases/{cid}/entered", {"legacy_no": "R-000002"})[0], 409)
        self.assertEqual(self.desk.get(cid)["legacy_no"], "R-000001")
        self.assertEqual(self.post(f"/cases/{cid}/mailing", self.REG)[0], 409)
        self.assertIsNone(self.desk.get(cid)["status_read"])
        self.failed(cid)                                    # refused again on the re-drive: failed, the same file
        self.assertEqual(self.desk.get(cid)["legacy_no"], "R-000001")

    def test_the_reconciliation_lists_a_file_with_no_status(self):
        st, out = self.post("/reconcile/status")
        self.assertEqual((st, out["entered_without_status"]), (200, []))
        done = self.add()
        self.assertEqual(self.post(f"/cases/{done}/status", self.read(done))[0], 200)
        self.add(state="assessed", legacy_no=None)                      # no file: nothing to list
        held = self.add(state="in_review")                              # sent back to a person after its entry
        st, out = self.post("/reconcile/status")
        self.assertEqual((st, [x["case_id"] for x in out["entered_without_status"]], out["entered"]), (200, [held], 2))
        refused = self.add()
        self.failed(refused)
        closed = self.add(state="closed")                               # declined after its entry
        st, out = self.post("/reconcile/status")
        self.assertEqual(st, 409)
        self.assertEqual([x["case_id"] for x in out["entered_without_status"]], [held, refused, closed])
        self.assertEqual(out["not_held_by_a_person"], [refused, closed])
        with mock.patch.object(readings, "STATUS_UPDATE", False):     # no status due: nothing to list
            self.assertEqual(self.post("/reconcile/status")[0], 200)

    def test_the_setting_off(self):
        with mock.patch.object(readings, "STATUS_UPDATE", False):
            cid = self.add()
            self.assertIsNone(self.desk.get(cid)["status_due"])
            self.assertEqual(self.post(f"/cases/{cid}/mailing", self.REG)[0], 200)


class TheDeskNeverDecidesOnTheStatus(unittest.TestCase):
    """The old system's status is the stand-in's simplification (every member starts ACTIF; it lags the employment
    record until a clerk, now the desk, updates it): the desk sets it and reads it back, and never routes or decides
    on it. Every function of the desk's modules that names it is listed here; a new one makes this test fail. In
    desk.py: init (its column), get (what is due, whether it is confirmed), do_POST (the release, status and mailing
    steps), reconcile_status."""

    WORDS = re.compile(r"member_status|status_read|status_due|status_confirmed|STATUS_UPDATE|\bstatut\b|"
                       r"\b(?:ACTIF|RETRAITE|TERMINE|DIFFERE|TRANSFERE|REMBOURSE)\b")
    ALLOWED = {"desk.py": {"init", "get", "do_POST", "reconcile_status"}, "member_status.py": {"due"}}

    def test_only_the_statement_leg_reads_it(self):
        found = {}
        for p in sorted(glob.glob(os.path.join(ROOT, "services", "desk", "*.py"))):
            src = open(p, encoding="utf-8").read()
            names = {n.name for n in ast.walk(ast.parse(src)) if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef))
                     and self.WORDS.search(ast.get_source_segment(src, n) or "")}
            if names:
                found[os.path.basename(p)] = names
        self.assertEqual(found, self.ALLOWED)

    def test_in_the_step_handler_only_the_statement_legs_steps(self):
        """do_POST names the status only from its status step on (the status step, then the release and mailing
        branch); the steps before it (read, lookup, assess, queue, the entry) never do."""
        src = open(os.path.join(ROOT, "services", "desk", "desk.py"), encoding="utf-8").read()
        h = next(n for n in ast.walk(ast.parse(src)) if isinstance(n, ast.FunctionDef) and n.name == "do_POST")
        lines = (ast.get_source_segment(src, h) or "").splitlines()
        hits = [i for i, x in enumerate(lines) if self.WORDS.search(x)]
        self.assertTrue(hits)
        start = next(i for i, x in enumerate(lines) if x.strip() == 'elif step == "status":')
        self.assertGreaterEqual(min(hits), start, [lines[i].strip() for i in hits if i < start])


class TheHarnessScore(unittest.TestCase):
    """harness/run.py score_status: the status read from the old system's screens (here a stand-in for the robot's
    answer) against the separate calculator's, case by case. It can fail: a wrong amount, a second change on one file,
    a missing change, a routed case's own change and a change no sent case explains are each counted."""

    def setUp(self):
        sys.path.insert(0, os.path.join(ROOT, "harness"))
        import run
        self.run = run

    def score(self, hist, found, expect, every):
        def call(method, url, body=None):
            if url.endswith("/report/cases"):
                return 200, every
            no = url.split("/member/")[1].split("/")[0]
            return (200, {"history": hist[no]}) if no in hist else (502, {"error": "busy"})
        rows = [{"id": i} for i in found]
        with mock.patch.object(self.run, "call", call), mock.patch.object(self.run.time, "sleep"):
            return self.run.score_status(rows, found, expect)

    ACTIF = {"seq": 1, "status": "ACTIF", "effective": "1998-05-01", "monthly": 0.0, "form": None, "file": None}

    def row(self, seq, status, file, monthly, effective="2027-03-01", form="JS60"):
        return {"seq": seq, "status": status, "effective": effective, "monthly": monthly, "form": form, "file": file}

    def case(self, cid, no, state, route, file, failed=0):
        return {"id": cid, "member": {"member_no": no}, "state": state, "route": route, "legacy_no": file,
                "failed": failed, "status_due": {"status": "RETRAITE"} if file else None}

    def test_counts(self):
        want = verify_status.retirement("2027-03-01", "1234.56", "JS60")
        hist = {"VB1": [self.ACTIF, self.row(2, "RETRAITE", "R-000001", 1234.56)],          # right
                "VB2": [self.ACTIF, self.row(2, "RETRAITE", "R-000002", 1234.57)],          # a cent off
                "VB3": [self.ACTIF, self.row(2, "RETRAITE", "R-000003", 1234.56),
                        self.row(3, "RETRAITE", "R-000003", 1234.56)],                      # twice on one file
                "VB4": [self.ACTIF],                                                        # sent, never changed
                "VB5": [self.ACTIF],                                                        # routed, unchanged
                "VB6": [self.ACTIF, self.row(2, "RETRAITE", "R-000099", 1.0)],              # routed, a stray change
                "VB7": [self.ACTIF, self.row(2, "RETRAITE", "R-000007", 1234.56)]}          # failed after the change
        found = {"1": self.case(1, "VB1", "sent", "clean", "R-000001"), "2": self.case(2, "VB2", "sent", "clean", "R-000002"),
                 "3": self.case(3, "VB3", "sent", "clean", "R-000003"), "4": self.case(4, "VB4", "sent", "clean", "R-000004"),
                 "5": self.case(5, "VB5", "in_review", "review", None),
                 "6": self.case(6, "VB6", "in_review", "review", None),
                 "7": self.case(7, "VB7", "entered", "clean", "R-000007", failed=1)}
        expect = {k: (want, None) for k in found}
        every = [dict(c, state=c["state"]) for c in found.values()]
        st = self.score(hist, found, expect, every)
        verdicts = {x["id"]: x["verdict"] for x in st["cases"]}
        self.assertEqual(verdicts, {"1": "right", "2": "wrong", "3": "wrong", "4": "wrong", "5": "routed, unchanged",
                                    "6": "routed, changed", "7": "failed, changed"})
        self.assertEqual((st["right"], st["wrong"], st["routed"], st["routed_changed"], st["failed_changed"],
                          st["double_changes"], st["unreadable"]), (1, 3, 2, 1, 1, 1, 0))

    def test_a_member_not_read_is_counted_never_passed(self):
        found = {"1": self.case(1, "VB1", "sent", "clean", "R-000001")}
        st = self.score({}, found, {"1": (verify_status.retirement("2027-03-01", "1", "JS60"), None)}, [])
        self.assertEqual((st["unreadable"], st["right"]), (1, 0))

    def test_a_change_another_sent_case_explains_is_not_the_routed_cases(self):
        hist = {"VB1": [self.ACTIF, self.row(2, "TERMINE", "T-000001", 500.0, "2026-08-15", None)]}
        found = {"9": self.case(9, "VB1", "in_review", "review", None)}
        setup = {"id": 8, "member": {"member_no": "VB1"}, "state": "sent", "route": "clean", "legacy_no": "T-000001"}
        st = self.score(hist, found, {}, [setup])
        self.assertEqual(st["cases"][0]["verdict"], "routed, unchanged")
        st = self.score(hist, found, {}, [dict(setup, state="in_review")])
        self.assertEqual(st["cases"][0]["verdict"], "routed, changed")


if __name__ == "__main__":
    unittest.main()
