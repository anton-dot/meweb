"""A busy hands-free call, a shouted turn and answers grounded in clues."""
import unittest

from story_transfer import State, inspect, scene as walk
from test_story_actions import accepted, lines, script, writing
from test_story_genres import after_reply, answer_key


class Transfer25(unittest.TestCase):
    def test_every_route_requires_a_fresh_reply(self):
        for key in ("g_boat_tickets", "g_pocket_hello", "g_cloud_on_a_string",
                    "g_stove_on_skates", "g_capybara_lunch"):
            with self.subTest(story=key):
                result = inspect(key)
                self.assertTrue(result["reply"])
                if key in {"g_stove_on_skates", "g_pocket_hello"}:
                    # A warning (Right!) and a possessive (Esi’s!) can stand alone.
                    self.assertFalse(result["phrase"])
                else:
                    self.assertTrue(result["ordered"])

    def test_talk_or_write_before_the_same_consequence(self):
        for folder, role, phrase, bad in (
                ("s75", "Luz", "Nico, go straight and turn left at the blue boat.", "Turn left!"),
                ("s78", "Vera", "Into the snowdrift!", "Turn left!")):
            with self.subTest(folder=folder):
                rows = lines(folder, 5)
                voice, typed = [r for r in rows if r["actions"]]
                end = after_reply(rows, typed)
                self.assertEqual((voice["dialogType"], typed["dialogType"]), ("Talk", "Write"))
                self.assertEqual(script(voice)["next"], script(typed)["id"])
                self.assertEqual({script(a)["next"] for a in voice["actions"]}, {script(end)["id"]})
                self.assertEqual(accepted(voice), accepted(typed))
                self.assertTrue(all(s.reply for s in walk(rows, {State()})))
                for task in (voice, typed):
                    self.assertEqual(task["replyActor"], role)
                    self.assertEqual(script(task)["onMiss"], script(rows[rows.index(task)+1])["id"])
                    self.assertEqual(script(task)["mistakes"]["hintAfter"], 2)
                    self.assertIn(answer_key(phrase), accepted(task))
                    self.assertNotIn(answer_key(bad), accepted(task))
                if folder == "s75":
                    self.assertIn("Left at the blue boat", end["name"])
                else:
                    self.assertIn("right", accepted(voice))
                    self.assertNotIn("right now", accepted(voice))
                    self.assertEqual(script(end)["audio"]["effect"], "snow.mp3")

    def test_respond_to_the_evidence(self):
        for folder, yes, no in (
                ("s76", "It's from Esi's green coat!", "It's from Ama's green coat!"),
                ("s77", "Please give the flowers a drink!", "Please stop raining!"),
                ("s81", "She wants the salad but not the onions.", "She wants the salad and the onions.")):
            with self.subTest(folder=folder):
                self.assertIn(answer_key(yes), writing(folder, 5))
                self.assertNotIn(answer_key(no), writing(folder, 5))
        voice, = (r for r in lines("s76", 4) if r["actions"])
        self.assertIn("whose yellow star button is this", accepted(voice))
        self.assertNotIn("help", lines("s77", 5)[4]["name"].lower())
