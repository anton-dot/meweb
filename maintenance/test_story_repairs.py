"""Physical consequences of the advice and timing in The City Below and Radio Midnight."""
import itertools
import unittest

import check_story_translations as audit
from story_actions import sequence
from test_story_actions import scene, lines, script, writing
from test_story_genres import after_reply


def connected(board, turns):
    """Follow joined outlets from S. The four low bits run clockwise from north."""
    tiles = board["tiles"].copy()
    width = board["width"]
    walls = set(board["walls"])
    for i in turns:
        if i in walls or tiles[i] in (0, 15):
            raise ValueError(f"Cannot turn tile {i}")
        tiles[i] = (tiles[i] << 1 & 15) | (tiles[i] >> 3)
    pending = [board["start"]]
    reached = set()
    while pending:
        index = pending.pop()
        if index in reached:
            continue
        reached.add(index)
        y, x = divmod(index, width)
        for outlet, dx, dy, inlet in [(1, 0, -1, 4), (2, 1, 0, 8), (4, 0, 1, 1), (8, -1, 0, 2)]:
            if not tiles[index] & outlet:
                continue
            if not (0 <= x + dx < width and 0 <= y + dy < board["height"]):
                return False
            other = index + dy * width + dx
            if other in walls or not tiles[other] & inlet:
                return False
            pending.append(other)
    return board["end"] in reached


class RepairScenes(unittest.TestCase):
    def test_stop_the_inflow_before_turning_the_pipes(self):
        self.assertEqual(list(sequence("g_city_below")), ["choice", "words", "talk", "write", "write", "pipes"])
        rows = lines("cb", 7)
        board, = (r for r in rows if "puzzle" in script(r))
        order, = (r for r in rows if r["dialogType"] == "Write")
        cutoff, = (r for r in rows if script(r).get("audio", {}).get("effect") == "cutoff.mp3")
        self.assertLess(rows.index(order), rows.index(cutoff))
        self.assertLess(rows.index(cutoff), rows.index(board))
        repaired = after_reply(rows, board)
        self.assertIn("opens the valve", repaired["name"])
        self.assertEqual(len({scene("cb", 7)["bg"], cutoff["image"], repaired["image"]}), 3)
        self.assertEqual(board["bg"], cutoff["image"])
        self.assertEqual(script(rows[rows.index(board) + 1])["id"], script(board)["onMiss"])
        self.assertIn("we should first close the valve", writing("cb", 7))
        self.assertIn("we should shut off the valve because the pumps can't keep up", writing("cb", 7))
        self.assertNotIn("we should turn the valve on", writing("cb", 7))

    def test_no_leaks_and_a_single_shortest_repair(self):
        puzzle, = (script(r)["puzzle"] for r in lines("cb", 7) if "puzzle" in script(r))
        self.assertEqual(len(puzzle["tiles"]), puzzle["width"] * puzzle["height"])
        self.assertTrue(connected(puzzle, puzzle["demo"]))
        self.assertFalse(connected(puzzle, []))
        # Test unordered turns including repeats. Different cells commute.
        movable = [i for i, tile in enumerate(puzzle["tiles"])
                   if i not in puzzle["walls"] and tile not in (0, 15)]
        solutions = [moves for n in range(1, 4)
                     for moves in itertools.combinations_with_replacement(movable, n)
                     if connected(puzzle, moves)]
        self.assertEqual(solutions, [(0, 2, 3)])
        for order in itertools.permutations(solutions[0]):
            self.assertTrue(connected(puzzle, order))
        self.assertFalse(connected(puzzle, [0, 2, 3, puzzle["end"]]))

    def test_midnight_and_the_two_different_intervals(self):
        self.assertEqual(list(sequence("g_radio_midnight")), ["choice", "words", "schedule", "talk", "write"])
        self.assertTrue(any("Two minutes later" in r["name"] for r in lines("rm", 2)))
        rows = lines("rm", 5)
        tap, = (r for r in rows if script(r).get("audio", {}).get("effect") == "sill.mp3")
        words, = (r for r in rows if "words" in script(r))
        board, = (r for r in rows if "puzzle" in script(r))
        self.assertIn("one tick", tap["name"])
        self.assertLess(rows.index(tap), rows.index(words))
        self.assertLess(rows.index(words), rows.index(board))
        self.assertIn("cracked", after_reply(rows, board)["name"])
        puzzle = script(board)["puzzle"]
        table, = puzzle["tables"]
        self.assertEqual(puzzle["subjects"], ["Pier clock", "First ring", "Second ring"])
        times = [table["options"][n] for n in table["answer"]]
        self.assertEqual(times, ["00:00:00", "00:02:00", "00:02:01"])
        self.assertEqual(puzzle["demo"], table["answer"])
        labels = audit.read("module/g_radio_midnight.json")["storyTranslations"]
        for name in puzzle["subjects"]:
            for key in [name, table["name"], name + " · " + table["name"]]:
                self.assertEqual(labels[key].keys(), audit.LANGS)
        self.assertEqual(script(rows[rows.index(board) + 1])["id"], script(board)["onMiss"])

    def test_repaired_bell_is_only_heard_after_the_live_instruction(self):
        cues = [(n, r, script(r)["audio"]["effect"]) for n in range(1, 9) for r in lines("rm", n)
                if script(r).get("audio", {}).get("effect")]
        self.assertEqual([(n, f) for n, _, f in cues],
                         [(2, "tick.mp3"), (3, "rewind.mp3"), (4, "harbor.mp3"),
                          (5, "sill.mp3"), (7, "ferry.mp3")])
        rows = lines("rm", 7)
        order, = (r for r in rows if r["dialogType"] == "Write")
        count = after_reply(rows, order)
        self.assertEqual(count["name"], "One, two, three.")
        self.assertLess(rows.index(count), rows.index(cues[-1][1]))
        self.assertIn("hal when i say three ring the bell twice", writing("rm", 7))
        self.assertIn("wait for three then ring the bell twice", writing("rm", 7))
        self.assertNotIn("ring the bell three times on two", writing("rm", 7))


if __name__ == "__main__":
    unittest.main()
