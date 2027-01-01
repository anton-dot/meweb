"""My Boss Is a Robot. Two quiet mornings and one worthwhile meeting."""
import json
import unittest

import check_story_translations as audit
from story_actions import sequence
from test_story_actions import accepted, lines, scene, script
from test_story_genres import after_reply


KEY = "g_my_boss_is_a_robot"


class MyBossIsARobot(unittest.TestCase):
    def test_earlier_and_later_are_both_two_hours(self):
        audit.check_story(KEY)
        self.assertEqual(list(sequence(KEY)), "choice words write write".split())
        start = lines("s29", 1)
        self.assertIn("push them back", start[3]["name"])
        self.assertIn("until Monday", start[-2]["name"])
        office = lines("s29", 2)
        ask, = (r for r in office if r["actions"])
        before = " ".join(r["name"] for r in office[:office.index(ask)])
        self.assertIn("at noon", before)
        self.assertIn("morning to prep", before)
        self.assertIn("eleven to one", before)
        self.assertIn("by seven tonight", ask["name"])
        self.assertEqual({a["name"] for a in ask["actions"]},
                         {"Could we move it up two hours?", "Could we push it back two hours?"})
        self.assertEqual(accepted(ask), {"could we push it back two hours"})
        self.assertIn("earlier would be ten", office[office.index(ask)+1]["name"])
        self.assertIn("Two it is", after_reply(office, ask)["name"])
        hint = script(ask)["mistakes"]["hint"]
        labels = audit.read(f"module/{KEY}.json")["storyTranslations"]
        self.assertEqual(set(labels[hint]), audit.LANGS)
        self.assertEqual(hint, "✓ " + script(ask)["results"]["words"][0]["name"])

    def test_cal_learns_when_to_keep_quiet(self):
        alarms = lines("s29", 3)
        self.assertIn("All twelve", alarms[2]["name"])
        self.assertEqual(script(alarms[2])["audio"], script(lines("s29", 2)[-1])["audio"])
        deadline = lines("s29", 4)
        ask, = (r for r in deadline if r["actions"])
        self.assertIn("Monday and Tuesday", deadline[2]["name"])
        self.assertEqual(deadline[2]["optionalCardEffects"]["enter"]["type"], "ink")
        self.assertEqual(" ".join(script(ask)["words"]), "Could we have until Tuesday to finish the app?")
        self.assertIn("due Tuesday", after_reply(deadline, ask)["name"])
        self.assertTrue(deadline[-1]["image"].endswith("/quiet.webp"))
        self.assertNotIn("effect", script(deadline[-1])["audio"])
        reminder = scene("s29", 5)
        rows = reminder["items"]
        self.assertEqual(rows[0]["image"], reminder["bg"])
        self.assertEqual(script(rows[0])["audio"]["effect"], "ding.mp3")
        self.assertEqual(rows[0]["optionalCardEffects"]["enter"]["target"], "item")
        self.assertIn("birthday", rows[2]["name"])
        self.assertTrue(rows[3]["image"].endswith("/05.webp"))
        media = [reminder["actors"], reminder["bg"], rows[:3]]
        self.assertNotIn(rows[3]["image"], json.dumps(media))
        self.assertNotIn("Candle", reminder["name"])

    def test_the_support_team_gets_to_come_only_after_the_request(self):
        rows = lines("s29", 5)
        ask, = (r for r in rows if r["actions"])
        self.assertIn("at five", rows[rows.index(ask)-2]["name"])
        self.assertIn("gets off at six", rows[rows.index(ask)-1]["name"])
        for line in [ask, *ask["translates"]]:
            self.assertIn("move", line["name"])
            self.assertIn("meeting", line["name"])
        forms = accepted(ask)
        self.assertTrue({"could we move the meeting to six",
                         "can we move the meeting from five to six",
                         "could you move our meeting back an hour please",
                         "can you move the meeting one hour later",
                         "could we move the meeting to six pm"} <= forms)
        self.assertFalse({"we can move the meeting to six", "could we move the meeting up an hour",
                          "can you move the meeting to five"} & forms)
        self.assertIn("Six it is", after_reply(rows, ask)["name"])
        self.assertIn("whole support team", rows[-1]["name"])
        self.assertEqual(rows[-1]["image"], scene("s29", 6)["bg"])
        self.assertNotIn(rows[-1]["image"], json.dumps(rows[:-1]))

    def test_cal_closes_the_same_notebook_after_a_real_extension_request(self):
        office = lines("s29", 2)
        self.assertIn("little red notebook", office[4]["name"])
        self.assertTrue(office[4]["image"].endswith("/notes.webp"))
        roof = lines("s29", 6)
        self.assertIn("Tuesday, 6:55 p.m.", roof[2]["name"])
        self.assertIn("little red notebook", roof[2]["name"])
        self.assertIn("due in five minutes", roof[3]["name"])
        ask, = (r for r in roof if r["actions"])
        for line in [ask, *ask["translates"]]:
            self.assertIn("until", line["name"])
            self.assertNotIn("Wednesday", line["name"])
        forms = accepted(ask)
        self.assertTrue({"could i have until wednesday to email the notes",
                         "could you give me until wednesday to submit the notes",
                         "could i have until wednesday to send the notes",
                         "could you give me until wednesday to send you the notes",
                         "can we get until wednesday to send the meeting notes",
                         "would it be okay if i waited until wednesday to send the notes"} <= forms)
        self.assertTrue(all("until wednesday" in f and "notes" in f for f in forms))
        closed = after_reply(roof, ask)
        self.assertTrue(closed["image"].endswith("/close.webp"))
        self.assertNotIn(closed["image"], json.dumps(roof[:roof.index(closed)]))
        self.assertEqual(script(closed)["audio"]["effect"], "paper.mp3")
        self.assertIn("No notes", roof[-3]["name"])
        self.assertIn("nobody wanted to skip", roof[-1]["name"])

    def test_imani_keeps_the_turn_on_a_retry(self):
        for n in (2, 4, 5, 6):
            chapter = scene("s29", n)
            imani, = (a for a in chapter["actors"] if a["id"] == "Imani")
            self.assertTrue(imani["image"].endswith("/imani.webp"))
            rows = chapter["items"]
            ask, = (r for r in rows if r["actions"])
            self.assertEqual(ask["replyActor"], imani["id"])
            if n >= 5:
                self.assertEqual((ask["dialogType"], ask["meta"]), ("Write", "sentenceCheck"))
                self.assertEqual(len(accepted(ask)), len(ask["actions"]))
                self.assertNotIn("words", script(ask))
            retry = rows[rows.index(ask)+1]
            self.assertEqual(script(retry), {"id": script(ask)["onMiss"]})
            mistakes = script(ask)["mistakes"]
            self.assertEqual((mistakes["hintAfter"], mistakes["penalty"], mistakes["limit"]),
                             (2, False, 0))
