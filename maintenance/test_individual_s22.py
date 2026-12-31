"""Dot's window seat pays off the comparison Sam chose four chapters earlier."""
import json
import unittest

from test_story_actions import lines, scene, script
from test_story_genres import after_reply


class CloudMemory(unittest.TestCase):
    def test_window_view_depends_only_on_sams_ungraded_answer(self):
        night = lines("s22", 2)
        question, = (r for r in night if any("set" in script(a) for a in r["actions"]))
        self.assertEqual(question["replyActor"], "Sam")
        by_id = {script(r)["id"]: i for i, r in enumerate(night) if "id" in script(r)}
        self.assertEqual({script(a)["next"] for a in question["actions"]}, {"bed", "islands"})
        end = lines("s22", 6)

        def visible(state):
            return [r for r in end if "condition" not in script(r) or
                    state.get(script(r)["condition"]["variable"]) == script(r)["condition"]["value"]]

        self.assertEqual(visible({})[-1], end[-1])
        self.assertFalse(any("condition" in script(r) for r in visible({})))
        for a in question["actions"]:
            self.assertEqual((a["isCorrect"], a["score"], a["countsAsAnswer"]), (True, 0, False))
            saved = json.loads(json.dumps(script(a)["set"]))
            place = saved["s22Clouds"]
            self.assertEqual(script(a)["next"], place)
            index = by_id[place]
            reaction = night[index]
            self.assertEqual(reaction["actor"], "Dot")
            self.assertEqual(by_id.get(script(reaction).get("next"), index + 1), by_id["nextTime"])
            found, = (r for r in visible(saved) if "condition" in script(r))
            self.assertEqual(script(found)["condition"]["operator"], "==")
            self.assertTrue(found["image"].endswith(f"/{place}.webp"))
            self.assertIn("blanket" if place == "bed" else "islands", found["name"])
            self.assertIn("window seat", visible(saved)[-1]["name"])

    def test_silence_and_the_distress_call_survive_either_choice(self):
        silent = lines("s22", 3)[-1]
        boots, wake, *rest = lines("s22", 4)
        self.assertTrue(silent["image"].endswith("/dot.webp"))
        self.assertTrue(scene("s22", 4)["bg"].endswith("/boots.webp"))
        self.assertIn("boots", boots["name"])
        self.assertNotIn("effect", script(boots)["audio"])
        self.assertIn("fifth evening", wake["name"])
        self.assertEqual(script(wake)["audio"]["effect"], "switch.mp3")
        call, = (r for r in rest if r["dialogType"] == "Write")
        self.assertNotIn("condition", script(call))
        self.assertIn("Message sent", after_reply(rest, call)["name"])
        pickup = lines("s22", 5)
        self.assertIn("One person", pickup[-2]["name"])
        self.assertIn("One person", pickup[-1]["name"])
        self.assertEqual(script(pickup[0])["audio"]["effect"], "static.mp3")
        self.assertEqual(script(lines("s22", 6)[0])["audio"]["effect"], "belt.mp3")
