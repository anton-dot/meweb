"""Player-facing checks for the first five stories in the individuality pass."""
import itertools
import unittest

import check_story_translations as audit
from story_actions import sequence
from test_story_actions import lines, script, accepted
from test_story_genres import after_reply


class FirstFive(unittest.TestCase):
    def test_sleeper_hears_the_clue_before_guessing_and_can_replay_it_on_a_miss(self):
        chapter = lines("s03", 5)
        clue, question, lid, guess, retry, found = chapter[:6]
        self.assertIn("clatter", clue["name"])
        self.assertIn("stairs", clue["name"])
        self.assertIn("brush", question["name"])
        self.assertIn("lid", lid["name"])
        sound = script(clue)["audio"]
        self.assertEqual(sound, script(retry)["audio"])
        self.assertGreaterEqual(sound["pauseMs"], 1750)
        self.assertTrue((audit.ROOT / "story/s03/audio" / sound["effect"]).is_file())
        self.assertEqual(script(guess)["onMiss"], script(retry)["id"])
        self.assertEqual(after_reply(chapter, guess), found)
        self.assertEqual(guess["replyActor"], "Mara")
        self.assertEqual(guess["meta"], "sentenceCheck")
        self.assertNotIn("condition", script(guess))
        self.assertFalse(script(guess)["mistakes"]["penalty"])
        for line in chapter[:4]:
            for text in [line["name"], *(t["name"] for t in line["translates"])]:
                self.assertNotRegex(text.lower(), r"\b(fall|fell|fallen|slip|slipped) out\b")
        answers = accepted(guess)
        self.assertTrue({"the brush might have fallen out", "maybe it fell out",
                         "it could have slipped out"} <= answers)
        self.assertTrue(answers.isdisjoint({"it fell out", "the brush fell out"}))

    def test_panels_have_a_valid_solution_without_disclosing_ownership(self):
        self.assertEqual(list(sequence("g_a_strip_of_indigo")), ["choice", "words", "jigsaw", "write"])
        chapter = lines("s49", 4)
        board, retry, reveal = chapter[-3:]
        self.assertIn("one from each stall", chapter[0]["name"])
        self.assertNotIn("replyActor", board)
        self.assertFalse(board["actions"])
        task = script(board)
        puzzle = task["puzzle"]
        self.assertEqual(task["mistakes"]["kind"], "game")
        self.assertFalse(task["mistakes"]["penalty"])
        self.assertEqual(task["onMiss"], script(retry)["id"])
        self.assertEqual(task["mistakes"]["hint"], puzzle["hint"])
        self.assertEqual(after_reply(chapter, board), reveal)
        self.assertIn("One tree", reveal["name"])
        self.assertEqual(reveal["bg"], "/story/s49/bg/05.webp")
        self.assertFalse(any(r.get("bg") == reveal["bg"] for r in chapter[:-1]))
        # PhotoBoard swaps pairs of zero-based positions. A single swap must not solve it.
        size = puzzle["width"] * puzzle["height"]
        goal = list(range(size))
        actual = puzzle["order"].copy()
        self.assertEqual(sorted(actual), goal)
        for i, j in itertools.combinations(goal, 2):
            other = actual.copy()
            other[i], other[j] = other[j], other[i]
            self.assertNotEqual(other, goal)
        moves = puzzle["demo"]
        self.assertEqual(len(moves), 4)
        for i, j in zip(moves[::2], moves[1::2]):
            self.assertIn(i, goal)
            self.assertIn(j, goal)
            actual[i], actual[j] = actual[j], actual[i]
        self.assertEqual(actual, goal)
        # The engine uses square cells and BoxFit.cover. A square source would lose the roots.
        picture = (audit.ROOT / puzzle["image"].lstrip("/")).read_bytes()
        self.assertEqual(picture[12:16], b"VP8 ")
        w = int.from_bytes(picture[26:28], "little") & 0x3fff
        h = int.from_bytes(picture[28:30], "little") & 0x3fff
        self.assertEqual(w * puzzle["height"], h * puzzle["width"])

    def test_the_player_still_needs_to_explain_whose_strip_it_is(self):
        chapter = lines("s49", 5)
        self.assertIn("roots", chapter[0]["name"])
        self.assertIn("trunk", chapter[1]["name"])
        reply, = (r for r in chapter if r.get("meta") == "sentenceCheck")
        self.assertEqual(reply["replyActor"], "Mira")
        self.assertNotIn("condition", script(reply))
        self.assertNotIn("three", reply["name"].lower())
        self.assertIn("it belongs to the three of you", accepted(reply))
        self.assertNotIn("it belongs to both of you", accepted(reply))
        self.assertIn("three needles", chapter[-1]["name"])
        self.assertIn("Three cups", lines("s49", 6)[-1]["name"])
