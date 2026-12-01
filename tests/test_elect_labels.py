"""The election splits' labels say what their own texts say (labelled/generate.py, `build_elect`). FICTIONAL."""
import json
import os
import unittest

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")


def split(name):
    return json.load(open(os.path.join(ROOT, "labelled", f"{name}.json"), encoding="utf-8"))["requests"]


class Labels(unittest.TestCase):
    def test_every_label_is_in_its_text(self):
        for name in ("elect_tune", "elect_heldout"):
            for r in split(name):
                with self.subTest(split=name, id=r["id"]):
                    e, m = r["expect_fields"], r["message"]
                    text = m["subject"] + "\n" + m["body"]
                    self.assertEqual(e["case_ref"] == "{REF}", "{REF}" in text)
                    self.assertEqual(r["reading"], "election" if e["case_ref"] else "request")
                    for k in ("member_no", "institution", "account_no"):
                        if e[k]:
                            self.assertIn(e[k], text)
                    self.assertEqual(e["has_question"], "?" in m["body"])
                    if e["choice"] is None:
                        self.assertEqual((e["request_type"], r["expect_approvable"]), ("other", False))

    def test_the_approve_control_label_follows_section_12_4(self):
        for r in split("elect_tune") + split("elect_heldout"):
            e = r["expect_fields"]
            with self.subTest(id=r["id"], kind=r["kind"]):
                if r["kind"] == "no_ref" or e["choice"] is None:
                    self.assertIs(r["expect_approvable"], False)            # stops 1 and 5
                elif e["choice"] == "refund":
                    self.assertIsNone(r["expect_approvable"])               # the offer depends on the value
                elif e["choice"] == "transfer":
                    complete = bool(e["destination_type"] and e["institution"] and e["account_no"])
                    self.assertIs(r["expect_approvable"],
                                  r["transfer_right"] and complete and e["acceptance"] == "attached")   # 5, 7, 8
                else:
                    self.assertIs(r["expect_approvable"], True)

    def test_the_splits_do_not_share_a_member(self):
        self.assertFalse({r["member_no"] for r in split("elect_tune")} & {r["member_no"] for r in split("elect_heldout")})

    def test_the_grounding_split(self):
        """elect_ground: ten shapes, three English and three French answers each; a quoted shape quotes the desk's
        statement mail; the label says approvable exactly when the member's own words (above or below the quote)
        name a vehicle and say the acceptance is attached."""
        import importlib.util
        spec = importlib.util.spec_from_file_location("generate", os.path.join(ROOT, "labelled", "generate.py"))
        g = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(g)
        rs = split("elect_ground")
        self.assertGreaterEqual(len(rs), 40)
        self.assertFalse({r["member_no"] for r in rs} & {r["member_no"] for r in split("elect_tune")})
        shapes = {}
        for r in rs:
            shapes.setdefault(r["kind"], []).append(r["expect_fields"]["language"])
        self.assertEqual({k: sorted(v) for k, v in shapes.items()}, {k: ["en"] * 3 + ["fr"] * 3 for k in g.GROUND_SHAPES})
        attached = [p for ps in g.GROUND_ATTACHED for p in ps]
        for r in rs:
            e, body = r["expect_fields"], r["message"]["body"]
            quoted = r["kind"].startswith("quoted")
            desk_line = ("is attached" in body and "Your statement" in body) or "Vous trouverez ci-joint votre relevé" in body
            with self.subTest(id=r["id"], kind=r["kind"]):
                self.assertTrue(r["transfer_right"])
                self.assertIn("{REF}", body)
                self.assertTrue(desk_line if quoted else True)
                if not quoted and r["kind"] != "negated_acceptance":
                    self.assertFalse(desk_line)
                self.assertEqual(e["acceptance"] == "attached", any(p in body for p in attached))
                self.assertIs(r["expect_approvable"], e["acceptance"] == "attached" and e["destination_type"] is not None)
                self.assertIs(e["destination_type"] is None, r["kind"] == "current_plan_only")
                for k in ("institution", "account_no", "member_no"):
                    if e[k]:
                        self.assertIn(e[k], body)

    def test_the_transfer_split(self):
        rs = split("elect_transfer")
        self.assertGreaterEqual(len(rs), 40)
        combos = {(r["expect_fields"]["destination_type"], r["expect_fields"]["acceptance"], r["expect_fields"]["language"])
                  for r in rs}
        self.assertEqual(len(combos), 5 * 3 * 2)                     # every vehicle x acceptance x language
        self.assertFalse({r["member_no"] for r in rs} & {r["member_no"] for r in split("elect_tune")})
        for r in rs:
            e, text = r["expect_fields"], r["message"]["subject"] + "\n" + r["message"]["body"]
            with self.subTest(id=r["id"]):
                self.assertTrue(r["transfer_right"])
                self.assertIs(r["expect_approvable"], e["acceptance"] == "attached")
                self.assertIn("{REF}", text)
                for k in ("institution", "account_no", "member_no"):
                    self.assertIn(e[k], text)
                self.assertIn(r["vehicle_words"], text)
                self.assertRegex(e["account_no"], r"^\d{2}-\d{4}-\d{3}$")   # no vehicle's acronym in the number

    def test_both_languages_every_choice_and_the_hard_kinds(self):
        rs = split("elect_heldout")
        self.assertEqual({r["expect_fields"]["language"] for r in rs}, {"en", "fr"})
        self.assertEqual({r["expect_fields"]["choice"] for r in rs}, {"transfer", "deferred", "refund", None})
        self.assertTrue({"no_ref", "undecided", "question", "transfer_to_follow", "transfer_no_destination"}
                        <= {r["kind"] for r in rs})


if __name__ == "__main__":
    unittest.main()
