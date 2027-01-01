"""Keep optional picture beats attached to their intended spoken lines."""
import shutil
import unittest

from check_story_sounds import decode, timing
from check_story_translations import ROOT, read


class StoryCutaways(unittest.TestCase):
    def test_picture_beats(self):
        # The first five stories use existing backgrounds, outside cutaway/.
        for name, scene, image, sound in [
            ("g_pearl_for_baba_darya", "01-scene", "deck.webp", "steps.mp3"),
            ("g_candle_mixup", "01-scene", "01.webp", "phone.mp3"),
            ("g_when_pigs_fly", "03-scene", "03.webp", None),
            ("g_stove_on_skates", "03-scene", "03.webp", "skates.mp3"),
            ("g_tour_by_ferry", "06-scene", "06.webp", "cheer.mp3"),
        ]:
            with self.subTest(module=name):
                module = read(f"module/{name}.json")
                folder = module["dpath"]
                path = f"/story/{folder}/bg/{image}"
                shot, = [s for s in module["optionalCutaways"]
                         if s["scene"] == scene and s["image"] == path]
                data = read(f"story/{folder}/dlg/{scene}.json")
                line, = [item for item in data["items"]
                         if item.get("name") == shot["beforeText"]]
                audio = line.get("story", {}).get("audio", {})
                effects = [obj["effect"] for obj in (shot, audio) if obj.get("effect")]
                self.assertEqual(effects, [sound] if sound else [])

    def check_target(self, folder, shot):
        scene, path = shot["scene"], shot["image"]
        self.assertLessEqual(set(shot), {"scene", "image", "beforeText", "beforeId",
                                        "durationMs", "effect"})
        self.assertLessEqual(len(scene), 160)
        prefix = f"/story/{folder}/"
        self.assertTrue(path.startswith(prefix))
        self.assertRegex(path[len(prefix):], r"^(?:[a-zA-Z0-9_-]+/)*[a-zA-Z0-9_-]+\.(webp|png|jpg|jpeg)$")
        image = ROOT / path[1:]
        self.assertTrue(image.is_file())
        self.assertGreater(image.stat().st_size, 0)
        self.assertNotEqual("beforeId" in shot, "beforeText" in shot)
        use_id = "beforeId" in shot
        target = shot["beforeId" if use_id else "beforeText"]
        self.assertTrue(target.strip())
        lines = read(f"story/{folder}/dlg/{scene}.json")["items"]
        matches = [i for i, row in enumerate(lines)
                   if (row.get("story", {}).get("id") if use_id else row.get("name")) == target]
        self.assertEqual(len(matches), 1, shot)
        line = lines[matches[0]]
        self.assertEqual(line.get("dialogType", "Normal"), "Normal")
        self.assertFalse(line.get("actions"))
        self.assertIsNone(line.get("replyActor"))
        step = line.get("story", {})
        self.assertFalse(step.keys() & {
            "letters", "words", "wordGrid", "puzzle", "search", "findWord", "listen", "seconds",
        })
        self.check_audio(folder, shot, step.get("audio", {}))
        return scene, matches[0]

    def check_audio(self, folder, shot, audio):
        pause = audio.get("pauseMs", 0)
        if "durationMs" in shot:
            self.assertIsInstance(shot["durationMs"], int)
            self.assertIn(shot["durationMs"], range(500, 10001))
        window = max(pause, shot.get("durationMs", pause or 1800))
        effects = [s["effect"] for s in (audio, shot) if s.get("effect")]
        self.assertLessEqual(len(effects), 1)
        if effects:
            sound, = effects
            file = (ROOT / sound[1:] if sound.startswith("/") else
                    ROOT / "story" / folder / "audio" / sound)
            self.assertTrue(file.is_file())
            if shutil.which("ffmpeg"):
                length, last = timing(*decode(file))
                self.assertLessEqual(max(length, last + 80), window)

    def test_catalog_cutaways(self):
        images = set()
        for group in read("module/stories.json")["cats"]:
            for card in group["activities"]:
                name = card["rUrl"]
                module = read(f"module/{name}.json")
                if "optionalCutaways" not in module:
                    continue
                chapters = module.get("storyChapters") or module["cats"]
                routes = {a["rUrl"] for ch in chapters for a in ch["activities"]
                          if a["aType"] == "Dialog"}
                seen = set()
                shots = module["optionalCutaways"]
                self.assertLessEqual(len(shots), 32, name)
                for shot in shots:
                    with self.subTest(module=name, image=shot["image"]):
                        self.assertIn(shot["scene"], routes)
                        target = self.check_target(module["dpath"], shot)
                        self.assertNotIn(target, seen)
                        seen.add(target)
                        images.add(shot["image"])
        dedicated = {"/" + file.relative_to(ROOT).as_posix()
                     for file in (ROOT / "story").glob("*/cutaway/*") if file.is_file()}
        self.assertFalse(dedicated - images, sorted(dedicated - images))
