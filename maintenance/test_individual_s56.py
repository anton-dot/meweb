"""The jinni finally signs a receipt on his own behalf."""
import itertools
import json
import unittest

import check_story_translations as audit
from story_actions import sequence
from test_story_actions import accepted, lines, scene, script
from test_story_genres import after_reply, answer_key

KEY = "g_jinni_needs_a_signature"


class Receipts(unittest.TestCase):
    def test_pen_comes_first_the_jug_stays_closed(self):
        audit.check_story(KEY)
        self.assertEqual(list(sequence(KEY)), "choice words talk write identities".split())
        first = lines("s56", 2)
        self.assertTrue(after_reply(first, first[3])["bg"].endswith("/04.webp"))
        self.assertIn("pencil", after_reply(first, first[3])["name"])
        self.assertTrue(first[-1]["image"].endswith("/jug.webp"))
        self.assertEqual(first[-1]["optionalCardEffects"]["enter"]["type"], "shake")
        self.assertNotIn("jinni.webp", json.dumps(scene("s56", 2)))
        self.assertEqual(script(first[-1])["audio"]["effect"], "seals.mp3")
        courier = lines("s56", 3)
        self.assertIn("pops off", courier[0]["name"])
        self.assertEqual(" ".join(script(courier[6])["words"]), "Who sent the package?")

    def test_date_after_the_courier_asks_and_before_yusuf_identifies_amal(self):
        before, after = (lines("s56", n) for n in [4, 5])
        ask, explain = before[4], after[4]
        self.assertEqual([r["replyActor"] for r in (ask, explain)], ["Jinni", "Yusuf"])
        self.assertEqual([r["dialogType"] for r in (ask, explain)], ["Talk", "Write"])
        for r in (ask, explain):
            self.assertNotIn("words", script(r))
            self.assertEqual(len(accepted(r)), len(r["actions"]))
        self.assertIn("whose signature do i need", accepted(ask))
        self.assertNotIn("day of delivery", json.dumps(before))
        self.assertIn("who needs to sign this receipt", accepted(ask))
        self.assertEqual(script(before[5])["id"], script(ask)["onMiss"])
        model, reveal = before[6:]
        self.assertNotIn("next", script(ask))
        self.assertEqual(model["actor"], "Jinni")
        self.assertEqual(model["name"], script(ask)["results"]["words"][0]["name"])
        self.assertNotIn("bg", model)
        self.assertEqual({script(a)["next"] for a in ask["actions"]}, {script(reveal)["id"]})
        self.assertEqual(reveal["optionalCardEffects"]["enter"]["type"], "pageTurn")
        self.assertIn("the package is for amal because she brought in the last ferry", accepted(explain))
        self.assertIn("day of delivery", after[2]["name"])
        self.assertIn(answer_key("It's for Amal because she docked the ferry."), accepted(explain))
        self.assertNotIn("amal", accepted(explain))
        self.assertNotIn("yusuf caught the rope", accepted(explain))
        self.assertIn("borrow my pen", after_reply(after, explain)["name"])

    def test_three_roles_on_a_single_receipt(self):
        end = scene("s56", 6)
        rows = end["items"]
        seal, = (r for r in rows if r.get("image", "").endswith("/seal.webp"))
        self.assertIn("never used", seal["name"])
        self.assertLess(rows.index(rows[4]), rows.index(seal))
        task, = (r for r in rows if "puzzle" in script(r))
        step = script(task)
        board = step["puzzle"]
        self.assertIn("identities", end["requiredStoryFeatures"])
        self.assertEqual(board["kind"], "identities")
        self.assertNotIn("replyActor", task)
        cast = {actor["id"]: actor["image"] for actor in end["actors"]}
        self.assertEqual(len(set(cast.values())), 4)
        self.assertEqual({v["name"]: v["image"] for v in board["options"]}, cast)
        self.assertEqual([x["name"].split()[0] for x in board["slots"]], ["Whose", "Who", "Who"])
        valid = []
        for guess in itertools.permutations(cast, 3):
            if all(name == slot["answer"] for name, slot in zip(guess, board["slots"])):
                valid.append(guess)
        self.assertEqual(valid, [("Owner", "Amal", "Jinni")])
        self.assertFalse(step["mistakes"]["penalty"])
        self.assertEqual(script(rows[rows.index(task)+1])["id"], step["onMiss"])
        ui = audit.read(f"module/{KEY}.json")["storyTranslations"]
        for key in [step["mistakes"]["hint"], *cast, *(x["name"] for x in board["slots"])]:
            self.assertEqual(ui[key].keys(), audit.LANGS)
        signed = after_reply(rows, task)
        self.assertEqual(signed["actor"], "Jinni")
        self.assertTrue(signed["image"].endswith("/off.webp"))
        self.assertNotIn("/off.webp", json.dumps(rows[:rows.index(signed)]))
        self.assertEqual(rows[-1]["name"], "Keep the pen.")
