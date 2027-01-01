"""Reconstruct the two noises, the two promises and an untracked old save."""
import json
import unittest

import check_story_translations as audit
from test_story_actions import accepted, lines, scene, script
from test_story_genres import answer_key


class Upstairs(unittest.TestCase):
    def test_hearing_the_difference(self):
        audit.check_story("g_the_neighbor_from_hell")
        cues = [(n, r, script(r)["audio"]["effect"]) for n in range(1, 7)
                for r in lines("s32", n) if "effect" in script(r).get("audio", {})]
        self.assertEqual([(n, name) for n, _, name in cues],
                         [(1, "drum.mp3"), (2, "drum.mp3"), (2, "broom.mp3"),
                          (3, "drum.mp3"), (4, "drum.mp3"), (6, "spoon.mp3")])
        _, broom, _ = cues[2]
        self.assertIn("bang on the ceiling", broom["name"])
        self.assertEqual(broom["optionalCardEffects"]["enter"]["type"], "shockwave")
        self.assertTrue(broom["image"].endswith("/broom.webp"))
        self.assertTrue(cues[3][1]["image"].endswith("/yarn.webp"))
        self.assertTrue(cues[-1][1]["image"].endswith("/cup.webp"))
        samples = {(audit.ROOT / "story/s32/audio" / name).read_bytes() for _, _, name in cues}
        self.assertEqual(len(samples), 3)

    def test_first_we_ask_then_we_find_out(self):
        for i in range(1, 7):
            chapter = scene("s32", i)
            portraits = {a["id"]: a["image"] for a in chapter["actors"]}
            self.assertEqual(len(set(portraits.values())), 2)
            self.assertEqual(set(portraits), {"Otis", "Hazel"})
            for row in chapter["items"]:
                if row["actions"]:
                    self.assertEqual(row["replyActor"], "Otis")
            if i < 5:
                self.assertNotIn("/shoe.webp", json.dumps(chapter))
        cellar = lines("s32", 5)
        task, = (r for r in cellar if r["actions"])
        self.assertTrue(task["image"].endswith("/key.webp"))
        self.assertIn(answer_key("Could you please turn the dryer off?"), accepted(task))
        for x in cellar[:cellar.index(task)+2]:
            self.assertNotIn("/05.webp", json.dumps(x))
            self.assertNotIn("sneaker", x["name"])
        self.assertEqual(task["dialogType"], "Talk")
        retry, model, reveal = cellar[3:6]
        self.assertEqual(script(retry)["id"], script(task)["onMiss"])
        self.assertNotIn("next", script(task))
        self.assertEqual(model["actor"], "Otis")
        self.assertIn(answer_key(model["name"]), accepted(task))
        self.assertEqual(model["translates"], script(task)["results"]["words"][0]["translates"])
        self.assertEqual({script(a)["next"] for a in task["actions"]}, {script(reveal)["id"]})
        self.assertIn("drum stops", reveal["name"])
        self.assertTrue(model["image"].endswith("/key.webp"))
        self.assertTrue(cellar[6]["image"].endswith("/shoe.webp"))

    def test_both_saved_promises_and_the_missing_value(self):
        fork, = (r for r in lines("s32", 3) if r["actions"])
        saved = [json.loads(json.dumps(script(a)["set"])) for a in fork["actions"]]
        self.assertCountEqual([s["s32Promise"] for s in saved], ["broom", "calls"])
        for state in saved + [{}]:
            promise = state.get("s32Promise", "")
            rows = []
            for r in lines("s32", 6):
                cond = script(r).get("condition")
                if cond:
                    self.assertEqual((cond["variable"], cond["operator"]), ("s32Promise", "=="))
                    if promise != cond["value"]:
                        continue
                rows.append(r)
            writes = [r for r in rows if r["dialogType"] == "Write"]
            self.assertTrue(rows[-1]["image"].endswith("/move.webp"))
            if not promise:
                self.assertFalse(writes)
                self.assertIn("waking you up", rows[1]["name"])
                self.assertIn("Thank you", rows[2]["name"])
                continue
            task, = writes
            other, resolved = ("ceiling", "midnight") if promise == "calls" else ("midnight", "ceiling")
            apology = ("Hazel, I'm sorry I kept banging on the ceiling." if promise == "calls"
                       else "Hazel, I'm sorry I kept calling you at midnight.")
            self.assertIn(answer_key(apology), accepted(task))
            for a in accepted(task):
                self.assertIn(other, a)
                self.assertNotIn(resolved, a)
            self.assertEqual(script(rows[rows.index(task)+1])["id"], script(task)["onMiss"])
            picture = "phone" if promise == "calls" else "stitch"
            self.assertTrue(rows[1]["image"].endswith("/" + picture + ".webp"))
            self.assertNotIn("waking you up", json.dumps(rows))
