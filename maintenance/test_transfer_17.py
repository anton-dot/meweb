"""Distinguish hypothesis, tact, doubt and unilateral decisions."""
import itertools
import unittest

import check_story_translations as audit
from story_transfer import inspect
from test_story_actions import accepted, lines, script
from test_story_genres import after_reply


class TransferSeventeen(unittest.TestCase):
    def test_family_hypothesis_before_confirmation(self):
        task = lines("s35", 5)[6]
        guesses = accepted(task)
        self.assertIn("if that's really my daughter the girl might be my granddaughter", guesses)
        self.assertIn("the little girl might be my granddaughter if the lead swimmer is my daughter", guesses)
        self.assertNotIn("if that's my daughter the girl is my granddaughter", guesses)
        self.assertNotIn("if that's my daughter the girl might be my sister", guesses)
        self.assertNotIn("granddaughter", " ".join(r["name"] for r in lines("s35", 5)[:6]))

    def test_museum_has_one_solution_and_no_later_exhibits(self):
        task, retry, payoff = lines("s36", 1)[-3:]
        self.assertNotIn("replyActor", task)
        self.assertFalse(task["actions"])
        board = script(task)["puzzle"]
        self.assertEqual(board["kind"], "silhouettes")
        self.assertEqual(board["shapes"], ["key", "clock", "phone"])
        table, = board["tables"]
        functions = ["Unlock doors", "Tell time", "Make calls"]
        solutions = [list(order) for order in itertools.permutations(range(3))
                     if [table["options"][i] for i in order] == functions]
        self.assertEqual(solutions, [table["answer"]])
        self.assertEqual(board["demo"], solutions[0])
        self.assertEqual(script(task)["onMiss"], script(retry)["id"])
        self.assertFalse(script(task)["mistakes"]["penalty"])
        self.assertIn("Three out of three", payoff["name"])
        labels = audit.read("module/g_the_museum_of_humans.json")["storyTranslations"]
        for lang in audit.LANGS:
            self.assertEqual(len({labels[use][lang] for use in functions}), 3)
            for label in [*board["subjects"], table["name"], board["hint"]]:
                self.assertTrue(labels[label][lang])
        guesses = accepted(lines("s36", 6)[2])
        self.assertIn("people might have held it over their heads to stay dry", guesses)
        self.assertNotIn("people used it to stay dry", guesses)

    def check_voice(self, rows, actor):
        index = next(i for i, r in enumerate(rows) if r["dialogType"] == "Talk")
        voice, retry, text, text_retry, result = rows[index:index + 5]
        self.assertEqual(text["dialogType"], "Write")
        self.assertEqual(accepted(voice), accepted(text))
        self.assertEqual(script(voice)["next"], script(text)["id"])
        self.assertEqual({script(a)["next"] for a in voice["actions"]}, {script(result)["id"]})
        self.assertIs(after_reply(rows, text), result)
        for task, hint in [(voice, retry), (text, text_retry)]:
            self.assertEqual(task["replyActor"], actor)
            self.assertEqual(script(task)["onMiss"], script(hint)["id"])
            self.assertFalse(script(task)["mistakes"]["penalty"])
            self.assertEqual(script(task)["mistakes"]["hintAfter"], 2)
        return accepted(voice), result

    def test_basil_warns_ren_only_once(self):
        warnings, result = self.check_voice(lines("s37", 5), "Basil")
        self.assertIn("landing here might be a little hazardous", warnings)
        self.assertNotIn("landing here might be a little safer", warnings)
        self.assertIn("hundreds of eggs", result["name"])

    def test_distinct_tasks_for_the_board_and_sia(self):
        rows = lines("s38", 6)
        arguments = accepted(rows[4])
        self.assertIn("fewer complaints don't necessarily mean passengers are happier", arguments)
        self.assertNotIn("fewer complaints necessarily mean passengers are happier", arguments)
        offers, result = self.check_voice(rows, "Emil")
        self.assertIn("if you feel like talking i'm here to listen", offers)
        self.assertNotIn("you have to listen if i want to talk", offers)
        self.assertEqual(script(result)["audio"]["effect"], "cups.mp3")
        self.assertEqual(sum(script(r).get("audio", {}).get("effect") == "cups.mp3" for r in rows), 1)

    def test_the_towns_have_a_choice(self):
        answers = accepted(lines("s39", 5)[3])
        self.assertIn("if we stay out of it the towns might share the boat", answers)
        self.assertIn("they might share it if the towns talk to each other", answers)
        self.assertNotIn("if we force them they might share the boat", answers)
        self.assertNotIn("if we stay out of it the towns will share the boat", answers)

    def test_short_routes_keep_independent_replies(self):
        for key in ("g_the_last_human", "g_the_museum_of_humans", "g_the_man_who_never_lied",
                    "g_the_happiness_department", "g_the_universe_is_hiring"):
            with self.subTest(story=key):
                self.assertEqual(inspect(key), dict(reply=True, phrase=True, ordered=True))
