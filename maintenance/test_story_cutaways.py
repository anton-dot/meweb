"""Keep optional picture beats attached to their intended spoken lines."""
import shutil
import unittest

from check_story_sounds import decode, timing
from check_story_translations import ROOT, read


class StoryCutaways(unittest.TestCase):
    def test_picture_beats(self):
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
                routes = module.get("storyChapters") or module["cats"]
                self.assertIn(scene, [step["rUrl"] for chapter in routes
                                     for step in chapter["activities"]
                                     if step["aType"] == "Dialog"])
                path = f"/story/{folder}/bg/{image}"
                shot, = [s for s in module["optionalCutaways"]
                         if s["scene"] == scene and s["image"] == path]
                self.assertTrue((ROOT / path[1:]).is_file())
                data = read(f"story/{folder}/dlg/{scene}.json")
                line, = [item for item in data["items"]
                         if item.get("name") == shot["beforeText"]]
                self.assertFalse(line.get("actions"))
                audio = line.get("story", {}).get("audio", {})
                effects = [obj["effect"] for obj in (shot, audio) if obj.get("effect")]
                self.assertEqual(effects, [sound] if sound else [])
                if sound:
                    file = ROOT / "story" / folder / "audio" / sound
                    self.assertTrue(file.is_file())
                    if shutil.which("ffmpeg"):
                        length, last = timing(*decode(file))
                        window = max(shot.get("durationMs", 0), audio.get("pauseMs", 0))
                        self.assertLessEqual(length, window)
                        self.assertLessEqual(last + 80, window)
