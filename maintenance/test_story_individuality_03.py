"""Check what the player knows before naming a witness, a person or a possession."""
import unittest

from test_story_actions import accepted, lines, script
from test_story_genres import after_reply, answer_key


class DegreesOfCertainty(unittest.TestCase):
    def test_what_the_mayor_actually_asked(self):
        first = lines("lw", 1)
        self.assertIn("Did you see Nora?", first[21]["name"])
        third = lines("lw", 3)
        question = third[0]
        self.assertEqual(question["replyActor"], "Ethan")
        self.assertEqual(" ".join(script(question)["words"]), "He asked if I'd seen Nora.")
        self.assertIn("boarded", after_reply(third, question)["name"])
        self.assertIn("Toward the ferry", third[3]["name"])
        self.assertFalse(any("becomes my" in r["name"] for r in first))

    def test_report_and_eyewitness_are_different_evidence(self):
        wheel = lines("lw", 10)
        question = wheel[11]
        self.assertEqual(question["replyActor"], "Grace")
        self.assertIn("reused", script(question)["words"])
        self.assertIn("charged", after_reply(wheel, question)["name"])
        hearing = lines("lw", 13)
        report = hearing[19]
        self.assertEqual(report["replyActor"], "Ethan")
        self.assertEqual(accepted(report), {"joe could have closed the valve"})
        self.assertIn("I watched", after_reply(hearing, report)["name"])
        decision = lines("lw", 14)[13]
        self.assertIn(answer_key("Nora couldn't have locked herself in from the inside."), accepted(decision))
        self.assertNotIn(answer_key("Nora locked herself in."), accepted(decision))

    def test_ama_asks_a_new_question_before_identifying_the_owner(self):
        first = lines("s76", 2)
        self.assertNotIn("pocket", first[3]["name"])
        self.assertEqual(first[3]["optionalCardEffects"]["enter"]["type"], "sway")
        self.assertIn("Ama,", first[4]["name"])
        chapter = lines("s76", 4)
        q, = (x for x in chapter if x["dialogType"] == "Talk")
        self.assertEqual(q["replyActor"], "Ama")
        self.assertNotIn("whose", q["name"].lower())
        self.assertTrue({"whose button is this", "whose is that", "who does this button belong to",
                         "who owns it"} <= accepted(q))
        self.assertTrue(accepted(q).isdisjoint({"who's button is this", "whose parrot is this"}))
        self.assertIn("green coat", after_reply(chapter, q)["name"])
        self.assertIn("i think it belongs to my sister", accepted(lines("s76", 5)[2]))

    def test_last_streetcar_concert_belongs_to_the_balcony(self):
        from test_story_actions import scene
        for i in range(1, 9):
            chapter = scene("lp", i)
            actors = {a["id"]: a["image"] for a in chapter["actors"]}
            self.assertNotEqual(actors["Sam"], actors["Inez"])
            for image in actors.values():
                self.assertNotEqual(image, chapter["bg"])
        windows = scene("lp", 6)
        self.assertNotEqual(windows["items"][2]["image"], windows["bg"])
        radio, = (x for x in lines("lp", 5) if x.get("actions"))
        self.assertEqual((radio["dialogType"], radio["replyActor"]), ("Talk", "Inez"))
        self.assertEqual(len(accepted(radio)), len(radio["actions"]))
        self.assertNotIn("next", script(radio))
        retry, model, response = lines("lp", 5)[4:7]
        self.assertEqual(script(radio)["onMiss"], script(retry)["id"])
        self.assertEqual(model["actor"], "Inez")
        self.assertEqual(model["name"], "Dispatch, could you make an exception for Sam?")
        self.assertEqual({script(a)["next"] for a in radio["actions"]}, {script(response)["id"]})
        self.assertIn("Two clicks", response["name"])
        self.assertIn("can sam ride with me tonight", accepted(radio))
        self.assertNotIn("bend the rule", radio["name"])
        self.assertNotIn("noun", radio["name"])
        self.assertNotIn("exception", radio["name"])
        self.assertIn(answer_key("Dispatch, could you make an exception for Sam?"), accepted(radio))
        music = lines("lp", 7)
        self.assertIn("lowers his bow", music[3]["name"])
        self.assertGreater(script(music[3])["audio"]["pauseMs"], 0)
        self.assertIn("notes", music[4]["name"])
        self.assertNotIn("balcony.webp", str(music[:6]))
        self.assertTrue(music[6]["bg"].endswith("balcony.webp"))
        tomorrow, = (x for x in lines("lp", 8) if x.get("actions"))
        self.assertNotIn("walk", tomorrow["name"])
        self.assertIn(answer_key("Can we walk to the bridge together tomorrow?"), accepted(tomorrow))
        self.assertNotIn(answer_key("Can we take the streetcar tomorrow?"), accepted(tomorrow))
        for sentence in accepted(tomorrow):
            self.assertNotRegex(sentence, r"^(can|could|would|will) you walk .*together")
