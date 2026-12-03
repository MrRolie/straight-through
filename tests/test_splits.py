"""Every committed split regenerates byte for byte from the generators in this tree.

The labels are the generator's own facts. A split whose labels the generator could no longer write is a record nobody
can check, so each committed `labelled/*.json` is generated again here, from a members file generated again
(`members/generate.py`), with the split's seed and its request count, and compared byte for byte. A split labelled by
`term_route` keeps the rule it was generated with (`labelled/generate.py` `SPLIT_RULE`); changing a rule therefore
fails this test unless the earlier rule stays callable for the splits it made.

Slow (the termination splits run the separate calculator on every case): about two minutes."""
import glob
import json
import os
import subprocess
import sys
import tempfile
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
GEN = os.path.join(ROOT, "labelled", "generate.py")


class Splits(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        cls.members = os.path.join(cls.tmp.name, "members.json")
        subprocess.run([sys.executable, "-I", os.path.join(ROOT, "members", "generate.py"), "--out", cls.members],
                       check=True, capture_output=True)

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()

    def test_every_committed_split_regenerates_byte_for_byte(self):
        files = sorted(glob.glob(os.path.join(ROOT, "labelled", "*.json")))
        self.assertGreaterEqual(len(files), 19)
        for path in files:
            split = os.path.basename(path)[:-5]
            with self.subTest(split=split):
                with open(path, "rb") as f:
                    committed = f.read()
                n = len(json.loads(committed)["requests"])
                out = os.path.join(self.tmp.name, split + ".json")
                p = subprocess.run([sys.executable, "-I", GEN, "--members", self.members, "--split", split,
                                    "--n", str(n), "--out", out], capture_output=True, text=True, timeout=900)
                self.assertEqual(p.returncode, 0, p.stderr[-2000:])
                with open(out, "rb") as f:
                    self.assertTrue(f.read() == committed, f"{split} does not regenerate byte for byte")

    def test_a_split_keeps_its_rule(self):
        """The rule a split was labelled with is named, and only an existing rule."""
        sys.path.insert(0, os.path.join(ROOT, "labelled"))
        import generate
        self.assertEqual(generate.SPLIT_RULE, {"term_heldout3": "2.5", "term_ask": "2.5", "term_heldout4": "2.6",
                                               "draft_tune": "2.5", "draft_heldout": "2.5", "draft_heldout2": "2.5"})
        self.assertTrue(set(generate.SPLIT_RULE.values()) <= set(generate.RULES))
        self.assertIn(generate.CURRENT_RULE, generate.RULES)


if __name__ == "__main__":
    unittest.main()
