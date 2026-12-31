"""The Second Adam. A rehearsal for Vera and an unexpected wait for Adam."""
import unittest

import check_story_translations as audit
from story_actions import sequence
from test_story_actions import accepted, lines, script
from test_story_genres import after_reply


KEY = "g_second_adam"


class SecondAdam(unittest.TestCase):
    def test_exchange_of_signals(self):
        audit.check_story(KEY)
        self.assertEqual(list(sequence(KEY)), "choice words game game write".split())
        old_tape = lines("sa", 3)[-1]
        self.assertLess(old_tape["name"].index("cough"), old_tape["name"].index("high notes"))
        album = lines("sa", 4)
        self.assertEqual(accepted(album[2]), {"that was my cue to come in"})
        self.assertIn("whole minute", album[-1]["name"])
        rehearsal = lines("sa", 6)
        self.assertIn("Could you cough", rehearsal[1]["name"])
        self.assertEqual(" ".join(script(rehearsal[2])["words"]), "One cough. Then I'll come in.")
        self.assertEqual(rehearsal[2]["replyActor"], "Vera")
        self.assertIn("steady", rehearsal[-1]["name"])
        backstage = lines("sa", 7)
        self.assertIn("shaking", backstage[3]["name"])
        self.assertEqual(backstage[3]["actor"], "Adam")
        self.assertEqual(backstage[3]["image"], "/story/sa/bg/03.webp")
        self.assertEqual(backstage[3]["optionalCardEffects"]["enter"]["target"], "item")
        self.assertIn("from the wings", backstage[4]["name"])
        self.assertEqual(backstage[5]["replyActor"], "Adam")

    def test_first_note_is_adams_and_the_question_can_start_with_when(self):
        backstage = lines("sa", 7)
        cue, = (r for r in backstage if r["actions"])
        self.assertEqual((cue["dialogType"], cue["meta"]), ("Write", "sentenceCheck"))
        self.assertNotIn("words", script(cue))
        self.assertIn("first note", cue["name"])
        self.assertIn("nod and when", cue["name"])
        self.assertNotIn("your turn", cue["name"])
        forms = accepted(cue)
        self.assertEqual(len(forms), len(cue["actions"]))
        self.assertTrue({"when it's time to play could you nod",
                         "when it's my turn will you give me a nod",
                         "could you nod when it's my turn to play",
                         "could you nod when i should play the first note",
                         "could you give me a nod to let me know when to come in",
                         "vera can you nod when i should start"} <= forms)
        self.assertFalse({"could you cough when it's my turn", "when do i play",
                          "can you nod when it's your turn", "could you nod"} & forms)
        self.assertEqual(script(cue)["onMiss"], script(backstage[6])["id"])
        self.assertIn("When", backstage[6]["name"])
        self.assertEqual(after_reply(backstage, cue)["name"], "Just watch me.")
        self.assertEqual(backstage[-1]["optionalCardEffects"]["enter"]["type"], "curtain")

    def test_delayed_entry_resolves_with_the_same_two_notes(self):
        stage = lines("sa", 8)
        self.assertFalse(any(r["actions"] for r in stage))
        applause, wait, first, cue, response = stage[:5]
        self.assertIn("applauds", applause["name"])
        self.assertIn("nods", applause["name"])
        self.assertIn("whole minute", wait["name"])
        self.assertTrue(wait["image"].endswith("/wait.webp"))
        self.assertGreaterEqual(script(wait)["audio"]["pauseMs"], 1500)
        self.assertNotIn("effect", script(wait)["audio"])
        self.assertIn("Vera clears her throat", first["name"])
        self.assertIn("Adam coughs", cue["name"])
        self.assertIn("Just once", cue["name"])
        self.assertIn("two high notes", response["name"])
        self.assertIn("together", response["name"])
        self.assertEqual(response["image"], "/story/sa/bg/08.webp")
        self.assertEqual([script(r)["audio"]["effect"] for r in (applause, first, cue, response)],
                         ["applause.mp3", "throat.mp3", "cue.mp3", "entrance.mp3"])
        rehearsal = lines("sa", 6)
        self.assertEqual(script(cue)["audio"], script(rehearsal[7])["audio"])
        self.assertEqual(script(response)["audio"], script(rehearsal[-1])["audio"])
        for r in (applause, first, cue, response):
            clip = script(r)["audio"]["effect"]
            self.assertTrue((audit.ROOT / "story/sa/audio" / clip).is_file())
        self.assertIn("applauded me before", stage[-3]["name"])
        self.assertIn("watching you", stage[-1]["name"])
