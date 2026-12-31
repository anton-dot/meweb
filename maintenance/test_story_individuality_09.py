"""A promise stays open until delivery. A paid pose can become an inside joke."""
import json
import unittest

import check_story_translations as audit
from story_actions import sequence
from test_story_actions import accepted, script, lines
from test_story_genres import after_reply, scenes


class Promise(unittest.TestCase):
    def test_the_note_does_not_fulfill_the_promise(self):
        key = "g_wordsmith"
        game = audit.read(f"module/{key}.json")
        self.assertTrue(game["journal"])
        self.assertEqual(game["optionalCardEffects"]["journal"], "newNote")
        chapters = [d for _, d in scenes(key)]
        self.assertEqual([n for n, d in enumerate(chapters, 1)
                          if "journal" in d["requiredStoryFeatures"]], [5, 7])
        notes = [(n, r, note) for n, d in enumerate(chapters, 1)
                 for r in d["items"] for note in script(r).get("journal", [])]
        (opened, row, task), (closed, delivery, done) = notes
        self.assertEqual((opened, closed), (5, 7))
        self.assertEqual(task["type"], "task")
        self.assertIn("today", task["text"])
        for text in (task["name"], task["text"]):
            self.assertEqual(game["storyTranslations"][text].keys(), audit.LANGS)
        strings = chapters[4]["items"]
        self.assertIs(after_reply(strings, strings[5]), row)
        self.assertIn("today", strings[5]["actions"][0]["name"])
        self.assertIn("his violin", delivery["name"])
        self.assertEqual(done, {"complete": task["id"]})
        self.assertIn("Not tonight", chapters[6]["items"][3]["name"])
        self.assertFalse(any(script(r).get("journal") for r in chapters[7]["items"]))
        self.assertIn("violin to return", chapters[-1]["items"][-1]["name"])

    def test_the_envelope_and_the_front_row(self):
        chapter = dict(scenes("g_wordsmith"))["02-scene"]
        self.assertNotIn("/story/ws/bg/03.webp", json.dumps(chapter))
        self.assertEqual(script(chapter["items"][6])["audio"]["effect"], "brushes.mp3")
        note = lines("ws", 6)
        task = note[2]
        self.assertNotIn("cover", task["name"])
        self.assertTrue({"i'm sorry i'll cover your lost wages",
                         "i'm sorry this is for your lost wages"} <= accepted(task))
        self.assertFalse({"i'm sorry", "i'm sorry i'll return it today"} & accepted(task))
        self.assertEqual(script(after_reply(note, task))["audio"]["effect"], "coin.mp3")
        gig = lines("ws", 7)
        self.assertIn("take your time", accepted(gig[5]))
        self.assertTrue(gig[-1]["image"].endswith("/front.webp"))
        self.assertNotIn(gig[-1]["image"], json.dumps(gig[:-1]))
        self.assertIn("front row", gig[-1]["name"])
        self.assertEqual(lines("ws", 8)[0]["optionalCardEffects"]["enter"]["type"], "shine")


class Mirror(unittest.TestCase):
    def test_both_experiments_match_and_only_one_returns(self):
        rows = lines("mr", 3)
        experiment = rows[6]
        self.assertEqual(experiment["replyActor"], "Zia")
        self.assertCountEqual([script(a)["next"] for a in experiment["actions"]], ["hats", "cheeks"])
        targets = {script(r)["id"]: r for r in rows if "id" in script(r)}
        finale = lines("mr", 8)
        for action in experiment["actions"]:
            self.assertFalse(action["countsAsAnswer"])
            self.assertTrue(action["isCorrect"])
            self.assertEqual(action["score"], 0)
            state = json.loads(json.dumps(script(action)["set"]))
            branch = state["mrGame"]
            self.assertEqual(branch, script(action)["next"])
            pose = targets[branch]
            self.assertEqual(pose["image"], f"/story/mr/bg/{branch}.webp")
            self.assertEqual(script(pose)["next"], "match")
            self.assertIn("green", pose["name"])
            self.assertIn("beep", targets["match"]["name"])
            self.assertEqual(script(pose)["audio"], script(rows[4])["audio"])
            matches = []
            for row in finale:
                condition = script(row).get("condition")
                if condition:
                    self.assertEqual(condition["operator"], "==")
                    if state[condition["variable"]] == condition["value"]:
                        matches.append(row["name"])
            self.assertEqual(len(matches), 1)
            self.assertIn("see you" if branch == "hats" else "cheeks", matches[0])

    def test_both_paths_still_need_a_reason_to_open_the_gate(self):
        self.assertEqual(list(sequence("g_mirror_republic")), "choice decision words deduction write".split())
        self.assertEqual(script(lines("mr", 4)[0])["audio"]["effect"], "drum.mp3")
        self.assertEqual(script(lines("mr", 5)[0])["audio"]["effect"], "beep.mp3")
        guard = lines("mr", 6)
        self.assertIn("you don't have to wait until noon", accepted(guard[5]))
        self.assertNotIn("you have to wait until noon", accepted(guard[5]))
        self.assertTrue(all("condition" not in script(r) for n in (4, 5, 6) for r in lines("mr", n)))
        self.assertIn("turns the key", guard[-1]["name"])
        self.assertEqual(script(guard[-1])["audio"]["effect"], "key.mp3")
        finale = lines("mr", 8)
        self.assertEqual(script(finale[0])["audio"]["effect"], "rain.mp3")
        self.assertIn("cushions", finale[-1]["name"])
