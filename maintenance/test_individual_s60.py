"""A quote, a possible meaning and the same tray in two different roles."""
import unittest

import check_story_translations as audit
from story_actions import sequence
from test_story_actions import accepted, lines, scene, script
from test_story_genres import after_reply, answer_key


KEY = "g_wedding_in_two_voices"


def cast(n):
    return {a["id"]: a for a in scene("s60", n)["actors"]}


class TwoVoices(unittest.TestCase):
    def test_an_accusation_can_be_a_question_too(self):
        audit.check_story(KEY)
        self.assertEqual(list(sequence(KEY)), ["choice", "voices", "words", "write"])
        rows = lines("s60", 2)
        order, = (r for r in rows if r["actions"])
        self.assertEqual(order["replyActor"], "Rima")
        self.assertNotEqual(cast(2)["Rima"]["image"], cast(2)["Omar"]["image"])
        questions = [a for a in order["actions"] if a["name"].endswith("?")]
        self.assertEqual(sorted(a["isCorrect"] for a in questions), [False, True])
        self.assertEqual(accepted(order), {"could he have meant a short speech"})
        self.assertIn("more gently", rows[rows.index(order)+1]["name"])
        self.assertIn("happy life", after_reply(rows, order)["name"])

    def test_what_rima_heard_and_what_she_thinks_it_means(self):
        bang = lines("s60", 3)[-2]
        self.assertEqual(bang["bg"], bang["image"])
        self.assertTrue(bang["image"].endswith("/crash.webp"))
        self.assertEqual(script(bang)["audio"]["effect"], "tray.mp3")
        rows = lines("s60", 4)
        voices = script(rows[3])["puzzle"]
        self.assertEqual([(s["answer"], s["voice"]) for s in voices["slots"]], [("First", 0), ("Go", 1)])
        self.assertEqual(rows[9]["replyActor"], "Rima")
        self.assertEqual(" ".join(script(rows[9])["words"]), "I heard him say one more word.")
        for who in ("Rima", "Nadia"):
            self.assertEqual(cast(4)[who]["image"], cast(5)[who]["image"])
        self.assertNotEqual(cast(4)["Rima"]["image"], cast(4)["Nadia"]["image"])
        door = lines("s60", 5)
        write, = (r for r in door if r["dialogType"] == "Write")
        self.assertEqual(write["replyActor"], "Rima")
        self.assertEqual(write["image"], scene("s60", 1)["bg"])
        self.assertEqual(write["image"], door[3]["image"])
        self.assertNotIn("words", script(write))
        self.assertIn("card", write["name"])
        self.assertNotRegex(write["name"].lower(), "go first|dance|dancing")
        self.assertIn("family dance", door[3]["name"])
        self.assertEqual(script(write)["mistakes"]["hintAfter"], 2)
        choices = accepted(write)
        self.assertEqual(len(choices), len(write["actions"]))
        for reply in ["Sami said go first. Could he have meant the first dance?",
                      "Go first. Do you think he meant the order of the dances?",
                      "He said go first. Could he have meant our family should dance first?",
                      "I heard him say go first. Did he mean we should dance first?",
                      "He said go first. Could he be asking us to dance first?"]:
            self.assertIn(answer_key(reply), choices)
        for reply in ["Could he have meant the first dance?", "He said go. Do you think he meant dancing?",
                      "He said go first. Obviously we should dance first.",
                      "He said leave. Could he have meant the first dance?"]:
            self.assertNotIn(answer_key(reply), choices)
        self.assertTrue(all("go first" in a["name"].lower() and a["name"].endswith("?")
                            for a in write["actions"]))

    def test_nadia_brings_everyone_back_and_omar_gets_his_tray(self):
        rows = lines("s60", 5)
        change = after_reply(rows, rows[2])
        self.assertIn("waves everyone over", change["name"])
        self.assertIn("dance floor", rows[-3]["name"])
        self.assertIn("almost took everyone home", rows[-3]["name"])
        self.assertEqual(rows[-3]["actor"], "Nadia")
        self.assertIn("hands it back to Omar", rows[-2]["name"])
        self.assertTrue(rows[-2]["image"].endswith("/return.webp"))
        self.assertEqual(cast(5)[rows[-1]["actor"]]["image"], rows[-2]["image"])
        self.assertEqual(cast(6)["Nadia"]["image"], rows[-2]["image"])
        self.assertIn("microphone", rows[-1]["name"])

    def test_the_band_waits_for_the_tray(self):
        chapter = scene("s60", 6)
        rows = chapter["items"]
        people = cast(6)
        self.assertEqual(chapter["bg"], audit.read(f"module/{KEY}.json")["storyChapters"][-1]["bgimg"])
        self.assertTrue(chapter["bg"].endswith("/mic.webp"))
        self.assertEqual(rows[2]["image"], chapter["bg"])
        self.assertNotEqual(people[rows[1]["actor"]]["image"], people[rows[3]["actor"]]["image"])
        self.assertTrue(people[rows[3]["actor"]]["image"].endswith("/sing.webp"))
        for r in rows:
            if r["actor"]:
                speaker = people[r["actor"]]
                self.assertEqual(speaker["voice"], people[speaker["name"]]["voice"])
        dance = rows[-1]["image"]
        self.assertTrue(dance.endswith("/06.webp"))
        self.assertEqual(dance, rows[-2]["bg"])
        self.assertEqual(dance, people[rows[-2]["actor"]]["image"])
        self.assertNotIn(dance, [people[r["actor"]]["image"] for r in rows[:-2] if r["actor"]])
        self.assertEqual(script(rows[-3])["audio"]["effect"], "tap.mp3")
