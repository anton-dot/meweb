"""Undercover. The reporter borrows a line and then asks what she can quote."""
import json
import unittest

import check_story_translations as audit
from story_actions import sequence
from test_story_actions import accepted, lines, scene, script
from test_story_genres import after_reply


KEY = "g_undercover"


class Undercover(unittest.TestCase):
    def test_an_offer_becomes_evidence_before_sol_names_the_speaker(self):
        audit.check_story(KEY)
        self.assertEqual(list(sequence(KEY)), "decision choice words sort write".split())
        self.assertIn("I'll pay double", lines("uc", 1)[2]["name"])
        dock = scene("uc", 5)
        self.assertTrue(dock["bg"].endswith("/bag.webp"))
        self.assertTrue(dock["items"][0]["bg"].endswith("/05.webp"))
        self.assertIn("press pass", dock["items"][0]["name"])
        self.assertEqual(dock["items"][4]["image"], dock["bg"])
        self.assertIn("Listen", dock["items"][-1]["name"])
        recording = scene("uc", 6)
        rows = recording["items"]
        tape, sol, eve, agreement, quote, retry = rows[:6]
        self.assertEqual(tape["actor"], "Voice on tape")
        self.assertEqual(script(tape)["audio"]["effect"], "record.mp3")
        self.assertIn("crane eggs", tape["name"])
        self.assertIn("I'll pay double", tape["name"])
        self.assertNotIn("donor", tape["name"])
        cast = {a["id"]: a for a in recording["actors"]}
        self.assertTrue(cast[tape["actor"]]["image"].endswith("/voice.webp"))
        self.assertNotEqual(cast[tape["actor"]]["voice"], cast["Sol"]["voice"])
        self.assertEqual(sol["actor"], "Sol")
        self.assertIn("biggest donor", sol["name"])
        self.assertIn("Can I quote you", eve["name"])
        self.assertIn("nest stays between us", agreement["name"])
        self.assertEqual(quote["replyActor"], "Sol")
        self.assertEqual(accepted(quote), {"i recognized our biggest donor's voice"})
        self.assertEqual(script(quote)["onMiss"], script(retry)["id"])
        self.assertIn("off the record", retry["name"])
        self.assertIn("my boss", after_reply(rows, quote)["name"])

    def test_the_permission_excludes_the_joke_and_the_uncropped_reflection(self):
        chapter = scene("uc", 7)
        rows = chapter["items"]
        prompt = rows[1]
        self.assertEqual(prompt["replyActor"], "Eve")
        self.assertEqual(" ".join(script(prompt)["words"]), "May I print your joke about the decoys?")
        self.assertEqual(script(prompt)["onMiss"], script(rows[2])["id"])
        self.assertTrue(after_reply(rows, prompt)["name"].startswith("No."))
        self.assertIn("leave the joke out", rows[4]["name"])
        self.assertNotIn("replyActor", rows[7])
        self.assertIn("GPS coordinates", script(rows[7])["onMiss"])
        self.assertEqual(script(rows[7])["puzzle"]["slots"][-1]["answer"], "Remove")
        result = rows[11]
        self.assertTrue(all(actor["image"].endswith("/edit.webp") for actor in chapter["actors"]))
        self.assertNotIn(result["image"], json.dumps([chapter["actors"], chapter["bg"], rows[:11]]))
        self.assertEqual(result["image"], rows[-1]["bg"])
        self.assertEqual(result["optionalCardEffects"]["enter"]["type"], "dissolve")

    def test_the_new_interview_needs_new_permission(self):
        end = scene("uc", 8)
        rows = end["items"]
        self.assertTrue(end["bg"].endswith("/dock.webp"))
        self.assertEqual({a["image"] for a in end["actors"]}, {end["bg"]})
        self.assertNotIn(rows[1]["image"], json.dumps([end["actors"], end["bg"], rows[0]]))
        self.assertIn("Three chicks", rows[1]["name"])
        self.assertIn("No, thanks", rows[2]["name"])
        prompt = rows[3]
        self.assertEqual((prompt["replyActor"], prompt["meta"], prompt["dialogType"]),
                         ("Eve", "sentenceCheck", "Write"))
        self.assertNotIn("words", script(prompt))
        self.assertNotIn("May I quote", " ".join(r["name"] for r in rows[:4]))
        forms = accepted(prompt)
        self.assertEqual(len(prompt["actions"]), len(forms))
        self.assertTrue({"can i quote you about the chicks",
                         "may i quote you on the chicks without naming the location",
                         "do i have your consent to quote you about the chicks",
                         "sol may i quote you on the three chicks",
                         "could i quote you about the chicks without mentioning the location",
                         "would you mind if i quoted you about the chicks"} <= forms)
        self.assertFalse({"can i quote you", "how many chicks are there",
                          "can i quote you about where the chicks are",
                          "can i quote you about the decoys"} & forms)
        self.assertEqual(script(prompt)["onMiss"], script(rows[4])["id"])
        self.assertIn("leave out the location", after_reply(rows, prompt)["name"])

    def test_the_initial_photo_returns_only_after_consent(self):
        start = lines("uc", 2)
        end = lines("uc", 8)
        for lens in ("eye", "wing", None):
            with self.subTest(saved=lens):
                shot, = (r for r in start if script(r).get("id") == (lens or "eye"))
                self.assertEqual(script(shot)["audio"]["effect"], "camera.mp3")
                self.assertGreaterEqual(script(shot)["audio"]["pauseMs"], shot["optionalEffects"][0]["durationMs"])
                self.assertEqual(script(shot)["next"], "lens")
                self.assertEqual(start[-1]["optionalEffects"], [])
                shown = []
                for row in end[6:]:
                    condition = script(row)["condition"]
                    self.assertEqual(condition["variable"], "ucLens")
                    if (lens == condition["value"]) == (condition["operator"] == "=="):
                        shown.append(row)
                question, answer = shown
                self.assertEqual(question["image"], shot["image"])
                self.assertNotIn(shot["image"], json.dumps(end[:6]))
                self.assertIn("glue" if lens == "wing" else "staring contest", answer["name"])
