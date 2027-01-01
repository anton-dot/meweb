"""The Memory Thief. Separate what the negative shows from what Nico infers."""
import unittest

import check_story_translations as audit
from story_actions import sequence
from test_story_genres import answer_key

KEY = "g_memory_thief"


class MemoryThief(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.module = audit.read(f"module/{KEY}.json")
        cls.scenes = {n: audit.read(f"story/mt/dlg/{activity['rUrl']}.json")
                      for n, chapter in enumerate(cls.module["storyChapters"], 1)
                      for activity in chapter["activities"]}
        cls.rows = {n: scene["items"] for n, scene in cls.scenes.items()}

    def test_cast_does_not_show_nicos_print_before_it_develops(self):
        audit.check_story(KEY)
        self.assertEqual(self.module["minStoryEngine"], 5)
        self.assertEqual([len(rows) for rows in self.rows.values()], [8, 8, 6, 8, 5, 13, 7, 5])
        features = set()
        for n, scene in self.scenes.items():
            self.assertEqual(scene["minStoryEngine"], 5)
            self.assertIn("resume", scene["requiredStoryFeatures"])
            features.update(scene["requiredStoryFeatures"])
            cast = {a["id"]: a for a in scene["actors"]}
            self.assertEqual("Dad" in cast, n == 8)
            for name in ("Adela", "Nico"):
                image = cast[name]["image"]
                self.assertTrue(image.startswith("/story/mt/npc/"))
                self.assertGreater((audit.ROOT / image.lstrip("/")).stat().st_size, 0)
            self.assertNotEqual(cast["Adela"]["isRight"], cast["Nico"]["isRight"])
            for row in scene["items"]:
                if row["actor"]:
                    self.assertIn(row["actor"], cast)
                if row["actions"]:
                    self.assertEqual(row["replyActor"], "Nico")
                else:
                    self.assertNotIn("replyActor", row)
        self.assertEqual(features, set(self.module["requiredStoryFeatures"]))
        first = self.rows[1]
        self.assertTrue(all(r.get("image") != "/story/mt/bg/02.webp" for r in first[:-1]))
        self.assertIn("wind", first[-2]["name"])
        self.assertEqual(first[-1]["image"], "/story/mt/bg/02.webp")
        self.assertIn("smile", self.rows[2][5]["name"])

    def test_two_levels_of_support_and_an_independent_guess(self):
        self.assertEqual(list(sequence(KEY)), ["choice", "words", "search", "write"])
        self.assertIn("might have", self.rows[1][5]["name"])
        recognition = self.rows[2][3]["actions"]
        self.assertEqual({a["isCorrect"] for a in recognition}, {True, False})
        self.assertIn("might", next(a["name"] for a in recognition if a["isCorrect"]))
        self.assertIn("might have been", " ".join(self.rows[4][3]["story"]["words"]))
        self.assertIn("room for two", self.rows[5][3]["name"])
        rows = self.rows[6]
        self.assertIn("front of the saddle", rows[7]["name"])
        prompt, retry = rows[8:10]
        self.assertEqual(prompt["dialogType"], "Write")
        self.assertEqual(prompt["meta"], "sentenceCheck")
        self.assertNotIn("words", prompt["story"])
        self.assertEqual(prompt["story"]["onMiss"], retry["story"]["id"])
        self.assertTrue(all("behind" not in r["name"].lower() for r in rows[:9]))
        self.assertNotIn("позади", prompt["translates"][0]["name"])
        self.assertIn("guess", prompt["name"])
        accepted = {answer_key(a["name"]) for a in prompt["actions"] if a["isCorrect"]}
        self.assertEqual(len(accepted), len(prompt["actions"]))
        self.assertTrue({"you might've been sitting behind me", "maybe you sat behind me",
                         "maybe you were behind me", "you might have been behind me",
                         "mom i think you were sitting behind me",
                         "could you have been sitting behind me"} <= accepted)
        self.assertFalse({"you must have been sitting behind me", "you sat behind me",
                          "you might have been standing behind me",
                          "maybe you sat in front of me"} & accepted)

    def test_search_keeps_the_same_evidence_on_retry(self):
        self.assertEqual(self.rows[3][2]["image"], "/story/mt/bg/03.webp")
        rows = self.rows[6]
        task = rows[3]
        self.assertNotIn("ring", task["name"])
        self.assertNotIn("hand", task["name"])
        rule = task["story"]
        board = rule["search"]
        self.assertEqual(board["targets"], ["ring"])
        self.assertEqual(board["image"], "/story/mt/img/negative.webp")
        self.assertEqual([r["story"]["id"] for r in rows[4:6]],
                         [rule["onMiss"]["shirt"], rule["onMiss"]["*"]])
        for j in (2, 4, 5, 6, 7):
            self.assertEqual(rows[j]["image"], board["image"])

        def hits(x, y):
            return [r["id"] for r in board["spots"]
                    if r["x"] <= x < r["x"] + r["w"] and r["y"] <= y < r["y"] + r["h"]]

        self.assertEqual(hits(516, 378), ["ring"])
        self.assertEqual(hits(485, 486), ["shirt"])
        self.assertEqual(hits(435, 171), ["child"])
        self.assertNotIn("ring", hits(639, 395))
        self.assertFalse(rule["mistakes"]["penalty"])

    def test_the_two_tears_and_dads_voice(self):
        self.assertIn("a week earlier", self.rows[6][1]["name"])
        self.assertIn("another frame", self.rows[6][11]["name"])
        self.assertIn("face down", self.rows[6][12]["name"])
        prints = self.rows[7]
        self.assertIn("voice", prints[1]["name"])
        self.assertIn("wind", prints[4]["name"])
        sounds = [r["story"]["audio"] for r in prints if "audio" in r.get("story", {})]
        self.assertEqual([cue["effect"] for cue in sounds], ["tear.mp3", "oldprint.mp3"])
        self.assertEqual(prints[-1]["image"], "/story/mt/img/lastprint.webp")
        finale = self.scenes[8]
        voices = {actor["id"]: actor["voice"] for actor in finale["actors"]}
        self.assertNotEqual(voices["Nico"], voices["Dad"])
        self.assertEqual(set(self.module["storyTranslations"]["Dad"]), audit.LANGS)
        self.assertTrue(all(r["image"] == finale["bg"] for r in finale["items"]))
        dad, nico, adela = finale["items"][-3:]
        self.assertEqual([dad["actor"], nico["actor"], adela["actor"]], ["Dad", "Nico", "Adela"])
        self.assertIn("banana", dad["name"])
        self.assertIn("Adela", dad["name"])
        self.assertIn("my name", adela["name"])
        for text in dad["translates"]:
            language = text["lang"].split("-")[0]
            self.assertIn(self.module["storyTranslations"]["Adela"][language], text["name"])


if __name__ == "__main__":
    unittest.main()
