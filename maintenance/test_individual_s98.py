"""Mae gets a real flight and explains a second idiom in her own words."""
import json
import unittest

import check_story_translations as audit
from story_actions import sequence
from test_story_actions import accepted, scene, script
from test_story_genres import after_reply, answer_key


class SaturdayFlight(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.parts = [scene("s98", n) for n in range(1, 7)]
        cls.rows = [d["items"] for d in cls.parts]
        cls.game = audit.read("module/g_when_pigs_fly.json")

    def test_reading_the_promise_before_we_see_the_piglet(self):
        promise, coffee, _, _, _, finale = self.rows
        self.assertIn("sells every spot", promise[1]["name"])
        self.assertEqual(promise[1]["image"], "/story/s98/img/drawing.webp")
        self.assertEqual(promise[2]["image"], promise[1]["image"])
        self.assertEqual((promise[4]["actor"], promise[4]["name"]), ("DadJoke", "When pigs fly."))
        self.assertEqual(promise[5]["actor"], "MaeHope")
        self.assertEqual(accepted(coffee[3]), {"you meant “never”"})
        apology = after_reply(coffee, coffee[3])
        self.assertEqual(apology["actor"], "DadSoft")
        self.assertIn("sorry", apology["name"])
        self.assertIn("joke", apology["name"])
        self.assertNotIn("again.webp", json.dumps(self.rows[:5] + [finale[:-1]]))
        self.assertEqual(finale[-1]["image"], "/story/s98/img/again.webp")
        for drawing in (promise[1], finale[-1]):
            effect = drawing["optionalCardEffects"]["enter"]
            self.assertEqual((effect["target"], effect["type"]), ("item", "ink"))
        self.assertNotEqual((audit.ROOT / promise[1]["image"][1:]).read_bytes(),
                            (audit.ROOT / finale[-1]["image"][1:]).read_bytes())

    def test_all_eight_hoofprints_and_ladder_reaction(self):
        roof = self.rows[2]
        step = script(roof[2])
        board = step["search"]
        self.assertEqual(board["targets"], ["tracks"])
        self.assertNotIn("replyActor", roof[2])
        self.assertEqual(step["onMiss"], {"ladder": script(roof[3])["id"], "*": script(roof[4])["id"]})
        self.assertIn("tiles", roof[3]["name"])
        self.assertIn("two little marks", roof[4]["name"])
        for x, y in [(683, 132), (633, 158), (592, 200), (679, 210), (631, 245),
                     (572, 271), (637, 305), (567, 345)]:
            hits = [s["id"] for s in board["spots"] if s["x"] <= x < s["x"] + s["w"]
                    and s["y"] <= y < s["y"] + s["h"]]
            self.assertEqual(hits, ["tracks"], (x, y))
        self.assertEqual({r["image"] for r in roof[5:8]}, {board["image"]})
        self.assertIn("tracks start", roof[5]["name"])
        for key in ("turn.webp", "pigletcake.webp", "again.webp", "04.webp"):
            self.assertNotIn(key, json.dumps(self.parts[:3]))

    def test_turning_around_changes_dads_mind(self):
        air = self.rows[3]
        self.assertTrue(self.parts[3]["bg"].endswith("/04.webp"))
        self.assertIn("jump", air[1]["name"])
        self.assertIn("turned around", air[2]["name"])
        self.assertTrue(air[2]["bg"].endswith("/turn.webp"))
        self.assertEqual(script(air[0])["audio"], script(air[2])["audio"])
        self.assertEqual(" ".join(script(air[3])["words"]), "You promised me a ride if a pig flew.")
        ride = after_reply(air, air[3])
        self.assertIn("until noon", ride["name"])
        self.assertIn("morning's yours", ride["name"])

    def test_explain_the_cake_joke_before_anyone_points(self):
        window = self.rows[4]
        self.assertIn("one finger", window[2]["name"])
        self.assertIn("frosting", window[5]["name"])
        self.assertNotIn("easy", " ".join(r["name"].lower() for r in window[:8]))
        task = window[6]
        self.assertEqual((task["meta"], task["dialogType"], task["replyActor"]), ("sentenceCheck", "Write", "Mae"))
        self.assertNotIn("words", script(task))
        answers = accepted(task)
        self.assertEqual(len(answers), len(task["actions"]))
        for good in ("I meant it'd be easy to get you to come down.", "I meant it would be easy, not actual cake.",
                     "It's easy to get you to fly down here.", "I meant it takes hardly any effort.",
                     "I was just saying it was easy.", "Getting you to come down here is easy."):
            self.assertIn(answer_key(good), answers)
        for bad in ("It means cake.", "I meant it would be hard to get you down here.", "I want a piece of cake."):
            self.assertNotIn(answer_key(bad), answers)
        self.assertTrue(answers.isdisjoint(answer_key(r["name"]) for rows in self.rows[:4] + [window[:7]]
                                          for r in rows))
        self.assertEqual(window[7]["actor"], "Piglet")
        self.assertIn("hooves", window[7]["name"])
        self.assertIn("easier with cake", after_reply(window, task)["name"])
        self.assertIn("points at the cake", window[9]["name"])
        self.assertEqual(script(window[9])["audio"]["effect"], "hoof.mp3")
        self.assertIn("for real", window[10]["name"])
        self.assertNotIn("pigletcake.webp", json.dumps(self.parts[:5]))

    def test_flight_portraits_change_but_keep_the_voice_and_answer_role(self):
        audit.check_story("g_when_pigs_fly")
        self.assertEqual(list(sequence("g_when_pigs_fly")), ["choice", "search", "words", "write"])
        labels = self.game["storyTranslations"]
        voices = {}
        for d, info in zip(self.parts, self.game["storyChapters"]):
            self.assertEqual(d["bg"], info["bgimg"])
            self.assertIn("resume", d["requiredStoryFeatures"])
            actors = {a["id"]: a for a in d["actors"]}
            for key, a in actors.items():
                self.assertEqual(labels[a["name"]], labels[key])
                role = (a["voice"], a["isRight"], a["s"], a["sex"])
                self.assertEqual(voices.setdefault(a["name"], role), role)
                self.assertTrue((audit.ROOT / a["image"][1:]).is_file())
            for i, r in enumerate(d["items"]):
                if r.get("image"):
                    self.assertTrue((audit.ROOT / r["image"][1:]).is_file())
                if not r["actions"]:
                    self.assertNotIn("replyActor", r)
                    continue
                self.assertEqual(actors[r["replyActor"]]["name"], "Mae")
                self.assertEqual(script(r)["onMiss"], script(d["items"][i + 1])["id"])
                help_info = script(r)["mistakes"]
                self.assertEqual(help_info["hintAfter"], 2)
                self.assertFalse(help_info["penalty"])
                model, = script(r)["results"]["words"]
                self.assertEqual(help_info["hint"], "✓ " + model["name"])
                for t in model["translates"]:
                    self.assertEqual(labels[help_info["hint"]][t["lang"][:2]],
                                     help_info["hint"] + " · " + t["name"])
        self.assertEqual({a["image"].split("/")[-1] for a in self.parts[5]["actors"]},
                         {"dadfly.webp", "maefly.webp", "pigletcake.webp"})
        self.assertIn("Same cake?", self.rows[5][-1]["name"])


if __name__ == "__main__":
    unittest.main()
