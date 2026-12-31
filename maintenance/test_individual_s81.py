"""Lunch with a Capybara. The cook misses a silent order while looking for a towel."""
import json
import unittest

import check_story_translations as audit
from story_actions import sequence
from test_story_actions import accepted, script
from test_story_genres import after_reply, answer_key, scenes


KEY = "g_capybara_lunch"


def bg(stem):
    return f"/story/s81/bg/{stem}.webp"


class CapybaraLunch(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.game = audit.read(f"module/{KEY}.json")
        cls.parts = [s for _, s in scenes(KEY)]
        cls.rows = [s["items"] for s in cls.parts]

    def test_show_the_menu_and_teach_the_contrast_over_lemonade(self):
        terrace, drinks, menu = self.rows[:3]
        self.assertEqual(terrace[0]["image"], bg("01"))
        self.assertIn("with onions", terrace[2]["name"])
        self.assertIn("on the side", drinks[1]["name"])
        self.assertIn("little dish", drinks[1]["name"])
        self.assertIn("without sugar", drinks[2]["name"])
        self.assertIn("footprints", drinks[3]["name"])
        self.assertIn("paws", drinks[4]["name"])
        self.assertEqual(drinks[5]["image"], bg("tracks"))
        self.assertIn("towel", drinks[6]["name"])
        self.assertEqual(script(menu[0])["audio"], script(menu[2])["audio"])
        self.assertEqual(script(menu[2])["audio"]["effect"], "tap.mp3")
        self.assertIn("left", menu[2]["name"])
        self.assertNotIn("green", menu[2]["name"])
        for i in (0, 2, 3, 4):
            self.assertEqual(menu[i]["image"], bg("03"))
        self.assertEqual(accepted(menu[3]), {"she'd like a salad"})
        self.assertIn("right", menu[4]["name"])
        self.assertIn("With onions", after_reply(menu, menu[3])["name"])

    def test_ingredients_on_the_side_are_still_part_of_the_order(self):
        side = self.rows[3]
        self.assertEqual(script(side[2])["words"], ["Onions", "on", "the", "side,", "please."])
        self.assertEqual(script(side[2])["onMiss"], script(side[3])["id"])
        self.assertIn("little plate", side[3]["name"])
        self.assertNotIn("replyActor", side[5])
        activity = script(side[5])
        self.assertEqual(activity["puzzle"]["kind"], "place")
        self.assertEqual(activity["onMiss"], script(side[6])["id"])
        self.assertIn("whole bowl", side[6]["name"])
        visible = json.dumps([*self.parts[:3], side[:7]])
        for name in ("04", "away", "towel", "06"):
            self.assertNotIn(bg(name), visible)
        self.assertIn("find a towel", side[7]["name"])
        self.assertIn("pushes the onions away", side[8]["name"])
        self.assertEqual(side[7]["image"], bg("04"))
        self.assertEqual(side[8]["image"], bg("away"))
        self.assertEqual(script(side[8])["audio"]["effect"], "plate.mp3")
        self.assertIn("counter", side[10]["name"])

    def test_the_cook_was_away_for_the_answer(self):
        counter = self.rows[4]
        self.assertEqual(counter[0]["actor"], "Rui")
        self.assertIn("Found a towel", counter[0]["name"])
        self.assertEqual(counter[0]["image"], bg("05"))
        task = counter[1]
        self.assertIn("leave out", task["name"])
        self.assertNotIn("onion", task["name"])
        self.assertEqual(task["replyActor"], "Joana")
        self.assertNotIn("words", script(task))
        self.assertEqual(script(task)["onMiss"], script(counter[2])["id"])
        self.assertEqual(counter[2]["image"], self.rows[3][8]["image"])
        self.assertFalse(counter[2]["actor"])
        self.assertIn("Not even on the side", after_reply(counter, task)["name"])
        choices = accepted(task)
        self.assertEqual(len(task["actions"]), len(choices))
        self.assertTrue(choices.isdisjoint(answer_key(r["name"]) for part in self.rows[:5] for r in part))
        for phrase in ["A salad without onions, please.", "She'd like the salad without onions.",
                       "She would like salad without onions.", "She wants the salad with no onions.",
                       "Salad. Skip the onions.", "Don't put onions in her salad.",
                       "Do not put onions in her salad.", "Please leave the onions out of her salad."]:
            self.assertIn(answer_key(phrase), choices)
        for phrase in ["A salad.", "No onions.", "Soup without onions.", "A salad with onions.",
                       "Onions on the side, please.", "A salad, onions on the side."]:
            self.assertNotIn(answer_key(phrase), choices)
        self.assertTrue(all("salad" in answer and "onion" in answer for answer in choices))

    def test_one_towel_before_the_five_noses(self):
        end = self.rows[5]
        self.assertNotIn(bg("towel"), json.dumps(self.parts[:5]))
        self.assertNotIn(bg("06"), json.dumps([self.parts[:5], self.parts[5]["bg"], end[0]]))
        self.assertEqual(end[0]["image"], bg("towel"))
        self.assertEqual(end[0]["bg"], bg("towel"))
        self.assertIn("a towel on top", end[0]["name"])
        self.assertGreater(script(end[0])["audio"]["pauseMs"], 0)
        self.assertIn("Five more wet noses", end[1]["name"])
        self.assertEqual(end[1]["image"], end[3]["image"])
        self.assertEqual(end[1]["image"], bg("06"))
        self.assertEqual(script(end[1])["audio"]["effect"], "splash.mp3")
        self.assertIn("brought more menus", end[2]["name"])
        self.assertIn("her menu", end[3]["name"])
        self.assertEqual((end[-1]["actor"], end[-1]["name"]), ("Joana", "Five more towels."))

    def test_localized_clues_and_distinct_reactions(self):
        audit.check_story(KEY)
        self.assertEqual(list(sequence(KEY)), ["choice", "words", "place", "write"])
        portraits = []
        for part, chapter in zip(self.parts, self.game["storyChapters"]):
            self.assertEqual(part["bg"], chapter["bgimg"])
            self.assertIn("resume", part["requiredStoryFeatures"])
            portraits.append({a["id"]: a["image"] for a in part["actors"]})
            for r in part["items"]:
                if r["actions"]:
                    self.assertEqual(r["replyActor"], "Joana")
                else:
                    self.assertNotIn("replyActor", r)
                if "mistakes" in script(r):
                    info = script(r)["mistakes"]
                    self.assertFalse(info["penalty"])
                    self.assertEqual(info["hintAfter"], 2)
                    self.assertEqual(set(self.game["storyTranslations"][info["hint"]]), audit.LANGS)
        self.assertEqual(len({p["Joana"] for p in portraits}), 4)
        self.assertEqual(len({p["Rui"] for p in portraits}), 3)
