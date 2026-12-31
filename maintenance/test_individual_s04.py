"""We Come in Peace. A fading countdown followed by a message in three groups."""
import unittest

import check_story_translations as audit
from story_actions import sequence
from test_story_actions import accepted, lines, script
from test_story_genres import after_reply


KEY = "g_we_come_in_peace"


class WeComeInPeace(unittest.TestCase):
    def test_the_last_light_goes_dark_before_the_log_entry(self):
        audit.check_story(KEY)
        self.assertEqual(list(sequence(KEY)), "choice words write mirrors".split())
        versions = lines("s04", 2)
        self.assertIn("offering us protection", versions[1]["name"])
        self.assertIn("might be asking for protection", versions[3]["name"])
        self.assertIn("surrendering", versions[4]["name"])
        speech = lines("s04", 3)
        self.assertIn("every second", speech[2]["name"])
        self.assertEqual(accepted(speech[3]), {"this could be a distress signal"})
        self.assertEqual(speech[3]["replyActor"], "Ana")
        self.assertEqual(script(speech[3])["onMiss"], script(speech[4])["id"])
        rescue = lines("s04", 4)
        self.assertFalse(any(r["actions"] for r in rescue))
        thrust, lights, clear = rescue[-3:]
        self.assertIn("Thirty seconds. Thirty lights", rescue[2]["name"])
        self.assertTrue(thrust["image"].endswith("/tugs.webp"))
        self.assertTrue(lights["image"].endswith("/lights.webp"))
        self.assertIn("Three seconds left. Three lights. Two. One.", lights["name"])
        self.assertIn("last light goes out", clear["name"])
        self.assertIn("slips past", clear["name"])
        self.assertTrue(clear["image"].endswith("/clear.webp"))
        self.assertEqual(clear["bg"], clear["image"])
        log = lines("s04", 5)
        self.assertIn("Six feet", log[1]["name"])
        self.assertEqual(lights["image"], log[2]["image"])
        self.assertEqual(log[2]["replyActor"], "Ana")
        self.assertEqual(" ".join(script(log[2])["words"]), "It might have been a countdown.")
        self.assertEqual(script(log[2])["onMiss"], script(log[3])["id"])

    def test_ana_can_infer_the_meaning_without_a_vocabulary_prompt(self):
        rows = lines("s04", 6)
        signal, track, question, retry = rows[:4]
        self.assertIn("three groups of three", signal["name"])
        self.assertNotEqual(signal["image"], lines("s04", 4)[-2]["image"])
        self.assertTrue(track["image"].endswith("/lead.webp"))
        self.assertIn("beam followed", track["name"])
        self.assertIn("crew that saved them", track["name"])
        self.assertEqual((question["replyActor"], question["dialogType"], question["meta"]),
                         ("Ana", "Write", "sentenceCheck"))
        self.assertNotIn("words", script(question))
        self.assertIn("guess", question["name"])
        for line in rows[:3]:
            for item in [line, *line["translates"]]:
                self.assertNotIn("thank", item["name"].lower())
        forms = accepted(question)
        self.assertEqual(len(forms), len(question["actions"]))
        self.assertTrue({"they might be thanking the crew", "maybe they're saying thank you",
                         "they could be thanking the crew of the lead tug",
                         "i think they want to thank the rescuers",
                         "it might mean thank you", "they may be expressing gratitude"} <= forms)
        self.assertFalse({"thanks", "they are thanking the crew", "they're saying thank you",
                          "they want a countdown", "they might be surrendering"} & forms)
        self.assertEqual(script(question)["onMiss"], script(retry)["id"])
        self.assertEqual(script(question)["mistakes"]["hintAfter"], 2)
        self.assertIn("saved your life", retry["name"])
        self.assertIn("line up the mirrors", after_reply(rows, question)["name"])

    def test_the_red_button_returns_only_after_the_alignment(self):
        start = lines("s04", 3)[0]
        rows = lines("s04", 6)
        self.assertIn("Eleven years", start["name"])
        question, = (r for r in rows if r["actions"])
        mirrors, = (r for r in rows if "puzzle" in script(r))
        self.assertLess(rows.index(question), rows.index(mirrors))
        self.assertNotIn("replyActor", mirrors)
        sent = after_reply(rows, mirrors)
        self.assertEqual(start["image"], sent["image"])
        self.assertIn("same nine flashes", sent["name"])
        self.assertIn("first word", rows[-1]["name"])
        for row, name, duration in ((rows[0], "signal.mp3", 2247), (sent, "reply.mp3", 2456)):
            sound = script(row)["audio"]
            self.assertEqual(sound["effect"], name)
            self.assertGreaterEqual(sound["pauseMs"], duration)
        for row in lines("s04", 4) + rows:
            self.assertFalse(row.get("optionalEffects"))
            self.assertNotIn("effects", script(row))
            self.assertNotIn("timer", script(row))
            for cue in row.get("optionalCardEffects", {}).values():
                self.assertEqual(cue["type"], "dissolve")
                self.assertLess(cue["durationMs"], script(row)["audio"]["pauseMs"])
