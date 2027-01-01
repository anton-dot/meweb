"""Two piano heights, a hesitant hand and a choice that belongs to Nora."""
import unittest

import check_story_translations as audit
from test_story_actions import accepted, lines, script
from test_story_genres import after_reply, answer_key


class ThePianoStool(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.trial = lines("s111", 5)

    def test_vera_hands_over_the_stand_but_holds_on_to_the_stool(self):
        packing, pause, trial = lines("s111", 2), lines("s111", 3), self.trial
        self.assertIn("music stand", packing[3]["name"])
        self.assertEqual(packing[4]["name"], pause[4]["name"])
        self.assertIn("hand", pause[3]["name"])
        self.assertGreaterEqual(script(pause[3])["audio"]["pauseMs"], 1500)
        self.assertEqual(accepted(pause[4]), {answer_key("You'd rather keep it, wouldn't you?")})
        marks = lines("s111", 4)
        self.assertIn("notes on a page", marks[4]["name"])
        self.assertEqual(script(marks[4])["search"]["targets"], ["left", "right"])
        retries = set(script(marks[4])["onMiss"].values())
        self.assertEqual({script(row)["id"] for row in marks[5:8]}, retries)
        self.assertIn("one beat later", marks[8]["name"])
        for row, picture in [(packing[4], "stand"), (pause[3], "hand"), (trial[5], "offer")]:
            self.assertEqual(row["bg"], f"/story/s111/bg/{picture}.webp")
            self.assertTrue((audit.ROOT / row["bg"][1:]).is_file())
        self.assertFalse(any(r.get("bg", "").endswith("/offer.webp") for r in trial[:5]))
        self.assertEqual(after_reply(trial, trial[3]), trial[5])
        self.assertEqual(trial[5]["actor"], "Vera")
        self.assertEqual(answer_key(trial[5]["name"]), answer_key("I'd love to. Who goes first?"))

    def test_a_polite_invitation_can_be_a_question_or_an_offer(self):
        task = self.trial[3]
        self.assertEqual((task["dialogType"], task["replyActor"]), ("Write", "Nora"))
        self.assertEqual(script(task)["onMiss"], script(self.trial[4])["id"])
        self.assertFalse(script(task)["mistakes"]["penalty"])
        self.assertNotIn("words", script(task))
        forms = accepted(task)
        self.assertEqual(len(forms), len(task["actions"]))
        for phrase in ("How would you feel about trying both heights together?",
                       "Would you be open to testing both seat heights with me?",
                       "Would you mind trying both heights together?",
                       "Do you want to try both heights together?",
                       "We could try both heights if you like.",
                       "What if we tried both heights?", "Should we try both settings?",
                       "Why don't we try both heights?", "Want to try both heights together?",
                       "How about we try your height and mine?"):
            self.assertIn(answer_key(phrase), forms)
        for phrase in ("We'll try both heights.", "Can I try my height?", "Give me the stool.",
                       "Would you mind turning the seat over?", "You first, Vera."):
            self.assertNotIn(answer_key(phrase), forms)
        self.assertTrue(forms.isdisjoint(answer_key(r["name"]) for r in self.trial[:5]))
        for a in task["actions"]:
            self.assertEqual(a["name"], " ".join(a["name"].split()))
            self.assertEqual({t["lang"] for t in a["translates"]}, audit.REQUIRED)

    def test_either_sister_can_go_first_without_an_extra_point(self):
        rows = self.trial
        choice = rows[5]
        self.assertEqual(choice["replyActor"], "Nora")
        self.assertNotIn("onMiss", script(choice))
        self.assertEqual(len(choice["actions"]), 2)
        routes = {answer_key("I'll go first."): ("noraFirst", [6, 7, 8, 9, 15]),
                  answer_key("You first, Vera."): ("veraFirst", [10, 11, 12, 13, 14, 15])}
        self.assertEqual(accepted(choice), set(routes))
        labels = {script(row)["id"]: i for i, row in enumerate(rows) if "id" in script(row)}
        for a in choice["actions"]:
            self.assertTrue(a["isCorrect"])
            self.assertIs(a["countsAsAnswer"], False)
            self.assertEqual(a["score"], 0)
            label, expected = routes[answer_key(a["name"])]
            self.assertEqual(script(a)["next"], label)
            path = []
            i = labels[label]
            while i < len(rows):
                self.assertNotIn(i, path)
                path.append(i)
                self.assertFalse(rows[i]["actions"])
                target = script(rows[i]).get("next")
                i = labels[target] if target else i + 1
            self.assertEqual(path, expected)
        for i, image in [(6, "nora-keys"), (9, "keys"), (10, "keys"), (13, "nora-keys")]:
            self.assertEqual(rows[i]["bg"], f"/story/s111/bg/{image}.webp")
            self.assertTrue((audit.ROOT / rows[i]["bg"][1:]).is_file())
        for i in (6, 10):
            self.assertIn("wrists", rows[i]["name"])
            self.assertIn("level", rows[i]["name"])
        for i, direction in [(7, "rais"), (11, "lower")]:
            self.assertIn(direction, rows[i]["name"].lower())
            self.assertRegex(rows[i]["name"].lower(), r"(two|twice).*half")
        self.assertEqual((rows[8]["actor"], rows[8]["name"]), ("Vera", "Still a little low."))
        self.assertEqual(rows[12]["actor"], "Nora")
        self.assertEqual(answer_key(rows[12]["name"]), answer_key("Oh, no. I'm still too high."))
        self.assertEqual(script(rows[9])["next"], "bet")
        self.assertIn("three full turns", rows[14]["name"].lower())
        self.assertEqual(labels["bet"], 15)
        self.assertEqual((rows[15]["actor"], rows[15]["name"]), ("Nora", "You win. Keep the stool."))
        self.assertTrue(rows[15]["bg"].endswith("/05.webp"))


if __name__ == "__main__":
    unittest.main()
