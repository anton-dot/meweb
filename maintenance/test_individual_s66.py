"""Kit describes Ben's family, then his sister tells Kit what she spotted."""
import json
import unittest

import check_story_translations as audit
from test_story_actions import accepted, lines, scene, script
from test_story_genres import after_reply


class WhoseTail(unittest.TestCase):
    def test_five_faces_and_three_distinct_bows(self):
        audit.check_story("g_whose_tail")
        for n in (3, 4, 5, 6):
            cast = {a["id"]: a["image"] for a in scene("s66", n)["actors"]}
            self.assertEqual(len(set(cast.values())), len(cast))
            self.assertTrue(cast["Sister"].endswith("/sister.webp"))
            for who in ("Dad", "Mom"):
                if who in cast:
                    self.assertTrue(cast[who].endswith("/" + who.lower() + ".webp"))
        self.assertNotIn("/boo.webp", json.dumps(scene("s66", 4)["actors"]))
        self.assertNotIn("/found.webp", json.dumps(scene("s66", 5)["actors"]))
        self.assertEqual(lines("s66", 3)[5]["bg"], scene("s66", 6)["bg"])

    def test_same_rustle_different_clue_and_speaker(self):
        before, end = lines("s66", 3), lines("s66", 6)
        self.assertEqual(before[5]["name"], end[0]["name"])
        self.assertEqual(script(before[5])["audio"], script(end[0])["audio"])
        self.assertTrue(end[0]["image"].endswith("/peek.webp"))
        self.assertNotIn("/06.webp", json.dumps([scene("s66", 6)["actors"], end[0]]))
        task = end[5]
        self.assertNotIn("ears", " ".join(r["name"].lower() for r in end[:6]))
        self.assertEqual((lines("s66", 4)[3]["replyActor"], task["replyActor"]), ("Kit", "Sister"))
        self.assertNotIn("words", script(task))
        self.assertTrue({"your ears", "your long ears", "your big ears kit", "your pink ears", "your long pink ears"} <= accepted(task))
        self.assertTrue({"my ears", "your feet", "your tail", "your sister"}.isdisjoint(accepted(task)))
        self.assertEqual(script(task)["onMiss"], script(end[6])["id"])
        self.assertFalse(script(task)["mistakes"]["penalty"])
        self.assertEqual(script(task)["mistakes"]["hintAfter"], 2)
        self.assertEqual(after_reply(end, task)["bg"], scene("s66", 6)["bg"])
        result = script(task)["results"]["words"][0]
        self.assertEqual(result["name"], "Your ears!")
        self.assertEqual(result["translates"], task["actions"][0]["translates"])
        for phrase in (task, *task["actions"], *end[6:]):
            self.assertEqual({t["lang"] for t in phrase["translates"]}, audit.REQUIRED)
