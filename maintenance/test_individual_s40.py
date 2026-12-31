"""A child's bell points to the street that Dad is going to miss."""
import json
import unittest

import check_story_translations as audit
from story_actions import sequence
from test_story_actions import accepted, lines, scene, script
from test_story_genres import after_reply


KEY = "g_umbrella_under_the_bed"


class SundayRides(unittest.TestCase):
    def test_look_below_the_seat_without_echoing_the_narrator(self):
        audit.check_story(KEY)
        self.assertEqual(list(sequence(KEY)), "choice search words write decision".split())
        bedroom = lines("s40", 1)
        self.assertIn("under your desk", bedroom[2]["name"])
        self.assertEqual(bedroom[3]["name"], "Just the floor.")
        choice, = (r for r in bedroom if r["actions"])
        self.assertEqual(accepted(choice), {"it's under the chair"})
        i = bedroom.index(choice)
        self.assertNotIn("under the chair", " ".join(r["name"] for r in bedroom[:i]))
        self.assertIn("higher or lower", bedroom[i+1]["name"])
        self.assertEqual(script(bedroom[i-1])["audio"]["effect"], "once.mp3")
        for row in bedroom[i-1:i+2]:
            self.assertTrue(row["image"].endswith("/chair.webp"))
        self.assertIn("fix Click", after_reply(bedroom, choice)["name"])
        self.assertNotIn("/03.webp", json.dumps([scene("s40", 1), scene("s40", 2)]))

    def test_what_is_next_to_the_pencil_is_not_the_pencil(self):
        chapter = scene("s40", 2)
        rows = chapter["items"]
        self.assertIn("spare screw", rows[1]["name"])
        task, = (r for r in rows if "search" in script(r))
        step = script(task)
        spots = step["search"]["spots"]

        def tap(x, y):
            spot, = (a["id"] for a in spots if a["x"] <= x < a["x"]+a["w"]
                     and a["y"] <= y < a["y"]+a["h"])
            return "hit" if spot in step["search"]["targets"] else step["onMiss"].get(spot, step["onMiss"]["*"])

        for x, y in [(368, 361), (369, 415)]:
            self.assertEqual(tap(x, y), "hit")
        for x, y, reply in [(125, 112, "lamp"), (125, 155, "lamp"),
                            (653, 203, "truck"), (655, 253, "truck")]:
            self.assertEqual(tap(x, y), reply)
        for x, y in [(70, 60), (175, 220), (650, 283), (595, 285), (425, 395), (350, 114)]:
            self.assertEqual(tap(x, y), "metal")
        i = rows.index(task)
        self.assertEqual({script(r)["id"] for r in rows[i+1:i+4]}, set(step["onMiss"].values()))
        fixed = rows[i+4]
        self.assertNotIn(fixed["image"], json.dumps([chapter["bg"], chapter["actors"], rows[:i+4]]))
        self.assertTrue(fixed["image"].endswith("/02.webp"))

    def test_dad_sits_close_before_he_can_see_the_wet_handle(self):
        bedtime = lines("s40", 3)
        task, = (r for r in bedtime if r["actions"])
        self.assertEqual(" ".join(script(task)["words"]), "Please sit next to me.")
        self.assertTrue(after_reply(bedtime, task)["bg"].endswith("/03.webp"))
        room = lines("s40", 4)
        write, = (r for r in room if r["actions"])
        self.assertEqual((write["dialogType"], write["meta"]), ("Write", "sentenceCheck"))
        self.assertNotIn("words", script(write))
        for prompt in [write, *write["translates"]]:
            for word in ["bed", "box"]:
                self.assertIn(word, prompt["name"])
        i = room.index(write)
        self.assertNotIn("next to", write["name"])
        self.assertNotIn("under", write["name"])
        for row in room[i-1:i+2]:
            self.assertTrue(row["image"].endswith("/04.webp"))
        forms = accepted(write)
        self.assertEqual(len(forms), len(write["actions"]))
        self.assertTrue({"the yellow handle is under my bed to the left of the box",
                         "the yellow handle is beside the box underneath the bed",
                         "it is underneath my bed beside the box",
                         "it's under the bed and next to the box",
                         "the yellow handle is beside the box and under my bed",
                         "it's under the bed by the box",
                         "next to the box under my bed"} <= forms)
        self.assertFalse({"it's under my bed", "the handle is next to the box",
                          "the yellow handle is under my bed to the right of the box",
                          "it's on the bed beside the box", "under the box next to the bed"} & forms)
        self.assertIn("lift the box", room[-1]["name"])
        for chapter in (1, 2, 3, 4):
            rows = lines("s40", chapter)
            prompt, = (r for r in rows if "onMiss" in script(r))
            rule = script(prompt)["mistakes"]
            self.assertEqual((rule["hintAfter"], rule["penalty"], rule["limit"]), (2, False, 0))
            if prompt["actions"]:
                self.assertEqual(script(rows[rows.index(prompt)+1])["id"], script(prompt)["onMiss"])

    def test_one_ring_takes_dad_over_the_bridge_two_go_past_the_school(self):
        game = scene("s40", 5)
        self.assertIn("branch", game["requiredStoryFeatures"])
        rows = game["items"]
        self.assertIn("tiny city", rows[0]["name"])
        self.assertTrue(rows[0]["bg"].endswith("/05.webp"))
        self.assertIn("Sunday bike rides", rows[3]["name"])
        self.assertEqual(rows[3]["optionalEffects"][0]["type"], "memory")
        self.assertEqual(rows[4]["optionalEffects"], [])
        self.assertTrue(rows[4]["image"].endswith("/bell.webp"))
        question, = (r for r in rows if r["actions"])
        self.assertEqual((question["actor"], question["replyActor"]), ("Dad", "Ren"))
        labels = {script(r)["id"]: i for i, r in enumerate(rows) if "id" in script(r)}
        self.assertEqual(len(question["actions"]), 2)
        self.assertEqual({script(a)["next"] for a in question["actions"]}, {"bridge", "school"})
        for option in question["actions"]:
            self.assertEqual((option["score"], option["countsAsAnswer"], option["isCorrect"]), (0, False, True))
            path = script(option)["next"]
            i = labels[path]
            dad, son = rows[i:i+2]
            self.assertEqual((dad["actor"], son["actor"]), ("Dad", "Ren"))
            self.assertTrue(dad["image"].endswith(f"/{path}.webp"))
            self.assertEqual(son["image"], dad["image"])
            self.assertNotIn("next", script(dad))
            self.assertEqual(script(son)["next"], "pack")
            self.assertEqual(labels["pack"], len(rows)-2)
            cue = script(dad)["audio"]
            if path == "bridge":
                self.assertIn("One ring", option["name"])
                self.assertIn("let go", dad["name"])
                self.assertIn("next to me", son["name"])
                self.assertEqual(cue["effect"], "once.mp3")
            else:
                self.assertIn("Two rings", option["name"])
                self.assertIn("red slide", dad["name"])
                self.assertIn("one more turn", son["name"])
                self.assertEqual(cue["effect"], "bell.mp3")
            self.assertTrue((audit.ROOT / "story/s40/audio" / cue["effect"]).is_file())
        self.assertIn("three trays", rows[-1]["name"])

    def test_the_last_click_and_street_are_not_given_away(self):
        first = json.dumps([scene("s40", i) for i in range(1, 5)])
        for name in ("05", "06", "bridge", "school", "tear", "street", "sunday"):
            self.assertNotIn(f"/{name}.webp", first)
        moving = lines("s40", 6)
        self.assertFalse(any(r["actions"] for r in moving))
        self.assertEqual(script(moving[3])["audio"], script(lines("s40", 3)[0])["audio"])
        self.assertIn("I miss our street", moving[-2]["name"])
        self.assertIn("I brought it with me", moving[-1]["name"])
        for i in range(1, 7):
            chapter = scene("s40", i)
            cast = {a["id"]: a["image"] for a in chapter["actors"]}
            for r in chapter["items"]:
                if r["actions"]:
                    self.assertEqual(r["replyActor"], "Ren")
                    self.assertTrue((audit.ROOT / cast["Ren"][1:]).is_file())
                else:
                    self.assertNotIn("replyActor", r)
