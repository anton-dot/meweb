"""The Five-Minute Market. Follow the calendar, write to the other fairy."""
import itertools
import json
import unittest

import check_story_translations as audit
from story_actions import sequence
from test_story_actions import accepted, script
from test_story_genres import after_reply, answer_key, scenes


KEY = "g_five_minute_market"


def clue(name):
    return f"/story/s94/img/{name}.webp"


def view(name):
    return f"/story/s94/bg/{name}.webp"


class DandelionPost(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.game = audit.read(f"module/{KEY}.json")
        cls.chapters = [d for _, d in scenes(KEY)]
        cls.rows = [d["items"] for d in cls.chapters]

    def test_the_old_wings_have_a_new_owner_before_the_market_opens(self):
        self.assertEqual(list(sequence(KEY)), ["choice", "place", "words", "write"])
        opening, field = self.rows[:2]
        self.assertEqual(opening[0]["optionalEffects"][0]["type"], "rain")
        self.assertEqual(opening[1]["optionalEffects"], [])
        self.assertIn("got bigger", opening[2]["name"])
        self.assertIn("little sister", opening[3]["name"])
        self.assertEqual(opening[3]["image"], view("sister"))
        self.assertIn("bigger wings", opening[-1]["name"])
        self.assertIn("at noon", field[2]["name"])
        self.assertNotIn(view("05"), json.dumps(self.chapters[:4]))
        self.assertNotIn(view("rise"), json.dumps(self.chapters[:4]))

    def test_same_calendar_on_first_look_retry_and_ticket(self):
        rows = self.rows[2]
        self.assertNotIn(view("03"), json.dumps(self.chapters))
        self.assertEqual(self.chapters[2]["bg"], clue("flowers"))
        self.assertEqual(rows[0]["image"], clue("flowers"))
        self.assertIn("Each row is a week", rows[2]["name"])
        for row in rows[1:5]:
            self.assertEqual(row["image"], clue("star"))
        for row in rows[1:4]:
            self.assertNotIn("top", row["name"])
            self.assertNotIn("first", row["name"])
        self.assertEqual(accepted(rows[3]), {"on the first saturday"})
        self.assertEqual(script(rows[3])["onMiss"], script(rows[4])["id"])
        self.assertEqual(after_reply(rows, rows[3])["image"], clue("dawn"))
        self.assertNotIn("replyActor", rows[8])
        step = script(rows[8])
        slots = step["puzzle"]["slots"]
        labels = [s["answer"] for s in slots]
        self.assertEqual(labels, ["White flowers", "Star", "Rising sun"])
        self.assertEqual([s["name"] for s in slots], ["in May", "on the first Saturday", "at dawn"])
        retries = {script(r)["id"]: r["image"] for r in rows[9:11]}
        for attempt in itertools.permutations(labels):
            if list(attempt) == labels:
                continue
            miss = next(i for i, value in enumerate(attempt) if value != labels[i])
            target = step["onMiss"][slots[miss]["name"]]
            self.assertEqual(retries[target], [clue("flowers"), clue("star")][miss])
        self.assertEqual(rows[11]["image"], clue("ticket"))
        self.assertEqual(script(rows[11])["audio"]["effect"], "pencil.mp3")
        self.assertEqual(rows[11]["optionalCardEffects"]["enter"]["type"], "ink")

    def test_an_alarm_for_today_then_a_full_invitation_for_next_year(self):
        clock, market = self.rows[3:5]
        self.assertIn("first ray of sunlight", clock[1]["name"])
        self.assertEqual(" ".join(script(clock[3])["words"]), "Wake me up at dawn.")
        task, retry = market[6:8]
        for chapter, row in [(2, self.rows[2][3]), (3, clock[3]), (4, task)]:
            self.assertEqual(row["replyActor"], "Nell")
            self.assertIn("Nell", {a["id"] for a in self.chapters[chapter]["actors"] if a["image"]})
            self.assertEqual(script(row)["mistakes"]["hintAfter"], 2)
        self.assertIn("seed", market[5]["name"])
        self.assertEqual(task["image"], view("note"))
        self.assertIn("one sentence", task["name"])
        self.assertNotIn("words", script(task))
        self.assertNotIn(clue("ticket"), json.dumps(market[:7]))
        self.assertEqual(script(task)["onMiss"], script(retry)["id"])
        self.assertEqual(retry["image"], clue("ticket"))
        self.assertEqual(after_reply(market, task), market[8])
        answers = accepted(task)
        self.assertEqual(len(answers), len(task["actions"]))
        for text in ("Come at dawn on the first Saturday in May.",
                     "Come to the market on the first Saturday of May at dawn.",
                     "Meet me at sunrise on the first Saturday of May.",
                     "Let's meet on the first Saturday in May at dawn.",
                     "Come with me at dawn on the first Saturday in May.",
                     "Next year, come to the market on the first Saturday in May when the sun rises."):
            self.assertIn(answer_key(text), answers)
        for text in ("At dawn on the first Saturday in May.",
                     "Come on dawn at the first Saturday in May.",
                     "Come on the first Saturday at dawn.",
                     "Come on the first Saturday in May.",
                     "Come at dawn on the last Saturday in May.",
                     "Come at noon on the first Saturday in May."):
            self.assertNotIn(answer_key(text), answers)
        for group in [*self.rows[:4], market[:7]]:
            self.assertTrue(answers.isdisjoint(answer_key(r["name"]) for r in group))

    def test_the_letter_arrives_before_chip_wakes_up(self):
        market, tree = self.rows[4:]
        delivered, close = market[-2:]
        self.assertNotIn(view("mail"), json.dumps([self.game, self.chapters[:4], market[:-2]]))
        self.assertEqual(delivered["image"], view("mail"))
        self.assertIn("her sister", delivered["name"])
        self.assertEqual(delivered["optionalCardEffects"]["enter"]["type"], "float")
        self.assertEqual(script(delivered)["audio"]["effect"], "wind.mp3")
        self.assertIn("shops close", close["name"])
        self.assertEqual(close["bg"], view("tree"))
        self.assertEqual(self.chapters[5]["bg"], close["bg"])
        self.assertNotIn(view("06"), json.dumps([*self.chapters[:5], tree[:2]]))
        self.assertEqual(tree[2]["bg"], view("06"))
        self.assertEqual(script(tree[2])["audio"]["effect"], "snore.mp3")
        self.assertEqual(tree[-1]["name"], "Five more minutes…")
