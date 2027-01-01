"""Transfer across a map, road trip, switchboard, gate and lighthouse."""
import unittest

from test_story_actions import accepted, script
from test_story_genres import CITY, ESCAPE, HOTEL, ROAD, TIDE, after_reply, scenes
from story_transfer import inspect


def rows(key, chapter):
    return list(scenes(key))[chapter - 1][1]["items"]


class TransferSix(unittest.TestCase):
    def test_the_folded_plan_uses_the_three_earlier_verbs(self):
        archive = rows(CITY, 7)
        tab, task, retry, movement, tunnel = archive[7:12]
        self.assertIn("tab", tab["name"])
        self.assertFalse(task["actions"])
        self.assertNotIn("replyActor", task)
        step = script(task)
        self.assertEqual(step["onMiss"], script(retry)["id"])
        self.assertFalse(step["mistakes"]["penalty"])
        self.assertIn("louder", retry["name"])
        board = step["puzzle"]
        self.assertEqual(board["kind"], "common")
        self.assertEqual(board["demo"], [">up"])
        self.assertEqual(board["answers"], ["up"])
        self.assertEqual([s.replace("___", "up") for s in board["clues"]], [
            "Pick her up at the station.", "Look him up in the directory.",
            "Turn it up. I can barely hear it!"])
        self.assertNotRegex(task["name"].lower(), r"\bup\b")
        self.assertIn("Up it goes", movement["name"])
        self.assertIn("tunnel", tunnel["name"])

    def test_voice_skip_and_success_have_one_consequence_each(self):
        for key, chapter, actor, responder, cue, yes, no in [
            (ROAD, 3, "Alex", "Ned", "One block", "which way is it to the garage", "how far to the harbor"),
            (TIDE, 10, "Tom", "Pip", "Two!", "row ashore after two flashes", "row ashore after one flash")
        ]:
            scene = rows(key, chapter)
            task, = (r for r in scene if r["dialogType"] == "Talk")
            retry, model, outcome = scene[scene.index(task)+1:scene.index(task)+4]
            self.assertEqual(script(task)["onMiss"], script(retry)["id"])
            self.assertEqual(script(task)["mistakes"]["hintAfter"], 2)
            self.assertFalse(script(task)["mistakes"]["penalty"])
            self.assertIs(after_reply(scene, task), model)
            self.assertEqual(task["replyActor"], actor)
            self.assertEqual(model["actor"], actor)
            self.assertEqual(model["name"], script(task)["results"]["words"][0]["name"])
            self.assertEqual(model["translates"], script(task)["results"]["words"][0]["translates"])
            self.assertEqual({script(a)["next"] for a in task["actions"]}, {script(outcome)["id"]})
            self.assertEqual(outcome["actor"], responder)
            self.assertIn(cue, outcome["name"])
            self.assertIn(yes, accepted(task))
            self.assertNotIn(no, accepted(task))
            self.assertEqual(len(accepted(task)), len(task["actions"]))

    def test_desk_asks_for_the_right_detail(self):
        wake = accepted(rows(HOTEL, 4)[7])
        phone = accepted(rows(HOTEL, 12)[6])
        self.assertIn("what time should i schedule your wake-up call for", wake)
        self.assertIn("what time works for you", wake)
        self.assertIn("what number can i reach your sister at", phone)
        self.assertIn("what number should i call", phone)
        self.assertFalse(wake & phone)
        self.assertNotIn("what's your phone number", phone)

    def test_pumps_need_an_agent_but_gate_needs_a_side(self):
        pumps, gate = accepted(rows(ESCAPE, 6)[2]), accepted(rows(ESCAPE, 12)[1])
        self.assertIn("who were the pumps turned off by", pumps)
        self.assertIn("by whom were they shut down", pumps)
        self.assertNotIn("when were the pumps turned off", pumps)
        self.assertIn("the gate must be shut from the inside before the bridge can be lowered", gate)
        self.assertIn("before the bridge goes down the gate has to be closed from inside", gate)
        self.assertNotIn("the gate must be opened from inside", gate)

    def test_independent_replies_remain_on_every_route(self):
        for key in (CITY, ROAD, HOTEL, ESCAPE, TIDE):
            with self.subTest(story=key):
                self.assertEqual(inspect(key), dict(reply=True, phrase=True, ordered=True))
