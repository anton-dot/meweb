"""Natural interpretations, sources and duties on the shortest routes."""
import unittest
from story_transfer import inspect
from test_story_actions import accepted, lines, script
from test_story_genres import answer_key


class Transfer12(unittest.TestCase):
    def test_alternatives_still_include_the_essential_information(self):
        for folder, allowed, rejected in [
            ("s04", "My guess is they're thanking the crew.", "They're thanking the crew."),
            ("s06", "Going by the soil report, wheat might grow here.", "Wheat might grow here."),
            ("s07", "We can see the same spot in the images from both cameras.", "I can see a star."),
            ("s08", "Could I have my case reopened?", "Could I reopen my case?"),
            ("s09", "This week we'll clear the gate. Can you take over next week?",
             "This week you clear the gate. We'll take over next week."),
        ]:
            with self.subTest(folder=folder):
                prompt, = (r for r in lines(folder, 6) if r["dialogType"] == "Write")
                self.assertIn(answer_key(allowed), accepted(prompt))
                self.assertNotIn(answer_key(rejected), accepted(prompt))
                self.assertEqual(len(accepted(prompt)), len(prompt["actions"]))

    def test_skipping_the_stream_keeps_the_bargain(self):
        instruction, = (r for r in lines("s09", 3) if r["actions"])
        self.assertIn("it's flowing away from both ranches and into the desert", accepted(instruction))
        self.assertEqual(len(accepted(instruction)), len(instruction["actions"]))
        self.assertEqual(script(instruction)["mistakes"]["hintAfter"], 2)
        self.assertTrue(all(inspect("g_high_noon_in_dustwood").values()))
