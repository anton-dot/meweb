"""Regression tests for optional speech, short replies and alternative paths."""
import re
import unittest

from check_story_translations import ROOT
from story_transfer import State, catalog, scene


def prompt(mode="Write", variants=("Let us in!",), **story):
    return {"dialogType": mode, "replyActor": "Pip", "story": story,
            "meta": "sentenceCheck" if mode == "Write" else None,
            "actions": [{"name": name, "isCorrect": True} for name in variants]}


class Transfer(unittest.TestCase):
    def test_talk_can_be_skipped_and_a_model_is_not_a_response(self):
        exits = scene([prompt("Talk"), {"name": "Let us in!"}], {State()})
        self.assertEqual({s.reply for s in exits}, {False, True})

    def test_talk_and_typing_fork(self):
        talk = prompt("Talk", next="type")
        talk["actions"][0]["story"] = {"next": "@end"}
        exits = scene([talk, prompt(id="type")], {State()})
        self.assertEqual(exits, {State(reply=True, phrase=True)})
        talk["story"]["next"] = "@end"
        self.assertIn(State(), scene([talk, prompt(id="type")], {State()}))

    def test_choice_and_build_then_short_or_long_reply(self):
        which = prompt("Normal")
        which["actions"].append({"name": "Leave!", "isCorrect": False})
        tiles = prompt("Normal", words=["Let", "us", "in!"])
        ask = prompt(variants=("Please!", "Let us in!"))
        states = scene([which, tiles], {State()})
        self.assertEqual(states, {State(choice=True, build=True)})
        self.assertEqual({(s.reply, s.phrase, s.ordered) for s in scene([ask], states)},
                         {(True, False, False), (True, True, True)})

    def test_optional_menu_and_miss_reaction_cannot_mask_a_gap(self):
        menu = {"meta": "practiceMenu", "actions": [
            {"isCorrect": True, "story": {"next": "@end"}}, {"isCorrect": True}]}
        self.assertIn(State(), scene([menu, prompt()], {State()}))
        self.assertEqual(scene([{"story": {"onMiss": {"*": "retry"}}}, prompt(id="retry")],
                               {State()}), {State()})

    def test_conditions_across_scenes(self):
        door = {"actions": [{"isCorrect": True, "story": {"set": {"open": value}}}
                            for value in (False, True)]}
        start = scene([door], {State()})
        ask = prompt(condition={"variable": "open", "operator": "==", "value": False})
        self.assertEqual({s.reply for s in scene([ask], start)}, {True, False})

    def test_all_stories_require_input_on_the_short_path(self):
        results = catalog()
        self.assertTrue(results)
        self.assertEqual([key for key, flags in results.items() if not flags["reply"]], [])
        for key in ("g_chalk_lines", "g_tent_for_two", "g_two_red_boxes", "g_moon_night_off",
                    "g_the_great_british_mix_up"):
            with self.subTest(story=key):
                self.assertTrue(all(results[key].values()))
        # Counting, pointing, naming the owner and shouting a direction
        # can each be complete with just one word. Do not pad those answers.
        short = {"g_ten_boots", "g_two_noses", "g_pocket_hello", "g_stove_on_skates"}
        registry = (ROOT / "docs/story-registry.md").read_text(encoding="utf-8")
        reviewed = re.findall(r"\(story-reviews/transfer-\d+\.md#(g_\w+)\)", registry)
        self.assertGreaterEqual(len(reviewed), 153)
        self.assertEqual(len(reviewed), len(set(reviewed)))
        self.assertTrue(short.issubset(reviewed))
        for key in reviewed:
            flags = results[key]
            if key in short:
                continue
            with self.subTest(story=key):
                self.assertTrue(flags["phrase"])
                # Jo acknowledges the command before choosing a correction.
                if key != "g_starship_academy":
                    self.assertTrue(flags["ordered"])


if __name__ == "__main__":
    unittest.main()
