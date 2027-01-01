"""A Stove on Skates. Read the rink, give a command, see the turn."""
import json
import unittest

import check_story_translations as audit
from story_actions import sequence
from test_story_actions import accepted, script
from test_story_genres import after_reply, answer_key, scenes


KEY = "g_stove_on_skates"


def bg(name):
    return f"/story/s78/bg/{name}.webp"


def image(name):
    return f"/story/s78/img/{name}.webp"


class StoveOnSkates(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.game = audit.read(f"module/{KEY}.json")
        cls.chapters = [chapter for _, chapter in scenes(KEY)]
        cls.rows = [chapter["items"] for chapter in cls.chapters]
        cls.cast = [{a["id"]: a["image"] for a in d["actors"]} for d in cls.chapters]

    def test_who_smells_like_apples_and_what_can_she_do(self):
        self.assertEqual(list(sequence(KEY)), ["choice", "words", "identify", "talk", "write"])
        intro, lesson = self.rows[:2]
        self.assertIn("smell like apples", self.game["description"])
        self.assertNotIn("stop", self.game["description"])
        self.assertEqual(intro[1]["image"], image("skates"))
        self.assertEqual(self.cast[0]["Skater"], image("skates"))
        self.assertNotIn(bg("02"), json.dumps(self.chapters[0]))
        self.assertEqual(lesson[0]["image"], bg("02"))
        self.assertIn("Left and right!", lesson[1]["name"])
        self.assertIn("can't see behind me", lesson[5]["name"])
        self.assertEqual(accepted(lesson[6]), {"let's practice turns"})
        self.assertIn("Backward?", lesson[7]["name"])
        self.assertIn("tree", after_reply(lesson, lesson[6])["name"])

    def test_turn_snow_hat_jump_and_land(self):
        rows, jump = self.rows[2:4]
        self.assertIn("fence on the right", rows[2]["name"])
        self.assertEqual(script(rows[3])["words"], ["Turn", "left!"])
        self.assertEqual(rows[3]["image"], bg("tree"))
        self.assertNotIn(bg("turn"), json.dumps(rows[:5]))
        bend = after_reply(rows, rows[3])
        self.assertIn("turns left", bend["name"])
        self.assertEqual(bend["image"], bg("turn"))
        self.assertEqual(bend["optionalCardEffects"]["enter"]["type"], "sway")
        self.assertEqual(script(bend)["audio"]["effect"], "glide.mp3")
        self.assertEqual(rows[-1]["image"], bg("hat"))
        self.assertEqual(rows[-1]["optionalCardEffects"]["enter"]["type"], "frost")
        self.assertEqual(jump[0]["image"], bg("mitten"))
        puzzle = script(jump[1])["puzzle"]
        self.assertEqual(puzzle["answer"], "Jump!")
        self.assertEqual({e["name"]: e["image"] for e in puzzle["entries"]},
                         {"Jump!": image("jump"), "Skate backward!": image("back")})
        self.assertNotIn("replyActor", jump[1])
        self.assertNotIn(bg("04"), json.dumps(jump[:3]))
        flight = after_reply(jump, jump[1])
        self.assertIn("hat flies off", flight["name"])
        self.assertEqual(flight["image"], bg("04"))
        self.assertEqual(flight["optionalCardEffects"]["enter"]["target"], "item")
        self.assertEqual([r["image"] for r in jump[4:6]], [bg("land"), bg("fast")])
        self.assertIn("can't stop", jump[-1]["name"])

    def test_see_the_fort_before_giving_a_new_command(self):
        rows = self.rows[4]
        task = rows[6]
        self.assertEqual(self.chapters[4]["name"], "The Snow Fort")
        self.assertIn("straight ahead", rows[0]["name"])
        self.assertIn("on her left", rows[3]["name"])
        for row in rows[:5]:
            self.assertNotIn("right", answer_key(row["name"]).split())
            self.assertNotIn("soft snow", row["name"].lower())
        self.assertNotIn(bg("right"), json.dumps(rows[:6]))
        self.assertEqual((task["dialogType"], task["meta"]), ("Write", "sentenceCheck"))
        self.assertNotIn("words", script(task))
        self.assertEqual(task["image"], bg("05"))
        self.assertEqual(self.cast[4]["Vera"], image("call"))
        self.assertEqual(self.cast[4]["Stove"], image("help"))
        self.assertIn("soft snow", rows[5]["name"])
        options = accepted(task)
        self.assertEqual(len(options), len(task["actions"]))
        for text in ["Right!", "Quick, right!", "Quick, to the right!", "Turn right!", "Turn right, fast!",
                     "Skate right!", "Go right, quick!", "Into the pile of snow on your right!",
                     "Into the snowbank!", "Skate into the soft snow!", "Turn to your right!"]:
            self.assertIn(answer_key(text), options)
        for text in ["Turn left!", "Go to the food stands!", "Turn around!", "Jump!",
                     "Go straight ahead!", "Stop!", "Right now!", "Left or right?", "Turn left into the snow!"]:
            self.assertNotIn(answer_key(text), options)
        turn = after_reply(rows, task)
        self.assertEqual(turn["image"], bg("right"))
        self.assertEqual(turn["optionalEffects"][0]["type"], "shake")
        self.assertEqual(script(turn)["audio"]["effect"], "snow.mp3")
        self.assertEqual(rows[-1]["image"], bg("drift"))
        self.assertGreater(script(rows[-1])["audio"]["pauseMs"], 0)
        self.assertEqual(rows[-1]["optionalEffects"], [])

    def test_a_chimney_then_a_pie_that_knows_how_to_stop(self):
        final = self.rows[-1]
        self.assertEqual(self.chapters[-1]["bg"], bg("drift"))
        self.assertEqual(final[0]["image"], self.rows[4][-1]["image"])
        self.assertNotIn(bg("06"), json.dumps([self.chapters[:-1], final[:1]]))
        self.assertEqual(final[1]["image"], bg("06"))
        self.assertEqual(final[1]["optionalEffects"][0]["type"], "snow")
        self.assertEqual(final[2]["optionalEffects"], [])
        for frame in ("pies", "edge"):
            self.assertNotIn(bg(frame), json.dumps([self.chapters[:-1], final[:3], self.game]))
        self.assertEqual(final[3]["image"], bg("pies"))
        self.assertEqual(script(final[3])["audio"]["effect"], "pop.mp3")
        self.assertEqual(final[4]["image"], bg("edge"))
        self.assertIn("stopped", final[4]["name"])
        self.assertEqual(final[-1]["name"], "Ask it for a lesson!")

    def test_translations_misses_and_retries(self):
        audit.check_story(KEY)
        for i, chapter in enumerate(self.chapters):
            meta = self.game["storyChapters"][i]
            self.assertEqual(meta["bgimg"], chapter["bg"])
            self.assertEqual(meta["translates"], chapter["translations"])
            self.assertEqual(meta["translates"], self.game["startMap"]["points"][i]["translates"])
            for pos, row in enumerate(chapter["items"]):
                for item in [row, *row["actions"]]:
                    self.assertEqual({t["lang"] for t in item["translates"]}, audit.REQUIRED)
                if row["actions"]:
                    self.assertEqual(row["replyActor"], "Vera")
                    self.assertTrue(self.cast[i]["Vera"])
                    self.assertEqual(row["image"], chapter["items"][pos+1]["image"])
                else:
                    self.assertNotIn("replyActor", row)
                if "mistakes" in script(row):
                    retry = chapter["items"][pos+1]
                    self.assertEqual(script(retry)["id"], script(row)["onMiss"])
                    self.assertEqual(retry["actor"], "Stove")
                    help_info = script(row)["mistakes"]
                    self.assertEqual((help_info["limit"], help_info["hintAfter"], help_info["penalty"]),
                                     (0, 2, False))
                    self.assertEqual(self.game["storyTranslations"][help_info["hint"]].keys(), audit.LANGS)
