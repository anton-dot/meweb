"""The Wrong Agent. Both of Vera's mistakes make sense with the clues she has."""
import json
import unittest

import check_story_translations as audit
from story_actions import sequence
from test_story_actions import accepted, lines, scene, script
from test_story_genres import after_reply


KEY = "g_the_wrong_agent"


class TheWrongAgent(unittest.TestCase):
    def test_two_people_take_turns_asking_for_clarification(self):
        audit.check_story(KEY)
        self.assertEqual(list(sequence(KEY)), "choice words elimination write".split())
        for chapter in range(1, 7):
            cast = {a["id"]: a for a in scene("s17", chapter)["actors"]}
            self.assertFalse(cast["Vera"]["isRight"])
            self.assertTrue(cast["Roy"]["isRight"])
            for actor, portrait in cast.items():
                self.assertEqual(portrait["image"], f"/story/s17/bg/{actor.lower()}.webp")
            for row in lines("s17", chapter):
                if row["actions"]:
                    self.assertEqual(row["replyActor"], "Roy" if chapter == 3 else "Vera")
                else:
                    self.assertNotIn("replyActor", row)
        cafe = lines("s17", 2)
        self.assertIn("Do you mean", cafe[3]["name"])
        joke, = (r for r in cafe if r["actions"])
        self.assertEqual(accepted(joke), {"the coffee came from the café i came by taxi"})
        reject, = (a for a in joke["actions"] if not a["isCorrect"])
        self.assertIn("boss", reject["name"])
        self.assertIn("boss", cafe[cafe.index(joke) + 1]["name"])
        self.assertIn("ticket", after_reply(cafe, joke)["name"])
        self.assertIn("blue ribbons", cafe[-1]["name"])
        self.assertIn("taking notes", cafe[-1]["name"])

    def test_the_signal_makes_sense_only_when_you_know_the_scale(self):
        station = lines("s17", 1)[0]
        self.assertIn("envelope under the clock", station["name"])
        self.assertTrue(station["image"].endswith("/station.webp"))
        platform = lines("s17", 3)
        ask, = (r for r in platform if r["actions"])
        self.assertEqual(" ".join(script(ask)["words"]), "Do you mean the man in the tan suit?")
        self.assertEqual(ask["image"], platform[platform.index(ask) + 1]["image"])
        self.assertIn("pointed at the clock", platform[-3]["name"])
        gesture = platform[-2]
        self.assertIn("inch apart", gesture["name"])
        self.assertTrue(gesture["image"].endswith("/gesture.webp"))
        photo = lines("s17", 4)
        self.assertIn("midnight train", photo[-1]["name"])
        self.assertIn("hint", photo[-1]["name"])
        balcony = lines("s17", 5)
        puzzle, = (r for r in balcony if "puzzle" in script(r))
        self.assertIn("gave him my word", balcony[1]["name"])
        self.assertIn("tunnel", after_reply(balcony, puzzle)["name"])
        self.assertEqual(balcony[-3]["image"], gesture["image"])
        model = balcony[-2]
        self.assertTrue(model["image"].endswith("/model.webp"))
        self.assertIn("midnight", model["name"])
        self.assertIn("wrong clock", balcony[-1]["name"])
        self.assertEqual(script(station)["audio"], script(model)["audio"])
        self.assertEqual(script(model)["audio"]["effect"], "tick.mp3")
        self.assertEqual(model["optionalCardEffects"]["enter"]["type"], "iris")
        self.assertNotIn(model["image"], json.dumps([scene("s17", i) for i in range(1, 5)] + balcony[:-2]))

    def test_correct_english_can_still_get_roy_wrong(self):
        end = lines("s17", 6)
        self.assertEqual(script(end[0])["audio"]["effect"], "train.mp3")
        self.assertEqual(end[0]["optionalEffects"][0]["type"], "zoom")
        ask, = (r for r in end if r["actions"])
        self.assertEqual((ask["dialogType"], ask["meta"]), ("Write", "sentenceCheck"))
        self.assertIn("good word", end[end.index(ask)-1]["name"])
        self.assertIn("complete question", ask["name"])
        self.assertNotIn("Do you mean", ask["name"])
        self.assertNotIn("words", script(ask))
        for text in [ask, *ask["translates"]]:
            self.assertIn("intelligence service", text["name"])
        forms = accepted(ask)
        self.assertEqual(len(forms), len(ask["actions"]))
        self.assertTrue({"should i call someone at the intelligence service",
                         "should i call my contact at the intelligence service",
                         "do you mean the intelligence service",
                         "you're talking about the intelligence service right",
                         "you are talking about the intelligence service right",
                         "do you want me to call the intelligence service"} <= forms)
        self.assertFalse({"intelligence service", "the intelligence service",
                          "someone from the intelligence service", "i work for the intelligence service",
                          "do you mean the judges"} & forms)
        answer = after_reply(end, ask)
        self.assertIn("judges", answer["name"])
        self.assertIn("blue ribbons", answer["name"])
        self.assertIn("I built Paris", answer["name"])
        self.assertTrue(answer["image"].endswith("/paris.webp"))
        self.assertEqual(answer["optionalCardEffects"]["enter"]["type"], "curtain")
        self.assertNotIn(answer["image"], json.dumps([scene("s17", i) for i in range(1, 6)] + end[:-1]))

    def test_all_four_retries_return_to_the_same_attempt(self):
        for chapter in (2, 3, 5, 6):
            rows = lines("s17", chapter)
            task, = (r for r in rows if "onMiss" in script(r))
            mistake = script(task)["mistakes"]
            self.assertEqual((mistake["hintAfter"], mistake["limit"], mistake["penalty"]), (2, 0, False))
            retry = rows[rows.index(task) + 1]
            self.assertEqual(script(retry), {"id": script(task)["onMiss"]})
            self.assertFalse(retry["actions"])
            self.assertIs(rows[rows.index(task) + 2], after_reply(rows, task))
