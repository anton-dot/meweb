"""The audience, the hidden ring and the storyteller's last word."""
import json
import unittest

import check_story_translations as audit
from test_story_actions import accepted, lines, scene, script
from test_story_genres import answer_key, after_reply


class AmirasSleeves(unittest.TestCase):
    def test_the_tea_sellers_promise_changes_person_before_the_first_attempt(self):
        square = scene("s59", 1)
        start = square["items"]
        self.assertTrue(start[1]["bg"].endswith("/seat.webp"))
        self.assertEqual({a["image"] for a in square["actors"]}, {start[1]["bg"]})
        self.assertNotIn("/02.webp", json.dumps(square))
        self.assertEqual((start[2]["actor"], start[3]["actor"]), ("Boy", "Amira"))
        self.assertIn("you'll hear better", answer_key(start[2]["name"]))
        self.assertIn("he told me i'd hear better", answer_key(start[3]["name"]))
        choice = lines("s59", 2)
        self.assertIn("only heard", choice[3]["name"])
        self.assertIn("why did he give me the ring", choice[4]["name"])
        self.assertEqual(accepted(choice[3]), {"he said you could tell a short one"})
        self.assertTrue(choice[6]["bg"].endswith("/boy.webp"))
        self.assertEqual(choice[6]["bg"], scene("s59", 3)["bg"])

    def test_the_sleeve_hides_the_ring_until_the_row_turns_around(self):
        favor = lines("s59", 3)
        prompt, = (r for r in favor if r["actions"])
        self.assertEqual(" ".join(script(prompt)["words"]), "He asked me to hold the ring for him.")
        self.assertIn("shaking", after_reply(favor, prompt)["name"])
        self.assertIn("sleeves", favor[-1]["name"])
        self.assertTrue(favor[-1]["bg"].endswith("/sleeves.webp"))
        pause = scene("s59", 4)
        amira, = (a for a in pause["actors"] if a["id"] == "Amira")
        self.assertEqual(amira["image"], favor[-1]["bg"])
        self.assertNotIn("/05.webp", json.dumps(pause))
        rows = pause["items"]
        self.assertGreater(script(rows[3])["audio"]["pauseMs"], 0)
        cue = rows[4]["optionalCardEffects"]["enter"]
        self.assertEqual((rows[4]["name"], cue["type"], cue["target"]), ("You.", "fade", "dialog"))
        self.assertNotIn("effect", script(rows[3])["audio"])
        self.assertEqual(rows[-1]["bg"], scene("s59", 5)["bg"])
        hand = lines("s59", 5)[1]
        self.assertIn("out of her sleeve", hand["name"])
        self.assertIn("ring", hand["name"])
        zoom, = hand["optionalEffects"]
        self.assertAlmostEqual(zoom["x"], .57, delta=.035)
        self.assertAlmostEqual(zoom["y"], .65, delta=.035)
        rings = [(i, row["name"]) for i in range(1, 7) for row in lines("s59", i)
                 if script(row).get("audio", {}).get("effect") == "ring.mp3"]
        self.assertEqual([i for i, _ in rings], [2, 3])

    def test_amira_reports_who_was_chosen_before_she_steps_on_the_rug(self):
        rows = lines("s59", 5)
        task, = (r for r in rows if r["dialogType"] == "Write")
        self.assertEqual(task["replyActor"], "Amira")
        self.assertNotIn("words", script(task))
        self.assertEqual(script(task)["mistakes"]["hintAfter"], 2)
        self.assertIn("said or told", task["name"])
        self.assertNotRegex(task["name"], r"my turn|I was|I'd|I would")
        for t in task["translates"]:
            self.assertIn("said", t["name"])
            self.assertIn("told", t["name"])
        answers = accepted(task)
        self.assertEqual(len(answers), len(task["actions"]))
        for i in range(1, 5):
            self.assertTrue(answers.isdisjoint(answer_key(r["name"]) for r in lines("s59", i)))
        variants = {a["name"]: a["translates"] for a in task["actions"]}
        for name, translations in variants.items():
            self.assertRegex(name, r"\b(said|told)\b")
            self.assertEqual({t["lang"] for t in translations}, audit.REQUIRED)
            for contraction, expanded in (("I'd", "I would"), ("I'll", "I will"),
                                          ("I'm", "I am"), ("it's", "it is")):
                if contraction in name:
                    self.assertEqual(translations, variants[name.replace(contraction, expanded)])
        for response in ["He said I'd tell the story about the stork next.",
                         "He said I'd be the next person to tell this story.",
                         "He told me that I would be the next one to tell the story.",
                         "The storyteller told me it was my turn to tell this story.",
                         "He said I'm up next.", "He said I was up."]:
            self.assertIn(answer_key(response), answers)
        for response in ["He said you'd be next.", "He told I was next.", "He said me I was up.",
                         "You.", "He chose me.", "He told me I'd hear better here too."]:
            self.assertNotIn(answer_key(response), answers)
        self.assertEqual(script(rows[4])["id"], script(task)["onMiss"])
        self.assertIn("wearing it", rows[4]["name"])
        self.assertEqual(rows[-2]["actor"], "Boy")
        self.assertIn("Just tell it to me", rows[-2]["name"])
        self.assertTrue(rows[-1]["bg"].endswith("/step.webp"))
        self.assertNotIn("/step.webp", json.dumps(rows[:-1]))

    def test_the_old_man_laughs_after_either_punch_line(self):
        rows = lines("s59", 6)
        labels = {script(r)["id"]: i for i, r in enumerate(rows) if "id" in script(r)}
        fork, = (r for r in rows if r["actions"])
        for a in fork["actions"]:
            self.assertFalse(a["countsAsAnswer"])
            tag = script(a)["next"]
            i = labels[tag]
            route = []
            while i < len(rows):
                self.assertNotIn(i, route)
                route.append(i)
                i = labels.get(script(rows[i]).get("next"), i + 1)
            self.assertEqual(route[-3:], list(range(labels["laugh"], len(rows))))
            other = "faces" if tag == "ring" else "ring"
            self.assertNotIn(labels[other], route)
            self.assertIn("laugh", rows[route[-3]]["name"])
            self.assertIn("Worth the wait", rows[route[-2]]["name"])
            self.assertIn("Every night", rows[route[-1]]["name"])
