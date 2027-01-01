"""A drawing becomes a bridge. Follow the ink, not the dry path."""
import json
import unittest

import check_story_translations as audit
from test_story_actions import lines, script, accepted, scene
from test_story_genres import answer_key, after_reply


class River(unittest.TestCase):
    def test_the_walker_and_the_petal_before_the_ferry(self):
        audit.check_story("g_dragon_in_the_margins")
        for n in range(1, 7):
            cast = {a["id"]: a["image"] for a in scene("s42", n)["actors"]}
            self.assertTrue(all(path == "/story/s42/img/" + key.lower() + ".webp"
                                for key, path in cast.items()))
        first = lines("s42", 1)
        self.assertIn("walking", first[5]["name"])
        self.assertTrue(first[5]["image"].endswith("/drawn.webp"))
        self.assertEqual(first[5]["optionalCardEffects"]["enter"]["type"], "ink")
        self.assertEqual(first[5]["image"], lines("s42", 6)[1]["image"])
        ferry = lines("s42", 3)
        self.assertNotIn("/flower.webp", json.dumps(ferry[:6]))
        self.assertTrue(ferry[6]["image"].endswith("/flower.webp"))
        self.assertIn("dry grass", ferry[6]["name"])

    def test_what_the_dragon_can_see(self):
        tree = lines("s42", 2)
        first, = (r for r in tree if r["actions"])
        self.assertTrue(first["image"].endswith("/tree.webp"))
        self.assertEqual(first["image"], tree[tree.index(first)+1]["image"])
        self.assertNotIn("left", " ".join(r["name"] for r in tree[:tree.index(first)]))
        self.assertEqual(accepted(first), {answer_key("Turn left at the tree.")})
        self.assertIn("my gate", after_reply(tree, first)["name"])
        drop = tree[-1]["image"]
        self.assertTrue(drop.endswith("/blue-drop.webp"))
        self.assertEqual(drop, lines("s42", 3)[-1]["image"])
        self.assertEqual(drop, lines("s42", 6)[2]["image"])
        draft, = (r for r in lines("s42", 4) if r["actions"])
        self.assertTrue(draft["image"].endswith("/dock.webp"))
        river = lines("s42", 5)
        prompt, = (r for r in river if r["actions"])
        self.assertEqual(prompt["image"], river[river.index(prompt)+1]["image"])
        self.assertNotIn(answer_key("Follow the yellow line. Stop at the dock."), accepted(prompt))
        self.assertIn(answer_key("Follow the blue line. Stop where it splits in two."), accepted(prompt))
