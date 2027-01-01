"""Checks for the fifth group of transfer tasks."""
import unittest

from story_transfer import inspect
from test_story_genres import WAITER, WITNESS, SHIFT, ISLAND, after_reply, scenes
from test_story_actions import accepted, script


class FifthGroup(unittest.TestCase):
    def test_rosa_is_the_only_guest_before_the_change_of_roles(self):
        self.assertTrue(all(inspect(WAITER).values()))
        first = next(scenes(WAITER))[1]["items"]
        listen, build = [row for row in first if row["actions"]]
        self.assertIn("a menu", listen["name"])
        self.assertEqual(accepted(listen), {"one menu here you go"})
        self.assertIs(after_reply(first, listen), build)
        self.assertIn("three", script(build)["words"])

    def test_approval_is_a_question_not_an_accusation(self):
        rows = list(scenes(WITNESS))[8][1]["items"]
        task, = [r for r in rows if r["actions"]]
        self.assertEqual((task["dialogType"], task["replyActor"]), ("Talk", "Grace"))
        self.assertNotIn("Hale", task["name"])
        forms = accepted(task)
        self.assertEqual(len(forms), len(task["actions"]))
        self.assertTrue({"who approved it", "who signed off on the work"} <= forms)
        self.assertFalse({"was it hale", "who did the work", "frank"} & forms)
        self.assertEqual(script(task)["onMiss"], script(rows[rows.index(task) + 1])["id"])
        self.assertEqual(script(task)["mistakes"]["hintAfter"], 2)
        model = after_reply(rows, task)
        self.assertEqual(model["actor"], "Grace")
        self.assertEqual(model["name"], script(task)["results"]["words"][0]["name"])
        response = rows[rows.index(model) + 1]
        self.assertIn("Victor Hale", response["name"])
        self.assertEqual({script(a)["next"] for a in task["actions"]}, {script(response)["id"]})

    def test_request_and_consequence_variants(self):
        for key, index, accept, reject in [
            (SHIFT, 5, "could you back up slowly", "could you back up"),
            (ISLAND, 13, "if we stay we'll never see maya again", "we'll never see maya again"),
        ]:
            rows = list(scenes(key))[index][1]["items"]
            task, = [r for r in rows if r["dialogType"] == "Talk"]
            self.assertIn(accept, accepted(task))
            self.assertNotIn(reject, accepted(task))
            self.assertEqual(len(accepted(task)), len(task["actions"]))
