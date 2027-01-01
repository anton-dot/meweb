"""Time the bell without a recording. Watch for the captain's answer."""
import shutil
import subprocess
import unittest
from array import array

import check_story_translations as audit
from story_actions import sequence
from test_story_actions import accepted, script
from test_story_genres import after_reply, answer_key, scenes


KEY = "g_radio_midnight"


class RadioMidnight(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.module = audit.read("module/g_radio_midnight.json")
        cls.data = [d for _, d in scenes(KEY)]
        cls.chapters = [d["items"] for d in cls.data]

    def test_distinguish_two_minutes_from_one_second_before_the_live_cue(self):
        audit.check_story(KEY)
        self.assertEqual(list(sequence(KEY)), "choice words schedule talk write".split())
        _, shop, tapes, fog, memory, workshop, show, coffee = self.chapters
        self.assertEqual(script(shop[0])["audio"]["effect"], "tick.mp3")
        self.assertEqual(script(tapes[-1])["audio"]["effect"], "rewind.mp3")
        self.assertIn("midnight", tapes[3]["name"])
        self.assertEqual(accepted(tapes[4]), {"no it usually rang two minutes after midnight"})
        self.assertEqual(script(fog[0])["audio"]["effect"], "harbor.mp3")
        self.assertIn("a second later", " ".join(script(memory[5])["words"]))
        self.assertIn("ordinary night", memory[7]["name"])
        self.assertIn("last crossing", memory[-1]["name"])
        self.assertIn("dad", workshop[6]["name"])
        live, cue = (r for r in show if r["actions"])
        self.assertEqual((live["dialogType"], live["replyActor"]), ("Talk", "Jin"))
        self.assertEqual(script(live)["next"], script(cue)["id"])
        self.assertEqual(script(live)["onMiss"], script(show[4])["id"])
        self.assertEqual(accepted(live), accepted(cue))
        self.assertEqual({script(a)["next"] for a in live["actions"]}, {script(show[7])["id"]})
        self.assertNotRegex(live["name"].lower(), "three|twice|two")
        self.assertEqual(after_reply(show, live), cue)
        self.assertEqual(cue["replyActor"], "Jin")
        self.assertEqual(cue["dialogType"], "Write")
        self.assertNotIn("words", script(cue))
        self.assertNotRegex(cue["name"].lower(), "three|twice|two")
        self.assertFalse(script(cue)["mistakes"]["penalty"])
        self.assertEqual(script(cue)["onMiss"], script(show[6])["id"])
        forms = accepted(cue)
        self.assertEqual(len(forms), len(cue["actions"]))
        self.assertTrue({"ring the bell twice on my count of three", "on my count of three ring it twice",
                         "when i say three ring twice"} <= forms)
        self.assertFalse(forms & {"ring twice", "ring it on three", "ring three times on two"})
        self.assertFalse(forms & {answer_key(r["name"]) for rows in self.chapters[:6] for r in rows})
        self.assertEqual(after_reply(show, cue)["name"], "One, two, three.")
        self.assertIn("bus schedule", coffee[-1]["name"])
        self.assertFalse(any(r["actions"] for r in show[7:] + coffee))

    def test_reveal_bell_then_one_window_then_the_whole_town(self):
        workshop, show = self.chapters[5:7]
        for chapter, before, revealed in [(5, 1, workshop[1]["image"]), (6, 10, show[10]["image"])]:
            scene = self.data[chapter]
            self.assertNotEqual(self.module["storyChapters"][chapter]["bgimg"], revealed)
            self.assertNotEqual(scene["bg"], revealed)
            self.assertFalse(any(a["image"] == revealed for a in scene["actors"]))
            self.assertFalse(any(r.get("image") == revealed or r.get("bg") == revealed
                                 for r in scene["items"][:before]))
        self.assertIn("holding it", workshop[1]["name"])
        self.assertIn("captain", workshop[-1]["name"])
        self.assertIn("above the bakery", workshop[-1]["name"])
        self.assertIn("lights off", show[1]["name"])
        bell, waiting, first, reply, town = show[8:13]
        self.assertEqual(script(bell)["audio"]["effect"], "ferry.mp3")
        self.assertEqual(bell["image"], waiting["image"])
        self.assertEqual(first["image"], reply["image"])
        self.assertIn("above the bakery", first["name"])
        self.assertIn("one second apart", first["name"])
        cue = first["optionalCardEffects"]["enter"]
        self.assertEqual((cue["type"], cue["target"]), ("glow", "item"))
        self.assertEqual((cue["durationMs"], cue["repeat"]), (1000, 2))
        self.assertGreaterEqual(script(first)["audio"]["pauseMs"], cue["durationMs"] * cue["repeat"])
        self.assertEqual(reply["actor"], "Hal")
        self.assertIn("good night", reply["name"])
        self.assertIn("every window", town["name"])
        self.assertEqual(town["optionalEffects"][0]["type"], "fireflies")
        pictures = {r["image"] for r in (bell, first, town)}
        self.assertEqual(len(pictures), 3)
        for p in pictures:
            data = (audit.ROOT / p[1:]).read_bytes()
            self.assertEqual(data[8:12], b"WEBP")

    @unittest.skipUnless(shutil.which("ffmpeg"), "Audio check needs FFmpeg")
    def test_taps_and_bell_match_the_captains_reply(self):
        for chapter, line, expected in [(2, 1, [0, .5, 1, 1.5]), (5, 5, [0, 1]), (7, 9, [0, 1])]:
            cue = script(self.chapters[chapter-1][line-1])["audio"]
            path = audit.ROOT / "story/rm/audio" / cue["effect"]
            data = subprocess.check_output(["ffmpeg", "-v", "error", "-i", str(path),
                                            "-ac", "1", "-ar", "10000", "-f", "s16le", "-"])
            samples = array("h", data)
            self.assertLess(len(samples) / 10, cue["pauseMs"])
            # Merge adjacent 25 ms peak windows from the same impact.
            peaks = [max(map(abs, samples[i:i+250])) for i in range(0, len(samples), 250)]
            gate = .45 * max(peaks)
            beats = [i for i, p in enumerate(peaks) if p >= gate and (not i or peaks[i-1] < gate)]
            self.assertEqual(len(beats), len(expected))
            for frame, seconds in zip(beats, expected):
                self.assertAlmostEqual((frame - beats[0]) / 40, seconds, delta=.025)
