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
        self.assertEqual(list(sequence(KEY)), ["choice", "pour", "words", "write", "recipe", "write"])
        milk = lines("s82", 2)
        self.assertIn("How much milk", lines("s82", 1)[3]["name"])
        self.assertEqual(accepted(milk[1]), {"how much milk do we have"})
        self.assertIn("count eggs", milk[2]["name"])
        self.assertIn("measure milk", milk[2]["name"])
        full = after_reply(milk, milk[1])
        self.assertIn("Eight cups", full["name"])
        self.assertIn("cold milk", full["name"])
        task = milk[milk.index(full) + 1]
        sound = after_reply(milk, task)
        self.assertIn("empty pitcher", sound["name"])
        self.assertEqual(script(sound)["audio"], {"effect": "rustle.mp3", "pauseMs": 880})
        hats = milk[milk.index(sound) + 1]
        self.assertTrue(hats["bg"].endswith("/found.webp"))
        self.assertNotIn(hats["bg"], json.dumps(milk[:milk.index(hats)]))
        self.assertIn("paper hats", hats["name"])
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

    def test_measure_cold_milk_without_losing_the_rest(self):
        chapter = scene("s82", 2)
        self.assertTrue({"hints", "pour"} <= set(chapter["requiredStoryFeatures"]))
        task, = (r for r in chapter["items"] if "puzzle" in script(r))
        self.assertFalse(task["actions"])
        self.assertNotIn("replyActor", task)
        self.assertIn("one cup in the middle pitcher", task["name"])
        step = script(task)
        board = step["puzzle"]
        self.assertEqual(board["kind"], "pour")
        self.assertEqual(board["amounts"], [8, 0, 0])
        self.assertEqual(board["target"], [7, 1, 0])
        self.assertEqual(step["onMiss"], script(chapter["items"][5])["id"])
        rules = step["mistakes"]
        self.assertEqual(rules["kind"], "game")
        self.assertFalse(rules["penalty"])
        self.assertEqual((rules["limit"], rules["hintAfter"], rules["simplifyAfter"]), (0, 2, 3))
        self.assertEqual(rules["hint"], board["hint"])
        labels = audit.read(f"module/{KEY}.json")["storyTranslations"]
        self.assertEqual(labels[board["hint"]].keys(), audit.LANGS)
        # Each pair of taps empties the source or fills its destination.
        def pour(state, i, j):
            result = list(state)
            amount = min(state[i], board["sizes"][j] - state[j])
            result[i] -= amount
            result[j] += amount
            return tuple(result)

        state = tuple(board["amounts"])
        demo = board["demo"]
        self.assertEqual(len(demo), 6)
        for i, j in zip(demo[::2], demo[1::2]):
            before = state
            state = pour(state, i, j)
            self.assertNotEqual(state, before)
            self.assertEqual(sum(state), 8)
        self.assertEqual(list(state), board["target"])
        # Every reachable mistake is recoverable without a restart.
        pairs = list(itertools.permutations(range(3), 2))
        states = {tuple(board["amounts"])}
        while True:
            expanded = states | {pour(s, i, j) for s in states for i, j in pairs}
            if states == expanded:
                break
            states = expanded
        recoverable = {tuple(board["target"])}
        for _ in range(4):
            recoverable |= {s for s in states if any(pour(s, i, j) in recoverable for i, j in pairs)}
        self.assertEqual(recoverable, states)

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
