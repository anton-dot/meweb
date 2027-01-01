"""Story sounds must preserve the plain route and the order of clues."""
import unittest

import check_story_translations as audit


def routes():
    for group in audit.read("module/stories.json")["cats"]:
        for card in group["activities"]:
            story = audit.read(f"module/{card['rUrl']}.json")
            folder = story["dpath"]
            yield folder, [
                f"story/{folder}/dlg/{activity['rUrl']}.json"
                for chapter in story.get("storyChapters") or story["cats"]
                for activity in chapter["activities"] if activity["aType"] == "Dialog"
            ]


class StorySounds(unittest.TestCase):
    def test_optional_sounds_on_plain_routes(self):
        expected = {
            "rb": {(2, 16): "songbird", (7, 8): "bush"},
            "gt": {(3, 17): "bark", (4, 19): "squeak", (6, 12): "pop"},
            "p3": {(2, 8): "knock", (2, 18): "wolf", (2, 21): "straw",
                   (3, 13): "knock", (3, 16): "wood", (4, 11): "wolf",
                   (4, 16): "bolt", (4, 18): "huff", (5, 11): "huff"},
            "rr": {(3, 8): "snap", (3, 14): "bridge", (5, 4): "door",
                   (5, 11): "steps", (7, 9): "cupboard"},
        }
        paths = dict(routes())
        for folder, cues in expected.items():
            seen = {}
            for chapter, path in enumerate(paths[folder], 1):
                for index, row in enumerate(audit.read(path)["items"], 1):
                    step = row.get("story", {})
                    if "audio" not in step:
                        continue
                    with self.subTest(path=path, line=index):
                        self.assertEqual(set(step), {"audio"})
                        self.assertEqual(set(step["audio"]), {"effect", "pauseMs"})
                        self.assertFalse(row["actions"])
                        self.assertEqual(row["dialogType"], "Normal")
                        plain = {k: v for k, v in row.items() if k not in {"story", "fallback"}}
                        self.assertEqual(row["fallback"], plain)
                        seen[chapter, index] = step["audio"]["effect"]
            self.assertEqual(seen, {pos: name + ".mp3" for pos, name in cues.items()})
