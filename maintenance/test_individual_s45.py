"""A Shadow with a Day Job: distinguish the two jobs, the pay and the limit."""
import json
import unittest

import check_story_translations as audit
from test_story_actions import accepted, after_reply, answer_key, lines, scene, script


class ShadowContract(unittest.TestCase):
    def test_raka_hears_today_then_checks_yesterdays_only_signature(self):
        today, papers = lines("s45", 2), lines("s45", 4)
        self.assertNotIn("/04.webp", json.dumps(scene("s45", 2)))
        task, = (r for r in today if r["actions"])
        context = " ".join(r["name"] for r in today[:today.index(task)])
        self.assertIn("agreed to sweep today", context)
        self.assertIn("I'll stay until noon", context)
        self.assertIn("ten minutes", after_reply(today, task)["name"])
        self.assertIn("never agreed to stay late", today[-1]["name"])
        self.assertIn("only signed one form", papers[1]["name"])
        self.assertIn("Yesterday", papers[1]["name"])
        self.assertIn("on that form", papers[2]["name"])
        puzzle, = (r for r in papers if "puzzle" in script(r))
        before = papers[:papers.index(puzzle)]
        self.assertFalse(any("copied" in r["name"].lower() for r in before))
        evidence = {script(r)["give"]["id"]: script(r)["give"] for r in before if "give" in script(r)}
        self.assertIn("One morning only", evidence["signedForm"]["text"])
        self.assertNotIn("morning", evidence["paySlip"]["text"])
        errors = {script(r)["id"]: r for r in papers if "id" in script(r)}
        for doc in evidence:
            miss = script(puzzle)["onMiss"]
            response = errors[miss.get(doc, miss["*"])]
            self.assertEqual(response["image"], evidence[doc]["image"])
        challenge = papers.index(puzzle)
        self.assertIn("line above", papers[challenge+3]["name"])
        self.assertIn("copied", papers[challenge+4]["name"])
        words, = (r for r in papers if "words" in script(r))
        self.assertGreater(papers.index(words), challenge+4)
        self.assertTrue(after_reply(papers, words)["image"].endswith("/torn.webp"))

    def test_refusing_further_material_does_not_deny_the_patch(self):
        jar, meeting = lines("s45", 3), lines("s45", 5)
        elbow, = (r for r in jar if "through your elbow" in r["name"])
        patch = jar[jar.index(elbow)+1]
        self.assertTrue(elbow["image"].endswith("/elbow.webp"))
        self.assertTrue(patch["image"].endswith("/patch.webp"))
        self.assertEqual(patch["image"], meeting[0]["image"])
        self.assertIn("flower", patch["name"])
        task, = (r for r in meeting if r["dialogType"] == "Write")
        self.assertEqual(task["replyActor"], "Raka")
        self.assertNotIn("words", script(task))
        for line in [task, *task["translates"]]:
            self.assertNotIn("agreed", line["name"])
        answers = accepted(task)
        for form in ("didn't agree", "did not agree"):
            self.assertIn(answer_key(f"She {form} to give you the rest of her arm."), answers)
        self.assertNotIn(answer_key("She agreed to give you the rest of her arm."), answers)
        self.assertEqual(len(answers), len(task["actions"]))
        for clause in ("give up her whole arm", "give you another bit of her arm",
                       "give what's left of her arm to you", "give up the rest of her arm"):
            self.assertIn(answer_key(f"She never agreed to {clause}."), answers)
        for clause in ("give you any part of her arm", "give you her elbow", "give you a lesson"):
            self.assertNotIn(answer_key(f"She never agreed to {clause}."), answers)
        retry = meeting[meeting.index(task)+1]
        self.assertEqual(script(task)["onMiss"], script(retry)["id"])
        self.assertEqual(retry["image"], elbow["image"])
        self.assertIn("keeps them to himself", after_reply(meeting, task)["name"])
        self.assertEqual(meeting[-1]["actor"], "Shadow")

    def test_she_moves_first_then_raka_copies_her(self):
        jar, lesson = lines("s45", 3), lines("s45", 6)
        wish, = (r for r in jar if "like to go first" in r["name"])
        self.assertEqual(wish["actor"], "Shadow")
        self.assertIn("stretch", wish["name"])
        self.assertIn("today's pay", jar[1]["name"])
        self.assertIn("one morning's worth", lesson[2]["name"])
        terms, first, follows = lesson[-3:]
        self.assertIn("One lesson", terms["name"])
        self.assertTrue(first["image"].endswith("/first.webp"))
        self.assertIn("She stretches.", first["name"])
        self.assertGreater(script(first)["audio"]["pauseMs"], 0)
        self.assertEqual(follows["name"], "For once, Raka copies his shadow.")
        self.assertTrue(follows["image"].endswith("/dawn.webp"))
        early = json.dumps([scene("s45", n) for n in range(1, 6)] + lesson[:-2])
        for row in (first, follows):
            self.assertNotIn(row["image"], early)
            self.assertEqual(row["bg"], row["image"])
            self.assertFalse(row["actions"])

    def test_portraits_and_localized_replies(self):
        audit.check_story("g_shadow_with_a_day_job")
        for n in range(1, 7):
            chapter = scene("s45", n)
            for actor in chapter["actors"]:
                self.assertEqual(actor["image"], "/story/s45/img/" + actor["id"].lower() + ".webp")
            for row in chapter["items"]:
                for node in [row, *row["actions"]]:
                    self.assertCountEqual([t["lang"] for t in node["translates"]], audit.REQUIRED)


if __name__ == "__main__":
    unittest.main()
