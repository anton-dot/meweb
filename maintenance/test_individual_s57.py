"""One pearl on deck, three points of light and one last false lead."""
import json
import unittest

import check_story_translations as audit
from test_story_actions import accepted, lines, scene, script
from test_story_genres import after_reply, answer_key

KEY = "g_pearl_for_baba_darya"


class Harbor(unittest.TestCase):
    def test_the_chip_is_visible_before_the_lights_appear(self):
        audit.check_story(KEY)
        for i in range(1, 7):
            cast = {a["id"]: a["image"] for a in scene("s57", i)["actors"]}
            self.assertNotEqual(cast["Maryam"], cast["Hamad"])
        pearl = lines("s57", 3)
        self.assertTrue(pearl[0]["image"].endswith("/pearl.webp"))
        self.assertEqual(pearl[1]["image"], pearl[0]["image"])
        self.assertIn("little mark", pearl[1]["name"])
        self.assertNotIn("/pearl.webp", json.dumps([scene("s57", n) for n in (1, 2)]))
        fog = scene("s57", 5)
        self.assertTrue(fog["bg"].endswith("/fog.webp"))
        self.assertNotIn("/05.webp", json.dumps(fog["items"][:-2]))

    def test_reply_at_the_harbor_matches_the_chosen_signal_even_after_replay(self):
        call = lines("s57", 4)
        end = lines("s57", 6)
        signals = {script(row)["id"]: row for row in call if script(row).get("id") in ("steady", "quick")}
        for route in (None, "quick", "steady", "quick"):
            state = json.loads(json.dumps({"s57Signal": route} if route else {}))
            visible = [r for r in end if "condition" not in script(r)
                       or script(r)["condition"]["value"] == state.get("s57Signal")]
            self.assertEqual(sum("puzzle" in script(r) or bool(r.get("actions")) for r in visible), 1)
            greetings = [r for r in visible if r.get("image", "").endswith("/lantern.webp")]
            self.assertEqual(len(greetings), int(bool(route)))
            if route:
                cue = greetings[0]["optionalCardEffects"]["enter"]
                signal = signals[route]["optionalCardEffects"]["enter"]
                self.assertEqual(cue["target"], "item")
                for prop in ("type", "durationMs"):
                    self.assertEqual(cue[prop], signal[prop])
                self.assertEqual(cue.get("repeat", 1), signal["repeat"])
                self.assertLess(cue.get("repeat", 1) * cue["durationMs"],
                                script(greetings[0])["audio"]["pauseMs"])

    def test_a_different_object_requires_a_different_degree_of_certainty(self):
        end = lines("s57", 6)
        task, = (r for r in end if r.get("actions"))
        i = end.index(task)
        self.assertIn("swings", end[i-1]["name"])
        self.assertIn("disappears", end[i-1]["name"])
        self.assertTrue(end[i-2]["image"].endswith("/reflection.webp"))
        self.assertNotIn("image", task)
        self.assertNotIn("reflection", " ".join(r["name"] for r in end[:i+1]))
        self.assertNotIn("words", script(task))
        self.assertEqual((task["dialogType"], task["replyActor"]), ("Write", "Maryam"))
        replies = accepted(task)
        self.assertEqual(len(replies), len(task["actions"]))
        for line in ["It can't possibly be a pearl.", "It can't be a pearl.", "That cannot be a fifth pearl.", "That light can't be another pearl."]:
            self.assertIn(answer_key(line), replies)
        for line in ["It might be a pearl.", "It must be a pearl.", "It can't be.", "It can't be a lantern."]:
            self.assertNotIn(answer_key(line), replies)
        self.assertEqual(script(task)["onMiss"], script(end[i+1])["id"])
        self.assertIn("reflection", after_reply(end, task)["name"])
        self.assertIn("Baba Darya", end[-4]["name"])
        self.assertIn("shoe size", end[-1]["name"])
        self.assertEqual(script(task)["mistakes"]["hintAfter"], 2)
        hint = script(task)["mistakes"]["hint"]
        self.assertEqual(audit.read(f"module/{KEY}.json")["storyTranslations"][hint].keys(), audit.LANGS)
