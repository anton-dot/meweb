import unittest
from test_story_actions import accepted, lines
from test_story_genres import answer_key
from story_transfer import inspect


class Transfer20(unittest.TestCase):
    def test_context_of_the_reply(self):
        for folder, scene, yes, no in [
            ("s50", 4, "Tie it loosely around his wrist so he can feel a tug.", "Tie it to the door."),
            ("s51", 4, "Could we sign up under the name of our workshop?", "Can I enter alone?"),
            ("s51", 6, "The extra mark was left by the cat.", "The cat painted the bowl."),
            ("s52", 5, "Pull the yellow one that's above the door!", "Pull the yellow one below the door!"),
            ("s53", 4, "Only the bottom browned, but Grandpa loves it crispy.", "All the rice burned."),
            ("s54", 4, "No more coins, please. Could you carry the fruit over the gate to the boy?",
             "Could you carry the coins over the gate?"),
        ]:
            with self.subTest(folder=folder, scene=scene):
                task, = (r for r in lines(folder, scene) if r["dialogType"] == "Write")
                self.assertIn(answer_key(yes), accepted(task))
                self.assertNotIn(answer_key(no), accepted(task))
                self.assertEqual(len(accepted(task)), len(task["actions"]))
        self.assertTrue(all(inspect("g_lanterns_for_the_moon").values()))
