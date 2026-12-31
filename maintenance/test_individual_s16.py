"""The backs establish a pair before the front of the second painting changes."""
import json
import unittest

import check_story_translations as audit
from story_actions import sequence
from test_story_actions import accepted, lines, scene, script
from test_story_genres import after_reply, answer_key


KEY = "g_the_honest_thieves"


class HonestThieves(unittest.TestCase):
    def test_the_clue_needs_all_four_closeups(self):
        gallery = scene("s16", 4)
        rows = gallery["items"]
        puzzle, = (r for r in rows if "puzzle" in script(r))
        self.assertNotIn("replyActor", puzzle)
        self.assertEqual(len({a["image"] for a in gallery["actors"]}), 3)
        board = script(puzzle)["puzzle"]
        self.assertEqual((board["kind"], board["width"], board["height"]), ("jigsaw", 2, 2))
        module = audit.read(f"module/{KEY}.json")
        self.assertEqual(module["storyTranslations"][board["hint"]].keys(), audit.LANGS)
        self.assertEqual(script(puzzle)["mistakes"]["hint"], board["hint"])
        self.assertEqual(script(puzzle)["onMiss"], script(rows[rows.index(puzzle) + 1])["id"])
        goal = list(range(4))
        state = board["order"][:]
        self.assertEqual(sorted(state), goal)
        self.assertEqual(set(board["demo"]), set(goal))
        self.assertEqual(len(board["demo"]) % 2, 0)
        for i, j in zip(board["demo"][::2], board["demo"][1::2]):
            self.assertNotEqual(state, goal)
            state[i], state[j] = state[j], state[i]
        self.assertEqual(state, goal)
        before = [module["storyChapters"][3]["bgimg"], gallery["bg"], gallery["actors"],
                  rows[:rows.index(puzzle)]]
        self.assertNotIn(board["image"], json.dumps(before))
        self.assertEqual(after_reply(rows, puzzle)["image"], board["image"])
        self.assertIn("whole sun", after_reply(rows, puzzle)["name"])
        self.assertTrue(lines("s16", 5)[1]["bg"].endswith("/05.webp"))

    def test_the_tour_uses_new_roles_after_the_confession(self):
        self.assertEqual(list(sequence(KEY)), "choice decision words jigsaw write".split())
        self.assertEqual(script(lines("s16", 3)[-1])["audio"]["effect"], "door.mp3")
        rows = lines("s16", 6)
        ask, = (r for r in rows if r["actions"])
        self.assertEqual(ask["replyActor"], "Nell")
        self.assertIn(answer_key("First, I'll welcome the visitors. Then you tell the story."),
                      accepted(ask))
        self.assertNotIn(answer_key("First, you welcome them. Then I'll tell the story."),
                         accepted(ask))
        welcome = after_reply(rows, ask)
        self.assertEqual((welcome["actor"], rows[-1]["actor"]), ("Nell", "Wes"))
        self.assertEqual(script(welcome)["audio"]["effect"], "claps.mp3")

    def test_the_duplicate_and_the_lighthouse_wait_for_their_reveals(self):
        gallery = scene("s16", 2)
        replica = gallery["items"][2]["bg"]
        self.assertNotIn(replica, json.dumps([gallery["actors"], gallery["bg"],
                                              gallery["items"][:2]]))
        studio = scene("s16", 5)
        self.assertNotEqual(studio["bg"], studio["items"][1]["bg"])
        self.assertIn("dealer", studio["items"][3]["name"])
        plan, = (r for r in lines("s16", 6) if r["actions"])
        self.assertNotIn("welcome", plan["name"])
        self.assertNotIn("tell", plan["name"])
