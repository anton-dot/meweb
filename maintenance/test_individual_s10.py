"""Pearl's two bargains and the contents of the chest."""
import json
import unittest

from test_story_actions import accepted, lines, scene, script
from test_story_genres import after_reply, answer_key


class PiratesContract(unittest.TestCase):
    def test_the_button_is_a_question_until_the_last_sunday(self):
        early = [r["name"].lower() for n in range(1, 6) for r in lines("s10", n)]
        self.assertIn("clause seven", " ".join(early))
        self.assertNotIn("stew", " ".join(early))
        count, = (r for r in lines("s10", 2) if "count?" in r["name"])
        self.assertTrue(count["image"].endswith("/chest.webp"))
        self.assertEqual(script(count)["audio"]["effect"], "coin.mp3")
        rows = lines("s10", 6)
        reveal, = (i for i, r in enumerate(rows) if "your button" in r["name"])
        self.assertTrue(rows[reveal]["image"].endswith("/button.webp"))
        self.assertIn("bowl", rows[reveal + 2]["name"])
        self.assertIn("Monday", rows[-1]["name"])

    def test_the_oars_change_hands_only_on_agreement(self):
        boat = scene("s10", 5)
        rows = boat["items"]
        offer, = (r for r in rows if r["dialogType"] == "Write")
        self.assertEqual(offer["replyActor"], "Pearl")
        self.assertIn(answer_key("I'll row, provided you take the wheel."), accepted(offer))
        self.assertNotIn(answer_key("You'll row, provided I take the wheel."), accepted(offer))
        deal = after_reply(rows, offer)
        self.assertTrue(boat["bg"].endswith("/kip.webp"))
        self.assertTrue(deal["bg"].endswith("/pearl.webp"))
        self.assertNotIn(deal["bg"], json.dumps([boat["actors"], rows[:rows.index(deal)]]))
        self.assertIn("Kip takes the wheel", lines("s10", 6)[0]["name"])
