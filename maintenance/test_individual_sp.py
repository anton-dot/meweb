"""The Silent Planet. Protect the result until after the experiment."""
import unittest

import check_story_translations as audit
from story_actions import sequence
from test_story_actions import accepted, scene, script, lines
from test_story_genres import after_reply


KEY = "g_silent_planet"


class GlassForest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.module = audit.read("module/" + KEY + ".json")

    def test_silence_until_omar_taps(self):
        audit.check_story(KEY)
        self.assertEqual(list(sequence(KEY)), "choice odd words deduction write write".split())
        self.assertEqual(self.module["minStoryEngine"], 5)
        for n in (2, 3):
            data = scene("sp", n)
            self.assertIn("resume", data["requiredStoryFeatures"])
            self.assertNotIn("/story/sp/bg/03.webp", [a["image"] for a in data["actors"]])
        wheel = scene("sp", 3)
        self.assertEqual(wheel["bg"], "/story/sp/bg/omar.webp")
        self.assertEqual(self.module["storyChapters"][2]["bgimg"], wheel["bg"])
        rows = wheel["items"]
        self.assertFalse(any("image" in row for row in rows[:2]))
        self.assertEqual(rows[2]["image"], "/story/sp/bg/03.webp")
        for row, sound, minimum in [(rows[2], "wheel2.mp3", 1040), (rows[4], "wheel1.mp3", 550)]:
            self.assertEqual(script(row)["audio"]["effect"], sound)
            self.assertGreaterEqual(script(row)["audio"]["pauseMs"], minimum)
        scan = rows[4]["optionalCardEffects"]["enter"]
        self.assertLessEqual(scan["durationMs"] + scan["delayMs"], script(rows[4])["audio"]["pauseMs"])
        self.assertIn("blank", rows[-1]["name"])

    def test_an_observation_can_support_a_guess_without_proving_it(self):
        forest = lines("sp", 6)
        self.assertNotIn("Stop.", [r["name"] for r in forest[:6]])
        self.assertEqual(forest[5]["image"], "/story/sp/img/root.webp")
        self.assertNotIn("image", forest[6])
        self.assertNotIn("replyActor", forest[6])
        self.assertFalse(script(forest[6])["mistakes"]["penalty"])
        self.assertEqual(after_reply(forest, forest[6])["image"], "/story/sp/bg/06.webp")
        self.assertIn("seedling", forest[-2]["name"])
        self.assertIn("Meaning", forest[-1]["name"])
        self.assertIn("question mark", forest[-1]["name"])

    def test_wide_arch_only_after_the_forecast(self):
        rows = lines("sp", 7)
        before, predict = [x for x in rows if x["dialogType"] == "Write"]
        self.assertEqual((before["replyActor"], predict["replyActor"]), ("Omar", "Neve"))
        for task in (before, predict):
            self.assertEqual(task["meta"], "sentenceCheck")
            self.assertNotIn("words", script(task))
            self.assertEqual(len(accepted(task)), len(task["actions"]))
        self.assertIn("the branches have bent into an arch over the path", accepted(before))
        self.assertIn("if you unfold your side panels the arch should widen", accepted(predict))
        self.assertIn("the arch will get wider if you open your panels", accepted(predict))
        self.assertNotIn("the arch should get narrower", accepted(predict))
        open_row = after_reply(rows, predict)
        i = rows.index(open_row)
        self.assertTrue(all(r["image"] == "/story/sp/img/narrow.webp" for r in rows[:i]))
        self.assertEqual(open_row["image"], "/story/sp/img/wide.webp")
        self.assertIn("unfolds", open_row["name"])
        self.assertEqual(rows[i+1]["image"], rows[0]["image"])
        self.assertIn("folds them back", rows[i+1]["name"])
        for row in rows[i:i+2]:
            cue = row["optionalCardEffects"]["enter"]
            self.assertEqual((cue["target"], cue["type"]), ("item", "dissolve"))
            self.assertLess(cue["durationMs"], script(row)["audio"]["pauseMs"])
        self.assertTrue(all(not x["actions"] for x in rows[i:] + lines("sp", 8)))

    def test_wait_for_the_constellations(self):
        last = scene("sp", 8)
        threads = "/story/sp/bg/threads.webp"
        stars = "/story/sp/bg/08.webp"
        self.assertEqual(self.module["storyChapters"][-1]["bgimg"], threads)
        self.assertEqual(last["bg"], threads)
        rows = last["items"]
        self.assertEqual(rows[0]["image"], threads)
        self.assertEqual(script(rows[0])["effects"][0]["type"], "fireflies")
        self.assertEqual(rows[1]["image"], stars)
        self.assertIn("stars", rows[1]["name"])
        self.assertTrue(all(row.get("bg") == stars for row in rows[1:]))
        self.assertIn("locked the drill", rows[3]["name"])
        self.assertEqual(script(rows[3])["effects"], [])
        self.assertIn("front wheel", rows[-1]["name"])
        self.assertEqual(self.module["startMap"]["image"], "/story/sp/map.webp")
