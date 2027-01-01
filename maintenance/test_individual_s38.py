"""The scope of permission survives the walk. The second tea is Sia's call."""
import json
import unittest

import check_story_translations as audit
from test_story_actions import lines, script, accepted
from test_story_genres import answer_key


class Happiness(unittest.TestCase):
    def test_consent_is_a_choice_and_both_walks_have_a_question(self):
        audit.check_story("g_the_happiness_department")
        station = lines("s38", 2)
        choice, = (r for r in station if any("set" in script(a) for a in r["actions"]))
        self.assertEqual(choice["replyActor"], "Emil")
        self.assertEqual(choice["actor"], "")
        by_id = {script(r)["id"]: r for r in station if "id" in script(r)}
        self.assertEqual({script(a)["next"] for a in choice["actions"]}, {"clock", "walk"})
        for a in choice["actions"]:
            self.assertEqual((a["score"], a["countsAsAnswer"], a["isCorrect"]), (0, False, True))
            label = script(a)["next"]
            self.assertEqual(script(a)["set"], {"s38Consent": label})
            reply = by_id[label]
            self.assertEqual(reply["actor"], "Sia")
            self.assertTrue(reply["name"].endswith("?"))
            self.assertIn("walk", reply["name"])
            self.assertEqual(script(reply)["next"], "home")
            self.assertLess(station.index(choice), station.index(reply))
            self.assertLess(station.index(reply), station.index(by_id["home"]))
        self.assertIn("Three miles", by_id["home"]["name"])

    def test_testimony_and_both_new_replies_after_restore(self):
        station = lines("s38", 2)
        saves = [json.loads(json.dumps(script(a)["set"])) for r in station
                 for a in r["actions"] if "set" in script(a)]
        for state in saves + [{}]:
            saved = state.get("s38Consent")
            rows = []
            for r in lines("s38", 6):
                condition = script(r).get("condition")
                if condition:
                    self.assertEqual((condition["variable"], condition["operator"]), ("s38Consent", "=="))
                    if saved != condition["value"]:
                        continue
                rows.append(r)
            text = " ".join(r["name"] for r in rows)
            self.assertEqual("your name and the three miles" in text, saved == "walk")
            self.assertEqual("No names. No faces." in text, saved == "clock")
            argument, voice, offer = (r for r in rows if r["actions"])
            self.assertEqual(voice["dialogType"], "Talk")
            self.assertEqual(accepted(voice), accepted(offer))
            self.assertIn(answer_key("Fewer complaints don't necessarily mean that people are any happier."),
                          accepted(argument))
            self.assertEqual(len(accepted(argument)), len(argument["actions"]))
            self.assertIn(answer_key("I'm here to listen if you want to talk."), accepted(offer))
            for task in [argument, offer]:
                self.assertEqual(task["replyActor"], "Emil")
                self.assertNotIn("words", script(task))
                self.assertEqual(script(rows[rows.index(task)+1])["id"], script(task)["onMiss"])
            self.assertTrue(rows[-1]["image"].endswith("/tea.webp"))
            self.assertEqual(rows[-1]["actor"], "Sia")
            self.assertEqual(script(rows[-1])["audio"]["effect"], "cups.mp3")

    def test_the_badge_does_not_score_a_private_smile(self):
        office = lines("s38", 3)
        self.assertTrue(office[4]["image"].endswith("/card.webp"))
        self.assertEqual(script(office[4])["audio"]["effect"], "fold.mp3")
        self.assertEqual(office[-1]["actor"], "Emil")
        private = lines("s38", 5)
        self.assertFalse(any(x["actions"] for x in private))
        self.assertEqual(private[3]["optionalCardEffects"]["enter"]["type"], "dissolve")
        self.assertIn("That one was yours", private[-1]["name"])
