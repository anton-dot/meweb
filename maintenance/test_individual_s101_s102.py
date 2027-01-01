"""Use the actual map and make a new proposal before the last flight."""
import unittest

from test_story_actions import accepted, lines, scene, script
from test_story_genres import after_reply


class TheFence(unittest.TestCase):
    def test_both_word_orders_before_choosing_the_gap(self):
        rows = lines("s101", 5)
        self.assertNotIn("blocks", rows[1]["name"])
        self.assertIn("because the fence blocks their path they go through the bakery", accepted(rows[4]))
        self.assertIn("they go through the bakery because the fence blocks their path", accepted(rows[4]))
        self.assertEqual(after_reply(rows, rows[4]), rows[6])
        task = script(rows[6])
        board = task["search"]
        self.assertEqual(board["image"], scene("s101", 5)["bg"])
        self.assertEqual(board["targets"], ["gap"])
        self.assertEqual(set(task["onMiss"].values()), {script(r)["id"] for r in rows[7:9]})
        spots = board["spots"]
        self.assertEqual(sum(z["w"] * z["h"] for z in spots), 768 * 512)
        for x, y, expected in [(510, 329, "gap"), (530, 349, "gap"), (693, 245, "east"),
                               (69, 230, "west"), (542, 172, "north"), (575, 441, "south")]:
            hit, = (z["id"] for z in spots if z["x"] <= x < z["x"] + z["w"]
                    and z["y"] <= y < z["y"] + z["h"])
            self.assertEqual(hit, expected)
        self.assertIn("move that section", rows[9]["name"])

    def test_the_herd_gets_water_and_one_customer_returns(self):
        end = lines("s101", 6)
        self.assertTrue(end[0]["image"].endswith("/open.webp"))
        self.assertIn("torn ear", lines("s101", 2)[0]["name"])
        self.assertIn("torn ear", end[-1]["name"])
        self.assertTrue(end[-1]["bg"].endswith("/customer.webp"))


class TheNextFlight(unittest.TestCase):
    def test_pietro_changes_just_one_variable(self):
        end = lines("s102", 6)
        self.assertTrue(end[1]["bg"].endswith("/landed.webp"))
        self.assertTrue(end[2]["bg"].endswith("/latch.webp"))
        self.assertIn("Same wings", end[2]["name"])
        ask = end[3]
        self.assertEqual((ask["dialogType"], ask["replyActor"]), ("Talk", "Pietro"))
        self.assertNotIn("meta", ask)
        self.assertNotIn("words", script(ask))
        self.assertEqual(script(ask)["onMiss"], script(end[4])["id"])
        self.assertEqual(script(ask)["mistakes"]["hintAfter"], 2)
        self.assertEqual(after_reply(end, ask)["name"], ask["actions"][0]["name"])
        self.assertIn("opens the window", end[6]["name"])

    def test_new_questions_instead_of_the_previous_fold(self):
        answers = accepted(lines("s102", 6)[3])
        self.assertTrue({"what if we open the window again", "what if we opened the window",
                         "should we try it with the window open", "how about reopening the window"} <= answers)
        self.assertFalse({"what if we fold the tips up", "what if we close the window",
                          "it would land on the table"} & answers)
        self.assertTrue(all("window" in reply and "open" in reply for reply in answers))
