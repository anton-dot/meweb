"""Regression tests for optional maps and ordinary illustrated routes."""
import unittest
from pathlib import Path

import check_story_translations as audit


def visuals(name):
    return audit.read(f"module/g_{name}.json")["optionalMapVisuals"]


def visible_layers(name, done):
    return [layer for layer in visuals(name).get("layers", [])
            if layer.get("from", 0) <= done <= layer.get("through", done)]


class StoryMapFormats(unittest.TestCase):
    def test_fallback_and_optional_resources(self):
        for group in audit.read("module/stories.json")["cats"]:
            for card in group["activities"]:
                key = card["rUrl"]
                game = audit.read(f"module/{key}.json")
                spec = game.get("optionalMapVisuals")
                if spec is None:
                    continue
                with self.subTest(story=key):
                    self.assertNotIn("optionalMapVisuals", game.get("requiredStoryFeatures", []))
                    panel = game["startMap"]
                    count = len(game.get("storyChapters", game["cats"]))
                    self.assertEqual(len(panel["points"]), count)
                    self.assertEqual(spec["version"], 1)
                    self.assertIn(len(spec["images"]), {1, count})
                    layers = spec.get("layers", [])
                    self.assertLessEqual(len(layers), 16)
                    paths = {panel["image"], *spec["images"], *(l["image"] for l in layers)}
                    for path in paths:
                        self.assertTrue(path.startswith(f"/story/{game['dpath']}/"), path)
                        self.assertNotIn("..", Path(path).parts)
                        with (audit.ROOT / path[1:]).open("rb") as file:
                            head = file.read(12)
                        if path.endswith(".png"):
                            self.assertEqual(head[:8], b"\x89PNG\r\n\x1a\n", path)
                        else:
                            self.assertTrue(path.endswith(".webp"), path)
                            self.assertEqual(head[8:], b"WEBP", path)
                    for layer in layers:
                        start = layer.get("from", 0)
                        self.assertTrue(0 <= start <= layer.get("through", count) <= count)
                        self.assertTrue(start <= layer.get("stopAt", count) <= count)
                        self.assertIn(layer["motion"], {"still", "spin", "orbit", "pulse", "fall", "travel"})
                        if layer["motion"] == "travel":
                            self.assertTrue(1 <= len(layer["path"]) <= 64)
                        for x, y in [(layer["x"], layer["y"]), *layer.get("path", [])]:
                            self.assertTrue(0 <= x <= panel["imageW"])
                            self.assertTrue(0 <= y <= panel["imageH"])

    def test_static_boards_work_without_optional_maps(self):
        for key in ("g_magic_badges", "g_ink_on_your_cuff"):
            game = audit.read(f"module/{key}.json")
            self.assertNotIn("optionalMapVisuals", game)
            panel = game["startMap"]
            self.assertTrue((audit.ROOT / panel["image"][1:]).is_file())
            self.assertTrue((audit.ROOT / "story" / game["dpath"] / "map.webp").is_file())
            points = panel["points"]
            self.assertEqual(len(points), len(game["storyChapters"]))
            for i, p in enumerate(points):
                x, y = p["pointX"], p["pointY"]
                self.assertTrue(36 <= x <= panel["imageW"] - 36)
                self.assertTrue(36 <= y <= panel["imageH"] - 36)
                for q in points[:i]:
                    self.assertGreater((x - q["pointX"])**2 + (y - q["pointY"])**2, 72**2)

    def test_backgrounds_change_only_after_the_event(self):
        for name, expected in (
            ("dragon_in_the_margins", ["map"] * 3 + ["dry", "dry", "map"]),
            ("bed_by_window", ["map"] * 5 + ["dawn"]),
            ("bubbles_in_the_hall", ["clean"] + ["map"] * 4 + ["flood"]),
        ):
            with self.subTest(story=name):
                self.assertEqual([Path(p).stem for p in visuals(name)["images"]], expected)

    def test_painting_and_curtain_do_not_reveal_future_scenes(self):
        for done, expected in enumerate([[], ["sky"], ["sky"], ["green"],
                                         ["green"], ["green"], ["sun"]]):
            self.assertEqual([Path(p["image"]).stem for p in visible_layers("green_sun", done)],
                             expected)
        for done in range(9):
            self.assertEqual(len(visible_layers("behind_the_scenes", done)),
                             min(4, max(0, 7 - done)))

    def test_return_trip_and_last_signal(self):
        for done in range(9):
            bun, = visible_layers("rb_a1", done)
            self.assertEqual(bun["motion"], "orbit" if done == 0 else "still" if done == 8 else "travel")
        for done in range(7):
            light, = visible_layers("waiting_for_ice", done)
            self.assertEqual(light["image"].endswith("light-44ff87.webp"), done >= 5)
