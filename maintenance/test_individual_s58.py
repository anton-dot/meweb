"""Has Anyone Asked the Donkey? A question, two knocks and a ride."""
import json
import unittest

import check_story_translations as audit
from story_actions import sequence
from test_story_actions import accepted, script
from test_story_genres import after_reply, answer_key, scenes


KEY = "g_ask_the_donkey"


def bg(name):
    return f"/story/s58/bg/{name}.webp"


class HasAnyoneAskedTheDonkey(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.game = audit.read(f"module/{KEY}.json")
        cls.scenes = [scene for _, scene in scenes(KEY)]
        cls.rows = [scene["items"] for scene in cls.scenes]

    def test_who_and_where_change_what_the_advisers_do(self):
        self.assertEqual(list(sequence(KEY)), ["choice", "words", "write", "identify"])
        setup, bags, experts = self.rows[:3]
        self.assertTrue(setup[2]["name"].startswith("Where are you"))
        self.assertTrue(setup[4]["name"].startswith("Who are you"))
        question = bags[1]
        self.assertEqual(accepted(question), {answer_key("Where should I put them?")})
        self.assertEqual(script(question)["onMiss"], script(bags[2])["id"])
        self.assertIn("carry", bags[2]["name"])
        self.assertIn("blue door", after_reply(bags, question)["name"])
        self.assertEqual(bags[4]["image"], bg("donkey"))
        self.assertIn("waiting for us", bags[5]["name"])
        self.assertEqual([row["image"] for row in experts[:2]], [bg("climb"), bg("03")])
        self.assertEqual(experts[1]["optionalCardEffects"]["enter"]["type"], "sway")
        assembled, = (r for r in experts if "words" in script(r))
        self.assertEqual(" ".join(script(assembled)["words"]), "Who are you trying to help?")
        self.assertEqual(script(assembled)["onMiss"], script(experts[5])["id"])
        self.assertIn("us?", experts[5]["name"])
        self.assertIn("donkey", after_reply(experts, assembled)["name"])
        self.assertIn("out!", experts[-3]["name"])
        self.assertEqual([row["image"] for row in experts[-2:]], [bg("down"), bg("wait")])

    def test_a_new_question_for_the_donkey(self):
        bags = self.rows[3]
        self.assertIn("pink", bags[2]["name"])
        self.assertIn("friend", bags[2]["name"])
        self.assertEqual(bags[0]["optionalEffects"][0]["type"], "zoom")
        self.assertEqual(bags[1]["optionalEffects"], [])
        prompt, = (r for r in bags if r["dialogType"] == "Write")
        self.assertEqual(prompt["meta"], "sentenceCheck")
        self.assertNotIn("words", script(prompt))
        answers = accepted(prompt)
        self.assertEqual(len(answers), len(prompt["actions"]))
        for phrase in ("Who are you waiting for at the blue door?",
                       "Who are you waiting for?", "Who're you waiting for?",
                       "Who are we waiting for?", "Who else are we waiting for?",
                       "Who are you picking up?", "Who's missing?", "Who is missing?",
                       "Who won't you leave without?", "Who are you waiting to pick up?"):
            self.assertIn(answer_key(phrase), answers)
        for phrase in ("Who is it?", "Where are you waiting?", "Who are you trying to help?",
                       "Who are you waiting?", "Who is waiting for you?", "What are you waiting for?"):
            self.assertNotIn(answer_key(phrase), answers)
        for chapter in self.rows[:4]:
            for row in chapter:
                if row == prompt:
                    break
                self.assertTrue(answers.isdisjoint(answer_key(a["name"]) for a in [row, *row["actions"]]))
        self.assertEqual(script(prompt)["onMiss"], script(bags[6])["id"])
        self.assertEqual(prompt["bg"], bg("ask"))
        self.assertEqual(bags[6]["bg"], prompt["bg"])
        self.assertEqual(after_reply(bags, prompt)["image"], bg("wait"))

    def test_no_early_knock_backpack_handoff_or_departure(self):
        knock, ending = self.rows[4:]
        self.assertEqual(self.scenes[4]["bg"], bg("wait"))
        self.assertNotIn(bg("05"), json.dumps(self.scenes[:4]))
        self.assertEqual(knock[0]["image"], bg("05"))
        self.assertEqual(knock[0]["optionalCardEffects"]["enter"]["type"], "shake")
        self.assertEqual(script(knock[0])["audio"]["effect"], "hoof.mp3")
        self.assertEqual(knock[3]["image"], bg("wait"))
        self.assertNotIn(bg("crack"), json.dumps(knock[:5]))
        task = knock[5]
        self.assertEqual(task["bg"], bg("crack"))
        self.assertEqual(script(task)["audio"]["effect"], "door.mp3")
        puzzle = script(task)["puzzle"]
        self.assertEqual(puzzle["answer"], "The pink backpack")
        self.assertEqual([a["name"] for a in puzzle["entries"] if a["name"] != puzzle["answer"]],
                         ["The blue backpack"])
        self.assertEqual(script(task)["onMiss"], script(knock[6])["id"])
        self.assertEqual(knock[6]["bg"], task["bg"])
        self.assertIn("mine!", knock[6]["name"])
        self.assertNotIn(bg("hand"), json.dumps(knock[:7]))
        self.assertEqual(after_reply(knock, task)["image"], bg("hand"))
        self.assertEqual(self.scenes[5]["bg"], bg("crack"))
        covers = [chapter["bgimg"] for chapter in self.game["storyChapters"]]
        for reveal in ("05", "06", "hand", "ride"):
            self.assertNotIn(bg(reveal), covers)
        self.assertEqual(ending[0]["image"], bg("06"))
        self.assertNotIn(bg("ride"), json.dumps(ending[:3]))
        self.assertEqual(ending[3]["image"], bg("ride"))
        self.assertEqual(script(ending[3])["audio"]["effect"], "cart.mp3")
        self.assertNotIn(bg("03"), json.dumps(self.scenes[5]))
        self.assertEqual(ending[-2]["image"], bg("argue"))
        self.assertIn("cart blocks the street", self.rows[0][1]["name"])
        self.assertIn("they're blocking the street", ending[-1]["name"])

    def test_distinct_portraits_localized_retries_no_penalties(self):
        audit.check_story(KEY)
        for chapter, scene in zip(self.game["storyChapters"], self.scenes):
            self.assertEqual(chapter["bgimg"], scene["bg"])
            cast = {a["id"]: a["image"] for a in scene["actors"]}
            self.assertEqual(len(cast), len(set(cast.values())))
            for row in scene["items"]:
                if row["actions"]:
                    self.assertEqual(row["replyActor"], "Salma")
                    self.assertEqual(cast["Salma"], bg("salma"))
                else:
                    self.assertNotIn("replyActor", row)
                for entry in [row, *row["actions"]]:
                    self.assertEqual({t["lang"] for t in entry["translates"]}, audit.REQUIRED)
                if "mistakes" in script(row):
                    help_info = script(row)["mistakes"]
                    self.assertEqual((help_info["limit"], help_info["hintAfter"], help_info["penalty"]),
                                     (0, 2, False))
                    self.assertEqual(self.game["storyTranslations"][help_info["hint"]].keys(), audit.LANGS)
