"""Check what Iris can actually see, infer and say in The Last Human."""
import json
import unittest

import check_story_translations as audit
from test_story_actions import accepted, after_reply, answer_key, lines, scene, script


class LastHumanFamily(unittest.TestCase):
    def test_one_place_saved_for_forty_years(self):
        opening = lines("s35", 1)
        self.assertTrue(opening[1]["image"].endswith("/two.webp"))
        self.assertIn("save her a seat", opening[3]["name"])
        self.assertIn("six", opening[3]["name"])
        # The robot's portrait used to show the boat before the discovery.
        self.assertNotIn("/02.webp", json.dumps(scene("s35", 1)))
        for chapter in range(1, 7):
            cast = scene("s35", chapter)["actors"]
            self.assertEqual({a["id"]: a["image"] for a in cast}, {
                "Iris": "/story/s35/img/iris.webp", "Rune": "/story/s35/img/rune.webp"})
        self.assertIn("six", lines("s35", 4)[1]["name"])
        final = lines("s35", 6)[-1]
        self.assertIn("two old ones", final["name"])
        self.assertIn("a chair for him", final["name"])
        self.assertEqual(script(final)["audio"]["effect"], script(opening[1])["audio"]["effect"])

    def test_the_knot_returns_before_the_family_hypothesis(self):
        boat, prints, visitors = (lines("s35", n) for n in (2, 3, 5))
        choice, build, write = (next(r for r in ch if r["actions"]) for ch in (boat, prints, visitors))
        self.assertIn("blue cord", boat[2]["name"])
        self.assertTrue(boat[2]["image"].endswith("/knot.webp"))
        self.assertIn("backward", boat[3]["name"])
        self.assertIn("might", after_reply(boat, choice)["name"])
        self.assertIn("size", after_reply(prints, build)["name"])
        wrist, deduction = visitors[visitors.index(write)-2:visitors.index(write)]
        self.assertTrue(wrist["image"].endswith("/cord.webp"))
        self.assertIn("blue cord", wrist["name"])
        self.assertIn("knot", deduction["name"])
        self.assertIn("signed", deduction["name"])
        for chapter, prompt in ((boat, choice), (prints, build), (visitors, write)):
            retry = chapter[chapter.index(prompt)+1]
            self.assertEqual(script(prompt)["onMiss"], script(retry)["id"])
            self.assertFalse(script(prompt)["mistakes"]["penalty"])
            self.assertNotEqual(retry, after_reply(chapter, prompt))
            self.assertEqual(prompt["replyActor"], "Iris")
        self.assertNotIn("words", script(write))
        for form in ("if", "might", "granddaughter"):
            self.assertTrue(all(form in t["name"] for t in write["translates"]))
        answers = accepted(write)
        for phrase in ("The little girl might be my granddaughter if she's my daughter.",
                       "If she is my daughter, then that girl might be my granddaughter.",
                       "That little girl might be my granddaughter if this woman is my daughter."):
            self.assertIn(answer_key(phrase), answers)
        for phrase in ("If she's my daughter, the girl must be my granddaughter.",
                       "If she's my granddaughter, the girl might be my daughter."):
            self.assertNotIn(answer_key(phrase), answers)

    def test_saved_signals_change_the_child_but_both_explain_the_lost_years(self):
        crossing = lines("s35", 4)
        swept, = (r for r in crossing if "miles out to sea" in r["name"])
        self.assertTrue(swept["image"].endswith("/dome.webp"))
        choice, = (r for r in crossing if r["actions"])
        self.assertLess(crossing.index(swept), crossing.index(choice))
        responses = {"knock": "ripple", "beam": "glow"}
        for action in [*choice["actions"], None]:
            with self.subTest(action=action and action["name"]):
                state = json.loads(json.dumps(script(action)["set"])) if action else {}
                branch = state.get("s35Signal")
                seen = []
                for row in lines("s35", 6):
                    rule = script(row).get("condition")
                    if not rule or state.get(rule["variable"]) == rule["value"]:
                        seen.append(row)
                dock, = (r for r in seen if "old dock" in r["name"])
                self.assertIn("Yesterday we saw your light", dock["name"])
                callbacks = [r for r in seen if "condition" in script(r)]
                self.assertEqual(len(callbacks), int(bool(action)))
                if action:
                    cue, = callbacks
                    self.assertLess(seen.index(dock), seen.index(cue))
                    self.assertTrue(cue["image"].endswith(f"/{branch}.webp"))
                    self.assertEqual(cue["optionalCardEffects"]["enter"]["type"], responses[branch])
                self.assertTrue(seen[-1]["image"].endswith("/table.webp"))

    def test_new_assets_and_translations(self):
        audit.check_story("g_the_last_human")
        for n in range(1, 7):
            for r in lines("s35", n):
                for node in [r, *r["actions"]]:
                    self.assertCountEqual([t["lang"] for t in node["translates"]], audit.REQUIRED)
                if r.get("image"):
                    self.assertTrue((audit.ROOT / r["image"].lstrip("/")).is_file())


if __name__ == "__main__":
    unittest.main()
