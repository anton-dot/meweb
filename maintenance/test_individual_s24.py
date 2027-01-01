"""The Trial of Humanity. Separate inference from evidence and enforce the ruling."""
import itertools
import json
import unittest

import check_story_translations as audit
from story_actions import sequence
from test_story_actions import accepted, lines, scene, script
from test_story_genres import after_reply, answer_key


KEY = "g_the_trial_of_humanity"


def closed(board, taps):
    """MachineBoard switches flip the tapped cell and its orthogonal neighbors."""
    width = board["width"]
    cells = range(width * board["height"])
    result = set(board["on"])
    for i in taps:
        if i not in cells:
            raise ValueError(i)
        result.symmetric_difference_update(
            j for j in cells if abs(i // width - j // width) + abs(i % width - j % width) <= 1)
    return result


class Trial(unittest.TestCase):
    def test_the_mark_and_the_first_witness(self):
        audit.check_story(KEY)
        self.assertEqual(list(sequence(KEY)), "choice words sort write switches".split())
        opening = lines("s24", 1)
        self.assertEqual(opening[-2]["image"], lines("s24", 6)[1]["image"])
        self.assertTrue(opening[-2]["image"].endswith("/spill.webp"))
        self.assertIn("Granted", opening[-1]["name"])
        net = lines("s24", 2)
        self.assertEqual(net[1]["image"], net[3]["image"])
        self.assertTrue(net[1]["image"].endswith("/mark.webp"))
        photo = lines("s24", 3)[0]["image"]
        self.assertTrue(photo.endswith("/03.webp"))
        game = audit.read(f"module/{KEY}.json")
        for n, chapter in enumerate(game["storyChapters"], 1):
            data = scene("s24", n)
            self.assertNotIn(photo, [a["image"] for a in data["actors"]])
            self.assertNotEqual(chapter["bgimg"], photo)
            self.assertEqual(chapter["bgimg"], data["bg"])
        anxious = lines("s24", 3)[-2]
        proud = lines("s24", 6)[-1]
        self.assertTrue(anxious["image"].endswith("/seal.webp"))
        self.assertTrue(proud["image"].endswith("/fee.webp"))
        self.assertEqual(script(proud)["audio"]["effect"], "bill.mp3")
        self.assertEqual(proud["optionalCardEffects"]["enter"]["type"], "pageTurn")

    def test_the_survey_before_the_objection(self):
        rows = lines("s24", 5)
        task, = (r for r in rows if r["dialogType"] == "Write")
        self.assertEqual(task["replyActor"], "Corvin")
        self.assertNotIn("words", script(task))
        self.assertIn("seawall", rows[rows.index(task) - 1]["name"])
        self.assertIn("survey", task["name"])
        self.assertTrue(rows[1]["image"].endswith("/turn.webp"))
        self.assertEqual(rows[1]["image"], rows[2]["image"])
        self.assertNotIn("don't own", task["name"])
        variants = accepted(task)
        self.assertEqual(len(variants), len(task["actions"]))
        for text in ["Although they own the hotels, they don't own the beach.",
                     "Even though the hotels are theirs, the beach isn't theirs.",
                     "The survey shows they own the hotels, but not the beach.",
                     "Their survey shows the hotels are theirs, but the beach isn't theirs.",
                     "I concede they own the hotels, but they don't own the beach.",
                     "Just because they own the hotels doesn't mean they own the beach.",
                     "The hotels belong to them. The beach doesn't."]:
            self.assertIn(answer_key(text), variants)
        for text in ["The hotels and the beach belong to them.",
                     "The beach belongs to them, but the hotels don't.",
                     "They don't own the beach.", "They own the hotels."]:
            self.assertNotIn(answer_key(text), variants)
        self.assertIn("blackout", after_reply(rows, task)["name"])

    def test_the_order_precedes_the_controls(self):
        chapter = scene("s24", 5)
        self.assertIn("switches", chapter["requiredStoryFeatures"])
        rows = chapter["items"]
        task, = (r for r in rows if script(r).get("puzzle"))
        i = rows.index(task)
        self.assertEqual(script(rows[i-3])["audio"]["effect"], "gavel.mp3")
        self.assertIn("Keep the beach dark", rows[i-2]["name"])
        self.assertEqual(rows[i-1]["actor"], "Ruth")
        self.assertTrue(rows[i-1]["image"].endswith("/shutters.webp"))
        self.assertNotIn("replyActor", task)
        for name in [task["name"], *(x["name"] for x in task["translates"])]:
            self.assertIn("○", name)
            self.assertIn("●", name)
        step = script(task)
        self.assertEqual(script(rows[i+1])["id"], step["onMiss"])
        self.assertEqual(rows[i+1]["actor"], "Corvin")
        self.assertEqual(step["mistakes"]["hint"], step["puzzle"]["hint"])
        self.assertEqual(step["mistakes"]["hintAfter"], 2)
        self.assertFalse(step["mistakes"]["penalty"])
        turn = after_reply(rows, task)
        self.assertEqual(turn, rows[-1])
        self.assertNotIn(turn["image"], json.dumps(rows[:-1]))
        self.assertTrue(turn["image"].endswith("/dark.webp"))
        self.assertEqual(script(turn)["audio"]["effect"], "surf.mp3")

    def test_all_switch_patterns_and_undo(self):
        board, = (script(r)["puzzle"] for r in lines("s24", 5) if "puzzle" in script(r))
        self.assertEqual(board["kind"], "switches")
        self.assertEqual((board["width"], board["height"], board["on"]), (3, 2, []))
        self.assertFalse(board.get("walls"))
        solutions = []
        for k in range(7):
            for taps in itertools.combinations(range(6), k):
                if len(closed(board, taps)) == 6:
                    solutions.append(taps)
                for i in range(6):
                    self.assertEqual(closed(board, taps + (i, i)), closed(board, taps))
        self.assertEqual(solutions, [(0, 5), (2, 3), (0, 1, 3, 4), (1, 2, 4, 5)])
        self.assertIn(tuple(board["demo"]), solutions[:2])
