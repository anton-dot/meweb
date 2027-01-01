"""Almost Super. One gift, one measured limit, and two ordinary skills."""
import json
import unittest

import check_story_translations as audit
from story_actions import sequence
from test_story_actions import accepted, lines, scene, script
from test_story_genres import after_reply


KEY = "g_almost_super"


class AlmostSuper(unittest.TestCase):
    def test_the_button_lands_on_his_glove(self):
        audit.check_story(KEY)
        self.assertEqual(list(sequence(KEY)), "choice words talk place write".split())
        self.assertIn("I can find lost buttons", lines("s23", 1)[2]["name"])
        demo = lines("s23", 2)
        ask, = (r for r in demo if r["actions"])
        landed = demo[demo.index(ask)-1]
        self.assertEqual(script(landed)["audio"]["effect"], "pop.mp3")
        self.assertIn("Ollie's hand", landed["name"])
        self.assertTrue(landed["image"].endswith("/hand.webp"))
        self.assertNotEqual(landed["image"], demo[1]["image"])
        self.assertEqual(landed["image"], ask["image"])
        self.assertEqual(ask["image"], demo[demo.index(ask)+1]["image"])
        self.assertEqual(accepted(ask), {"i can make lost buttons fly to me"})
        self.assertIn("shirt", after_reply(demo, ask)["name"])
        self.assertIn("needle and thread", demo[-1]["name"])

    def test_grandma_measures_the_range_before_ollie_explains_it(self):
        trial = lines("s23", 3)
        task, = (r for r in trial if "words" in script(r))
        start, extra, miss = trial[trial.index(task)-3:trial.index(task)]
        self.assertIn("At fifty feet", start["name"])
        self.assertIn("flew", start["name"])
        self.assertIn("fifty-one", extra["name"])
        self.assertIn("didn't budge", miss["name"])
        self.assertTrue(start["image"].endswith("/grandma.webp"))
        self.assertEqual(start["optionalEffects"][0]["type"], "memory")
        self.assertEqual(" ".join(script(task)["words"]), "I can only find buttons within fifty feet.")
        self.assertIn("going to the theater", after_reply(trial, task)["name"])
        door = lines("s23", 4)
        question, retry, model, answer = door[-5:-1]
        self.assertEqual((question["dialogType"], question["replyActor"]), ("Talk", "Ollie"))
        self.assertEqual(script(question)["onMiss"], script(retry)["id"])
        self.assertNotIn("next", script(question))
        self.assertIs(after_reply(door, question), model)
        self.assertEqual(model["name"], "How far is the back row?")
        self.assertEqual(model["actor"], "Ollie")
        self.assertEqual(len(accepted(question)), len(question["actions"]))
        self.assertTrue({"how far is the back row", "how far is it to the last row",
                         "how many feet to the back row"} <= accepted(question))
        self.assertNotIn("how far is the front row", accepted(question))
        self.assertEqual({script(a)["next"] for a in question["actions"]}, {script(answer)["id"]})
        self.assertIn("eighty feet", door[-2]["name"])
        self.assertIn("Too far", door[-1]["name"])
        hall = scene("s23", 5)
        self.assertTrue(hall["bg"].endswith("/seats.webp"))
        self.assertIn("Forty feet", hall["items"][0]["name"])
        self.assertEqual(hall["items"][2]["optionalCardEffects"]["enter"]["type"], "float")
        self.assertEqual(script(hall["items"][2])["audio"]["effect"], "buttons.mp3")

    def test_theater_and_interview_use_different_costumes(self):
        stage = lines("s23", 5)
        match, = (r for r in stage if "puzzle" in script(r))
        self.assertNotIn("replyActor", match)
        self.assertNotIn("image", match)
        slots = script(match)["puzzle"]["slots"]
        self.assertEqual([s["answer"] for s in slots], ["Red (2)", "Gold (4)"])
        self.assertIn("red button", after_reply(stage, match)["name"])
        self.assertIn("Grandma", stage[-4]["name"])
        self.assertTrue(stage[-3]["image"].endswith("/sew.webp"))
        self.assertTrue(stage[-2]["image"].endswith("/king.webp"))
        self.assertIn("deep breath", stage[-2]["name"])
        job = scene("s23", 6)
        rows = job["items"]
        task, = (r for r in rows if r["actions"])
        self.assertIn("ballet", rows[1]["name"])
        self.assertIn("button", rows[1]["name"])
        self.assertIn("sleeve", rows[1]["name"])
        self.assertIn("without your superpower", rows[2]["name"])
        self.assertTrue(job["bg"].endswith("/ballet.webp"))
        self.assertNotEqual(job["bg"], stage[-3]["image"])
        for r in [rows[1], task, rows[rows.index(task)+1]]:
            self.assertEqual(r["image"], job["bg"])
        self.assertEqual((task["dialogType"], task["meta"]), ("Write", "sentenceCheck"))
        self.assertNotIn("words", script(task))
        for label in [task, *task["translates"]]:
            for token in ("can", "sew", "fix"):
                self.assertIn(token, label["name"])
        forms = accepted(task)
        self.assertEqual(len(forms), len(task["actions"]))
        self.assertTrue({"i can sew on buttons and fix rips",
                         "i can sew her button back on and fix his sleeve",
                         "i can fix the sleeve and i can sew on a button",
                         "i can sew a button on and fix the rip",
                         "i can fix his ripped sleeve and sew her button back on",
                         "i can fix torn sleeves and sew buttons back on"} <= forms)
        self.assertTrue(all("button" in s and "sew" in s and "fix" in s for s in forms))
        self.assertFalse({"i can find buttons", "i can sew on a button",
                          "i can fix the sleeve", "i can't sew on buttons or fix rips"} & forms)
        self.assertIn("hired", after_reply(rows, task)["name"])

    def test_the_cape_gets_its_medal_after_the_job_offer(self):
        agency, job = lines("s23", 1), lines("s23", 6)
        self.assertIn("Grandma gave me a cape", agency[-2]["name"])
        self.assertIn("Other", agency[-1]["name"])
        self.assertEqual(script(agency[-1])["audio"], script(job[-3])["audio"])
        self.assertIn("last box", job[-3]["name"])
        self.assertIn("gold button", job[-2]["name"])
        self.assertIn("medal", job[-1]["name"])
        self.assertNotIn(job[-1]["image"], json.dumps([scene("s23", i) for i in range(1, 6)] + job[:-2]))

    def test_ollie_can_retry_each_skill(self):
        for chapter in range(1, 7):
            actors = scene("s23", chapter)["actors"]
            self.assertEqual(len({a["image"] for a in actors}), len(actors))
            ollie, = (a for a in actors if a["id"] == "Ollie")
            self.assertFalse(ollie["isRight"])
            self.assertIn(ollie["image"].split("/")[-1], ["ollie.webp", "focus.webp"])
            rows = lines("s23", chapter)
            for i, r in enumerate(rows):
                if r["actions"]:
                    self.assertEqual(r["replyActor"], ollie["id"])
                if "onMiss" in script(r):
                    self.assertEqual(script(rows[i+1]), {"id": script(r)["onMiss"]})
                    mistakes = script(r)["mistakes"]
                    self.assertEqual((mistakes["hintAfter"], mistakes["limit"], mistakes["penalty"]),
                                     (2, 0, False))
