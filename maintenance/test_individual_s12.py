"""Identity for Sale. Who owns a face, an address and a recording?"""
import json
import unittest

import check_story_translations as audit
from story_actions import sequence
from test_story_actions import accepted, lines, scene, script
from test_story_genres import after_reply


KEY = "g_identity_for_sale"


class IdentityForSale(unittest.TestCase):
    def test_only_the_notes_are_allowed(self):
        audit.check_story(KEY)
        self.assertEqual(list(sequence(KEY)), "choice words identify write".split())
        for chapter in range(1, 7):
            cast = {p["id"]: p for p in scene("s12", chapter)["actors"]}
            self.assertTrue(cast["Ray"]["image"].endswith("/ray.webp"))
            self.assertTrue(cast["Tess"]["image"].endswith("/tess.webp"))
            self.assertFalse(cast["Ray"]["isRight"])
            self.assertTrue(cast["Tess"]["isRight"])
        rows = lines("s12", 2)
        permission, = (r for r in rows if r["actions"])
        self.assertEqual(permission["replyActor"], "Ray")
        self.assertEqual(accepted(permission), {"you can record me for your notes only"})
        self.assertIn("voice sample", permission["name"])
        self.assertEqual(script(permission)["onMiss"], script(rows[-3])["id"])
        self.assertIn("withdraw your consent", after_reply(rows, permission)["name"])
        active = rows[-1]
        self.assertNotIn(active["image"], json.dumps(rows[:-1]))
        self.assertTrue(active["image"].endswith("/live.webp"))
        self.assertEqual(active["optionalCardEffects"]["enter"]["type"], "pulse")
        self.assertEqual(script(active)["audio"]["effect"], "record.mp3")

    def test_the_customers_keep_their_addresses(self):
        proof = lines("s12", 4)
        self.assertIn("twin brother", proof[1]["name"])
        self.assertIn("doesn't cover me", proof[3]["name"])
        rule, = (r for r in proof if "words" in script(r))
        self.assertEqual(rule["replyActor"], "Ray")
        self.assertEqual(" ".join(script(rule)["words"]), "You can look at it, but you can't copy it.")
        self.assertIn("phone away", after_reply(proof, rule)["name"])
        disclose, = (r for r in proof if "puzzle" in script(r))
        self.assertEqual(script(disclose)["puzzle"]["answer"], "2:15 PM — Distance only")
        self.assertNotIn("replyActor", disclose)
        self.assertTrue(after_reply(proof, disclose)["image"].endswith("/log.webp"))

    def test_a_rejection_stops_the_microphone_before_a_new_offer(self):
        meeting = scene("s12", 5)
        rows = meeting["items"]
        active = lines("s12", 2)[-1]["image"]
        self.assertIn("separate accounts", rows[4]["name"])
        self.assertIn("scan is gone", rows[4]["name"])
        task, = (r for r in rows if r["actions"])
        self.assertEqual(task["image"], active)
        self.assertEqual(task["replyActor"], "Ray")
        self.assertEqual((task["meta"], task["dialogType"]), ("sentenceCheck", "Write"))
        self.assertNotIn("words", script(task))
        for prompt in [task, *task["translates"]]:
            self.assertIn("withdraw", prompt["name"])
            self.assertIn("consent", prompt["name"])
            self.assertNotIn("record", prompt["name"])
        forms = accepted(task)
        self.assertEqual(len(forms), len(task["actions"]))
        self.assertTrue({"i withdraw my consent to being recorded",
                         "tess i'm withdrawing my consent for you to keep recording me",
                         "i am withdrawing my consent for you to continue recording our conversation",
                         "i withdraw my consent to being recorded so please stop"} <= forms)
        self.assertFalse({"i withdraw my consent", "i withdraw consent to scan my face",
                          "i am going to withdraw my consent to being recorded"} & forms)
        self.assertEqual(script(task)["onMiss"], script(rows[6])["id"])
        self.assertIn("microphone", rows[6]["name"])
        stop = after_reply(rows, task)
        self.assertNotIn(stop["image"], json.dumps([meeting["actors"], meeting["bg"], rows[:7]]))
        self.assertTrue(stop["image"].endswith("/off.webp"))
        self.assertEqual(script(stop)["audio"]["effect"], "stop.mp3")
        self.assertEqual(rows[-1]["bg"], stop["image"])
        self.assertIn("another year", rows[-2]["name"])
        self.assertIn("Tomorrow's not for sale", rows[-1]["name"])

    def test_same_scanner_reads_the_bag_the_next_day(self):
        lobby, return_visit = scene("s12", 1), scene("s12", 6)
        old, new = lobby["items"], return_visit["items"]
        self.assertEqual(lobby["bg"], return_visit["bg"])
        self.assertEqual(old[0]["actor"], new[1]["actor"])
        self.assertEqual(new[1]["actor"], "Gate")
        self.assertIn("registered owner", old[0]["name"])
        self.assertEqual(script(old[0])["audio"], script(new[0])["audio"])
        self.assertEqual(new[0]["image"], old[3]["image"])
        self.assertIn("scans the bag", new[0]["name"])
        self.assertIn("keep your face", new[1]["name"])
        self.assertTrue(new[1]["image"].endswith("/green.webp"))
        self.assertTrue(new[2]["image"].endswith("/06.webp"))
        self.assertIn("give the cereal a chance", new[-1]["name"])
