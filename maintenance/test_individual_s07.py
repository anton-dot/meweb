"""The Other Earth. Compare two worlds, then two exposures on the red ship."""
import itertools
import json
import unittest

import check_story_translations as audit
from story_actions import sequence
from test_story_actions import accepted, lines, scene, script
from test_story_genres import after_reply


KEY = "g_the_other_earth"


class OtherEarth(unittest.TestCase):
    def test_the_accident_neither_dates_nor_explains_the_split(self):
        audit.check_story(KEY)
        self.assertEqual(list(sequence(KEY)), "choice search words differences write".split())
        for n in range(2, 7):
            cast = {a["id"]: (a["image"].split("/")[-1], a["isRight"]) for a in scene("s07", n)["actors"]}
            self.assertEqual(cast, {"Noor": ("noor.webp", False), "Nura": ("nura.webp", True)})
        self.assertTrue(lines("s07", 2)[2]["image"].endswith("/twins.webp"))
        winter = lines("s07", 3)
        self.assertTrue(winter[0]["image"].endswith("/signatures.webp"))
        self.assertTrue(winter[4]["image"].endswith("/lake.webp"))
        task = winter[5]
        self.assertEqual(task["replyActor"], "Noor")
        self.assertEqual(accepted(task), {"our lives were already different by then"})
        wrong = {a["name"]: script(a).get("onMiss", script(task)["onMiss"])
                 for a in task["actions"] if not a["isCorrect"]}
        reactions = {script(r)["id"]: r["name"] for r in winter[6:8]}
        self.assertIn("every day", reactions[wrong["That was the first difference in our lives."]])
        self.assertIn("thinner", reactions[wrong["Your fall is what made our worlds different."]])
        self.assertIn("railing", after_reply(winter, task)["name"])
        self.assertEqual(winter[-1]["name"], "What railing?")

    def test_camera_and_time_change_but_the_light_does_not(self):
        charts = lines("s07", 4)
        self.assertEqual(script(charts[2])["search"]["targets"], ["single"])
        self.assertEqual(" ".join(script(charts[4])["words"]), "Our charts match except for one point of light.")
        module = audit.read("module/g_the_other_earth.json")
        readings = scene("s07", 5)
        for entry in (module, readings):
            self.assertIn("differences", entry["requiredStoryFeatures"])
        first, task, verdict = readings["items"][-3:]
        self.assertIn("Try the spare", first["name"])
        self.assertNotIn("replyActor", task)
        self.assertFalse(task["actions"])
        puzzle = script(task)["puzzle"]
        self.assertEqual(puzzle["kind"], "differences")
        self.assertEqual(puzzle["aspect"], 1)
        self.assertEqual(puzzle["first"], puzzle["second"])
        self.assertEqual(puzzle["first"], first["image"])
        self.assertEqual(puzzle["second"], verdict["image"])
        self.assertEqual(module["storyTranslations"][puzzle["hint"]].keys(), audit.LANGS)
        spots = puzzle["spots"]
        self.assertEqual([(r["before"], r["after"]) for r in spots],
                         [("MAIN", "SPARE"), ("08:41", "08:42")])
        self.assertIn("one minute later", verdict["name"])
        self.assertIn("Same coordinates", verdict["name"])
        self.assertEqual(script(verdict)["audio"]["effect"], "camera.mp3")

        def hits(x, y):
            return {i for i, s in enumerate(spots) if s["x"] <= x < s["x"] + s["w"]
                    and s["y"] <= y < s["y"] + s["h"]}

        for s in spots:
            self.assertGreaterEqual(s["w"], .48)
            self.assertGreaterEqual(s["h"], .22)
            self.assertGreaterEqual(min(s["x"], s["y"]), 0)
            self.assertLessEqual(max(s["x"] + s["w"], s["y"] + s["h"]), 1)
        self.assertLess(spots[0]["y"] + spots[0]["h"], spots[1]["y"])
        # Position of the bright spot on both copies of the same exposure.
        self.assertFalse(hits(.65, .41))
        for order in itertools.permutations([(.31, .15), (.69, .84)]):
            found = hits(*order[0])
            self.assertEqual(len(found), 1)
            self.assertEqual(found | hits(*order[0]), found)
            self.assertEqual(found | hits(*order[1]), {0, 1})

    def test_report_matches_exposures_without_committing_to_a_cause(self):
        chapter = scene("s07", 6)
        rows = chapter["items"]
        self.assertEqual(chapter["bg"], lines("s07", 5)[-1]["image"])
        prompt = rows[1]
        self.assertEqual((prompt["dialogType"], prompt["meta"], prompt["replyActor"]),
                         ("Write", "sentenceCheck", "Nura"))
        self.assertNotIn("words", script(prompt))
        self.assertEqual(script(prompt)["onMiss"], script(rows[2])["id"])
        self.assertIn("the spare", rows[2]["name"])
        self.assertIn("draw their own conclusions", after_reply(rows, prompt)["name"])
        answers = accepted(prompt)
        self.assertEqual(len(prompt["actions"]), len(answers))
        self.assertTrue({"both cameras recorded the same bright spot",
                         "both cameras captured the same spot at the same coordinates",
                         "the same bright spot appeared on both cameras",
                         "both cameras detected the same bright spot one minute apart"} <= answers)
        self.assertFalse(any("star" in s or "pixel" in s for s in answers))
        self.assertIn("teeth", rows[-2]["name"])
        self.assertNotIn(rows[-1]["image"], json.dumps([chapter["bg"], chapter["actors"], rows[:-1]]))
        self.assertIn("both moms", rows[-1]["name"])
