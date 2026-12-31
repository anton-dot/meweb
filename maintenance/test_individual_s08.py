"""Customer Support: Universe. The same ticket before and after it closes."""
import json
import unittest

import check_story_translations as audit
from story_actions import sequence
from test_story_actions import accepted, lines, scene, script
from test_story_genres import after_reply, answer_key


KEY = "g_customer_support_universe"


class EarthSupport(unittest.TestCase):
    def test_same_case_from_filing_to_the_moons_department(self):
        audit.check_story(KEY)
        self.assertEqual(list(sequence(KEY)), "choice identify words talk write".split())
        game = audit.read(f"module/{KEY}.json")
        self.assertTrue(game["journal"])
        self.assertEqual(game["optionalCardEffects"]["journal"], "newNote")
        active = set()
        seen = set()
        for n in range(1, 7):
            current = scene("s08", n)
            self.assertEqual("journal" in current["requiredStoryFeatures"], n in (2, 3, 5, 6))
            for row in current["items"]:
                for note in script(row).get("journal", []):
                    if "complete" in note:
                        self.assertIn(note["complete"], active)
                        active.remove(note["complete"])
                    else:
                        self.assertNotIn(note["id"], seen)
                        self.assertIn("404", note["name"])
                        seen.add(note["id"])
                        self.assertEqual(set(game["storyTranslations"][note["text"]]), audit.LANGS)
                        if note["type"] == "task":
                            active.add(note["id"])
                if row["dialogType"] == "Talk":
                    self.assertEqual(active, {"s08gravity"})
                if row["dialogType"] == "Write":
                    self.assertEqual(active, {"s08moon"})
            active = set(json.loads(json.dumps(sorted(active))))
        self.assertEqual(seen, {"s08gravity", "s08urgent", "s08moon", "s08reopened", "s08result"})
        self.assertFalse(active)
        self.assertIn("Found it", lines("s08", 4)[3]["name"])

    def test_wait_for_the_ocean_even_when_the_call_is_skipped(self):
        chapter = scene("s08", 5)
        self.assertTrue({"talk", "branch", "resume"} <= set(chapter["requiredStoryFeatures"]))
        rows = chapter["items"]
        call, = (r for r in rows if r["dialogType"] == "Talk")
        i = rows.index(call)
        self.assertEqual(call["replyActor"], "Leo")
        self.assertNotIn("words", script(call))
        self.assertIn("close the case", rows[i-1]["name"])
        self.assertEqual(script(call)["onMiss"], script(rows[i+1])["id"])
        self.assertFalse(script(call)["mistakes"]["penalty"])
        skip, answer, result = rows[i+2:i+5]
        self.assertEqual(skip["actor"], "Leo")
        self.assertEqual(skip["name"], script(call)["results"]["words"][0]["name"])
        self.assertEqual(script(answer)["id"], "oceanCheck")
        self.assertEqual({script(a)["next"] for a in call["actions"]}, {"oceanCheck"})
        self.assertIn("I'll wait", answer["name"])
        self.assertIn("ocean", answer["name"])
        self.assertIn({"complete": "s08gravity"}, script(result)["journal"])
        replies = accepted(call)
        self.assertEqual(len(replies), len(call["actions"]))
        self.assertTrue(replies.isdisjoint(answer_key(t["name"]) for t in rows[:i]))
        for variant in ("Could you keep my case open for now?", "Please don't close my ticket yet.",
                        "Would you mind leaving my case open?", "Can you wait before closing my case?",
                        "Could you keep the ticket open until I check the ocean?"):
            self.assertIn(answer_key(variant), replies)
        self.assertNotIn("could you reopen my case", replies)
        self.assertNotIn("please close my ticket", replies)

    def test_one_click_on_each_transfer_and_only_one_moon_at_the_end(self):
        rows = lines("s08", 6)
        prompt, = (r for r in rows if r["dialogType"] == "Write")
        self.assertEqual(prompt["replyActor"], "Leo")
        self.assertIn("could you reopen case 404", accepted(prompt))
        self.assertIn("would you mind reopening my support ticket", accepted(prompt))
        self.assertNotIn("please keep my case open", accepted(prompt))
        self.assertEqual(prompt["image"], rows[0]["image"])
        self.assertTrue(prompt["image"].endswith("/moons.webp"))
        success = after_reply(rows, prompt)
        self.assertIn("404 is open again", success["name"])
        self.assertEqual(script(success)["journal"][0], {"complete": "s08moon"})
        click, moon, greeting, punchline = rows[rows.index(success)+1:]
        self.assertEqual(click["name"], "One click. No music.")
        self.assertEqual(script(click)["audio"], script(lines("s08", 2)[0])["audio"])
        self.assertEqual(moon["image"], "/story/s08/img/one.webp")
        self.assertNotIn(moon["image"], json.dumps(rows[:rows.index(moon)]))
        self.assertEqual(script(moon)["journal"], [{"complete": "s08reopened"}])
        self.assertEqual(greeting["name"], "Hi again, Pax.")
        self.assertEqual(punchline["name"], "How did you know?")
