"""Until the Ice Melts. The two readings, the two clearances and the island mail."""
import itertools
import json
import unittest

import check_story_translations as audit
from story_actions import sequence
from test_story_actions import accepted, script
from test_story_genres import after_reply, answer_key, scenes


KEY = "g_waiting_for_ice"


def view(name):
    return f"/story/s108/bg/{name}.webp"


class TheIslandMail(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.book = audit.read(f"module/{KEY}.json")
        cls.chapters = [chapter for _, chapter in scenes(KEY)]
        cls.rows = [chapter["items"] for chapter in cls.chapters]

    def test_what_the_island_stands_to_lose(self):
        harbor, argument, terms = self.rows[:3]
        self.assertEqual(list(sequence(KEY)), ["choice", "words", "place", "write"])
        self.assertIn("gangway", harbor[2]["name"])
        self.assertIn("mail", harbor[2]["name"])
        self.assertEqual(harbor[2]["image"], view("bags"))
        self.assertEqual(harbor[2]["optionalCardEffects"]["enter"]["type"], "frost")
        self.assertEqual(script(harbor[-1])["audio"]["effect"], "horn.mp3")
        self.assertIn("channel opened", argument[4]["name"])
        self.assertIn("spring thaw", argument[5]["name"])
        self.assertIn("six o'clock convoy", argument[-1]["name"])
        self.assertIn("another week", argument[-1]["name"])
        self.assertEqual(terms[0]["image"], view("agreement"))
        self.assertEqual(terms[0]["optionalCardEffects"]["enter"]["type"], "pageTurn")
        self.assertIn("subject to", terms[2]["name"])
        self.assertIn("without prejudice", terms[3]["name"])
        self.assertEqual(accepted(terms[4]), {"so neither of us has to back down"})

    def test_the_draft_chart_returns_with_the_radio_message_and_on_retry(self):
        chart, status = self.rows[3:5]
        self.assertNotIn(view("04"), json.dumps([self.book, self.chapters[:3], chart[0]]))
        self.assertEqual(self.chapters[3]["bg"], self.book["storyChapters"][3]["bgimg"])
        self.assertEqual(chart[1]["image"], view("04"))
        self.assertEqual(script(chart[1])["audio"]["effect"], "chart.mp3")
        self.assertEqual(chart[1]["optionalEffects"][0]["type"], "zoom")
        self.assertEqual(chart[2]["optionalEffects"], [])
        self.assertIn("tide", chart[2]["name"])
        self.assertIn("subject to clearance", " ".join(script(chart[3])["words"]))
        self.assertEqual(status[0]["image"], view("04"))
        self.assertEqual(self.chapters[4]["bg"], view("board"))
        self.assertNotIn(view("05"), json.dumps(status[:3]))
        self.assertNotIn("replyActor", status[1])
        step = script(status[1])
        puzzle = step["puzzle"]
        solutions = [s["answer"] for s in puzzle["slots"]]
        self.assertEqual(solutions, ["Lina’s ship", "Owen’s ship"])
        for placement in itertools.permutations(s["name"] for s in puzzle["options"]):
            if list(placement) == solutions:
                response = after_reply(status, status[1])
                self.assertEqual(response["image"], view("05"))
                self.assertIn("alone", response["name"])
            else:
                self.assertEqual(script(status[2])["id"], step["onMiss"])
                self.assertEqual(status[2]["image"], view("04"))
                self.assertIn("keel", status[2]["name"])

    def test_either_order_of_approvals_requires_a_rule_that_protects_the_other_ship(self):
        status = self.rows[4]
        task = status[7]
        for chapter, index in [(2, 4), (3, 3), (4, 7)]:
            rows = self.rows[chapter]
            prompt = rows[index]
            self.assertEqual(prompt["replyActor"], "Lina")
            self.assertIn("Lina", {a["id"] for a in self.chapters[chapter]["actors"] if a["image"]})
            self.assertEqual(script(prompt)["onMiss"], script(rows[index + 1])["id"])
            self.assertEqual(script(prompt)["mistakes"]["hintAfter"], 2)
            self.assertFalse(script(prompt)["mistakes"]["penalty"])
        self.assertIn("reversed", status[5]["name"])
        self.assertIn("whichever ship", task["name"])
        self.assertNotIn("both", task["name"])
        self.assertNotIn("words", script(task))
        self.assertEqual((task["dialogType"], task["meta"]), ("Write", "sentenceCheck"))
        answers = accepted(task)
        self.assertEqual(len(answers), len(task["actions"]))
        self.assertTrue(answers.isdisjoint(answer_key(row["name"])
                                          for rows in [*self.rows[:4], status[:8]] for row in rows))
        for answer in answers:
            self.assertRegex(answer, r"\b(both|each (ship|vessel|of us)|the two (ships|vessels))\b")
            self.assertRegex(answer, r"\b(clears|cleared|permission|clearance)\b")
            self.assertRegex(answer, r"\b(until|once|when|unless|provided)\b")
            self.assertNotRegex(answer, r"\b(one|either|alone|first)\b")
        for text in ("We will share the berth until each ship is cleared to leave.",
                     "We'll share the berth until each of us has permission to leave.",
                     "We'll share the berth until the two vessels have clearance to depart.",
                     "We’ll share the berth until we’re both cleared to depart.",
                     "We won't stop sharing the berth unless both ships are cleared to leave.",
                     "We’ll stop sharing the berth once both vessels have permission to depart.",
                     "We will stop sharing the berth when both ships are cleared to leave.",
                     "Until both vessels are cleared to depart, we'll share the berth."):
            self.assertIn(answer_key(text), answers)
        for text in ("We'll share the berth until the ice melts.",
                     "We'll share the berth until either ship is cleared to leave.",
                     "We'll share the berth until only one ship is cleared to leave.",
                     "We'll share the berth until the first ship is cleared to leave.",
                     "We'll share the berth until both ships leave.",
                     "We'll share the berth unless both ships are denied permission.",
                     "We'll stop sharing the berth when I get clearance to leave."):
            self.assertNotIn(answer_key(text), answers)

    def test_nobody_underlines_anything_until_the_player_has_a_deal(self):
        status, dawn = self.rows[4:]
        self.assertNotIn(view("rule"), json.dumps([self.book, *self.chapters[:4], status[:-1]]))
        self.assertIn("my gangway", after_reply(status, status[7])["name"])
        self.assertIn("her own words", status[-1]["name"])
        self.assertEqual(status[-1]["image"], view("rule"))
        self.assertEqual(status[-1]["optionalCardEffects"]["enter"]["type"], "ink")
        self.assertNotIn(view("relay"), json.dumps(self.chapters[:5]))
        self.assertIn("last mailbag", dawn[0]["name"])
        self.assertIn("5:48", dawn[0]["name"])
        self.assertEqual(script(dawn[0])["audio"]["effect"], "signals.mp3")
        self.assertTrue(all(r["image"] == view("relay") for r in dawn[:3]))
        self.assertNotIn(view("06"), json.dumps([self.book, *self.chapters[:5], dawn[:3]]))
        self.assertIn("both ship names", dawn[3]["name"])
        self.assertEqual(dawn[3]["image"], view("06"))
        self.assertIn("After you", dawn[4]["name"])
        self.assertEqual(dawn[-1]["name"], "Mind putting that in writing, too?")
