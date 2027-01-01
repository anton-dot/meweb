"""Check the shipped assets for the first set of optional location maps."""
import unittest

import check_story_translations as audit


STORIES = (
    "g_capybara_lunch", "g_magpie_alibi", "g_the_pirates_contract",
    "g_two_red_boxes", "g_moon_night_off", "g_keep_pedaling",
    "g_frog_crown", "g_one_stop_for_a_fare", "g_pepper_haircut",
    "g_rocs_first_landing", "g_tour_by_ferry", "g_the_universe_is_hiring",
    "g_five_minute_market",
)


def visuals(key):
    return audit.read(f"module/{key}.json")["optionalMapVisuals"]


class StoryMapVisuals(unittest.TestCase):
    def test_standalone_maps_and_local_resources(self):
        for key in STORIES:
            with self.subTest(key=key):
                m = audit.read(f"module/{key}.json")
                folder = f"story/{m['dpath']}/"
                self.assertTrue((audit.ROOT / folder / "map.webp").is_file())
                self.assertEqual(m["minStoryEngine"], 5)
                self.assertNotIn("optionalMapVisuals", m["requiredStoryFeatures"])
                self.assertEqual(len(m["cats"]), 1)
                panel = m["startMap"]
                chapters = len(m["storyChapters"])
                self.assertEqual(len(panel["points"]), chapters)
                v = m["optionalMapVisuals"]
                self.assertEqual(v["version"], 1)
                self.assertIn(len(v["images"]), (1, chapters))
                layers = v.get("layers", [])
                paths = {panel["image"], *v["images"], *(p["image"] for p in layers)}
                for path in paths:
                    self.assertRegex(path, rf"^/{folder}map/v1/[a-z0-9_-]+\.webp$")
                    with (audit.ROOT / path[1:]).open("rb") as f:
                        self.assertEqual(f.read(12)[8:], b"WEBP", path)
                for point in panel["points"]:
                    self.assertTrue(0 < point["pointX"] < panel["imageW"])
                    self.assertTrue(0 < point["pointY"] < panel["imageH"])

    def test_live_market_and_machine(self):
        market = visuals("g_five_minute_market")
        self.assertEqual(len(set(market["images"])), 6)
        machine = visuals("g_keep_pedaling")["layers"]
        pedals = [p for p in machine if p["image"].endswith("/pedal.webp")]
        self.assertEqual(len(pedals), 2)
        self.assertTrue(all(p["motion"] == "orbit" for p in pedals))
        self.assertEqual(abs(pedals[0]["degrees"] - pedals[1]["degrees"]), 180)
        gear, = [p for p in machine if p["image"].endswith("/drive.webp")]
        for p in pedals:
            for field in ("x", "y", "stopAt", "cycles"):
                self.assertEqual(p[field], gear[field])
        self.assertEqual(gear["stopAt"], 4)

    def test_unlocks_progress_and_last_stamp(self):
        covers = visuals("g_magpie_alibi")["layers"]
        self.assertEqual([p["through"] for p in covers if p["image"].endswith("/cover.webp")],
                         list(range(5)))
        route = visuals("g_one_stop_for_a_fare")["layers"]
        self.assertEqual([p["from"] for p in route
                          if "/line" in p["image"] and p["motion"] == "still"], list(range(1, 6)))
        envelope, = [p for p in route if p["image"].endswith("/fold.webp")]
        self.assertEqual((envelope["from"], envelope["through"]), (3, 5))
        diary = visuals("g_tour_by_ferry")["layers"]
        self.assertEqual([p["from"] for p in diary if p["image"].endswith("/stamp.webp")],
                         list(range(1, 7)))
