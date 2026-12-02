"""The secret check's key pattern: a key-shaped token is refused; the same letters inside a word are not."""
import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "tools"))
import check_secrets  # noqa: E402

KEY = dict(check_secrets.PATTERNS)["openai-style key"]
BODY = "A1b2C3d4E5f6G7h8I9j0K1l2"          # 24 characters, built here so this file carries no key-shaped string


class OpenAIStyleKey(unittest.TestCase):
    def test_a_key_as_a_token_is_found(self):
        for text in ("sk-" + BODY, " sk-" + BODY, '"sk-proj-' + BODY + '"', "KEY=sk-" + BODY, "\nsk-" + BODY):
            self.assertIsNotNone(KEY.search(text), text)

    def test_the_letters_inside_a_word_are_not(self):
        for text in ('"run_id": "tune-statement-ask-base-2026-12-02T08"', "task-" + BODY, "desk-" + BODY):
            self.assertIsNone(KEY.search(text), text)


if __name__ == "__main__":
    unittest.main()
