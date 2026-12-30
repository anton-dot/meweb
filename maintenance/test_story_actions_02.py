"""Player decisions, inspection and publication checks for the second group."""
import itertools
import json
import unittest

from test_story_actions import accepted, lines, script
from test_story_genres import after_reply, answer_key


class StoryActions02(unittest.TestCase):
    def branches(self, folder, chapter, actor, variable, join):
        rows = lines(folder, chapter)
        choice, = (r for r in rows if any("set" in script(a) for a in r["actions"]))
        self.assertEqual(choice["replyActor"], actor)
        labels = {script(r)["id"]: r for r in rows if "id" in script(r)}
        for option in choice["actions"]:
            self.assertTrue(option["isCorrect"])
            self.assertFalse(option["countsAsAnswer"])
            self.assertEqual(option["score"], 0)
            key = script(option)["next"]
            state = json.loads(json.dumps(script(option)["set"]))
            self.assertEqual(state, {variable: key})
            clue = labels[key]
            self.assertEqual(script(clue)["next"], join)
            self.assertLess(rows.index(clue), rows.index(labels[join]))
            yield option["name"], clue, state

    def ending(self, folder, state):
        shown = []
        for row in lines(folder, 8):
            rule = script(row).get("condition")
            if rule:
                self.assertIn(rule["operator"], ("==", "!="))
                equal = state.get(rule["variable"], "") == rule["value"]
                if equal != (rule["operator"] == "=="):
                    continue
            shown.append(row)
        return shown

    def test_tuesday_goes_to_one_reader_and_both_share_today(self):
        readers = []
        for name, clue, state in self.branches("bl", 5, "Milo", "blReader", "pages"):
            reader = state["blReader"]
            readers.append(reader)
            with self.subTest(reader=reader):
                luz = reader == "luz"
                self.assertIn("your turn" if luz else "barefoot", name)
                self.assertIn("Dad" if luz else "feet", clue["name"])
                end = " ".join(r["name"] for r in self.ending("bl", state))
                self.assertEqual("Dad was there" in end, luz)
                self.assertEqual("foot of the ladder" in end, luz)
                self.assertEqual("muddy footprints" in end, not luz)
                self.assertEqual("wipe my feet" in end, not luz)
                self.assertIn("I'll take today", end)
                self.assertIn("both our names", end)
        self.assertCountEqual(readers, ["luz", "milo"])

    def test_first_closeup_returns_after_eve_requests_permission(self):
        states = [{}]  # A save made before the lens choice uses the fly ending.
        for name, clue, state in self.branches("uc", 2, "Eve", "ucLens", "lens"):
            lens = state["ucLens"]
            self.assertIn(lens, name)
            self.assertEqual(clue["image"], f"/story/uc/bg/{lens}.webp")
            self.assertIn("fly" if lens == "eye" else "wood", clue["name"])
            states.append(state)
        self.assertCountEqual([s.get("ucLens") for s in states], [None, "wing", "eye"])
        for state in states:
            with self.subTest(state=state):
                rows = self.ending("uc", state)
                request, = (r for r in rows if r["dialogType"] == "Write")
                self.assertIn("leave out the location", after_reply(rows, request)["name"])
                wing = state.get("ucLens") == "wing"
                end = " ".join(r["name"] for r in rows[rows.index(request) + 1:])
                self.assertEqual("paint" in end, wing)
                self.assertEqual("glue" in end, wing)
                self.assertEqual("fly" in end, not wing)
                self.assertEqual("staring contest" in end, not wing)

    def retries(self, rows, task):
        targets = set(script(task)["onMiss"].values())
        start = rows.index(task) + 1
        reactions = rows[start:start + len(targets)]
        self.assertTrue(all(not r["actions"] for r in reactions))
        result = {script(r)["id"]: r["name"] for r in reactions}
        self.assertEqual(result.keys(), targets)
        return result, rows[start + len(targets)]

    def test_inspect_the_hallway_before_describing_the_damage(self):
        rows = lines("fa", 7)
        task, = (r for r in rows if "search" in script(r))
        self.assertNotIn("replyActor", task)
        search = script(task)["search"]
        self.assertEqual(search["targets"], ["scratch"])
        self.assertEqual((search["width"], search["height"]), (960, 640))
        self.assertEqual(rows[rows.index(task) - 1]["image"], search["image"])
        # Test both ends of the diagonal mark, the string and distractors.
        for x, y, expected in [(380, 421, "scratch"), (583, 336, "scratch"),
                               (785, 248, "scratch"), (65, 525, "string"),
                               (110, 250, "carton"), (855, 100, "pot")]:
            hits = [s["id"] for s in search["spots"]
                    if s["x"] <= x < s["x"] + s["w"] and s["y"] <= y < s["y"] + s["h"]]
            self.assertEqual(hits, [expected], (x, y))
        messages, reveal = self.retries(rows, task)
        retry = script(task)["onMiss"]
        self.assertIn("string", messages[retry["string"]])
        self.assertIn("wood", messages[retry["*"]])
        self.assertIn("fingernail", reveal["name"])
        report, = (r for r in rows if r["dialogType"] == "Write")
        self.assertLess(rows.index(reveal), rows.index(report))
        self.assertEqual(report["image"], search["image"])
        self.assertFalse(any("scratch" in r["name"].lower() for r in rows[:rows.index(report)]))
        self.assertIn("both copies", after_reply(rows, report)["name"])

    def test_photo_feedback_uses_first_mistake_in_all_eight_edits(self):
        rows = lines("uc", 7)
        task, = (r for r in rows if "puzzle" in script(r))
        puzzle = script(task)["puzzle"]
        self.assertEqual(puzzle["kind"], "sort")
        self.assertEqual(rows[rows.index(task) - 1]["image"], task["image"])
        messages, reveal = self.retries(rows, task)
        self.assertNotEqual(reveal["image"], task["image"])
        self.assertIn("reflection", reveal["name"])
        self.assertEqual([slot["name"] for slot in puzzle["slots"]],
                         ["Top half", "Bottom half", "GPS coordinates"])
        self.assertCountEqual(puzzle["options"], ["Keep", "Remove"])
        for top, bottom, gps in itertools.product(puzzle["options"], repeat=3):
            with self.subTest(top=top, bottom=bottom, gps=gps):
                miss = next((s["name"] for s, move in zip(puzzle["slots"], (top, bottom, gps))
                             if s["answer"] != move), None)
                if top == "Keep" and bottom == gps == "Remove":
                    self.assertIsNone(miss)
                else:
                    self.assertIsNotNone(miss)
                    clue = "bird" if top == "Remove" else "water" if bottom == "Keep" else "file"
                    self.assertIn(clue, messages[script(task)["onMiss"][miss]])

    def test_independent_replies_keep_the_deadline_damage_and_consent(self):
        for folder, chapter, actor, valid, invalid in [
            ("bl", 7, "Milo", ["Provided that you bring it back tomorrow, you can borrow my ladder.",
                               "You can borrow it provided you return it by tomorrow."],
             ["You can borrow it provided you return it today.", "Provided you return it tomorrow."]),
            ("fa", 7, "Nia", ["There's a scratch on the wooden hallway floor.",
                              "The hallway floor is scratched."],
             ["There's a stain on the hallway floor.", "I scratched the hallway floor."]),
            ("uc", 8, "Eve", ["Can I quote you about the chicks?",
                              "Do you mind if I quote you as saying there are three chicks?"],
             ["I will quote you about the chicks.", "Where are the chicks?"]),
        ]:
            with self.subTest(story=folder):
                prompt, = (r for r in lines(folder, chapter) if r["dialogType"] == "Write")
                self.assertEqual(prompt["replyActor"], actor)
                answers = accepted(prompt)
                for phrase in valid:
                    self.assertIn(answer_key(phrase), answers)
                for phrase in invalid:
                    self.assertNotIn(answer_key(phrase), answers)


if __name__ == "__main__":
    unittest.main()
