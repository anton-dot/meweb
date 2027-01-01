"""Follow-up questions, a spoken promise and a time-specific invitation."""
import unittest

import check_story_translations as audit
from story_transfer import inspect
from test_story_actions import accepted, lines, script
from test_story_genres import after_reply


class TransferTwentySeven(unittest.TestCase):
    def test_idas_name_does_not_disclose_the_recorder(self):
        rows = lines("s90", 5)
        answers = accepted(rows[3])
        self.assertIn("ida could you tell me what you had in your bag", answers)
        self.assertIn("what did you pack in it ida", answers)
        self.assertNotIn("what color are the handles ida", answers)
        self.assertFalse(any("recorder" in a for a in answers))
        self.assertIn("recorder", after_reply(rows, rows[3])["name"])

    def test_kim_can_answer_joe_during_the_call_or_by_text(self):
        rows = lines("s91", 5)
        call, voice, retry, written, help_, splash = rows[4:]
        self.assertEqual(script(call)["listen"], "call")
        self.assertEqual((voice["dialogType"], written["dialogType"]), ("Talk", "Write"))
        self.assertEqual(accepted(voice), accepted(written))
        self.assertEqual(script(voice)["next"], script(written)["id"])
        self.assertEqual({script(a)["next"] for a in voice["actions"]}, {script(splash)["id"]})
        self.assertIs(after_reply(rows, written), splash)
        for task, hint in ((voice, retry), (written, help_)):
            self.assertEqual(task["replyActor"], "Kim")
            self.assertNotIn("jacket", task["name"])
            self.assertEqual(script(task)["onMiss"], script(hint)["id"])
            self.assertFalse(script(task)["mistakes"]["penalty"])
            self.assertEqual(script(task)["mistakes"]["hintAfter"], 2)
        self.assertEqual(script(splash)["audio"]["effect"], "splash.mp3")
        self.assertIn("sure i'll bring all four life jackets", accepted(voice))
        self.assertIn("ok i'm gonna bring 4 life jackets", accepted(written))
        self.assertNotIn("sure i'll bring four paddles", accepted(voice))
        self.assertNotIn("sure i'll bring three life jackets", accepted(voice))

    def test_nell_must_still_identify_the_crown(self):
        rows = lines("s92", 5)
        forms = accepted(rows[3])
        self.assertIn("quick return the crown with the red stone", forms)
        self.assertIn("put the crown with a red jewel back now", forms)
        self.assertNotIn("quick return a crown with a red jewel", forms)
        self.assertNotIn("quick return the crown with the blue stone", forms)
        self.assertEqual(script(after_reply(rows, rows[3]))["puzzle"]["kind"], "identify")

    def test_finder_uses_past_simple_in_an_embedded_question(self):
        answers = accepted(lines("s93", 5)[3])
        self.assertIn("do you remember where you found the ring", answers)
        self.assertIn("can you remember exactly where you picked it up", answers)
        self.assertNotIn("do you remember where did you find the ring", answers)
        self.assertNotIn("do you remember where you saw it", answers)

    def test_invitation_as_a_question_contains_all_three_clues(self):
        answers = accepted(lines("s94", 5)[6])
        self.assertIn("would you like to join me at dawn on the first saturday in may", answers)
        self.assertIn("can you come on the first saturday of may at sunrise", answers)
        self.assertNotIn("can you come on the first saturday of may", answers)
        self.assertNotIn("can you come on the last saturday of may at dawn", answers)

    def test_independent_replies_on_every_route(self):
        for key in ("g_talking_bag", "g_floating_picnic", "g_frog_crown",
                    "g_magpie_alibi", "g_five_minute_market"):
            with self.subTest(story=key):
                audit.check_story(key)
                self.assertEqual(inspect(key), dict(reply=True, phrase=True, ordered=True))
