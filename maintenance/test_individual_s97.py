"""Olive can keep the painting. Kim can keep the arm."""
import json
import unittest

import check_story_translations as audit
from story_actions import sequence
from test_story_actions import accepted, lines, scene, script
from test_story_genres import after_reply, answer_key


class BadgeShop(unittest.TestCase):
    def test_two_smiles_explain_why_kim_can_switch_badges(self):
        audit.check_story("g_magic_badges")
        self.assertEqual(list(sequence("g_magic_badges")), ["choice", "words", "write", "search"])
        shop = scene("s97", 2)
        demo = shop["items"]
        self.assertIn("piano", demo[1]["name"])
        self.assertIn("pianist", demo[1]["name"])
        self.assertIn("painter badge to paint", demo[2]["name"])
        self.assertIn("smile", demo[2]["name"])
        self.assertIn("keep the painting", demo[4]["name"])
        self.assertEqual(accepted(demo[5]), {"the pianist badge please"})
        self.assertIn("ribbon", after_reply(demo, demo[5])["name"])
        wall = lines("s97", 5)
        self.assertIn("disappears", wall[2]["name"])
        self.assertIn("portrait", wall[3]["name"])
        self.assertEqual(wall[4]["image"], shop["bg"])
        self.assertIn("Both of you are smiling", wall[4]["name"])
        cue = wall[4]["optionalCardEffects"]["enter"]
        self.assertEqual((cue["target"], cue["type"]), ("item", "dissolve"))

    def test_ask_for_a_different_skill_in_her_own_words(self):
        build = lines("s97", 4)
        self.assertEqual(" ".join(script(build[4])["words"]), "Can I try the inventor badge?")
        self.assertIn("-or", build[5]["name"])
        arm = after_reply(build, build[4])
        self.assertIn("spare badges", arm["name"])
        wall = lines("s97", 5)
        prompt = wall[5]
        self.assertEqual(prompt["meta"], "sentenceCheck")
        self.assertEqual([lines("s97", 2)[5]["replyActor"], build[4]["replyActor"], prompt["replyActor"]],
                         ["Kim"] * 3)
        self.assertNotIn("words", script(prompt))
        self.assertIn("switch badges", wall[1]["name"])
        self.assertNotIn("climb", " ".join(r["name"].lower() for n in range(1, 6)
                                         for r in (lines("s97", n) if n < 5 else wall[:6])))
        self.assertEqual(script(prompt)["onMiss"], script(wall[6])["id"])
        self.assertEqual(script(prompt)["mistakes"]["hintAfter"], 2)
        for row in [wall[6], *wall[6]["translates"]]:
            self.assertIn("climb", row["name"])
            self.assertIn("painter", row["name"])
            self.assertNotIn("climber", row["name"])
        answers = accepted(prompt)
        self.assertEqual(len(answers), len(prompt["actions"]))
        for text in ["May I switch to the climber badge?", "Could I wear a climber badge?",
                     "Can I try on the climber badge?", "May I try the climber badge on, please?",
                     "Can I exchange the inventor badge for the climber badge?",
                     "Could I please try a climber badge?", "May I put the climber badge on?",
                     "Can you lend me a climber badge?", "Could I use the climber badge?",
                     "I'd like a climber badge.", "I would like the climber badge, please."]:
            self.assertIn(answer_key(text), answers)
        for text in ["Can I try the inventor badge?", "Can I have the climbing badge?",
                     "Can I have the climb badge?", "Can I try the piano badge?"]:
            self.assertNotIn(answer_key(text), answers)
        sleeve = after_reply(wall, prompt)
        self.assertTrue(sleeve["bg"].endswith("/sleeve.webp"))
        self.assertNotIn(sleeve["bg"], json.dumps(wall[:7]))
        self.assertEqual(sleeve["optionalCardEffects"]["enter"]["type"], "shine")
        for pinning in arm, sleeve:
            self.assertEqual(script(pinning)["audio"]["effect"], "click.mp3")

    def test_show_the_same_arm_before_the_search_and_keep_the_key_beyond_the_glass(self):
        end = lines("s97", 6)
        self.assertEqual(end[0]["bg"], lines("s97", 5)[-1]["bg"])
        self.assertIn("where Kim left it", end[0]["name"])
        self.assertNotIn("replyActor", end[1])
        step = script(end[1])
        board = step["search"]
        self.assertEqual(board["targets"], ["window", "key"])
        spots = board["spots"]
        width, height = board["width"], board["height"]
        self.assertEqual(sum(s["w"] * s["h"] for s in spots), width * height)
        for i, a in enumerate(spots):
            for axis, size, limit in [("x", "w", width), ("y", "h", height)]:
                self.assertTrue(0 <= a[axis] < a[axis] + a[size] <= limit)
            for b in spots[:i]:
                self.assertTrue(a["x"] + a["w"] <= b["x"] or b["x"] + b["w"] <= a["x"]
                                or a["y"] + a["h"] <= b["y"] or b["y"] + b["h"] <= a["y"])
        self.assertEqual({script(r)["id"] for r in end[2:6]}, set(step["onMiss"].values()))
        self.assertIn("glass", end[2]["name"])
        self.assertEqual(script(end[2])["id"], step["onMiss"]["key"])
        self.assertIn("fingers", end[3]["name"])
        self.assertEqual(script(end[3])["id"], step["onMiss"]["window"])

    def test_arm_extends_then_grips_the_key_before_the_ribbon_and_joke(self):
        end = lines("s97", 6)
        earlier = [scene("s97", n) for n in range(1, 6)]
        self.assertNotIn("06.webp", json.dumps(end))
        for n, bg, sound in [(6, "climb", "climb"), (7, "turn", "key"), (8, "gift", None)]:
            image = end[n]["bg"]
            self.assertTrue(image.endswith(f"/{bg}.webp"))
            self.assertNotIn(image, json.dumps([earlier, end[:n]]))
            self.assertTrue((audit.ROOT / image.lstrip("/")).is_file())
            if sound:
                self.assertEqual(script(end[n])["audio"]["effect"], sound + ".mp3")
        self.assertIn("climbs the wall", end[6]["name"])
        self.assertIn("turn the key", end[7]["name"])
        self.assertIn("handle", lines("s97", 3)[-1]["name"])
        self.assertIn("detective", end[-1]["name"])
        self.assertIn("handle", end[-1]["name"])


if __name__ == "__main__":
    unittest.main()
