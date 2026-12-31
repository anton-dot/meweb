"""The agreed rule survives a miss. A receipt and a tag point to different tents."""
import json
import unittest

import check_story_translations as audit
from test_story_actions import accepted, lines, scene, script
from test_story_genres import after_reply, answer_key


class LastShot(unittest.TestCase):
    def test_judge_the_same_shot_differently_after_the_rule_is_saved(self):
        decision = lines("s84", 3)[5]
        fifth = lines("s84", 5)
        self.assertNotIn("/mark.webp", json.dumps(fifth[:3]))
        self.assertTrue(fifth[3]["image"].endswith("/mark.webp"))
        self.assertIn("write", scene("s84", 5)["requiredStoryFeatures"])
        forms = {}
        for choice in decision["actions"]:
            self.assertFalse(choice["countsAsAnswer"])
            saved = json.loads(json.dumps(script(choice)["set"]))
            rule = saved["s84Line"]
            def visible(chapter):
                rows = []
                for r in lines("s84", chapter):
                    cond = script(r).get("condition")
                    if cond is None or saved[cond["variable"]] == cond["value"]:
                        rows.append(r)
                return rows
            rows = visible(5)
            task, = [r for r in rows if r["actions"]]
            self.assertEqual(task["replyActor"], "Maya")
            self.assertEqual(task["actor"], "Jay")
            self.assertNotIn("words", script(task))
            miss = rows[rows.index(task)+1]
            self.assertEqual(script(task)["onMiss"], script(miss)["id"])
            self.assertEqual(script(task)["condition"], script(miss)["condition"])
            self.assertIn("line was " + rule, after_reply(rows, task)["name"])
            self.assertEqual(script(task)["mistakes"]["hintAfter"], 2)
            forms[rule] = accepted(task)
            self.assertEqual(len(forms[rule]), len(task["actions"]))
            self.assertIn("we said the line was " + rule, forms[rule])
            result = visible(6)
            self.assertEqual(result[2]["name"], "Maya's team did." if rule == "in" else "Jay's team did.")
            self.assertEqual(result[-1]["image"], fifth[3]["image"])
        self.assertIn("yes it does", forms["in"])
        self.assertIn("no it doesn't", forms["out"])
        self.assertFalse(forms["in"] & forms["out"])


class DisplayModel(unittest.TestCase):
    def test_match_the_papers_to_the_tents_then_change_the_request(self):
        paper = lines("s85", 4)
        puzzle = script(paper[3])["puzzle"]
        for number, slot in enumerate(puzzle["slots"], 1):
            self.assertEqual(slot["image"], paper[number]["image"])
            self.assertTrue(slot["image"].endswith("/" + slot["name"].lower() + ".webp"))
        self.assertEqual(paper[2]["optionalCardEffects"]["enter"]["target"], "item")
        self.assertEqual(accepted(lines("s85", 3)[5]), {"can i have a refund"})
        ask = lines("s85", 5)[2]
        forms = accepted(ask)
        self.assertEqual(len(forms), len(ask["actions"]))
        for q in ["Can I trade this tent for a bigger one?", "Could we swap this one?",
                  "Could I trade it for the full-size one?"]:
            self.assertIn(answer_key(q), forms)
        self.assertNotIn("can i have a refund", forms)
        self.assertNotIn("exchange", ask["name"].lower())
        for a in ask["actions"]:
            self.assertEqual({t["lang"] for t in a["translates"]}, audit.REQUIRED)
