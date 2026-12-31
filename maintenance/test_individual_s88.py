"""A Haircut for Pepper. Two shops, two bookings, one family photo."""
import json
import unittest

import check_story_translations as audit
from story_actions import sequence
from test_story_actions import accepted, script
from test_story_genres import after_reply, answer_key, scenes


KEY = "g_pepper_haircut"
DOORS = "/story/s88/img/doors.webp"


class Pepper(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.game = audit.read(f"module/{KEY}.json")
        cls.chapters = [d for _, d in scenes(KEY)]
        cls.rows = [d["items"] for d in cls.chapters]

    def test_keep_the_two_original_times_apart(self):
        self.assertEqual(list(sequence(KEY)), ["choice", "search", "words", "write"])
        street, mirror = self.rows[:2]
        self.assertIn("move your family photo to noon", street[1]["name"])
        self.assertIn("haircut is at two", street[2]["name"])
        booking = mirror[5]
        self.assertEqual(booking["replyActor"], "Alex")
        self.assertIn("for what time", booking["name"])
        self.assertFalse(any("two" in r["name"] for r in mirror[:5]))
        self.assertEqual(accepted(booking), {"we booked a haircut for two o'clock"})
        yes, no = booking["actions"]
        self.assertEqual(no["name"], "We booked a haircut for noon.")
        self.assertFalse(no["isCorrect"])
        self.assertTrue(all(x["name"] != y["name"] for x, y in zip(yes["translates"], no["translates"])))
        self.assertEqual(script(booking)["onMiss"], script(mirror[6])["id"])
        self.assertIn("legs", after_reply(mirror, booking)["name"])

    def test_same_storefront_on_a_miss_and_on_return(self):
        self.assertEqual(self.chapters[0]["bg"], DOORS)
        shops = self.rows[2]
        self.assertIn("keep the chair warm", shops[6]["name"])
        step = script(shops[8])
        self.assertEqual(step["search"]["image"], DOORS)
        self.assertEqual(step["search"]["targets"], ["groomer"])
        self.assertNotIn("replyActor", shops[8])
        self.assertEqual({r["bg"] for r in shops[8:]}, {DOORS})
        wrong = {script(r)["id"]: r["name"] for r in shops[9:]}
        self.assertEqual(set(step["onMiss"].values()), set(wrong))
        self.assertIn("chair", wrong[step["onMiss"]["barber"]])
        self.assertIn("two signs", wrong[step["onMiss"]["*"]])
        self.assertIn("early", self.rows[3][0]["name"])

    def test_choose_a_start_time_not_just_a_morning_appointment(self):
        guided = self.rows[3][3]
        self.assertEqual(" ".join(script(guided)["words"]), "Can we move Pepper's appointment?")
        rows = self.rows[4]
        self.assertIn("eleven thirty or at ten", rows[0]["name"])
        self.assertIn("takes an hour", rows[0]["name"])
        self.assertIn("noon", rows[1]["name"])
        prompt = rows[2]
        self.assertIn("when to start", prompt["name"])
        self.assertNotIn("words", script(prompt))
        self.assertEqual((prompt["dialogType"], prompt["meta"]), ("Write", "sentenceCheck"))
        for i, row in [(1, self.rows[1][5]), (3, guided), (4, prompt)]:
            self.assertEqual(row["replyActor"], "Alex")
            self.assertIn("Alex", {a["id"] for a in self.chapters[i]["actors"] if a["image"]})
            help_rule = script(row)["mistakes"]
            self.assertEqual(help_rule["hintAfter"], 2)
            self.assertEqual(help_rule["hint"], "✓ " + row["actions"][0]["name"])
            self.assertEqual(set(self.game["storyTranslations"][help_rule["hint"]]), audit.LANGS)
        answers = accepted(prompt)
        self.assertEqual(len(answers), len(prompt["actions"]))
        self.assertTrue(all("ten" in s.split() or "10" in s for s in answers))
        for ok in ["Can we move Pepper's appointment to ten?", "Could you move his appointment to 10?",
                   "Could we start at 10:00?", "Can we come in at ten?", "Would ten work?",
                   "Can you cut Pepper's hair at ten?", "Could you give Pepper a haircut at ten?"]:
            self.assertIn(answer_key(ok), answers)
        for miss in ["Ten", "Could we start at eleven thirty?", "Can we move his appointment to 11:30?",
                     "Could you give Pepper a haircut before noon?", "Can we come in this morning?",
                     "Can we move Pepper's appointment?", "Can you cut his hair at noon?"]:
            self.assertNotIn(answer_key(miss), answers)
        self.assertEqual(script(prompt)["onMiss"], script(rows[3])["id"])
        self.assertIn("twelve thirty", rows[3]["name"])
        self.assertIn("by eleven", after_reply(rows, prompt)["name"])
        self.assertIn("hour", rows[5]["name"])

    def test_two_haircuts_one_style(self):
        end = self.chapters[5]
        rows = end["items"]
        self.assertEqual(end["bg"], "/story/s88/bg/chair.webp")
        self.assertIn("still warm", rows[0]["name"])
        self.assertEqual([r["name"] for r in rows[2:4]], ["How many legs?", "Two."])
        self.assertEqual(script(rows[3])["audio"]["effect"], "chair.mp3")
        self.assertEqual(rows[4]["image"], "/story/s88/bg/06.webp")
        self.assertEqual(rows[4]["optionalCardEffects"]["enter"]["type"], "curtain")
        self.assertEqual(script(rows[4])["audio"]["effect"], "snip.mp3")
        photo = rows[5]
        self.assertEqual(photo["actor"], "")
        self.assertEqual(photo["name"], "Noon. Two haircuts. One style.")
        self.assertEqual(photo["image"], "/story/s88/bg/family.webp")
        self.assertNotIn(photo["image"], json.dumps([self.game, self.chapters[:5], rows[:5], end["actors"]]))
        self.assertEqual(photo["optionalEffects"][0]["type"], "flash")
        self.assertEqual(script(photo)["audio"]["effect"], "camera.mp3")
        self.assertFalse(any(r["actions"] for r in rows))
