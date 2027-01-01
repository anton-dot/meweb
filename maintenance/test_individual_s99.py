"""A Whale in the Fountain. Check a source, go on air, follow the description."""
import json
import unittest

import check_story_translations as audit
from story_actions import sequence
from test_story_actions import accepted, script
from test_story_genres import after_reply, answer_key, scenes


KEY = "g_fountain_whale"


def background(name):
    return f"/story/s99/bg/{name}.webp"


class ParkRadio(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.chapters = [chapter for _, chapter in scenes(KEY)]
        cls.rows = [chapter["items"] for chapter in cls.chapters]

    def test_a_question_reaches_ellie_as_a_statement(self):
        opening, dan, boy = self.rows[:3]
        self.assertEqual(list(sequence(KEY)), ["choice", "words", "talk", "write", "search"])
        self.assertEqual(opening[0]["image"], background("practice"))
        self.assertEqual(script(opening[0])["audio"]["effect"], "mic.mp3")
        self.assertIn("recording", opening[0]["name"])
        self.assertEqual(dan[4]["name"], "“She said there was a whale in the fountain.”")
        self.assertIn("Did she say there was a whale in the fountain?", boy[2]["name"])
        self.assertNotIn("yellow", json.dumps(self.chapters[:3]))
        self.assertEqual(accepted(boy[3]), {"so you heard part of what she said"})
        distractor, = (a for a in boy[3]["actions"] if not a["isCorrect"])
        self.assertIn("in the fountain", distractor["name"])
        self.assertIn("guessed", boy[4]["name"])
        self.assertIn("question", after_reply(boy, boy[3])["name"])
        self.assertIn("Lily", boy[-1]["name"])

    def test_off_air_rehearsal_and_permission_before_the_whole_park_can_hear(self):
        interview, radio = self.rows[3:5]
        self.assertIn("I lost my toy whale", interview[2]["name"])
        self.assertIn("she lost her toy whale by", " ".join(script(interview[5])["words"]))
        self.assertIn("first name", interview[-2]["name"])
        self.assertEqual(interview[-1]["actor"], "Lily")
        self.assertEqual(interview[-1]["name"], "Please!")
        self.assertIn("whole park", radio[2]["name"])
        self.assertIn("Lily lost Bubbles", radio[3]["name"])
        for number, index in [(2, 3), (3, 5), (4, 4), (4, 6)]:
            rows = self.rows[number]
            task = rows[index]
            self.assertEqual(task["replyActor"], "Ellie")
            self.assertIn("Ellie", {a["id"] for a in self.chapters[number]["actors"] if a["image"]})
            self.assertEqual(script(task)["onMiss"], script(rows[index + 1])["id"])
            self.assertEqual(script(task)["mistakes"]["hintAfter"], 2)
            self.assertFalse(script(task)["mistakes"]["penalty"])

    def test_the_reporter_combines_lilys_fragments_into_one_whole_sentence(self):
        radio = self.rows[4]
        clue = radio[1]["name"].lower()
        self.assertTrue(all(word in clue for word in ("his tail", "star", "yellow")))
        for group in [*self.rows[:4], radio[:5]]:
            self.assertFalse(any("yellow star" in row["name"].lower() for row in group))
        task = radio[6]
        self.assertIn("one sentence", task["name"])
        self.assertIn("say or tell", task["name"])
        self.assertNotIn("words", script(task))
        for t in task["translates"]:
            self.assertIn("say", t["name"])
            self.assertIn("tell", t["name"])
        answers = accepted(task)
        self.assertEqual(len(answers), len(task["actions"]))
        for text in ("She said it has a yellow star on its tail.",
                     "Lily said that he had a yellow star on his tail.",
                     "She told me he has a yellow star on his tail.",
                     "Lily told me that it had a yellow star on its tail.",
                     "Lily said there's a yellow star on the tail of the toy whale.",
                     "She told me that there's a yellow star on Bubbles’ tail."):
            self.assertIn(answer_key(text), answers)
        for text in ("He has a yellow star on his tail.",
                     "Lily said I have a yellow star on my tail.",
                     "She told that it has a yellow star on its tail.",
                     "Lily told me my whale has a yellow star on its tail.",
                     "She said it has a blue star on its tail.",
                     "She said her whale has a yellow star on its back.",
                     "She said her whale has a yellow spot on its tail."):
            self.assertNotIn(answer_key(text), answers)
        self.assertIn("step back", after_reply(radio, task)["name"])

    def test_the_crowd_parts_then_we_search_then_lily_opens_her_hands(self):
        radio, end = self.rows[4:]
        self.assertNotIn(background("passage"), json.dumps(radio[:9]))
        self.assertEqual(radio[9]["image"], background("passage"))
        self.assertEqual(radio[9]["bg"], radio[9]["image"])
        self.assertEqual(radio[9]["optionalCardEffects"]["enter"]["target"], "item")
        step = script(radio[10])
        board = step["search"]
        self.assertEqual(board["image"], "/story/s99/img/tail.webp")
        self.assertTrue((audit.ROOT / board["image"][1:]).is_file())
        reactions = {script(r)["id"]: r["name"] for r in radio[11:14]}
        for x, y, detail in [(102, 327, "blue"), (663, 295, "bag"), (320, 417, "down here"),
                             (353, 277, None), (300, 260, None), (400, 260, None)]:
            zone, = (s["id"] for s in board["spots"] if s["x"] <= x < s["x"] + s["w"]
                     and s["y"] <= y < s["y"] + s["h"])
            if detail is None:
                self.assertEqual([zone], board["targets"])
            else:
                self.assertNotIn(zone, board["targets"])
                route = step["onMiss"].get(zone, step["onMiss"]["*"])
                self.assertIn(detail, reactions[route])
        self.assertIn("reach him", radio[14]["name"])
        self.assertEqual(end[0]["image"], background("cupped"))
        self.assertEqual(script(end[0])["audio"]["effect"], "squeak.mp3")
        self.assertNotIn(background("06"), json.dumps([*self.chapters[:5], end[:4]]))
        self.assertEqual(end[4]["image"], background("06"))
        self.assertEqual(end[4]["optionalCardEffects"]["enter"]["target"], "item")
        self.assertEqual(end[-1]["name"], "By the fountain.")
