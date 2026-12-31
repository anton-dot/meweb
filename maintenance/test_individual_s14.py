"""The Empty Tomb. Separate observations from guesses, and keep Sunday's promise."""
import json
import unittest

import check_story_translations as audit
from story_actions import sequence
from test_story_actions import accepted, script
from test_story_genres import after_reply, scenes


KEY = "g_the_empty_tomb"


class EmptyTomb(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.module = audit.read(f"module/{KEY}.json")
        cls.data = [d for _, d in scenes(KEY)]
        cls.chapters = [d["items"] for d in cls.data]

    def test_no_bike_lily_or_visitor_in_the_previews(self):
        audit.check_story(KEY)
        self.assertEqual(list(sequence(KEY)), "choice words search write".split())
        chapter = self.module["storyChapters"][1]
        point = self.module["startMap"]["points"][1]
        self.assertNotIn("bike", chapter["name"].lower())
        self.assertEqual(chapter["translates"], point["translates"])
        self.assertEqual(chapter["translates"], self.data[1]["translations"])
        self.assertEqual(chapter["translates"], chapter["activities"][0]["translates"])
        for scene, c in zip(self.data, self.module["storyChapters"]):
            self.assertIn("resume", scene["requiredStoryFeatures"])
            self.assertEqual(c["bgimg"], scene["bg"])
            self.assertEqual(c["name"], scene["name"])
            self.assertNotRegex(c["bgimg"], r"/(02|04|05|06|shaft|carving|sunday|visit)\.webp")
            cast = {p["id"]: p["image"] for p in scene["actors"]}
            self.assertEqual(cast["Tom"], "/story/s14/bg/tom.webp")
            if "Leila" in cast:
                self.assertEqual(cast["Leila"], "/story/s14/bg/leila.webp")
            for row in scene["items"]:
                if row["actions"]:
                    self.assertIn(row["replyActor"], cast)
                else:
                    self.assertNotIn("replyActor", row)
        self.assertEqual({p["id"] for p in self.data[4]["actors"]}, {"Tom", "Grandmother"})

    def test_two_dust_marks_and_one_guess_about_the_crews(self):
        seal, dust, boats = self.chapters[:3]
        self.assertIn("could have been wrong", seal[3]["name"])
        self.assertEqual(seal[-1]["image"], self.data[1]["bg"])
        self.assertEqual(dust[0]["optionalCardEffects"]["enter"]["type"], "flip")
        self.assertEqual(dust[0]["image"], "/story/s14/bg/02.webp")
        self.assertNotIn(dust[0]["image"], json.dumps(seal))
        self.assertEqual(dust[2]["image"], seal[-1]["image"])
        self.assertEqual(dust[3]["image"], dust[4]["image"])
        self.assertNotEqual(dust[2]["image"], dust[3]["image"])
        self.assertIn("ten minutes", dust[3]["name"])
        self.assertEqual(accepted(dust[3]), {"no someone could have left it here recently"})
        wrong, = [a for a in dust[3]["actions"] if not a["isCorrect"]]
        self.assertIn("must have", wrong["name"])
        self.assertEqual(after_reply(dust, dust[3])["image"], dust[0]["image"])
        self.assertEqual(" ".join(script(boats[2])["words"]), "The crews may have been lost at sea.")
        self.assertIn("The crews may", boats[3]["name"])
        self.assertIn("no bodies", after_reply(boats, boats[2])["name"])
        for row in (dust[3], boats[2]):
            self.assertEqual(row["replyActor"], "Leila")

    def test_observation_then_inference_then_sound(self):
        rows = self.chapters[3]
        self.assertEqual(rows[2]["actor"], "Tom")
        self.assertIn("grow here", rows[2]["name"])
        clue = script(rows[3])
        self.assertEqual(clue["search"]["targets"], ["cut"])
        self.assertEqual(set(clue["onMiss"].values()), {script(row)["id"] for row in rows[4:6]})
        for row in rows[4:6]:
            self.assertEqual(row["actor"], "Leila")
            self.assertEqual(row["image"], clue["search"]["image"])
        self.assertIn("clean cut", rows[6]["name"])
        self.assertIn("might have", rows[6]["name"])
        self.assertEqual(script(rows[7])["audio"]["effect"], "stone.mp3")
        self.assertNotIn("stone.mp3", json.dumps(rows[:7]))
        for chapter in self.chapters:
            for i, row in enumerate(chapter):
                flow = script(row)
                if not (row["actions"] or "search" in flow):
                    continue
                rules = flow["mistakes"]
                self.assertFalse(rules["penalty"])
                self.assertEqual((rules["limit"], rules["hintAfter"]), (0, 2))
                self.assertEqual(self.module["storyTranslations"][rules["hint"]].keys(), audit.LANGS)
                if row["actions"]:
                    self.assertEqual(script(chapter[i + 1])["id"], flow["onMiss"])

    def test_sunday_to_sunday(self):
        meeting, ending = self.chapters[-2:]
        self.assertIn("Leila photographs", meeting[0]["name"])
        self.assertFalse(any(r["actions"] for r in meeting))
        visit = meeting[5]
        self.assertIn("every Sunday", visit["name"])
        self.assertEqual(visit["optionalEffects"][0]["type"], "memory")
        self.assertEqual(visit["image"], "/story/s14/bg/sunday.webp")
        self.assertEqual(script(visit)["audio"]["effect"], "bike.mp3")
        self.assertEqual(json.dumps(self.data).count("bike.mp3"), 1)
        self.assertEqual(meeting[6]["optionalEffects"], [])
        self.assertEqual(meeting[6]["image"], self.data[4]["bg"])
        self.assertIn("never found", meeting[6]["name"])
        self.assertIn("leave it there", meeting[-1]["name"])
        confirmed = after_reply(ending, ending[3])
        self.assertIn("keep that line", confirmed["name"])
        self.assertIn("put the photo back", confirmed["name"])
        self.assertIn("every Sunday", ending[-3]["name"])
        self.assertEqual(ending[-1]["image"], "/story/s14/bg/visit.webp")
        self.assertNotIn(ending[-1]["image"], json.dumps([self.chapters[:-1], ending[:-1]]))
        self.assertIn("my turn to visit", ending[-1]["name"])
        self.assertNotIn("audio", script(ending[-1]))

    def test_carving_and_report(self):
        rows = self.chapters[-1]
        self.assertIn("boat carved", rows[2]["name"])
        for row in rows[2:5]:
            self.assertEqual(row["image"], "/story/s14/bg/carving.webp")
        prompt = rows[3]
        self.assertEqual(prompt["replyActor"], "Tom")
        self.assertEqual(prompt["meta"], "sentenceCheck")
        self.assertNotIn("words", script(prompt))
        answers = accepted(prompt)
        self.assertEqual(len(answers), len(prompt["actions"]))
        self.assertTrue({"this room may have been a memorial",
                         "the room might have served as a memorial",
                         "this room might've been used as a memorial",
                         "it could've been a memorial for those lost at sea"} <= answers)
        self.assertNotIn("this room was a memorial", answers)
        self.assertNotIn("this room could be a memorial", answers)
        text = " ".join(r["name"].lower() for c in self.chapters[:-1] for r in c)
        self.assertNotIn("memorial", text)
        self.assertNotIn("have been a memorial", " ".join(r["name"].lower() for r in rows[:4]))
        for a in prompt["actions"]:
            self.assertEqual({t["lang"] for t in a["translates"]}, audit.REQUIRED)
