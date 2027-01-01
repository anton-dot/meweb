"""Two ways to answer, with one consequence and no bypass by skipping speech."""
import unittest

from story_transfer import State, inspect, scene
from test_story_actions import accepted, lines, script
from test_story_genres import after_reply, answer_key


class Transfer09(unittest.TestCase):
    def test_all_paths_require_the_target(self):
        for key in ("g_wordsmith", "g_mirror_republic", "g_second_adam",
                    "g_city_below", "g_borrowed_lives"):
            with self.subTest(story=key):
                self.assertTrue(all(inspect(key).values()))

    def test_skip_speech_means_type_the_same_reply(self):
        for folder, chapter, speaker, payoff, good, bad in (
            ("ws", 7, "Pru", "lent me", "take your time", "you have no time"),
            ("cb", 6, "Yusuf", "wrenches", "the fountain ran dry because the pipe broke",
             "the fountain is dry because the pipe is dry"),
        ):
            with self.subTest(story=folder):
                rows = lines(folder, chapter)
                talk, write = (r for r in rows if r["actions"])
                self.assertEqual((talk["dialogType"], write["dialogType"]), ("Talk", "Write"))
                self.assertIs(after_reply(rows, talk), write)
                self.assertEqual(script(talk)["next"], script(write)["id"])
                self.assertNotEqual(script(talk)["onMiss"], script(write)["onMiss"])
                self.assertEqual(accepted(write), accepted(talk))
                self.assertIn(good, accepted(write))
                self.assertNotIn(bad, accepted(write))
                self.assertTrue(all(s.reply and s.phrase for s in scene(rows, {State()})))
                response = after_reply(rows, write)
                self.assertIn(payoff, response["name"])
                self.assertEqual({script(a)["next"] for a in talk["actions"]}, {script(response)["id"]})
                self.assertTrue(all("next" not in script(a) for a in write["actions"]))
                self.assertEqual(script(write)["results"], script(talk)["results"])
                for task in (talk, write):
                    self.assertEqual(task["replyActor"], speaker)
                    self.assertTrue(accepted(task).isdisjoint(answer_key(r["name"])
                                                             for r in rows[:rows.index(task)]))
                    self.assertFalse(script(task)["mistakes"]["penalty"])
                    self.assertEqual(script(task)["mistakes"]["hintAfter"], 2)
                    self.assertNotIn("words", script(task))

    def test_now_is_a_valid_time_but_waiting_is_not_required(self):
        task = lines("mr", 6)[5]
        self.assertIn("when", task["name"])
        self.assertNotIn("now", task["name"])
        self.assertTrue({"you can let them through now", "you can open the gates right now",
                         "you may let the medics through immediately"} <= accepted(task))
        self.assertFalse({"you can wait until noon", "you have to wait until noon",
                          "you must open the gates now"} & accepted(task))

    def test_adam_can_specify_the_gesture(self):
        task = lines("sa", 7)[5]
        self.assertTrue({"can you nod your head when i should come in",
                         "could you give me a nod when i need to start"} <= accepted(task))
        self.assertFalse({"can you nod your head when you start",
                          "could you nod when i stop"} & accepted(task))

    def test_an_overnight_loan_can_end_in_the_morning(self):
        task = lines("bl", 7)[7]
        self.assertNotIn("tomorrow", task["name"])
        self.assertNotIn("morning", task["name"])
        self.assertTrue({"provided you bring it back in the morning you can borrow it",
                         "yes provided you return it in the morning"} <= accepted(task))
        self.assertFalse({"yes provided you return it", "yes provided i get it back next week",
                          "yes bring it back tomorrow", "provided you bring it back tomorrow"}
                         & accepted(task))
