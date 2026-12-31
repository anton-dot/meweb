"""The kite frees a cloud, and the cloud comes back by choice."""
import unittest

import check_story_translations as audit
from story_actions import sequence
from test_story_actions import accepted, lines, scene, script
from test_story_genres import after_reply, answer_key


KEY = "g_cloud_on_a_string"


class LastBow(unittest.TestCase):
    def test_snag_then_a_reason_to_wait(self):
        audit.check_story(KEY)
        self.assertEqual(list(sequence(KEY)), ["choice", "words", "search", "write"])
        launch = scene("s77", 2)
        rows = launch["items"]
        self.assertIn("please blow", rows[0]["name"])
        catch = next(r for r in rows if r["actor"] == "Cloud")
        self.assertIn("stuck", catch["name"])
        self.assertTrue(catch["bg"].endswith("/caught.webp"))
        self.assertNotIn(catch["bg"], [launch["bg"], *(r.get("bg") for r in rows[:rows.index(catch)])])
        self.assertIn("last bow", rows[-1]["name"])
        yard = lines("s77", 3)
        self.assertIn("smaller", yard[1]["name"])
        self.assertEqual(yard[4]["name"], "Can I start now?")
        self.assertEqual(accepted(yard[4]), {"wait please"})
        self.assertEqual(yard[5]["actor"], "Neighbor")
        self.assertEqual(script(yard[4])["onMiss"], script(yard[5])["id"])
        self.assertIn("full", after_reply(yard, yard[4])["name"])

    def test_wind_then_the_choice_of_flowers(self):
        hill = lines("s77", 4)
        self.assertEqual(hill[1]["optionalCardEffects"]["enter"]["type"], "sway")
        build = hill[3]
        self.assertNotIn("blow harder", build["name"].lower())
        self.assertEqual(script(build)["words"], ["Blow", "harder,", "please!"])
        self.assertEqual(build["replyActor"], "Oskar")
        self.assertEqual(script(build)["onMiss"], script(hill[4])["id"])
        self.assertFalse(any("audio" in script(r) for r in hill[:5]))
        self.assertEqual(script(after_reply(hill, build))["audio"]["effect"], "wind.mp3")
        board = script(hill[8])["search"]
        self.assertEqual(board["targets"], ["pots"])
        for x, y, expected in [(176, 247, "sheets"), (380, 209, "water"), (134, 451, "yard"),
                               (529, 288, "pots"), (565, 260, "pots"), (734, 328, "pots")]:
            zone, = (s["id"] for s in board["spots"] if s["x"] <= x < s["x"] + s["w"]
                     and s["y"] <= y < s["y"] + s["h"])
            self.assertEqual(zone, expected)
        self.assertNotIn("replyActor", hill[8])
        self.assertEqual([r["actor"] for r in hill[9:12]], ["Oskar", "Cloud", "Liv"])

    def test_oskar_can_lift_the_wait_in_his_own_words(self):
        flowers = lines("s77", 5)
        self.assertEqual(flowers[2]["actor"], "Cloud")
        self.assertIn("Wait", flowers[2]["name"])
        task = flowers[4]
        self.assertEqual(task["replyActor"], "Oskar")
        self.assertEqual(task["meta"], "sentenceCheck")
        self.assertNotIn("words", script(task))
        answers = accepted(task)
        self.assertEqual(len(answers), len(task["actions"]))
        self.assertTrue(answers.isdisjoint(answer_key(r["name"]) for i in range(1, 6)
                                            for r in lines("s77", i)))
        for phrase in ("Rain here, please!", "Start now, please!", "Please rain now!",
                       "Could you water these flowers?", "Can you please rain on the red flowers?",
                       "Please help them!", "Could you make it rain?"):
            self.assertIn(answer_key(phrase), answers)
        for phrase in ("Wait, please!", "Rain on the sheets, please!", "Please stop raining!",
                       "Blow harder, please!", "Water the flowers!"):
            self.assertNotIn(answer_key(phrase), answers)
        self.assertEqual(script(task)["mistakes"]["hintAfter"], 2)
        self.assertIn("need water", flowers[5]["name"])
        self.assertEqual(after_reply(flowers, task)["name"], "With pleasure!")

    def test_dry_sheets_and_empty_sky_before_the_return(self):
        final = scene("s77", 6)
        rain, release, bye, alone, back, liv, last = final["items"]
        self.assertTrue(final["bg"].endswith("/06.webp"))
        self.assertEqual(script(rain)["audio"]["effect"], "rain.mp3")
        self.assertEqual(rain["optionalEffects"][0]["type"], "rain")
        self.assertEqual(release["optionalEffects"], [])
        self.assertIn("smaller", rain["name"])
        self.assertIn("bow", release["name"])
        self.assertTrue(release["bg"].endswith("/free.webp"))
        self.assertEqual(bye["actor"], "Cloud")
        self.assertTrue(alone["bg"].endswith("/empty.webp"))
        self.assertIn("Dry sheets", alone["name"])
        self.assertEqual(back["bg"], release["bg"])
        self.assertEqual(back["optionalCardEffects"]["enter"]["type"], "fade")
        for row in (release, alone, back):
            self.assertTrue((audit.ROOT / row["bg"].lstrip("/")).is_file())
        self.assertEqual(liv["name"], "Stuck again?")
        self.assertEqual(last["name"], "No. Can I have another ride, please?")
        self.assertFalse(any(r["actions"] for r in final["items"]))
