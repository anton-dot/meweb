"""A Date with a Stranger. Two wrong dates, two saved contacts and seven puppies."""
import json
import unittest

import check_story_translations as audit
from story_actions import sequence
from test_story_actions import accepted, script
from test_story_genres import after_reply, scenes


KEY = "g_a_date_with_a_stranger"


class DateWithAStranger(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.module = audit.read(f"module/{KEY}.json")
        cls.data = [d for _, d in scenes(KEY)]
        cls.chapters = [d["items"] for d in cls.data]

    def test_four_roses_belong_to_four_people(self):
        audit.check_story(KEY)
        self.assertEqual(list(sequence(KEY)), "choice decision words write".split())
        seat, dog, strangers, tables, rain, photo = self.chapters
        rose, = [r for c in self.chapters for r in c
                 if r.get("optionalCardEffects", {}).get("enter", {}).get("type") == "petals"]
        self.assertEqual(rose, seat[2])
        self.assertIn("yellow rose", rose["name"])
        self.assertEqual(rose["optionalCardEffects"]["enter"]["target"], "item")
        self.assertEqual(rose["image"], "/story/s20/bg/roses.webp")
        self.assertIn("dentist", seat[-1]["name"])
        self.assertIn("bar", strangers[0]["name"])
        self.assertIn("piano", strangers[2]["name"])
        self.assertIn("separate tables", strangers[-1]["name"])
        self.assertIn("dessert", tables[3]["name"])
        images = {strangers[0]["image"], strangers[2]["image"], tables[3]["image"]}
        self.assertEqual(images, {"/story/s20/bg/bar.webp", "/story/s20/bg/piano.webp",
                                  "/story/s20/bg/dates.webp"})
        self.assertEqual(script(tables[0])["audio"]["effect"], "phone.mp3")
        self.assertEqual(rain[0]["optionalEffects"][0]["type"], "rain")
        self.assertEqual(rain[1]["optionalEffects"], [])
        self.assertIn("under our chair", rain[1]["name"])
        self.assertEqual(rain[1]["image"], "/story/s20/bg/found.webp")
        self.assertEqual(rain[2]["image"], "/story/s20/bg/umbrella.webp")
        self.assertEqual(rain[2]["image"], rain[4]["image"])
        images.update(r["image"] for r in [dog[-1], strangers[5], strangers[6], rain[1],
                                          rain[2], photo[0]])
        self.assertTrue(images.isdisjoint(c["bgimg"] for c in self.module["storyChapters"]))
        for path in images:
            self.assertEqual((audit.ROOT / path[1:]).read_bytes()[8:12], b"WEBP")

    def test_each_contact_gets_its_own_picture_and_joke(self):
        _, dog, rows, _, rain, photo = self.chapters
        self.assertIn("bow tie", dog[-1]["name"])
        decision, = (r for r in rows if r["actions"])
        self.assertEqual(decision["replyActor"], "Rina")
        labels = {script(r)["id"]: r for r in rows if "id" in script(r)}
        self.assertEqual(set(labels), {"chair", "client", "wave"})
        paths = set()
        for choice in decision["actions"]:
            self.assertTrue(choice["isCorrect"])
            self.assertFalse(choice["countsAsAnswer"])
            self.assertEqual(choice["score"], 0)
            state = json.loads(json.dumps(script(choice)["set"]))
            saved = state["s20Contact"]
            paths.add(saved)
            self.assertEqual(script(choice)["next"], saved)
            contact = labels[saved]
            self.assertEqual(contact["image"], f"/story/s20/bg/{saved}.webp")
            self.assertEqual(script(contact)["audio"]["effect"], "camera.mp3")
            self.assertEqual(script(contact)["next"], "wave")
            self.assertNotIn("next", script(labels["wave"]))
            self.assertIn("next day", rain[3]["name"])
            self.assertNotIn("tomorrow", rain[3]["name"])
            visible = []
            for row in photo:
                check = script(row).get("condition")
                if check:
                    self.assertEqual(check["operator"], "==")
                    if state[check["variable"]] == check["value"]:
                        visible.append(row)
            response, = visible
            self.assertEqual(response["image"], photo[0]["image"])
            name, detail = (("Chair Thief", "one bite") if saved == "chair"
                            else ("toughest client", "bow ties"))
            self.assertIn(name, response["name"])
            self.assertIn(detail, response["name"])
        self.assertEqual(paths, {"chair", "client"})

    def test_small_talk_then_two_different_invitations(self):
        _, dog, _, walk, rain, photo = self.chapters
        self.assertEqual(accepted(dog[6]), {"how do you get them to sit still"})
        self.assertIn("tripod", dog[7]["name"])
        example = after_reply(dog, dog[6])
        self.assertIn("Would you like to see", example["name"])
        self.assertIn("treat", example["name"])
        self.assertEqual(dog[-1]["image"], "/story/s20/bg/poodle.webp")
        self.assertEqual(" ".join(script(walk[4])["words"]), "Would you like to walk home together?")
        self.assertIn("umbrella", after_reply(walk, walk[4])["name"])
        prompt = rain[3]
        self.assertEqual(prompt["meta"], "sentenceCheck")
        self.assertNotIn("words", script(prompt))
        variants = accepted(prompt)
        self.assertTrue({"coffee tomorrow", "how about coffee tomorrow",
                         "would you like to grab coffee tomorrow", "let's meet for coffee tomorrow",
                         "want to get coffee tomorrow"} <= variants)
        self.assertEqual(len(variants), len(prompt["actions"]))
        self.assertFalse({"coffee today", "would you like to walk home together",
                          "let's meet tomorrow", "i like coffee tomorrow"} & variants)
        self.assertNotIn("coffee tomorrow", " ".join(r["name"].lower() for r in rain[:4]))
        self.assertIn("Same chair", after_reply(rain, prompt)["name"])
        for chapter, who in [(dog, "Rina"), (walk, "Ben"), (rain, "Ben")]:
            row, = (r for r in chapter if r["actions"])
            self.assertEqual(row["replyActor"], who)
            flow = script(row)
            rules = flow["mistakes"]
            self.assertEqual(script(chapter[chapter.index(row)+1])["id"], flow["onMiss"])
            self.assertEqual((rules["hintAfter"], rules["limit"]), (2, 0))
            self.assertFalse(rules["penalty"])
            self.assertEqual(self.module["storyTranslations"][rules["hint"]].keys(), audit.LANGS)
        self.assertEqual(script(photo[0])["audio"]["effect"], "phone.mp3")
        self.assertEqual(photo[0]["image"], "/story/s20/bg/puppies.webp")
        self.assertNotIn(photo[0]["image"], json.dumps(self.chapters[:-1]))
        self.assertIn("shelter", photo[3]["name"])
        self.assertIn("Saturday", photo[4]["name"])
        self.assertIn("second date", photo[-2]["name"])
        self.assertIn("Sunday?", photo[-1]["name"])
        self.assertIn("leave the camera", photo[-1]["name"])
        self.assertNotEqual(photo[0]["image"], photo[-1]["image"])
        self.assertFalse(any(r["actions"] for r in photo))
