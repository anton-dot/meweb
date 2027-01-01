"""The Smallest Loaf. Two handles, one whole loaf and a job for her brother."""
import json
import unittest

import check_story_translations as audit
from story_actions import sequence
from test_story_actions import accepted, script
from test_story_genres import after_reply, answer_key, scenes


KEY = "g_smallest_loaf"


def bg(name):
    return f"/story/s46/bg/{name}.webp"


class SmallestLoaf(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.game = audit.read(f"module/{KEY}.json")
        cls.parts = [part for _, part in scenes(KEY)]
        cls.chapters = [part["items"] for part in cls.parts]

    def test_one_for_each_of_us(self):
        audit.check_story(KEY)
        self.assertEqual(list(sequence(KEY)), "choice words identify talk write".split())
        dawn, offer, promise = self.chapters[:3]
        self.assertEqual(dawn[1]["image"], bg("try"))
        self.assertIn("Would you like to see", dawn[-2]["name"])
        ask, = (r for r in offer if r["actions"])
        self.assertEqual(accepted(ask), {answer_key("Would you like one smaller loaf?")})
        self.assertIn("one whole loaf", offer[offer.index(ask) - 1]["name"])
        self.assertIn("light", after_reply(offer, ask)["name"])
        memory, = (r for r in promise if r.get("image") == bg("together"))
        self.assertIn("Every morning", memory["name"])
        self.assertEqual(memory["optionalEffects"][0]["type"], "memory")
        self.assertEqual(promise[promise.index(memory) + 1]["optionalEffects"], [])
        self.assertIn("empty basket", " ".join(row["name"] for row in promise))
        self.assertEqual(promise[-2]["image"], bg("peek"))
        self.assertIn("Both handles", promise[-1]["name"])

    def test_size_and_weight_have_separate_visible_consequences(self):
        bakery = self.chapters[3]
        invite, = (r for r in bakery if r["actions"])
        self.assertEqual(" ".join(script(invite)["words"]), "Would you like to watch me bake?")
        self.assertEqual(self.parts[3]["bg"], bg("watch"))
        self.assertEqual(after_reply(bakery, invite)["actor"], "Sister")
        pick, = (r for r in bakery if "puzzle" in script(r))
        n = bakery.index(pick)
        self.assertEqual(bakery[n - 1]["image"], bg("stool"))
        self.assertNotIn(bg("stool"), json.dumps(bakery[:n - 1]))
        step = script(pick)
        cases = {
            "Long and light": ("long", "ends", "ends stick out"),
            "Short and heavy": ("heavy", "heavy", "handle back"),
            "Short and light": ("round", "seat", "room for it to grow"),
        }
        cards = {e["name"]: e["image"] for e in step["puzzle"]["entries"]}
        self.assertEqual(cards, {k: f"/story/s46/img/{v[0]}.webp" for k, v in cases.items()})
        for photo in cards.values():
            self.assertGreater((audit.ROOT / photo[1:]).stat().st_size, 0)
        retry = {script(row)["id"]: row for row in bakery[n + 1:n + 3]}
        self.assertEqual(set(retry), set(step["onMiss"].values()))
        self.assertEqual(set(step["onMiss"]), set(cards) - {step["puzzle"]["answer"]})
        for choice, (_, photo, reaction) in cases.items():
            if choice == step["puzzle"]["answer"]:
                row = bakery[n + 3]
            else:
                row = retry[step["onMiss"][choice]]
                self.assertNotIn("bg", row)  # A wrong piece must not persist on a retry.
            self.assertEqual(row["image"], bg(photo))
            self.assertIn(reaction, row["name"])
            self.assertEqual(row["actor"], "Sister")
        self.assertEqual(script(bakery[n + 4])["audio"]["effect"], "stamp.mp3")
        self.assertIn("flower", bakery[-1]["name"])
        self.assertNotIn(bg("bake"), json.dumps(bakery))

    def test_girl_decides_who_closes_the_lid(self):
        bread = self.chapters[4]
        self.assertEqual(self.parts[4]["bg"], bg("bake"))
        self.assertIn("ready yet", bread[0]["name"])
        self.assertEqual(bread[0]["optionalEffects"][0]["type"], "embers")
        self.assertEqual(bread[1]["optionalEffects"], [])
        self.assertEqual([r["image"] for r in bread[2:4]], [bg("loaf"), bg("05")])
        talk, ask = (r for r in bread if r["actions"])
        self.assertEqual((talk["dialogType"], talk["replyActor"]), ("Talk", "Aziz"))
        self.assertIs(after_reply(bread, talk), ask)
        self.assertEqual(script(talk)["onMiss"], script(bread[bread.index(talk)+1])["id"])
        self.assertEqual({script(a)["next"] for a in talk["actions"]}, {script(after_reply(bread, ask))["id"]})
        self.assertEqual(accepted(talk), accepted(ask))
        self.assertIn("would you like to shut the lid yourself", accepted(ask))
        self.assertEqual((ask["dialogType"], ask["meta"]), ("Write", "sentenceCheck"))
        self.assertNotIn("words", script(ask))
        self.assertNotIn("Would you like", ask["name"])
        self.assertNotIn("Use would, close", ask["name"])
        self.assertTrue(all("would" in t["name"] for t in ask["translates"]))
        answers = accepted(ask)
        self.assertEqual(len(answers), len(ask["actions"]))
        for phrase in ("Would you like to close the lid by yourself?",
                       "Would you like to put the lid on?",
                       "Would you like to put the lid back on yourself?",
                       "Would you like to put the basket lid on?",
                       "Would you like to put the lid on the basket on your own?"):
            self.assertIn(answer_key(phrase), answers)
        for phrase in ("Would you like me to close the lid?", "Would you like to open the lid?",
                       "Would you like your brother to put the lid on?", "Put the lid on."):
            self.assertNotIn(answer_key(phrase), answers)
        retry = bread[bread.index(ask) + 1]
        self.assertEqual(script(ask)["onMiss"], script(retry)["id"])
        self.assertIn("herself", retry["name"])
        self.assertIn("hands behind your backs", after_reply(bread, ask)["name"])
        for photo in ("closed", "lift", "help", "reach", "06"):
            self.assertNotIn(bg(photo), json.dumps(self.parts[:-1]))

    def test_both_hands_then_the_door(self):
        close, lift, offer, yes, reach, door = self.chapters[-1]
        self.assertEqual(script(close)["audio"]["effect"], "lid.mp3")
        self.assertEqual([row["image"] for row in self.chapters[-1]],
                         [bg(k) for k in ("closed", "lift", "help", "help", "reach", "06")])
        self.assertIn("both handles", lift["name"])
        self.assertEqual((offer["actor"], yes["actor"]), ("Boy", "Sister"))
        self.assertIn("a handle", reach["name"])
        self.assertGreater(script(reach)["audio"]["pauseMs"], 0)
        self.assertEqual(door["name"], "Hold the door for me.")
        self.assertEqual(script(door)["audio"]["effect"], "creak.mp3")
        self.assertNotIn("creak.mp3", json.dumps(self.chapters[-1][:-1]))

    def test_reply_portraits_and_translations(self):
        for i, part in enumerate(self.parts):
            self.assertEqual(part["bg"], self.game["storyChapters"][i]["bgimg"])
            self.assertIn("resume", part["requiredStoryFeatures"])
            cast = {a["id"]: a["image"] for a in part["actors"]}
            self.assertEqual(len(cast), len(set(cast.values())))
            for row in part["items"]:
                if row["actions"]:
                    self.assertEqual(row["replyActor"], "Aziz")
                    self.assertEqual(cast["Aziz"], bg("think" if i == 1 else "aziz"))
                else:
                    self.assertNotIn("replyActor", row)
                for item in [row, *row["actions"]]:
                    self.assertEqual({t["lang"] for t in item["translates"]}, audit.REQUIRED)
                if "mistakes" in script(row):
                    retry = script(row)["mistakes"]
                    self.assertEqual((retry["limit"], retry["hintAfter"], retry["penalty"]), (0, 2, False))
                    self.assertEqual(self.game["storyTranslations"][retry["hint"]].keys(), audit.LANGS)
