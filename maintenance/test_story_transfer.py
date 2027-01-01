"""Regression tests for optional speech, short replies and alternative paths."""
import unittest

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
        for key in ("g_rb_a1", "g_turnip", "g_3pig", "g_redr", "g_sq", "g_oz_a2",
                    "g_starship_academy", "g_modal_kingdom", "g_behind_the_scenes",
                    "g_one_seat_to_earth", "g_the_final_minute", "g_seven_days_alone",
                    "g_startup_in_trouble", "g_recipe_hats", "g_magic_badges"):
            with self.subTest(story=key):
                self.assertTrue(results[key]["phrase"])


if __name__ == "__main__":
    unittest.main()
