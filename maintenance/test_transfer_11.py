"""Consent, uncertainty, a spoken request and a contradicted alibi."""
import unittest

import check_story_translations as audit
from story_transfer import inspect
from test_story_actions import accepted, lines, script
from test_story_genres import after_reply


class TransferEleven(unittest.TestCase):
    def test_joint_consent_in_a_negative_clause(self):
        treaty = accepted(lines("am", 7)[3])
        self.assertIn("the treaty cannot be changed unless both cities agree", treaty)
        self.assertIn("unless both cities agree this treaty may not be amended", treaty)
        self.assertNotIn("the treaty can be changed unless both cities agree", treaty)
        self.assertNotIn("the treaty may be changed if either city agrees", treaty)

    def test_prediction_can_be_negative_before_a_positive_observation(self):
        rows = lines("le", 8)
        expected = accepted(rows[4])
        self.assertIn("if we turn off the orange radio the purple radio shouldn't buzz anymore", expected)
        self.assertIn("the purple one should no longer buzz if the orange radio is switched off", expected)
        self.assertIn("keeps buzzing", after_reply(rows, rows[4])["name"])
        self.assertNotIn("if we turn off the orange radio the purple radio should keep buzzing", expected)

    def test_lin_can_ask_ravi_directly_or_refer_to_the_key(self):
        prompt = lines("et", 6)[4]
        forms = accepted(prompt)
        self.assertIn("if you wait mom might remember my name tomorrow", forms)
        self.assertIn("mom may remember me tomorrow if we leave the key alone", forms)
        self.assertIn("if we don't turn the key mom could remember me tomorrow", forms)
        self.assertNotIn("if you wait mom will remember me tomorrow", forms)
        self.assertNotIn("if you wait mom might remember me", forms)

    def test_pip_orders_once_even_when_skipping_voice(self):
        rows = lines("s02", 5)
        voice, voice_retry, written, text_retry, pedals = rows[1:6]
        self.assertEqual((voice["dialogType"], written["dialogType"]), ("Talk", "Write"))
        self.assertEqual(voice["replyActor"], written["replyActor"])
        self.assertEqual(voice["image"], written["image"])
        self.assertEqual(accepted(voice), accepted(written))
        for task, retry in ((voice, voice_retry), (written, text_retry)):
            self.assertEqual(script(task)["onMiss"], script(retry)["id"])
            self.assertEqual(script(task)["mistakes"]["hintAfter"], 2)
            self.assertFalse(script(task)["mistakes"]["penalty"])
        self.assertEqual(script(voice)["next"], script(written)["id"])
        self.assertEqual({script(a)["next"] for a in voice["actions"]}, {script(pedals)["id"]})
        self.assertIs(after_reply(rows, written), pedals)
        self.assertEqual(script(pedals)["audio"]["effect"], "pedals.mp3")
        self.assertEqual(sum(script(r).get("audio", {}).get("effect") == "pedals.mp3" for r in rows), 1)
        self.assertIn("could i have another slice of cake please", accepted(lines("s02", 6)[6]))

    def test_enos_alibi_and_later_guess_are_separate(self):
        rows = lines("s03", 2)
        claim, doubt, record, task, hint, result = rows[-6:]
        self.assertIn("engine room", claim["name"])
        self.assertIn("hadn't asked", doubt["name"])
        self.assertIn("2:14", record["name"])
        self.assertIn("sealed and empty from 2:00 to 3:00", record["name"])
        self.assertNotIn("replyActor", task)
        self.assertFalse(task["actions"])
        p = script(task)["puzzle"]
        self.assertEqual(p["kind"], "liar")
        self.assertEqual(p["options"][p["answer"]], "Eno")
        self.assertEqual(p["demo"], [p["answer"]])
        self.assertEqual(script(task)["onMiss"], script(hint)["id"])
        self.assertFalse(script(task)["mistakes"]["penalty"])
        self.assertIn("still doesn’t put you here", result["name"])
        labels = audit.read("module/g_the_sleeper.json")["storyTranslations"]
        for label in [*p["options"], *p["clues"], "\n".join(p["clues"]), p["hint"]]:
            self.assertEqual(set(labels[label]), audit.LANGS)
        forms = accepted(lines("s03", 5)[3])
        self.assertIn("the brush might have fallen out when the lid came loose", forms)
        self.assertNotIn("the brush fell out when the lid came loose", forms)

    def test_short_routes_still_have_independent_sentences(self):
        for key in ("g_ambassador", "g_last_experiment", "g_end_of_time", "g_table_for_six", "g_the_sleeper"):
            with self.subTest(story=key):
                self.assertEqual(inspect(key), dict(reply=True, phrase=True, ordered=True))
