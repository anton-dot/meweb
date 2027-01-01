"""Context-sensitive answers, optional role reversal and Omar's field notes."""
import unittest

import check_story_translations as audit
from story_transfer import inspect
from test_story_actions import accepted, lines, scene, script
from test_story_genres import after_reply


class Transfer08(unittest.TestCase):
    def test_shortest_paths_retain_the_independent_reply(self):
        for key in ("g_last_juror", "g_city_of_lies", "g_interview",
                    "g_parallel_worlds", "g_silent_planet"):
            with self.subTest(story=key):
                self.assertTrue(all(inspect(key).values()))

    def test_time_of_the_event_and_a_personal_commitment(self):
        task = lines("lj", 6)[5]
        self.assertIn("TV viewers", task["name"])
        self.assertTrue({"was he actually playing at 2:10", "can we be sure it was live",
                         "was he on stage at two ten"} <= accepted(task))
        self.assertFalse({"when did it air", "what time is it", "was he on tv"} & accepted(task))
        promise = lines("cl", 7)[4]
        self.assertNotIn("repair", promise["name"].lower())
        self.assertTrue({"i'll pay for the repairs", "i will cover the repair costs myself",
                         "i promise to pay for the repairs myself",
                         "i'll pay to rebuild the bridge"} <= accepted(promise))
        self.assertFalse({"i promise", "i'll pay", "you'll pay for the repairs",
                          "i might pay for the repairs"} & accepted(promise))

    def test_blair_can_start_the_interview_or_hear_the_model(self):
        room = scene("iv", 3)
        self.assertTrue({"talk", "branch", "stage"} <= set(room["requiredStoryFeatures"]))
        rows = room["items"]
        prompt, retry, model, answer = rows[-4:]
        self.assertEqual((prompt["replyActor"], prompt["dialogType"]), ("Blair", "Talk"))
        self.assertIn("boss's chair", prompt["name"])
        self.assertEqual(script(prompt)["onMiss"], script(retry)["id"])
        self.assertNotIn("next", script(prompt))
        self.assertIs(after_reply(rows, prompt), model)
        self.assertEqual(model["actor"], "Blair")
        self.assertEqual(script(prompt)["results"]["words"][0]["name"], model["name"])
        self.assertEqual({script(a)["next"] for a in prompt["actions"]}, {script(answer)["id"]})
        self.assertEqual((answer["actor"], answer["name"]), ("Eli", "I wish I'd brought my résumé."))
        self.assertTrue({"please introduce yourself", "could you tell me about yourself"} <= accepted(prompt))
        self.assertNotIn("i'd like to interview my next boss", accepted(prompt))
        conclusion = accepted(lines("iv", 7)[3])
        self.assertIn("i'm in if your team reviews you", conclusion)
        self.assertNotIn("i'm in if you review your team", conclusion)

    def test_the_sisters_tree_is_the_same_tree_in_both_branches(self):
        task = lines("pw", 7)[3]
        self.assertTrue({"i'll give up my roses if you save our tree",
                         "if our tree stays you can have my roses"} <= accepted(task))
        self.assertFalse({"our tree stays", "we'll lose our tree",
                          "i'll give up our tree if you save my roses"} & accepted(task))

    def test_the_video_shows_light_but_cannot_prove_intent(self):
        room = scene("sp", 4)
        rows = room["items"]
        self.assertTrue({"odd", "hints"} <= set(room["requiredStoryFeatures"]))
        task, retry, payoff = rows[-3:]
        self.assertNotIn("replyActor", task)
        self.assertFalse(task["actions"])
        self.assertIn("coming back", rows[-4]["name"])
        board = script(task)["puzzle"]
        self.assertEqual(board["kind"], "odd")
        self.assertEqual(board["demo"], [board["answer"]])
        self.assertEqual(board["options"][board["answer"]], "The trees want us to stay.")
        self.assertEqual(set(board["options"]) - {"The trees want us to stay."},
                         {"The trees lit up one by one.", "The signal came back toward us."})
        self.assertEqual(script(task)["onMiss"], script(retry)["id"])
        self.assertIn("camera", retry["name"])
        self.assertEqual(script(task)["mistakes"]["hint"], board["hint"])
        self.assertFalse(script(task)["mistakes"]["penalty"])
        self.assertIs(after_reply(rows, task), payoff)
        self.assertIn("question mark", payoff["name"])
        labels = audit.read("module/g_silent_planet.json")["storyTranslations"]
        for key in [*board["clues"], *board["options"], board["hint"]]:
            self.assertEqual(set(labels[key]), audit.LANGS)
