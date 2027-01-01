"""Quantities, two meanings of stop and an on-air request for help."""
import unittest

import check_story_translations as audit
from story_transfer import inspect
from test_story_actions import accepted, lines, script
from test_story_genres import after_reply


class TransferTwentyEight(unittest.TestCase):
    def test_ben_needs_a_load_in_bags(self):
        rows = lines("s95", 5)
        forms = accepted(rows[1])
        self.assertIn("ben could you pick up three bags of flour", forms)
        self.assertIn("we need three bags of flour ben", forms)
        self.assertNotIn("ben could you pick up six bags of flour", forms)
        self.assertEqual(script(after_reply(rows, rows[1]))["puzzle"]["kind"], "pack")

    def check_voice(self, rows, actor):
        i = next(j for j, r in enumerate(rows) if r["dialogType"] == "Talk")
        voice, retry, written, help_, result = rows[i:i + 5]
        self.assertEqual(written["dialogType"], "Write")
        self.assertEqual(accepted(voice), accepted(written))
        self.assertEqual(script(voice)["next"], script(written)["id"])
        self.assertEqual({script(a)["next"] for a in voice["actions"]}, {script(result)["id"]})
        self.assertIs(after_reply(rows, written), result)
        for task, hint in ((voice, retry), (written, help_)):
            self.assertEqual(task["replyActor"], actor)
            self.assertEqual(script(task)["onMiss"], script(hint)["id"])
            self.assertFalse(script(task)["mistakes"]["penalty"])
            self.assertEqual(script(task)["mistakes"]["hintAfter"], 2)
        return accepted(voice), result

    def test_stop_pedaling_then_stop_to_tell_liv(self):
        forms, jump = self.check_voice(lines("s96", 5), "Liv")
        self.assertIn("gus you can finally stop pedaling", forms)
        self.assertNotIn("gus you can finally stop to pedal", forms)
        self.assertIn("jumps off", jump["name"])
        reasons = accepted(lines("s96", 6)[4])
        self.assertIn("i stopped to tell you i forgot to turn off the coffee maker", reasons)
        self.assertNotIn("i stopped turning off the coffee maker", reasons)
        self.assertTrue(forms.isdisjoint(reasons))

    def test_mae_can_explain_the_task_in_first_person(self):
        forms = accepted(lines("s98", 5)[6])
        self.assertIn("i meant it'd be easy for me to get you to come down", forms)
        self.assertNotIn("i meant it'd be hard for me to get you to come down", forms)
        self.assertNotIn("i meant you could have some cake", forms)

    def test_broadcast_and_text_have_the_same_evidence(self):
        rows = lines("s99", 5)
        forms, step = self.check_voice(rows, "Ellie")
        self.assertEqual(script(rows[2])["audio"]["effect"], "mic.mp3")
        self.assertIn("lily told me his tail has a yellow star on it", forms)
        self.assertIn("she said that its tail had a yellow star on it", forms)
        self.assertNotIn("lily told me his tail has a blue star on it", forms)
        self.assertNotIn("his tail has a yellow star on it", forms)
        self.assertNotIn("yellow star", " ".join(r["name"] for r in rows[:7]))
        self.assertIn("step back", step["name"])
        self.assertIs(rows[8], step)
        self.assertEqual(script(rows[10])["search"]["targets"], ["tail"])

    def test_ferry_passengers_need_the_first_word(self):
        forms = accepted(lines("s100", 5)[3])
        self.assertIn("why not pause as soon as the yellow light comes on", forms)
        self.assertIn("what if we stop playing when the light turns on", forms)
        self.assertNotIn("why not pause when the light goes out", forms)
        self.assertNotIn("what if we stop playing after the chime", forms)

    def test_required_replies_for_each_story(self):
        for key in ("g_giant_pancake", "g_keep_pedaling", "g_when_pigs_fly",
                    "g_fountain_whale", "g_tour_by_ferry"):
            with self.subTest(story=key):
                audit.check_story(key)
                self.assertEqual(inspect(key), dict(reply=True, phrase=True, ordered=True))
