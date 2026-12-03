"""ENCLUME 3.1: the FICTIONAL plan's old administration system.

It has no API by design: only HTML screens behind a login, with cryptic field
codes, DDMMYYYY dates, comma decimals, a one-time token on each form, a confirm
step, and a configurable share of "system busy" failures. The automation must
operate it through its screens like a person would.

Standard library only. State in SQLite.
"""
import html
import json
import os
import random
import secrets
import sqlite3
import time
from datetime import date
from http.cookies import SimpleCookie
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, urlparse

DB = os.environ.get("LEGACY_DB", "/data/legacy.sqlite")
SEED = os.environ.get("LEGACY_SEED", "/seed/members.json")
USERS = {os.environ.get("LEGACY_USER", "DESKBOT"): os.environ.get("LEGACY_PASSWORD", "local-test")}
BUSY_RATE = float(os.environ.get("LEGACY_BUSY_RATE", "0.05"))
SESSION_SECONDS = 300
SESSIONS = {}   # sid -> (user, expires)
TOKENS = set()  # one-time form tokens


def db():
    con = sqlite3.connect(DB)
    con.row_factory = sqlite3.Row
    return con


def init():
    con = db()
    con.executescript("""
    CREATE TABLE IF NOT EXISTS mbr (no TEXT PRIMARY KEY, nom TEXT, prenom TEXT, sexe TEXT, dnais TEXT,
        dadh TEXT, langue TEXT, adresse TEXT, courriel TEXT, conj_nom TEXT, conj_dnais TEXT);
    CREATE TABLE IF NOT EXISTS gains (no TEXT, annee INTEGER, montant REAL, PRIMARY KEY (no, annee));
    CREATE TABLE IF NOT EXISTS dossier (id INTEGER PRIMARY KEY AUTOINCREMENT, no TEXT, type TEXT,
        dretr TEXT, forme TEXT, rente REAL, refext TEXT UNIQUE, cree TEXT);
    CREATE TABLE IF NOT EXISTS emploi (no TEXT PRIMARY KEY, dfin TEXT);
    CREATE TABLE IF NOT EXISTS paie_fichier (no TEXT, annee INTEGER, base REAL, prime REAL, dpaie TEXT, motif TEXT,
        PRIMARY KEY (no, annee));
    CREATE TABLE IF NOT EXISTS cloture (no TEXT, annee INTEGER, base REAL, prime REAL, dpaie TEXT, dcloture TEXT,
        PRIMARY KEY (no, annee));
    CREATE TABLE IF NOT EXISTS annee_close (annee INTEGER PRIMARY KEY, dcloture TEXT, n INTEGER);
    CREATE TABLE IF NOT EXISTS inscription (no TEXT, seq INTEGER, code TEXT, dinscr TEXT, montant REAL,
        PRIMARY KEY (no, seq));
    CREATE TABLE IF NOT EXISTS registre_charge (dcharge TEXT, n INTEGER);
    """)
    if con.execute("SELECT COUNT(*) FROM mbr").fetchone()[0] == 0 and os.path.exists(SEED):
        for m in json.load(open(SEED, encoding="utf-8"))["members"]:
            sp = m.get("spouse") or {}
            con.execute("INSERT INTO mbr VALUES (?,?,?,?,?,?,?,?,?,?,?)", (
                m["member_no"], m["surname"].upper(), m["given"].upper(), m["sex"], ddmmyyyy(m["dob"]),
                ddmmyyyy(m["joined"]), m["lang"].upper(), m["address"].upper(), m["email"],
                (sp.get("name") or "").upper(), ddmmyyyy(sp["dob"]) if sp.get("dob") else ""))
            for y, amt in m["earnings"].items():
                con.execute("INSERT INTO gains VALUES (?,?,?)", (m["member_no"], int(y), amt))
    # The employment record (the last day of employment), in its own table so an older database gains it too.
    if con.execute("SELECT COUNT(*) FROM emploi").fetchone()[0] == 0 and os.path.exists(SEED):
        for m in json.load(open(SEED, encoding="utf-8"))["members"]:
            if m.get("employment_last_day"):
                con.execute("INSERT INTO emploi VALUES (?,?)", (m["member_no"], ddmmyyyy(m["employment_last_day"])))
    # The payroll's year-end file (FICTIONAL), held until the year is closed by screen 04 (its own tables, so an
    # older database gains them). Until then the earnings screen shows the annual base salary on record.
    if con.execute("SELECT COUNT(*) FROM paie_fichier").fetchone()[0] == 0 and os.path.exists(SEED):
        p = json.load(open(SEED, encoding="utf-8")).get("payroll_year_end") or {}
        for no, r in (p.get("members") or {}).items():
            con.execute("INSERT INTO paie_fichier VALUES (?,?,?,?,?,?)",
                        (no, int(p["year"]), r["base_paid"], r["bonus"], ddmmyyyy(p["last_pay"]), r["why"]))
    # The years before the payroll file's year were closed before this record begins: each member's earnings for them
    # are final (F10, plan 2.4 as chosen on R36), with no bonus and no last-pay date on record (FICTIONAL).
    if con.execute("SELECT COUNT(*) FROM cloture WHERE dcloture IS NULL").fetchone()[0] == 0:
        first_open = con.execute("SELECT MIN(annee) FROM paie_fichier").fetchone()[0]
        if first_open:
            con.execute("INSERT OR IGNORE INTO cloture SELECT no, annee, montant, 0, NULL, NULL FROM gains "
                        "WHERE annee < ?", (first_open,))
    # The register of benefit records (screen F11, FICTIONAL): early benefits, seizures, transfers and partitions of
    # benefits, transfers in, purchases of past service (r. 6 s. 58(5)(b), (g)). Loaded once, from the seed's
    # `benefit_records`; until it is loaded (an older seed without it), F11 says so and shows no "none".
    if not con.execute("SELECT 1 FROM registre_charge").fetchone() and os.path.exists(SEED):
        with open(SEED, encoding="utf-8") as fh:
            reg = json.load(fh).get("benefit_records")
        if isinstance(reg, dict) and isinstance(reg.get("members"), dict):
            n = 0
            for no, recs in reg["members"].items():
                for i, r in enumerate(recs, 1):
                    con.execute("INSERT INTO inscription VALUES (?,?,?,?,?)",
                                (no, i, r["code"], ddmmyyyy(r["date"]), r.get("amount") or 0.0))
                    n += 1
            con.execute("INSERT INTO registre_charge VALUES (?,?)", (time.strftime("%d%m%Y"), n))
    con.commit()
    con.close()


# The register's codes (screen F11), as the old system names them.
INSCRIPTIONS = {"PA": "PRESTATION ANTICIPEE", "SA": "SAISIE DE DROITS", "CE": "CESSION DE DROITS ENTRE CONJOINTS",
                "PT": "PARTAGE DE DROITS ENTRE CONJOINTS", "TR": "TRANSFERT RECU AU REGIME",
                "RS": "RACHAT DE SERVICE PASSE"}


def ddmmyyyy(iso):
    y, m, d = iso.split("-")
    return f"{d}{m}{y}"


def valid_ddmmyyyy(s):
    try:
        date(int(s[4:8]), int(s[2:4]), int(s[0:2]))
        return len(s) == 8
    except ValueError:
        return False


def money(x):
    whole, cents = f"{x:,.2f}".split(".")
    return whole.replace(",", " ") + "," + cents


def parse_money(s):
    return float(s.replace(" ", "").replace(" ", "").replace(",", "."))


PAGE = """<!DOCTYPE HTML PUBLIC "-//W3C//DTD HTML 4.01 Transitional//EN">
<html><head><title>ENCLUME 3.1 - {title}</title>
<style>body{{background:#c0c0c0;font-family:"Courier New",monospace;font-size:13px}}
.hdr{{background:#000080;color:#fff;padding:3px}} .err{{color:#c00;font-weight:bold}}
table.scr td{{border:1px solid #808080;padding:2px 6px;background:#fff}} .lbl{{background:#e0e0e0!important}}
.fk{{background:#000080;color:#ff0;padding:2px}}</style></head>
<body><div class="hdr">ENCLUME 3.1 &nbsp; FERRONNERIE VAL-BRUME INC. (FICTIF) &nbsp; {title}</div>
{body}<p class="fk">{keys}</p></body></html>"""


class H(BaseHTTPRequestHandler):
    server_version = "ENCLUME/3.1"

    def log_message(self, fmt, *args):
        pass

    def send(self, title, body, keys="F3=MENU &nbsp; F12=QUITTER", status=200, headers=()):
        data = PAGE.format(title=title, body=body, keys=keys).encode("latin-1", errors="xmlcharrefreplace")
        self.send_response(status)
        self.send_header("Content-Type", "text/html; charset=ISO-8859-1")
        for k, v in headers:
            self.send_header(k, v)
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def redirect(self, to, headers=()):
        self.send_response(303)
        self.send_header("Location", to)
        for k, v in headers:
            self.send_header(k, v)
        self.end_headers()

    def form(self):
        n = int(self.headers.get("Content-Length") or 0)
        raw = self.rfile.read(n).decode("latin-1")
        return {k: v[0].strip() for k, v in parse_qs(raw, keep_blank_values=True).items()}

    def user(self):
        c = SimpleCookie(self.headers.get("Cookie", ""))
        sid = c["ENCLUMESID"].value if "ENCLUMESID" in c else None
        s = SESSIONS.get(sid)
        if not s or s[1] < time.time():
            return None
        SESSIONS[sid] = (s[0], time.time() + SESSION_SECONDS)
        return s[0]

    def token(self):
        t = secrets.token_hex(8)
        TOKENS.add(t)
        return f'<input type="hidden" name="TKN" value="{t}">'

    def busy(self):
        if random.random() < BUSY_RATE:
            self.send("ERREUR", '<p class="err">SYS-503 SYSTEME OCCUPE - REESSAYER PLUS TARD</p>', status=503)
            return True
        return False

    def do_GET(self):
        u = urlparse(self.path)
        q = {k: v[0] for k, v in parse_qs(u.query).items()}
        if u.path in ("/", "/login"):
            return self.send("CONNEXION", f"""<form method="post" action="/login"><table class="scr">
<tr><td class="lbl">CODE USAGER</td><td><input name="USERID" maxlength="8"></td></tr>
<tr><td class="lbl">MOT DE PASSE</td><td><input name="PASSWD" type="password"></td></tr></table>
<input type="submit" value="ENTREE"></form>""", keys="ENTREE=CONNEXION")
        user = self.user()
        if not user:
            return self.redirect("/login")
        if u.path == "/menu":
            return self.send("MENU PRINCIPAL", """<pre>
 01  <a href="/mbr">CONSULTATION PARTICIPANT</a>
 02  <a href="/dos/new">SAISIE DOSSIER DE PRESTATION</a>
 03  <a href="/dos/find">RECHERCHE DOSSIER PAR REFERENCE EXTERNE</a>
 04  <a href="/paie/cloture">CLOTURE ANNUELLE DES GAINS (FICHIER DE PAIE)</a>
</pre>""")
        if u.path == "/paie/cloture":
            return self.send("CLOTURE ANNUELLE", f"""<form method="post" action="/paie/cloture">{self.token()}
<table class="scr"><tr><td class="lbl">ANNEE (AAAA)</td><td><input name="ANNEE" maxlength="4"></td></tr></table>
<input type="submit" value="ENTREE"></form>""")
        if u.path == "/mbr/cloture":
            if self.busy():
                return
            no = q.get("MBRNO", "").upper()
            if not db().execute("SELECT 1 FROM mbr WHERE no=?", (no,)).fetchone():
                return self.send("GAINS DEFINITIFS", '<p class="err">ERR 004 PARTICIPANT INEXISTANT</p>')
            rows = db().execute("SELECT annee, base, prime, dpaie FROM cloture WHERE no=? ORDER BY annee", (no,)).fetchall()
            body = ('<table class="scr" id="cloture"><tr><td class="lbl">ANNEE</td><td class="lbl">SALAIRE DE BASE '
                    'VERSE ($)</td><td class="lbl">PRIME HORS SALAIRE DE BASE ($)</td><td class="lbl">DERNIERE PAIE '
                    '(JJMMAAAA)</td><td class="lbl">STATUT</td></tr>')
            body += "".join(f"<tr><td>{r['annee']}</td><td>{money(r['base'])}</td><td>{money(r['prime'])}</td>"
                            f"<td>{r['dpaie'] or '-'}</td><td>DEFINITIF</td></tr>" for r in rows) + "</table>"
            return self.send("GAINS DEFINITIFS", body, keys="F3=MENU &nbsp; F7=RETOUR")
        if u.path == "/mbr" and "MBRNO" not in q:
            return self.send("CONSULTATION PARTICIPANT", """<form method="get" action="/mbr"><table class="scr">
<tr><td class="lbl">NO PARTICIPANT</td><td><input name="MBRNO" maxlength="8"></td></tr></table>
<input type="submit" value="ENTREE"></form>""")
        if u.path == "/mbr":
            if self.busy():
                return
            r = db().execute("SELECT * FROM mbr WHERE no=?", (q["MBRNO"].upper(),)).fetchone()
            if not r:
                return self.send("CONSULTATION PARTICIPANT", '<p class="err">ERR 004 PARTICIPANT INEXISTANT</p>')
            rows = [("NO PARTICIPANT", r["no"]), ("NOM", r["nom"]), ("PRENOM", r["prenom"]), ("SEXE", r["sexe"]),
                    ("DATE NAISS (JJMMAAAA)", r["dnais"]), ("DATE ADHESION (JJMMAAAA)", r["dadh"]),
                    ("LANGUE", r["langue"]), ("ADRESSE", r["adresse"]), ("COURRIEL", r["courriel"]),
                    ("CONJOINT", r["conj_nom"] or "*AUCUN*"), ("DATE NAISS CONJ", r["conj_dnais"] or "")]
            body = '<table class="scr" id="mbr">' + "".join(
                f'<tr><td class="lbl">{html.escape(k)}</td><td>{html.escape(v)}</td></tr>' for k, v in rows)
            body += (f'</table><p><a href="/mbr/gains?MBRNO={r["no"]}">F8=GAINS ADMISSIBLES</a> &nbsp; '
                     f'<a href="/mbr/emploi?MBRNO={r["no"]}">F9=EMPLOI</a> &nbsp; '
                     f'<a href="/mbr/cloture?MBRNO={r["no"]}">F10=GAINS DEFINITIFS</a> &nbsp; '
                     f'<a href="/mbr/inscr?MBRNO={r["no"]}">F11=INSCRIPTIONS</a></p>')
            return self.send("CONSULTATION PARTICIPANT", body,
                             keys="F3=MENU &nbsp; F8=GAINS &nbsp; F9=EMPLOI &nbsp; F10=DEFINITIFS &nbsp; F11=INSCRIPTIONS")
        if u.path == "/mbr/inscr":
            # F11: the register of benefit records (r. 6 s. 58(5)(b), (g)), every entry then a total line. An empty
            # register shows the total 0 and AUCUNE INSCRIPTION; a register never loaded shows ERR 060 and no total.
            if self.busy():
                return
            no = q.get("MBRNO", "").upper()
            con = db()
            if not con.execute("SELECT 1 FROM mbr WHERE no=?", (no,)).fetchone():
                return self.send("INSCRIPTIONS", '<p class="err">ERR 004 PARTICIPANT INEXISTANT</p>')
            if not con.execute("SELECT 1 FROM registre_charge").fetchone():
                return self.send("INSCRIPTIONS", '<p class="err">ERR 060 REGISTRE DES INSCRIPTIONS NON CHARGE</p>')
            rows = con.execute("SELECT code, dinscr, montant FROM inscription WHERE no=? ORDER BY seq", (no,)).fetchall()
            body = (f'<p id="inscrmbr">NO PARTICIPANT {html.escape(no)}</p>'
                    '<table class="scr" id="inscr"><tr><td class="lbl">CODE</td><td class="lbl">LIBELLE</td>'
                    '<td class="lbl">DATE (JJMMAAAA)</td><td class="lbl">MONTANT ($)</td></tr>')
            body += "".join(f"<tr><td>{r['code']}</td><td>{INSCRIPTIONS.get(r['code'], '?')}</td><td>{r['dinscr']}</td>"
                            f"<td>{money(r['montant'])}</td></tr>" for r in rows)
            body += f'<tr><td>TOTAL</td><td>{len(rows)}</td><td></td><td></td></tr></table>'
            if not rows:
                body += "<p>AUCUNE INSCRIPTION</p>"
            return self.send("INSCRIPTIONS", body, keys="F3=MENU &nbsp; F7=RETOUR")
        if u.path == "/mbr/emploi":
            if self.busy():
                return
            no = q.get("MBRNO", "").upper()
            if not db().execute("SELECT 1 FROM mbr WHERE no=?", (no,)).fetchone():
                return self.send("EMPLOI", '<p class="err">ERR 004 PARTICIPANT INEXISTANT</p>')
            e = db().execute("SELECT dfin FROM emploi WHERE no=?", (no,)).fetchone()
            rows = [("NO PARTICIPANT", no), ("STATUT", "TERMINE" if e else "ACTIF"),
                    ("DERNIER JOUR EMPLOI (JJMMAAAA)", e["dfin"] if e else "")]
            body = '<table class="scr" id="emploi">' + "".join(
                f'<tr><td class="lbl">{html.escape(k)}</td><td>{html.escape(v)}</td></tr>' for k, v in rows) + "</table>"
            return self.send("EMPLOI", body, keys="F3=MENU &nbsp; F7=RETOUR")
        if u.path == "/mbr/gains":
            if self.busy():
                return
            rows = db().execute("SELECT annee, montant FROM gains WHERE no=? ORDER BY annee",
                                (q.get("MBRNO", "").upper(),)).fetchall()
            body = '<table class="scr" id="gains"><tr><td class="lbl">ANNEE</td><td class="lbl">GAINS ($)</td></tr>'
            body += "".join(f"<tr><td>{a}</td><td>{money(m)}</td></tr>" for a, m in rows) + "</table>"
            return self.send("GAINS ADMISSIBLES", body, keys="F3=MENU &nbsp; F7=RETOUR")
        if u.path == "/dos/new":
            return self.send("SAISIE DOSSIER", f"""<form method="post" action="/dos/new">{self.token()}
<table class="scr">
<tr><td class="lbl">F01 NO PARTICIPANT</td><td><input name="F01" maxlength="8"></td></tr>
<tr><td class="lbl">F02 TYPE (R=RETRAITE T=CESSATION X=TRANSFERT D=DIFFEREE B=REMBOURSEMENT M=RENTE REVISEE)</td><td><input name="F02" maxlength="1"></td></tr>
<tr><td class="lbl">F03 DATE RETRAITE (JJMMAAAA)</td><td><input name="F03" maxlength="8"></td></tr>
<tr><td class="lbl">F04 FORME (JS60 / G060)</td><td><input name="F04" maxlength="4"></td></tr>
<tr><td class="lbl">F05 RENTE MENSUELLE</td><td><input name="F05" maxlength="12"></td></tr>
<tr><td class="lbl">F06 REF EXTERNE</td><td><input name="F06" maxlength="40"></td></tr></table>
<input type="submit" value="ENTREE"></form>""")
        if u.path == "/dos/find":
            if "REF" not in q:
                return self.send("RECHERCHE DOSSIER", """<form method="get" action="/dos/find"><table class="scr">
<tr><td class="lbl">REF EXTERNE</td><td><input name="REF" maxlength="40"></td></tr></table>
<input type="submit" value="ENTREE"></form>""")
            r = db().execute("SELECT * FROM dossier WHERE refext=?", (q["REF"],)).fetchone()
            if not r:
                return self.send("RECHERCHE DOSSIER", '<p id="result">AUCUN DOSSIER</p>')
            return self.send("RECHERCHE DOSSIER",
                             f'<p id="result">DOSSIER <span id="dosno">{r["type"]}-{r["id"]:06d}</span> '
                             f'PARTICIPANT {r["no"]} DATE {r["dretr"]} RENTE {money(r["rente"])}</p>')
        return self.send("ERREUR", '<p class="err">ERR 404 ECRAN INCONNU</p>', status=404)

    def do_POST(self):
        u = urlparse(self.path)
        f = self.form()
        if u.path == "/login":
            if USERS.get(f.get("USERID", "").upper()) == f.get("PASSWD"):
                sid = secrets.token_hex(16)
                SESSIONS[sid] = (f["USERID"].upper(), time.time() + SESSION_SECONDS)
                return self.redirect("/menu", headers=[("Set-Cookie", f"ENCLUMESID={sid}; HttpOnly; Path=/")])
            return self.send("CONNEXION", '<p class="err">ERR 001 USAGER OU MOT DE PASSE INVALIDE</p>'
                             '<p><a href="/login">RETOUR</a></p>')
        if not self.user():
            return self.redirect("/login")
        if f.get("TKN") not in TOKENS:
            return self.send("ERREUR", '<p class="err">ERR 090 JETON EXPIRE - RECOMMENCER LA SAISIE</p>')
        TOKENS.discard(f["TKN"])
        if u.path in ("/paie/cloture", "/paie/confirm"):
            return self.close_year(u.path, f)
        if u.path == "/dos/new":
            errs = []
            con = db()
            if not con.execute("SELECT 1 FROM mbr WHERE no=?", (f.get("F01", "").upper(),)).fetchone():
                errs.append("ERR 004 PARTICIPANT INEXISTANT")
            if f.get("F02") not in ("R", "T", "X", "D", "B", "M"):     # X, D, B: the member's election; M: revised
                errs.append("ERR 011 TYPE INVALIDE")
            if not valid_ddmmyyyy(f.get("F03", "")):
                errs.append("ERR 017 DATE INVALIDE")
            if f.get("F04") not in ("JS60", "G060"):
                errs.append("ERR 021 FORME INVALIDE")
            try:
                parse_money(f.get("F05", ""))
            except ValueError:
                errs.append("ERR 030 MONTANT INVALIDE")
            if not f.get("F06"):
                errs.append("ERR 040 REF EXTERNE OBLIGATOIRE")
            elif con.execute("SELECT 1 FROM dossier WHERE refext=?", (f["F06"],)).fetchone():
                errs.append("ERR 041 REF EXTERNE DEJA UTILISEE")
            if errs:
                return self.send("SAISIE DOSSIER", "".join(f'<p class="err">{e}</p>' for e in errs) +
                                 '<p><a href="/dos/new">RECOMMENCER</a></p>')
            hidden = "".join(f'<input type="hidden" name="{k}" value="{html.escape(v)}">'
                             for k, v in f.items() if k.startswith("F"))
            return self.send("CONFIRMATION", f"""<form method="post" action="/dos/confirm">{self.token()}{hidden}
<pre>CONFIRMER LA CREATION DU DOSSIER ?
 PARTICIPANT {html.escape(f['F01'])}  TYPE {f['F02']}  DATE {f['F03']}  FORME {f['F04']}  RENTE {html.escape(f['F05'])}
</pre><table class="scr"><tr><td class="lbl">CONFIRMER (O/N)</td><td><input name="CONF" maxlength="1"></td></tr></table>
<input type="submit" value="ENTREE"></form>""")
        if u.path == "/dos/confirm":
            if f.get("CONF", "").upper() != "O":
                return self.send("CONFIRMATION", "<p>SAISIE ANNULEE</p>")
            if self.busy():
                return
            con = db()
            try:
                cur = con.execute("INSERT INTO dossier (no,type,dretr,forme,rente,refext,cree) VALUES (?,?,?,?,?,?,?)",
                                  (f["F01"].upper(), f["F02"], f["F03"], f["F04"], parse_money(f["F05"]), f["F06"],
                                   time.strftime("%d%m%Y")))
                con.commit()
            except sqlite3.IntegrityError:
                return self.send("CONFIRMATION", '<p class="err">ERR 041 REF EXTERNE DEJA UTILISEE</p>')
            return self.send("CONFIRMATION",
                             f'<p id="result">DOSSIER <span id="dosno">{f["F02"]}-{cur.lastrowid:06d}</span> CREE</p>')
        return self.send("ERREUR", '<p class="err">ERR 404 ECRAN INCONNU</p>', status=404)

    def close_year(self, path, f):
        """Screen 04: the payroll's year-end file is posted for a whole year at once. Each member's earnings for the
        year (F8) become the base salary paid, and the year shows as final on F10 with the last pay's date and any
        bonus (paid outside base salary, so not in F8: plan 2.3). A year is closed once."""
        y = f.get("ANNEE", "")
        con = db()
        n = con.execute("SELECT COUNT(*) FROM paie_fichier WHERE annee=?", (int(y) if y.isdigit() else -1,)).fetchone()[0]
        err = ("ERR 050 ANNEE INVALIDE" if not (y.isdigit() and len(y) == 4) else
               "ERR 051 AUCUN FICHIER DE PAIE POUR CETTE ANNEE" if not n else
               "ERR 052 ANNEE DEJA CLOTUREE" if con.execute("SELECT 1 FROM annee_close WHERE annee=?", (int(y),)).fetchone()
               else None)
        if err:
            return self.send("CLOTURE ANNUELLE", f'<p class="err">{err}</p><p><a href="/paie/cloture">RECOMMENCER</a></p>')
        if path == "/paie/cloture":
            return self.send("CONFIRMATION", f"""<form method="post" action="/paie/confirm">{self.token()}
<input type="hidden" name="ANNEE" value="{y}"><pre>CONFIRMER LA CLOTURE DES GAINS {y} ?  {n} PARTICIPANTS AU FICHIER DE PAIE
</pre><table class="scr"><tr><td class="lbl">CONFIRMER (O/N)</td><td><input name="CONF" maxlength="1"></td></tr></table>
<input type="submit" value="ENTREE"></form>""")
        if f.get("CONF", "").upper() != "O":
            return self.send("CONFIRMATION", "<p>CLOTURE ANNULEE</p>")
        today = time.strftime("%d%m%Y")
        with con:                                 # one transaction: the whole year, or nothing
            for r in con.execute("SELECT * FROM paie_fichier WHERE annee=?", (int(y),)).fetchall():
                if con.execute("UPDATE gains SET montant=? WHERE no=? AND annee=?", (r["base"], r["no"], r["annee"])).rowcount == 0:
                    con.execute("INSERT INTO gains VALUES (?,?,?)", (r["no"], r["annee"], r["base"]))
                con.execute("INSERT INTO cloture VALUES (?,?,?,?,?,?)", (r["no"], r["annee"], r["base"], r["prime"],
                                                                         r["dpaie"], today))
            con.execute("INSERT INTO annee_close VALUES (?,?,?)", (int(y), today, n))
        return self.send("CONFIRMATION", f'<p id="result">GAINS {y} CLOTURES : <span id="n">{n}</span> PARTICIPANTS</p>')


if __name__ == "__main__":
    init()
    ThreadingHTTPServer(("0.0.0.0", int(os.environ.get("PORT", "8080"))), H).serve_forever()
