"""The two sneezes belong to two noses on the same robot."""
import json
import unittest

import check_story_translations as audit
from test_story_actions import accepted, lines, scene, script
from test_story_genres import after_reply


class TwoNoses(unittest.TestCase):
    def test_eyes_reopen_and_ears_move_only_after_leo_tests_hearing(self):
        audit.check_story("g_two_noses")
        open_eyes = lines("s67", 2)[-1]["bg"]
        test = scene("s67", 3)
        rows = test["items"]
        self.assertTrue(open_eyes.endswith("/open.webp"))
        self.assertNotEqual(test["bg"], open_eyes)
        self.assertEqual(test["bg"], rows[2]["image"])
        self.assertEqual(rows[1]["bg"], open_eyes)
        self.assertEqual(accepted(rows[1]), {"his eyes"})
        self.assertIn("hear", after_reply(rows, rows[1])["name"])
        self.assertNotIn("ears.webp", json.dumps(rows[:4]))
        self.assertTrue(rows[4]["bg"].endswith("/ears.webp"))
        self.assertEqual(script(rows[4])["audio"]["effect"], "whir.mp3")

    def test_high_on_top_low_in_the_palm(self):
        first, noses, smile, end = (lines("s67", i) for i in (1, 4, 5, 6))
        self.assertIn("Both of you", first[3]["name"])
        self.assertEqual(script(noses[7])["audio"], script(first[1])["audio"])
        self.assertEqual(noses[7]["optionalCardEffects"]["enter"]["target"], "item")
        self.assertTrue(noses[7]["image"].endswith("/open.webp"))
        self.assertIn("his mouth", accepted(smile[3]))
        self.assertIn("jo it's his mouth", accepted(smile[3]))
        self.assertNotIn("jo it's his nose", accepted(smile[3]))
        self.assertNotIn("his nose", accepted(smile[3]))
        self.assertEqual(script(after_reply(smile, smile[3]))["audio"]["effect"], "click.mp3")
        self.assertTrue(end[1]["bg"].endswith("/hello.webp"))
        self.assertEqual(end[1]["actor"], "Zip")
        self.assertNotIn("/bless.webp", json.dumps(end[:-1]))
        self.assertEqual(script(first[2])["audio"], script(end[-2])["audio"])
        self.assertTrue(end[-1]["bg"].endswith("/bless.webp"))
        self.assertEqual((end[-1]["actor"], end[-1]["name"]), ("Zip", "Bless you!"))
