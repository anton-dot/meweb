"""The Generation Ship. The miller's glass, the archivist's name and six grains."""
import json
import shutil
import subprocess
import unittest

import check_story_translations as audit
from story_actions import sequence
from test_story_actions import accepted, script
from test_story_genres import after_reply, scenes


KEY = "g_the_generation_ship"


class GenerationShip(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.module = audit.read(f"module/{KEY}.json")
        cls.scenes = [data for _, data in scenes(KEY)]
        cls.chapters = [s["items"] for s in cls.scenes]

    def test_glass_and_seeds_before_the_stars(self):
        audit.check_story(KEY)
        self.assertEqual(list(sequence(KEY)), "overlay choice words decision write".split())
        self.assertIn("overlay", self.module["requiredStoryFeatures"])
        self.assertIn("overlay", self.scenes[1]["requiredStoryFeatures"])
        glass, archive, waterfall, window = self.chapters[:4]
        self.assertTrue(glass[2]["image"].endswith("/shard.webp"))
        self.assertIn("open sky", glass[-1]["name"])
        task, = (r for r in archive if "puzzle" in script(r))
        self.assertFalse(task["actions"])
        self.assertNotIn("replyActor", task)
        step = script(task)
        p = step["puzzle"]
        self.assertEqual((p["kind"], p["aspect"]), ("overlay", 1.5))
        self.assertEqual(archive[3]["image"], p["first"])
        self.assertIn("six lights", archive[4]["name"])
        self.assertFalse(step["mistakes"]["penalty"])
        self.assertEqual(step["mistakes"]["hintAfter"], 2)
        self.assertEqual(step["mistakes"]["hint"], p["hint"])
        self.assertEqual(self.module["storyTranslations"][p["hint"]].keys(), audit.LANGS)
        self.assertEqual(step["onMiss"], script(archive[archive.index(task)+1])["id"])
        result = after_reply(archive, task)
        earlier = json.dumps(archive[:archive.index(result)])
        self.assertNotIn("stars", earlier)
        self.assertNotIn(result["image"], earlier)
        self.assertIn("drawing stars", result["name"])
        self.assertEqual(result["image"], waterfall[1]["image"])
        self.assertIn("led us to this window", window[4]["name"])

    @unittest.skipUnless(shutil.which("ffmpeg"), "Media check needs FFmpeg")
    def test_each_transparent_ring_fits_one_seed(self):
        # Read real pixels, including the alpha channel of the overlay.
        task, = (r for r in self.chapters[1] if "puzzle" in script(r))
        p = script(task)["puzzle"]

        def pixels(url):
            data = subprocess.check_output(["ffmpeg", "-v", "error", "-i", str(audit.ROOT / url[1:]),
                                            "-pix_fmt", "rgba", "-f", "rawvideo", "-"])
            self.assertEqual(len(data), 900 * 600 * 4)
            return lambda x, y: data[(y*900+x)*4:(y*900+x+1)*4]

        seeds = pixels(p["first"])
        rings = pixels(p["second"])
        result = pixels(after_reply(self.chapters[1], task)["image"])
        dx, dy = round(900*p["x"]), round(600*p["y"])
        self.assertLess(p["x"], -p["tolerance"])
        self.assertGreater(p["y"], p["tolerance"])
        self.assertEqual(rings(0, 0)[3], 0)
        for i in range(6):
            x, y = 120 + i*108, 220 + (i % 2)*87
            self.assertGreater(seeds(x+5, y)[0], 200)
            self.assertGreater(result(x+5, y)[0], 185)
            self.assertLess(rings(x-dx, y-dy)[3], 48)
            for side in (40, -40):
                self.assertGreater(rings(x-dx+side, y-dy)[3], 225)
                self.assertGreater(result(x+side, y)[2], 220)

    def test_permission_then_destination_then_an_independent_soil_prediction(self):
        _, archive, waterfall, window, _, field = self.chapters
        self.assertIn("According to the label", archive[2]["name"])
        self.assertEqual(accepted(waterfall[6]), {"according to the record we can open it now"})
        self.assertEqual(waterfall[6]["replyActor"], "Sela")
        self.assertEqual(window[4]["replyActor"], "Oren")
        self.assertEqual(" ".join(script(window[4])["words"]),
                         "According to the chart, this might be our destination.")
        prompt, = (r for r in field if r["dialogType"] == "Write")
        self.assertEqual(prompt["replyActor"], "Oren")
        self.assertNotIn("words", script(prompt))
        self.assertNotIn("According to the report", " ".join(r["name"] for r in field[:9]))
        self.assertIn("put your name", field[7]["name"])
        for r in (waterfall[6], window[4], prompt):
            self.assertFalse(script(r)["mistakes"]["penalty"])
            self.assertEqual(script(r)["mistakes"]["hintAfter"], 2)
        answers = accepted(prompt)
        self.assertTrue({"according to the report wheat might grow here",
                         "wheat could grow here according to the soil report"} <= answers)
        self.assertFalse(any("will" in a.split() for a in answers))
        self.assertEqual(script(prompt)["onMiss"], script(field[9])["id"])

    def test_two_children_and_legacy_saves_lead_to_the_same_signed_page(self):
        cabin, field = self.chapters[-2:]
        for i in (4, 5):
            self.assertEqual(self.module["storyChapters"][i]["bgimg"], self.scenes[i]["bg"])
        choice, = (r for r in cabin if r["actions"])
        self.assertEqual({script(a)["set"]["s06Sky"] for a in choice["actions"]}, {"glass", "chart"})
        for saved in [{}, *(script(a)["set"] for a in choice["actions"])]:
            state = json.loads(json.dumps(saved))
            visible = []
            for r in field:
                rule = script(r).get("condition")
                if not rule or state.get(rule["variable"]) == rule["value"]:
                    visible.append(r)
            with self.subTest(saved=state):
                frames = [r["image"].split("/")[-1] for r in visible if "image" in r]
                self.assertEqual("boy.webp" in frames, state.get("s06Sky") == "chart")
                self.assertEqual("girl.webp" in frames, state.get("s06Sky") == "glass")
                task, = (r for r in visible if r["dialogType"] == "Write")
                signed = after_reply(visible, task)
                self.assertIn("The prediction is his.", signed["name"])
                self.assertEqual(script(signed)["audio"]["effect"], "pen.mp3")
                self.assertNotIn("boy.webp", json.dumps(visible[:visible.index(signed)]))
                self.assertNotIn("shoot.webp", json.dumps(visible[:-1]))
                self.assertIn("Three weeks later", visible[-2]["name"])
                self.assertEqual(frames[-2:], ["06.webp", "shoot.webp"])
                self.assertEqual(visible[-1]["optionalCardEffects"]["enter"]["type"], "pageTurn")
