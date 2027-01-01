"""Player-facing checks for the published, legacy Three Little Pigs route."""
import re
import unittest

import check_story_translations as audit

try:
    from PIL import Image
except ImportError:
    Image = None


def normalize(text):
    return re.sub(r"[,?!.]", "", text.lower().replace("’", "'"))


class ThreeLittlePigs(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.game = audit.read("module/g_3pig.json")
        cls.urls = [act["rUrl"] for ch in cls.game["cats"] for act in ch["activities"]]
        cls.chapters = [audit.read(f"story/p3/dlg/{url}.json") for url in cls.urls]
        cls.rows = [chapter["items"] for chapter in cls.chapters]

    def test_keep_old_route_and_indices_without_a_client_upgrade(self):
        self.assertEqual(self.urls, [
            "p3-a2-01-start-in-the-forest", "p3-a2-02-straw-house",
            "p3-a2-03-stick-house", "p3-a2-04-brick-house",
            "p3-a2-05-safe-at-last",
        ])
        self.assertEqual([len(rows) for rows in self.rows], [21, 23, 18, 26, 23])
        self.assertEqual(sum(bool(r["actions"]) for rows in self.rows for r in rows), 12)
        self.assertEqual(len(self.game["startMap"]["points"]), 5)
        for data in [self.game, *self.chapters]:
            self.assertNotIn("requiredStoryFeatures", data)
            self.assertNotIn("minStoryEngine", data)
        for ch in self.chapters:
            cast = {a["id"]: a for a in ch["actors"]}
            for r in ch["items"]:
                if r["dialogType"] in {"Write", "Talk"}:
                    self.assertEqual(set(r["story"]), {"mistakes"})
                    rules = r["story"]["mistakes"]
                    self.assertEqual(rules["hintAfter"], 2)
                    self.assertFalse(rules["penalty"])
                    self.assertIn(rules["hint"], self.game["storyTranslations"])
                elif r is self.rows[2][4]:
                    self.assertEqual(set(r["story"]), {"words", "mistakes"})
                    self.assertEqual(r["story"]["mistakes"]["hintAfter"], 2)
                elif "audio" in r.get("story", {}):
                    self.assertEqual(set(r["story"]), {"audio"})
                    self.assertFalse(r["actions"])
                    self.assertEqual(r["dialogType"], "Normal")
                else:
                    self.assertNotIn("story", r)
                self.assertIn(r["dialogType"], {"Normal", "Write", "Talk"})
                for a in r["actions"]:
                    self.assertNotIn("story", a)
                    self.assertEqual(a["score"], int(a["isCorrect"]))
                self.assertIn(r["actor"], {"", *cast})
                if r["actions"]:
                    self.assertTrue(cast[r["replyActor"]]["image"])
                    self.assertTrue(any(a["isCorrect"] for a in r["actions"]))
                else:
                    self.assertNotIn("replyActor", r)
                for key in ("bg", "image"):
                    if r.get(key):
                        self.assertTrue((audit.ROOT / r[key].lstrip("/")).is_file())
        audit.check_story("g_3pig")

    def test_live_map_keeps_the_published_static_route(self):
        self.assertNotIn("storyChapters", self.game)
        panel = self.game["startMap"]
        self.assertEqual(panel["image"], "/story/p3/map.webp")
        self.assertTrue((audit.ROOT / panel["image"][1:]).is_file())
        self.assertEqual([(p["name"], p["pointX"], p["pointY"]) for p in panel["points"]],
                         [("0", 541, 1028), ("1", 239, 988), ("2", 324, 618),
                          ("3", 503, 379), ("4", 591, 312)])
        visuals = self.game["optionalMapVisuals"]
        self.assertEqual(visuals["version"], 1)
        self.assertEqual(visuals["images"], [
            f"/story/p3/map/v1/{i+1:02}.webp" for i in range(len(self.game["cats"]))
        ])
        frames = set()
        for path in visuals["images"]:
            file = audit.ROOT / path[1:]
            data = file.read_bytes()
            self.assertEqual(data[8:12], b"WEBP")
            frames.add(data)
            if Image is not None:
                with Image.open(file) as image:
                    self.assertEqual(image.size, (panel["imageW"], panel["imageH"]))
        self.assertEqual(len(frames), len(self.game["cats"]))

    def test_decisions_have_a_visible_consequence(self):
        _, straw, sticks, brick, _ = self.rows
        self.assertTrue(self.chapters[1]["bg"].endswith("/walls.webp"))
        self.assertTrue(straw[5]["bg"].endswith("/straw.webp"))
        self.assertTrue(straw[20]["bg"].endswith("/straw-down.webp"))
        self.assertTrue(sticks[15]["bg"].endswith("/sticks-down.webp"))
        self.assertIn("lifts the door", sticks[10]["name"])
        self.assertIn("remember my door", brick[14]["name"])
        self.assertEqual(brick[14]["replyActor"], "Niffy")
        self.assertEqual([a["name"] for a in brick[14]["actions"] if a["isCorrect"]],
                         ["Lift it a little!"])
        self.assertIn("Niffy lifts", brick[15]["name"])
        self.assertIn("Naffy pushes", brick[15]["name"])
        self.assertIn("Nuffy turns", brick[15]["name"])

    def test_the_second_niffy_is_an_impostor(self):
        _, straw, sticks, _, tea = self.rows
        self.assertIn("Can we come in?", straw[8]["name"])
        self.assertEqual(straw[8]["replyActor"], "Niffy")
        self.assertEqual(straw[18]["replyActor"], "Niffy")
        self.assertEqual(sticks[6]["replyActor"], "Nuffy")
        self.assertIn("outside", sticks[12]["name"])
        self.assertEqual([r["actor"] for r in sticks[12:15]], ["", "", "Wolf"])
        self.assertIn("It's me, Niffy!", sticks[13]["name"])
        self.assertEqual(sticks[13]["replyActor"], "Nuffy")
        self.assertEqual([a["name"] for a in sticks[13]["actions"] if a["isCorrect"]],
                         ["Go away! Niffy's already here!"])
        self.assertIn("Can I be Naffy?", sticks[14]["name"])
        self.assertFalse(any(r["actions"] or r["actor"] for r in tea[5:11]))
        self.assertIn("quiet", tea[7]["name"])
        self.assertIn("cup", tea[8]["name"])
        self.assertIn("Huff", tea[10]["name"])
        self.assertEqual(tea[12]["actor"], "Nuffy")
        self.assertIn("tea's too hot", tea[12]["name"])

    def test_request_for_two_after_one_pig_at_the_door(self):
        _, _, sticks, brick, _ = self.rows
        self.assertIn("alone", sticks[3]["name"])
        self.assertEqual(sticks[4]["story"]["words"], ["Let", "me", "in!", "us"])
        self.assertEqual(sticks[4]["replyActor"], "Niffy")
        self.assertIn("open the door", sticks[4]["name"])
        self.assertEqual({a["name"]: a["isCorrect"] for a in sticks[4]["actions"]},
                         {"Let me in!": True, "Let us in!": False})
        self.assertIn("Let ___ in", sticks[4]["fallback"]["name"])
        self.assertEqual({a["name"]: a["isCorrect"] for a in sticks[4]["fallback"]["actions"]},
                         {"me": True, "us": False})
        self.assertIn("Niffy and Nuffy", brick[4]["name"])
        task = brick[5]
        self.assertEqual((task["actor"], task["replyActor"], task["dialogType"], task["meta"]),
                         ("", "Nuffy", "Write", "sentenceCheck"))
        forms = {normalize(a["name"]) for a in task["actions"] if a["isCorrect"]}
        self.assertEqual(len(forms), len(task["actions"]))
        self.assertTrue({"let us in", "please let us in", "can we come in",
                         "naffy let us in", "let us in naffy", "could you let us in",
                         "may we come in", "open the door for us"} <= forms)
        self.assertFalse({"let me in", "can i come in", "go away", "let's go in"} & forms)
        self.assertTrue(all({"we", "us"} & set(s.split()) for s in forms))
        self.assertFalse(any(s in normalize(task["name"]) for s in forms))
        self.assertIn("come inside", brick[7]["name"])

    def test_naffy_turns_the_wolf_away_without_options(self):
        _, straw, _, brick, _ = self.rows
        self.assertIn("Go away!", [a["name"] for a in straw[18]["actions"] if a["isCorrect"]])
        self.assertIn("Lock the door!", brick[8]["name"])
        self.assertFalse(brick[8]["actions"])
        self.assertEqual(brick[11]["actor"], "Wolf")
        task = brick[12]
        self.assertEqual((task["dialogType"], task["replyActor"]), ("Talk", "Naffy"))
        self.assertIn("keyhole", task["name"])
        self.assertNotIn("go away", normalize(task["name"]))
        forms = {normalize(a["name"]) for a in task["actions"] if a["isCorrect"]}
        self.assertEqual(len(forms), len(task["actions"]))
        self.assertTrue({"go away", "no no no go away", "go away wolf", "please go away",
                         "leave us alone", "get out of here"} <= forms)
        self.assertFalse({"come in", "let us in", "no", "stay"} & forms)
        self.assertEqual(task["actions"], task["fallback"]["actions"])
        self.assertNotIn("story", task["fallback"])
        hint = task["story"]["mistakes"]["hint"]
        self.assertEqual(hint, "✓ Go away!")
        self.assertEqual(set(self.game["storyTranslations"][hint]), audit.LANGS)
        self.assertIn("his shoulder", brick[13]["name"])
        self.assertIn("starts to open", brick[13]["name"])


if __name__ == "__main__":
    unittest.main()
