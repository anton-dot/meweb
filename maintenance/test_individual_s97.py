"""Olive can keep the painting. Kim can keep the arm."""
import itertools
import json
import unittest

import check_story_translations as audit
from story_actions import sequence
from test_story_actions import accepted, lines, scene, script
from test_story_genres import after_reply, answer_key


class BadgeShop(unittest.TestCase):
    def test_two_smiles_explain_why_kim_can_switch_badges(self):
        audit.check_story("g_magic_badges")
        self.assertEqual(list(sequence("g_magic_badges")), ["choice", "compounds", "words", "write", "search"])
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

    def test_fix_the_drawer_before_using_the_spare_badges(self):
        chapter = scene("s97", 3)
        self.assertTrue({"compounds", "hints", "mistakes", "reactions"} <= set(chapter["requiredStoryFeatures"]))
        rows = chapter["items"]
        row, = (r for r in rows if "puzzle" in script(r))
        self.assertEqual(row["dialogType"], "Normal")
        self.assertFalse(row["actions"])
        self.assertNotIn("replyActor", row)
        step = script(row)
        self.assertEqual(step["onMiss"], script(rows[rows.index(row) + 1])["id"])
        puzzle = step["puzzle"]
        self.assertEqual(puzzle["kind"], "compounds")
        table, = puzzle["tables"]
        self.assertNotIn("allowed", table)
        stems, suffixes = puzzle["subjects"], table["options"]
        self.assertEqual(len(set(stems)), 3)
        self.assertEqual(len(set(suffixes)), 3)
        target = ["pianist", "painter", "magician"]
        before = json.dumps(rows[:rows.index(row) + 1], ensure_ascii=False).lower()
        self.assertTrue(all(job not in before for job in [*target, "inventor", "climber"]))
        for clue in ("piano", "paintbrush", "rabbit"):
            self.assertIn(clue, before)
        policy = step["mistakes"]
        self.assertFalse(policy["penalty"])
        self.assertEqual((policy["limit"], policy["hintAfter"], policy["simplifyAfter"]), (0, 2, 3))
        self.assertEqual(policy["hint"], puzzle["hint"])
        labels = audit.read("module/g_magic_badges.json")["storyTranslations"]
        for label in [puzzle["hint"], table["name"]]:
            self.assertEqual(set(labels[label]), audit.LANGS)
        # One MatchBoard table. A used ending moves to the new row, tapping
        # it a second time clears it. Focus jumps to the first empty slot.
        def play(moves):
            slots = [None] * len(stems)
            focus = 0
            for button in moves:
                if isinstance(button, str):
                    self.assertIn(button, ("r0.0", "r0.1", "r0.2"))
                    focus = int(button.split(".")[1])
                    continue
                self.assertIn(button, range(len(suffixes)))
                old = slots.index(button) if button in slots else None
                if old is not None:
                    slots[old] = None
                slots[focus] = None if old == focus else button
                if None in slots:
                    focus = slots.index(None)
            return slots

        demo = puzzle["demo"]
        self.assertEqual(len(demo), 3)
        for n in range(len(demo)):
            self.assertIn(None, play(demo[:n]))
        self.assertEqual(play(demo), table["answer"])
        solutions = []
        for route in itertools.permutations(range(3)):
            slots = play(route)
            words = [s + suffixes[n] for s, n in zip(stems, slots)]
            self.assertEqual(slots == table["answer"], words == target)
            if words == target:
                solutions.append(route)
        self.assertEqual(solutions, [tuple(demo)])
        self.assertEqual(play([demo[0], demo[0]]), [None, demo[0], None])
        self.assertEqual(play(["r0.1", demo[1], demo[0], demo[2]]), table["answer"])
        self.assertEqual(play([demo[1], demo[0], demo[2], "r0.0", demo[0], demo[1]]), table["answer"])
        opened = after_reply(rows, row)
        self.assertIn("spare badges", opened["name"])
        self.assertEqual(script(opened)["audio"]["effect"], "click.mp3")
        self.assertTrue(any("magician" in r["name"] for r in rows[rows.index(opened) + 1:]))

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
