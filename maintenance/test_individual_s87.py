"""Two things keep moving after the dishwasher stops."""
import json
import unittest

import check_story_translations as audit
from story_actions import sequence
from test_story_actions import accepted, lines, scene, script
from test_story_genres import after_reply, answer_key


class BubblesInTheHall(unittest.TestCase):
    def test_growing_foam_and_a_pause_after_the_machine_stops(self):
        audit.check_story("g_bubbles_in_the_hall")
        first = scene("s87", 1)
        rows = first["items"]
        self.assertTrue(first["bg"].endswith("/01.webp"))
        self.assertTrue(rows[1]["bg"].endswith("/few.webp"))
        self.assertNotIn("bg", rows[2])
        self.assertGreater(script(rows[2])["audio"]["pauseMs"], 0)
        self.assertTrue(rows[3]["bg"].endswith("/wave.webp"))
        self.assertEqual(rows[3]["optionalCardEffects"]["enter"]["type"], "ripple")
        self.assertEqual(rows[3]["name"], "The bubbles don't.")
        self.assertFalse(any(script(r).get("audio", {}).get("effect") for r in rows[:3]))
        self.assertEqual(script(rows[3])["audio"]["effect"], "bubbles.mp3")
        for step in (rows[1], rows[3]):
            self.assertTrue((audit.ROOT / step["bg"].lstrip("/")).is_file())

    def test_which_plate_has_the_hand(self):
        self.assertEqual(list(sequence("g_bubbles_in_the_hall")), ["search", "choice", "words", "write"])
        labels = lines("s87", 3)
        task = script(labels[0])
        self.assertEqual(task["search"]["targets"], ["hand"])
        self.assertEqual(set(task["onMiss"].values()), {script(r)["id"] for r in labels[1:4]})
        self.assertNotIn("replyActor", labels[0])
        self.assertNotRegex(labels[4]["name"].lower(), r"empty|box|bottle|yellow|blue")
        self.assertEqual(accepted(labels[5]), {"i used the yellow bottle"})
        self.assertIn("dish soap", after_reply(labels, labels[5])["name"])
        self.assertIn("empty", labels[-1]["name"])
        self.assertIn("plate", labels[-1]["name"])
        flashback = lines("s87", 4)
        self.assertEqual(flashback[0]["optionalEffects"][0]["type"], "memory")
        self.assertEqual(flashback[1]["optionalEffects"], [])
        self.assertEqual(" ".join(script(flashback[4])["words"]), "I loaded the dishwasher.")
        pour = after_reply(flashback, flashback[4])
        self.assertIn("only poured in a little", pour["name"])
        self.assertEqual(script(pour)["audio"]["effect"], "pour.mp3")

    def test_admit_the_mixup_with_or_without_the_amount(self):
        call = lines("s87", 5)
        question = call[2]
        self.assertEqual(question["replyActor"], "Mia")
        self.assertEqual(question["meta"], "sentenceCheck")
        self.assertNotIn("words", script(question))
        self.assertIn("one sentence", question["name"])
        self.assertEqual(script(question)["onMiss"], script(call[3])["id"])
        self.assertEqual(script(question)["mistakes"]["hintAfter"], 2)
        answers = accepted(question)
        self.assertEqual(len(question["actions"]), len(answers))
        for answer in ("I only poured a little dish soap into the dishwasher.",
                       "I used a little dishwashing liquid in the dishwasher.",
                       "I put a little bit of dish soap in the dishwasher.",
                       "I used dish soap in the dishwasher instead of a tablet.",
                       "I accidentally put dish soap in the dishwasher."):
            self.assertIn(answer_key(answer), answers)
        for answer in ("I used the yellow bottle.", "I put dish soap in the sink.",
                       "I put a little soap in the dishwasher.", "I pour dish soap into the dishwasher.",
                       "I put a tablet in the dishwasher."):
            self.assertNotIn(answer_key(answer), answers)
        self.assertTrue(answers.isdisjoint(answer_key(r["name"]) for i in range(1, 6)
                                            for r in lines("s87", i)))
        self.assertEqual(after_reply(call, question)["name"], "I'm sorry.")
        self.assertIn("Thanks for telling me", call[5]["name"])

    def test_each_duck_has_her_own_entrance(self):
        call = lines("s87", 5)
        home = scene("s87", 6)
        end = home["items"]
        self.assertIn("by the sink", call[8]["name"])
        self.assertNotIn("/05.webp", json.dumps(call[:6]))
        self.assertTrue(call[6]["bg"].endswith("/05.webp"))
        self.assertTrue(home["bg"].endswith("/clean.webp"))
        self.assertNotIn("/06.webp", json.dumps([home["actors"], end[:3]]))
        self.assertTrue(end[3]["bg"].endswith("/06.webp"))
        sounds = [(i, r["name"]) for i in range(1, 7) for r in lines("s87", i)
                  if script(r).get("audio", {}).get("effect") == "squeak.mp3"]
        self.assertEqual(sounds, [(5, call[6]["name"]), (6, "Another duck?")])
        self.assertEqual(script(call[6])["audio"], script(end[3])["audio"])
        self.assertIn("lifeguard", end[-1]["name"])
        self.assertFalse(any(r["actions"] for r in call[4:] + end))
