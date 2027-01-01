"""Behind the Scenes. The audience learns its cue from the dragon."""
import json
import unittest

import check_story_translations as audit
from story_actions import sequence
from test_story_actions import accepted, lines, scene, script
from test_story_genres import after_reply


KEY = "g_behind_the_scenes"


class BehindTheScenes(unittest.TestCase):
    def test_the_prop_and_the_curtain_wait_for_their_cues(self):
        audit.check_story(KEY)
        self.assertEqual(list(sequence(KEY)), "choice words talk decision write".split())
        setup = [scene("bs", n) for n in range(1, 4)]
        self.assertNotIn("/04.webp", json.dumps(setup))
        self.assertIn("left wing", setup[0]["items"][-1]["name"])
        self.assertTrue(setup[0]["items"][-1]["image"].endswith("/wing.webp"))
        self.assertIn("When I nod", setup[1]["items"][4]["name"])
        test = setup[2]["items"]
        self.assertEqual(test[2]["replyActor"], "Bea")
        self.assertEqual(accepted(test[2]), {"don't close it until i nod"})
        self.assertEqual(script(test[2])["onMiss"], script(test[3])["id"])
        self.assertIn("teeth", test[3]["name"])
        self.assertIn("misses her nose", after_reply(test, test[2])["name"])
        self.assertIn("kitchen", test[-1]["name"])
        stars = lines("bs", 4)
        self.assertIn("colander", stars[0]["name"])
        self.assertEqual(stars[1]["optionalCardEffects"]["enter"]["type"], "shine")
        self.assertEqual(stars[4]["replyActor"], "Tim")
        self.assertEqual(" ".join(script(stars[4])["words"]), "When I point, raise the curtain.")
        self.assertEqual(script(stars[4])["onMiss"], script(stars[5])["id"])
        curtain = after_reply(stars, stars[4])
        cue = curtain["optionalCardEffects"]["enter"]
        self.assertEqual((cue["type"], cue["target"]), ("curtain", "item"))
        self.assertLess(cue["durationMs"], script(curtain)["audio"]["pauseMs"])
        self.assertEqual(curtain["image"], scene("bs", 6)["bg"])

    def test_bea_invites_the_boy_and_the_rabbit_answers_first(self):
        scene_data = scene("bs", 5)
        rows = scene_data["items"]
        task, = (r for r in rows if r["dialogType"] == "Talk")
        self.assertIn("talk", scene_data["requiredStoryFeatures"])
        self.assertEqual(task["replyActor"], "Bea")
        self.assertIn("rabbit with his hands", rows[2]["name"])
        self.assertIn("backstage", task["name"])
        self.assertNotIn("words", script(task))
        self.assertEqual(script(task)["onMiss"], script(rows[5])["id"])
        self.assertEqual(rows[5]["actor"], "Tim")
        self.assertIn("choice", rows[5]["name"])
        forms = accepted(task)
        self.assertEqual(len(forms), len(task["actions"]))
        self.assertTrue({"would you like to come backstage", "will you join us backstage",
                         "can you come backstage with me", "want to go backstage"} <= forms)
        self.assertFalse({"come backstage", "can i come backstage", "do you want to stay here"} & forms)
        self.assertTrue(all("backstage" in s.split() for s in forms))
        model = after_reply(rows, task)
        self.assertEqual(model["actor"], "Bea")
        self.assertEqual(model["name"], task["actions"][0]["name"])
        self.assertEqual(script(task)["mistakes"]["hint"], "✓ " + model["name"])
        response = rows[rows.index(model) + 1]
        self.assertEqual({script(a)["next"] for a in task["actions"]}, {script(response)["id"]})
        self.assertNotIn("next", script(task))
        self.assertIn("rabbit nods", response["name"])
        self.assertIn("so does the boy", response["name"])
        self.assertIn("knight", rows[-2]["name"])

    def test_light_screen_tracks_the_two_performers_on_each_path(self):
        module = audit.read("module/g_behind_the_scenes.json")
        self.assertIn("stage", module["requiredStoryFeatures"])
        duel = scene("bs", 6)
        self.assertIn("stage", duel["requiredStoryFeatures"])
        self.assertTrue(duel["bg"].endswith("/screen.webp"))
        actors = {a["id"]: a for a in duel["actors"]}
        self.assertEqual(set(actors), {"Tim", "Bea", "Rabbit"})
        rows = duel["items"]
        self.assertEqual(rows[3]["actor"], "Rabbit")
        self.assertIn("carrot", rows[3]["name"])
        self.assertEqual(script(rows[4])["audio"]["effect"], "crunch.mp3")
        self.assertEqual(rows[5]["replyActor"], "Tim")
        for option in rows[5]["actions"]:
            state = json.loads(json.dumps(script(option)["set"]))
            branch = state["bsDragon"]
            self.assertFalse(option["countsAsAnswer"])
            self.assertEqual(option["score"], 0)
            self.assertEqual(branch, script(option)["next"])
            reply, = (r for r in rows if script(r).get("id") == branch)
            self.assertEqual(reply["actor"], "Rabbit")
            self.assertEqual(script(reply)["next"], script(rows[-1])["id"])
            cast = {}
            for index, row in enumerate([*rows[:6], reply, rows[-1]]):
                for cue in script(row).get("stage", []):
                    who = cue["actor"]
                    self.assertIn(who, actors)
                    if "exit" in cue:
                        del cast[who]
                        continue
                    image = cue.get("image", actors[who]["image"])
                    data = (audit.ROOT / image.lstrip("/")).read_bytes()
                    self.assertEqual(data[8:16], b"WEBPVP8X")
                    self.assertTrue(data[20] & 16)
                    cast[who] = (cue["position"], image.rsplit("/", 1)[-1])
                self.assertEqual(len({p for p, _ in cast.values()}), len(cast))
                self.assertEqual("Bea" in cast, index < 2)
                self.assertIn(row["actor"], cast)
                if row.get("replyActor"):
                    self.assertIn(row["replyActor"], cast)
                self.assertEqual(cast["Tim"], ("left", "tim.webp" if index == 7 else "dragon.webp"))
                rabbit = {3: "carrot.webp", 7: "boy.webp"}.get(index, "rabbit.webp")
                self.assertEqual(cast["Rabbit"], ("right", rabbit))
            self.assertIn("cross your wrists", rows[-1]["name"])
            self.assertEqual(rows[-1]["actor"], "Rabbit")
            end, = (r for r in lines("bs", 8) if script(r).get("condition", {}).get("value") == branch)
            if branch == "chef":
                self.assertIn("Sundays off", reply["name"])
                self.assertIn("colander", end["name"])
            else:
                self.assertIn("out of carrots", reply["name"])
                self.assertIn("cucumber", end["name"])

    def test_the_audience_moves_only_after_the_unaided_direction(self):
        house = scene("bs", 7)
        rows = house["items"]
        question, = (r for r in rows if r["actions"])
        self.assertEqual((question["replyActor"], question["meta"], question["dialogType"]),
                         ("Tim", "sentenceCheck", "Write"))
        self.assertNotIn("words", script(question))
        self.assertTrue(house["bg"].endswith("/ready.webp"))
        self.assertEqual(script(question)["onMiss"], script(rows[-2])["id"])
        self.assertEqual(script(question)["mistakes"]["hintAfter"], 2)
        self.assertNotIn("When I roar", " ".join(r["name"] for r in rows[:-1]))
        forms = accepted(question)
        self.assertEqual(len(question["actions"]), len(forms))
        self.assertTrue({"when i roar flap your wings", "don't flap your wings until i roar",
                         "flap your wings together when you hear my roar",
                         "everyone flap your wings when i roar",
                         "after you hear me roar flap your wings"} <= forms)
        self.assertFalse({"flap your wings before i roar", "when you roar flap your wings",
                          "i flap my wings when you roar"} & forms)
        lift = after_reply(rows, question)
        self.assertNotIn(lift["image"], json.dumps([house["actors"], house["bg"], rows[:-1]]))
        self.assertEqual(lift["image"], lift["bg"])
        self.assertEqual(script(lift)["audio"]["effect"], "wings.mp3")
        self.assertEqual(lift["optionalCardEffects"]["enter"]["type"], "float")
        finale = scene("bs", 8)
        bow = finale["items"][5]
        self.assertNotIn(bow["image"], json.dumps([finale["actors"], finale["bg"], finale["items"][:5]]))
        self.assertIn("Sir Rabbit throws his arms up", bow["name"])
        self.assertEqual(script(bow)["audio"]["effect"], "applause.mp3")
        self.assertGreater(script(bow)["audio"]["pauseMs"], 3030)
        self.assertIn("sold out", finale["items"][-1]["name"])
