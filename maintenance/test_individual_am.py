"""The Ambassador. A crossing in both directions and two different kinds of consent."""
import itertools
import json
import unittest

import check_story_translations as audit
from story_actions import sequence
from test_story_actions import accepted, lines, scene, script
from test_story_genres import after_reply

KEY = "g_ambassador"


class BorderTreaty(unittest.TestCase):
    def test_negotiate_terms_before_repurposing_the_booth(self):
        audit.check_story(KEY)
        self.assertEqual(list(sequence(KEY)), "choice negotiate decision words write".split())
        chapter = scene("am", 4)
        self.assertTrue({"resume", "negotiate", "mistakes", "branch"} <= set(chapter["requiredStoryFeatures"]))
        rows = chapter["items"]
        by_id = {script(r)["id"]: r for r in rows if "id" in script(r)}
        draft = by_id["draft"]
        self.assertEqual(draft["dialogType"], "Normal")
        self.assertFalse(draft["actions"])
        self.assertNotIn("replyActor", draft)
        self.assertIn("home", rows[2]["name"])
        self.assertIn("night", rows[4]["name"])
        flow = script(draft)
        self.assertFalse(flow["mistakes"]["penalty"])
        self.assertEqual(flow["mistakes"]["limit"], 0)
        board = flow["puzzle"]
        self.assertEqual(board["kind"], "negotiate")
        self.assertEqual(board["hint"], flow["mistakes"]["hint"])
        self.assertEqual(len(board["rounds"]), 2)
        labels = audit.read("module/g_ambassador.json")["storyTranslations"]
        self.assertEqual(labels[board["hint"]].keys(), audit.LANGS)
        for stage in board["rounds"]:
            self.assertEqual(len({r["name"] for r in stage["replies"]}), 2)
            for phrase in [stage["line"], *(r["name"] for r in stage["replies"])]:
                self.assertEqual(labels[phrase].keys(), audit.LANGS)
            self.assertFalse(any("needs" in r for r in stage["replies"]))
        for first, second in itertools.product(*(stage["replies"] for stage in board["rounds"])):
            with self.subTest(ferry=first["name"], fruit=second["name"]):
                enough = first["points"] + second["points"] >= board["goal"]
                self.assertEqual(enough, "both directions" in first["name"] and "on board" in second["name"])
                if enough:
                    deal = by_id[flow["next"]]
                    self.assertEqual(deal["replyActor"], "Nell")
                    self.assertIn("customs booth", deal["name"])
                else:
                    refusal = by_id[board["failed"]]
                    self.assertIn("teachers", refusal["name"])
                    self.assertIn("apricots", refusal["name"])
                    self.assertIs(by_id[script(refusal)["next"]], draft)
                    self.assertNotIn("set", script(refusal))

    def test_the_booth_choice_reaches_the_right_pier_and_the_same_envelope(self):
        rows = lines("am", 4)
        choice, = (r for r in rows if r["actions"])
        end = lines("am", 8)
        images = set()
        for answer in choice["actions"]:
            self.assertEqual(answer["score"], 0)
            self.assertFalse(answer["countsAsAnswer"])
            saved = json.loads(json.dumps(script(answer)["set"]))
            outcome = saved["amBooth"]
            self.assertEqual(script(answer)["next"], outcome)
            event, = (r for r in rows if script(r).get("id") == outcome)
            self.assertEqual(script(event)["next"], "terms")
            callback, = (r for r in end if script(r).get("condition", {}).get("value") == outcome)
            self.assertTrue(callback["image"].endswith(f"/{outcome}.webp"))
            self.assertLess(end.index(callback), end.index(end[3]))
            images.add(callback["image"])
        self.assertEqual(len(images), 2)
        self.assertIn("strawberry sticker", end[3]["name"])
        self.assertTrue(end[3]["image"].endswith("/seal.webp"))
        self.assertEqual(end[-1]["image"], end[3]["image"])
        self.assertEqual(end[-1]["name"], "Her official seal.")
        self.assertTrue(lines("am", 1)[4]["image"].endswith("/apple.webp"))

    def test_consent_moves_from_the_ferry_to_the_gate_to_a_new_treaty_clause(self):
        dock, = (r for r in lines("am", 3) if r["actions"])
        self.assertEqual(accepted(dock), {"yes that would change the route"})
        gate = lines("am", 6)
        self.assertIn("Nothing happens", gate[2]["name"])
        self.assertIn("both keys", gate[4]["name"])
        self.assertEqual(" ".join(script(gate[7])["words"]),
                         "Either city may open the gate. Neither may close it alone.")
        signing = scene("am", 7)
        rows = signing["items"]
        task, = (r for r in rows if r["dialogType"] == "Write")
        self.assertEqual(task["replyActor"], "Nell")
        self.assertEqual(task["meta"], "sentenceCheck")
        self.assertNotIn("words", script(task))
        forms = accepted(task)
        self.assertIn("both cities have to agree to any changes to the treaty", forms)
        self.assertIn("neither city can change the treaty alone", forms)
        self.assertNotIn("either city may change the treaty alone", forms)
        self.assertEqual(len(forms), len(task["actions"]))
        seal = after_reply(rows, task)
        self.assertEqual(script(seal)["audio"]["effect"], "stamp.mp3")
        self.assertNotIn(seal["image"], json.dumps([signing["actors"], signing["bg"], rows[:rows.index(seal)]]))
