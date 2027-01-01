"""Routes, intended meanings and natural alternatives for stories 56–59 and 61."""
import unittest

from story_transfer import State, inspect, scene as walk
from test_story_actions import accepted, lines, script, writing
from test_story_genres import after_reply, answer_key


class Transfer14(unittest.TestCase):
    def test_every_route_requires_a_reply_after_building(self):
        for key in ("g_below_zero", "g_the_honest_thieves", "g_the_wrong_agent",
                    "g_dont_answer_the_door", "g_a_date_with_a_stranger"):
            with self.subTest(story=key):
                self.assertTrue(all(inspect(key).values()))

    def test_position_fit_for_the_camera(self):
        answers = writing("s15", 6)
        self.assertIn(answer_key("Follow the street, then hover over the hole in the school roof."), answers)
        self.assertIn(answer_key("Can you go down the street and hover above the hole in the school's roof?"), answers)
        self.assertNotIn(answer_key("Follow the street and hover beside the school."), answers)

    def test_wes_volunteers_for_the_story(self):
        rows = lines("s16", 6)
        prompt, = (r for r in rows if r["actions"])
        self.assertIn("history of the painting", rows[rows.index(prompt) - 1]["name"])
        self.assertNotIn("your job", prompt["name"])
        self.assertIn(answer_key("First, I'll greet the tour group. Then you tell the story."), accepted(prompt))
        self.assertNotIn(answer_key("First, you greet the tour group. Then I'll tell the story."), accepted(prompt))

    def test_ask_about_the_recipient_not_a_job(self):
        answers = writing("s17", 6)
        self.assertIn(answer_key("Should I mention your name to someone at the intelligence service?"), answers)
        self.assertIn(answer_key("Do you want me to talk to my boss at the intelligence service?"), answers)
        self.assertNotIn(answer_key("Do you want to be a spy for the intelligence service?"), answers)
        self.assertNotIn(answer_key("Do you want a job with the intelligence service?"), answers)

    def test_identify_ben_once_by_voice_or_in_writing(self):
        rows = lines("s18", 5)
        voice, typed = [r for r in rows if r["actions"]]
        call = after_reply(rows, typed)
        self.assertEqual((voice["dialogType"], typed["dialogType"]), ("Talk", "Write"))
        self.assertEqual(script(voice)["next"], script(typed)["id"])
        self.assertEqual({script(a)["next"] for a in voice["actions"]}, {script(call)["id"]})
        self.assertEqual(accepted(voice), accepted(typed))
        self.assertEqual(call["name"], "Ben! Over here!")
        self.assertEqual(walk(rows, {State()}), {State(reply=True, phrase=True)})
        for prompt in (voice, typed):
            self.assertEqual(prompt["replyActor"], "Lily")
            self.assertEqual(script(prompt)["onMiss"], script(rows[rows.index(prompt)+1])["id"])
            self.assertEqual(script(prompt)["mistakes"]["hintAfter"], 2)
            self.assertNotIn("Ben", prompt["name"])
            self.assertNotIn("green", prompt["name"])
            self.assertNotIn(answer_key("It's Ben. He's wearing a green cap."), accepted(prompt))
            self.assertNotIn(answer_key("It might be Ben. He's wearing a red cap."), accepted(prompt))

    def test_short_invitation_has_to_supply_the_day(self):
        rows = lines("s20", 5)
        prompt, = (r for r in rows if r["actions"])
        for part in [prompt, *prompt["translates"]]:
            self.assertNotIn("tomorrow", part["name"].lower())
        self.assertIn(answer_key("Coffee tomorrow?"), accepted(prompt))
        self.assertIn(answer_key("How does coffee tomorrow sound?"), accepted(prompt))
        self.assertIn(answer_key("Want to grab coffee tomorrow morning?"), accepted(prompt))
        self.assertNotIn(answer_key("Coffee today?"), accepted(prompt))
