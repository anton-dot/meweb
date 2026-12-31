"""The Great Escape. The machine counts prisoners, Bruno counts his friends."""
from itertools import combinations_with_replacement, permutations
import unittest

import check_story_translations as audit
from story_actions import sequence
from test_story_repairs import connected


KEY = "g_great_escape"


class GreatEscape(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.module = audit.read(f"module/{KEY}.json")
        cls.scenes = {n: audit.read("story/ge/dlg/" + a["rUrl"] + ".json")
                      for n, chapter in enumerate(cls.module["storyChapters"], 1)
                      for a in chapter["activities"]}
        cls.rows = {n: scene["items"] for n, scene in cls.scenes.items()}

    def test_map_journal_cast_and_resume(self):
        audit.check_story(KEY)
        self.assertEqual(self.module["minStoryEngine"], 5)
        self.assertEqual([len(rows) for rows in self.rows.values()],
                         [16, 14, 11, 12, 10, 11, 13, 10, 10, 13, 15, 34])
        features = set()
        for n, scene in self.scenes.items():
            self.assertEqual(scene["minStoryEngine"], 5)
            features.update(scene["requiredStoryFeatures"])
            self.assertIn("resume", scene["requiredStoryFeatures"])
            self.assertEqual("pipes" in scene["requiredStoryFeatures"], n == 12)
            actors = {a["id"]: a["isRight"] for a in scene["actors"]}
            images = [scene["bg"]] + [a["image"] for a in scene["actors"]]
            notes = []
            for row in scene["items"]:
                if row["actor"]:
                    self.assertIn(row["actor"], actors)
                if row["actions"]:
                    self.assertIn(row["replyActor"], actors)
                    if row["actor"]:
                        self.assertNotEqual(actors[row["actor"]], actors[row["replyActor"]])
                else:
                    self.assertNotIn("replyActor", row)
                for key in ("bg", "image"):
                    if key in row:
                        images.append(row[key])
                for note in row.get("story", {}).get("journal", []):
                    self.assertEqual(note["text"], row["name"])
                    notes.append(note["id"])
                effect = row.get("story", {}).get("audio", {}).get("effect")
                if effect:
                    self.assertGreater((audit.ROOT / "story/ge/audio" / effect).stat().st_size, 0)
            self.assertEqual(notes, [f"geClue{n}"])
            for image in images:
                self.assertGreater((audit.ROOT / image.lstrip("/")).stat().st_size, 0)
        self.assertEqual(features, set(self.module["requiredStoryFeatures"]))

    def test_evidence_and_agent(self):
        self.assertEqual(list(sequence(KEY)), ["choice", "words", "write", "choice",
                                               "words", "write", "pipes"])
        before = self.rows[2][6]["name"]
        self.assertIn("Warden", before)
        self.assertIn("little gear", before)
        log, task, retry = self.rows[7][:3]
        self.assertIn("little gear", log["name"])
        self.assertNotIn("Warden", log["name"] + task["name"])
        self.assertIn("stamp", retry["name"])
        correct, = [a for a in task["actions"] if a["isCorrect"]]
        self.assertIn("by the Warden", correct["name"])
        pumps = self.rows[6][2]
        answers = {a["name"] for a in pumps["actions"]}
        self.assertEqual(pumps["replyActor"], "Bruno")
        self.assertTrue({"Who stopped the pumps?", "Who turned them off?",
                         "Alice, who shut the pumps down?"} <= answers)
        self.assertFalse({"When did the pumps stop?", "Who started the pumps?"} & answers)
        self.assertTrue(self.rows[6][4]["name"].startswith("I did."))

    def test_transfer_from_the_cell_door_to_the_gate(self):
        guided = self.rows[10][7]
        self.assertIn("each side", guided["name"])
        self.assertEqual(" ".join(guided["story"]["words"]), "The door can be opened from the inside.")
        clue, order, retry, bruno = self.rows[12][:4]
        self.assertIn("only handle", clue["name"])
        self.assertIn("inside", clue["name"])
        self.assertEqual(order["replyActor"], "Jack")
        self.assertEqual(order["dialogType"], "Write")
        self.assertNotIn("words", order["story"])
        self.assertEqual(order["story"]["onMiss"], retry["story"]["id"])
        self.assertIn("I'll stay", bruno["name"])
        forms = {a["name"] for a in order["actions"]}
        self.assertEqual(len(forms), len(order["actions"]))
        self.assertTrue({"The gate must be shut from the inside.", "It has to be closed from inside.",
                         "This gate's got to be shut from inside."} <= forms)
        for answer in forms:
            self.assertIn("inside", answer)
            self.assertNotIn("outside", answer)
            self.assertNotIn(answer, clue["name"] + order["name"] + retry["name"])
            self.assertRegex(answer, r" be (closed|shut)\b")

    def test_one_shortest_route_for_the_postman_and_no_penalty(self):
        rows = self.rows[12]
        task, error, success = rows[14:17]
        rule = task["story"]
        self.assertEqual(task["actions"], [])
        self.assertEqual(rule["onMiss"], error["story"]["id"])
        self.assertEqual(error["actor"], "Mr. Buttons")
        self.assertIn("gap", error["name"])
        self.assertIn("connected", success["name"])
        self.assertEqual(success["story"]["audio"]["effect"], "click.mp3")
        self.assertEqual(rule["mistakes"]["kind"], "game")
        self.assertFalse(rule["mistakes"]["penalty"])
        board = rule["puzzle"]
        self.assertEqual(board["hint"], rule["mistakes"]["hint"])
        self.assertEqual(len(board["tiles"]), board["width"] * board["height"])
        self.assertFalse(connected(board, []))
        moves = [i for i, mask in enumerate(board["tiles"]) if mask and i not in board["walls"]]
        solutions = [seq for n in range(1, 5)
                     for seq in combinations_with_replacement(moves, n) if connected(board, seq)]
        self.assertEqual(solutions, [tuple(board["demo"])])
        for turns in permutations(board["demo"]):
            self.assertTrue(connected(board, turns))
        self.assertFalse(connected(board, board["demo"] + [board["end"]]))

    def test_brunos_count_and_the_two_silences(self):
        final = self.rows[12]
        self.assertIn("one short", final[17]["name"])
        self.assertIn("Count yourself", final[18]["name"])
        self.assertIn("number seven", final[22]["name"])
        self.assertEqual(final[23]["actor"], "Mr. Buttons")
        self.assertEqual(final[24]["name"], "Seven!")
        self.assertTrue(all(final[n]["actor"] == "Bruno" for n in (17, 22, 24)))
        self.assertIn("tomorrow", final[31]["name"])
        for n in (9, 12):
            cues = [r.get("story", {}).get("audio", {}) for r in self.rows[n]]
            self.assertEqual([c["music"] for c in cues if "music" in c], ["", self.module["apath"]])
        self.assertEqual(self.rows[11][13]["story"]["audio"]["effect"], "whistle.mp3")
        self.assertEqual(final[25]["story"]["audio"]["effect"], "lid.mp3")


if __name__ == "__main__":
    unittest.main()
