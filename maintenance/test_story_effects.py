"""Verify optional scene and card cues on the current routes, including drafts."""
import unittest

import check_story_translations as audit


class StoryEffects(unittest.TestCase):
    def test_optional_cues_can_render(self):
        for group in audit.read("module/stories.json")["cats"]:
            for card in group["activities"]:
                game = audit.read("module/" + card["rUrl"] + ".json")
                for chapter in game.get("storyChapters") or game["cats"]:
                    for activity in chapter["activities"]:
                        if activity["aType"] != "Dialog":
                            continue
                        path = f"story/{game['dpath']}/dlg/{activity['rUrl']}.json"
                        for index, row in enumerate(audit.read(path)["items"], 1):
                            if not ("optionalEffects" in row or "optionalCardEffects" in row):
                                continue
                            with self.subTest(path=path, line=index):
                                self.check_cues(row)

    def check_cues(self, row):
        if "optionalEffects" in row:
            self.assertNotIn("effects", row.get("story", {}))
        for effect in row.get("optionalEffects", []):
            if isinstance(effect, str):
                continue
            self.assertTrue(0 <= effect.get("intensity", 1) <= 1)
            self.assertTrue(1 <= effect.get("scale", 1) <= 4)
            for field in ("x", "y"):
                self.assertTrue(0 <= effect.get(field, .5) <= 1)
            if "durationMs" in effect:
                self.assertTrue(0 <= effect["durationMs"] + effect.get("delayMs", 0) <= 60000)
        for event, cue in row.get("optionalCardEffects", {}).items():
            if not isinstance(cue, dict):
                continue
            target = cue.get("target", "card")
            self.assertIn(target, ("card", "item", "illustration", "dialog"))
            if target == "item":
                self.assertTrue(row.get("image"))
                self.assertTrue((audit.ROOT / row["image"].lstrip("/")).is_file())
            if "durationMs" in cue:
                self.assertTrue(100 <= cue["durationMs"] <= 10000)
            if cue["type"] in ("flip", "fade", "slide", "dissolve", "pageTurn",
                                "iris", "curtain", "ink"):
                self.assertIn(event, ("enter", "exit"))
                self.assertFalse(cue.get("loop"))
                self.assertEqual(cue.get("repeat", 1), 1)

    def test_clock_and_star_chart_emphasize_the_readout(self):
        for path, phrase, kind in (
            ("story/h13/dlg/13-scene.json", "It's 12:14.", "glow"),
            ("story/s07/dlg/04-scene.json", "Noor overlays the charts.", "scan"),
        ):
            with self.subTest(path=path):
                row, = (r for r in audit.read(path)["items"] if phrase in r["name"])
                cue = row["optionalCardEffects"]["enter"]
                self.assertEqual((cue["target"], cue["type"]), ("dialog", kind))
                self.assertFalse(row.get("actions"))
                self.assertFalse(row.get("optionalEffects"))
