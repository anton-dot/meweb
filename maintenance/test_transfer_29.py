"""A first-person explanation, an experiment and two gentle requests."""
import unittest

import check_story_translations as audit
from story_transfer import inspect
from test_story_actions import accepted, lines, script
from test_story_genres import after_reply


class TransferTwentyNine(unittest.TestCase):
    def test_nina_can_talk_about_her_own_bakery(self):
        rows = lines("s101", 5)
        forms = accepted(rows[4])
        self.assertIn("they walk through my bakery because the fence blocks their old path", forms)
        self.assertIn("because the new fence blocks their path the elephants go through my bakery", forms)
        self.assertNotIn("they walk past my bakery because the fence blocks their old path", forms)
        self.assertIn("search", script(after_reply(rows, rows[4])))

    def check_optional_line(self, rows, index, actor, model):
        task, retry, sample, result = rows[index:index + 4]
        self.assertEqual((task["dialogType"], task["replyActor"]), ("Talk", actor))
        self.assertEqual(script(task)["onMiss"], script(retry)["id"])
        self.assertEqual(script(task)["mistakes"]["hintAfter"], 2)
        self.assertFalse(script(task)["mistakes"]["penalty"])
        self.assertNotIn("next", script(task))
        self.assertIs(after_reply(rows, task), sample)
        self.assertEqual((sample["actor"], sample["name"]), (actor, model))
        self.assertNotIn("next", script(sample))
        self.assertEqual({script(a)["next"] for a in task["actions"]}, {script(result)["id"]})
        self.assertFalse(any(model == r["name"] for r in rows[:index]))
        self.assertEqual(sum(r["name"] == model for r in rows), 1)
        return result

    def test_prediction_and_optional_experiment_are_different(self):
        forms = accepted(lines("s102", 5)[2])
        self.assertIn("this time i think it'll land on the table", forms)
        self.assertNotIn("it landed on the table this time", forms)
        rows = lines("s102", 6)
        result = self.check_optional_line(rows, 3, "Pietro", "What if we open the window again?")
        self.assertEqual(rows[5]["translates"], rows[3]["actions"][0]["translates"])
        self.assertEqual(script(result)["audio"]["effect"], "click.mp3")
        self.assertTrue(result["bg"].endswith("/06.webp"))

    def test_request_names_the_screen_and_the_deadline(self):
        forms = accepted(lines("s103", 5)[4])
        self.assertIn("would it be possible to move the screen by six", forms)
        self.assertIn("could we roll the screen aside before 6:00", forms)
        self.assertNotIn("would it be possible to move the screen until six", forms)
        self.assertNotIn("would it be possible to move the bed by six", forms)

    def test_ask_about_the_snail_then_propose_the_same_spot(self):
        forms = accepted(lines("s104", 5)[1])
        self.assertIn("i was wondering why you chose a snail", forms)
        self.assertNotIn("i was wondering why did you choose a snail", forms)
        rows = lines("s104", 6)
        result = self.check_optional_line(rows, 8, "Lea", "Same table tomorrow?")
        self.assertEqual(result["actor"], "Theo")
        self.assertIn("want to meet at the same spot tomorrow", accepted(rows[8]))
        self.assertNotIn("want to meet at the same spot next week", accepted(rows[8]))

    def test_vera_recognizes_the_thermos_without_identifying_the_carrier(self):
        forms = accepted(lines("s105", 5)[3])
        self.assertIn("vera saw someone walking toward north station with a red thermos under one arm", forms)
        self.assertNotIn("vera saw ruth walking toward north station with a red thermos under one arm", forms)
        self.assertNotIn("vera saw someone walking away from north station with a red thermos under one arm", forms)

    def test_short_paths_require_an_independent_sentence(self):
        for key in ("g_elephant_path", "g_leonardos_apprentice", "g_bed_by_window",
                    "g_ink_on_your_cuff", "g_postman_at_war"):
            with self.subTest(story=key):
                audit.check_story(key)
                self.assertEqual(inspect(key), dict(reply=True, phrase=True, ordered=True))
