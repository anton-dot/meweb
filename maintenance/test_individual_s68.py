"""The plate says no. Later Dad learns the same trick."""
import itertools
import json
import unittest

import check_story_translations as audit
from story_actions import sequence
from test_story_actions import accepted, lines, scene, script
from test_story_genres import after_reply, answer_key


KEY = "g_dragon_lunch"


class DragonLunch(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.book = audit.read(f"module/{KEY}.json")
        cls.chapters = [scene("s68", n) for n in range(1, 7)]
        cls.rows = [c["items"] for c in cls.chapters]

    def test_wait_for_the_tummy_the_bite_and_the_baked_apples(self):
        audit.check_story(KEY)
        self.assertEqual(list(sequence(KEY)), "search choice words talk write".split())
        for ch, info in zip(self.chapters, self.book["storyChapters"]):
            self.assertEqual(ch["bg"], info["bgimg"])
            cast = {a["id"]: a for a in ch["actors"]}
            for a in cast.values():
                self.assertTrue((audit.ROOT / a["image"][1:]).is_file())
                self.assertEqual(a["voice"], cast[a["name"]]["voice"])
            for r in ch["items"]:
                if r.get("image"):
                    self.assertTrue((audit.ROOT / r["image"][1:]).is_file())
                if r.get("actions"):
                    self.assertTrue(cast[r["replyActor"]]["image"])
        kitchen, bite, _, _, fruit, end = self.rows
        self.assertEqual(script(kitchen[1])["audio"]["effect"], "growl.mp3")
        self.assertTrue(kitchen[2]["bg"].endswith("/listen.webp"))
        self.assertTrue(kitchen[4]["bg"].endswith("/tummy.webp"))
        self.assertNotIn("tummy", json.dumps(kitchen[:4]))
        self.assertTrue(bite[0]["image"].endswith("/bread.webp"))
        self.assertEqual(bite[0]["image"], bite[2]["image"])
        self.assertTrue(bite[3]["image"].endswith("/crumbs.webp"))
        self.assertIn("plate", bite[3]["name"])
        self.assertEqual([r["name"] for r in bite[-2:]], ["Crumbs?", "No, thank you!"])
        self.assertTrue(all(r["image"].endswith("/offer.webp") for r in fruit[:6]))
        self.assertEqual(fruit[6]["bg"], self.chapters[-1]["bg"])
        cast = {a["id"]: a["image"] for a in self.chapters[-1]["actors"]}
        baked = end[3]["image"]
        self.assertEqual(baked, end[3]["bg"])
        self.assertNotIn(baked, json.dumps([self.book["storyChapters"], end[:3]]))
        for r in end[:3]:
            for field in ("actor", "replyActor"):
                if r.get(field):
                    self.assertNotEqual(cast[r[field]], baked)

    def test_the_head_the_bowl_and_the_plate(self):
        ch = self.chapters[2]
        self.assertIn("search", self.book["requiredStoryFeatures"])
        self.assertIn("search", ch["requiredStoryFeatures"])
        self.assertNotIn("under", ch["name"].lower())
        self.assertTrue(ch["bg"].endswith("/eggs.webp"))
        rows = ch["items"]
        task = rows[2]
        self.assertNotIn("replyActor", task)
        self.assertFalse(task["actions"])
        rules = script(task)
        board = rules["search"]
        self.assertNotIn(board["image"], json.dumps(rows[:2]))
        self.assertEqual(board["image"], task["bg"])
        self.assertEqual(board["targets"], ["plate"])
        self.assertEqual((board["width"], board["height"]), (406, 406))
        spots = board["spots"]
        self.assertEqual(len({a["id"] for a in spots}), len(spots))
        self.assertEqual(sum(a["w"] * a["h"] for a in spots), 406*406)
        for a in spots:
            self.assertTrue(0 <= a["x"] < a["x"] + a["w"] <= 406)
            self.assertTrue(0 <= a["y"] < a["y"] + a["h"] <= 406)
        for a,b in itertools.combinations(spots, 2):
            self.assertTrue(any(a[x]+a[w] <= b[x] or b[x]+b[w] <= a[x]
                                for x,w in [("x","w"), ("y","h")]))
        labels = rules["onMiss"]
        misses = {script(r)["id"]:r for r in rows[3:6]}
        self.assertEqual(set(labels.values()), set(misses))
        self.assertTrue(all(r["image"] == board["image"] for r in misses.values()))
        for x,y,expected in [(230,366,"hit"), (259,350,"hit"), (297,332,"hit"),
                             (187,233,"bowl"), (305,259,"head"), (80,45,"under")]:
            spot, = [a["id"] for a in spots if a["x"] <= x < a["x"]+a["w"]
                     and a["y"] <= y < a["y"]+a["h"]]
            if expected == "hit":
                self.assertIn(spot, board["targets"])
            else:
                self.assertIn(expected, misses[labels.get(spot, labels["*"])]["name"])
        self.assertEqual(rules["mistakes"]["hintAfter"], 2)
        self.assertFalse(rules["mistakes"]["penalty"])
        hint = rules["mistakes"]["hint"]
        self.assertEqual(set(self.book["storyTranslations"][hint]), audit.LANGS)
        self.assertIn("head says yes", rows[6]["name"])
        self.assertEqual(rows[7]["replyActor"], "Dragon")
        self.assertEqual(accepted(rows[7]), {"no thank you"})
        self.assertIn("OK", after_reply(rows, rows[7])["name"])

    def test_one_fruit_two_roles(self):
        _, _, _, eggs, offer, answer = self.rows
        self.assertEqual(script(eggs[4])["words"], ["I", "like", "eggs."])
        self.assertEqual(eggs[4]["replyActor"], "Nora")
        self.assertEqual(offer[1]["replyActor"], "Nora")
        self.assertEqual(answer[1]["replyActor"], "Dragon")
        self.assertIn("full sentence", answer[1]["name"])
        invite, retry, model, nod = offer[1:5]
        self.assertNotIn("next", script(invite))
        self.assertEqual((model["actor"], model["name"]), ("Nora", "Apples?"))
        self.assertEqual(model["translates"], script(invite)["results"]["words"][0]["translates"])
        self.assertEqual({script(a)["next"] for a in invite["actions"]}, {script(nod)["id"]})
        self.assertIn("nods", nod["name"])
        self.assertEqual(after_reply(answer, answer[1]), answer[3])
        for rows in (offer, answer):
            task = rows[1]
            self.assertNotIn("apple", (rows[0]["name"] + task["name"]).lower())
            self.assertEqual(task["dialogType"], "Talk" if rows is offer else "Write")
            self.assertNotIn("words", script(task))
            self.assertEqual(len(accepted(task)), len(task["actions"]))
            self.assertEqual(script(task)["onMiss"], script(rows[2])["id"])
            self.assertEqual(script(task)["mistakes"]["hintAfter"], 2)
            self.assertEqual(task["image"], rows[2]["image"])
        give, like = accepted(offer[1]), accepted(answer[1])
        self.assertTrue(give.isdisjoint(like))
        for text in ["An apple?", "Have an apple!", "Would you like this apple?", "Here's an apple."]:
            self.assertIn(answer_key(text), give)
        for text in ["Yes, I love apples!", "I like apples.", "My tummy likes apples!", "I love red apples."]:
            self.assertIn(answer_key(text), like)
        self.assertTrue(give.isdisjoint({"i like eggs", "bread", "fruit"}))
        self.assertTrue(like.isdisjoint({"apples", "i like it", "yes please", "i like bread"}))

    def test_dad_is_the_last_to_hide(self):
        opening, _, _, eggs, _, end = self.rows
        self.assertEqual(script(end[3])["audio"]["effect"], "puff.mp3")
        self.assertEqual(end[3]["optionalEffects"][0]["type"], "embers")
        self.assertIn("bear", end[6]["name"])
        self.assertEqual(script(opening[1])["audio"], script(eggs[8])["audio"])
        self.assertEqual(script(opening[1])["audio"], script(end[7])["audio"])
        self.assertEqual(end[-3]["name"], "More fire?")
        self.assertEqual(end[-2]["name"], "No, thank you!")
        self.assertEqual(end[-2]["actor"], "Dad")
        self.assertIn("under the table", end[-1]["name"])
        self.assertTrue(end[-1]["bg"].endswith("/hide.webp"))
        self.assertNotIn(end[-1]["bg"], json.dumps([self.chapters[-1]["actors"], end[:-1]]))
