"""Counts must be per story, and old or hidden chapter lists cannot inflate them."""
import unittest

from story_coverage import coverage


class Coverage(unittest.TestCase):
    def test_one_count_per_story_but_steps_keep_their_order(self):
        activity = {"aType": "Dialog", "rUrl": "start"}
        hidden = [{"activities": [{"aType": "Dialog", "rUrl": "superseded"}]}]
        chapter = [{"activities": [activity]}]
        first = {"dpath": "a", "storyChapters": chapter, "cats": hidden,
                 "optionalCardEffects": {"journal": "newNote"}}
        second = {"dpath": "b", "cats": chapter, "apath": "/story/b/mus/b.mp3"}
        ordinary = {"actions": [{"isCorrect": True, "story": {"audio": {"effect": "bell.mp3"}}}],
                    "optionalEffects": ["flash"], "optionalCardEffects": {"enter": {"type": "slide"}}}
        files = {
            "module/one.json": first, "module/two.json": second,
            "story/a/dlg/start.json": {"items": [ordinary, ordinary,
                {"story": {"puzzle": {"kind": "slide"}, "audio": {"music": "off"}}}]},
            "story/b/dlg/start.json": {"items": [
                {"dialogType": "Talk", "story": {"effects": [{"type": "flash"}]}}]},
        }
        groups = coverage([{"rUrl": "one"}, {"rUrl": "two"}], files.__getitem__)
        self.assertEqual(groups["scene"]["flash"], [1, 2])
        self.assertEqual(groups["card"]["slide"], [1])
        self.assertEqual(groups["card"]["newNote"], [1])
        self.assertEqual(groups["puzzle"]["slide"], [1])
        self.assertEqual(groups["puzzle"]["circuit"], [])
        self.assertEqual(groups["other"]["answer.effect"], [1])
        self.assertEqual(groups["other"]["line.music"], [1])
        self.assertEqual(groups["other"]["soundtrack"], [2])
        self.assertEqual(groups["patterns"], {"choice choice slide": [1], "talk": [2]})
