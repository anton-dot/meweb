"""The Impossible Journey: three meanings and one signal carried across the years."""
import shutil
import subprocess
import unittest
from array import array

import check_story_translations as audit


KEY = "g_impossible_journey"


class ImpossibleJourney(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.game = audit.read(f"module/{KEY}.json")
        cls.scenes = [audit.read(f"story/ij/dlg/{a['rUrl']}.json")
                      for c in cls.game["storyChapters"] for a in c["activities"]]

    def line(self, chapter, index):
        return self.scenes[chapter - 1]["items"][index - 1]

    def test_a_familiar_routine_then_a_guided_reply(self):
        audit.check_story(KEY)
        for entry in [self.game, *self.game["translates"]]:
            self.assertIn("be used to", entry["learningFocus"])
            self.assertIn("get used to", entry["learningFocus"])
        self.assertIn("I'm used to getting up at five", self.line(1, 4)["name"])
        self.assertIn("your mustache", self.line(3, 7)["name"])
        guided = self.line(3, 8)
        self.assertEqual((guided["actor"], guided["replyActor"]), ("", "Mr. Miles"))
        model = " ".join(guided["story"]["words"])
        self.assertEqual(model, "I'm used to finding knobs in there.")
        self.assertEqual(guided["actions"][0]["name"], model)
        self.assertEqual(self.line(3, 9)["story"]["id"], guided["story"]["onMiss"])
        self.assertIn("third one", self.line(3, 10)["name"])
        self.assertIn("Again?", self.line(4, 1)["name"])

    def test_three_open_replies_have_three_different_meanings(self):
        tasks = {i: j for i, scene in enumerate(self.scenes, 1)
                 for j in scene["items"] if j["dialogType"] == "Write"}
        self.assertEqual(set(tasks), {6, 9, 11})
        for chapter, actor, example in (
                (6, "Ruth", "Ben used to go to school here."),
                (9, "Ruth", "I'm used to carrying a heavy bag."),
                (11, "Button", "I'm getting used to landing on both feet.")):
            task = tasks[chapter]
            self.assertEqual((task["meta"], task["replyActor"]), ("sentenceCheck", actor))
            self.assertNotIn("words", task["story"])
            self.assertIn(example, [a["name"] for a in task["actions"] if a["isCorrect"]])
        self.assertIn("I'm starting to get used to landing on both feet.",
                      [a["name"] for a in tasks[11]["actions"] if a["isCorrect"]])
        task = tasks[9]
        self.assertIn("too heavy", self.line(9, 7)["name"])
        self.assertIn("carry", task["name"])
        for row in self.scenes[8]["items"][:8]:
            for entry in [row, *row["translates"]]:
                self.assertNotIn("used to", entry["name"].lower())
                self.assertNotIn("carrying", entry["name"].lower())
        valid = {a["name"] for a in task["actions"] if a["isCorrect"]}
        self.assertTrue({"I am used to carrying heavy bags.", "I'm used to carrying it.",
                         "No, I'm used to carrying a heavy mailbag.",
                         "I'm already used to carrying this much weight."} <= valid)
        self.assertEqual(len(valid), len(task["actions"]))
        for text in valid:
            self.assertRegex(text, r"^(No, )?I('m| am) (already )?used to carrying .+\.$")
        help_rule = task["story"]["mistakes"]
        self.assertEqual((help_rule["limit"], help_rule["hintAfter"], help_rule["penalty"]), (0, 2, False))
        self.assertEqual(self.line(9, 9)["story"]["id"], task["story"]["onMiss"])
        self.assertIn("getting up at five", self.line(9, 9)["name"])
        self.assertIn(help_rule["hint"].removeprefix("✓ "), valid)

    def test_the_oldest_letter_arrives_without_another_quiz(self):
        self.assertIn("oldest one", self.line(9, 10)["name"])
        self.assertIn("waiting the longest", self.line(9, 12)["name"])
        ending = self.scenes[-1]["items"]
        self.assertFalse(any(row["actions"] for row in ending))
        self.assertIn("oldest one first", self.line(12, 12)["name"])
        self.assertIn("walk for fun", ending[-1]["name"])
        for chapter, name in [(6, "bell.mp3"), (12, "cane.mp3")]:
            cue, = [row for row in self.scenes[chapter - 1]["items"]
                    if row.get("story", {}).get("listen")]
            self.assertIn("Two short", cue["name"])
            self.assertIn("long one", cue["name"])
            self.assertEqual(cue["story"]["audio"]["effect"], name)

    @unittest.skipUnless(shutil.which("ffmpeg"), "Audio verification requires ffmpeg")
    def test_two_short_pulses_and_a_long_one(self):
        for chapter, index in [(6, 9), (12, 5)]:
            audio = self.line(chapter, index)["story"]["audio"]
            path = audit.ROOT / "story/ij/audio" / audio["effect"]
            pcm = subprocess.check_output(["ffmpeg", "-v", "error", "-i", str(path),
                                           "-ac", "1", "-ar", "16000", "-f", "s16le", "-"])
            samples = array("h")
            samples.frombytes(pcm)
            # A 10 ms bin can bridge individual zero crossings within one tap.
            peaks = [max(map(abs, samples[i:i+160])) for i in range(0, len(samples), 160)]
            spans = []
            for n, peak in enumerate(peaks):
                if peak < 800:
                    continue
                if not spans or n > spans[-1][1] + 2:
                    spans.append([n, n])
                else:
                    spans[-1][1] = n
            self.assertEqual(len(spans), 3, audio["effect"])
            first, second, last = [end - start + 1 for start, end in spans]
            self.assertLessEqual(abs(first - second), 2)
            self.assertGreaterEqual(last, 2 * max(first, second))
            self.assertLessEqual(10 * (spans[-1][1] + 1), audio["pauseMs"])
