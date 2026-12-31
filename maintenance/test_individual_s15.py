"""Underwater photography. Different positions give different views."""
import unittest

from test_story_actions import accepted, lines, script
from test_story_genres import after_reply, answer_key


class BelowZero(unittest.TestCase):
    def test_beside_and_above_produce_different_photos(self):
        tower = lines("s15", 3)
        ask, = (r for r in tower if r["actions"])
        self.assertEqual(accepted(ask), {answer_key("I'll hover beside the tower.")})
        retry = tower[tower.index(ask) + 1]
        self.assertEqual(script(ask)["onMiss"], script(retry)["id"])
        self.assertTrue(retry["image"].endswith("/spire.webp"))
        self.assertNotIn("effect", script(retry).get("audio", {}))
        bell = after_reply(tower, ask)
        self.assertTrue(bell["image"].endswith("/bell.webp"))
        trees = lines("s15", 4)
        request, = (r for r in trees if r["actions"])
        self.assertEqual(" ".join(script(request)["words"]), "I'll hover over the big stump.")
        rings = after_reply(trees, request)
        self.assertTrue(rings["image"].endswith("/rings.webp"))
        self.assertIn("birthday", rings["name"])
        for photo in [bell, rings, lines("s15", 6)[-2]]:
            self.assertEqual(script(photo)["audio"]["effect"], "click.mp3")

    def test_last_shot_requires_instructions_from_the_photographer(self):
        final = lines("s15", 6)
        ask, = (r for r in final if r["actions"])
        self.assertEqual(ask["replyActor"], "Tao")
        for text in [ask["name"], *(t["name"] for t in ask["translates"])]:
            for key in ["street", "hover", "school"]:
                self.assertIn(key, text)
        self.assertNotIn("above", ask["name"].lower())
        self.assertIn(answer_key("Follow the street and hover over the school."), accepted(ask))
        self.assertTrue(all("beside" not in a for a in accepted(ask)))
        self.assertTrue(after_reply(final, ask)["image"].endswith("/06.webp"))

    def test_the_town_is_seen_only_after_passing_the_ridge(self):
        from test_story_actions import scene
        ridge = scene("s15", 2)
        town = ridge["items"][2]["bg"]
        self.assertNotEqual(ridge["bg"], town)
        self.assertIn("chimneys", ridge["items"][2]["name"])
        self.assertNotIn(town, {a["image"] for a in ridge["actors"]})
