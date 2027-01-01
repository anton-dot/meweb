"""Test a different wording while keeping the intended roles and details."""
import unittest

from story_transfer import inspect
from test_story_actions import accepted, lines
from test_story_genres import answer_key


class Transfer19(unittest.TestCase):
    def test_production(self):
        for folder, chapter, yes, no in [
            ("s45", 5, "She never promised to give you her arm.", "She promised to give you her arm."),
            ("s46", 5, "Would you like to shut the lid?", "Would you like me to shut the lid?"),
            ("s47", 4, "Would you mind letting them pass?", "Would you mind letting us pass?"),
            ("s48", 4, "Don't drill until the sun reaches the wall.", "Don't drill until six."),
            ("s49", 5, "All three families own it together.", "Both families own it together."),
        ]:
            with self.subTest(folder=folder):
                prompt, = (row for row in lines(folder, chapter) if row["dialogType"] == "Write")
                self.assertEqual(len(accepted(prompt)), len(prompt["actions"]))
                self.assertIn(answer_key(yes), accepted(prompt))
                self.assertNotIn(answer_key(no), accepted(prompt))
        self.assertTrue(all(inspect("g_smallest_loaf").values()))
