"""Story sounds must preserve the plain route and the order of clues."""
import shutil
import unittest

import check_story_translations as audit
from check_story_sounds import cues, decode, routes, timing


class StorySounds(unittest.TestCase):
    def test_optional_sounds_on_plain_routes(self):
        expected = {
            "rb": {(2, 16): "songbird", (7, 8): "bush"},
            "gt": {(3, 17): "bark", (4, 19): "squeak", (6, 12): "pop"},
            "p3": {(2, 8): "knock", (2, 18): "wolf", (2, 21): "straw",
                   (3, 13): "knock", (3, 16): "wood", (4, 11): "wolf",
                   (4, 16): "bolt", (4, 18): "huff", (5, 11): "huff"},
            "rr": {(3, 8): "snap", (3, 14): "bridge", (5, 4): "door",
                   (5, 11): "steps", (7, 9): "cupboard"},
        }
        paths = dict(routes())
        for folder, cues in expected.items():
            seen = {}
            for chapter, path in enumerate(paths[folder], 1):
                for index, row in enumerate(audit.read(path)["items"], 1):
                    step = row.get("story", {})
                    if "audio" not in step:
                        continue
                    with self.subTest(path=path, line=index):
                        self.assertEqual(set(step), {"audio"})
                        self.assertEqual(set(step["audio"]), {"effect", "pauseMs"})
                        self.assertFalse(row["actions"])
                        self.assertEqual(row["dialogType"], "Normal")
                        plain = {k: v for k, v in row.items() if k not in {"story", "fallback"}}
                        self.assertEqual(row["fallback"], plain)
                        seen[chapter, index] = step["audio"]["effect"]
            self.assertEqual(seen, {pos: name + ".mp3" for pos, name in cues.items()})

    def test_count_all_channels_and_silent_padding(self):
        self.assertEqual(timing([0, 10000, 200, 0, 2, 0], 1000, 2), (3, 2))
        self.assertEqual(timing([10000, 2, 2], 1000, 1), (3, 1))
        with self.assertRaises(ValueError):
            timing([0, 0], 1000, 1)

    def test_prompt_and_choices_have_separate_budgets(self):
        scene = {"items": [{"story": {"audio": {"effect": "call.mp3", "pauseMs": 810}},
                            "actions": [{"isCorrect": right, "story": {"audio": {"effect": file}}}
                                        for right, file in [(True, "yes.mp3"), (False, "no.mp3")]]}]}
        self.assertEqual(list(cues(scene)), [(1, "line", "call.mp3", 810),
                                             (1, "answer", "yes.mp3", 0),
                                             (1, "answer", "no.mp3", 1000)])

    def test_music_returns_after_listening(self):
        paths = dict(routes())
        for folder, scene, start, end, recordings in [
            ("bt", 18, 2, 4, ["break"]),
            ("bt", 27, 13, 15, ["harbor"]),
            ("bt", 42, 4, 6, ["lyre"]),
            ("lp", 7, 3, 6, ["sam", "balcony"]),
            ("et", 7, 2, 6, ["stop"]),
            ("h13", 4, 4, 6, ["unfinished"]),
            ("h13", 13, 19, 21, ["complete"]),
            ("s50", 2, 6, 8, ["tiny"]),
        ]:
            with self.subTest(story=folder, scene=scene):
                rows = audit.read(paths[folder][scene - 1])["items"][start - 1:end]
                sounds = [r.get("story", {}).get("audio", {}) for r in rows]
                self.assertEqual(sounds[0]["music"], "")
                self.assertFalse(any("music" in a for a in sounds[1:-1]))
                self.assertEqual(sounds[-1]["music"], f"/story/{folder}/mus/{folder}.mp3")
                self.assertEqual([a["effect"] for a in sounds if "effect" in a],
                                 [f + ".mp3" for f in recordings])

    @unittest.skipUnless(shutil.which("ffmpeg"), "Audio verification requires ffmpeg")
    def test_distinct_beats_and_silence_between_horn_and_knocks(self):
        def spans(story, name):
            pcm, rate, channels = decode(audit.ROOT / "story" / story / "audio" / (name + ".mp3"))
            width = (rate // 100) * channels
            threshold = max(map(abs, pcm)) * .065
            parts = []
            for i in range(0, len(pcm), width):
                if max(map(abs, pcm[i:i+width])) < threshold:
                    continue
                ms = 1000 * i / (rate * channels)
                if not parts or ms - parts[-1][1] > 80:
                    parts.append([ms, ms + 10])
                else:
                    parts[-1][1] = ms + 10
            return parts

        for folder, clip, beats in [
            ("oz1", "one", 1), ("oz1", "two", 2), ("oz1", "three", 3),
            ("s35", "tap", 3), ("s35", "echo", 1), ("rr", "cupboard", 3),
            ("s80", "hats", 4), ("s107", "kettle", 2), ("mk", "signal", 2),
            ("bt", "heart", 2), ("bt", "ada", 2), ("lp", "dispatch", 2),
        ]:
            with self.subTest(story=folder, clip=clip):
                self.assertEqual(len(spans(folder, clip)), beats)
        horn, first, second = spans("bt", "harbor")
        self.assertGreaterEqual(first[0] - horn[1], 350)
        self.assertAlmostEqual(second[0] - first[0], 260, delta=20)
