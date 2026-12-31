"""One passage across two charts, with the helm facing north."""
import unittest

import check_story_translations as audit
from story_actions import sequence
from test_story_actions import accepted, script
from test_story_genres import TIDE, after_reply, scenes


class Lighthouse(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.chapters = [data for _, data in scenes(TIDE)]
        cls.module = audit.read(f"module/{TIDE}.json")

    def test_chart_halves_meet_at_the_turn(self):
        self.assertEqual(list(sequence(TIDE)), "choice words choice write choice overlay write".split())
        rows = self.chapters[12]["items"]
        placement, = (r for r in rows if script(r).get("puzzle"))
        self.assertFalse(placement["actions"])
        self.assertNotIn("replyActor", placement)
        step = script(placement)
        self.assertEqual(step["onMiss"], script(rows[7])["id"])
        self.assertFalse(step["mistakes"]["penalty"])
        puzzle = step["puzzle"]
        self.assertEqual(puzzle["hint"], step["mistakes"]["hint"])
        self.assertEqual((puzzle["kind"], puzzle["aspect"]), ("overlay", 1.5))
        for k in ("x", "y"):
            self.assertAlmostEqual(abs(puzzle[k]), 3 * puzzle["tolerance"])
        # Red tower and course endpoint on the transparent chart move together.
        for start, end in [((148, 344), (256, 272)), ((467, 424), (575, 352))]:
            self.assertAlmostEqual(start[0] + puzzle["x"] * 900, end[0])
            self.assertAlmostEqual(start[1] + puzzle["y"] * 600, end[1])
        self.assertTrue(puzzle["first"].endswith("chart-new.webp"))
        self.assertTrue(puzzle["second"].endswith("chart-old.webp"))
        result = after_reply(rows, placement)
        self.assertIn("between the black rocks", result["name"])
        self.assertEqual(result["image"], "/story/ti/img/passage.webp")
        for url in (puzzle["first"], puzzle["second"], result["image"]):
            data = (audit.ROOT / url.lstrip("/")).read_bytes()
            self.assertEqual(data[8:12], b"WEBP")
            if data[12:16] == b"VP8X":
                wh = [1 + int.from_bytes(data[k:k+3], "little") for k in (24, 27)]
                self.assertTrue(data[20] & 16)
            else:
                self.assertEqual(data[12:16], b"VP8 ")
                wh = [int.from_bytes(data[k:k+2], "little") & 16383 for k in (26, 28)]
            self.assertEqual(wh, [900, 600])
        self.assertTrue(all(r.get("image") != result["image"] for r in rows[:8]))
        self.assertIn("North is at the top", rows[5]["name"])
        self.assertEqual(script(rows[5])["journal"][0]["text"], rows[5]["name"])

    def test_navigation_accepts_the_two_reference_frames(self):
        rows = self.chapters[12]["items"]
        task, = (r for r in rows if r["dialogType"] == "Write")
        self.assertEqual(task["replyActor"], "May")
        self.assertTrue(all(r["image"] == task["image"] for r in rows[8:14]))
        self.assertIn("heading north", rows[10]["name"])
        self.assertIn("east edge", rows[11]["name"])
        self.assertNotRegex(task["name"], "right|left|starboard")
        forms = accepted(task)
        self.assertTrue({"keep the red buoy on your right", "leave the red buoy to starboard",
                         "pass to the left of the red buoy", "tom go left of the red buoy"} <= forms)
        self.assertTrue(forms.isdisjoint({"keep the red buoy on your left", "go right of the red buoy",
                                         "leave the red buoy to port", "turn right"}))
        self.assertIn("twice", after_reply(rows, task)["name"])

    def test_wait_for_two_flashes_and_keep_the_box_closed(self):
        last = self.chapters[-1]
        rows = last["items"]
        for row in rows[:2]:
            effect, = row["optionalEffects"]
            self.assertEqual(effect["type"], "flash")
            self.assertLess(effect["durationMs"], script(row)["audio"]["pauseMs"])
        self.assertIn("wait", rows[0]["name"])
        self.assertIn("oars", rows[1]["name"])
        self.assertEqual(rows[2]["optionalEffects"], [])
        self.assertNotIn("14a.webp", self.module["storyChapters"][-1]["bgimg"])
        self.assertNotIn("14a.webp", last["bg"])
        self.assertFalse(any(r["actions"] for r in rows))
        self.assertIn("tin box", rows[13]["name"])
        self.assertIn("marble", rows[20]["name"])
        self.assertTrue(rows[20]["image"].endswith("15.webp"))
        self.assertIn("note under it", rows[21]["name"])
        self.assertEqual(len(rows[22]["name"].split()), 5)
        self.assertIn("fourteenth", rows[-1]["name"])
