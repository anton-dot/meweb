"""The agreed rule survives a miss. A receipt and a tag point to different tents."""
import json
import unittest

import check_story_translations as audit
from test_story_actions import accepted, lines, scene, script
from test_story_genres import after_reply, answer_key


class LastShot(unittest.TestCase):
    def test_maya_proposes_teams_once_even_when_speech_is_skipped(self):
        fourth = scene("s84", 4)
        self.assertTrue({"branch", "talk", "reactions", "results"} <= set(fourth["requiredStoryFeatures"]))
        self.assertNotIn("write", fourth["requiredStoryFeatures"])
        rows = fourth["items"]
        proposal, = [r for r in rows if r["actions"]]
        self.assertEqual((proposal["dialogType"], proposal["replyActor"]), ("Talk", "Maya"))
        self.assertNotIn("meta", proposal)
        self.assertNotIn("words", script(proposal))
        self.assertIn("all six players", proposal["name"])
        self.assertNotIn("three", proposal["name"].lower())
        retry, model, deal = rows[rows.index(proposal) + 1:rows.index(proposal) + 4]
        self.assertEqual(script(proposal)["onMiss"], script(retry)["id"])
        self.assertEqual(retry["actor"], "Jay")
        self.assertIn("Two equal teams", retry["name"])
        self.assertIs(after_reply(rows, proposal), model)
        self.assertEqual(script(proposal)["next"], script(model)["id"])
        self.assertEqual((model["actor"], model["name"]), ("Maya", "How about three on three?"))
        self.assertEqual(model["translates"], proposal["actions"][0]["translates"])
        self.assertIn("Deal", deal["name"])
        self.assertEqual({script(a)["next"] for a in proposal["actions"]}, {script(deal)["id"]})
        self.assertTrue({"how about three on three", "let's play 3 on 3", "two teams of three",
                         "three players on each team"} <= accepted(proposal))
        self.assertFalse({"two on two", "nobody", "six"} & accepted(proposal))
        self.assertEqual(script(rows[-1])["audio"]["effect"], "net.mp3")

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
            self.assertEqual((task["dialogType"], task["meta"]), ("Write", "sentenceCheck"))
            self.assertIn("agree about the line", task["name"])
            self.assertIn("big feet", miss["name"])
            response = after_reply(rows, task)
            self.assertEqual(response["actor"], "Jay")
            self.assertIn("your shot counts" if rule == "in" else "your shot doesn't count", response["name"])
            self.assertNotIn("line was", response["name"])
            self.assertIn("feet", rows[rows.index(response) + 1]["name"])
            self.assertEqual(script(task)["mistakes"]["hintAfter"], 2)
            forms[rule] = accepted(task)
            self.assertEqual(len(forms[rule]), len(task["actions"]))
            self.assertIn("we said the line was " + rule, forms[rule])
            self.assertIn("we agreed it was " + rule, forms[rule])
            self.assertIn("on the line is " + rule, forms[rule])
            self.assertTrue(all(len(s.split()) >= 3 for s in forms[rule]))
            self.assertTrue(forms[rule].isdisjoint(
                {"yes", "no", "yes it does", "no it doesn't", "it counts", "it doesn't count",
                 "we won", "i was in", "i was out", "3v3"}))
            word, = script(task)["results"]["words"]
            self.assertEqual(word["name"], "We said the line was " + rule + ".")
            self.assertEqual(word["translates"], task["actions"][0]["translates"])
            hint = script(task)["mistakes"]["hint"]
            self.assertEqual(hint, "✓ " + word["name"])
            labels = audit.read("module/g_chalk_lines.json")["storyTranslations"][hint]
            self.assertEqual(set(labels), audit.LANGS)
            for t in word["translates"]:
                self.assertEqual(labels[t["lang"].split("-")[0]], hint + " · " + t["name"])
            result = visible(6)
            self.assertEqual(result[2]["name"], "Maya's team did." if rule == "in" else "Jay's team did.")
            self.assertEqual(result[-1]["image"], fifth[3]["image"])
        self.assertTrue({"we can step on the line", "if my foot is on the line my shot counts",
                         "we agreed that the line was in bounds"} <= forms["in"])
        self.assertTrue({"we can't step on the line", "we cannot touch the line",
                         "if you step on the line your shot doesn't count",
                         "we said it was out of bounds"} <= forms["out"])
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
