"""The member's election (docs/termination.md section 12, chosen by the author from the project's proposals on 2026-12-01): the hard stops, the
checks every path shares, the windows against the separate calculator, the local clock, the reference, and what is
mailed.

Every member and figure here is FICTIONAL. The termination figures below are synthetic (shaped like the desk's
output), not checked amounts: these tests check what the election does with them."""
import copy
import importlib.util
import io
import json
import os
import random
import subprocess
import sys
import tempfile
import unittest
from datetime import date, datetime, timedelta, timezone

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
os.environ.setdefault("FIGURES", os.path.join(ROOT, "rules", "figures.json"))
os.environ.setdefault("RULES", os.path.join(ROOT, "rules"))
os.environ.setdefault("PLAN_DATA", os.path.join(ROOT, "plan", "plan-data.json"))
sys.path.insert(0, os.path.join(ROOT, "services", "desk"))
import calc  # noqa: E402
import election  # noqa: E402
import readings  # noqa: E402
import termination  # noqa: E402
import termination_statement  # noqa: E402

_spec = importlib.util.spec_from_file_location("verify_election", os.path.join(ROOT, "verify", "election.py"))
V = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(V)

D = date.fromisoformat
REF = "ST-24F4692B05507FE1"
MEMBER = {"member_no": "VB100368", "given": "Luc", "surname": "Pelletier", "sex": "M", "dob": "1974-03-20",
          "joined": "2001-05-01", "lang": "en", "email": "luc.pelletier.368@members.example.test", "spouse": None,
          "earnings": {}, "employment_last_day": "2026-11-05",
          "records": []}      # the register (F11) read in full by the robot: no record (R90)
OTHER = dict(MEMBER, member_no="VB100374", given="Chantal", surname="Gauthier", dob="1975-05-26",
             email="chantal.gauthier.374@members.example.test")
K = {"kind": "termination", "termination_date": "2026-11-05", "valuation_date": "2026-11-05", "received": "2026-11-10",
     "normal_retirement_date": "2039-04-01", "transfer_cutoff": "2029-04-01", "transfer_right": True,
     "low": 430026.05, "high": 552449.08, "first_payment": [404224.49, 519302.14], "balance": [25801.56, 33146.94],
     "degree_of_solvency": 0.94, "degree_as_at": "2025-12-31", "limit_8517": 442524.02,
     "cash_above_limit": [0.0, 109925.06], "refund": "no", "refund_threshold": 14920.0, "deferred_annual": 30215.4,
     "deferred_monthly": 2517.95, "earliest_start": "2029-04-01", "unreduced_offered": "2036-04-01", "form": "G060",
     "service_months": 306, "service_years": 25.5, "fae": 98000.0, "fae_years": [2023, 2024, 2025],
     "rates_month": "2026-10", "ends": [{"rate_10y": 0.045, "rate_after": 0.051}, {"rate_10y": 0.06, "rate_after": 0.066}],
     "age_8517": 52.63, "factor_8517": 14.6455, "annuity_purchasing_policy": False}
TERM = {"id": 1, "ref": REF, "state": "sent", "member": MEMBER, "calc": K, "legacy_no": "T-000001"}
MAILED = D("2026-12-01")


def answer(**over):
    x = {"request_type": "election", "case_ref": REF, "member_no": "VB100368", "given_name": "Luc",
         "surname": "Pelletier", "date_of_birth": "1974-03-20", "choice": "transfer", "destination_type": "lira",
         "institution": "Caisse Brume-Nord (FICTIONAL)", "account_no": "CRI-4471-0368", "acceptance": "attached",
         "member_questions": None, "language": "en"}
    x.update(over)
    return x


def run(x=None, received=MAILED, linked=TERM, mailed=MAILED, elections=(), member=MEMBER, source="form",
        sender=None, text=None, free_text=""):
    return calc.assess(x or answer(), member, received, source, sender or member["email"], text, [], free_text,
                       {"linked": linked, "mailed": mailed, "elections": list(elections)})


def stopped(test, result, words):
    route, reasons, k = result
    test.assertEqual(route, "review")
    test.assertTrue(k["stops"], reasons)
    test.assertTrue(any(words in s for s in k["stops"]), k["stops"])
    test.assertFalse(election.drafted(k))
    for key in ("low", "high", "first_payment", "deferred_monthly", "linked_case"):      # no figure is copied
        test.assertNotIn(key, k)


class Stops(unittest.TestCase):
    """docs/termination.md 12.4: approval impossible, not just flagged."""

    def test_a_clean_transfer_is_drafted(self):
        route, reasons, k = run()
        self.assertEqual((route, k["stops"], k["basis"], k["transfer_due"]), ("review", [], "a", "2027-01-30"))
        self.assertTrue(election.drafted(k))
        self.assertEqual((k["entry_type"], k["entry_date"], k["monthly"]), ("X", "2026-12-01", 2517.95))
        self.assertIn("every election goes to the reviewer", reasons[0])

    def test_wrong_member(self):
        stopped(self, run(linked=dict(TERM, member=OTHER)), "belongs to member VB100374, not VB100368")

    def test_statement_not_sent(self):
        stopped(self, run(linked=dict(TERM, state="in_review"), mailed=None), "has not been sent")

    def test_no_case_with_that_reference(self):
        stopped(self, run(linked=None, mailed=None), "no case on the desk carries")

    def test_not_a_termination_case(self):
        stopped(self, run(linked=dict(TERM, calc={"kind": "election"})), "is not a termination case")

    def test_no_reference(self):
        stopped(self, run(answer(case_ref=None)), "no statement reference")
        stopped(self, run(answer(case_ref="Request #1")), "no statement reference")

    def test_no_choice(self):
        stopped(self, run(answer(choice=None)), "no choice read")

    def test_transfer_not_offered(self):
        past = dict(K, transfer_right=False, transfer_cutoff="2021-06-01", low=None, high=None, immediate=True)
        stopped(self, run(linked=dict(TERM, calc=past)), "offered no transfer")

    def test_refund_not_offered(self):
        stopped(self, run(answer(choice="refund")), "did not say the member is entitled to a refund (it said 'no'")
        tbd = dict(K, refund="to be determined")
        stopped(self, run(answer(choice="refund"), linked=dict(TERM, calc=tbd)), "'to be determined'")

    def test_window_closed(self):
        stopped(self, run(received=D("2027-03-02")), "outside every window (Act s. 99); next window: 2029-04-01 to "
                                                       "2029-06-30")

    def test_day_90_is_open(self):
        self.assertEqual(run(received=D("2027-03-01"))[2]["stops"], [])

    def test_no_destination(self):
        stopped(self, run(answer(destination_type=None)), "no destination of r. 6 s. 28")
        stopped(self, run(answer(institution="")), "not fully named")
        stopped(self, run(answer(account_no=None)), "not fully named")

    def test_acceptance_missing(self):
        stopped(self, run(answer(acceptance="to follow")), "acceptance is not attached")

    def test_already_approved_on_the_statement(self):
        """Every state after approval, not only 'sent' (n8n may still be entering or mailing it)."""
        for state in ("approved", "entered", "mailing", "sent"):
            for choice in ("transfer", "refund"):
                with self.subTest(state=state, choice=choice):
                    stopped(self, run(elections=[{"id": 9, "state": state, "choice": choice}]), "already approved")
        for state in ("in_review", "closed"):                        # not yet approved, or rejected: no stop
            self.assertEqual(run(elections=[{"id": 9, "state": state, "choice": "transfer"}])[2]["stops"], [])

    def test_refund_window_closed(self):
        """Hard stop 6 for a refund. Refund windows of this member: 2026-12-01 to 2027-03-01, then the
        fifth anniversaries 2031-11-05 to 2032-02-03 and 2036-11-05 to 2037-02-03 (before NRD 2039-04-01)."""
        linked = dict(TERM, calc=dict(K, refund="yes"))
        refund = answer(choice="refund")
        stopped(self, run(refund, received=D("2027-03-02"), linked=linked),
                "outside every window (Act s. 66); next window: 2031-11-05 to 2032-02-03")
        stopped(self, run(refund, received=D("2032-02-04"), linked=linked), "next window: 2036-11-05 to 2037-02-03")
        stopped(self, run(refund, received=D("2037-02-04"), linked=linked), "next window: none")

    def test_refund_day_90_and_a_fifth_anniversary_are_open(self):
        linked = dict(TERM, calc=dict(K, refund="yes"))
        refund = answer(choice="refund")
        k = run(refund, received=D("2027-03-01"), linked=linked)[2]
        self.assertEqual((k["stops"], k["window"]["kind"], k["basis"]), ([], "first", "a"))
        route, reasons, k = run(refund, received=D("2032-02-03"), linked=linked)
        self.assertEqual((k["stops"], k["window"]["kind"], k["basis"]), ([], "fifth-1", "b"))
        self.assertTrue(any("r. 6 s. 67.5" in r for r in reasons))

    def test_reference_not_written_in_the_email(self):
        text = "Subject: my choice\n\nI transfer to my LIRA. Luc Pelletier, VB100368, born 1974-03-20."
        stopped(self, run(source="email", text=text, free_text=text), "is not written in the message")


class Flags(unittest.TestCase):
    """docs/termination.md 12.5: the reviewer sees them, and may still approve."""

    def test_another_open_election_is_a_flag(self):
        route, reasons, k = run(elections=[{"id": 9, "state": "in_review", "choice": "deferred"}])
        self.assertTrue(election.drafted(k))
        self.assertTrue(any("another election" in r for r in reasons))

    def test_plan_83_is_a_flag(self):
        route, reasons, k = run(answer(surname="Peltier"))
        self.assertTrue(election.drafted(k))
        self.assertTrue(any("surname 'Peltier' does not match" in r for r in reasons))

    def test_cash_part_and_attachment(self):
        reasons = run()[1]
        self.assertTrue(any("s. 8517" in r for r in reasons))
        self.assertTrue(any("holds no attachment" in r for r in reasons))

    def test_spouse_note(self):
        sp = dict(MEMBER, spouse={"name": "Linda Fortin", "dob": "1970-01-06"})
        reasons = run(member=sp, linked=dict(TERM, member=sp))[1]
        self.assertTrue(any("r. 6 s. 29(3), (5)" in r for r in reasons))

    def test_a_later_window(self):
        far = dict(MEMBER, dob="1985-06-10")
        k2 = dict(K, normal_retirement_date="2050-07-01", transfer_cutoff="2040-07-01", termination_date="2026-07-17")
        route, reasons, k = run(member=far, linked=dict(TERM, member=far, calc=k2), received=D("2031-08-01"))
        self.assertEqual((k["stops"], k["basis"], k["window"]["kind"]), ([], "b", "fifth-1"))
        self.assertTrue(any("later window" in r for r in reasons))


class SharedGuards(unittest.TestCase):
    """docs/problem.md, election item 8: every path runs the reading checks of calc.assess."""

    def test_a_question_mark_goes_to_a_person(self):
        reasons = run(free_text="Can I change my mind later?")[1]
        self.assertTrue(any("question mark" in r for r in reasons))

    def test_a_date_not_written_in_the_email(self):
        text = f"Subject: my choice\n\nReference {REF}. I keep my deferred pension. Luc Pelletier, VB100368."
        reasons = run(answer(choice="deferred"), source="email", text=text, free_text=text)[1]
        self.assertTrue(any("date of birth read (1974-03-20) is not written" in r for r in reasons))

    def test_reference_written_in_the_email(self):
        text = (f"Subject: re st-24f4692b05507fe1\n\nI keep my deferred pension. Luc Pelletier, VB100368, born "
                "20 March 1974.")
        route, reasons, k = run(answer(choice="deferred"), source="email", text=text, free_text=text)
        self.assertEqual(k["stops"], [])

    def test_the_branch_is_inside_calc_assess(self):
        """No member number: calc.assess stops before the election path, which therefore cannot skip it."""
        route, reasons, k = run(answer(member_no=None))
        self.assertIsNone(k)
        self.assertIn("no member number stated (plan 8.3)", reasons)


class Grounding(unittest.TestCase):
    """docs/termination.md 12.4 stop 7 and 8: a transfer's vehicle and its acceptance, as the model read them, must be
    supported by the member's own words, as a date the model read must be written in the message. Otherwise the field
    counts as not stated: a stop names it and asks the member to state it, and there is no approve control. The
    wordings below are written here, apart from the desk's word lists and from the generator's."""

    def read(self, text, **over):
        """The grounding stops; and every grounding remark in the reasons, which must be empty when none is due."""
        x = answer(**over)
        route, reasons, k = run(x, source="email", text=f"Subject: Ma réponse {REF}\n\n{text}", free_text=text)
        stops = [s for s in k["stops"] if "not supported by the member's own words" in s]
        if stops:
            self.assertFalse(election.drafted(k))
            self.assertTrue(all("ask the member to state it" in s for s in stops), stops)
        self.remarks = [r for r in reasons if "not supported by the member's own words" in r]
        return stops

    def clean(self, text, **over):
        self.read(text, **over)
        return self.remarks

    def test_the_held_out_vrsp_read_as_a_lira(self):
        """eval-elect_heldout-20261201T202604Z, answer 0021 (its member's number and birth date left out)."""
        text = ("Bonjour,\n\nVoici ma réponse à mon relevé. Je choisis de transférer la valeur de ma rente dans le compte "
                "immobilisé de mon RVER chez Banque du Haut-Saint-Ours, compte no RVER-7175-585. Vous trouverez ci-joint "
                "la lettre d'acceptation de l'institution.\n\nCordialement,\nLuc Pelletier")
        got = self.read(text, destination_type="lira")
        self.assertTrue(any("destination read (lira)" in r for r in got), got)
        self.assertEqual(self.clean(text, destination_type="vrsp"), [])

    def test_an_english_vrsp_read_as_a_lira(self):
        text = ("Please move my transfer value into the locked-in account of my VRSP with Banque du Haut-Saint-Ours, "
                "account RV-0042. The acceptance letter is enclosed.")
        self.assertTrue(any("destination read (lira)" in r for r in self.read(text, destination_type="lira")))
        self.assertEqual(self.clean(text, destination_type="vrsp"), [])

    def test_an_acceptance_that_will_follow_read_as_attached(self):
        for text in ("I want my value transferred to a LIRA at Fiducie Pointe-Grise, account 88-1. The institution "
                     "will send its acceptance later.",
                     "Je transfère ma valeur dans un CRI chez Fiducie Pointe-Grise, compte 88-1. La lettre "
                     "d'acceptation suivra."):
            with self.subTest(text=text[:30]):
                got = self.read(text, acceptance="attached")
                self.assertTrue(any("acceptance read (attached)" in r for r in got), got)
                self.assertEqual(self.clean(text, acceptance="to follow"), [])

    def test_an_acceptance_attached_read_as_to_follow(self):
        for text in ("Transfer to my LIRA at Fiducie Pointe-Grise, account 88-1; their acceptance is attached.",
                     "Transfert dans mon CRI chez Fiducie Pointe-Grise, compte 88-1 : l'acceptation est jointe."):
            with self.subTest(text=text[:30]):
                self.assertEqual(self.clean(text, acceptance="attached"), [])
                got = self.read(text, acceptance="to follow")
                self.assertTrue(any("acceptance read (to follow)" in r for r in got), got)

    def test_every_vehicle_in_both_languages(self):
        said = {"lira": ["a LIRA", "a locked-in retirement account", "un CRI", "un compte de retraite immobilisé"],
                "lif": ["a LIF", "a life income fund", "un FRV", "un fonds de revenu viager"],
                "annuity": ["an annuity contract with an insurer", "une rente achetée auprès d'un assureur (contrat de rente)"],
                "plan": ["the pension plan of my new employer", "le régime de retraite de mon nouvel employeur"],
                "vrsp": ["my VRSP's locked-in account", "le compte immobilisé de mon RVER"]}
        order = list(said)
        for vehicle, phrases in said.items():
            other = order[(order.index(vehicle) + 1) % len(order)]
            for p in phrases:
                text = f"Transfer my value to {p} at Fiducie Pointe-Grise, account 88-1. Acceptance attached."
                with self.subTest(phrase=p):
                    self.assertEqual(self.clean(text, destination_type=vehicle), [])
                    self.assertTrue(any(f"destination read ({other})" in r
                                        for r in self.read(text, destination_type=other)), (p, other))

    def test_a_purchased_life_annuity_in_french(self):
        """eval-elect_transfer-20261201T205403Z, answer 0048: "une rente viagère achetée", read right as an annuity,
        was flagged; its plural and close forms are annuity wording too."""
        for p in ("une rente viagère achetée", "des rentes viagères achetées", "l'achat d'une rente viagère",
                  "acheter une rente viagère", "une rente viagère que j'achète"):
            text = f"Je transfère ma valeur pour {p} chez Assurances Héron-Bleu, compte 51-2. Acceptation ci-jointe."
            with self.subTest(phrase=p):
                self.assertEqual(self.clean(text, destination_type="annuity"), [])
                self.assertTrue(any("destination read (lif)" in s for s in self.read(text, destination_type="lif")))

    # A reply quoting the statement mail as mail clients do: the desk's own words say "is attached" / "ci-joint".
    QUOTES = {
        "gmail en": "On Tue, Dec 1, 2026 at 1:05 PM Plan administration <plan@desk.example.test> wrote:\n> Hello,\n>\n"
                    "> Your statement on the end of active membership is attached.\n>\n> FICTIONAL plan, software demonstration.",
        "gmail en, wrapped": "On Tue, Dec 1, 2026 at 1:05 PM Plan administration\n<plan@desk.example.test> wrote:\n\n"
                             "> Your statement on the end of active membership is attached.",
        "outlook en": "-----Original Message-----\nFrom: Plan administration <plan@desk.example.test>\nSent: Tuesday, "
                      "December 1, 2026 1:05 PM\nSubject: Statement on the end of active membership\n\nHello,\n\nYour "
                      "statement on the end of active membership is attached.",
        "outlook header en": "From: Plan administration <plan@desk.example.test>\nSent: December 1, 2026\nTo: Luc\n"
                             "Subject: Statement on the end of active membership\n\nYour statement is attached.",
        "gmail fr": "Le mar. 1 déc. 2026, à 13 h 05, Administration du régime <plan@desk.example.test> a écrit :\n"
                    "> Bonjour,\n>\n> Vous trouverez ci-joint votre relevé de fin de participation active.",
        "outlook fr": "-----Message d'origine-----\nDe : Administration du régime <plan@desk.example.test>\nEnvoyé : 1er "
                      "décembre 2026 13:05\nObjet : Relevé de fin de participation active\n\nBonjour,\n\nVous trouverez "
                      "ci-joint votre relevé de fin de participation active.",
        "bare quote": "> Your statement on the end of active membership is attached.",
    }

    def test_a_reply_quoting_the_statement_mail(self):
        """An agent review of 3af6625: the quoted "is attached" grounded an acceptance the member never stated. Quoted
        text is not the member's own words; the member's words above or below the quote still count."""
        own = "Please transfer my value to my LIRA at Fiducie Pointe-Grise, account 88-1."
        for name, quote in self.QUOTES.items():
            with self.subTest(quote=name):
                text = f"{own}\n\nThanks,\nLuc\n\n{quote}"
                got = self.read(text, acceptance="attached")
                self.assertTrue(any("acceptance read (attached)" in s for s in got), got)
                self.assertEqual(self.clean(f"{own} The acceptance letter is attached.\n\n{quote}",
                                            acceptance="attached"), [])
        below = f"{self.QUOTES['gmail en']}\n\n{own}"                         # written under the quote
        self.assertTrue(any("acceptance read (attached)" in s for s in self.read(below, acceptance="attached")))
        self.assertEqual(self.clean(below + " The acceptance letter is attached.", acceptance="attached"), [])
        quoted_vehicle = "> Would a LIRA suit me?\n\nTransfer my value to a life income fund, account 88-1. Acceptance attached."
        self.assertTrue(any("destination read (lira)" in s for s in self.read(quoted_vehicle, destination_type="lira")))
        self.assertEqual(self.clean(quoted_vehicle, destination_type="lif"), [])

    def test_outlook_headers_with_french_spaces(self):
        """French mail puts a no-break space (U+00A0) or a narrow no-break space (U+202F) before a colon: an Outlook
        header "De : ... Envoyé : ... Objet :" written so is still a quote; so is an English header whose second
        line is "To:" or "Subject:" rather than "Sent:". Found after eval-elect_ground-20261201T214438Z."""
        body = "\n\nBonjour,\n\nVous trouverez ci-joint votre relevé de fin de participation active."
        quotes = {f"fr {name}": (f"De{sp}: Administration du régime <plan@desk.example.test>\nEnvoyé{sp}: 1er décembre "
                                 f"2026 13:05\nÀ{sp}: vous\nObjet{sp}: Relevé de fin de participation active" + body)
                  for name, sp in (("no-break space", " "), ("narrow no-break space", " "))}
        quotes["fr no-break space, Objet second"] = ("De : Administration du régime <plan@desk.example.test>\n"
                                                    "Objet : Relevé" + body)
        quotes["en From/To/Subject"] = ("From: Plan administration <plan@desk.example.test>\nTo: Luc\nSubject: "
                                        "Statement\n\nHello,\n\nYour statement on the end of active membership is "
                                        "attached.")
        quotes["en From/Sent/Subject"] = ("From: Plan administration <plan@desk.example.test>\nSent: Tuesday\n"
                                          "Subject: Statement\n\nYour statement is attached.")
        own = "Transférez ma valeur dans mon CRI chez Fiducie Pointe-Grise, compte 88-1."
        for name, quote in quotes.items():
            with self.subTest(quote=name):
                got = self.read(f"{own}\n\nMerci,\nLuc\n\n{quote}", acceptance="attached")
                self.assertTrue(any("acceptance read (attached)" in s for s in got), got)
                self.assertEqual(self.clean(f"{own} L'acceptation est jointe.\n\n{quote}", acceptance="attached"), [])

    def test_a_negated_acceptance(self):
        for text in ("Transfer to my LIRA, account 88-1. The acceptance letter is not attached; I do not have it yet.",
                     "Transfer to my LIRA, account 88-1. I haven't attached the institution's acceptance.",
                     "Transfert dans mon CRI, compte 88-1. La lettre d'acceptation n'est pas jointe.",
                     "Transfert dans mon CRI, compte 88-1. Je n'ai pas joint la lettre d'acceptation."):
            with self.subTest(text=text[30:]):
                got = self.read(text, acceptance="attached")
                self.assertTrue(any("acceptance read (attached)" in s for s in got), got)
        for text in ("I do not have the account number at hand, but the acceptance letter is attached. LIRA, account 88-1.",
                     "Je n'ai pas d'autre question. Transfert dans mon CRI, compte 88-1 : l'acceptation est ci-jointe."):
            with self.subTest(text=text[:30]):
                self.assertEqual(self.clean(text, acceptance="attached"), [])

    def test_a_negation_anywhere_before_in_its_clause(self):
        """An agent review of 4abb929 (L3): a negation further back than a few words, or a bare "no" before the noun,
        still negates; "will come" / "viendra" is a word for later."""
        own = "Transfer my value to my LIRA at Fiducie Pointe-Grise, account 88-1. "
        for text in ("There is no acceptance letter attached.",
                     "I do not have the institution's signed acceptance attached.",
                     "Aucune lettre d'acceptation jointe.",
                     "Je n'ai pas encore la lettre d'acceptation jointe.",
                     "Attached is my ID; the acceptance will come from the bank.",
                     "Ci-joint ma pièce d'identité ; l'acceptation viendra de la banque."):
            with self.subTest(text=text):
                got = self.read(own + text, acceptance="attached")
                self.assertTrue(any("acceptance read (attached)" in s for s in got), got)
        for text in ("I have no question; the acceptance letter is attached.",
                     "I do not have the account number at hand but the acceptance letter is attached.",
                     "Je n'ai pas d'autre question et la lettre d'acceptation est jointe.",
                     "No de participant : VB100368. Lettre d'acceptation ci-jointe.",
                     "Member no 368. The acceptance letter is attached."):
            with self.subTest(text=text):
                self.assertEqual(self.clean(own + text, acceptance="attached"), [])
        text = "I do not want to keep my pension and transfer it to a LIRA, account 88-1. Acceptance attached."
        self.assertEqual(self.clean(text, destination_type="lira"), [])

    def test_more_quote_styles(self):
        """An agent review of 4abb929: an attribution with an address and no "On", Gmail's bold "*From:*" header, and a
        rule line alone before the quote are quotes too."""
        body = "Hello,\n\nYour statement on the end of active membership is attached."
        quotes = {
            "name and address wrote": f"Pension desk <desk@valbrume.example.test> wrote:\n\n{body}",
            "address wrapped, wrote": f"Pension desk\n<desk@valbrume.example.test> wrote:\n\n{body}",
            "address, a écrit": ("Administration du régime <desk@valbrume.example.test> a écrit :\n\nBonjour,\n\nVous "
                                 "trouverez ci-joint votre relevé de fin de participation active."),
            "gmail bold header": f"*From:* Pension desk <desk@valbrume.example.test>\n*Sent:* Tuesday\n\n{body}",
            "underscore rule": f"________________________________\n{body}",
            "dash rule": f"--------------------------\n{body}",
        }
        own = "Please transfer my value to my LIRA at Fiducie Pointe-Grise, account 88-1."
        for name, quote in quotes.items():
            with self.subTest(quote=name):
                got = self.read(f"{own}\n\nThanks,\nLuc\n\n{quote}", acceptance="attached")
                self.assertTrue(any("acceptance read (attached)" in s for s in got), got)
                self.assertEqual(self.clean(f"{own} The acceptance letter is attached.\n\n{quote}",
                                            acceptance="attached"), [])

    def test_a_negated_vehicle(self):
        for text, said, denied in (
                ("Transfer my value to a life income fund (LIF), not a LIRA, account 88-1. Acceptance attached.", "lif", "lira"),
                ("Transfer my value to a LIF rather than a LIRA, account 88-1. Acceptance attached.", "lif", "lira"),
                ("Transférez ma valeur dans un FRV, pas dans un CRI, compte 88-1. Acceptation ci-jointe.", "lif", "lira"),
                ("Transférez ma valeur dans un CRI plutôt qu'un FRV, compte 88-1. Acceptation ci-jointe.", "lira", "lif")):
            with self.subTest(text=text[:50]):
                self.assertEqual(self.clean(text, destination_type=said), [])
                got = self.read(text, destination_type=denied)
                self.assertTrue(any(f"destination read ({denied})" in s for s in got), got)

    def test_the_plan_being_left_is_not_another_plan(self):
        """r. 6 s. 28(1): the value goes to ANOTHER pension plan; the plan the member leaves names no destination."""
        for text in ("Please transfer my value out of my employer's pension plan, account 88-1. Acceptance attached.",
                     "I want my value transferred out of the pension plan of my employer. Acceptance attached.",
                     "Je veux transférer ma valeur hors du régime de retraite de mon employeur. Acceptation ci-jointe.",
                     "Je veux transférer ma valeur hors du régime de retraite de la Ferronnerie. Acceptation ci-jointe.",
                     "Please transfer my value to my new employer, account 88-1. Acceptance attached."):
            with self.subTest(text=text[:60]):
                got = self.read(text, destination_type="plan")
                self.assertTrue(any("destination read (plan)" in s for s in got), got)
        for text in ("Please transfer my value out of my employer's pension plan into my new employer's pension plan, "
                     "account 88-1. Acceptance attached.",
                     "Transférez ma valeur du régime de mon ancien employeur au régime de retraite de mon nouvel "
                     "employeur, compte 88-1. Acceptation ci-jointe.",
                     "Transfer it to the receiving plan of my next job: another registered pension plan, account 88-1. "
                     "Acceptance attached."):
            with self.subTest(text=text[:60]):
                self.assertEqual(self.clean(text, destination_type="plan"), [])

    def test_the_rule_is_attributed_as_the_projects_reading(self):
        """The stop is the project's reading, shown to the author; the documentation says so in those words."""
        doc = open(os.path.join(ROOT, "docs", "termination.md"), encoding="utf-8").read()
        para = doc[doc.index("A transfer's vehicle and its acceptance, when the model read them"):doc.index("### 12.6")]
        self.assertIn("the project's reading of plan 9.13", " ".join(para.split()))
        self.assertIn("shown to the author", " ".join(para.split()))

    def test_a_form_is_not_grounded(self):
        """The form's dropdown is the member's own field: nothing the model read."""
        reasons = run(answer(destination_type="vrsp"))[1]
        self.assertFalse(any("own words" in r for r in reasons))


class Settings(unittest.TestCase):
    """Each reading is one setting in readings.py: a different reading is a one-line change."""

    def setUp(self):
        self.saved = {k: getattr(readings, k) for k in dir(readings) if k.isupper()}

    def tearDown(self):
        for k, v in self.saved.items():
            setattr(readings, k, v)

    def test_r21_acceptance(self):
        readings.ACCEPTANCE_REQUIRED = False
        self.assertEqual(run(answer(acceptance="to follow"))[2]["stops"], [])

    def test_question_4_keep_untouched(self):
        readings.EVERY_ELECTION_TO_REVIEW = False
        self.assertEqual(run(answer(choice="deferred"))[0], "clean")
        self.assertEqual(run()[0], "review")                     # a transfer still has its flags

    def test_r19_receipt_later(self):
        readings.STATEMENT_RECEIVED_DAYS_AFTER_MAILING = 5
        self.assertEqual(run(received=D("2027-03-06"))[2]["stops"], [])

    def test_r23_birthday_55(self):
        readings.CUTOFF_WINDOW_FROM = "birthday_55"
        k = run(answer(choice="deferred"))[2]
        self.assertEqual(k["windows"][-1]["start"], "2029-03-20")


class Windows(unittest.TestCase):
    def test_e1(self):
        ws = election.windows("transfer", D("2026-11-05"), MAILED, D("2029-04-01"), D("2039-04-01"))
        self.assertEqual([(k, str(a), str(b)) for k, a, b in ws],
                         [("first", "2026-12-01", "2027-03-01"), ("cutoff", "2029-04-01", "2029-06-30")])

    def test_fifth_anniversary_against_the_cutoff(self):
        """An anniversary on the cutoff opens a window; one a day after it does not (R22)."""
        on = election.windows("transfer", D("2025-07-01"), D("2025-08-01"), D("2030-07-01"), D("2040-07-01"))
        self.assertIn("fifth-1", [w[0] for w in on])
        after = election.windows("transfer", D("2025-07-02"), D("2025-08-01"), D("2030-07-01"), D("2040-07-01"))
        self.assertNotIn("fifth-1", [w[0] for w in after])

    def test_no_right_no_window(self):
        self.assertEqual(election.windows("transfer", D("2026-09-30"), MAILED, None, D("2031-06-01")), [])

    def test_overlap_the_first_window_wins(self):
        """Born 1974-03-20 (cutoff 2029-04-01), last day 2029-03-15, statement received 2029-04-10. The
        cutoff window (04-01 to 06-30) starts before the first (04-10 to 07-09); an answer on 04-20 is in the first."""
        ws = election.windows("transfer", D("2029-03-15"), D("2029-04-10"), D("2029-04-01"), D("2039-04-01"))
        self.assertEqual(election.place(ws, D("2029-04-20"))[0], ("first", D("2029-04-10"), D("2029-07-09")))
        self.assertEqual(election.place(ws, D("2029-04-05"))[0][0], "cutoff")      # before receipt: the cutoff window
        self.assertEqual(election.place(ws, D("2029-07-09"))[0][0], "first")

    def test_overlap_through_assess(self):
        k = dict(K, termination_date="2029-03-15", valuation_date="2029-03-15")
        member = dict(MEMBER, employment_last_day="2029-03-15")
        route, reasons, x = run(received=D("2029-04-20"), mailed=D("2029-04-10"), member=member,
                                linked=dict(TERM, member=member, calc=k))
        self.assertEqual((x["stops"], x["window"]["kind"], x["basis"]), ([], "first", "a"))
        self.assertFalse(any("later window" in r for r in reasons))


def spread(seed=20261201, n=400):
    """Generated termination cases: invented members of members/generate.py (301 to 500, those with a last day), each
    with statement mailing days and application days around every edge."""
    with tempfile.TemporaryDirectory() as d:
        out = os.path.join(d, "m.json")
        subprocess.run([sys.executable, "-I", os.path.join(ROOT, "members", "generate.py"), "--out", out], check=True)
        members = [m for m in json.load(open(out))["members"] if m.get("employment_last_day")]
    rng = random.Random(seed)
    cases = []
    for m in members:
        dob, last = D(m["dob"]), D(m["employment_last_day"])
        nrd = termination.normal_retirement_date(dob)
        cutoff = termination.transfer_cutoff(nrd)
        mailed = last + timedelta(days=rng.randint(1, 60))
        edges = [mailed, mailed + timedelta(days=90), mailed + timedelta(days=91), mailed - timedelta(days=1),
                 cutoff - timedelta(days=1), cutoff, cutoff + timedelta(days=90), cutoff + timedelta(days=91)]
        for k in (1, 2):
            a = V.years_later(last, 5 * k)
            edges += [a - timedelta(days=1), a, a + timedelta(days=90), a + timedelta(days=91)]
        edges += [mailed + timedelta(days=rng.randint(0, 6000)) for _ in range(4)]
        for applied in edges:
            for right in ("transfer", "refund"):
                cases.append((right, dob, last, mailed, applied, nrd, cutoff if last <= cutoff else None))
        # The overlap (found in a review): a last day just before the cutoff, the statement received just after it, so the
        # first window and the cutoff window both hold an answer. Its own random stream, so the cases above are as before.
        rng2 = random.Random(f"{seed}-{m['member_no']}")
        last2 = cutoff - timedelta(days=rng2.randint(1, 40))
        mailed2 = cutoff + timedelta(days=rng2.randint(0, 60))
        for applied in (mailed2, mailed2 + timedelta(days=rng2.randint(1, 89)), cutoff + timedelta(days=90),
                        cutoff + timedelta(days=91), mailed2 + timedelta(days=90), mailed2 + timedelta(days=91)):
            for right in ("transfer", "refund"):
                cases.append((right, dob, last2, mailed2, applied, nrd, cutoff))
    return cases[:n * 50]


def desk_side(right, dob, last, mailed, applied, nrd, cutoff):
    got = readings.statement_received(mailed)
    ws = election.windows(right, last, got, cutoff, nrd, termination.statutes.anniversary(dob, 55))
    hit, later = election.place(ws, applied)
    return {"windows": [election.as_json(w) for w in ws], "open": hit is not None, "window": election.as_json(hit),
            "basis": None if not hit else ("a" if hit[0] == "first" else "b"), "later": [election.as_json(w) for w in later]}


def verify_side(right, dob, last, mailed, applied, nrd, cutoff):
    r = V.classify(right, dob, last, mailed, applied)
    return {"windows": V.windows(right, dob, last, mailed), "open": r["open"], "window": r["window"], "basis": r["basis"],
            "later": r["later"]}


def differences(cases):
    return [c for c in cases if desk_side(*c) != verify_side(*c)]


class AgreesWithTheSeparateCalculator(unittest.TestCase):
    """The window arithmetic is written twice (services/desk/election.py, verify/election.py), from section 12.2. The
    same session wrote both from the one page, so agreement shows the code follows the page, not that the page is
    right."""

    @classmethod
    def setUpClass(cls):
        cls.cases = spread()

    def test_agree(self):
        self.assertGreater(len(self.cases), 2000)
        self.assertGreater(sum(1 for c in self.cases if desk_side(*c)["open"]), 300)
        self.assertGreater(sum(1 for c in self.cases if desk_side(*c)["basis"] == "b"), 50)
        self.assertEqual(differences(self.cases), [])

    def test_the_first_window_wins(self):
        """Section 12.2 and Act s. 98(2)(a), checked on both sides against the page, not against each other: an answer
        inside S to S + 90 days is in the first window, at the statement's value, even when the cutoff window (which
        starts earlier) holds it too (found in a review)."""
        overlap = 0
        for c in self.cases:
            right, dob, last, mailed, applied, nrd, cutoff = c
            got = readings.statement_received(mailed)
            if (right == "transfer" and cutoff is None) or not (got <= applied <= got + timedelta(days=90)):
                continue
            overlap += cutoff is not None and cutoff <= applied <= cutoff + timedelta(days=90) and right == "transfer"
            for side in (desk_side(*c), verify_side(*c)):
                self.assertEqual((side["window"]["kind"], side["basis"]), ("first", "a"), c)
        self.assertGreater(overlap, 100)

    def test_a_mutant_is_caught(self):
        """The comparison can fail: day 91 counted inside on the desk's side only."""
        saved = readings.WINDOW_LAST_DAY
        readings.WINDOW_LAST_DAY = 91
        try:
            self.assertGreater(len(differences(self.cases)), 100)
        finally:
            readings.WINDOW_LAST_DAY = saved


class Clock(unittest.TestCase):
    """R27: the Québec calendar date, on every path."""

    def test_evening_on_the_last_day_of_a_month(self):
        self.assertEqual(readings.legal_date(datetime(2026, 12, 1, 1, 48, tzinfo=timezone.utc)), D("2026-11-30"))
        self.assertEqual(readings.legal_date("2026-12-01T01:48:09Z"), D("2026-11-30"))
        self.assertEqual(readings.legal_date("2026-12-01T05:00:00Z"), D("2026-12-01"))      # midnight in Québec (EST)
        self.assertEqual(readings.legal_date("2026-07-01T00:48:00Z"), D("2026-06-30"))      # summer time (EDT)

    def test_the_desk_dates_an_arrival_locally(self):
        import desk
        saved_db, saved_dt = desk.DB, desk.datetime

        class Fixed(datetime):
            @classmethod
            def now(cls, tz=None):
                return datetime(2026, 12, 1, 1, 48, tzinfo=timezone.utc).astimezone(tz)
        with tempfile.TemporaryDirectory() as d:
            desk.DB = os.path.join(d, "desk.sqlite")
            desk.datetime = Fixed
            try:
                desk.init()
                h = desk.H.__new__(desk.H)
                got = {}
                h.out = lambda status, body, ctype="application/json": got.update(status=status, body=body)
                h.intake({"source": "form", "sender": MEMBER["email"], "form_fields": {"form": "election"}})
                row = desk.db().execute("SELECT received FROM cases WHERE id=?", (got["body"]["case_id"],)).fetchone()
                self.assertEqual(row["received"], "2026-11-30")
            finally:
                desk.DB, desk.datetime = saved_db, saved_dt


class Desk(unittest.TestCase):
    """The stop holds at the desk: no approve control, no confirmation, and an approval sent anyway is refused."""

    def setUp(self):
        import desk
        self.desk = desk
        self.tmp = tempfile.TemporaryDirectory()
        self.saved = desk.DB
        desk.DB = os.path.join(self.tmp.name, "desk.sqlite")
        desk.init()

    def tearDown(self):
        self.desk.DB = self.saved
        self.tmp.cleanup()

    def case(self, state, member, extracted, calc_=None, received="2026-12-01", ref=None, sent_ts=None):
        con = self.desk.db()
        cur = con.execute("INSERT INTO cases (request_id, ref, source, sender, text, form_fields, received, state, member,"
                          " extracted, calc, created, updated) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?)",
                          (f"r{random.random()}", ref, "form", member["email"], "", json.dumps({"form": "election"}),
                           received, state, json.dumps(member), json.dumps(extracted),
                           json.dumps(calc_) if calc_ else None, "2026-12-01T12:00:00Z", "2026-12-01T12:00:00Z"))
        if sent_ts:
            con.execute("INSERT INTO events VALUES (?,?,?,?)", (cur.lastrowid, sent_ts, "sent", ""))
        con.commit()
        return cur.lastrowid

    def handler(self):
        h = self.desk.H.__new__(self.desk.H)
        h.got = {}

        def out(status, body, ctype="application/json"):
            h.got.update(status=status, body=body)
        h.out = out
        return h

    def assess(self, cid):
        route, reasons, k = self.desk.assess_case(self.desk.get(cid))
        con = self.desk.update(cid, route=route, reasons=reasons, calc=k, state="in_review")
        con.commit()
        return self.desk.get(cid)

    def test_an_unsupported_transfer_field_cannot_be_approved(self):
        """docs/termination.md 12.4 stops 7 and 8: a vehicle or an acceptance the member's words do not support has no
        approve control, and an approval sent anyway is refused."""
        cases = {
            "vehicle": ("Je transfère ma valeur dans le compte immobilisé de mon RVER chez Banque du Haut-Saint-Ours, "
                        "compte 7175. L'acceptation est ci-jointe.", {"destination_type": "lira"}),
            "acceptance not mentioned": ("Please transfer my value to my LIRA at Fiducie Pointe-Grise, account 88-1.",
                                         {"acceptance": "attached"}),
            "acceptance later": ("Please transfer my value to my LIRA at Fiducie Pointe-Grise, account 88-1. The "
                                 "acceptance is attached to a letter they will send later.", {"acceptance": "attached"}),
            "acceptance only in the quoted statement mail": (
                "Please transfer my value to my LIRA at Fiducie Pointe-Grise, account 88-1.\n\nOn Tue, Dec 1, 2026 at "
                "1:05 PM Plan administration <plan@desk.example.test> wrote:\n> Hello,\n>\n> Your statement on the end of "
                "active membership is attached.", {"acceptance": "attached"}),
            "acceptance negated": ("Please transfer my value to my LIRA at Fiducie Pointe-Grise, account 88-1. The "
                                   "acceptance letter is not attached.", {"acceptance": "attached"}),
            "the plan being left": ("Please transfer my value out of my employer's pension plan, account 88-1. The "
                                    "acceptance letter is attached.", {"destination_type": "plan"}),
        }
        for n, (name, (body, over)) in enumerate(cases.items()):
            with self.subTest(case=name):
                self.desk.DB = os.path.join(self.tmp.name, f"g-{n}.sqlite")
                self.desk.init()
                self.case("sent", MEMBER, {"request_type": "termination"}, K, ref=REF, sent_ts="2026-12-01T18:00:00Z")
                con = self.desk.db()
                cur = con.execute(
                    "INSERT INTO cases (request_id, ref, source, sender, subject, text, received, state, member, extracted,"
                    " created, updated) VALUES (?,?,?,?,?,?,?,?,?,?,?,?)",
                    (f"<g{n}@members.example.test>", None, "email", MEMBER["email"], f"Answer {REF}", body, "2026-12-01",
                     "looked_up", json.dumps(MEMBER), json.dumps(answer(date_of_birth=None, **over)), "t", "t"))
                con.commit()
                c = self.assess(cur.lastrowid)
                self.assertTrue(any("not supported by the member's own words" in s for s in c["calc"]["stops"]),
                                c["reasons"])
                self.assertFalse(self.desk.drafted(c))
                h = self.handler()
                h.decide(c["id"], {"decision": "approve"})
                self.assertEqual(h.got["status"], 409)
                self.assertEqual(self.desk.get(c["id"])["state"], "in_review")

    def test_the_desks_own_words_pasted_are_not_the_members(self):
        """An agent review of 4abb929: the desk's sentences pasted into an answer with no quote mark (its statement
        mail, its refund notice mail with a reference, a line of the statement the answer names) support nothing."""
        k_js = dict(K, form="JS60")
        own = "Please transfer my value to my LIRA at Fiducie Pointe-Grise, account 88-1."
        pasted = {
            "statement mail": "Your statement on the end of active membership is attached.",
            "statement mail, French": "Vous trouverez ci-joint votre relevé de fin de participation active.",
            "refund notice mail": ("The attached notice asks how the refund is to be made: please reply to the "
                                   "committee within 30 days, quoting the reference ST-0123456789ABCDEF."),
            "a line of the statement": "joint and survivor, 60% to the spouse, unreduced",
        }
        for n, (name, text) in enumerate(pasted.items()):
            for own_says, stopped in (("", True), (" The acceptance letter is attached.", False)):
                with self.subTest(pasted=name, own_says=own_says):
                    self.desk.DB = os.path.join(self.tmp.name, f"p-{n}-{stopped}.sqlite")
                    self.desk.init()
                    self.case("sent", MEMBER, {"request_type": "termination"}, k_js, ref=REF,
                              sent_ts="2026-12-01T18:00:00Z")
                    con = self.desk.db()
                    cur = con.execute(
                        "INSERT INTO cases (request_id, ref, source, sender, subject, text, received, state, member,"
                        " extracted, created, updated) VALUES (?,?,?,?,?,?,?,?,?,?,?,?)",
                        (f"<p{n}@members.example.test>", None, "email", MEMBER["email"], f"Answer {REF}",
                         f"{own}{own_says}\n{text}", "2026-12-01", "looked_up", json.dumps(MEMBER),
                         json.dumps(answer(date_of_birth=None)), "t", "t"))
                    con.commit()
                    c = self.assess(cur.lastrowid)
                    grounding = [s for s in c["calc"].get("stops") or [] if "own words" in s]
                    self.assertEqual(bool(grounding), stopped, (c["reasons"], c["calc"].get("stops")))
                    if stopped:
                        self.assertFalse(self.desk.drafted(c))

    def test_wrong_member_cannot_be_approved(self):
        self.case("sent", OTHER, {"request_type": "termination"}, K, ref=REF, sent_ts="2026-12-01T18:00:00Z")
        cid = self.case("looked_up", MEMBER, answer())
        c = self.assess(cid)
        self.assertTrue(c["calc"]["stops"])
        self.assertFalse(self.desk.drafted(c))
        h = self.handler()
        h.decide(cid, {"decision": "approve"})
        self.assertEqual(h.got["status"], 409)
        self.assertEqual(self.desk.get(cid)["state"], "in_review")

    def test_statement_mailed_at_night_is_received_that_day(self):
        """The 'sent' event at 01:48 UTC on 1 December is 30 November in Québec: day 90 is 28 February."""
        self.case("sent", MEMBER, {"request_type": "termination"}, K, ref=REF, sent_ts="2026-12-01T01:48:00Z")
        cid = self.case("looked_up", MEMBER, answer(), received="2027-03-01")
        self.assertTrue(any("outside every window" in s for s in self.assess(cid)["calc"]["stops"]))

    def test_rechecked_when_the_reviewer_decides(self):
        """Approvable when assessed; then another transfer on the same statement is approved: refused, whether the
        first is approved, being entered, being mailed or sent."""
        for n, state in enumerate(("approved", "entered", "mailing", "sent")):
            with self.subTest(state=state):
                self.desk.DB = os.path.join(self.tmp.name, f"desk-{n}.sqlite")
                self.desk.init()
                self.case("sent", MEMBER, {"request_type": "termination"}, K, ref=REF, sent_ts="2026-12-01T18:00:00Z")
                first = self.case("looked_up", MEMBER, answer())
                second = self.case("looked_up", MEMBER, answer(account_no="CRI-0000-0002"))
                c = self.assess(first)
                self.assertTrue(self.desk.drafted(c))
                self.assertTrue(self.desk.drafted(self.assess(second)))
                self.desk.update(first, state=state).commit()
                h = self.handler()
                h.decide(second, {"decision": "approve"})
                self.assertEqual(h.got["status"], 409)
                self.assertEqual(self.desk.get(second)["state"], "in_review")

    def test_the_mail_is_a_confirmation_or_a_notice(self):
        self.case("sent", MEMBER, {"request_type": "termination"}, K, ref=REF, sent_ts="2026-12-01T18:00:00Z")
        cid = self.case("looked_up", MEMBER, answer(choice="deferred"))
        c = self.assess(cid)
        self.assertEqual(self.desk.filename(c), f"confirmation-{cid}.pdf")
        self.assertEqual(self.desk.filename(dict(c, calc=dict(c["calc"], choice="refund"))), f"notice-{cid}.pdf")

    def test_the_cover_mail_says_what_is_attached(self):
        """The refund notice confirms nothing; its cover asks for the member's instructions."""
        for choice in ("transfer", "deferred"):
            c = {"calc": {"kind": "election", "choice": choice}}
            self.assertIn("confirms", self.desk.mail_text(c, False))
            self.assertIn("confirme", self.desk.mail_text(c, True))
        c = {"calc": {"kind": "election", "choice": "refund"}, "ref": REF}
        en, fr = self.desk.mail_text(c, False), self.desk.mail_text(c, True)
        self.assertNotIn("confirm", en)
        self.assertNotIn("confirm", fr)
        self.assertIn("within 30 days", en)
        self.assertIn("dans les 30 jours", fr)
        self.assertIn(REF, en)
        self.assertIn(REF, fr)

    def test_notice_counts_from_its_latest_mailing(self):
        """A notice mailed, then re-sent on a later day: its 30 days count from the re-sending."""
        self.case("sent", MEMBER, {"request_type": "termination"}, dict(K, refund="yes", low=10071.37, high=12822.27),
                  ref=REF, sent_ts="2026-12-01T18:00:00Z")
        cid = self.case("looked_up", MEMBER, answer(choice="refund"))
        self.assess(cid)
        con = self.desk.db()
        con.executemany("INSERT INTO events VALUES (?,?,?,?)", [(cid, "2026-12-01T18:00:00Z", "mailing", ""),
                                                                (cid, "2026-12-10T18:00:00Z", "mailing", "")])
        con.commit()
        t = self.desk.statement(self.desk.get(cid))
        self.assertIn("after 2027-01-09", t)
        self.assertNotIn("after 2026-12-31", t)

    def test_model_kind(self):
        cid = self.case("received", MEMBER, {})
        self.assertEqual(self.desk.get(cid)["model_kind"], "election")
        con = self.desk.db()
        cur = con.execute("INSERT INTO cases (request_id, source, sender, subject, text, received, state, created, updated)"
                          " VALUES ('m1','email','x@example.test','re','I quote ST-24F4692B05507FE1 here.','2026-12-01',"
                          "'received','t','t')")
        cur2 = con.execute("INSERT INTO cases (request_id, source, sender, subject, text, received, state, created, updated)"
                           " VALUES ('m2','email','x@example.test','retire','I want to retire.','2026-12-01','received','t','t')")
        con.commit()
        self.assertEqual(self.desk.get(cur.lastrowid)["model_kind"], "election")
        self.assertEqual(self.desk.get(cur2.lastrowid)["model_kind"], "request")

    def test_form_mapping(self):
        f = {"form": "election", "case_ref": " ST-24F4692B05507FE1 ", "member_no": "vb100368", "surname": "Pelletier",
             "choice": "keep the deferred pension / conserver la rente différée",
             "destination_type": "not a transfer / pas un transfert", "acceptance": "not a transfer / pas un transfert",
             "language": "Français"}
        x = self.desk.form_to_fields(f)
        self.assertEqual((x["request_type"], x["case_ref"], x["member_no"], x["choice"], x["destination_type"],
                          x["acceptance"], x["language"]),
                         ("election", "ST-24F4692B05507FE1", "VB100368", "deferred", None, None, "fr"))


def page(title, body):
    return body


def money(x):
    return f"{x:,.2f} $"


class WhatIsMailed(unittest.TestCase):
    """docs/termination.md 12.6 (R25, R28)."""

    def doc(self, x=None, mailed_on=None, member=MEMBER, **kw):
        k = run(x, member=member, linked=dict(TERM, member=member), **kw)[2]
        self.assertTrue(election.drafted(k), k.get("stops"))
        return election.render({"id": 5, "ref": "ST-AAAABBBBCCCCDDDD", "legacy_no": "X-000003", "member": member,
                                "calc": k}, page, money, mailed_on)

    def test_transfer(self):
        t = self.doc()
        for want in ("by 2027-01-30", "Act s. 99, last paragraph", "plan 9.8", "within the period of Act s. 146",
                     "2026-12-01 to 2027-03-01", "Act s. 99, second paragraph, subparagraph 1", "plan 9.9", REF,
                     "your deferred pension ends, except the balance owed under the plan (9.8) (plan 9.13)"):
            self.assertIn(want, t)
        self.assertNotIn("s. 66", t)

    def test_keep_lists_the_members_own_windows(self):
        t = self.doc(answer(choice="deferred"))
        self.assertIn("closes nothing", t)
        self.assertIn("2026-12-01 to 2027-03-01", t)              # the first window is still open
        self.assertIn("2029-04-01 to 2029-06-30", t)              # the cutoff window
        self.assertNotIn("anniversary", t)                          # this member has no fifth-anniversary window
        self.assertIn("from 2029-04-01 (Act s. 71; plan 9.3)", t)

    def test_keep_in_french(self):
        t = self.doc(answer(choice="deferred"), member=dict(MEMBER, lang="fr"))
        self.assertIn("du 2029-04-01 au 2029-06-30", t)
        self.assertIn("(Loi, art. 99, 2e al., par. 1) ; dans", t)          # French spacing between the periods
        self.assertNotIn(" to 2029", t)

    def test_refund_notice(self):
        k = dict(K, refund="yes", low=10071.37, high=12822.27)
        r = run(answer(choice="refund"), linked=dict(TERM, calc=k))[2]
        t = election.render({"id": 6, "ref": "ST-AAAABBBBCCCCDDDD", "legacy_no": "B-000004", "member": MEMBER,
                             "calc": r}, page, money, D("2026-12-02"))
        for want in ("Notice: your refund", "after 2027-01-01", "Act s. 66, second paragraph", "RRSP", "RRIF",
                     "non-locked-in account", "in cash, subject to tax", "Act s. 66, first paragraph",
                     "quoting the reference ST-AAAABBBBCCCCDDDD of this notice"):
            self.assertIn(want, t)
        preview = election.render({"id": 6, "ref": "ST-AAAABBBBCCCCDDDD", "member": MEMBER, "calc": r}, page, money)
        self.assertNotIn("after 2027", preview)
        titled = election.render({"id": 6, "ref": "ST-AAAABBBBCCCCDDDD", "member": MEMBER, "calc": r},
                                 lambda title, body: f"<title>{title}</title>{body}", money)
        self.assertIn("<title>Notice</title>", titled)                       # it confirms nothing
        self.assertNotIn("Confirmation", titled)


class Statements(unittest.TestCase):
    def test_termination_statement_prints_the_reference(self):
        c = {"id": 12, "ref": REF, "legacy_no": "T-000001", "member": MEMBER, "calc": K}
        t = termination_statement.render(c, page, money)
        self.assertIn(f"Reference <b>{REF}</b>", t)
        self.assertIn(f"quote the reference {REF}", t)
        self.assertNotIn("Request #12", t)

    def test_retirement_statement_unchanged(self):
        """The retirement statement (shown in a video) is byte for byte what main b886bfb rendered for the same case
        (tests/golden/, written with that commit's desk code)."""
        import desk
        for lang in ("fr", "en"):
            with open(os.path.join(ROOT, "tests", "golden", f"retirement-statement-{lang}.json"), encoding="utf-8") as f:
                c = json.load(f)
            with open(os.path.join(ROOT, "tests", "golden", f"retirement-statement-{lang}.html"), encoding="utf-8") as f:
                self.assertEqual(desk.statement(copy.deepcopy(c)), f.read())


if __name__ == "__main__":
    unittest.main()
