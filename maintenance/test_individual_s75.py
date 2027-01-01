"""The 8:15 Boat. Two phone calls and the route from the mango stand."""
import json
import unittest

import check_story_translations as audit
from story_actions import sequence
from test_story_actions import accepted, script
from test_story_genres import after_reply, answer_key, scenes


KEY = "g_boat_tickets"


def bg(name):
    return f"/story/s75/bg/{name}.webp"


class BoatTickets(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.module = audit.read(f"module/{KEY}.json")
        cls.parts = [d for _, d in scenes(KEY)]
        cls.rows = [d["items"] for d in cls.parts]

    def test_time_alone_does_not_pick_the_route(self):
        board = self.rows[1]
        clue, ask = board[2:4]
        self.assertIn("Island, eight fifteen. Mainland, eight fifty.", clue["name"])
        self.assertEqual(accepted(ask), {"the island boat at eight fifteen the mainland boat at eight fifty"})
        self.assertTrue(all("eight fifteen" in a["name"] for a in ask["actions"]))
        reversed_piers, wrong_hour = [a for a in ask["actions"] if not a["isCorrect"]]
        self.assertIn("mainland boat at eight fifteen", reversed_piers["name"])
        self.assertIn("island boat at eight fifteen", wrong_hour["name"])
        self.assertIn("nine fifteen", wrong_hour["name"])
        reactions = {script(r)["id"]: r["name"] for r in board[4:6]}
        self.assertIn("fifteen and fifty", reactions[script(ask)["onMiss"]])
        self.assertIn("twice", reactions[script(wrong_hour)["onMiss"]])
        self.assertIn("eight ten", after_reply(board, ask)["name"])
        self.assertIn("five minutes", after_reply(board, ask)["name"])
        self.assertIn("eight fifteen", self.rows[2][4]["name"])
        for lang in audit.REQUIRED:
            localized = [next(t["name"] for t in a["translates"] if t["lang"] == lang) for a in ask["actions"]]
            self.assertEqual(len(set(localized)), 3, lang)

    def test_the_turn_is_not_at_the_stand(self):
        port, board, stand, model, call, ramp = self.rows
        self.assertIn("on the left", port[0]["name"])
        self.assertIn("straight ahead", port[0]["name"])
        self.assertEqual(port[0]["image"], bg("01"))
        self.assertEqual(board[1]["image"], bg("02"))
        self.assertEqual(stand[-1]["image"], bg("nico"))
        self.assertIn("facing the sea", model[2]["name"])
        self.assertIn("left here", model[2]["name"])
        self.assertEqual(script(model[3])["words"], ["Go", "straight."])
        self.assertEqual({r["image"] for r in model[2:5]}, {stand[-1]["image"]})
        self.assertIn("right for the mainland", after_reply(model, model[3])["name"])
        self.assertEqual(script(model[-1])["audio"]["effect"], "line.mp3")
        self.assertIn("still at the stand", call[7]["name"])
        self.assertIn("both steps", call[8]["name"])
        self.assertIn("color", call[8]["name"])
        self.assertTrue(ramp[0]["image"].endswith("/06.webp"))

    def test_map_is_available_for_retries_and_the_full_call(self):
        rows = self.rows[4]
        task = script(rows[0])
        chart = task["search"]
        self.assertEqual(chart["targets"], ["boat", "island"])
        self.assertEqual(set(task["onMiss"].values()), {script(r)["id"] for r in rows[1:5]})
        for x, y, name in [(385, 153, "boat"), (380, 245, "boat"), (211, 197, "island"),
                           (136, 218, "island"), (125, 54, "sea"), (563, 172, "mainland"),
                           (391, 433, "walk")]:
            hits = [s["id"] for s in chart["spots"] if s["x"] <= x < s["x"] + s["w"]
                    and s["y"] <= y < s["y"] + s["h"]]
            self.assertEqual(hits, [name])
        for i in [1, 2, 3, 4, 8, 9]:
            self.assertEqual(rows[i]["image"], chart["image"])
        self.assertIn("speaker", rows[6]["name"])
        self.assertIn("cup in each hand", rows[6]["name"])
        task = rows[10]
        self.assertEqual(task["dialogType"], "Write")
        self.assertNotIn("words", script(task))
        answers = accepted(task)
        self.assertEqual(len(answers), len(task["actions"]))
        self.assertTrue(answers.isdisjoint(answer_key(r["name"]) for s in self.rows[:4] + [rows[:9]] for r in s))
        for phrase in ("Go straight. Turn left at the blue boat.", "Go straight to the blue boat, then go left.",
                       "Walk straight to the little blue boat and turn left.", "Straight. Left at the blue boat.",
                       "Straight ahead, then left at the little blue boat.", "Go straight. Go left at the blue boat."):
            self.assertIn(answer_key(phrase), answers)
        for phrase in ("Go straight.", "Left at the blue boat.", "Turn left now.",
                       "Go straight and turn right at the blue boat.", "Go straight and turn left at the green boat."):
            self.assertNotIn(answer_key(phrase), answers)
        self.assertTrue(all("left" in a and "blue boat" in a and "right" not in a for a in answers))
        self.assertIn("Left at the blue boat", after_reply(rows, task)["name"])

    def test_two_phones_then_two_cups(self):
        port, _, stand, _, call, ramp = self.rows
        self.assertEqual(port[3]["image"], bg("phone"))
        self.assertNotIn(bg("phone"), json.dumps(port[:3]))
        self.assertEqual(port[3]["optionalCardEffects"]["enter"]["type"], "shake")
        self.assertEqual(script(port[3])["audio"]["effect"], "ring.mp3")
        self.assertEqual(script(port[3])["audio"], script(call[5])["audio"])
        self.assertIn("One for you…", stand[3]["name"])
        self.assertIn("made it", ramp[1]["name"])
        self.assertEqual(script(ramp[2])["audio"]["effect"], "horn.mp3")
        self.assertNotIn(bg("cups"), json.dumps(ramp[:5]))
        self.assertEqual(ramp[5]["image"], bg("cups"))
        self.assertIn("his phone", ramp[5]["name"])
        self.assertEqual([r["name"] for r in ramp[-2:]], ["One for you. And one for…", "Me, too?"])

    def test_localized_answers_portraits_and_cues(self):
        audit.check_story(KEY)
        self.assertEqual(list(sequence(KEY)), ["choice", "words", "search", "talk", "write"])
        labels = self.module["storyTranslations"]
        for data, info in zip(self.parts, self.module["storyChapters"]):
            self.assertEqual(data["bg"], info["bgimg"])
            self.assertIn("resume", data["requiredStoryFeatures"])
            actors = {a["id"]: a for a in data["actors"]}
            for key, actor in actors.items():
                self.assertEqual(labels[key], labels[actor["name"]])
                self.assertTrue((audit.ROOT / actor["image"][1:]).is_file())
            for i, r in enumerate(data["items"]):
                if r["actor"]:
                    self.assertIn(r["actor"], actors)
                if not r["actions"]:
                    self.assertNotIn("replyActor", r)
                    continue
                self.assertEqual(actors[r["replyActor"]]["name"], "Luz")
                help_info = script(r)["mistakes"]
                self.assertFalse(help_info["penalty"])
                self.assertEqual(help_info["hintAfter"], 2)
                self.assertTrue(script(data["items"][i + 1]).get("id"))
                model, = script(r)["results"]["words"]
                self.assertEqual(model["translates"], next(a["translates"] for a in r["actions"]
                                                           if a["name"] == model["name"] and a["isCorrect"]))
                self.assertEqual(help_info["hint"], "✓ " + model["name"])
                for t in model["translates"]:
                    self.assertEqual(labels[help_info["hint"]][t["lang"][:2]],
                                     help_info["hint"] + " · " + t["name"])
