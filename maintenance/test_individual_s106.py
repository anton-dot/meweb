"""Ada can remember a closed door or three empty places at dinner."""
import json
import unittest

import check_story_translations as audit
from story_actions import sequence
from test_story_actions import accepted, lines, scene, script
from test_story_genres import after_reply, answer_key


def visible(rows, state):
    shown = []
    for row in rows:
        gate = script(row).get("condition")
        if gate and state.get(gate["variable"]) != gate["value"]:
            continue
        shown.append(row)
    return shown


class LettersFromNextSunday(unittest.TestCase):
    def test_the_advice_does_not_give_away_what_ada_did(self):
        audit.check_story("g_letters_from_sunday")
        self.assertEqual(list(sequence("g_letters_from_sunday")), ["choice", "decision", "words", "write"])
        rows = lines("s106", 2)
        self.assertIn("don't fight", rows[4]["name"])
        self.assertNotIn("answer", rows[4]["name"])
        self.assertNotIn("picked up", rows[4]["name"])
        self.assertIn("I wish I'd picked up", rows[5]["name"])
        self.assertEqual(accepted(rows[6]), {"i let it ring and regretted it"})
        self.assertEqual(script(rows[6])["onMiss"], script(rows[7])["id"])
        self.assertIn("new envelope", after_reply(rows, rows[6])["name"])

    def test_two_routes_one_photo_two_different_sunday_nights(self):
        mail = lines("s106", 3)
        phone = lines("s106", 4)
        dinner = scene("s106", 5)
        self.assertIn("memory", dinner["requiredStoryFeatures"])
        labels = {script(row)["id"]: n for n, row in enumerate(mail) if "id" in script(row)}
        self.assertEqual({script(a)["next"] for a in mail[0]["actions"]}, {"photos", "letter"})
        for choice in mail[0]["actions"]:
            first = script(choice)["next"]
            with self.subTest(first=first):
                state = json.loads(json.dumps(script(choice)["set"]))
                self.assertEqual(state, {"s106First": first})
                self.assertEqual((choice["score"], choice["countsAsAnswer"]), (0, False))
                clues = visible(mail[labels[first]:], state)
                note, = [r for r in clues if "ten minutes" in r["name"]]
                plate, = [r for r in clues if "One plate" in r["name"]]
                self.assertIn("back of the new letter", note["name"])
                self.assertEqual(clues.index(note) < clues.index(plate), first == "letter")
                words, = [r for r in clues if "words" in script(r)]
                self.assertEqual(" ".join(script(words)["words"]), "If only I hadn't canceled lunch.")
                front = after_reply(clues, words)
                self.assertIn("door is closed", front["name"])
                self.assertTrue(front["image"].endswith("/photo.webp"))
                self.assertNotIn(front["image"], json.dumps(clues[:clues.index(front)]))
                self.assertEqual(front["optionalCardEffects"]["enter"]["target"], "item")
                call = visible(phone, state)
                evening = visible(dinner["items"], state)
                self.assertEqual(len(call), 7)
                self.assertEqual(len(evening), 11)
                task, = [r for r in evening if r["dialogType"] == "Write"]
                self.assertEqual(task["replyActor"], "Ada")
                self.assertIn("scared, too", after_reply(evening, task)["name"])
                self.assertIn("take that job", evening[7]["name"])
                self.assertEqual([r["actor"] for r in evening[8:10]], ["Ada", "Nora"])
                self.assertIn("last bus", evening[-1]["name"])
                self.assertFalse(any(r["actions"] for r in evening[5:]))
                if first == "letter":
                    self.assertIn("open the door", call[-1]["name"])
                    self.assertIn("hadn't even knocked", evening[8]["name"])
                    self.assertIn("Every two minutes", evening[9]["name"])
                    self.assertTrue(evening[8]["image"].endswith("/door.webp"))
                    self.assertEqual(evening[9]["image"], evening[8]["image"])
                    self.assertNotIn("dishes.webp", json.dumps(evening))
                else:
                    self.assertIn("I'll do the dishes", call[-1]["name"])
                    self.assertIn("towel", evening[8]["name"])
                    self.assertIn("I'll dry", evening[9]["name"])
                    self.assertTrue(evening[9]["bg"].endswith("/dishes.webp"))
                    self.assertNotIn("door.webp", json.dumps(evening))

    def test_no_chosen_clue_in_an_old_save(self):
        phone = visible(lines("s106", 4), {})
        dinner = visible(lines("s106", 5), {})
        self.assertEqual(phone[-1]["name"], "I set two places. Just in case.")
        self.assertIn("take that job", dinner[-2]["name"])
        self.assertIn("last bus", dinner[-1]["name"])
        self.assertNotIn("door.webp", json.dumps(dinner))
        self.assertNotIn("dishes.webp", json.dumps(dinner))
        self.assertEqual(dinner[4]["dialogType"], "Write")
        monday = scene("s106", 6)
        self.assertTrue(monday["bg"].endswith("/empty.webp"))
        self.assertTrue(monday["items"][1]["bg"].endswith("/gloves.webp"))
        self.assertIn("See you tonight", monday["items"][-1]["name"])

    def test_regret_not_speaking_and_name_the_fear_if_you_want_to(self):
        evening = lines("s106", 5)
        request = evening[4]
        self.assertNotIn("words", script(request))
        self.assertEqual(script(request)["onMiss"], script(evening[5])["id"])
        self.assertEqual(script(request)["mistakes"]["hintAfter"], 2)
        answers = accepted(request)
        self.assertEqual(len(answers), len(request["actions"]))
        for answer in ["I wish I'd told you I was afraid you'd stay if I asked.",
                       "If only I had told you sooner that I was scared you would stay if I asked you to.",
                       "I wish I'd admitted how afraid I was.", "If only I'd admitted I was scared.",
                       "I wish I had told you how afraid I was before."]:
            self.assertIn(answer_key(answer), answers)
        for wrong in ["I wish I'd asked you to stay.", "I wish you had stayed.", "I was afraid.",
                      "I wish you were afraid.", "I wish I'd canceled dinner."]:
            self.assertNotIn(answer_key(wrong), answers)
        self.assertTrue(answers.isdisjoint(answer_key(row["name"]) for n in range(1, 6)
                                         for row in (lines("s106", n) if n < 5 else evening[:5])))
        for row in evening[8:12]:
            self.assertEqual(script(row)["condition"]["operator"], "==")
            self.assertEqual(script(row)["condition"]["variable"], "s106First")


if __name__ == "__main__":
    unittest.main()
