"""Why Artists Paint. Follow a wet trail and compare the harbor at night."""
import json
import shutil
import subprocess
import unittest

import check_story_translations as audit
from story_actions import sequence
from test_story_actions import accepted, script
from test_story_genres import after_reply, answer_key, scenes


KEY = "g_why_artists_paint"


def bg(name):
    return f"/story/s61/bg/{name}.webp"


def hit(spot, x, y):
    return spot["x"] <= x < spot["x"] + spot["w"] and spot["y"] <= y < spot["y"] + spot["h"]


class WhyArtistsPaint(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.game = audit.read(f"module/{KEY}.json")
        cls.scenes = [s for _, s in scenes(KEY)]
        cls.rows = [s["items"] for s in cls.scenes]
        cls.board = script(cls.rows[5][1])["puzzle"]

    def test_the_guard_watches_the_tracks_and_lowers_the_net(self):
        self.assertEqual(list(sequence(KEY)), "choice words talk differences write".split())
        opening, tracks, circles = self.rows[:3]
        self.assertEqual(script(opening[2])["audio"]["effect"], "drops.mp3")
        self.assertEqual(opening[-1]["image"], bg("clock"))
        self.assertIn("might be", tracks[0]["name"])
        self.assertEqual(tracks[1]["image"], bg("net"))
        self.assertEqual(tracks[4]["image"], bg("02"))
        self.assertEqual(accepted(tracks[5]), {"it went back toward the sea"})
        self.assertEqual(after_reply(tracks, tracks[5])["image"], bg("net"))
        self.assertEqual(circles[2]["image"], bg("gills"))
        self.assertIn("can't be", circles[1]["name"])
        self.assertEqual(" ".join(script(circles[4])["words"]),
                         "It might be trying to get back into the painting.")

    def test_ears_then_reunion_only_after_naming_the_room(self):
        hall = self.rows[3]
        prompt = hall[2]
        self.assertEqual(prompt["replyActor"], "Lina")
        self.assertEqual(prompt["image"], bg("door"))
        self.assertEqual(hall[3]["image"], prompt["image"])
        self.assertNotIn("words", script(prompt))
        answers = accepted(prompt)
        self.assertEqual(len(answers), len(prompt["actions"]))
        for s in ["It must've gone into the portrait gallery.",
                  "It might have gone into the portrait gallery.",
                  "I think it's in the portrait gallery.", "The tracks lead into the portrait gallery."]:
            self.assertIn(answer_key(s), answers)
        for s in ["I think it went through the door.", "It went back toward the sea.",
                  "It came out of the portrait gallery.", "It ran toward the bench."]:
            self.assertNotIn(answer_key(s), answers)
        self.assertEqual(prompt["dialogType"], "Talk")
        self.assertNotIn("next", script(prompt))
        self.assertEqual(script(prompt)["onMiss"], script(hall[3])["id"])
        model, reveal, guard, hug, mother = hall[4:]
        self.assertEqual(model["image"], prompt["image"])
        self.assertEqual(model["actor"], "Lina")
        self.assertIn(answer_key(model["name"]), answers)
        self.assertEqual({script(a)["next"] for a in prompt["actions"]}, {script(reveal)["id"]})
        self.assertEqual(reveal["image"], bg("04"))
        self.assertNotIn(bg("hug"), json.dumps([self.scenes[:3], hall[:7]]))
        self.assertIn("clock", guard["name"])
        self.assertEqual(hug["image"], bg("hug"))
        self.assertIn("touch noses", hug["name"])
        self.assertIn("mother", mother["name"])

    def test_tap_both_lamps_then_use_the_reflection_as_evidence(self):
        sketch, photo = self.rows[4:6]
        self.assertEqual(sketch[0]["image"], bg("together"))
        self.assertIn("Leave a light on", sketch[3]["name"])
        self.assertEqual(sketch[-1]["image"], self.board["second"])
        for source in (self.game, self.scenes[5]):
            self.assertIn("differences", source["requiredStoryFeatures"])
        self.assertEqual(self.board["kind"], "differences")
        self.assertEqual(self.board["aspect"], 1)
        self.assertEqual(self.board["first"], bg("06"))
        self.assertEqual(self.board["second"], bg("dark"))
        self.assertIn("two white dots", photo[1]["name"])
        self.assertEqual(self.game["storyTranslations"][self.board["hint"]].keys(), audit.LANGS)
        spots = self.board["spots"]
        self.assertEqual(len(spots), 2)
        self.assertEqual([hit(s, .12, .34) for s in spots], [True, False])
        self.assertEqual([hit(s, .89, .24) for s in spots], [False, True])
        for x, y in ((.12, .52), (.12, .78), (.53, .3), (.9, .53)):
            self.assertFalse(any(hit(s, x, y) for s in spots))
        self.assertNotIn("left", " ".join(r["name"] for r in photo[:6]).lower())
        request = photo[5]
        self.assertEqual(request["replyActor"], "Guard")
        self.assertEqual(request["image"], self.board["first"])
        self.assertEqual(photo[6]["image"], request["image"])
        self.assertEqual(after_reply(photo, request)["image"], bg("dip"))
        answers = accepted(request)
        self.assertIn(answer_key("The left one. It lit up the water."), answers)
        self.assertEqual(len(answers), len(request["actions"]))
        for s in ("The left one. It casts a white line on the waves.",
                  "The one on the left. I can see its reflection in the sea.",
                  "The one on the left. It lights up the water."):
            self.assertIn(answer_key(s), answers)
        for s in ("The left one.", "The right one. It lights up the water.",
                  "It was reflected in the sea.", "The left one. It lights up the rocks."):
            self.assertNotIn(answer_key(s), answers)

    @unittest.skipUnless(shutil.which("ffmpeg"), "Pixel check needs FFmpeg")
    def test_each_target_covers_a_lit_tower_and_only_the_left_light_reaches_the_water(self):
        size = 260
        pixels = []
        for path in (self.board["first"], self.board["second"]):
            raw = subprocess.check_output(["ffmpeg", "-v", "error", "-i", str(audit.ROOT / path[1:]),
                                           "-vf", f"scale={size}:{size}", "-pix_fmt", "rgb24",
                                           "-f", "rawvideo", "-"])
            self.assertEqual(len(raw), size * size * 3)
            pixels.append([(i//3 % size/size, i//3//size/size)
                           for i in range(0, len(raw), 3) if min(raw[i:i+3]) > 180])
        old, new = pixels
        for spot in self.board["spots"]:
            self.assertGreater(sum(hit(spot, x, y) for x, y in old), 8)
            self.assertFalse(any(hit(spot, x, y) for x, y in new))
        self.assertGreater(sum(y > .51 and x < .24 for x, y in old), 250)
        self.assertFalse(any(y > .51 and x > .76 for x, y in old))
        self.assertFalse(any(y > .51 and x < .24 for x, y in new))

    def test_the_paw_at_the_frame_and_the_paw_at_the_window(self):
        home, morning = self.rows[6:]
        self.assertEqual([r["image"] for r in home if "image" in r],
                         [bg(k) for k in ("paint", "dive", "paw", "07", "06")])
        self.assertEqual(script(home[1])["audio"]["effect"], "dive.mp3")
        self.assertGreater(script(home[1])["audio"]["pauseMs"], 1645)
        self.assertEqual(home[1]["optionalCardEffects"]["enter"]["type"], "ripple")
        self.assertIn("walk", home[-2]["name"])
        self.assertEqual([r["image"] for r in morning if "image" in r],
                         [bg(k) for k in ("mural", "lamp", "08")])
        self.assertEqual(script(morning[1])["audio"]["effect"], script(home[0])["audio"]["effect"])
        self.assertNotIn(bg("08"), json.dumps([self.scenes[:7], morning[:-1]]))
        self.assertEqual(morning[-1]["optionalCardEffects"]["enter"]["type"], "glow")

    def test_portraits_clues_and_localized_retries(self):
        audit.check_story(KEY)
        for chapter, scene in zip(self.game["storyChapters"], self.scenes):
            self.assertEqual(chapter["bgimg"], scene["bg"])
            self.assertNotIn(chapter["bgimg"], [bg(k) for k in ("hug", "07", "08", "lamp")])
            cast = {a["id"]: a["image"] for a in scene["actors"]}
            self.assertNotEqual(cast["Lina"], cast["Guard"])
            for index, row in enumerate(scene["items"]):
                if row["actions"]:
                    self.assertIn(row["replyActor"], cast)
                    retry = script(scene["items"][index+1])
                    self.assertEqual(script(row)["onMiss"], retry["id"])
                    help_info = script(row)["mistakes"]
                    self.assertEqual((help_info["limit"], help_info["hintAfter"], help_info["penalty"]),
                                     (0, 2, False))
                else:
                    self.assertNotIn("replyActor", row)
                for item in [row, *row["actions"]]:
                    self.assertEqual({t["lang"] for t in item["translates"]}, audit.REQUIRED)
