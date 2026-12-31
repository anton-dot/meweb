"""The Carp That Turned Back. A smell, a golden corner and a blank line."""
import itertools
import json
import unittest

import check_story_translations as audit
from story_actions import sequence
from test_story_actions import accepted, script
from test_story_genres import after_reply, answer_key, scenes


KEY = "g_carp_that_turned_back"


def bg(name):
    return f"/story/s53/bg/{name}.webp"


class TheCarpThatTurnedBack(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.game = audit.read(f"module/{KEY}.json")
        cls.parts = [d for _, d in scenes(KEY)]
        cls.chapters = [d["items"] for d in cls.parts]

    def test_the_carp_could_not_see_or_taste_dinner_from_the_roof(self):
        audit.check_story(KEY)
        self.assertEqual(list(sequence(KEY)), "choice words write elimination".split())
        kitchen, report = self.chapters[:2]
        self.assertIn("corner", kitchen[1]["name"])
        self.assertIn("round pot", kitchen[2]["name"])
        self.assertIn("crispy", kitchen[3]["name"])
        self.assertEqual(kitchen[-1]["image"], bg("turn"))
        self.assertEqual(kitchen[-1]["optionalCardEffects"]["enter"]["type"], "sway")
        self.assertEqual(report[2]["image"], bg("scroll"))
        self.assertEqual(report[3]["image"], bg("draft"))
        answer, = (r for r in report if r["actions"])
        self.assertEqual(accepted(answer), {answer_key("He says something smells burned.")})
        retry = {script(r)["id"]: r for r in report if "id" in script(r)}
        misses = {opt["name"]: retry[script(opt).get("onMiss", script(answer)["onMiss"])]
                  for opt in answer["actions"] if not opt["isCorrect"]}
        self.assertEqual(misses["He says the rice looks burned."]["image"], bg("01"))
        self.assertIn("lid", misses["He says the rice looks burned."]["name"])
        self.assertEqual(misses["He says the rice tastes burned."]["image"], bg("turn"))
        self.assertIn("roof", misses["He says the rice tastes burned."]["name"])
        self.assertIn("check", after_reply(report, answer)["name"])

    def test_the_warning_takes_the_pot_off_the_heat_before_any_crust_is_visible(self):
        pot, rice = self.chapters[2:4]
        self.assertEqual(script(pot[0])["audio"]["effect"], "simmer.mp3")
        self.assertIn("Has the rice burned", pot[1]["name"])
        self.assertIn("is burning", pot[2]["name"])
        self.assertNotIn("log", " ".join(row["name"] for row in pot))
        self.assertEqual(pot[3]["image"], bg("edge"))
        self.assertEqual(pot[3]["optionalEffects"][0]["type"], "zoom")
        warning, = (r for r in pot if r["actions"])
        self.assertNotIn("burn", warning["name"])
        self.assertEqual(" ".join(script(warning)["words"]), "The rice is starting to burn!")
        self.assertEqual(warning["optionalEffects"], [])
        self.assertEqual(script(warning)["onMiss"], script(pot[5])["id"])
        self.assertEqual(warning["image"], pot[5]["image"])
        self.assertEqual(after_reply(pot, warning)["image"], bg("lift"))
        self.assertNotIn(bg("crust"), json.dumps(self.parts[:3]))
        self.assertEqual(self.parts[3]["bg"], bg("lift"))
        self.assertEqual((rice[0]["image"], rice[1]["image"]), (bg("crust"), bg("04")))

    def test_correct_the_carp_from_two_clues(self):
        rice = self.chapters[3]
        prompt, = (r for r in rice if r["actions"])
        self.assertEqual((prompt["dialogType"], prompt["meta"]), ("Write", "sentenceCheck"))
        self.assertNotIn("words", script(prompt))
        self.assertIn("corner", rice[2]["name"])
        self.assertIn("All the rice burned", rice[3]["name"])
        self.assertEqual(prompt["image"], bg("04"))
        self.assertNotIn("crispy", " ".join(r["name"] for r in rice[:5]))
        answers = accepted(prompt)
        self.assertEqual(len(answers), len(prompt["actions"]))
        for phrase in ("Only the bottom browned. Grandpa likes it crispy.",
                       "Only the rice at the bottom changed color. Grandpa likes it crunchy.",
                       "No, just the bottom. Grandpa likes the crispy part.",
                       "Grandpa likes it crunchy. Only the bottom turned golden."):
            self.assertIn(answer_key(phrase), answers)
        for phrase in ("The rice is starting to burn!", "Only the bottom changed color.",
                       "Grandpa likes the crispy part.", "The whole pot burned. Grandpa likes it crispy.",
                       "Only the bottom turned brown. Grandpa likes it soft."):
            self.assertNotIn(answer_key(phrase), answers)
        self.assertEqual(script(prompt)["onMiss"], script(rice[5])["id"])
        self.assertEqual(rice[5]["image"], bg("crust"))
        self.assertEqual(after_reply(rice, prompt)["image"], bg("plate"))

    def test_two_corrections_then_a_silent_pause(self):
        crunch, rows = self.chapters[-2:]
        self.assertEqual(self.parts[4]["bg"], bg("plate"))
        self.assertIn("corner", crunch[0]["name"])
        self.assertNotIn(bg("05"), json.dumps([self.parts[:4], crunch[0]]))
        self.assertEqual(crunch[1]["image"], bg("05"))
        self.assertEqual(script(crunch[1])["audio"]["effect"], "crisp.mp3")
        self.assertEqual(crunch[3]["image"], bg("ink"))
        self.assertEqual(crunch[3]["optionalCardEffects"]["enter"]["type"], "ink")
        self.assertNotIn(bg("gift"), json.dumps(self.parts[:5]))
        self.assertEqual(rows[0]["image"], bg("gift"))
        board = script(rows[1])["puzzle"]
        self.assertEqual(board["kind"], "elimination")
        self.assertEqual(script(rows[1])["onMiss"], script(rows[2])["id"])
        self.assertEqual(rows[2]["image"], bg("gift"))
        for picked in itertools.permutations(range(3), 2):
            remaining, = set(range(3)) - set(picked)
            self.assertEqual(board["options"][remaining] == "Grandpa saved a piece.",
                             remaining == board["answer"])
        correction = after_reply(rows, rows[1])
        self.assertEqual(correction["image"], bg("saved"))
        self.assertEqual(correction["optionalCardEffects"]["enter"]["type"], "pageTurn")
        for row in (crunch[3], correction):
            self.assertEqual(script(row)["audio"]["effect"], "scratch.mp3")
        self.assertNotIn(bg("saved"), json.dumps([self.parts[:-1], rows[:3]]))
        self.assertNotIn(bg("tie"), json.dumps(rows[:4]))
        self.assertEqual(rows[4]["image"], bg("tie"))
        self.assertIn("Kitchen Gods", rows[4]["name"])
        self.assertEqual(rows[5]["bg"], rows[6]["image"])
        self.assertEqual(rows[6]["image"], bg("drop"))
        self.assertIn("tasted", rows[6]["name"])
        self.assertGreater(script(rows[6])["audio"]["pauseMs"], 0)
        self.assertNotIn("effect", script(rows[6])["audio"])
        self.assertNotIn(bg("06"), json.dumps([self.parts[:-1], rows[:-1]]))
        self.assertIn("last line blank", rows[-1]["name"])
        self.assertEqual(rows[-1]["image"], bg("06"))

    def test_reply_portraits_and_locales(self):
        for i, part in enumerate(self.parts):
            self.assertEqual(part["bg"], self.game["storyChapters"][i]["bgimg"])
            self.assertIn("resume", part["requiredStoryFeatures"])
            if i:
                self.assertEqual({a["id"]: a["image"] for a in part["actors"]},
                                 {a["id"]: bg(a["id"].lower()) for a in part["actors"]})
            for row in part["items"]:
                if row["actions"]:
                    self.assertEqual(row["replyActor"], "An")
                else:
                    self.assertNotIn("replyActor", row)
                for item in [row, *row["actions"]]:
                    self.assertEqual({t["lang"] for t in item["translates"]}, audit.REQUIRED)
                if "mistakes" in script(row):
                    retry = script(row)["mistakes"]
                    self.assertEqual((retry["limit"], retry["hintAfter"], retry["penalty"]), (0, 2, False))
                    self.assertEqual(self.game["storyTranslations"][retry["hint"]].keys(), audit.LANGS)
