"""Table for Six. The empty chair and the cost of asking for seconds."""
import unittest

import check_story_translations as audit
from story_actions import sequence
from test_story_actions import accepted, scene, script, lines
from test_story_genres import after_reply, answer_key


KEY = "g_table_for_six"


class BirthdayDinner(unittest.TestCase):
    def test_first_order_and_the_floating_guest(self):
        audit.check_story(KEY)
        self.assertEqual(list(sequence(KEY)), "choice words recipe talk write write".split())
        first = scene("s02", 1)
        rows = first["items"]
        self.assertTrue(rows[0]["image"].endswith("/five.webp"))
        self.assertEqual(first["bg"], rows[0]["image"])
        self.assertEqual(rows[2]["optionalCardEffects"]["enter"]["type"], "orbit")
        self.assertTrue(rows[2]["image"].endswith("/pip.webp"))
        low_battery = scene("s02", 3)["bg"]
        for n in (1, 2):
            self.assertNotIn(low_battery, [a["image"] for a in scene("s02", n)["actors"]])
        order, = (r for r in rows if r["actions"])
        self.assertEqual((order["actor"], order["replyActor"]), ("Pip", "Gus"))
        self.assertEqual(accepted(order), {"five salads coming right up"})
        build, = (r for r in lines("s02", 2) if r["actions"])
        self.assertEqual(build["replyActor"], "Pip")
        self.assertIn("could i have a bowl of light please", accepted(build))
        self.assertIn("orange light", lines("s02", 2)[-1]["name"])

    def test_second_serving_costs_another_ride(self):
        prep = lines("s02", 4)
        self.assertIn("Two minutes of yellow", prep[-1]["name"])
        self.assertTrue(prep[-1]["image"].endswith("/tired.webp"))
        rows = lines("s02", 5)
        task, = (r for r in rows if r["dialogType"] == "Write")
        self.assertEqual(task["replyActor"], "Pip")
        self.assertIn("could i get a little bit more light", accepted(task))
        self.assertEqual(task["image"], rows[0]["image"])
        self.assertTrue(task["image"].endswith("/empty.webp"))
        resumed = after_reply(rows, task)
        self.assertIn("Keep pedaling", resumed["name"])
        for row in (prep[-2], resumed):
            self.assertEqual(script(row)["audio"]["effect"], "pedals.mp3")
            self.assertGreater(script(row)["audio"]["pauseMs"], 1670)
        candles = rows[-1]
        self.assertIn("five candles", candles["name"])
        self.assertTrue(candles["image"].endswith("/cake.webp"))
        self.assertEqual(candles["optionalCardEffects"]["enter"]["type"], "confetti")
        self.assertEqual(rows[-2]["image"], prep[-1]["image"])

    def test_a_new_speaker_and_dish_without_a_word_bank(self):
        chapter = scene("s02", 6)
        rows = chapter["items"]
        self.assertIn("write", chapter["requiredStoryFeatures"])
        self.assertTrue(chapter["bg"].endswith("/bowl.webp"))
        self.assertFalse(script(rows[0])["audio"].get("effect"))
        charge = next(r for r in rows if "battery" in r["name"])
        self.assertTrue(charge["image"].endswith("/charge.webp"))
        self.assertNotIn(charge["image"], [a["image"] for a in chapter["actors"]])
        task, = (r for r in rows if r["dialogType"] == "Write")
        self.assertEqual(task["replyActor"], "Gus")
        self.assertIn("sixth chair", rows[rows.index(task)-1]["name"])
        self.assertTrue(task["image"].endswith("/crumbs.webp"))
        self.assertNotIn("words", script(task))
        self.assertFalse(script(task)["mistakes"]["penalty"])
        for word in ("more", "another", "slice"):
            self.assertNotIn(word, task["name"].lower().split())
        variants = accepted(task)
        self.assertEqual(len(variants), len(task["actions"]))
        self.assertTrue(variants.isdisjoint(answer_key(r["name"]) for r in rows[:rows.index(task)]))
        for request in ("Could I please have another slice?", "Can I get some more cake?",
                        "Could you bring me a second piece of cake, please?",
                        "Would you mind bringing me one more piece?", "May I have seconds?"):
            self.assertIn(answer_key(request), variants)
        for request in ("Could I have some more light?", "A slice of cake, please.",
                        "Could I have a slice?", "Do you like cake?"):
            self.assertNotIn(answer_key(request), variants)
        self.assertIn("Three minutes", after_reply(rows, task)["name"])
        self.assertEqual(rows[-1]["actor"], "Pip")
        self.assertIn("Just kidding", rows[-1]["name"])
        self.assertTrue(rows[-1]["image"].endswith("/seconds.webp"))
