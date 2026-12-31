"""Story checks for the two rescue decisions and both archive routes on IF."""
import unittest

import check_story_translations as audit
from test_story_genres import ISLAND, after_reply, answer_key, scenes


class IslandOfIf(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.module = audit.read(f"module/{ISLAND}.json")
        cls.chapters = dict(enumerate((s for _, s in scenes(ISLAND)), 1))

    def rows(self, n):
        return self.chapters[n]["items"]

    def test_fifteen_chapters_and_two_supported_replies(self):
        chapters = self.module["storyChapters"]
        self.assertEqual([a["rUrl"] for c in chapters for a in c["activities"]],
                         [f"{i:02}-scene" for i in range(1, 16)])
        self.assertEqual(self.module["minStoryEngine"], 5)
        used = set().union(*(s["requiredStoryFeatures"] for s in self.chapters.values()))
        self.assertEqual(set(self.module["requiredStoryFeatures"]), used)
        self.assertTrue({"sentence", "write", "talk", "memory", "journal"} <= used)
        audit.check_story(ISLAND)
        for n, role, model, response in [
            (4, "Maya", "If I clip on, will you hold the other end?", "I've got it. Go ahead."),
            (10, "Alex", "If you hadn't called, I would have made the same mistake.",
             "I wish I could’ve warned you, too."),
        ]:
            rows = self.rows(n)
            task, = [r for r in rows if r["actions"]]
            self.assertEqual(task["replyActor"], role)
            self.assertEqual(task["story"]["words"], model.split())
            self.assertEqual(task["actions"][0]["name"], model)
            self.assertEqual(after_reply(rows, task)["name"], response)
            hint = task["story"]["mistakes"]["hint"]
            self.assertNotIn(model, hint)
            self.assertEqual(set(self.module["storyTranslations"][hint]), audit.LANGS)
        self.assertEqual(self.rows(4)[8]["image"], "/story/if/img/04.webp")

    def test_warnings_change_what_pip_and_emma_do(self):
        option, = [a for a in self.rows(3)[12]["actions"] if a["isCorrect"]]
        self.assertEqual(option["name"], "If I pull it, the gate will open and the lights will go out.")
        self.assertEqual(self.rows(6)[2]["dialogType"], "Write")
        self.assertIn("door stays shut", after_reply(self.rows(6), self.rows(6)[2])["name"])
        self.assertIn("roof hatch", self.rows(6)[6]["name"])
        self.assertIn("dry", self.rows(6)[7]["name"])
        self.assertEqual(self.rows(13)[7]["replyActor"], "Professor Vale")
        rows = self.rows(14)
        self.assertIn("Maya", rows[10]["name"])
        self.assertEqual(rows[10]["image"], "/story/if/img/01.webp")
        task, = [r for r in rows if r["dialogType"] == "Talk"]
        self.assertEqual((task["actor"], task["replyActor"]), ("", "Alex"))
        self.assertIn(task["replyActor"], {a["id"] for a in self.chapters[14]["actors"]})
        self.assertIn("Maya", task["name"])
        self.assertNotIn("words", task["story"])
        self.assertEqual(task["story"]["onMiss"], rows[13]["story"]["id"])
        self.assertEqual(rows[13]["actor"], "Emma")
        model = after_reply(rows, task)
        self.assertEqual(model["name"], task["story"]["results"]["words"][0]["name"])
        self.assertEqual(model["actor"], "Alex")
        self.assertEqual({a["story"]["next"] for a in task["actions"]}, {"rightDoor"})
        self.assertEqual(rows[15]["story"]["id"], "rightDoor")
        self.assertEqual(rows[15]["name"], "Right door, then.")
        self.assertFalse(any(r.get("actions") for r in self.rows(15)))

    def test_free_reply_preserves_condition_and_consequence(self):
        rows = self.rows(14)
        task = rows[12]
        answers = {answer_key(a["name"]) for a in task["actions"] if a["isCorrect"]}
        self.assertEqual(len(answers), len(task["actions"]))
        self.assertTrue(all("maya" in a for a in answers))
        self.assertTrue(all("if" in a.split() for a in answers))
        self.assertFalse(any(a in answer_key(r["name"]) for a in answers for r in rows[:13]))
        for text in [
            "If we stay, Maya loses us.", "Maya’ll lose us if we stay here.",
            "Maya will lose us both if we stay.", "If we stayed here, Maya would lose us.",
            "If we stay here, Maya won't see us again.", "If we don't leave, Maya will lose us.",
            "If we go through the left door, Maya will lose us.", "If we stay, we'll lose Maya.",
            "If we stay with Mom and Dad, Maya will lose us.", "If we stay, Maya loses us forever.",
        ]:
            self.assertIn(answer_key(text), answers, text)
        for text in ["Maya.", "If we stay.", "Maya will lose us.", "If we leave, Maya loses us.",
                     "If we stay, Maya won't lose us.", "If we stay, we will all be together.",
                     "If we will stay, Maya will lose us.", "If we stay, she loses us."]:
            self.assertNotIn(answer_key(text), answers, text)
        mistakes = task["story"]["mistakes"]
        self.assertEqual((mistakes["hintAfter"], mistakes["simplifyAfter"]), (2, 0))
        self.assertFalse(mistakes["penalty"])
        model, = task["story"]["results"]["words"]
        self.assertEqual(mistakes["hint"], "✓ " + model["name"])
        self.assertIn(answer_key(model["name"]), answers)
        labels = self.module["storyTranslations"][mistakes["hint"]]
        for t in model["translates"]:
            self.assertEqual(labels[audit.locale(t["lang"])], mistakes["hint"] + " · " + t["name"])

    def test_turned_model_repeated_whistle_and_new_recording(self):
        city = self.rows(9)
        back = city[14]["image"]
        self.assertEqual(city[9]["image"], "/story/if/img/09.webp")
        self.assertNotIn(back, [item.get("image") for item in city[:14]])
        self.assertNotIn(back, [c["bgimg"] for c in self.module["storyChapters"]])
        self.assertTrue((audit.ROOT / back.lstrip("/")).is_file())
        turn = city[14]["optionalCardEffects"]["enter"]
        self.assertEqual((turn["target"], turn["type"]), ("item", "flip"))
        self.assertIn("turns the model over", city[14]["name"])
        whistle = self.rows(11)[15]["story"]["audio"]
        self.assertEqual(whistle, self.rows(12)[13]["story"]["audio"])
        self.assertEqual(whistle["effect"], "kettle.mp3")
        self.assertTrue((audit.ROOT / "story/if/audio" / whistle["effect"]).is_file())
        door = self.rows(14)
        tape = door[17]["story"]["condition"]
        self.assertEqual(tape, {"variable": "ifTape", "operator": "==", "value": "mom"})
        self.assertIn("Lights out", door[17]["name"])
        ending = self.rows(15)
        self.assertEqual(ending[14]["optionalEffects"][0]["type"], "night")
        self.assertEqual(ending[15]["optionalEffects"], [])
        self.assertEqual(ending[18]["image"], ending[19]["image"])
        press = ending[19]["optionalCardEffects"]["enter"]
        self.assertEqual((press["target"], press["type"]), ("item", "pulse"))
        self.assertIn("doesn't repeat", ending[-1]["name"])
        self.assertFalse(any("audio" in r.get("story", {}) for r in ending))


if __name__ == "__main__":
    unittest.main()
