"""Read both routes of the Modal Kingdom, including Pip's disputed notes."""
import re
import unittest

import check_story_translations as audit
from story_actions import sequence


KEY = "g_modal_kingdom"


def norm(name):
    return re.sub(r"[,?!.]", "", name.lower().replace("’", "'"))


class ModalKingdom(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.module = audit.read(f"module/{KEY}.json")
        cls.scenes = {n: audit.read("story/mk/dlg/" + activity["rUrl"] + ".json")
                      for n, chapter in enumerate(cls.module["storyChapters"], 1)
                      for activity in chapter["activities"]}
        cls.rows = {n: scene["items"] for n, scene in cls.scenes.items()}

    def test_every_chapter_keeps_its_contract_and_assets(self):
        audit.check_story(KEY)
        self.assertEqual(self.module["minStoryEngine"], 5)
        self.assertEqual(len(self.scenes), 15)
        features = set()
        for n, scene in self.scenes.items():
            self.assertEqual(scene["minStoryEngine"], 5)
            self.assertIn("resume", scene["requiredStoryFeatures"])
            self.assertEqual("sort" in scene["requiredStoryFeatures"], n == 10)
            features.update(scene["requiredStoryFeatures"])
            cast = {a["id"] for a in scene["actors"]}
            assets = {scene["bg"], *(a["image"] for a in scene["actors"])}
            for row in scene["items"]:
                if row["actor"]:
                    self.assertIn(row["actor"], cast)
                if row["actions"]:
                    self.assertIn(row["replyActor"], cast)
                else:
                    self.assertNotIn("replyActor", row)
                for key in ("image", "bg"):
                    if row.get(key):
                        assets.add(row[key])
                for effect in row.get("optionalCardEffects", {}).values():
                    if effect.get("target") == "item":
                        self.assertTrue(row["image"])
                for note in row.get("story", {}).get("journal", []):
                    self.assertIn(note["text"], self.module["storyTranslations"])
            for asset in assets:
                self.assertTrue((audit.ROOT / asset.lstrip("/")).is_file(), asset)
        self.assertEqual(set(self.module["requiredStoryFeatures"]), features)
        self.assertEqual(list(sequence(KEY)), [
            "choice", "words", "write", "choice", "decision", "choice",
            "sort", "choice", "write", "rule"])

    def test_record_an_observation_without_turning_it_into_law(self):
        rows = self.rows[10]
        task = rows[5]
        self.assertEqual(task["actor"], "Pip")
        self.assertNotIn("replyActor", task)
        self.assertIn("must be exhausted", rows[3]["name"])
        self.assertIn("must stay awake", rows[4]["name"])
        self.assertIn("may open the gates", self.rows[9][9]["name"])
        step = task["story"]
        puzzle = step["puzzle"]
        self.assertEqual(puzzle["kind"], "sort")
        by_sentence = {slot["name"]: slot["answer"] for slot in puzzle["slots"]}
        self.assertEqual(by_sentence, {"You must be exhausted.": "A conclusion",
                                       "Only the king may open the gates.": "Permission",
                                       "I must stay awake until the river is safe.": "A duty"})
        self.assertEqual(set(by_sentence.values()), set(puzzle["options"]))
        self.assertEqual(set(by_sentence), set(step["onMiss"]))
        self.assertEqual(puzzle["hint"], step["mistakes"]["hint"])
        self.assertEqual(step["mistakes"]["hintAfter"], 2)
        reactions = {r["story"]["id"]: r["name"] for r in rows[6:9]}
        self.assertEqual(set(step["onMiss"].values()), set(reactions))
        self.assertIn("tired", reactions[step["onMiss"]["You must be exhausted."]])
        self.assertIn("bed", reactions[step["onMiss"]["I must stay awake until the river is safe."]])
        self.assertIn("who can", reactions[step["onMiss"]["Only the king may open the gates."]])
        for label in [*by_sentence, *puzzle["options"], puzzle["hint"]]:
            self.assertEqual(set(self.module["storyTranslations"][label]), audit.LANGS)
            self.assertNotIn(label, task["name"])
        self.assertIn("crime", rows[9]["name"])
        self.assertIn("swan", self.rows[12][7]["name"])

    def test_both_whistle_routes_reach_the_same_order(self):
        choice = self.rows[7][8]
        self.assertEqual(len(choice["actions"]), 2)
        for action in choice["actions"]:
            self.assertFalse(action["countsAsAnswer"])
            route = action["story"]["set"]["mkWhistle"]
            with self.subTest(route=route):
                found = []
                for chapter in (8, 14):
                    callbacks = [r for r in self.rows[chapter] if
                                 r.get("story", {}).get("condition", {}).get("value") == route]
                    self.assertEqual(len(callbacks), 1)
                    line = callbacks[0]
                    found.append(line["name"])
                    if route == "signal":
                        self.assertEqual(line["optionalCardEffects"]["enter"]["repeat"], 2)
                    else:
                        self.assertEqual(line["image"], self.rows[7][2]["image"])
                self.assertIn("signal" if route == "signal" else "teeth", found[1])
        task = self.rows[14][20]
        self.assertEqual(task["replyActor"], "Oliver")
        self.assertEqual(task["dialogType"], "Write")
        self.assertNotIn("condition", task["story"])
        self.assertNotRegex(task["name"].lower(), r"\b(must|open|captain)\b")
        answers = {norm(a["name"]) for a in task["actions"] if a["isCorrect"]}
        self.assertEqual(len(answers), len(task["actions"]))
        self.assertTrue({"the captain must open the gates", "captain mira open the gates now",
                         "open the floodgates captain", "captain you have to open the gates",
                         "the captain must open the gates if the water is at or above the red mark"}
                        <= answers)
        self.assertFalse({"the captain may open the gates", "the king must open the gates",
                          "the captain must close the gates", "you may open the gates"} & answers)
        self.assertEqual(task["story"]["mistakes"]["hintAfter"], 2)
        law, retry, decision = self.rows[15][7:10]
        rule = law["story"]["puzzle"]
        self.assertEqual(rule["kind"], "rule")
        self.assertCountEqual(rule["options"], ["may", "must", "must not"])
        self.assertEqual(rule["slots"], [{"name": "The deputy ___ take over.", "answer": "must"}])
        self.assertIn("And if I can't?", self.rows[15][6]["name"])
        self.assertEqual(retry["story"]["id"], law["story"]["onMiss"])
        self.assertIn("Seven people", retry["name"])
        self.assertIn("deputy must take over", decision["name"])
        self.assertEqual(self.rows[15][12]["optionalCardEffects"]["enter"]["type"], "ink")
        self.assertTrue(self.rows[15][14]["bg"].endswith("/16.webp"))
        self.assertEqual(self.rows[15][-1]["name"], "Then I'll stay.")


if __name__ == "__main__":
    unittest.main()
