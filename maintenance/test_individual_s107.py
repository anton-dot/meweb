"""Whose breakfast, whose duty, whose action, and what remains unknown."""
import unittest

import check_story_translations as audit
from story_actions import sequence
from test_story_actions import accepted, scene, script
from test_story_genres import after_reply, answer_key


class TwoNotes(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.book = audit.read("module/g_right_to_forget.json")
        cls.scenes = [scene("s107", i) for i in range(1, 7)]
        cls.rows = [s["items"] for s in cls.scenes]

    def test_the_notice_and_the_sound_leave_different_clues(self):
        opening, notice, recognition = self.rows[:3]
        self.assertIn("automatically fined the last person to rent it", opening[1]["name"])
        self.assertIn("ten-second preview", opening[-1]["name"])
        self.assertIn("breakfast with anyone", notice[1]["name"])
        self.assertIn("A memory was erased.", notice[2]["name"])
        self.assertEqual(accepted(notice[3]), {
            "no it records the deletion without naming the person responsible"})
        kettle = after_reply(notice, notice[3])
        self.assertEqual(script(kettle)["audio"]["effect"], "kettle.mp3")
        self.assertEqual(kettle["optionalEffects"][0]["type"], "memory")
        self.assertEqual(notice[-2]["actor"], "Client")
        self.assertIn("Both notes.", notice[-2]["name"])
        self.assertEqual(notice[-1]["actor"], "MiraStartled")
        self.assertIn("Same scar", recognition[1]["name"])
        self.assertIn("my surgery", recognition[3]["name"])
        self.assertIn("Someone else", recognition[-1]["name"])

    def test_only_the_selected_request_identifies_the_operator(self):
        agreement, log = self.rows[3:5]
        self.assertIn("failed to retain", " ".join(script(agreement[4])["words"]))
        self.assertIn("who erased it", after_reply(agreement, agreement[4])["name"])
        self.assertIn("one question", agreement[-1]["name"])
        self.assertIn("noon", log[0]["name"])
        self.assertIn("12:07", log[0]["name"])
        board = script(log[2])["puzzle"]
        self.assertEqual(board["options"][board["answer"]], "Who erased it?")
        self.assertEqual(set(board["demo"]), set(range(len(board["options"]))) - {board["answer"]})
        self.assertNotIn("replyActor", log[2])
        self.assertIn("entry we asked for", after_reply(log, log[2])["name"])
        self.assertIn("Verified operator", log[5]["name"])
        self.assertIn("server owner", log[5]["name"].lower())
        self.assertIn("the original memory was erased by the server owner", accepted(log[6]))
        self.assertNotIn("a memory was erased", accepted(log[6]))
        self.assertEqual(after_reply(log, log[6])["actor"], "Reviewer")

    def test_identification_is_not_evidence_of_intent(self):
        end = self.rows[-1]
        self.assertIn("on purpose?", end[1]["name"])
        voice, task = end[2], end[4]
        self.assertEqual((voice["replyActor"], voice["dialogType"]), ("Mira", "Talk"))
        self.assertIn("Refer to the log", voice["name"])
        self.assertIs(after_reply(end, voice), task)
        self.assertEqual(accepted(voice), accepted(task))
        self.assertEqual({script(a)["next"] for a in voice["actions"]},
                         {script(after_reply(end, task))["id"]})
        self.assertIn("the log doesn't answer that question", accepted(voice))
        self.assertEqual((task["actor"], task["replyActor"], task["dialogType"], task["meta"]),
                         ("", "Mira", "Write", "sentenceCheck"))
        self.assertIn("what the log", task["name"])
        self.assertNotIn("words", script(task))
        forms = accepted(task)
        self.assertEqual(len(forms), len(task["actions"]))
        self.assertTrue(all("log" in s.split() for s in forms))
        for phrase in ("The log doesn't say.", "The log does not show intent.",
                       "I can't tell from the log.", "We cannot tell from the log alone.",
                       "The log doesn't say whether it was intentional.",
                       "The log shows who erased it, but not why."):
            self.assertIn(answer_key(phrase), forms)
        for phrase in ("The log proves intent.", "It was an accident.",
                       "The log doesn't say who erased it.", "The log proves it was deliberate.",
                       "The owner erased it.", "I don't know."):
            self.assertNotIn(answer_key(phrase), forms)
        for rows in self.rows[:-1] + [end[:6]]:
            self.assertTrue(forms.isdisjoint(answer_key(r["name"]) for r in rows))
        self.assertIn("what they meant to do", end[3]["name"])
        self.assertIn("bring your kitchen back", after_reply(end, task)["name"])

    def test_the_second_whistle_is_shared_and_uninterrupted(self):
        end = self.rows[-1]
        self.assertIn("ten seconds", end[-5]["name"])
        self.assertIn("whistle back with you", end[-4]["name"])
        self.assertTrue(end[-4]["bg"].endswith("/01.webp"))
        self.assertTrue(end[-3]["bg"].endswith("/together.webp"))
        self.assertIn("both whistle", end[-3]["name"])
        self.assertEqual(script(end[-3])["audio"], script(self.rows[1][5])["audio"])
        self.assertEqual([r["actor"] for r in end[-2:]], ["ClientSmile", "MiraSmile"])
        self.assertNotIn("bg", end[-2])
        self.assertIn("out of tune", end[-2]["name"])
        self.assertIn("sing along", end[-1]["name"])
        self.assertFalse(any(r["actions"] or "puzzle" in script(r) for r in end[end.index(after_reply(end, end[4])):]))

    def test_retries_speakers_translated_hints_and_results(self):
        audit.check_story("g_right_to_forget")
        self.assertEqual(list(sequence("g_right_to_forget")),
                         ["choice", "words", "elimination", "write", "talk", "write"])
        labels = self.book["storyTranslations"]
        voices = {}
        for chapter, s in zip(self.book["storyChapters"], self.scenes):
            self.assertEqual(chapter["bgimg"], s["bg"])
            self.assertIn("resume", s["requiredStoryFeatures"])
            cast = {p["id"]: p for p in s["actors"]}
            for pid, p in cast.items():
                self.assertEqual(labels[pid], labels[p["name"]])
                self.assertEqual(voices.setdefault(p["name"], p["voice"]), p["voice"])
                self.assertTrue((audit.ROOT / p["image"][1:]).is_file())
            for i, r in enumerate(s["items"]):
                if "bg" in r:
                    self.assertTrue((audit.ROOT / r["bg"][1:]).is_file())
                if r["actor"]:
                    self.assertIn(r["actor"], cast)
                step = script(r)
                if "onMiss" not in step:
                    continue
                self.assertEqual(step["onMiss"], script(s["items"][i + 1])["id"])
                self.assertEqual(step["mistakes"]["hintAfter"], 2)
                self.assertFalse(step["mistakes"]["penalty"])
                if r["actions"]:
                    self.assertIn(r["replyActor"], cast)
                    result, = step["results"]["words"]
                    action, = (a for a in r["actions"] if a["name"] == result["name"])
                    self.assertTrue(action["isCorrect"])
                    self.assertEqual(action["translates"], result["translates"])
                    hint = step["mistakes"]["hint"]
                    self.assertEqual(hint, "✓ " + result["name"])
                    for t in result["translates"]:
                        self.assertEqual(labels[hint][t["lang"][:2]], hint + " · " + t["name"])


if __name__ == "__main__":
    unittest.main()
