"""The restriction on lying, Ren's son and the price of a collar."""
import json
import unittest

import check_story_translations as audit
from test_story_actions import lines, scene, script


class Collar(unittest.TestCase):
    def test_basil_cannot_get_the_lie_out(self):
        audit.check_story("g_the_man_who_never_lied")
        room = lines("s37", 2)
        assert_robe, stop = room[3:5]
        self.assertEqual((assert_robe["actor"], stop["actor"]), ("Ren", "Basil"))
        self.assertIn("love the collar", assert_robe["name"])
        self.assertIn("l…", stop["name"])
        self.assertGreater(script(stop)["audio"]["pauseMs"], 0)
        self.assertIn("fleet", room[5]["name"])
        self.assertIn("first boat", room[-1]["name"])
        for n in (1, 2, 3, 4, 6):
            actors = {a["id"]: a["image"] for a in scene("s37", n)["actors"]}
            self.assertNotEqual(actors["Basil"], actors["Ren"])

    def test_the_signal_and_the_beak_marks(self):
        landing = lines("s37", 5)
        collar = landing[4]["image"]
        self.assertTrue(collar.endswith("/collar.webp"))
        self.assertIn("Three", landing[4]["name"])
        self.assertEqual(collar, lines("s37", 6)[-1]["image"])
        self.assertTrue(landing[-1]["image"].endswith("/son.webp"))
        self.assertNotIn(landing[-1]["image"], json.dumps(landing[:-1]))
        self.assertIn("call my son back", landing[-3]["name"])
        self.assertIn("both hands", landing[-1]["name"])
        self.assertEqual(landing[-1]["optionalCardEffects"]["enter"]["type"], "fade")
