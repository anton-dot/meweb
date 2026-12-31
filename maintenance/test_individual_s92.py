"""A paper crown, the queen's crown and one last jump."""
import json
import unittest

import check_story_translations as audit
from story_actions import sequence
from test_story_actions import accepted, scene, script
from test_story_genres import after_reply, answer_key


class FrogCrown(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.scenes = [scene("s92", n) for n in range(1, 7)]
        cls.rows = [d["items"] for d in cls.scenes]
        cls.game = audit.read("module/g_frog_crown.json")

    def test_any_crown_then_a_known_object_in_the_mirror(self):
        _, cape, mirror, trial, _, _ = self.rows
        self.assertEqual(cape[1]["name"], "Can I try a jump?")
        self.assertIn("bring me a crown", cape[4]["name"])
        self.assertEqual(accepted(cape[5]), {"no any crown that fits flora"})
        self.assertIn("a real one", after_reply(cape, cape[5])["name"])
        self.assertEqual(mirror[1]["actor"], "FloraGold")
        self.assertIn("necklace", mirror[1]["name"])
        self.assertEqual(mirror[2]["actor"], "TomProud")
        self.assertEqual(mirror[3]["actor"], "NellShock")
        self.assertIn("red stone", mirror[3]["name"])
        self.assertEqual(mirror[3]["optionalCardEffects"]["enter"]["type"], "shine")
        self.assertIn("that stone", mirror[4]["name"])
        self.assertIn("cushion", mirror[5]["name"])
        self.assertIn("wasn't using it", mirror[-1]["name"])
        self.assertEqual(trial[0]["actor"], "FloraGold")
        self.assertIn("stack of paper crowns", trial[1]["name"])
        self.assertTrue(trial[1]["bg"].endswith("/stack.webp"))
        self.assertEqual(" ".join(script(trial[3])["words"]), "Please give Flora a paper crown.")
        self.assertEqual(script(after_reply(trial, trial[3]))["audio"]["effect"], "rustle.mp3")
        self.assertEqual(trial[6]["actor"], "FloraPaper")
        self.assertIn("a stage crown", trial[7]["name"])
        self.assertIn("next to the queen's crown", trial[7]["name"])

    def test_distinctive_stone_can_take_either_article(self):
        bell = self.rows[4]
        self.assertIn("the stage crown", bell[2]["name"])
        ask = bell[3]
        self.assertEqual((ask["replyActor"], ask["dialogType"], ask["meta"]), ("Nell", "Write", "sentenceCheck"))
        self.assertNotIn("words", script(ask))
        self.assertNotIn("article", ask["name"])
        self.assertNotIn("red", " ".join(r["name"] for r in bell[:5]))
        self.assertNotIn("/05.webp", json.dumps([self.rows[3], bell[:5]]))
        answers = accepted(ask)
        self.assertEqual(len(answers), len(ask["actions"]))
        self.assertTrue(answers.isdisjoint(answer_key(r["name"]) for rows in self.rows[:4] + [bell[:4]]
                                          for r in rows))
        for a in answers:
            self.assertRegex(a, r"\bthe crown with (?:a|the) red (?:stone|gem|jewel)\b")
            self.assertIn(a.replace("with the red", "with a red"), answers)
            self.assertIn(a.replace("with a red", "with the red"), answers)
        for request in ("Tom, return the crown with a red stone.", "Can you put the crown with the red gem back?",
                        "Could you please return the crown with a red jewel?",
                        "Could you take the crown with the red stone back, please?",
                        "Give the crown with a red stone back to the queen."):
            self.assertIn(answer_key(request), answers)
        for request in ("Return a crown with the red stone.", "Return the crown.", "Return a paper crown.",
                        "Return the crown with the blue gem.", "Take the crown with a blue stone back."):
            self.assertNotIn(answer_key(request), answers)

    def test_confirm_by_pointing_only_after_the_request(self):
        rows = self.rows[4]
        self.assertIn("mirror", rows[4]["name"])
        self.assertEqual(after_reply(rows, rows[3]), rows[5])
        board = rows[5]
        self.assertIn("Point", board["name"])
        self.assertNotIn("replyActor", board)
        self.assertTrue(board["bg"].endswith("/05.webp"))
        step = script(board)
        self.assertEqual(step["puzzle"]["answer"], "Red stone")
        self.assertEqual(step["onMiss"], {"Blue stone": script(rows[6])["id"], "Paper crown": script(rows[7])["id"]})
        self.assertIn("Blue glass", rows[6]["name"])
        self.assertIn("paper crown", rows[7]["name"])
        self.assertTrue(rows[8]["bg"].endswith("/cushion.webp"))
        self.assertEqual(script(rows[8])["audio"]["effect"], "velvet.mp3")

    def test_the_queen_waits_until_tom_panics_then_joins_the_show(self):
        end = self.rows[5]
        self.assertEqual([r["bg"].split("/")[-1] for r in end if "bg" in r],
                         ["seated.webp", "leap.webp", "whisper.webp", "06.webp",
                          "secret.webp", "velvet.webp", "encore.webp"])
        self.assertEqual(end[0]["optionalCardEffects"]["enter"]["type"], "curtain")
        self.assertEqual(script(end[1])["audio"]["effect"], "applause.mp3")
        self.assertEqual([r["actor"] for r in end[2:6]], ["QueenStern", "TomAlarm", "Queen", "FloraPaper"])
        self.assertIn("another one like it", end[4]["name"])
        self.assertIn("can you jump", end[5]["name"])
        self.assertIn("the crown with the red stone", end[6]["name"])
        self.assertEqual(script(end[6])["audio"]["effect"], "velvet.mp3")
        self.assertEqual(end[7]["name"], "Two queens. Two paper crowns. One big jump!")
        self.assertEqual(end[7]["optionalCardEffects"]["enter"]["type"], "float")
        self.assertEqual(script(end[7])["audio"]["effect"], "rustle.mp3")

    def test_translated_replies_and_voices(self):
        audit.check_story("g_frog_crown")
        self.assertEqual(list(sequence("g_frog_crown")), ["choice", "words", "write", "identify"])
        labels = self.game["storyTranslations"]
        voices = {}
        for scene_data, info in zip(self.scenes, self.game["storyChapters"]):
            self.assertEqual(scene_data["bg"], info["bgimg"])
            self.assertIn("resume", scene_data["requiredStoryFeatures"])
            cast = {a["id"]: a for a in scene_data["actors"]}
            for key, a in cast.items():
                self.assertEqual(labels[key], labels[a["name"]])
                self.assertEqual(voices.setdefault(a["name"], a["voice"]), a["voice"])
                self.assertTrue((audit.ROOT / a["image"][1:]).is_file())
            for i, r in enumerate(scene_data["items"]):
                if r["actor"]:
                    self.assertIn(r["actor"], cast)
                if r.get("bg"):
                    self.assertTrue((audit.ROOT / r["bg"][1:]).is_file())
                if not r["actions"]:
                    self.assertNotIn("replyActor", r)
                    continue
                self.assertEqual(r["replyActor"], "Nell")
                self.assertEqual(script(r)["onMiss"], script(scene_data["items"][i + 1])["id"])
                help_info = script(r)["mistakes"]
                self.assertFalse(help_info["penalty"])
                self.assertEqual(help_info["hintAfter"], 2)
                model, = script(r)["results"]["words"]
                self.assertEqual(help_info["hint"], "✓ " + model["name"])
                for translation in model["translates"]:
                    self.assertEqual(labels[help_info["hint"]][translation["lang"][:2]],
                                     help_info["hint"] + " · " + translation["name"])


if __name__ == "__main__":
    unittest.main()
