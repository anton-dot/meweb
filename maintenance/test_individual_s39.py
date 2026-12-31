"""The Universe Is Hiring. A library pencil, two towns and one empty hand."""
import json
import unittest

import check_story_translations as audit
from story_actions import sequence
from test_story_actions import accepted, script
from test_story_genres import after_reply, answer_key, scenes


KEY = "g_the_universe_is_hiring"


def bg(name):
    return f"/story/s39/bg/{name}.webp"


class UniverseIsHiring(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.module = audit.read(f"module/{KEY}.json")
        cls.scenes = [d for _, d in scenes(KEY)]
        cls.chapters = [d["items"] for d in cls.scenes]

    def test_recognize_the_side_effect_and_build_the_hypothesis(self):
        audit.check_story(KEY)
        self.assertEqual(list(sequence(KEY)), "choice words write decision".split())
        vacancy, bay, heat, tilt = self.chapters[:4]
        self.assertIn("one chair", vacancy[0]["name"])
        self.assertIn("Navigation for Beginners", vacancy[-2]["name"])
        self.assertIn("you might finish", vacancy[-1]["name"])
        self.assertEqual(bay[5]["image"], bg("ice"))
        self.assertEqual(bay[5]["optionalCardEffects"]["enter"]["type"], "frost")
        self.assertIn("nine million", bay[-1]["name"])
        self.assertIn("whole planet", heat[1]["name"])
        self.assertIn("all year", heat[1]["name"])
        choice = heat[2]
        self.assertEqual(accepted(choice), {"if we did we'd roast the equator"})
        responses = {script(row)["id"]: row["name"] for row in heat if "id" in script(row)}
        missed = {a["name"]: responses[script(a).get("onMiss", script(choice)["onMiss"])]
                  for a in choice["actions"] if not a["isCorrect"]}
        self.assertIn("separate setting", missed["If we did, we'd warm up just the north."])
        self.assertIn("cool down", missed["If we did, we'd get four seasons at the equator."])
        top = after_reply(heat, choice)
        self.assertEqual(top["image"], bg("top"))
        self.assertEqual(top["optionalCardEffects"]["enter"]["type"], "orbit")
        self.assertEqual(top["image"], self.scenes[3]["bg"])
        self.assertNotIn(bg("04"), json.dumps([self.scenes[:3], tilt[:6]]))
        self.assertEqual(tilt[6]["image"], bg("04"))
        self.assertEqual(" ".join(script(tilt[1])["words"]), "If I tilted the planet, the north would get a summer.")
        self.assertEqual(script(tilt[1])["onMiss"], script(tilt[2])["id"])
        self.assertEqual(tilt[2]["image"], top["image"])
        self.assertEqual(tilt[7]["image"], bg("dock"))
        self.assertIn("telescope", tilt[-2]["name"])
        self.assertIn("pencil", tilt[-1]["name"])
        self.assertIn("schedule", tilt[-1]["name"])

    def test_offer_a_possibility_before_using_the_lever(self):
        rows = self.chapters[4]
        proposal, offer = [r for r in rows if r["actions"]]
        self.assertIn("pencil", rows[2]["name"])
        self.assertEqual((proposal["dialogType"], proposal["meta"]), ("Write", "sentenceCheck"))
        self.assertIn("if, might, and share", proposal["name"])
        self.assertNotIn("words", script(proposal))
        self.assertNotIn("might share", " ".join(t["name"] for t in rows[:4]))
        self.assertEqual(script(proposal)["onMiss"], script(rows[4])["id"])
        answers = accepted(proposal)
        self.assertEqual(len(answers), len(proposal["actions"]))
        for phrase in ("If we let the towns decide, they might share the boat.",
                       "If we left it to them, they might share it.",
                       "They might share the boat if they could decide for themselves.",
                       "If they were free to choose, they might share the boat.",
                       "They might share it if we let them decide."):
            self.assertIn(answer_key(phrase), answers)
        for phrase in ("They might share it.", "If they had a choice, they must share the boat.",
                       "If we let them decide, they would share it."):
            self.assertNotIn(answer_key(phrase), answers)
        empty = rows[rows.index(offer) - 1]
        self.assertEqual(script(empty)["audio"]["effect"], "lever.mp3")
        self.assertEqual(empty["image"], bg("empty"))
        self.assertEqual(empty["image"], offer["image"])
        self.assertNotIn(bg("06"), json.dumps(rows[:-1]))
        self.assertEqual(rows[-1]["image"], bg("06"))

    def test_crew_and_cargo_have_different_evidence_and_the_same_waiting_list(self):
        plan, finale = self.chapters[-2:]
        choose = next(t for t in plan if any("set" in script(a) for a in t["actions"]))
        targets = {script(row)["id"]: row for row in plan if "id" in script(row)}
        state = {}
        for option in (None, *choose["actions"], choose["actions"][0]):
            if option:
                state.update(script(option)["set"])
                route = script(option)["next"]
                self.assertEqual((option["score"], option["countsAsAnswer"]), (0, False))
                self.assertEqual(state["s39Help"], route)
                self.assertEqual(targets[route]["image"], bg({"crew": "signup", "cargo": "postcards"}[route]))
                self.assertEqual(script(targets[route])["next"], "letters")
            restored = json.loads(json.dumps(state))
            visible = [r for r in finale if "condition" not in script(r)
                       or script(r)["condition"]["value"] == restored.get("s39Help")]
            outcome = [r for r in visible if "condition" in script(r)]
            self.assertEqual(len(outcome), int(bool(state)))
            if outcome:
                self.assertEqual(outcome[0]["image"], bg(route))
                self.assertIn("other five" if route == "crew" else "Warm bread", outcome[0]["name"])
            seals, = (r for r in visible if "signed by both" in r["name"])
            self.assertEqual(seals["image"], bg("seals"))
            self.assertEqual(script(seals)["audio"]["effect"], "paper.mp3")
            trial, = (r for r in visible if "test run" in r["name"])
            self.assertEqual(trial["image"], bg("ferry"))
            self.assertIn("Navigation for Beginners", visible[-3]["name"])
            self.assertIn("last chapter", visible[-2]["name"])
            self.assertIn("Two whole towns", visible[-1]["name"])
            self.assertEqual(visible[-1]["image"], bg("book"))
            self.assertNotIn(bg("book"), json.dumps([plan, visible[:-1]]))

    def test_tavi_stays_visible_without_hints_before_the_attempt(self):
        for i, scene in enumerate(self.scenes):
            self.assertEqual(scene["bg"], self.module["storyChapters"][i]["bgimg"])
            self.assertIn("resume", scene["requiredStoryFeatures"])
            self.assertEqual({a["id"]: a["image"] for a in scene["actors"]},
                             {"Orr": bg("orr"), "Tavi": bg("tavi")})
            for row in scene["items"]:
                if row["actions"]:
                    self.assertEqual(row["replyActor"], "Tavi")
                else:
                    self.assertNotIn("replyActor", row)
                if "mistakes" in script(row):
                    help_ = script(row)["mistakes"]
                    self.assertEqual((help_["limit"], help_["hintAfter"]), (0, 2))
                    self.assertFalse(help_["penalty"])
                    self.assertEqual(self.module["storyTranslations"][help_["hint"]].keys(), audit.LANGS)
