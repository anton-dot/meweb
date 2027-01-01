"""Moving Day Already? The paper truck waits for the whole date."""
import json
import unittest

import check_story_translations as audit
from story_actions import sequence
from test_story_actions import accepted, scene, script
from test_story_genres import after_reply, answer_key


class MovingDay(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.game = audit.read("module/g_moving_day.json")
        cls.scenes = [scene("s86", n) for n in range(1, 7)]
        cls.rows = [d["items"] for d in cls.scenes]

    def test_listen_before_turning_over_the_note(self):
        breakfast, door, call, _, _, _ = self.rows
        self.assertTrue(breakfast[3]["bg"].endswith("/02.webp"))
        self.assertEqual(breakfast[4]["actor"], "MaxToast")
        self.assertIn("using the kitchen", door[1]["name"])
        self.assertIn("dining room", call[0]["name"])
        self.assertIn("speaker", call[0]["name"])
        self.assertEqual((script(call[3])["listen"], call[3]["name"]), ("call", "May sixth."))
        self.assertEqual({a["name"]: a["isCorrect"] for a in call[3]["actions"]},
                         {"Did you say May fifth?": False, "Did you say May sixth?": True})
        self.assertIn("day after that", call[4]["name"])
        self.assertEqual(after_reply(call, call[3]), call[5])
        for clue in ("5/6", "order.webp"):
            self.assertNotIn(clue, json.dumps([breakfast, door, call[:6]]))
        self.assertIn("5/6", call[6]["name"])
        self.assertIn("yellow note", call[6]["name"])
        self.assertEqual({r["image"] for r in call[6:9]}, {"/story/s86/img/order.webp"})
        flip = call[6]["optionalCardEffects"]["enter"]
        self.assertEqual((flip["type"], flip["target"]), ("flip", "item"))
        self.assertIn("month first", call[7]["name"])
        self.assertIn("day first", call[8]["name"])
        self.assertEqual(call[8]["actor"], "MaxCheck")

    def test_truck_stays_in_may_until_the_month_is_confirmed(self):
        _, _, _, pages, phone, finale = self.rows
        self.assertIn("folds the yellow note", pages[2]["name"])
        self.assertIn("May page", pages[2]["name"])
        self.assertEqual(pages[2]["optionalCardEffects"]["enter"]["type"], "pageTurn")
        self.assertIn("June 5", pages[3]["name"])
        self.assertEqual(" ".join(script(pages[5])["words"]), "I need the truck on June fifth.")
        self.assertIn("the fifth", phone[0]["name"])
        self.assertNotIn("June", phone[0]["name"])
        self.assertIn("until I hear a month", phone[1]["name"])
        self.assertEqual(phone[1]["actor"], "MoverSerious")
        self.assertEqual(phone[3]["actor"], phone[1]["actor"])
        self.assertIn("read them back", phone[3]["name"])
        self.assertIn("June fifth.", after_reply(phone, phone[4])["name"])
        puzzle = script(phone[7])
        self.assertEqual(puzzle["puzzle"]["answer"], "June 5")
        self.assertEqual(puzzle["onMiss"], {"May 6": script(phone[8])["id"], "June 6": script(phone[9])["id"]})
        self.assertEqual({r["actor"] for r in phone[8:10]}, {"MaxCheck"})
        self.assertNotIn("table.webp", json.dumps(self.rows[:5]))
        self.assertIn("from May to June", finale[0]["name"])
        self.assertTrue(finale[0]["bg"].endswith("/table.webp"))
        self.assertEqual(script(finale[0])["audio"]["effect"], "papertruck.mp3")
        self.assertIn("empty cup", finale[2]["name"])
        self.assertEqual(script(finale[2])["audio"]["effect"], "cart.mp3")
        self.assertEqual([r["actor"] for r in finale[3:]], ["MaxLaugh", "MoverSerious"])
        self.assertIn("kitchen", finale[4]["name"])

    def test_the_request_must_identify_both_parts_before_a_hint(self):
        ask = self.rows[4][4]
        self.assertEqual((ask["dialogType"], ask["meta"], ask["replyActor"]), ("Write", "sentenceCheck", "Max"))
        self.assertNotIn("words", script(ask))
        self.assertIn("both parts", ask["name"])
        self.assertNotIn("day and", ask["name"])
        answers = accepted(ask)
        self.assertEqual(len(answers), len(ask["actions"]))
        for text in ("Could you tell me the full date?", "Could you read the full date back to me?",
                     "Can you read the month and day?", "Please read back the day and month.",
                     "Full date, please.", "Could you please read back the full date?", "Month and day, please."):
            self.assertIn(answer_key(text), answers)
        for text in ("What month?", "The fifth?", "Read that again.", "Is that June fifth?", "June fifth."):
            self.assertNotIn(answer_key(text), answers)
        self.assertTrue(answers.isdisjoint(answer_key(r["name"]) for rows in self.rows[:4] + [self.rows[4][:3]]
                                          for r in rows))
        self.assertTrue(all(("date" in a and any(part in a for part in ("full", "whole", "month")))
                            or ("day" in a and "month" in a) for a in answers))

    def test_translated_replies_and_cast_keep_the_same_voices(self):
        audit.check_story("g_moving_day")
        self.assertEqual(list(sequence("g_moving_day")), ["choice", "words", "talk", "write", "identify"])
        labels = self.game["storyTranslations"]
        voices = {}
        for d, info in zip(self.scenes, self.game["storyChapters"]):
            self.assertEqual(d["bg"], info["bgimg"])
            self.assertIn("resume", d["requiredStoryFeatures"])
            actors = {a["id"]: a for a in d["actors"]}
            for key, a in actors.items():
                self.assertEqual(labels[a["name"]], labels[key])
                role = (a["voice"], a["isRight"], a["s"], a["sex"])
                self.assertEqual(voices.setdefault(a["name"], role), role)
                self.assertTrue((audit.ROOT / a["image"][1:]).is_file())
            for i, r in enumerate(d["items"]):
                if r.get("image"):
                    self.assertTrue((audit.ROOT / r["image"][1:]).is_file())
                if not r["actions"]:
                    self.assertNotIn("replyActor", r)
                    continue
                self.assertEqual(actors[r["replyActor"]]["name"], "Max")
                self.assertEqual(script(r)["onMiss"], script(d["items"][i + 1])["id"])
                help_info = script(r)["mistakes"]
                self.assertEqual(help_info["hintAfter"], 2)
                self.assertFalse(help_info["penalty"])
                model, = script(r)["results"]["words"]
                self.assertEqual(help_info["hint"], "✓ " + model["name"])
                for t in model["translates"]:
                    self.assertEqual(labels[help_info["hint"]][t["lang"][:2]],
                                     help_info["hint"] + " · " + t["name"])


if __name__ == "__main__":
    unittest.main()
