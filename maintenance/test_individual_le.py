"""Timing, independent recording, and a failed prediction in The Last Experiment."""
import shutil
import subprocess
import unittest
from array import array

import check_story_translations as audit
from story_actions import sequence
from test_story_actions import accepted, script
from test_story_genres import after_reply, scenes


KEY = "g_last_experiment"


class LastExperiment(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.module = audit.read(f"module/{KEY}.json")
        cls.data = [d for _, d in scenes(KEY)]
        cls.chapters = [d["items"] for d in cls.data]

    def test_testable_predictions_and_retries(self):
        audit.check_story(KEY)
        self.assertEqual(list(sequence(KEY)), "choice words deduction write".split())
        start, rhythm, storm, dish, heat, trial, _, class_ = self.chapters
        self.assertIn("If the pattern holds, we should", start[2]["name"])
        self.assertEqual(script(rhythm[2])["audio"]["effect"], "fingers.mp3")
        self.assertEqual(accepted(storm[3]), {"if we disconnect the dish the pulses should stop"})
        self.assertIn("still there", dish[0]["name"])
        self.assertEqual(" ".join(script(heat[4])["words"]),
                         "If we trigger the relay, we should see a pulse.")
        for i, rows in ((3, storm), (5, heat), (8, class_)):
            prompt, = (r for r in rows if r["actions"])
            self.assertEqual(prompt["replyActor"], "Devi")
            self.assertIn("Devi", {a["id"] for a in self.data[i-1]["actors"] if a["image"]})
            self.assertEqual(script(prompt)["onMiss"], script(rows[rows.index(prompt)+1])["id"])
            self.assertFalse(script(prompt)["mistakes"]["penalty"])
            self.assertEqual(script(prompt)["mistakes"]["hintAfter"], 2)
        self.assertNotIn("replyActor", trial[0])
        self.assertIn("eleven seconds", trial[1]["name"])
        self.assertIn("see a pulse", trial[1]["name"])

    def test_recordings_meet_after_the_clicks_and_before_the_talk(self):
        trials, talk = self.chapters[5:7]
        record = after_reply(trials, trials[0])
        self.assertIn("earmuffs", record["name"])
        self.assertIn("recorder", record["name"])
        logs, mistake, third, twice = trials[4:8]
        self.assertNotEqual(record["image"], logs["image"])
        self.assertEqual(logs["optionalCardEffects"]["enter"]["type"], "scan")
        self.assertIn("Ken's clicks on top", logs["name"])
        self.assertEqual({r["image"] for r in (mistake, third, twice)}, {logs["image"]})
        self.assertIn("Ten clicks. Ten pulses.", mistake["name"])
        self.assertIn("third pulse", third["name"])
        self.assertIn("second click", twice["name"])
        chapter = self.module["storyChapters"][6]
        self.assertEqual(chapter["bgimg"], self.data[6]["bg"])
        self.assertEqual(chapter["translates"], self.module["startMap"]["points"][6]["translates"])
        self.assertNotIn("Conference", chapter["name"])
        self.assertEqual({a["image"] for a in self.data[6]["actors"]}, {chapter["bgimg"]})
        self.assertNotEqual(chapter["bgimg"], talk[5]["image"])
        self.assertEqual(talk[5]["optionalCardEffects"]["enter"]["type"], "curtain")
        self.assertIn("Our star", talk[6]["name"])
        self.assertFalse(any(r["actions"] for r in talk))

    def test_buzz_outlasts_the_orange_light(self):
        rows = self.chapters[-1]
        prompt, = (r for r in rows if r["dialogType"] == "Write")
        self.assertNotIn("words", script(prompt))
        self.assertIn("orange radio", prompt["name"])
        answers = accepted(prompt)
        self.assertEqual(len(answers), len(prompt["actions"]))
        self.assertTrue({"if the student turns the orange radio off the purple one should stop buzzing",
                         "the purple radio should stop buzzing if the student switches off the orange radio",
                         "if the student turns off the orange radio the buzz should stop"} <= answers)
        self.assertFalse(any("turn off the purple" in a or "switch off the purple" in a or "should continue" in a for a in answers))
        outcome = after_reply(rows, prompt)
        both, one = rows[2]["image"], outcome["image"]
        self.assertNotEqual(both, one)
        self.assertEqual({r["bg"] for r in rows[2:rows.index(outcome)]}, {both})
        self.assertEqual(rows[7]["image"], one)
        self.assertIn("Does that mean", rows[7]["name"])
        self.assertIn("rule out the orange radio", rows[8]["name"])
        self.assertIn("discovery", rows[8]["name"])
        self.assertIn("eleven weeks", rows[-2]["name"])
        self.assertTrue(rows[-1]["image"].endswith("/08.webp"))
        self.assertNotIn(rows[-1]["image"], {a["image"] for a in self.data[-1]["actors"]})
        self.assertEqual(rows[-1]["optionalCardEffects"]["enter"]["type"], "dissolve")

    @unittest.skipUnless(shutil.which("ffmpeg"), "Media check needs FFmpeg")
    def test_first_three_recorded_clicks_match_the_sound(self):
        logs = self.chapters[5][4]["image"]
        image = subprocess.check_output(["ffmpeg", "-v", "error", "-i", str(audit.ROOT / logs[1:]),
                                         "-f", "rawvideo", "-pix_fmt", "rgb24", "-"])
        self.assertEqual(len(image), 406*406*3)
        positions = []
        for y in (108, 268):
            track = image[y*406*3:(y+1)*406*3]
            markers = [x for x in range(406) if track[x*3+1] > 145]
            groups = []
            for x in markers:
                if not groups or x > groups[-1][-1]+3:
                    groups.append([])
                groups[-1].append(x)
            positions.append([sum(xs)/len(xs) for xs in groups])
        self.assertEqual(len(positions[0]), 10)
        self.assertEqual(len(positions[1]), 10)
        for click, pulse in zip(*positions):
            self.assertAlmostEqual(click, pulse, delta=2)
        cue = script(self.chapters[5][3])["audio"]
        path = audit.ROOT / "story/le/audio" / cue["effect"]
        pcm = array("h", subprocess.check_output(["ffmpeg", "-v", "error", "-i", str(path),
                                                "-ac", "1", "-ar", "10000", "-f", "s16le", "-"]))
        self.assertGreater(cue["pauseMs"], len(pcm)/10)
        clicks = []
        for i, sample in enumerate(pcm):
            if abs(sample) > 3000 and (not clicks or i-clicks[-1] > 1000):
                clicks.append(i)
        self.assertEqual(len(clicks), 3)
        # The shared x axis runs from 0 s (x=35) to 6 s (x=371).
        for i, click in enumerate(clicks):
            self.assertAlmostEqual((click-clicks[0])/10000,
                                   (positions[0][i]-35)/56, delta=.022)
