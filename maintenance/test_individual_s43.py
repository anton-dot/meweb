"""The same bridge at different times and an unexpected encore."""
import json
import unittest

import check_story_translations as audit
from test_story_actions import lines, script, accepted, scene
from test_story_genres import answer_key, after_reply


class OldDoor(unittest.TestCase):
    def test_two_sisters_one_door(self):
        audit.check_story("g_key_in_the_wooden_fish")
        for i in range(2, 6):
            actors = {a["id"]: a["image"] for a in scene("s43", i)["actors"]}
            self.assertNotEqual(actors["Mai"], actors["Hoa"])
            self.assertTrue(actors["Linh"].endswith("/linh.webp"))
        key = lines("s43", 3)
        task, = (r for r in key if r["actions"])
        old = after_reply(key, task)
        self.assertTrue(old["image"].endswith("/home.webp"))
        self.assertTrue(key[-2]["image"].endswith("/empty.webp"))
        self.assertEqual(key[-2]["optionalCardEffects"]["enter"]["type"], "dissolve")
        where = lines("s43", 4)
        self.assertEqual(where[0]["image"], key[-2]["image"])
        self.assertEqual(where[1]["image"], old["image"])
        self.assertEqual(key[1]["image"], where[3]["image"])
        prompt, = (r for r in where if r["actions"])
        self.assertEqual(prompt["replyActor"], "Linh")
        self.assertEqual(after_reply(where, prompt)["image"], old["image"])
        self.assertIn(answer_key("Where did the door use to be?"), accepted(prompt))
        self.assertNotIn(answer_key("Where is the door now?"), accepted(prompt))

    def test_the_sisters_carved_the_surprise(self):
        market = lines("s43", 5)
        board, = (r for r in market if script(r).get("search"))
        start = market.index(board)
        for r in market[start+1:start+4]:
            self.assertEqual(r["image"], script(board)["search"]["image"])
        self.assertEqual(market[-1]["actor"], "Mai")
        self.assertIn("shutters", market[-1]["name"])
        self.assertIn("hasn't seen", market[-1]["name"])
        final = lines("s43", 6)
        self.assertTrue(final[5]["image"].endswith("/surprise.webp"))
        self.assertNotIn("/surprise.webp", json.dumps(final[:5]))
        self.assertIn("drop your key", final[-1]["name"])
