"""Two wrong names, a warning, and the rhythm the foal recognizes."""
from array import array
import json
import shutil
import subprocess
import unittest

import check_story_translations as audit
from story_actions import sequence
from test_story_actions import accepted, lines, scene, script
from test_story_genres import after_reply


KEY = "g_foal_of_the_north_wind"


class TheWindTurns(unittest.TestCase):
    def test_two_wrong_names_and_two_distinct_landmarks(self):
        audit.check_story(KEY)
        self.assertEqual(list(sequence(KEY)), "choice words talk write report".split())
        dawn = lines("s44", 1)
        self.assertIn("If it rains, we'll have to", dawn[2]["name"])
        self.assertNotIn("/lift.webp", json.dumps(scene("s44", 1)))
        first = lines("s44", 2)
        self.assertEqual((first[5]["actor"], first[5]["name"]), ("Batu", "Thunder?"))
        self.assertTrue(first[6]["image"].endswith("/lift.webp"))
        well = scene("s44", 3)
        rows = well["items"]
        self.assertIn("a mile from here", rows[1]["name"])
        self.assertTrue(rows[2]["image"].endswith("/mane.webp"))
        self.assertEqual(rows[2]["optionalCardEffects"],
                         {"enter": {"type": "lightning", "target": "item", "durationMs": 560}})
        self.assertNotIn("optionalCardEffects", rows[3])
        self.assertEqual((rows[3]["actor"], rows[3]["image"]), ("Saran", rows[2]["image"]))
        self.assertIn("Lightning", rows[3]["name"])
        self.assertEqual(script(first[6])["audio"], script(rows[4])["audio"])
        self.assertIn("two miles", rows[4]["name"])
        far = rows[4]["bg"]
        self.assertTrue(far.endswith("/far.webp"))
        self.assertNotIn(far, json.dumps([well["bg"], well["actors"], rows[:4]]))
        self.assertTrue(all(r["image"] == far for r in rows[4:7]))
        self.assertEqual(accepted(rows[5]), {"it's a mile farther away than the well"})
        self.assertIn("Two wrong names", after_reply(rows, rows[5])["name"])
        self.assertEqual(scene("s44", 4)["bg"], far)

    def test_warn_batu_before_his_second_guess(self):
        rows = lines("s44", 4)
        model, voice, warning = (r for r in rows if r["actions"])
        self.assertEqual(" ".join(script(model)["words"]), "If we run to the well, we'll be halfway home.")
        self.assertEqual(model["image"], scene("s44", 4)["bg"])
        self.assertIn("race toward the well", after_reply(rows, model)["name"])
        self.assertIn("Your name is...", rows[rows.index(voice)-1]["name"])
        self.assertEqual((warning["dialogType"], warning["meta"]), ("Write", "sentenceCheck"))
        self.assertNotIn("words", script(warning))
        for label in [warning, *warning["translates"]]:
            for token in ("if", "guess", "mile"):
                self.assertIn(token, label["name"])
            self.assertNotIn("another mile", label["name"])
        self.assertIn("guess wrong", script(warning)["mistakes"]["hint"])
        self.assertEqual(script(warning)["results"]["words"][0]["name"], warning["actions"][0]["name"])
        forms = accepted(warning)
        self.assertEqual(len(forms), len(warning["actions"]))
        self.assertTrue({"if you guess wrong we'll have to walk another mile",
                         "if you guess his name wrong we will have to walk one more mile",
                         "we'll walk an extra mile if you guess the wrong name",
                         "stop if you guess wrong we'll have to walk another mile",
                         "we will have to walk one more mile if you guess again"} <= forms)
        self.assertFalse({"if you guess wrong we'll have to walk two miles",
                          "if you guess right we'll have to walk another mile",
                          "if you guess wrong we'll walk a mile less",
                          "if you guess wrong", "one more mile"} & forms)
        stopped = after_reply(rows, warning)
        self.assertIn("shuts his mouth", stopped["name"])
        self.assertEqual(stopped["optionalCardEffects"]["enter"]["type"], "iris")
        self.assertTrue(stopped["image"].endswith("/ears.webp"))
        self.assertNotIn("effect", script(stopped)["audio"])
        self.assertEqual(stopped["image"], scene("s44", 5)["bg"])
        self.assertNotIn(stopped["image"], json.dumps(rows[:-1]))

    def test_replay_only_the_missed_part_before_repeating_the_whole_call(self):
        hill = scene("s44", 5)
        rows = hill["items"]
        self.assertNotIn("/04.webp", json.dumps(hill))
        self.assertEqual(rows[0]["image"], hill["bg"])
        self.assertNotIn(rows[2]["image"], json.dumps([rows[:2], hill["bg"], hill["actors"]]))
        self.assertIn("If we call him", rows[4]["name"])
        self.assertIn("wind change direction", rows[4]["name"])
        step = script(rows[4])
        self.assertEqual(step["onMiss"], {"Short": "hold", "Long": "quick"})
        self.assertNotIn("replyActor", rows[4])
        short, long = rows[5:7]
        for row, miss in [(short, "Short"), (long, "Long")]:
            label = step["onMiss"][miss]
            self.assertEqual(script(row)["id"], label)
            self.assertEqual(script(row)["audio"]["effect"], f"{label}.mp3")
        self.assertIn("first sound longer", short["name"])
        self.assertIn("last two were short", long["name"])
        self.assertEqual(script(rows[0])["audio"], script(rows[7])["audio"])
        self.assertIn("other way", rows[8]["name"])
        self.assertEqual(script(rows[8])["audio"]["effect"], "wind.mp3")
        home = lines("s44", 6)
        self.assertFalse(any(r["actions"] for r in home))
        self.assertNotIn("/home.webp", json.dumps(home[:5]))
        self.assertTrue(home[5]["bg"].endswith("/home.webp"))
        self.assertEqual(home[-1]["name"], "Almost.")

    @unittest.skipUnless(shutil.which("ffmpeg"), "Audio check needs FFmpeg")
    def test_real_call_and_clips_match_the_long_short_short_caption(self):
        rows = lines("s44", 5)
        slots = script(rows[4])["puzzle"]["slots"]
        expected = [s["answer"] for s in slots]
        self.assertEqual(expected, ["Long", "Short", "Short"])
        for i, sounds in [(0, expected), (5, expected[:1]), (6, expected[1:])]:
            cue = script(rows[i])["audio"]
            path = audit.ROOT / "story/s44/audio" / cue["effect"]
            data = subprocess.check_output(["ffmpeg", "-v", "error", "-i", str(path),
                                            "-ac", "1", "-ar", "8000", "-f", "s16le", "-"])
            samples = array("h", data)
            self.assertLess(len(samples) / 8, cue["pauseMs"])
            # Merge the fluctuations in a whinny, preserving gaps of 100 ms or longer.
            groups = []
            for j in range(0, len(samples), 160):
                if max(map(abs, samples[j:j+160])) < 655:
                    continue
                if not groups or j - groups[-1][1] >= 800:
                    groups.append([j, j+160])
                else:
                    groups[-1][1] = j+160
            self.assertEqual(len(groups), len(sounds))
            for (start, end), kind in zip(groups, sounds):
                seconds = (end-start) / 8000
                self.assertAlmostEqual(seconds, 1.22 if kind == "Long" else .39, delta=.1)

    def test_saran_is_visible_and_retries_have_no_penalty(self):
        game = audit.read(f"module/{KEY}.json")
        for i, chapter in enumerate(game["storyChapters"], 1):
            page = scene("s44", i)
            self.assertEqual(chapter["bgimg"], page["bg"])
            portraits = {a["id"]: a["image"] for a in page["actors"]}
            if i >= 3:
                self.assertNotEqual(portraits["Batu"], portraits["Saran"])
            for image in [*portraits.values(), page["bg"],
                          *(r[k] for r in page["items"] for k in ("image", "bg") if k in r)]:
                self.assertTrue((audit.ROOT / image[1:]).is_file())
            for j, r in enumerate(page["items"]):
                if r["actions"]:
                    self.assertEqual(r["replyActor"], "Saran")
                    self.assertTrue(portraits["Saran"].endswith("/saran.webp"))
                    self.assertEqual(script(page["items"][j+1])["id"], script(r)["onMiss"])
                else:
                    self.assertNotIn("replyActor", r)
                if "mistakes" in script(r):
                    rule = script(r)["mistakes"]
                    self.assertEqual((rule["limit"], rule["hintAfter"], rule["penalty"]), (0, 2, False))
