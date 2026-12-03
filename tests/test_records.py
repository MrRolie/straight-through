"""The old system's register of benefit records (screen F11) and the robot's reading of it: the author's choice of
2026-12-02 from the project's proposed options, "Add records to old system" (docs/termination.md section 11).

"None" read by the robot counts as confirmed only when the whole register was read: the register's own total of 0
with its AUCUNE INSCRIPTION line. A register not loaded, a missing table, a total that does not count the rows, or a
row the robot cannot read is not "none" (`records` null), and a record present is never read as none. The robot is
services/bot/bot.py's own read_member, against the simulated old system's own screens on a loopback port."""
import http.cookiejar
import importlib.util
import json
import os
import re
import sys
import tempfile
import threading
import types
import unittest
import urllib.parse
import urllib.request
from unittest import mock

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from test_recompute import ROOT, ScreenPage, _Anything, generated  # noqa: E402


def register():
    return generated()["benefit_records"]["members"]


class Register(unittest.TestCase):
    """The simulated old system seeded with the first 40 generated members, the payroll file and, unless a test says
    otherwise, their register entries; VB100005 is given two entries here, VB100006 none."""

    SEEDED = True

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        raw = generated()
        self.ms = raw["members"][:40]
        nos = {m["member_no"] for m in self.ms}
        reg = {no: r for no, r in register().items() if no in nos and no not in ("VB100005", "VB100006")}
        reg["VB100005"] = [{"code": "SA", "date": "2019-05-12", "amount": 12000.0},
                           {"code": "RS", "date": "2021-02-01", "amount": 8500.5}]
        self.reg = reg
        seed = {"members": self.ms, "payroll_year_end": raw["payroll_year_end"]}
        if self.SEEDED:
            seed["benefit_records"] = {"members": reg}
        path = os.path.join(self.tmp.name, "members.json")
        with open(path, "w", encoding="utf-8") as f:
            json.dump(seed, f)
        env = {"LEGACY_DB": os.path.join(self.tmp.name, "legacy.sqlite"), "LEGACY_SEED": path, "LEGACY_BUSY_RATE": "0"}
        with mock.patch.dict(os.environ, env):
            spec = importlib.util.spec_from_file_location("legacy_reg", os.path.join(ROOT, "services", "legacy", "legacy.py"))
            self.legacy = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(self.legacy)
        self.legacy.init()
        from http.server import ThreadingHTTPServer
        self.srv = ThreadingHTTPServer(("127.0.0.1", 0), self.legacy.H)
        threading.Thread(target=self.srv.serve_forever, daemon=True).start()
        self.base = f"http://127.0.0.1:{self.srv.server_address[1]}"
        self.web = urllib.request.build_opener(urllib.request.HTTPCookieProcessor(http.cookiejar.CookieJar()))
        self.web.open(self.base + "/login", urllib.parse.urlencode({"USERID": "DESKBOT", "PASSWD": "local-test"}).encode())
        fake = types.ModuleType("playwright.sync_api")
        fake.sync_playwright = _Anything()
        pkg = types.ModuleType("playwright")
        pkg.sync_api = fake
        with mock.patch.dict(sys.modules, {"playwright": pkg, "playwright.sync_api": fake}):
            spec = importlib.util.spec_from_file_location("bot_reg", os.path.join(ROOT, "services", "bot", "bot.py"))
            self.bot = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(self.bot)
        self.bot.LEGACY = self.base

    def tearDown(self):
        self.srv.shutdown()
        self.srv.server_close()
        self.tmp.cleanup()

    def get(self, path):
        return self.web.open(self.base + path).read().decode("latin-1")

    def read(self, no, alter=None):
        self.bot.page = ScreenPage(lambda url: self.web.open(url).read().decode("latin-1"), None, alter)
        return self.bot.read_member(no)


class TheRegister(Register):
    def test_the_screen(self):
        f11 = self.get("/mbr/inscr?MBRNO=VB100005")
        self.assertIn("<td>SA</td><td>SAISIE DE DROITS</td><td>12052019</td><td>12 000,00</td>", f11)
        self.assertIn("<td>RS</td><td>RACHAT DE SERVICE PASSE</td><td>01022021</td><td>8 500,50</td>", f11)
        self.assertIn("<tr><td>TOTAL</td><td>2</td>", f11)
        self.assertNotIn("AUCUNE INSCRIPTION", f11)
        f11 = self.get("/mbr/inscr?MBRNO=VB100006")
        self.assertIn("<tr><td>TOTAL</td><td>0</td>", f11)
        self.assertIn("AUCUNE INSCRIPTION", f11)
        self.assertIn("F11=INSCRIPTIONS", self.get("/mbr?MBRNO=VB100006"))
        self.assertIn("ERR 004", self.get("/mbr/inscr?MBRNO=VB999999"))

    def test_the_robot_reads_it_all(self):
        """Every entry the seed holds, for each of the 40 members, and none where there is none."""
        for m in self.ms:
            r = self.read(m["member_no"])
            want = [{"code": x["code"], "date": x["date"], "amount": x["amount"]} for x in self.reg.get(m["member_no"], [])]
            self.assertEqual([{k: x[k] for k in ("code", "date", "amount")} for x in r["records"]], want, m["member_no"])
            self.assertIsNone(r["records_note"])
        self.assertTrue(any(self.reg.get(m["member_no"]) for m in self.ms if m["member_no"] != "VB100005"),
                        "the generated register gives none of the first 40 members a record")
        self.assertEqual(self.read("VB100006")["records"], [])

    def test_a_record_present_is_never_read_as_none(self):
        """The mutant the choice forbids: a register with a record, shown in any way the robot does not fully read,
        never comes back as [] (none, confirmed); each comes back null, with the reason."""
        for what, alter in (
                ("rows dropped, total kept", lambda p, h: re.sub(r"<tr><td>(SA|RS)</td>.*?</tr>", "", h)
                 if p == "/mbr/inscr" else h),
                ("one row dropped", lambda p, h: re.sub(r"<tr><td>SA</td>.*?</tr>", "", h) if p == "/mbr/inscr" else h),
                ("total line dropped", lambda p, h: re.sub(r"<tr><td>TOTAL</td>.*?</tr>", "", h)
                 if p == "/mbr/inscr" else h),
                ("table renamed", lambda p, h: h.replace('id="inscr"', 'id="other"') if p == "/mbr/inscr" else h),
                ("an unknown code", lambda p, h: h.replace("<td>SA</td><td>SAISIE DE DROITS</td>",
                                                           "<td>ZZ</td><td>SAISIE DE DROITS</td>") if p == "/mbr/inscr" else h),
                ("a bad date", lambda p, h: h.replace("12052019", "32052019") if p == "/mbr/inscr" else h),
                ("a bad amount", lambda p, h: h.replace("12 000,00", "N/D") if p == "/mbr/inscr" else h),
                ("not loaded", lambda p, h: '<p class="err">ERR 060 REGISTRE DES INSCRIPTIONS NON CHARGE</p>'
                 if p == "/mbr/inscr" else h),
                ("another member's register", lambda p, h: h.replace("NO PARTICIPANT VB100005", "NO PARTICIPANT VB100006")
                 if p == "/mbr/inscr" else h),
                ("no member number on the screen", lambda p, h: re.sub(r'<p id="inscrmbr">.*?</p>', "", h)
                 if p == "/mbr/inscr" else h)):
            r = self.read("VB100005", alter)
            self.assertIsNone(r["records"], what)
            self.assertTrue(r["records_note"], what)
        r = self.read("VB100005")
        self.assertEqual([x["code"] for x in r["records"]], ["SA", "RS"])

    def test_none_needs_the_registers_own_line(self):
        """A total of 0 without AUCUNE INSCRIPTION, or rows the total does not count, is not none."""
        for what, alter in (("no AUCUNE line", lambda p, h: h.replace("<p>AUCUNE INSCRIPTION</p>", "")
                             if p == "/mbr/inscr" else h),
                            ("a total of 1 over no row", lambda p, h: h.replace("<td>TOTAL</td><td>0</td>",
                                                                               "<td>TOTAL</td><td>1</td>")
                             if p == "/mbr/inscr" else h)):
            r = self.read("VB100006", alter)
            self.assertIsNone(r["records"], what)


class ReadAgainBeforeMailing(Register):
    """The robot's second read of F11 (GET /member/<no>/register), made just before a termination's statement is
    mailed: an entry recorded since the first read is seen; another member's screen is not "none"."""

    def again(self, no, alter=None):
        self.bot.page = ScreenPage(lambda url: self.web.open(url).read().decode("latin-1"), None, alter)
        return self.bot.read_register_screen(no)

    def test_an_entry_recorded_since_is_seen(self):
        self.assertEqual(self.again("VB100006"), ([], None))
        con = self.legacy.db()
        con.execute("INSERT INTO inscription VALUES (?,?,?,?,?)", ("VB100006", 1, "SA", "03042026", 2500.0))
        con.commit()
        records, note = self.again("VB100006")
        self.assertIsNone(note)
        self.assertEqual([(r["code"], r["date"], r["amount"]) for r in records], [("SA", "2026-04-03", 2500.0)])

    def test_another_members_screen_or_none(self):
        records, note = self.again("VB100006", lambda p, h: h.replace("NO PARTICIPANT VB100006", "NO PARTICIPANT VB100007")
                                   if p == "/mbr/inscr" else h)
        self.assertIsNone(records)
        self.assertIn("does not show member VB100006", note)
        records, note = self.again("VB999999")
        self.assertIsNone(records)
        self.assertIn("ERR 004", note)


class TheRegisterNotLoaded(Register):
    """A seed without the register (an older seed): F11 says so, and the robot reads nothing as none."""

    SEEDED = False

    def test_not_loaded(self):
        self.assertIn("ERR 060", self.get("/mbr/inscr?MBRNO=VB100006"))
        r = self.read("VB100006")
        self.assertIsNone(r["records"])
        self.assertIn("ERR 060", r["records_note"])


if __name__ == "__main__":
    unittest.main()
