"""Mission Mars. Reconnect the heater before predicting battery life."""
from itertools import combinations, permutations, product
import unittest

import check_story_translations as audit
from story_actions import sequence
from test_story_actions import lines, scene, accepted, script
from test_story_genres import after_reply

KEY = "g_mission_mars"


def lit(board, links):
    """NetworkBoard powers everything reachable from node 0, including faults."""
    live = {0}
    for _ in range(len(links)):
        for a, b in links:
            if a in live or b in live:
                live.update((a, b))
    return live.issuperset(board["lamps"]) and live.isdisjoint(board["avoid"])


def connect(board, taps):
    """Grid taps select two contacts. Repeating a pair removes its wire."""
    links = set()
    available = {tuple(sorted(pair)) for pair in board["edges"]}
    for a, b in zip(taps[::2], taps[1::2]):
        edge = tuple(sorted((board["nodes"].index(a), board["nodes"].index(b))))
        if edge not in available:
            raise ValueError(edge)
        if edge in links:
            links.remove(edge)
        elif len(links) < board["limit"]:
            links.add(edge)
        else:
            raise ValueError("No more wires")
    return lit(board, links)


class MissionMars(unittest.TestCase):
    def test_evidence_precedes_the_repair(self):
        audit.check_story(KEY)
        self.assertEqual(list(sequence(KEY)), "sequence choice words decision circuit write write".split())
        game = audit.read("module/" + KEY + ".json")
        self.assertEqual(game["minStoryEngine"], 5)
        self.assertIn("circuit", game["requiredStoryFeatures"])
        for n in range(1, 9):
            data = scene("mm", n)
            self.assertIn("resume", data["requiredStoryFeatures"])
            self.assertEqual("circuit" in data["requiredStoryFeatures"], n == 6)
            images = {a["id"]: a["image"] for a in data["actors"]}
            for path in images.values():
                self.assertTrue((audit.ROOT / path.lstrip("/")).is_file())
            if n < 5:
                self.assertNotIn("/story/mm/bg/05.webp", images.values())
            for row in data["items"]:
                if row["actions"]:
                    self.assertIn(row["replyActor"], images)
        tank = lines("mm", 2)
        task, retry, forecast = tank[2:5]
        self.assertFalse(task["actions"])
        self.assertNotIn("replyActor", task)
        board = script(task)["puzzle"]
        self.assertEqual(board["kind"], "sequence")
        self.assertEqual(board["clues"], ["10:00 a.m. — 3 gallons. 10:30 a.m. — 2 gallons."])
        self.assertNotIn("11:30", task["name"])
        self.assertEqual(script(task)["onMiss"], script(retry)["id"])
        self.assertEqual(script(task)["mistakes"]["hint"], board["hint"])
        self.assertFalse(script(task)["mistakes"]["penalty"])
        self.assertIs(after_reply(tank, task), forecast)
        self.assertIn("11:30", forecast["name"])
        self.assertEqual(board["demo"], [board["answer"]])
        self.assertEqual(len(set(board["options"])), 3)
        # ClueBoard lets the player change a selection. Only the last index counts.
        for index, option in enumerate(board["options"]):
            h, m = map(int, option.split()[0].split(":"))
            remaining = 2 - (60 * (h - 10) + m - 30) / 30
            self.assertEqual(remaining == 0, index == board["answer"])
        for label in [*board["options"], *board["clues"], board["hint"]]:
            self.assertEqual(set(game["storyTranslations"][label]), audit.LANGS)
        self.assertIn("drip is too slow", next(iter(accepted(lines("mm", 3)[3]))))
        report = lines("mm", 4)[0]
        model = " ".join(script(report)["words"])
        self.assertEqual(model, "If we reopen the valve, we'll run out of water in an hour.")
        self.assertEqual(report["actions"][0]["name"], model)
        self.assertEqual(script(report)["mistakes"]["hint"], "✓ " + model)
        self.assertEqual(lines("mm", 5)[0]["optionalCardEffects"]["enter"]["type"], "frost")

    def test_both_investigations_lead_to_the_same_heater(self):
        rows = lines("mm", 6)
        board, = (r for r in rows if "puzzle" in script(r))
        self.assertNotIn("replyActor", board)
        self.assertFalse(board["actions"])
        self.assertFalse(script(board).get("condition"))
        self.assertIn("backup heater", rows[rows.index(board)-1]["name"])
        step = script(board)
        self.assertEqual(step["mistakes"]["kind"], "game")
        self.assertFalse(step["mistakes"]["penalty"])
        self.assertEqual(step["mistakes"]["hintAfter"], 2)
        self.assertEqual(step["mistakes"]["hint"], step["puzzle"]["hint"])
        retry = rows[rows.index(board)+1]
        self.assertEqual(script(retry)["id"], step["onMiss"])
        self.assertIn("×", retry["name"])
        success = after_reply(rows, board)
        self.assertIn("dripping", success["name"])
        self.assertEqual(success["optionalCardEffects"]["enter"]["type"], "glow")
        for branch in ("log", "vent"):
            route = [r for r in rows if script(r).get("condition", {}).get("value", branch) == branch]
            self.assertLess(route.index(board), route.index(success))
            self.assertEqual(sum("1:17" in r["name"] for r in route), int(branch == "vent"))

    def test_one_safe_path_in_any_order_with_a_reversible_wrong_wire(self):
        puzzle, = (script(r)["puzzle"] for r in lines("mm", 6) if "puzzle" in script(r))
        self.assertEqual((puzzle["width"], puzzle["height"], puzzle["limit"]), (3, 2, 3))
        self.assertEqual(puzzle["nodes"], list(range(6)))
        self.assertEqual(puzzle["lamps"], [5])
        self.assertEqual(puzzle["avoid"], [1])
        self.assertFalse(lit(puzzle, []))
        self.assertEqual(len(puzzle["demo"]), 6)
        self.assertTrue(connect(puzzle, puzzle["demo"]))
        self.assertFalse(connect(puzzle, [0, 1, 1, 2, 2, 5]))
        self.assertTrue(connect(puzzle, [0, 1, 1, 0] + puzzle["demo"]))
        solutions = [s for n in range(4) for s in combinations(puzzle["edges"], n)
                     if lit(puzzle, s)]
        self.assertEqual(len(solutions), 1)
        for edges in permutations(solutions[0]):
            for order in product((1, -1), repeat=3):
                self.assertTrue(connect(puzzle, [i for pair, step in zip(edges, order)
                                                 for i in pair[::step]]))

    def test_the_cord_gives_the_forecast_a_deadline(self):
        rows = lines("mm", 7)
        status, deadline = (r for r in rows if r["dialogType"] == "Write")
        for prompt in (status, deadline):
            self.assertEqual(prompt["replyActor"], "Mina")
            self.assertEqual(len(accepted(prompt)), len(prompt["actions"]))
            self.assertNotIn("words", script(prompt))
        self.assertIn("the battery is draining", accepted(status))
        self.assertIn("inch short", after_reply(rows, status)["name"])
        self.assertIn("freeze up again", rows[rows.index(deadline)-1]["name"])
        self.assertIn("11:00 a.m. — 30%. 11:10 a.m. — 10%.", deadline["name"])
        for r in rows[:rows.index(deadline)+1]:
            for label in [r, *r["translates"]]:
                self.assertNotRegex(label["name"].lower(), r"five|5")
        self.assertIn("the battery has about five minutes left", accepted(deadline))
        self.assertIn("it should last another five minutes", accepted(deadline))
        self.assertIn("at this rate we've only got 5 minutes left", accepted(deadline))
        self.assertNotIn("it will last ten minutes", accepted(deadline))
        self.assertIn("workbench", after_reply(rows, deadline)["name"])
        self.assertIn("station", rows[17]["name"])
        self.assertIn("first drop", rows[-1]["name"])
        self.assertEqual(lines("mm", 8)[-1]["name"], "The first crunch on Mars.")
