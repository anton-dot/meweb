"""Grandpa’s Beach. Packing matters and the spoon has a second job."""
import json
import unittest

import check_story_translations as audit
from story_actions import sequence
from test_story_actions import accepted, script
from test_story_genres import after_reply, answer_key, scenes


KEY = "g_grandpas_beach"


def bg(name):
    return f"/story/s72/bg/{name}.webp"


def image(name):
    return f"/story/s72/img/{name}.webp"


class GrandpasBeach(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.game = audit.read(f"module/{KEY}.json")
        cls.chapters = [d for _, d in scenes(KEY)]
        cls.rows = [d["items"] for d in cls.chapters]
        cls.cast = [{a["id"]: a["image"] for a in d["actors"]} for d in cls.chapters]

    def test_the_first_request_depends_on_who_packed_what(self):
        self.assertEqual(list(sequence(KEY)), "choice words write search".split())
        rain, towels, shade = self.rows[:3]
        self.assertEqual(self.cast[0]["June"], image("sad"))
        self.assertEqual(self.cast[0]["Dad"], image("sorry"))
        self.assertEqual(self.cast[1]["June"], image("puzzled"))
        self.assertEqual(rain[2]["image"], bg("rain"))
        self.assertEqual([r["actor"] for r in rain[2:4]], ["June", "Dad"])
        self.assertIn("red bucket", rain[2]["name"])
        self.assertIn("two towels", rain[3]["name"])
        self.assertIn("Dad packed", towels[3]["name"])
        self.assertNotIn("towel", " ".join(t["name"].lower() for t in towels[:5]))
        self.assertEqual(accepted(towels[4]), {"i'll get the towels"})
        self.assertIn("soft", towels[5]["name"])
        self.assertEqual(towels[4]["image"], towels[5]["image"])
        self.assertEqual(after_reply(towels, towels[4])["image"], bg("towels"))
        self.assertEqual(script(shade[5])["words"], ["Can", "you", "bring", "us", "the", "umbrella?"])
        opened = after_reply(shade, shade[5])
        self.assertEqual(opened["image"], bg("shade"))
        self.assertEqual(script(opened)["audio"]["effect"], "flap.mp3")

    def test_packed_toy_as_a_new_request_not_a_noun_quiz(self):
        castle = self.rows[3]
        request = castle[5]
        for noun in ["bucket", "pail"]:
            self.assertNotIn(noun, " ".join(t["name"] for t in castle[:6]).lower())
        self.assertNotIn("words", script(request))
        self.assertEqual(request["image"], bg("04"))
        self.assertIn("packed", request["name"])
        self.assertEqual(castle[6]["image"], self.rows[0][2]["image"])
        self.assertEqual(castle[6]["optionalEffects"][0]["type"], "memory")
        self.assertEqual(request["optionalEffects"], [])
        options = accepted(request)
        self.assertEqual(len(options), len(request["actions"]))
        for text in ["Can you get me my bucket?", "Can you pass me my red bucket, please?",
                     "Could you hand me the red bucket?", "Please bring me my bucket.",
                     "I need my red bucket, please.", "My bucket, please!",
                     "A red pail, please!", "Can I have my pail?", "Can you bring me my red pail?"]:
            self.assertIn(answer_key(text), options)
        for text in ["Bucket.", "Pail.", "I packed my red bucket.", "Can you bring us the umbrella?",
                     "My towels, please!", "Can you get the star mold?", "The yellow bucket, please!"]:
            self.assertNotIn(answer_key(text), options)
        self.assertEqual(after_reply(castle, request)["image"], bg("bucket"))
        self.assertEqual(castle[-1]["image"], bg("fill"))

    def test_lift_just_once_then_dad_brings_dinner(self):
        rows = self.rows[4]
        step = script(rows[0])
        board = step["search"]
        self.assertEqual(board["targets"], ["bucket"])
        self.assertEqual(rows[1]["image"], board["image"])
        self.assertEqual(script(rows[1])["id"], step["onMiss"])
        self.assertEqual(sum(s["w"]*s["h"] for s in board["spots"]), board["width"]*board["height"])
        for x, y, expected in [(390, 94, "sky"), (390, 122, "bucket"), (238, 224, "bucket"),
                               (383, 385, "bucket"), (126, 403, "left"), (642, 400, "right"),
                               (380, 424, "tray")]:
            hit, = (s["id"] for s in board["spots"] if s["x"] <= x < s["x"] + s["w"]
                    and s["y"] <= y < s["y"] + s["h"])
            self.assertEqual(hit, expected)
        self.assertNotIn(bg("05"), json.dumps(rows[:2]))
        self.assertEqual(after_reply(rows, rows[0])["image"], bg("05"))
        self.assertEqual(rows[4]["image"], bg("sandwiches"))
        self.assertEqual(script(rows[4])["audio"]["effect"], "plate.mp3")
        self.assertIn("sand", rows[5]["name"])
        self.assertIn("cheese", rows[6]["name"])

    def test_the_spoon_and_the_rain_come_back_changed(self):
        end = self.rows[-1]
        self.assertEqual(script(self.rows[0][0])["audio"]["effect"], "rain.mp3")
        self.assertEqual(self.rows[1][0]["image"], bg("spoon"))
        self.assertIn("spoon", self.rows[1][2]["name"])
        self.assertEqual(script(self.rows[1][2])["audio"]["effect"], "tap.mp3")
        for meta in self.game["storyChapters"]:
            self.assertNotIn(meta["bgimg"], [bg("boat"), bg("06"), bg("05"), bg("sink")])
        self.assertEqual(end[0]["image"], bg("boat"))
        self.assertIn("that spoon", end[1]["name"])
        self.assertNotIn(bg("06"), json.dumps([*self.chapters[:5], end[:3]]))
        self.assertEqual(end[3]["image"], bg("06"))
        self.assertEqual(script(end[3])["audio"]["effect"], "spoons.mp3")
        self.assertEqual(end[3]["optionalCardEffects"]["enter"]["type"], "sway")
        self.assertIn("sink", end[5]["name"])
        self.assertEqual(end[-1]["image"], bg("sink"))
        self.assertEqual(end[-1]["optionalEffects"][0]["type"], "rain")
        self.assertEqual(end[-1]["optionalCardEffects"]["enter"]["type"], "ripple")
        self.assertEqual(script(end[-1])["audio"]["effect"], "waves.mp3")

    def test_translated_responses_and_clues_for_june(self):
        audit.check_story(KEY)
        for i, chapter in enumerate(self.chapters):
            meta = self.game["storyChapters"][i]
            self.assertEqual(meta["bgimg"], chapter["bg"])
            self.assertEqual(meta["translates"], chapter["translations"])
            self.assertEqual(meta["translates"], self.game["startMap"]["points"][i]["translates"])
            for row in chapter["items"]:
                if row["actions"]:
                    self.assertEqual(row["replyActor"], "June")
                    self.assertIn("June", self.cast[i])
                    self.assertTrue(row["image"])
                else:
                    self.assertNotIn("replyActor", row)
                for item in [row, *row["actions"]]:
                    self.assertEqual({t["lang"] for t in item["translates"]}, audit.REQUIRED)
                if "mistakes" in script(row):
                    help_info = script(row)["mistakes"]
                    self.assertEqual((help_info["limit"], help_info["hintAfter"], help_info["penalty"]),
                                     (0, 2, False))
                    self.assertEqual(self.game["storyTranslations"][help_info["hint"]].keys(), audit.LANGS)
