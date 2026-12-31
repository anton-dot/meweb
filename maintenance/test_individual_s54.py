"""A fruit paid for four times, a blocked gate and one last star."""
import json
import unittest

import check_story_translations as audit
from story_actions import sequence
from test_story_actions import accepted, lines, scene, script
from test_story_genres import after_reply, answer_key


KEY = "g_bird_that_paid_too_much"


class TheLastStar(unittest.TestCase):
    def test_the_bird_hears_the_rule_before_offering_a_coin(self):
        self.assertEqual(list(sequence(KEY)), ["choice", "sort", "words", "write"])
        first = lines("s54", 1)
        self.assertIn("Could you", first[2]["name"])
        self.assertIn("One's enough", first[4]["name"])
        self.assertIn("last star", first[-2]["name"])
        self.assertIn("dishes", first[-1]["name"])
        second = scene("s54", 2)
        rows = second["items"]
        self.assertIn("listening", rows[0]["name"])
        self.assertTrue(second["bg"].endswith("/one.webp"))
        self.assertEqual({a["image"] for a in second["actors"]}, {second["bg"]})
        offer, = (r for r in rows if r["actions"])
        self.assertNotIn("/02.webp", json.dumps(rows[:rows.index(offer)]))
        self.assertTrue(offer["image"].endswith("/02.webp"))
        self.assertEqual(script(offer)["audio"]["effect"], "coin.mp3")
        self.assertEqual(offer["replyActor"], "Vi")
        self.assertIn("too much", next(iter(accepted(offer))))

    def test_circle_waits_for_the_count_and_the_bird_still_confuses_the_price(self):
        rows = lines("s54", 3)
        task, = (r for r in rows if script(r).get("puzzle"))
        i = rows.index(task)
        self.assertTrue(rows[i-1]["image"].endswith("/four.webp"))
        self.assertNotIn("/marks.webp", json.dumps(rows[:i+5]))
        self.assertTrue(rows[i+5]["image"].endswith("/marks.webp"))
        build, = (r for r in rows if script(r).get("words"))
        self.assertIn("tomorrow", rows[rows.index(build)-1]["name"])
        self.assertEqual(build["replyActor"], "Vi")
        s = script(build)
        line = "One fruit is enough. Count it just once."
        self.assertEqual(" ".join(s["words"]), line)
        self.assertEqual(accepted(build), {answer_key(line)})
        self.assertEqual(s["mistakes"]["hintAfter"], 2)
        self.assertIn("again the next day", rows[rows.index(build)+1]["name"])
        self.assertIn("one payment", after_reply(rows, build)["name"])
        self.assertIn("one bag", after_reply(rows, build)["name"])
        word, = s["results"]["words"]
        self.assertEqual(word["name"], line)
        self.assertEqual(word["translates"], build["actions"][0]["translates"])
        hints = audit.read(f"module/{KEY}.json")["storyTranslations"]
        hint = s["mistakes"]["hint"]
        self.assertEqual(hint, "✓ " + line)
        self.assertEqual(hints[hint], {t["lang"][:2]: hint + " · " + t["name"] for t in word["translates"]})

    def test_vi_turns_down_the_gold_and_asks_for_a_delivery_without_tiles(self):
        rows = lines("s54", 4)
        task, = (r for r in rows if r["dialogType"] == "Write")
        i = rows.index(task)
        self.assertEqual(task["replyActor"], "Vi")
        self.assertEqual(task["meta"], "sentenceCheck")
        self.assertIn("gate", task["name"])
        self.assertNotRegex(task["name"].lower(), "could you|enough|too much|over the gate")
        self.assertNotIn("words", script(task))
        self.assertEqual(script(task)["mistakes"]["hintAfter"], 2)
        self.assertIn("keep the gold", rows[i+1]["name"])
        self.assertIn("over the gate", rows[i+1]["name"])
        self.assertEqual(after_reply(rows, task)["name"], "One fruit. No gold. I can do that.")
        choices = accepted(task)
        self.assertEqual(len(choices), len(task["actions"]))
        for a in task["actions"]:
            self.assertEqual({t["lang"] for t in a["translates"]}, audit.REQUIRED)
        for answer in [
            "That's more than enough. Could you take the fruit over the gate to the boy?",
            "That is more than enough. Could you take the fruit over the gate to the boy?",
            "You have paid too much. Could you carry the fruit over the gate?",
            "You don't owe me anything. Could you get the fruit to the boy over the gate?",
            "No, thanks. Could you deliver the fruit over the gate to the boy?",
        ]:
            self.assertIn(answer_key(answer), choices)
        for mistake in [
            "Could you take the fruit over the gate to the boy?",
            "You haven't paid enough. Could you carry the fruit over the gate?",
            "That's enough. Could you take the gold over the gate to the boy?",
            "That's enough. Could you carry the fruit under the gate?",
            "One fruit is enough. Count it just once.",
        ]:
            self.assertNotIn(answer_key(mistake), choices)

    def test_the_last_star_pays_for_the_flight(self):
        delivery = scene("s54", 5)
        rows = delivery["items"]
        self.assertIn("little plate", rows[0]["name"])
        self.assertIn("last star", rows[1]["name"])
        self.assertIn("wash the dishes", rows[2]["name"])
        self.assertEqual(rows[3]["actor"], "Boy")
        self.assertIn("I'll wash them", rows[3]["name"])
        self.assertTrue(rows[3]["image"].endswith("/star.webp"))
        self.assertEqual(rows[3]["optionalCardEffects"]["enter"]["type"], "iris")
        self.assertNotIn("/star.webp", json.dumps(rows[:3]))
        vi, = (a for a in delivery["actors"] if a["id"] == "Vi")
        self.assertTrue(vi["image"].endswith("/vi.webp"))
        self.assertIn("carry all this gold away", rows[4]["name"])
        self.assertTrue(rows[-1]["bg"].endswith("/open.webp"))
        self.assertEqual(lines("s54", 6)[-1]["name"], "You're hired.")
        self.assertFalse(any(r["actions"] for i in (5, 6) for r in lines("s54", i)))
