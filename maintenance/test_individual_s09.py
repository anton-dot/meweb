"""High Noon in Dustwood. Take turns at two posts, then between two ranches."""
import itertools
import json
import unittest

import check_story_translations as audit
from story_actions import sequence
from test_story_actions import accepted, script
from test_story_genres import after_reply, scenes


KEY = "g_high_noon_in_dustwood"


class Dustwood(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.module = audit.read(f"module/{KEY}.json")
        cls.data = [d for _, d in scenes(KEY)]
        cls.chapters = [d["items"] for d in cls.data]

    def test_warning_trail_and_handoff(self):
        audit.check_story(KEY)
        self.assertEqual(list(sequence(KEY)), "choice talk elimination words search write".split())
        saloon, fence, trail, map_, gate, noon = self.chapters
        self.assertIn("Watch out", saloon[0]["name"])
        self.assertIn("Take turns", fence[0]["name"])
        self.assertEqual(accepted(fence[4]), {"if you do that the cattle could get loose"})
        self.assertEqual(fence[4]["replyActor"], "Ned")
        self.assertIn("threat", fence[5]["name"])
        self.assertIn("eleven minutes", fence[-1]["name"])
        hint, task, retry, model, action = trail[1:]
        self.assertIn("sand", hint["name"])
        self.assertEqual((task["actor"], task["replyActor"], task["dialogType"]), ("Ned", "Rosa", "Talk"))
        self.assertEqual(script(task)["onMiss"], script(retry)["id"])
        self.assertIn("Away from both ranches", model["name"])
        self.assertEqual(model["name"], script(task)["results"]["words"][0]["name"])
        self.assertIs(after_reply(trail, task), model)
        self.assertEqual({script(a)["next"] for a in task["actions"]}, {script(action)["id"]})
        self.assertIn("upstream", action["name"])
        self.assertIn("into the desert", accepted(task))
        self.assertNotIn("toward the ranches", accepted(task))
        self.assertEqual(script(map_[3])["puzzle"]["kind"], "elimination")
        self.assertEqual(" ".join(script(gate[0])["words"]), "Let's take turns. I'll go first.")
        self.assertEqual(gate[0]["replyActor"], "Ned")
        self.assertIn("One apiece", gate[1]["name"])
        self.assertNotIn("few", gate[1]["name"])
        self.assertIn("noon", noon[0]["name"])
        for chapter in (fence, gate, noon):
            prompt, = (r for r in chapter if r["actions"])
            rules = script(prompt)
            self.assertEqual(rules["onMiss"], script(chapter[chapter.index(prompt)+1])["id"])
            self.assertFalse(rules["mistakes"]["penalty"])
            self.assertEqual(rules["mistakes"]["hintAfter"], 2)

    def test_two_weeds_and_retry_targets(self):
        rows = self.chapters[4]
        task, = (r for r in rows if "search" in script(r))
        self.assertNotIn("replyActor", task)
        self.assertFalse(task["actions"])
        self.assertIn("search", self.data[4]["requiredStoryFeatures"])
        self.assertIn("search", self.module["requiredStoryFeatures"])
        flow = script(task)
        board = flow["search"]
        self.assertEqual(board["targets"], ["ned", "rosa"])
        self.assertEqual((board["width"], board["height"]), (960, 480))
        self.assertEqual(board["image"], after_reply(rows, rows[0])["image"])
        self.assertIn("Rosa takes the next", rows[2]["name"])
        self.assertEqual(self.module["storyTranslations"][flow["mistakes"]["hint"]].keys(), audit.LANGS)
        self.assertFalse(flow["mistakes"]["penalty"])
        self.assertEqual(flow["mistakes"]["hintAfter"], 2)
        self.assertEqual(flow["mistakes"]["limit"], 0)
        retries = {script(r)["id"]: r for r in rows[4:7]}
        self.assertEqual(set(flow["onMiss"].values()), set(retries))
        self.assertTrue(all(r["image"] == board["image"] for r in retries.values()))
        self.assertIn("Sheriff", retries[flow["onMiss"]["rosa"]]["name"])
        self.assertIn("Your turn, Rosa", retries[flow["onMiss"]["ned"]]["name"])
        self.assertIn("posts", retries[flow["onMiss"]["*"]]["name"])

        def hit(x, y):
            matches = [s["id"] for s in board["spots"] if s["x"] <= x < s["x"]+s["w"]
                       and s["y"] <= y < s["y"]+s["h"]]
            self.assertEqual(len(matches), 1)
            return matches[0]

        # All points inside the search board have exactly one response.
        xs, ys = [{s[a]+offset for s in board["spots"] for offset in (0, s[span])}
                  for a, span in (("x", "w"), ("y", "h"))]
        self.assertEqual((min(xs), max(xs), min(ys), max(ys)), (0, 960, 0, 480))
        for x, y in itertools.product(xs-{960}, ys-{480}):
            hit(x, y)
        for x, y, expected in [(777, 364, "ned"), (673, 398, "ned"), (178, 357, "rosa"),
                               (78, 330, "rosa"), (675, 150, "people"), (489, 347, "middle")]:
            self.assertEqual(hit(x, y), expected)

    def test_two_weeds_then_no_weeds_then_water(self):
        rows = self.chapters[4]
        jam = self.data[4]["bg"]
        self.assertEqual(jam, self.module["storyChapters"][4]["bgimg"])
        dry = rows[7]
        self.assertIn("Both sides are clear", dry["name"])
        self.assertNotIn(dry["image"], json.dumps(rows[:7]))
        self.assertEqual(dry["image"], rows[8]["image"])
        self.assertEqual(rows[9]["image"], rows[10]["image"])
        self.assertIn("three", rows[9]["name"])
        self.assertEqual(script(rows[9])["audio"]["effect"], "gate.mp3")
        self.assertFalse(any(script(r).get("audio", {}).get("effect") == "gate.mp3" for r in rows[:9]))
        before = {jam, rows[2]["image"], dry["image"], rows[9]["image"]}
        self.assertEqual(len(before), 4)
        for path in before:
            self.assertEqual((audit.ROOT / path[1:]).read_bytes()[8:12], b"WEBP")

    def test_hand_the_rake_back_after_the_correct_week(self):
        door, *_, noon = self.chapters
        prompt, = (r for r in noon if r["dialogType"] == "Write")
        self.assertEqual(prompt["replyActor"], "Rosa")
        self.assertNotIn("words", script(prompt))
        self.assertEqual(prompt["meta"], "sentenceCheck")
        variants = accepted(prompt)
        self.assertEqual(len(variants), len(prompt["actions"]))
        self.assertTrue({"we'll take this week you can take next week",
                         "we will keep the gate clear this week can you keep it clear next week",
                         "we'll keep the gate clear this week you can keep it clear next week"} <= variants)
        self.assertNotIn("you take this week we'll take next week", variants)
        self.assertNotIn("we'll check the gate this week and you take next week", variants)
        self.assertNotIn("we'll take this week", " ".join(r["name"].lower() for r in noon[:3]))
        offer = after_reply(noon, prompt)
        self.assertIn("borrow my rake", offer["name"])
        week = noon[noon.index(offer)+1]
        self.assertIn("A week later", week["name"])
        self.assertIn("hands the rake back", week["name"])
        self.assertNotIn(week["image"], json.dumps(noon[:noon.index(week)]))
        self.assertEqual(script(door[1])["audio"]["effect"], "bang.mp3")
        self.assertEqual(script(noon[-3])["audio"]["effect"], "creak.mp3")
        self.assertIn("catches it", noon[-3]["name"])
        self.assertEqual(noon[-3]["image"], noon[-1]["image"])
        self.assertNotEqual(noon[-1]["image"], week["image"])
        self.assertEqual(noon[-1]["actor"], "Ned")
        self.assertIn("door slams", noon[-1]["name"])
