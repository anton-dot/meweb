"""Regression tests for optional maps and ordinary illustrated routes."""
import unittest
from pathlib import Path

import check_story_translations as audit


def visuals(name):
    return audit.read(f"module/g_{name}.json")["optionalMapVisuals"]


def visible_layers(name, done):
    return [layer for layer in visuals(name).get("layers", [])
            if layer.get("from", 0) <= done <= layer.get("through", done)]


def images(name, done):
    return [Path(layer["image"]).stem for layer in visible_layers(name, done)]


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

    def test_return_trip_keeps_animals_after_their_encounters(self):
        animals = ["npc_rabbit", "npc_wolf", "npc_bear", "npc_fox"]
        for done in (0, 1, 2, 3, 4, 5, 6, 7, 8, 3, 0):
            layers = visible_layers("rb_a1", done)
            bun, = [l for l in layers if l["image"].endswith("/npc_bun.png")]
            self.assertEqual(bun["motion"], "orbit" if done == 0 else "still" if done == 8 else "travel")
            self.assertCountEqual(images("rb_a1", done), ["npc_bun", *animals[:max(0, done - 2)]])
            if done == 7:
                self.assertGreater(bun["path"][-1][1], bun["y"])

    def test_ship_clearances_are_individual_and_wait_for_the_answer(self):
        for done in (0, 1, 2, 3, 4, 5, 6, 4, 0):
            names = images("waiting_for_ice", done)
            count = max(0, done - 4)
            self.assertEqual(names.count("cleared"), count)
            self.assertEqual(names.count("waiting"), 2 - count if done >= 2 else 0)
        cleared, = [l for l in visible_layers("waiting_for_ice", 5)
                    if l["image"].endswith("/cleared.webp")]
        waiting, = [l for l in visible_layers("waiting_for_ice", 5)
                    if l["image"].endswith("/waiting.webp")]
        self.assertLess(cleared["y"], waiting["y"])

    def test_collected_objects_and_epilogue(self):
        parts = ("compass drop book heart hourglass lyre key spring lantern whistle "
                 "star hammer").split()
        for done in range(15):
            names = images("time", done)
            self.assertEqual([name for name in names if name in parts], parts[:max(0, done - 1)])
            self.assertEqual("clock" in names, done == 14)
        for done in (*range(11), 8, 0):
            names = images("oz_a2", done)
            self.assertEqual("signal_box" in names, 2 <= done < 10)
            self.assertEqual("signal_box_lit" in names, done == 10)

    def test_no_early_reveals(self):
        for key, prop, first in (
            ("magpie_alibi", "ring", 5),
            ("the_final_minute", "victory", 5),
            ("one_day_in_pompeii", "storm", 5),
            ("the_pirates_contract", "paper", 4),
            ("left_shoes", "right", 5),
            ("left_shoes", "boxed", 6),
            ("cloud_on_a_string", "shower", 5),
            ("capybara_lunch", "lunch", 5),
            ("capybara_lunch", "capy", 6),
            ("pepper_haircut", "clock1", 5),
            ("frog_crown", "folded", 4),
        ):
            with self.subTest(key=key, prop=prop):
                self.assertIn(prop, images(key, first))
                for done in range(first):
                    self.assertNotIn(prop, images(key, done))
        self.assertEqual(images("capybara_lunch", 6).count("capy"), 5)
        self.assertEqual(images("frog_crown", 6).count("folded"), 2)

    def test_movement_can_stop_to_tell_the_story(self):
        for done in range(7):
            self.assertEqual(images("starship_academy", done).count("cargo"), 12 if done == 3 else 0)
            self.assertEqual(images("moon_night_off", done).count("fly"), [0, 0, 4, 4, 0, 4, 1][done])
            self.assertEqual("fold" in images("one_stop_for_a_fare", done), 3 <= done <= 5)
            self.assertEqual("stall" in images("lanterns_for_the_moon", done), 3 <= done <= 4)
            self.assertEqual("school" in images("slowest_boat", done), done == 4)
        timeout = visible_layers("the_final_minute", 3)
        self.assertIn("timeout", images("the_final_minute", 3))
        self.assertTrue(all(l["motion"] == "still" for l in timeout))
        for done in (0, 1, 2, 3, 4):
            boots = [l for l in visible_layers("left_shoes", done)
                     if l["image"].endswith("/boot.webp")]
            self.assertEqual(len(boots), 4)
            self.assertTrue(all(l["motion"] == ("still" if done == 4 else "travel")
                                for l in boots))
        self.assertIn("motor-pipe", images("keep_pedaling", 4))
        self.assertNotIn("motor-pipe", images("keep_pedaling", 3))

    def test_progress_only_maps_have_distinct_stages_and_no_animation(self):
        for key in ("time", "the_pirates_contract", "rocs_first_landing", "two_red_boxes",
                    "capybara_lunch", "pepper_haircut", "frog_crown", "magpie_alibi",
                    "tour_by_ferry", "waiting_for_ice"):
            with self.subTest(key=key):
                layers = visuals(key)["layers"]
                self.assertTrue(all(l["motion"] == "still" for l in layers))
                count = len(audit.read(f"module/g_{key}.json")["startMap"]["points"])
                states = {tuple(images(key, done)) for done in range(count + 1)}
                self.assertGreaterEqual(len(states), 3)
