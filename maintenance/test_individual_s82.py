"""Read the two halves, measure each child's share, then ask about mugs."""
import itertools
import json
import unittest

import check_story_translations as audit
from story_actions import sequence
from test_story_actions import accepted, lines, scene, script
from test_story_genres import after_reply, answer_key


KEY = "g_recipe_hats"


class LittleChefs(unittest.TestCase):
    def test_look_under_the_hats_then_read_with_the_children(self):
        self.assertEqual(list(sequence(KEY)), ["choice", "words", "write", "recipe", "write"])
        milk = lines("s82", 2)
        self.assertIn("How much milk", lines("s82", 1)[3]["name"])
        self.assertEqual(accepted(milk[1]), {"how much milk do we have"})
        self.assertIn("count eggs", milk[2]["name"])
        self.assertIn("measure milk", milk[2]["name"])
        full = after_reply(milk, milk[1])
        self.assertTrue(full["bg"].endswith("/found.webp"))
        self.assertNotIn(full["bg"], json.dumps(milk[:3]))
        clues = lines("s82", 3)
        self.assertIn("Cocoa", clues[3]["name"])
        self.assertIn("sug", clues[4]["name"])
        self.assertIn("chefs", clues[-1]["name"])
        halves = lines("s82", 4)
        self.assertEqual(halves[0]["optionalCardEffects"]["enter"]["type"], "pageTurn")
        self.assertEqual(script(halves[0])["audio"]["effect"], "rustle.mp3")
        self.assertEqual(" ".join(script(halves[6])["words"]), "How many eggs do we need?")
        self.assertTrue(after_reply(halves, halves[6])["name"].startswith("Three!"))
        card = lines("s82", 5)
        self.assertEqual([r["actor"] for r in card[1:3]], ["Tim", "Lola"])
        self.assertIn("two cups, three, half a cup, one spoonful", card[1]["name"])
        self.assertIn("flour, eggs, sugar, cocoa", card[2]["name"])

    def test_each_chef_checks_both_the_ingredient_and_the_amount(self):
        card = lines("s82", 5)
        self.assertEqual(after_reply(card, card[3])["name"], "Tim brings the eggs. Lola brings the cocoa.")
        task = card[6]
        self.assertNotIn("replyActor", task)
        rule = script(task)
        board = rule["puzzle"]
        self.assertEqual(board["kind"], "recipe")
        self.assertEqual(rule["mistakes"]["hint"], board["hint"])
        self.assertEqual(rule["mistakes"]["hintAfter"], 2)
        self.assertEqual([s["name"] for s in board["slots"]], ["Tim", "Lola"])
        self.assertCountEqual(board["options"], ["Egg", "Spoonful of cocoa"])
        replies = {script(r)["id"]: r for r in card[7:9]}
        self.assertEqual(set(rule["onMiss"].values()), set(replies))
        for person, picture in [("Tim", "eggs.webp"), ("Lola", "cocoa.webp")]:
            reply = replies[rule["onMiss"][person]]
            self.assertEqual(reply["actor"], person)
            self.assertTrue(reply["image"].endswith("/" + picture))
            self.assertNotIn(reply["image"], json.dumps(card[:7]))
        # AssignmentRun finds the first wrong slot. Check swaps and quantities.
        winners = []
        options = list(itertools.product(board["options"], range(1, 5)))
        for pair in itertools.product(options, repeat=2):
            for slot, pick in zip(board["slots"], pair):
                if pick != (slot["answer"], slot["count"]):
                    response = replies[rule["onMiss"][slot["name"]]]
                    self.assertEqual(response["actor"], "Lola" if pair[0] == ("Egg", 3) else "Tim")
                    break
            else:
                winners.append(pair)
        self.assertEqual(winners, [(("Egg", 3), ("Spoonful of cocoa", 1))])
        mix = card[9]
        self.assertNotIn(mix["bg"], json.dumps(card[:9]))
        self.assertTrue(mix["bg"].endswith("/mix.webp"))
        self.assertEqual(script(mix)["audio"]["effect"], "spoon.mp3")
        self.assertIn("Thanks, chefs", mix["name"])

    def test_independent_amount_then_a_new_question(self):
        audit.check_story(KEY)
        data = audit.read(f"module/{KEY}.json")
        self.assertNotIn("place", data["requiredStoryFeatures"])
        self.assertIn("recipe", data["requiredStoryFeatures"])
        board = script(lines("s82", 5)[6])["puzzle"]
        for label in [*board["options"], *(s["name"] for s in board["slots"]), board["hint"]]:
            self.assertEqual(data["storyTranslations"][label].keys(), audit.LANGS)
        for chapter, index, good, bad in (
            (5, 3, ["Half a cup.", "One-half cup of sugar.", "We need ½ cup of sugar."],
             ["Half", "Three cups.", "One spoonful."]),
            (6, 1, ["How many?", "How many mugs should I grab?", "How many mugs for the hot chocolate?",
                    "Dina, how many cups should I bring?", "How many mugs do you need me to get?"],
             ["How much mugs?", "How many eggs?", "Ten.", "How much hot chocolate?"]),
        ):
            rows = lines("s82", chapter)
            task = rows[index]
            self.assertEqual((task["dialogType"], task["meta"], task["replyActor"]),
                             ("Write", "sentenceCheck", "Maya"))
            self.assertNotIn("words", script(task))
            self.assertEqual(script(task)["onMiss"], script(rows[index + 1])["id"])
            answers = accepted(task)
            self.assertEqual(len(answers), len(task["actions"]))
            self.assertTrue(set(map(answer_key, good)) <= answers)
            self.assertTrue(answers.isdisjoint(map(answer_key, bad)))
            self.assertTrue(answers.isdisjoint(answer_key(r["name"]) for r in rows[:index + 1]))

    def test_the_second_rustle_precedes_the_napkins(self):
        end = scene("s82", 6)
        rows = end["items"]
        self.assertTrue(end["bg"].endswith("/bake.webp"))
        self.assertIn("two little ones", after_reply(rows, rows[1])["name"])
        self.assertTrue(rows[4]["bg"].endswith("/ready.webp"))
        self.assertEqual(script(rows[4])["audio"]["effect"], "bell.mp3")
        self.assertIn("Don't look yet", rows[6]["name"])
        self.assertEqual(script(rows[6])["audio"]["effect"], "rustle.mp3")
        self.assertNotIn("/06.webp", json.dumps([end["actors"], end["bg"], rows[:7]]))
        self.assertTrue(rows[7]["bg"].endswith("/06.webp"))
        self.assertEqual(rows[7]["optionalCardEffects"]["enter"]["type"], "curtain")
        self.assertIn("napkins", rows[-1]["name"])
        self.assertFalse(any(r["actions"] for r in rows[4:]))
