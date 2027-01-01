"""The Rolling Bun keeps its original map and has a playable plain-dialog path."""
import unittest

import check_story_translations as audit
from test_story_genres import answer_key


def right(row):
    return [a["name"] for a in row["actions"] if a["isCorrect"]]


class RollingBun(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.game = audit.read("module/g_rb_a1.json")
        cls.paths = [a["rUrl"] for c in cls.game["cats"] for a in c["activities"]]
        cls.scenes = [audit.read(f"story/rb/dlg/{path}.json") for path in cls.paths]

    def line(self, chapter, index):
        return self.scenes[chapter - 1]["items"][index - 1]

    def test_original_map_and_plain_route(self):
        self.assertEqual(self.paths, [
            "rb-a1-01-hello-world", "rb-a1-02-run-away", "rb-a1-03-meet-rabbit",
            "rb-a1-04-meet-wolf", "rb-a1-05-meet-bear", "rb-a1-06-meet-fox",
            "rb-a1-07-ending", "rb-a1-08-back-to-family"])
        self.assertEqual([p["name"] for p in self.game["startMap"]["points"]],
                         [str(i) for i in range(8)])
        self.assertEqual([len(s["items"]) for s in self.scenes], [15, 16, 14, 13, 16, 11, 10, 16])
        for obj in [self.game, *self.scenes]:
            self.assertNotIn("minStoryEngine", obj)
            self.assertNotIn("requiredStoryFeatures", obj)
            self.assertNotIn("storyChapters", obj)
        assets = {self.game["apath"], self.game["startMap"]["image"]}
        seen = []
        for scene in self.scenes:
            cast = {p["id"]: p["image"] for p in scene["actors"]}
            assets.update(cast.values())
            assets.add(scene["bg"])
            choices = 0
            for row in scene["items"]:
                self.assertIn(row["dialogType"], ("Normal", "Write", "Talk"))
                if row is self.line(1, 13):
                    self.assertEqual(row["story"]["words"], ["My", "name", "is", "Bun."])
                    self.assertEqual(row["fallback"]["actions"], row["actions"])
                    self.assertEqual(row["story"]["mistakes"]["hintAfter"], 2)
                elif row is self.line(2, 16) or row is self.line(7, 8):
                    self.assertEqual(set(row["story"]), {"audio"})
                    self.assertFalse(row["actions"])
                else:
                    self.assertFalse(set(row.get("story", {})) - {"mistakes"})
                if row["actor"]:
                    self.assertIn(row["actor"], cast)
                if row.get("bg"):
                    assets.add(row["bg"])
                if not row["actions"]:
                    self.assertNotIn("replyActor", row)
                    continue
                choices += 1
                self.assertIn(row["replyActor"], cast)
                self.assertTrue(right(row))
                self.assertEqual(len(right(row)), len(set(right(row))))
                if row["dialogType"] == "Normal":
                    self.assertEqual(len(right(row)), 1)
                else:
                    self.assertEqual(len(right(row)), len(row["actions"]))
                for action in row["actions"]:
                    self.assertEqual(action["score"], int(action["isCorrect"]))
                    self.assertNotIn("story", action)
            seen.append(choices)
        self.assertEqual(seen, [2, 1, 2, 2, 2, 1, 1, 1])
        for path in assets:
            self.assertTrue((audit.ROOT / path.lstrip("/")).is_file(), path)

    def test_names_move_from_a_model_to_two_speakers(self):
        self.assertEqual(right(self.line(1, 13)), ["My name is Bun."])
        self.assertIn("I am Rabbit.", self.line(3, 2)["name"])
        rabbit = self.line(3, 2)
        self.assertEqual((rabbit["dialogType"], rabbit["actor"], rabbit["replyActor"]),
                         ("Talk", "Rabbit", "Bun"))
        self.assertNotIn("Bun", rabbit["name"])
        self.assertEqual(rabbit["actions"], rabbit["fallback"]["actions"])
        self.assertNotIn("story", rabbit["fallback"])
        # The song has already been heard. Skipping speech cannot break the next line.
        self.assertIn("I hear a song", self.line(2, 15)["name"])
        self.assertIn("I heard your song", self.line(3, 3)["name"])
        self.assertTrue({"I'm Bun.", "Hi, Rabbit! I am Bun.", "My name is Bun."}
                        <= set(right(rabbit)))
        self.assertTrue(all("Bun" in a for a in right(rabbit)))
        self.assertEqual(right(self.line(4, 3)), ["am"])
        self.assertIn("I ___ Bun.", self.line(4, 3)["name"])
        for chapter, i, actor, other in ((5, 3, "Bun", "Dot"), (8, 11, "Dot", "Bun")):
            task = self.line(chapter, i)
            self.assertEqual((task["replyActor"], task["meta"], task["dialogType"]),
                             (actor, "sentenceCheck", "Write"))
            self.assertNotIn("___", task["name"])
            self.assertIn(actor, self.line(chapter, i+1)["name"])
            answers = right(task)
            forms = {answer_key(a) for a in answers}
            for stem in ("I'm", "I am", "My name is", "My name's"):
                for greeting in (["Hi, ", "Hello, Grandpa! "] if actor == "Dot" else [""]):
                    self.assertIn(answer_key(f"{greeting}{stem} {actor}."), forms)
            if actor == "Dot":
                self.assertIn("greet him", task["name"])
                self.assertEqual(len(forms), len(answers))
                self.assertTrue(all(a.split()[0] in {"hi", "hello", "hey"} and
                                    a.endswith(" dot") for a in forms))
                self.assertFalse({"hi", "i'm dot", "hi dot", "hi i'm bun"} & forms)
                for scene in self.scenes[:-1]:
                    for row in scene["items"]:
                        for text in [row, *row["actions"]]:
                            self.assertNotIn(answer_key(text["name"]), forms)
            for answer in answers:
                self.assertNotIn(other, answer)
                self.assertNotIn(answer, task["name"])
                self.assertGreaterEqual(len(answer.split()), 2)
        self.assertIn("love you too", self.line(8, 9)["name"])

    def test_a_whisper_catches_fox_and_the_dance_goes_home(self):
        self.assertIn("Ears up! Ears down!", self.line(3, 11)["name"])
        self.assertEqual(right(self.line(4, 9)), ["Ears up!"])
        self.assertEqual(right(self.line(5, 10)), ["Ears down!"])
        self.assertIn("bee flies back", self.line(5, 12)["name"])
        row = self.line(7, 3)
        self.assertNotIn("Ears up", row["name"])
        self.assertEqual(set(right(row)), {"Ears up!", "Ears up", "Ears up."})
        self.assertEqual((row["dialogType"], row["replyActor"]), ("Write", "Bun"))
        self.assertIn("can't hear", self.line(7, 2)["name"])
        self.assertIn("Both ears up!", self.line(7, 4)["name"])
        self.assertIn("You heard me!", self.line(7, 5)["name"])
        self.assertIn("mustache up!", self.line(8, 16)["name"])
        for chapter, i, actor in ((3, 11, "Rabbit"), (4, 10, "Wolf"), (5, 11, "Bear"),
                                  (7, 4, "Fox"), (8, 16, "Grandpa")):
            row = self.line(chapter, i)
            self.assertEqual(row["actor"], actor)
            cue = row["optionalCardEffects"]["enter"]
            self.assertEqual((cue["target"], cue["type"]), ("illustration", "sway"))
            self.assertFalse(cue.get("loop"))

    def test_hint_after_two_misses_for_each_free_answer(self):
        audit.check_story("g_rb_a1")
        for chapter, i, model in ((3, 2, "I'm Bun."), (4, 3, "I am Bun."), (5, 3, "I'm Bun."),
                                  (7, 3, "Ears up!"), (8, 11, "Hi! I'm Dot.")):
            task = self.line(chapter, i)
            self.assertEqual(task["dialogType"], "Talk" if chapter == 3 else "Write")
            self.assertNotIn(model, task["name"])
            policy = task["story"]["mistakes"]
            self.assertEqual(policy, dict(kind="language", penalty=False, hintAfter=2,
                                          simplifyAfter=0, limit=0, hint="✓ " + model))
            translations = self.game["storyTranslations"][policy["hint"]]
            self.assertEqual(set(translations), audit.LANGS)
            for meaning in translations.values():
                self.assertIn(model, meaning)
