"""Lost in America: the player records, edits and hears the selected podcast opener."""
import unittest

import check_story_translations as audit


KEY = "g_lost_in_america"


class RoadTrip(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.game = audit.read(f"module/{KEY}.json")
        cls.scenes = [audit.read(f"story/la/dlg/{activity['rUrl']}.json")
                      for chapter in cls.game["storyChapters"]
                      for activity in chapter["activities"]]

    def line(self, chapter, i):
        return self.scenes[chapter - 1]["items"][i - 1]

    def test_ask_before_recording(self):
        self.assertIn("Mind if I record you?", self.line(4, 8)["name"])
        guided = self.line(5, 10)
        self.assertEqual(guided["replyActor"], "Alex")
        self.assertEqual(" ".join(guided["story"]["words"]), "Can we get that story on tape?")
        self.assertEqual(self.line(5, 11)["story"]["id"], guided["story"]["onMiss"])
        self.assertIn("Sure.", self.line(5, 12)["name"])
        self.assertEqual(self.line(5, 13)["actor"], "Waffles")
        self.assertEqual(self.line(5, 13)["story"]["audio"]["effect"], "woof.mp3")
        task = self.line(10, 10)
        self.assertEqual((task["dialogType"], task["replyActor"], task["meta"]),
                         ("Write", "Alex", "sentenceCheck"))
        self.assertNotIn("words", task["story"])
        forms = {a["name"] for a in task["actions"] if a["isCorrect"]}
        self.assertEqual(len(forms), len(task["actions"]))
        self.assertTrue({"Mind if I record you?", "Can we record your story?",
                         "May I record it?", "Could we record that for our podcast?",
                         "Can I get that story on tape?", "Do you mind if we record you?"} <= forms)
        self.assertFalse(forms & {"We recorded your story.", "Can I post your story?",
                                  "Can I take your picture?", "What's your story?"})
        self.assertFalse(any(a in task["name"] for a in forms))
        self.assertEqual(self.line(10, 11)["story"]["id"], task["story"]["onMiss"])
        self.assertIn("Only if", self.line(10, 12)["name"])
        self.assertNotIn("audio", task["story"])
        self.assertEqual(self.line(10, 13)["story"]["audio"]["effect"], "record.mp3")
        self.assertIn("bear stays in", self.line(10, 13)["name"])

    def test_restore_three_interviews_before_recording_the_tenth(self):
        row = self.line(16, 4)
        self.assertFalse(row["actions"])
        self.assertNotIn("replyActor", row)
        self.assertEqual(row["bg"], "/story/la/bg/19.webp")
        step = row["story"]
        puzzle = step["puzzle"]
        self.assertEqual(puzzle["kind"], "voices")
        self.assertIn(puzzle["kind"], self.scenes[15]["requiredStoryFeatures"])
        self.assertEqual(step["mistakes"]["hint"], puzzle["hint"])
        self.assertEqual(self.line(16, 5)["story"], {"id": step["onMiss"]})
        self.assertEqual(self.line(16, 5)["bg"], row["bg"])
        self.assertIn("left the bear in", self.line(16, 6)["name"])
        options = {p["name"]: p["image"] for p in puzzle["options"]}
        self.assertEqual(options, {"Marty": self.line(10, 9)["image"],
                                   "Noah": self.line(4, 10)["image"],
                                   "June": self.line(14, 6)["image"]})
        ui = self.game["storyTranslations"]
        clue = {"Marty": "bear", "June": "horse", "Noah": "daughter"}
        self.assertCountEqual([slot["answer"] for slot in puzzle["slots"]], options.keys())
        for slot in puzzle["slots"]:
            self.assertIn(clue[slot["answer"]], slot["say"])
            for key in (slot["answer"], slot["name"], slot["say"], puzzle["hint"]):
                self.assertEqual(set(ui[key]), audit.LANGS)
        self.assertIn("Ask me.", self.line(16, 8)["name"])
        self.assertEqual(self.line(16, 9)["story"]["audio"]["effect"], "record.mp3")
        self.assertIn("Emma.", self.line(16, 11)["name"])
        self.assertIn("cut out the crying", self.line(16, 13)["name"])

    def test_both_openers_pay_off_after_the_toast(self):
        choice = self.line(13, 12)
        endings = self.scenes[-1]["items"]
        self.assertFalse(any(j["actions"] for j in endings))
        self.assertIn("seat taken", self.line(2, 12)["name"])
        self.assertIn("seat taken", self.line(18, 12)["name"])
        self.assertIn("Emma and Ben", self.line(18, 18)["name"])
        for action in choice["actions"]:
            self.assertEqual((action["score"], action["countsAsAnswer"]), (0, False))
            value = action["story"]["set"]["laOpener"]
            self.assertEqual(action["story"]["next"], value)
            selected, = [j for j in self.scenes[12]["items"] if j.get("story", {}).get("id") == value]
            self.assertEqual(selected["story"]["next"], "opening")
            visible = [j for j in endings
                       if j.get("story", {}).get("condition", {}).get("value", value) == value]
            cue, = [j for j in visible if j.get("story", {}).get("audio")]
            image, effect = {"subway": ("04.webp", "train.mp3"), "duet": ("09.webp", "woof.mp3")}[value]
            self.assertEqual(cue["image"], "/story/la/img/" + image)
            self.assertEqual(cue["story"]["audio"]["effect"], effect)
            self.assertEqual(cue["story"]["condition"]["variable"], "laOpener")
            self.assertEqual(cue["bg"], "/story/la/bg/20.webp")
            self.assertLess(visible.index(self.line(18, 18)), visible.index(cue))
            self.assertEqual(visible[-2]["name"], "France?")

    def test_assets_journal_and_hints(self):
        audit.check_story(KEY)
        self.assertEqual(self.game["minStoryEngine"], 5)
        self.assertEqual(len(self.scenes), 18)
        features = set()
        souvenirs = []
        for scene in self.scenes:
            features.update(scene["requiredStoryFeatures"])
            cast = {actor["id"] for actor in scene["actors"]}
            for j in scene["items"]:
                if j["actor"]:
                    self.assertIn(j["actor"], cast)
                if j["actions"]:
                    self.assertIn(j["replyActor"], cast)
                step = j.get("story", {})
                souvenirs.extend(entry["id"] for entry in step.get("journal", []))
                if step.get("mistakes"):
                    mistakes = step["mistakes"]
                    self.assertFalse(mistakes["penalty"])
                    self.assertEqual((mistakes["limit"], mistakes["hintAfter"]), (0, 2))
                    self.assertIn(mistakes["hint"], self.game["storyTranslations"])
                if "effect" in step.get("audio", {}):
                    path = audit.ROOT / "story/la/audio" / step["audio"]["effect"]
                    self.assertTrue(path.is_file())
        self.assertEqual(souvenirs, [f"laclue{i}" for i in range(1, 19)])
        self.assertEqual(features, set(self.game["requiredStoryFeatures"]))
