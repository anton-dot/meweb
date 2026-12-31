"""Capacity and motor signals, including retries and role reversal."""
from itertools import product
import unittest

import check_story_translations as audit
from test_story_actions import accepted, lines, scene, script
from test_story_genres import after_reply


class Mill(unittest.TestCase):
    def test_read_the_recipe_instead_of_echoing_the_narrator(self):
        rows = lines("s95", 3)
        self.assertNotRegex(rows[1]["name"].lower(), r"six|bucket")
        self.assertTrue(rows[1]["image"].endswith("/recipe.webp"))
        self.assertEqual({r["image"] for r in rows[1:4]}, {rows[1]["image"]})
        self.assertEqual(accepted(rows[2]), {"six buckets of flour"})

    def test_pack_both_ways_and_get_back_from_overloading(self):
        rows = lines("s95", 5)
        board = script(rows[3])["puzzle"]
        items = board["items"]
        labels = audit.read("module/g_giant_pancake.json")["storyTranslations"]
        for name in board["units"] + [i["name"] for i in items]:
            self.assertEqual(set(labels[name]), set("ru vi zh hi th tr pt de id fr es ar".split()))
        self.assertEqual([i["stock"] if "stock" in i else 1 for i in items], [4, 1])

        def fits(amounts):
            totals = [sum(i["values"][j] * n for i, n in zip(items, amounts)) for j in range(3)]
            return all(lo <= v <= hi for lo, v, hi in zip(board["min"], totals, board["max"]))

        self.assertEqual([a for a in product(range(5), range(2)) if fits(a)], [(3, 1)])
        for path in (board["demo"], [0, 0, 0, 1], [0, 0, 0, 0, "less0", 1], [1, 1, 0, 0, 0, 1]):
            amounts = [0, 0]
            for tap in path:
                self.assertFalse(fits(amounts))
                if tap == 1:
                    amounts[1] = 1 - amounts[1]
                else:
                    self.assertIn(tap, [0, "less0"])
                    amounts[0] += 1 if tap == 0 else -1
                    self.assertIn(amounts[0], range(5))
            self.assertTrue(fits(amounts))


class Motor(unittest.TestCase):
    def test_panel_has_three_separate_states(self):
        start, tilt = (lines("s96", i) for i in (3, 4))
        self.assertTrue(script(start[2])["search"]["image"].endswith("/panel.webp"))
        self.assertTrue(start[6]["bg"].endswith("/wait.webp"))
        self.assertEqual(tilt[4]["image"], start[6]["bg"])
        self.assertEqual(tilt[6]["image"], start[6]["bg"])
        self.assertTrue(scene("s96", 5)["bg"].endswith("/ready.webp"))
        self.assertIn("the motor's ready you can stop pedaling now", accepted(lines("s96", 5)[2]))

    def test_the_other_person_has_to_explain_why_he_stopped(self):
        safe, end = lines("s96", 5), lines("s96", 6)
        self.assertEqual((safe[2]["replyActor"], end[4]["replyActor"]), ("Liv", "Gus"))
        self.assertFalse(accepted(safe[2]) & accepted(end[4]))
        self.assertIn("i stopped to warn you that the coffee maker was still on", accepted(end[4]))
        self.assertEqual(after_reply(end, end[4])["actor"], "Liv")
        self.assertTrue(end[-2]["bg"].endswith("/off.webp"))
        self.assertEqual(script(end[-2])["audio"]["effect"], "switch.mp3")
        self.assertTrue(end[-1]["bg"].endswith("/cups.webp"))
        self.assertIn("Whose coffee", end[-1]["name"])
