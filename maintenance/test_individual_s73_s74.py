"""Remember a promise, then confirm two different quantities on a noisy call."""
import json
import unittest

import check_story_translations as audit
from test_story_actions import accepted, lines, scene, script
from test_story_genres import after_reply, answer_key


class Scarf(unittest.TestCase):
    def test_change_the_gesture_and_remember_who_asked(self):
        closet = scene("s73", 1)
        self.assertTrue(closet["items"][2]["bg"].endswith("/eyes.webp"))
        self.assertTrue(next(a["image"] for a in closet["actors"]
                             if a["id"] == "Boo").endswith("/eyes.webp"))
        third, bed = lines("s73", 3), lines("s73", 5)
        for choice in third[8]["actions"]:
            state = json.loads(json.dumps(script(choice)["set"]))
            gesture = state["s73Scarf"]
            first = next(r for r in third if script(r).get("id") == script(choice)["next"])
            self.assertTrue(first["bg"].endswith("/" + gesture + ".webp"))
            self.assertEqual(gesture == "ask", choice["name"].startswith("Can you"))
            callback, = [r for r in bed if script(r).get("condition", {}).get("value") == gesture]
            self.assertEqual(first["bg"], callback["image"])
        self.assertNotIn("condition", script(bed[5]))
        self.assertEqual(script(bed[5])["onMiss"], script(bed[6])["id"])
        self.assertIn("together", after_reply(bed, bed[5])["name"])

    def test_boo_repeats_the_comfort_after_the_scare(self):
        offer = lines("s73", 5)[5]
        answers = accepted(offer)
        self.assertEqual(len(answers), len(offer["actions"]))
        for words in ["I can stay.", "I'm right here, Boo.", "I'll hold your hand.", "Hold my hand."]:
            self.assertIn(answer_key(words), answers)
        self.assertNotIn("words", script(offer))
        final = lines("s73", 6)
        self.assertTrue(final[1]["bg"].endswith("/pug.webp"))
        self.assertNotIn("/06.webp", json.dumps(final[:5]))
        self.assertTrue(final[5]["image"].endswith("/pillow.webp"))
        self.assertIn("chin", final[5]["name"])
        self.assertEqual(final[-3]["actor"], "Boo")
        self.assertIn("I'm right here", final[-3]["name"])
        self.assertTrue(final[-1]["bg"].endswith("/open.webp"))


class CandleCount(unittest.TestCase):
    def test_the_card_cannot_answer_the_first_call(self):
        first = scene("s74", 1)
        self.assertTrue(first["bg"].endswith("/bare.webp"))
        self.assertTrue(first["items"][7]["image"].endswith("/stress.webp"))
        self.assertNotIn("/age.webp", json.dumps([first, scene("s74", 2)]))
        cake = scene("s74", 3)
        self.assertTrue(cake["bg"].endswith("/too-many.webp"))
        rows = cake["items"]
        self.assertTrue(rows[3]["bg"].endswith("/card.webp"))
        self.assertTrue(rows[4]["image"].endswith("/age.webp"))
        self.assertIn("13", rows[4]["name"])
        fixed = lines("s74", 4)
        self.assertTrue(fixed[0]["bg"].endswith("/thirteen.webp"))
        self.assertEqual(accepted(fixed[4]), {"thirteen candles"})

    def test_hold_the_pump_until_lily_clarifies(self):
        order = lines("s74", 5)
        self.assertTrue(order[2]["image"].endswith("/timer.webp"))
        self.assertTrue(order[4]["bg"].endswith("/wait.webp"))
        task = order[7]
        self.assertNotRegex(task["name"].lower(), "13|30|thirteen|thirty")
        self.assertNotIn("words", script(task))
        self.assertIn("was that thirty or thirteen balloons", accepted(task))
        self.assertNotIn("thirteen candles", accepted(task))
        self.assertEqual(after_reply(order, task), order[9])
        self.assertEqual(script(order[9])["listen"], "call")
        self.assertTrue(order[12]["bg"].endswith("/05.webp"))
        for folder, index in (("s73", 5), ("s74", 5), ("s74", 7)):
            for answer in lines(folder, 5)[index]["actions"]:
                self.assertEqual({t["lang"] for t in answer["translates"]}, audit.REQUIRED)
