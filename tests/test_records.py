"""The old system's register of benefit records (screen F11) and the robot's reading of it: the author's choice of
2026-12-02 from the project's proposed options, "Add records to old system" (docs/termination.md section 11).

"None" read by the robot counts as confirmed only when the whole register was read: the register's own total of 0
with its AUCUNE INSCRIPTION line. A register not loaded, a missing table, a total that does not count the rows, or a
row the robot cannot read is not "none" (`records` null), and a record present is never read as none. The robot is
services/bot/bot.py's own read_member, against the simulated old system's own screens on a loopback port."""
import html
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
import urllib.error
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


class _Text:
    def __init__(self, text):
        self.text = text

    def inner_text(self):
        return self.text


class FormPage:
    """A stand-in for the robot's browser page that also sends the old system's forms: `goto` is a GET, `click`
    posts the screen's form (its hidden fields and what was filled) to its action, `reload` sends the last request
    again as a browser does (a POST again with the same fields). Every load is the simulated old system's own
    answer, a busy screen (status 503) included."""

    def __init__(self, web, base):
        self.web, self.base = web, base
        self.url, self.html, self.fields, self.gets, self.posts = "", "", {}, [], []
        self.last = None

    def reload(self):
        url, data = self.last
        (self.posts if data else self.gets).append(urllib.parse.urlsplit(url).path)
        self.load(url, data)

    def load(self, url, data=None):
        self.url, self.last = url, (url, data)
        try:
            self.html = self.web.open(url, data).read().decode("latin-1")
        except urllib.error.HTTPError as e:
            self.html = e.read().decode("latin-1")

    def goto(self, url):
        self.gets.append(urllib.parse.urlsplit(url).path)
        self.load(url)

    def fill(self, sel, value):
        self.fields[re.search(r"name=(\w+)", sel).group(1)] = value

    def click(self, sel):
        action = re.search(r'<form method="post" action="([^"]+)">', self.html).group(1)
        data = {k: html.unescape(v) for k, v in re.findall(r'<input type="hidden" name="(\w+)" value="([^"]*)">',
                                                         self.html)}
        data.update(self.fields)
        self.fields = {}
        self.posts.append(action)
        self.load(self.base + action, urllib.parse.urlencode(data).encode("latin-1"))

    def content(self):
        return self.html

    def query_selector(self, sel):
        m = re.search(rf'<(\w+)[^>]*id="{sel[1:]}"[^>]*>(.*?)</\1>', self.html, re.S)
        return _Text(re.sub(r"<[^>]+>", "", m.group(2))) if m else None

    def query_selector_all(self, sel):
        return [_Text(t) for t in re.findall(rf'class="{sel[1:]}">([^<]*)<', self.html)]

    def screenshot(self, path):
        pass


class TheOldSystemBusy(Register):
    """A "system busy" screen (SYS-503) on a screen the robot only reads is that screen's own: the robot loads the
    same screen again, with its back-off, up to TRIES times (services/bot/bot.py, goto). A busy answer to a form the
    robot sends (the entry's confirm, a POST) is never sent again there: the entry is given up as busy and started
    again from its search by reference."""

    def busy_on(self, paths, times):
        """The old system answers busy on the first `times` loads of each of these screens, then normally."""
        hits = {}
        real = self.legacy.H.busy
        self.legacy.BUSY_RATE = 1.0

        def busy(h):
            p = urllib.parse.urlsplit(h.path).path
            if p in paths and hits.get(p, 0) < times:
                hits[p] = hits.get(p, 0) + 1
                return real(h)
            return False
        self.legacy.H.busy = busy
        self.addCleanup(setattr, self.legacy.H, "busy", real)
        return hits

    def setUp(self):
        super().setUp()
        sleep = mock.patch.object(self.bot.time, "sleep")
        self.slept = sleep.start()
        self.addCleanup(sleep.stop)
        shots = tempfile.TemporaryDirectory()
        self.addCleanup(shots.cleanup)
        self.bot.SHOTS = shots.name

    def screens(self):
        """The lookup's page (the tests' screen reader), which also shows a busy screen sent with status 503."""
        def fetch(url):
            try:
                return self.web.open(url).read().decode("latin-1")
            except urllib.error.HTTPError as e:
                return e.read().decode("latin-1")
        return ScreenPage(fetch)

    def test_two_busy_loads_of_every_screen(self):
        """Each of the lookup's five screens busy twice, then normal: the lookup succeeds at its first whole try,
        each screen loaded three times. Restarting the whole read on any busy screen gave up on this lookup."""
        screens = {"/mbr", "/mbr/cloture", "/mbr/gains", "/mbr/emploi", "/mbr/inscr"}
        hits = self.busy_on(screens, 2)
        page = self.screens()
        self.bot.page = page
        tries = []

        def once(no):
            tries.append(no)
            return self.bot.read_member(no)
        r = self.bot.retrying(once, "VB100005")
        self.assertEqual(len(tries), 1)
        self.assertEqual(hits, {p: 2 for p in screens})
        self.assertEqual(sorted(set(page.visits)), sorted(screens))
        self.assertTrue(all(page.visits.count(p) == 3 for p in screens), page.visits)
        self.assertEqual([(x["code"], x["amount"]) for x in r["records"]], [("SA", 12000.0), ("RS", 8500.5)])
        self.assertEqual([c.args[0] for c in self.slept.call_args_list], [0.5, 1.0] * 5)

    def test_a_screen_busy_on_every_load(self):
        """A screen busy TRIES times running gives the read up as busy, and the outer retry starts it again: the
        lookup ends "old system busy after TRIES tries", never as a member or a record read."""
        self.busy_on({"/mbr/gains"}, 99)
        page = self.screens()
        self.bot.page = page
        with self.assertRaisesRegex(RuntimeError, f"old system busy after {self.bot.TRIES} tries"):
            self.bot.retrying(self.bot.read_member, "VB100005")
        self.assertEqual(page.visits.count("/mbr/gains"), self.bot.TRIES * self.bot.TRIES)

    def case(self):
        return {"member_no": "VB100006", "type": "R", "retirement_date": "2027-03-01", "form": "JS60",
                "monthly": 1234.56, "ref": "TEST-BUSY-0001"}

    def dossiers(self):
        return self.legacy.db().execute("SELECT type, no, refext FROM dossier").fetchall()

    def test_a_busy_confirm_is_never_posted_again(self):
        """The confirm (a POST) answered busy: that one entry sends it once and stops as busy; no dossier is made."""
        hits = self.busy_on({"/dos/confirm"}, 99)
        page = FormPage(self.web, self.base)
        self.bot.page = page
        with self.assertRaises(self.bot.Busy):
            self.bot.enter_case(self.case())
        self.assertEqual(page.posts, ["/dos/new", "/dos/confirm"])
        self.assertEqual(page.gets, ["/dos/find", "/dos/new"])
        self.assertEqual(hits, {"/dos/confirm": 1})
        self.assertEqual(self.dossiers(), [])
        self.slept.assert_not_called()

    def test_a_busy_confirm_then_one_dossier(self):
        """Busy on the first confirm only: the outer retry searches by reference, enters again, and exactly one
        dossier is made, each confirm sent once per whole try."""
        self.busy_on({"/dos/confirm"}, 1)
        page = FormPage(self.web, self.base)
        self.bot.page = page
        out = self.bot.retrying(self.bot.enter_case, self.case())
        self.assertTrue(out["created"])
        self.assertEqual(page.posts, ["/dos/new", "/dos/confirm"] * 2)
        self.assertEqual(page.gets, ["/dos/find", "/dos/new"] * 2)
        self.assertEqual([tuple(r) for r in self.dossiers()], [("R", "VB100006", "TEST-BUSY-0001")])


if __name__ == "__main__":
    unittest.main()
