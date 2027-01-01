"""The crew, the studio and three replies whose meaning survives paraphrase."""
import itertools
import unittest

import check_story_translations as audit
from story_transfer import inspect, scene as walk, State
from test_story_actions import accepted, lines, script, writing
from test_story_genres import after_reply


class Transfer13(unittest.TestCase):
    def test_old_footage_and_the_crossing(self):
        rows = lines("s11", 4)
        task, retry, response = rows[-3:]
        self.assertIn("each way", task["name"])
        self.assertNotIn("replyActor", task)
        self.assertEqual(script(task)["onMiss"], script(retry)["id"])
        self.assertIn("both trips", retry["name"])
        self.assertIs(after_reply(rows, task), response)
        self.assertIn("apples", response["name"])
        board = script(task)["puzzle"]
        self.assertEqual(board["kind"], "supplies")
        labels = audit.read("module/g_after_the_signal.json")["storyTranslations"]
        self.assertEqual(board["units"], ["Batteries", "Apples", "Pockets"])
        self.assertEqual(board["min"], [4, 3, 2])
        self.assertEqual(board["max"], board["min"])
        self.assertEqual(board["hint"], script(task)["mistakes"]["hint"])
        for key in [board["hint"], *board["units"], *(x["name"] for x in board["items"])]:
            self.assertEqual(labels[key].keys(), audit.LANGS)

        def solves(moves):
            chosen = set()
            for i in moves:
                self.assertEqual(board["items"][i].get("stock", 1), 1)
                chosen.symmetric_difference_update([i])
            totals = [sum(board["items"][i]["values"][j] for i in chosen)
                      for j in range(len(board["units"]))]
            return totals == board["min"]

        plans = [items for n in range(5) for items in itertools.combinations(range(4), n)
                 if solves(items)]
        self.assertEqual(plans, [(1, 2)])
        self.assertTrue(solves(board["demo"]))
        self.assertTrue(solves([0, 1, 0, 2]))
        self.assertFalse(solves([0, 1]))

    def test_each_path_asks_the_producer_before_the_countdown(self):
        rows = lines("s11", 6)
        talk, miss, write, retry, response = rows[2:7]
        self.assertEqual((talk["dialogType"], write["dialogType"]), ("Talk", "Write"))
        self.assertEqual(script(talk)["onMiss"], script(miss)["id"])
        self.assertEqual(script(write)["onMiss"], script(retry)["id"])
        self.assertEqual(script(talk)["next"], script(write)["id"])
        self.assertEqual({script(a)["next"] for a in talk["actions"]}, {script(response)["id"]})
        self.assertIs(after_reply(rows, write), response)
        self.assertEqual(accepted(talk), accepted(write))
        self.assertEqual(script(talk)["results"], script(write)["results"])
        self.assertTrue(all(s.reply and s.phrase for s in walk(rows, {State()})))
        self.assertIn("three, two", response["name"])
        self.assertFalse(any(r["actions"] for r in rows[6:]))

    def test_answer_the_person_in_front_of_you(self):
        self.assertNotIn("steer", lines("s10", 5)[4]["name"])
        self.assertIn("i'll row provided you take the wheel later", writing("s10", 5))
        self.assertNotIn("you row provided i take the wheel", writing("s10", 5))
        self.assertTrue({"i withdraw my consent please stop recording",
                         "stop recording me i withdraw my consent"} <= writing("s12", 5))
        self.assertFalse({"i withdraw my consent", "please stop recording"} & writing("s12", 5))
        self.assertTrue({"the roof might collapse let's stay here together",
                         "the roof may cave in let's stay here"} <= writing("s13", 5))
        self.assertNotIn("the roof might collapse let's go back", writing("s13", 5))
        report = writing("s14", 6)
        self.assertIn("this room may have been a memorial to those who died at sea", report)
        self.assertNotIn("this room was a memorial to those who died at sea", report)

    def test_required_reply_on_each_path(self):
        for key in ("g_the_pirates_contract", "g_after_the_signal", "g_identity_for_sale",
                    "g_one_day_in_pompeii", "g_the_empty_tomb"):
            with self.subTest(story=key):
                self.assertTrue(all(inspect(key).values()))
