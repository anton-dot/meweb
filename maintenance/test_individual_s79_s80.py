"""The two orders and the midnight shift from the player's side."""
import itertools
import json
import unittest

import check_story_translations as audit
from story_actions import sequence
from test_individual_s52 import light
from test_story_actions import accepted, lines, scene, script
from test_story_genres import answer_key, after_reply


class RedBoxes(unittest.TestCase):
    def test_ear_is_only_confirmed_after_matching_the_spoken_order(self):
        self.assertEqual(list(sequence("g_two_red_boxes")), ["choice", "words", "voices", "write"])
        order = scene("s79", 4)
        self.assertIn("voices", order["requiredStoryFeatures"])
        self.assertTrue(next(a["image"] for a in order["actors"] if a["id"] == "Sam").endswith("/call.webp"))
        rows = order["items"]
        task = rows[2]
        self.assertNotRegex(task["name"].lower(), r"sheep|ear\b|sail")
        step = script(task)
        board = step["puzzle"]
        slot, = board["slots"]
        self.assertEqual(slot["say"], "A sheep, please.")
        labels = audit.read("module/g_two_red_boxes.json")["storyTranslations"]
        for label in [slot["name"], slot["say"], board["hint"], *(e["name"] for e in board["options"])]:
            self.assertEqual(labels[label].keys(), audit.LANGS)
        for pair in itertools.permutations(board["options"]):
            self.assertEqual([x["image"].split("/")[-1] for x in pair if x["name"] == slot["answer"]], ["ear.webp"])
            self.assertEqual([x["image"].split("/")[-1] for x in pair if x["name"] != slot["answer"]], ["sail.webp"])
        self.assertEqual(step["onMiss"], script(rows[3])["id"])
        self.assertIn("sleep", rows[3]["name"])
        self.assertEqual(after_reply(rows, task)["actor"], "Nina")
        self.assertTrue(after_reply(rows, task)["image"].endswith("/ear.webp"))

    def test_get_the_toy_right_before_meeting_the_lamb(self):
        helmet = scene("s79", 5)
        self.assertTrue(helmet["bg"].endswith("/helmet.webp"))
        task = helmet["items"][3]
        self.assertEqual(task["replyActor"], "Tom")
        self.assertNotIn("words", script(task))
        forms = accepted(task)
        self.assertEqual(len(forms), len(task["actions"]))
        for line in ["What did Sam order?", "Which toy?", "Did you say a ship or a sheep?",
                     "Does Sam want a sheep or a ship?", "Can you repeat that?"]:
            self.assertIn(answer_key(line), forms)
        for line in ["A ship.", "A sheep.", "What was the address?"]:
            self.assertNotIn(answer_key(line), forms)
        farm = scene("s79", 6)
        rows = farm["items"]
        self.assertNotIn("/06.webp", json.dumps([farm["bg"], farm["actors"], rows[:4]]))
        self.assertTrue(rows[2]["bg"].endswith("/lamb.webp"))
        self.assertEqual(script(rows[2])["audio"]["effect"], "lamb.mp3")
        self.assertTrue(rows[4]["bg"].endswith("/06.webp"))
        self.assertEqual(script(rows[4])["audio"]["effect"], "sheep.mp3")


class MidnightShift(unittest.TestCase):
    def test_every_way_to_light_the_four_paths(self):
        chapter = scene("s80", 5)
        self.assertIn("lighting", chapter["requiredStoryFeatures"])
        rows = chapter["items"]
        task = rows[7]
        self.assertNotIn("replyActor", task)
        board = script(task)["puzzle"]
        self.assertEqual(board["kind"], "lighting")
        self.assertEqual((board["width"], board["height"]), (4, 4))
        paths = [(2, 3), (4, 5), (10, 11), (12, 13)]
        slots = sorted(set(range(16)) - set(board["walls"]))
        self.assertEqual(slots, sorted(itertools.chain(*paths)))
        valid = set()
        for selected in itertools.product([False, True], repeat=8):
            taps = tuple(itertools.compress(slots, selected))
            if light(board, taps) == (set(), False):
                valid.add(taps)
        self.assertEqual(valid, set(itertools.product(*paths)))
        self.assertIn(tuple(board["demo"]), valid)
        self.assertEqual(light(board, [2, 2]), (set(slots), False))
        self.assertEqual(script(task)["onMiss"], script(rows[8])["id"])
        self.assertEqual(script(task)["mistakes"]["hint"], board["hint"])
        self.assertFalse(script(task)["mistakes"]["penalty"])

    def test_the_bedtime_changes_with_the_speaker(self):
        self.assertEqual(list(sequence("g_moon_night_off")), ["choice", "words", "write", "lighting", "write"])
        self.assertTrue(lines("s80", 4)[3]["bg"].endswith("/dark.webp"))
        self.assertEqual(accepted(lines("s80", 3)[5]), {"you go to bed at midnight"})
        for chapter, number, good, bad in [(5, 3, "The Leaves!", "The Stars!"),
                                           (6, 8, "You should get up at sunrise.", "At midnight.")]:
            task = lines("s80", chapter)[number]
            self.assertEqual(task["replyActor"], "Bea")
            self.assertNotIn("words", script(task))
            self.assertIn(answer_key(good), accepted(task))
            self.assertNotIn(answer_key(bad), accepted(task))
        final = scene("s80", 6)
        rows = final["items"]
        self.assertTrue(final["bg"].endswith("/dark.webp"))
        self.assertTrue(rows[1]["bg"].endswith("/door.webp"))
        self.assertTrue(rows[2]["bg"].endswith("/06.webp"))
        self.assertTrue(rows[-1]["bg"].endswith("/bed.webp"))
        self.assertIn("upside down", rows[-1]["name"])
