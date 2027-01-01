"""The Interview. Changing chairs, making an offer and living with its terms."""
import json
import unittest

import check_story_translations as audit
from story_actions import sequence
from test_story_actions import accepted, script
from test_story_genres import after_reply, scenes


KEY = "g_interview"


class Interview(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.game = audit.read("module/g_interview.json")
        cls.chapters = [d for _, d in scenes(KEY)]

    def rows(self, n):
        return self.chapters[n-1]["items"]

    def test_guest_chair_and_boss_chair_trade_places(self):
        audit.check_story(KEY)
        self.assertEqual(list(sequence(KEY)), "choice talk decision words write".split())
        self.assertEqual([i for i, d in enumerate(self.chapters, 1)
                          if "stage" in d["requiredStoryFeatures"]], [3])
        self.assertIn("stage", self.game["requiredStoryFeatures"])
        room = self.chapters[2]
        self.assertTrue(room["bg"].endswith("/office.webp"))
        actors = {a["id"]: a["image"] for a in room["actors"]}
        cast = {}
        for no, r in enumerate(room["items"], 1):
            s = script(r)
            if "stage" in s:
                self.assertIn(no, (1, 4))
                self.assertEqual({c["actor"] for c in s["stage"]}, actors.keys())
                for cue in s["stage"]:
                    who = cue["actor"]
                    image = cue.get("image", actors[who])
                    self.assertTrue(image.startswith("/story/iv/npc/"))
                    data = (audit.ROOT / image.lstrip("/")).read_bytes()
                    self.assertEqual(data[8:16], b"WEBPVP8X")
                    self.assertTrue(data[20] & 16)  # Alpha for the stage portrait.
                    cast[who] = (cue["position"], image.rsplit("/", 1)[1])
            if no < 4:
                self.assertEqual(cast, {"Blair": ("left", "blair.webp"), "Eli": ("right", "eli.webp")})
            else:
                self.assertEqual(cast, {"Blair": ("right", "blair-boss.webp"),
                                        "Eli": ("left", "eli-visitor.webp")})
            if r["actor"]:
                self.assertIn(r["actor"], cast)
        self.assertIn("interview my next boss", room["items"][2]["name"])
        swap = script(room["items"][3])
        self.assertEqual(swap["audio"]["effect"], "chairs.mp3")
        self.assertLess(swap["transitionMs"], swap["audio"]["pauseMs"])
        self.assertIn("nervous", room["items"][4]["name"])
        self.assertIn("résumé", room["items"][-1]["name"])

    def test_sealed_envelopes_and_two_energy_plans(self):
        chapter = self.game["storyChapters"][4]
        room = self.chapters[4]
        self.assertEqual(room["name"], "The Envelopes")
        self.assertEqual(room["translations"], chapter["translates"])
        self.assertEqual(room["translations"], chapter["activities"][0]["translates"])
        self.assertEqual(room["translations"], self.game["startMap"]["points"][4]["translates"])
        rows = room["items"]
        opened = rows[3]["image"]
        self.assertIn("my job", rows[3]["name"])
        self.assertNotIn(opened, json.dumps([chapter, room["bg"], room["actors"], rows[:3]]))
        self.assertEqual(rows[3]["optionalCardEffects"]["enter"]["target"], "item")
        question, = (r for r in rows if r["actions"])
        self.assertEqual(question["replyActor"], "Blair")
        self.assertEqual(len(question["actions"]), 2)
        for a in question["actions"]:
            self.assertTrue(a["isCorrect"])
            self.assertFalse(a["countsAsAnswer"])
            self.assertEqual(a["score"], 0)
            state = json.loads(json.dumps(script(a)["set"]))
            plan = state["ivPlan"]
            self.assertEqual(script(a)["next"], plan)
            response, = (r for r in rows if script(r).get("id") == plan)
            self.assertEqual(script(response)["next"], "approved")
            self.assertEqual(script(rows[-1])["id"], "approved")
            shown = [r for r in self.rows(8) if (cond := script(r).get("condition"))
                     and state[cond["variable"]] == cond["value"]]
            result, = shown
            self.assertTrue(result["image"].endswith("/" + plan + ".webp"))
            self.assertEqual(result["bg"], result["image"])
            self.assertEqual(script(result)["audio"]["effect"], "switch.mp3")
            if plan == "timers":
                self.assertIn("switch", response["name"])
                self.assertIn("home at six", result["name"])
            else:
                self.assertEqual(plan, "sensors")
                self.assertIn("wave", response["name"])
                self.assertIn("arm", result["name"])
        room_8_bg = self.chapters[7]["bg"]
        self.assertEqual(self.rows(8)[-3]["bg"], room_8_bg)
        self.assertTrue(room_8_bg.endswith("/08.webp"))

    def test_who_gets_to_evaluate_the_boss(self):
        self.assertIn("provided we wrap up by seven", self.rows(1)[6]["name"])
        choice = self.rows(2)[5]
        self.assertEqual(accepted(choice), {"only if nobody reads it"})
        guided = self.rows(6)[5]
        self.assertEqual(guided["replyActor"], "Eli")
        self.assertEqual(" ".join(script(guided)["words"]), "I will, provided we meet our deadlines.")
        trial = self.rows(7)
        prompt, = (r for r in trial if r["actions"])
        self.assertEqual((prompt["dialogType"], prompt["replyActor"]), ("Write", "Blair"))
        self.assertIn("if or provided", prompt["name"])
        self.assertNotIn("words", script(prompt))
        self.assertNotIn("your team reviews", prompt["name"])
        self.assertIn("both of us", trial[2]["name"])
        forms = accepted(prompt)
        self.assertEqual(len(forms), len(prompt["actions"]))
        self.assertTrue({"i'll accept only if your team reviews you",
                         "i will accept if your own team evaluates your performance",
                         "i'll accept provided your team judges your work",
                         "provided that your team reviews you i'll accept",
                         "if your team evaluates you i'll take the job"} <= forms)
        self.assertFalse(forms & {"i accept", "i'll accept if you review me",
                                  "i agree if your team reviews me", "i'll accept if i review you"})
        self.assertEqual(script(prompt)["onMiss"], script(trial[4])["id"])
        self.assertIn("grade me", trial[4]["name"])
        self.assertIn("Where do I sign?", after_reply(trial, prompt)["name"])
        self.assertIn("lead my review", self.rows(8)[-3]["name"])
        self.assertIn("résumé", self.rows(8)[-2]["name"])
        self.assertEqual(self.rows(8)[-1]["name"], "Two copies.")

    def test_first_pitch_after_the_signature(self):
        trial = self.rows(7)
        self.assertIn("first pitch", self.rows(1)[-1]["name"])
        sign, wrap, pitch = trial[-3:]
        self.assertIn("both sign", sign["name"])
        self.assertEqual(script(sign)["audio"]["effect"], "pen.mp3")
        self.assertIn("Six fifty-nine", wrap["name"])
        self.assertIn("first pitch", pitch["name"])
        self.assertEqual(script(pitch)["audio"]["effect"], "cheers.mp3")
        self.assertTrue(pitch["image"].endswith("/first-pitch.webp"))
        before = [self.game["storyChapters"][6], self.chapters[6]["bg"], self.chapters[6]["actors"], trial[:-3]]
        for x in [sign, pitch]:
            self.assertNotIn(x["image"], json.dumps(before))
        self.assertFalse(any(r["actions"] for r in trial[-3:] + self.rows(8)))
