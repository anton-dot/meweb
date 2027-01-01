"""Short requests, a remembered scarf and the new order after the timer."""
import unittest

from story_transfer import State, inspect, scene as walk
from test_story_actions import accepted, lines, script, writing
from test_story_genres import after_reply, answer_key


class Transfer24(unittest.TestCase):
    def test_order_on_both_scarf_paths_and_when_voice_is_skipped(self):
        for key in ("g_two_sevens", "g_milos_sock", "g_grandpas_beach",
                    "g_scared_of_people", "g_candle_mixup"):
            with self.subTest(story=key):
                self.assertTrue(all(inspect(key).values()))

    def test_specific_questions_and_brief_alternatives(self):
        for folder, chapter, correct, wrong in (
                ("s70", 5, "Which door do I take to get backstage?", "Which door leads to Room 7?"),
                ("s70", 5, "Which way?", "Where's the stage?"),
                ("s71", 4, "Did you see a dog run by with a red sock?", "Did you see a dog run by?"),
                ("s72", 4, "Can I use my bucket?", "Can I use my umbrella?"),
                ("s72", 4, "My bucket, please.", "Bucket!"),
                ("s73", 5, "I won't let go of your scarf.", "Yes, I will.")):
            with self.subTest(reply=correct):
                answers = writing(folder, chapter)
                self.assertIn(answer_key(correct), answers)
                self.assertNotIn(answer_key(wrong), answers)

    def test_boo_does_not_give_mia_the_promise_to_copy(self):
        rows = lines("s73", 5)
        answers = writing("s73", 5)
        self.assertIn("i won't let go", answers)
        for row in rows[:5]:
            self.assertTrue(answers.isdisjoint(answer_key(s) for s in row["name"].split(".")))

    def test_phone_question_adds_item_to_title_and_leads_to_one_listen(self):
        rows = lines("s74", 5)
        voice, typed = [r for r in rows if r["dialogType"] in ("Talk", "Write")]
        call = after_reply(rows, typed)
        self.assertEqual(script(call)["listen"], "call")
        self.assertEqual(script(voice)["next"], script(typed)["id"])
        self.assertEqual({script(a)["next"] for a in voice["actions"]}, {script(call)["id"]})
        self.assertEqual(accepted(voice), accepted(typed))
        self.assertIn("thirteen or thirty balloons", accepted(voice))
        self.assertIn("30 or 13 balloons", accepted(voice))
        self.assertNotIn("thirteen or thirty", accepted(voice))
        self.assertNotIn("thirteen or thirty candles", accepted(typed))
        self.assertTrue(all(s.reply and s.phrase for s in walk(rows, {State()})))
        for task in (voice, typed):
            self.assertEqual(script(task)["onMiss"], script(rows[rows.index(task)+1])["id"])
            self.assertEqual(script(task)["mistakes"]["hintAfter"], 2)
            self.assertEqual(task["replyActor"], "Jo")
            self.assertNotRegex(task["name"].lower(), "13|30|thirteen|thirty")
