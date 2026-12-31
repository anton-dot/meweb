"""Ruth's uncut crossing and the missing words of the mayor's pledge."""
import unittest

import check_story_translations as audit
from story_actions import sequence
from test_story_actions import accepted, lines, scene, script
from test_story_genres import after_reply, answer_key


class UncutCrossing(unittest.TestCase):
    def test_vic_stops_the_clip_once_before_ruth_hears_the_whole_thing(self):
        office = lines("s109", 2)
        clip, click = office[-2:]
        self.assertEqual(clip["actor"], "Ines")
        self.assertEqual(clip["name"], "We'll open the bridge…")
        self.assertIn("thumb", click["name"])
        self.assertIn("stop button", click["name"])
        self.assertNotIn("twice", click["name"])
        self.assertEqual(script(click)["audio"]["effect"], "click.mp3")
        self.assertGreaterEqual(script(click)["audio"]["pauseMs"], 840)
        replay = lines("s109", 3)
        self.assertIn("hands off", replay[0]["name"])
        self.assertEqual(replay[2]["name"], clip["name"] + " to bikes, too.")
        self.assertEqual(script(replay[2])["listen"], "call")
        self.assertIn("plaque", after_reply(replay, replay[2])["name"])

    def test_each_mistake_returns_to_ruth_with_no_shortcut(self):
        self.assertEqual(list(sequence("g_mayors_ribbon")), ["choice", "words", "identify", "write"])
        for chapter, index, clue in ((3, 2, "last three words"), (4, 2, "group"),
                                     (5, 0, "easy way"), (5, 8, "riding the whole way")):
            rows = lines("s109", chapter)
            task, retry = rows[index:index + 2]
            step = script(task)
            with self.subTest(chapter=chapter, step=index):
                self.assertEqual(step["onMiss"], script(retry)["id"])
                self.assertIn(clue, retry["name"])
                self.assertFalse(retry["actions"])
                self.assertEqual(step["mistakes"]["hintAfter"], 2)
                self.assertFalse(step["mistakes"]["penalty"])
                self.assertFalse(step["mistakes"]["simplifyAfter"])
                self.assertIs(after_reply(rows, task), rows[index + 2])
                if "puzzle" in step:
                    self.assertNotIn("replyActor", task)
                else:
                    self.assertEqual(task["replyActor"], "Ruth")

    def test_an_answer_for_the_record_can_also_be_a_direct_question(self):
        question = lines("s109", 5)[8]
        self.assertIn("on camera", question["name"])
        self.assertNotIn("words", script(question))
        self.assertEqual(question["meta"], "sentenceCheck")
        forms = accepted(question)
        self.assertEqual(len(forms), len(question["actions"]))
        self.assertTrue(all("today" in form.split() for form in forms))
        self.assertGreaterEqual(forms, {
            "can cyclists ride from one bank to the other today",
            "madam mayor can cyclists ride across the bridge today",
            "just to be clear can cyclists ride across the bridge without dismounting today",
            "can you confirm on camera that cyclists can ride all the way across the bridge today",
            "will you go on the record and confirm that cyclists can ride across the bridge today",
            "can cyclists ride across the bridge today",
        })
        self.assertTrue(forms.isdisjoint({"for the record can cyclists walk across the bridge today",
                                          "can cyclists ride all the way across the bridge",
                                          "can cyclists ride up the ramp today"}))
        earlier = [r for n in range(1, 5) for r in lines("s109", n)] + lines("s109", 5)[:9]
        self.assertTrue(forms.isdisjoint(answer_key(r["name"]) for r in earlier))
        model, = script(question)["results"]["words"]
        self.assertEqual(model["name"], "For the record, can cyclists ride all the way across the bridge today?")
        self.assertEqual(model["name"], question["actions"][0]["name"])
        self.assertEqual(model["translates"], question["actions"][0]["translates"])
        hint = script(question)["mistakes"]["hint"]
        self.assertEqual(hint, "✓ " + model["name"])
        labels = audit.read("module/g_mayors_ribbon.json")["storyTranslations"][hint]
        self.assertEqual(labels, {t["lang"][:2]: hint + " · " + t["name"] for t in model["translates"]})
        audit.check_story("g_mayors_ribbon")

    def test_ride_reaches_the_far_bank_before_the_second_bridge_opens(self):
        ramp = lines("s109", 5)
        self.assertIn("one bank to the other", after_reply(ramp, ramp[8])["name"])
        path = "/story/s109/bg/across.webp"
        for n in range(1, 6):
            data = scene("s109", n)
            self.assertNotEqual(data["bg"], path)
            self.assertFalse(any(r.get("bg") == path for r in data["items"]))
        final = lines("s109", 6)
        self.assertEqual(script(final[0])["audio"]["effect"], "snip.mp3")
        self.assertIn("cyclist in yellow", final[-4]["name"])
        self.assertEqual(final[-4]["bg"], path)
        self.assertTrue((audit.ROOT / path[1:]).is_file())
        cue = final[-4]["optionalCardEffects"]["enter"]
        self.assertEqual((cue["target"], cue["type"]), ("illustration", "slide"))
        self.assertEqual(final[-3]["actor"], "Ruth")
        self.assertIn("From bank to bank. No cuts.", final[-3]["name"])
        self.assertIn("preschool", final[-2]["name"])
        self.assertIn("tricycles", final[-1]["name"])
        self.assertTrue(all(not r["actions"] for r in final))


if __name__ == "__main__":
    unittest.main()
