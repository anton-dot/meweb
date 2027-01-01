"""Mae's return connects a library record to the drawing in the back of a book."""
import json
import unittest

import check_story_translations as audit
from story_actions import sequence
from test_story_actions import accepted, lines, scene, script
from test_story_genres import after_reply, answer_key


KEY = "g_dads_old_car"


class DadsOldCar(unittest.TestCase):
    def test_search_needs_the_sport_and_the_landmark(self):
        self.assertEqual(list(sequence(KEY)), "choice archive words write write".split())
        archive = scene("s21", 4)
        rows = archive["items"]
        task, = (r for r in rows if "puzzle" in script(r))
        self.assertNotIn("replyActor", task)
        step = script(task)
        p = step["puzzle"]
        self.assertEqual(p["kind"], "archive")
        self.assertEqual(p["hint"], step["mistakes"]["hint"])
        self.assertEqual(step["onMiss"], script(rows[rows.index(task) + 1])["id"])
        self.assertFalse(step["mistakes"]["penalty"])
        labels = audit.read(f"module/{KEY}.json")["storyTranslations"]
        for entry in p["entries"]:
            for key in [entry["name"], entry["text"], *entry["tags"]]:
                self.assertEqual(labels[key].keys(), audit.LANGS)

        def matches(word, lang=None):
            return {e["name"] for e in p["entries"]
                    if any(word in (labels[k][lang] if lang else k).casefold()
                           for k in [e["name"], e["text"], *e["tags"]])}

        for word in ("baseball", "creek"):
            self.assertIn(word, rows[0]["name"].lower())
            self.assertIn(word, " ".join(r["name"] for r in lines("s21", 3)))
            self.assertEqual(len(matches(word)), 2)
        self.assertEqual(matches("baseball") & matches("creek"), {p["answer"]})
        self.assertEqual(matches("бейсбол", "ru") & matches("ручья", "ru"), {p["answer"]})
        self.assertEqual(len(matches("book")), 3)
        reveal = after_reply(rows, task)
        self.assertIn("last page", reveal["name"])
        self.assertNotIn("/bg/04.webp", json.dumps([archive["bg"], archive["actors"],
                                                   rows[:rows.index(reveal) + 1]]))
        self.assertIn("pageTurn", json.dumps(rows[rows.index(reveal) + 1]))

    def test_two_different_memories_then_a_seat_for_dad(self):
        stop = lines("s21", 5)
        shoe, = (r for r in stop if r["dialogType"] == "Write")
        self.assertIn(answer_key("I remember losing my shoe in the creek."), accepted(shoe))
        self.assertTrue(after_reply(stop, shoe)["image"].endswith("/shoe.webp"))
        self.assertNotIn("shoe.webp", json.dumps(stop[:stop.index(shoe)]))
        self.assertIn("keys.mp3", json.dumps(stop[:stop.index(shoe)]))
        end = lines("s21", 6)
        empathy, = (r for r in end if r["actions"])
        self.assertTrue(accepted(shoe).isdisjoint(accepted(empathy)))
        self.assertIn(answer_key("I understand why it's hard to say goodbye."), accepted(empathy))
        self.assertIn(answer_key("Dad, I can see why it's hard for you to say goodbye."), accepted(empathy))
        self.assertIn(answer_key("I understand why you find it hard to say goodbye."), accepted(empathy))
        self.assertNotIn("i remember saying goodbye", accepted(empathy))
        self.assertEqual(len(accepted(empathy)), len(empathy["actions"]))
        self.assertTrue(end[-1]["image"].endswith("/seat.webp"))
        self.assertNotIn("seat.webp", json.dumps(end[:-1]))
        self.assertIn("in the back", end[-2]["name"])
