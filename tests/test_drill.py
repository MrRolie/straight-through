"""Unit checks of the failure drill's choices (harness/drill.py): a step that needs a request sent with no person gets
a web form no model reads, and an email step holds only when its case is sent or routed to a person because the model
read a field otherwise than the request's label. No stack is needed: only the drill's pure functions run."""
import json
import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "harness"))
import drill  # noqa: E402

ROOT = os.path.join(os.path.dirname(__file__), "..")
with open(os.path.join(ROOT, "labelled", "tune.json"), encoding="utf-8") as f:
    TUNE = json.load(f)["requests"]
EMAIL = next(r for r in TUNE if r["kind"] == "clean" and r["message"]["channel"] == "email")


def case(state, failed=0, **extracted):
    fields = dict(EMAIL["expect_fields"])
    fields["member_questions"] = None
    fields.update(extracted)
    return {"state": state, "failed": failed, "extracted": fields}


class Pick(unittest.TestCase):
    def test_a_form_by_default_and_never_one_with_comments(self):
        r = drill.pick(TUNE, set(), "form")
        self.assertEqual((r["message"]["channel"], r["kind"]), ("form", "clean_form"))
        self.assertFalse((r["message"]["fields"].get("comments") or "").strip())
        with_comment = [dict(x, message=dict(x["message"], fields=dict(x["message"]["fields"], comments="a question")))
                        if x["message"]["channel"] == "form" else x for x in TUNE]
        self.assertIsNone(drill.pick(with_comment, set(), "form"))

    def test_a_taken_member_is_skipped(self):
        first = drill.pick(TUNE, set(), "form")
        self.assertNotEqual(drill.pick(TUNE, {first["member_no"]}, "form")["member_no"], first["member_no"])
        self.assertIsNone(drill.pick(TUNE, {r["member_no"] for r in TUNE}, "form"))

    def test_an_email_only_when_asked(self):
        r = drill.pick(TUNE, set(), "email")
        self.assertEqual((r["message"]["channel"], r["kind"]), ("email", "clean"))


class Approvable(unittest.TestCase):
    """The approve step's case (version 3.1): never one with a read standing that the request does not write (R93: the
    desk refuses its approval). Found when the drill on version 3.1 picked such a case, past the cutoff, first."""

    def c(self, cid, immediate=False, reads=()):
        return {"id": cid, "state": "in_review", "failed": 0, "reasons": [], "reads_standing": [list(x) for x in reads],
                "calc": {"kind": "termination", "low": None if immediate else 1000.0, "immediate": immediate}}

    def test_a_case_with_a_read_standing_is_never_picked(self):
        misread = self.c(1, immediate=True, reads=[("termination_date", "2026-12-31")])
        self.assertEqual(drill.approvable([misread, self.c(2)])["id"], 2)
        self.assertEqual(drill.approvable([misread, self.c(2), self.c(3, immediate=True)])["id"], 3)
        self.assertIsNone(drill.approvable([misread]))


class EmailOutcome(unittest.TestCase):
    def test_sent(self):
        self.assertEqual(drill.email_outcome(case("sent"), EMAIL), "sent")

    def test_to_a_person_on_a_field_the_model_read_otherwise(self):
        """The drill of 2026-12-04 (071523Z): the surname read as null on a signature-only email."""
        how = drill.email_outcome(case("in_review", surname=None), EMAIL)
        self.assertEqual(how, "a person: the model read surname otherwise than the label")

    def test_to_a_person_with_every_field_read_right_does_not_hold(self):
        self.assertIsNone(drill.email_outcome(case("in_review"), EMAIL))

    def test_failed_or_lost_does_not_hold(self):
        self.assertIsNone(drill.email_outcome(case("sent", failed=1), EMAIL))
        self.assertIsNone(drill.email_outcome(case("in_review", failed=1, surname=None), EMAIL))
        self.assertIsNone(drill.email_outcome(case("assessed", surname=None), EMAIL))
        self.assertIsNone(drill.email_outcome(None, EMAIL))

    def test_misread_compares_as_the_harness_does(self):
        same = " " + EMAIL["expect_fields"]["surname"].upper() + " "         # case and spaces aside, the same
        self.assertEqual(drill.misread(case("sent", surname=same), EMAIL), [])
        self.assertEqual(drill.misread(case("sent", member_no="VB000000", surname=None), EMAIL),
                         ["member_no", "surname"])


if __name__ == "__main__":
    unittest.main()
