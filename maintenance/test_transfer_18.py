"""Natural addresses and two spoken routes, with the fallback kept playable."""
import json
import unittest

import check_story_translations as audit
from story_transfer import inspect
from test_story_actions import accepted, lines, script
from test_story_genres import after_reply


class TransferEighteen(unittest.TestCase):
    def test_bedroom_directions_keep_both_landmarks(self):
        forms = accepted(lines("s40", 4)[2])
        self.assertIn("dad it's under my bed right next to the box", forms)
        self.assertIn("look under the bed beside the box", forms)
        self.assertNotIn("dad it's under my bed", forms)
        self.assertNotIn("dad it's next to the bed under the box", forms)

    def check_voice(self, rows, actor):
        i = next(j for j, r in enumerate(rows) if r["dialogType"] == "Talk")
        voice, retry, written, text_retry, result = rows[i:i + 5]
        self.assertEqual(written["dialogType"], "Write")
        self.assertEqual(accepted(voice), accepted(written))
        self.assertEqual(script(voice)["next"], script(written)["id"])
        self.assertEqual({script(a)["next"] for a in voice["actions"]}, {script(result)["id"]})
        self.assertIs(after_reply(rows, written), result)
        for task, hint in ((voice, retry), (written, text_retry)):
            self.assertEqual(task["replyActor"], actor)
            self.assertEqual(script(task)["onMiss"], script(hint)["id"])
            self.assertFalse(script(task)["mistakes"]["penalty"])
            self.assertEqual(script(task)["mistakes"]["hintAfter"], 2)
        return accepted(voice), result

    def test_both_friends_get_off_together(self):
        rows = lines("s41", 5)
        forms, brakes = self.check_voice(rows, "Jisu")
        self.assertIn("could you let us off just past the bakery but before the bridge", forms)
        self.assertIn("can we get off before the bridge just past the bakery", forms)
        self.assertIn("can you drop me off just past the bakery before the bridge", forms)
        self.assertNotIn("could you let us off before the bakery past the bridge", forms)
        self.assertEqual(brakes["optionalCardEffects"]["enter"]["type"], "shake")
        self.assertEqual(sum("brakes" in r["name"] for r in rows), 1)
        self.assertNotIn("past the bakery", json.dumps(rows[:3]).lower())

    def test_two_riverbanks_before_the_walker(self):
        rows = lines("s42", 1)
        task, retry, done = rows[1:4]
        board = script(task)["puzzle"]
        self.assertEqual(board["kind"], "bridges")
        self.assertFalse(task["actions"])
        self.assertNotIn("replyActor", task)
        self.assertEqual(script(task)["onMiss"], script(retry)["id"])
        self.assertFalse(script(task)["mistakes"]["penalty"])
        self.assertIs(after_reply(rows, task), done)
        self.assertEqual(done["actor"], "Lan")
        self.assertEqual((board["width"], board["height"]), (3, 1))
        self.assertEqual(board["nodes"], [0, 2])
        self.assertEqual(board["demo"], board["nodes"])
        # NetworkBoard cycles through 0, 1, 2 bridges between the only two nodes.
        self.assertEqual([n for n in range(3) if [n, n] == board["degrees"]], [1])
        self.assertNotIn("/drawn.webp", json.dumps(rows[:5]))
        self.assertIn("walking", rows[5]["name"])
        forms = accepted(lines("s42", 5)[6])
        self.assertIn("follow the blue line until you reach the fork then stop", forms)
        self.assertNotIn("follow the yellow line until you reach the fork then stop", forms)
        self.assertNotIn("follow the blue line and stop at the dock", forms)

    def test_mai_can_check_the_location_of_the_door(self):
        forms = accepted(lines("s43", 4)[5])
        self.assertIn("mai where did your front door use to be", forms)
        self.assertIn("where exactly did the door use to stand before the flood", forms)
        self.assertNotIn("where exactly did the door used to stand before the flood", forms)
        self.assertNotIn("where is the door now mai", forms)

    def test_stop_batu_before_he_guesses(self):
        rows = lines("s44", 4)
        forms, hush = self.check_voice(rows, "Saran")
        self.assertIn("wait if you guess wrong we'll have to walk another mile", forms)
        self.assertIn("we'll have to walk an extra mile if you guess it wrong", forms)
        self.assertNotIn("wait if you guess wrong we'll have to walk two miles", forms)
        self.assertEqual(rows[-1], hush)
        self.assertEqual(hush["optionalCardEffects"]["enter"]["type"], "iris")
        self.assertNotIn("effect", script(hush)["audio"])
        self.assertEqual(script(lines("s44", 5)[0])["audio"]["effect"], "call.mp3")

    def test_independent_replies_are_on_each_route(self):
        for key in ("g_umbrella_under_the_bed", "g_one_stop_for_a_fare", "g_dragon_in_the_margins",
                    "g_key_in_the_wooden_fish", "g_foal_of_the_north_wind"):
            with self.subTest(story=key):
                audit.check_story(key)
                self.assertEqual(inspect(key), dict(reply=True, phrase=True, ordered=True))
