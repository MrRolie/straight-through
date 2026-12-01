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

    def test_both_languages_every_choice_and_the_hard_kinds(self):
        rs = split("elect_heldout")
        self.assertEqual({r["expect_fields"]["language"] for r in rs}, {"en", "fr"})
        self.assertEqual({r["expect_fields"]["choice"] for r in rs}, {"transfer", "deferred", "refund", None})
        self.assertTrue({"no_ref", "undecided", "question", "transfer_to_follow", "transfer_no_destination"}
                        <= {r["kind"] for r in rs})


if __name__ == "__main__":
    unittest.main()
