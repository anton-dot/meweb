"""New wordings must preserve order, a full date, a confession and a request."""
import unittest

from story_transfer import State, inspect, scene as walk
from test_story_actions import accepted, lines, script, writing
from test_story_genres import after_reply, answer_key


class Transfer26(unittest.TestCase):
    def test_no_route_skips_the_independent_replies(self):
        for key in ("g_left_shoes", "g_moving_day", "g_bubbles_in_the_hall",
                    "g_pepper_haircut", "g_reply_all"):
            with self.subTest(story=key):
                self.assertTrue(all(inspect(key).values()))

    def test_the_same_intent_in_a_new_formulation(self):
        for folder, correct, wrong in (
                ("s83", "Don't press the button until you move the lever to the right.",
                 "Don't move the lever to the right until you press the button."),
                ("s87", "I poured dish soap from the yellow bottle into the dishwasher.",
                 "I put the yellow bottle in the dishwasher."),
                ("s88", "Can we take the ten o'clock slot?", "Can we take the eleven thirty slot?"),
                ("s88", "Ten, please.", "Eleven thirty, please."),
                ("s89", "Could one of you bring the projector?", "Could one of you bring the laptop?")):
            with self.subTest(reply=correct):
                answers = writing(folder, 5)
                self.assertIn(answer_key(correct), answers)
                self.assertNotIn(answer_key(wrong), answers)

    def test_one_request_before_the_date_and_calendar(self):
        rows = lines("s86", 5)
        voice, typed = [r for r in rows if r["actions"]]
        date = after_reply(rows, typed)
        self.assertEqual((voice["dialogType"], typed["dialogType"]), ("Talk", "Write"))
        self.assertEqual(script(voice)["next"], script(typed)["id"])
        self.assertEqual({script(a)["next"] for a in voice["actions"]}, {script(date)["id"]})
        self.assertEqual(accepted(voice), accepted(typed))
        self.assertIn("June fifth", date["name"])
        self.assertEqual(script(rows[rows.index(date)+1])["puzzle"]["kind"], "identify")
        self.assertTrue(all(s.reply and s.phrase for s in walk(rows, {State()})))
        for task in (voice, typed):
            self.assertEqual(task["replyActor"], "Max")
            self.assertEqual(script(task)["onMiss"], script(rows[rows.index(task)+1])["id"])
            self.assertEqual(script(task)["mistakes"]["hintAfter"], 2)
            self.assertIn(answer_key("Could you read the full date on your screen?"), accepted(task))
            self.assertNotIn(answer_key("What month is it?"), accepted(task))
            self.assertNotRegex(task["name"].lower(), "full date|day and month|month and day|june")
