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

    def test_illustrated_boards_have_independent_fallbacks(self):
        for key in ("g_magic_badges", "g_ink_on_your_cuff"):
            game = audit.read(f"module/{key}.json")
            if key == "g_ink_on_your_cuff":
                self.assertNotIn("optionalMapVisuals", game)
            else:
                self.assertEqual(game["optionalMapVisuals"]["images"], [game["startMap"]["image"]])
                self.assertEqual([p["cycles"] if "cycles" in p else 1
                                  for p in game["optionalMapVisuals"]["layers"]], [1, -2])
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

    def test_collection_states_survive_ambient_motion(self):
        for key in ("time", "the_pirates_contract", "rocs_first_landing", "two_red_boxes",
                    "capybara_lunch", "pepper_haircut", "frog_crown", "magpie_alibi",
                    "tour_by_ferry", "waiting_for_ice"):
            with self.subTest(key=key):
                layers = visuals(key)["layers"]
                if key == "magpie_alibi":
                    self.assertTrue(all(l["motion"] == "still" for l in layers))
                else:
                    self.assertTrue(any(l["motion"] != "still" for l in layers))
                count = len(audit.read(f"module/g_{key}.json")["startMap"]["points"])
                states = {tuple(images(key, done)) for done in range(count + 1)}
                self.assertGreaterEqual(len(states), 3)

    def test_clock_keeps_both_hands_from_first_chapter_to_last(self):
        v = visuals("time")
        self.assertEqual(v["images"][0], "/story/bt/map.webp")
        self.assertEqual(len(set(v["images"][1:])), 1)
        self.assertNotEqual(v["images"][0], v["images"][1])
        for done in (*range(15), 10, 0):
            hands = [l for l in visible_layers("time", done)
                     if l["image"].endswith("/hand.webp")]
            self.assertEqual({l["cycles"] if "cycles" in l else 1 for l in hands}, {1, 6})
            self.assertEqual(len(hands), 2)
            self.assertEqual(len({(l["x"], l["y"]) for l in hands}), 1)
            self.assertTrue(all(l["motion"] == "spin" and l.get("stopAt", 14) == 14
                                for l in hands))
            self.assertIn("escapement", images("time", done))

    def test_motion_respects_chapter_boundaries_and_replay(self):
        for key, asset, stages in (
            ("mission_mars", "thaw", {6, 7, 8}),
            ("left_shoes", "brass-10", {0, 1, 2, 3, 5}),
            ("frog_crown", "clapper", {4}),
            ("five_minute_market", "sweep", {3, 4, 5}),
            ("bubbles_in_the_hall", "air", {1, 2, 3, 4, 5, 6}),
            ("off_the_record", "meter", {1, 2, 3, 4, 5, 6}),
        ):
            with self.subTest(story=key):
                count = len(audit.read(f"module/g_{key}.json")["startMap"]["points"])
                for done in (*range(count + 1), count - 1, 0):
                    self.assertEqual(asset in images(key, done), done in stages)
        alarm = [l for l in visuals("five_minute_market")["layers"]
                 if l["image"].endswith("/sweep.webp")]
        self.assertEqual(len(alarm), 2)
        self.assertGreater(alarm[0]["y"], alarm[1]["y"])

    def test_dry_river_has_no_current(self):
        for done in (0, 1, 2, 3, 4, 5, 6, 4, 2):
            names = images("dragon_in_the_margins", done)
            self.assertEqual(sum(n.startswith("tide-") for n in names),
                             0 if done in (3, 4) else 2)
            self.assertIn("sky-fog", names)

    def test_sails_have_a_clear_plate_and_a_static_original(self):
        m = audit.read("module/g_giant_pancake.json")
        v = m["optionalMapVisuals"]
        self.assertEqual(m["startMap"]["image"], "/story/s95/map.webp")
        self.assertEqual(v["images"], ["/story/s95/map/v1/mill-tower.webp"])
        rotor, = [l for l in v["layers"] if l["motion"] == "spin"]
        self.assertEqual(Path(rotor["image"]).stem, "sails")
        self.assertEqual((rotor["x"], rotor["y"]), (558, 158))

    def test_all_optional_layer_values_fit_engine_limits(self):
        for group in audit.read("module/stories.json")["cats"]:
            for card in group["activities"]:
                key = card["rUrl"]
                m = audit.read(f"module/{key}.json")
                panel = m["startMap"]
                for layer in m.get("optionalMapVisuals", {}).get("layers", []):
                    with self.subTest(story=key, image=layer["image"]):
                        self.assertRegex(layer["image"], r"^/story/[a-zA-Z0-9_-]+/(?:[a-zA-Z0-9_-]+/)*[a-zA-Z0-9_-]+\.(?:webp|png)$")
                        for field, low, high in (("width", 1, panel["imageW"]),
                                                 ("height", 1, panel["imageH"]),
                                                 ("dx", -panel["imageW"], panel["imageW"]),
                                                 ("dy", -panel["imageH"], panel["imageH"]),
                                                 ("degrees", -360, 360), ("cycles", -24, 24)):
                            value = layer.get(field, 0)
                            self.assertIs(type(value), int)
                            self.assertTrue(low <= value <= high)
                        self.assertNotEqual(layer.get("cycles"), 0)
