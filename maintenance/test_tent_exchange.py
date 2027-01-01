"""An optional question about capacity and Pia's required change of request."""
import unittest

import check_story_translations as audit
from story_transfer import inspect
from test_story_actions import accepted, lines, scene, script
from test_story_genres import after_reply, answer_key


class TentExchange(unittest.TestCase):
    def test_ask_about_capacity_and_hear_the_callback(self):
        opening = scene("s85", 1)
        rows = opening["items"]
        question, retry, model, clerk = rows[-4:]
        self.assertTrue({"branch", "talk", "mistakes", "reactions", "results"}
                        <= set(opening["requiredStoryFeatures"]))
        self.assertEqual((question["dialogType"], question["replyActor"]), ("Talk", "Pia"))
        self.assertIn("tiny red bag", rows[0]["name"])
        self.assertNotIn("words", script(question))
        self.assertNotIn("next", script(question))
        self.assertEqual(script(question)["onMiss"], script(retry)["id"])
        self.assertIn("big enough", retry["name"])
        self.assertEqual(after_reply(rows, question), model)
        self.assertEqual((model["actor"], model["name"]), ("Pia", "Is there room for two?"))
        self.assertEqual(script(question)["mistakes"]["hint"], "✓ " + model["name"])
        self.assertEqual(script(question)["mistakes"]["hintAfter"], 2)
        self.assertEqual({script(a)["next"] for a in question["actions"]}, {script(clerk)["id"]})
        self.assertEqual(clerk["actor"], "Clerk")
        self.assertIn("Who's going", clerk["name"])
        self.assertIn("sister", lines("s85", 2)[0]["name"])
        self.assertIn(model["name"], lines("s85", 6)[1]["name"])
        self.assertNotIn(model["name"], " ".join(row["name"] for row in rows[:-3]))
        forms = accepted(question)
        self.assertEqual(len(forms), len(question["actions"]))
        for good in ("Is there room for two?", "Is it big enough for 2 people?",
                     "Can two people sleep in it?", "Will we both fit?",
                     "Are you sure there's room for two?"):
            self.assertIn(answer_key(good), forms)
        for bad in ("Two.", "Is there room for one?", "It's too small.", "How much is it?"):
            self.assertNotIn(answer_key(bad), forms)

    def test_short_path_still_requires_a_polite_request(self):
        audit.check_story("g_tent_for_two")
        self.assertTrue(all(inspect("g_tent_for_two").values()))
        rows = lines("s85", 5)
        request, retry = rows[2:4]
        self.assertIn("Politely", request["name"])
        self.assertNotIn("exchange", request["name"].lower())
        self.assertEqual((request["dialogType"], request["replyActor"]), ("Write", "Pia"))
        self.assertEqual(script(request)["onMiss"], script(retry)["id"])
        self.assertEqual(retry["actor"], "Pia")
        self.assertIn("Could I", retry["name"])
        self.assertEqual(script(request)["mistakes"]["hintAfter"], 2)
        forms = accepted(request)
        self.assertTrue(all(len(ans.split()) >= 3 for ans in forms))
        self.assertFalse({"exchange", "an exchange", "refund", "can i have a refund",
                          "can i have a smaller tent", "i want to exchange it"} & forms)
        for good in ("An exchange, please.", "Could I have a larger tent instead?",
                     "Could I exchange this tent for a bigger one, please?",
                     "Please exchange it.", "Can I get the big one, please?",
                     "I'd like another one, please.", "Could I have the other one, please?",
                     "Can I exchange it for a tent for two?", "Could you give me the big one instead?",
                     "Could I exchange this tent for a two-person tent?", "Can I get the other one?",
                     "I would like to exchange it.", "I'd like to exchange it."):
            self.assertIn(answer_key(good), forms)
        self.assertIn("set it up", after_reply(rows, request)["name"])
        for row in (request, lines("s85", 1)[4]):
            word, = script(row)["results"]["words"]
            self.assertEqual(word["name"], row["actions"][0]["name"])
            self.assertEqual(word["translates"], row["actions"][0]["translates"])
            for answer in row["actions"]:
                self.assertEqual({t["lang"] for t in answer["translates"]}, audit.REQUIRED)


if __name__ == "__main__":
    unittest.main()
