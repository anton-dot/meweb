"""Check the clues, fare and two sides of the drawing in One Stop for a Fare."""
import json
import unittest

import check_story_translations as audit
from test_story_actions import accepted, after_reply, answer_key, lines, scene, script


class OneStopForAFare(unittest.TestCase):
    def test_the_same_door_changes_from_a_mistake_to_the_exit(self):
        boarding, entry, ending = (lines("s41", n) for n in (1, 2, 6))
        self.assertIn("get off at the back", boarding[1]["name"])
        self.assertTrue(boarding[-1]["image"].endswith("/backdoor.webp"))
        self.assertEqual(boarding[-1]["image"], entry[0]["image"])
        self.assertEqual(entry[0]["image"], entry[1]["image"])
        self.assertEqual(accepted(entry[0]), {answer_key("No, you get off here. Get on at the front.")})
        self.assertIn("front", after_reply(entry, entry[0])["name"])
        self.assertIn("get off at the back", ending[2]["name"])
        for n in range(1, 7):
            portraits = [a["image"] for a in scene("s41", n)["actors"]]
            self.assertEqual(len(portraits), len(set(portraits)))
            self.assertTrue(all("/bg/" not in path for path in portraits))

    def test_pul_points_to_the_wrong_landmark_before_the_request(self):
        route = lines("s41", 4)
        task, = (r for r in route if "puzzle" in script(r))
        self.assertIn("where the sign was", route[route.index(task)-3]["name"])
        pictures = {o["name"]: o["image"] for o in script(task)["puzzle"]["options"]}
        for option, cue in script(task)["onMiss"].items():
            feedback, = (r for r in route if script(r).get("id") == cue)
            self.assertEqual(feedback["actor"], "Pul")
            self.assertEqual(feedback["image"], pictures[option])
        words, = (r for r in route if "words" in script(r))
        self.assertEqual(" ".join(script(words)["words"]), "Could you go past the store, please?")
        self.assertEqual(after_reply(route, words)["image"], pictures["Store"])

    def test_unassisted_request_can_follow_either_landmark_order(self):
        rows = lines("s41", 5)
        prompt, = (r for r in rows if r["dialogType"] == "Talk")
        self.assertTrue(rows[0]["image"].endswith("/dot.webp"))
        self.assertEqual(rows[0]["image"], prompt["image"])
        self.assertNotIn("words", script(prompt))
        self.assertNotIn("past the bakery", json.dumps(rows[:rows.index(prompt)]).lower())
        good = accepted(prompt)
        self.assertEqual(len(good), len(prompt["actions"]))
        for reply in ("Could you let me off just past the bakery, before the bridge, please?",
                      "Can I get off before the bridge, just past the bakery?",
                      "Could I get off right past the bakery but before the bridge?"):
            self.assertIn(answer_key(reply), good)
        for reply in ("Could you stop past the bridge, before the bakery?",
                      "Can you stop just past the bakery, please?", "Just before the bridge."):
            self.assertNotIn(answer_key(reply), good)
        retry = rows[rows.index(prompt) + 1]
        self.assertEqual(script(prompt)["onMiss"], script(retry)["id"])
        self.assertEqual(prompt["image"], retry["image"])
        self.assertEqual(script(prompt)["mistakes"]["hintAfter"], 2)

    def test_the_brakes_release_the_fare_and_the_fare_releases_the_stop(self):
        pocket, ride, home = (lines("s41", n) for n in (3, 5, 6))
        self.assertTrue(pocket[0]["image"].endswith("/pocket.webp"))
        self.assertIn("Empty", pocket[0]["name"])
        self.assertIn("until you pay", pocket[-1]["name"])
        prompt, = (r for r in ride if r["dialogType"] == "Write")
        brakes = after_reply(ride, prompt)
        self.assertTrue(brakes["image"].endswith("/sneeze.webp"))
        coin = ride[ride.index(brakes)+1]
        self.assertTrue(coin["image"].endswith("/coin.webp"))
        self.assertEqual(coin["image"], home[0]["image"])
        self.assertEqual(ride[-2]["image"], brakes["image"])
        self.assertIn("fare", home[0]["name"])
        self.assertIn("unfold", home[1]["name"])
        self.assertEqual(script(home[1])["audio"]["effect"], "unfold.mp3")

    def test_father_finishes_the_three_circles_before_pul_speaks(self):
        note = lines("s41", 2)
        self.assertTrue(any("three circles" in r["name"] for r in note))
        self.assertTrue(any("being polite" in r["name"] for r in lines("s41", 4)))
        home = lines("s41", 6)
        drawing, pul = home[-2:]
        self.assertTrue(drawing["image"].endswith("/faces.webp"))
        self.assertEqual(drawing["image"], pul["image"])
        self.assertNotIn(drawing["image"], json.dumps([lines("s41", n) for n in range(1, 6)] + home[:-2]))
        self.assertIn("first circle a little horn", drawing["name"])
        self.assertIn("red headband", drawing["name"])
        self.assertIn("glasses", drawing["name"])
        ink = drawing["optionalCardEffects"]["enter"]
        self.assertEqual((ink["type"], ink["target"]), ("ink", "item"))
        self.assertGreaterEqual(script(drawing)["audio"]["pauseMs"], ink["durationMs"])
        self.assertEqual((pul["actor"], pul["name"]), ("Pul", "You drew me first."))

    def test_all_replies_and_feedback_are_localized(self):
        audit.check_story("g_one_stop_for_a_fare")
        for n in range(1, 7):
            for r in lines("s41", n):
                for node in [r, *r["actions"]]:
                    self.assertCountEqual([t["lang"] for t in node["translates"]], audit.REQUIRED)


if __name__ == "__main__":
    unittest.main()
