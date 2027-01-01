"""The picture changes first. Bee gets a little sun of her own."""
import json
import unittest

import check_story_translations as audit
from story_actions import sequence
from test_story_actions import accepted, lines, scene, script
from test_story_genres import after_reply, answer_key


class TwoPaintedSuns(unittest.TestCase):
    def test_the_sky_and_flower_are_separate_from_the_sun_picture(self):
        self.assertEqual(list(sequence("g_green_sun")), ["choice", "words", "identify", "write"])
        window = lines("s63", 1)
        self.assertTrue(any("Blue, please" in r["name"] and r["actor"] == "Fox" for r in window))
        self.assertTrue(window[-1]["bg"].endswith("/sheets.webp"))
        rows = lines("s63", 2)
        choose, = (r for r in rows if r["actions"])
        self.assertEqual(choose["replyActor"], "Fox")
        self.assertEqual(accepted(choose), {"red please"})
        self.assertEqual({a["name"] for a in choose["actions"]}, {"Red, please.", "Blue, please."})
        self.assertIn("Blue is for the sky", rows[3]["name"])
        self.assertTrue(after_reply(rows, choose)["bg"].endswith("/flower.webp"))
        self.assertNotIn("flower.webp", json.dumps(rows[:4]))
        self.assertIn("smell", rows[5]["name"])
        hint = script(choose)["mistakes"]["hint"]
        self.assertEqual(hint, "✓ Red, please.")
        word, = script(choose)["results"]["words"]
        self.assertEqual(word["name"], "Red, please.")
        labels = audit.read("module/g_green_sun.json")["storyTranslations"]
        self.assertEqual(labels[hint], {t["lang"][:2]: hint + " · " + t["name"] for t in word["translates"]})

    def test_the_sky_lags_one_painting_behind_in_both_directions(self):
        studio = scene("s63", 3)
        self.assertTrue(studio["bg"].endswith("/easel.webp"))
        rows = studio["items"]
        build, = (r for r in rows if script(r).get("words"))
        self.assertEqual(script(build)["words"], ["Green,", "please."])
        self.assertEqual(build["replyActor"], "Fox")
        self.assertEqual([r["bg"].split("/")[-1] for r in rows if "bg" in r],
                         ["drop.webp", "green.webp", "03.webp"])
        self.assertTrue(after_reply(rows, build)["bg"].endswith("/drop.webp"))
        self.assertEqual(rows[-2]["name"], "Look outside!")
        self.assertNotIn("/03.webp", json.dumps(rows[:-1]))
        finish = lines("s63", 6)
        self.assertTrue(finish[0]["bg"].endswith("/paint.webp"))
        self.assertTrue(finish[1]["bg"].endswith("/gold.webp"))
        self.assertEqual(script(finish[0])["audio"]["effect"], script(rows[5])["audio"]["effect"])
        self.assertEqual(script(finish[1])["audio"]["effect"], "sun.mp3")
        self.assertEqual(finish[1]["optionalEffects"][0]["type"], "sunbeams")
        self.assertEqual(finish[2]["optionalEffects"], [])

    def test_tiny_feet_and_the_request_to_bear(self):
        trail = lines("s63", 4)
        feet, = (r for r in trail if "Look at my feet" in r["name"])
        self.assertTrue(feet["image"].endswith("/feet.webp"))
        self.assertLess(trail.index(feet), next(i for i, r in enumerate(trail) if "puzzle" in script(r)))
        self.assertNotIn("bear.webp", json.dumps(trail[:trail.index(feet)+1]))
        rows = lines("s63", 5)
        task, = (r for r in rows if r["dialogType"] == "Write")
        self.assertEqual(task["replyActor"], "Fox")
        self.assertNotIn("words", script(task))
        self.assertEqual(script(task)["mistakes"]["hintAfter"], 2)
        self.assertNotRegex(task["name"].lower(), "yellow|please")
        self.assertLessEqual(len(task["name"].split()), 6)
        variants = accepted(task)
        self.assertEqual(len(variants), len(task["actions"]))
        for a in task["actions"]:
            self.assertEqual({t["lang"] for t in a["translates"]}, audit.REQUIRED)
        for x in ("Bear, can I have my yellow paint back, please?", "Bear, please pass me the yellow paint.",
                  "Yellow, please.", "Yellow paint, please!", "Bear, yellow, please!",
                  "Yellow paint, please, Bear!", "Could I have my yellow paint back, please?"):
            self.assertIn(answer_key(x), variants)
        for x in ("Green, please.", "Blue, please.", "Red, please.", "Please.", "Yellow."):
            self.assertNotIn(answer_key(x), variants)
        for i in range(1, 5):
            self.assertTrue(variants.isdisjoint(answer_key(r["name"]) for r in lines("s63", i)))
        retry = rows[rows.index(task)+1]
        self.assertEqual(script(task)["onMiss"], script(retry)["id"])
        self.assertIn("paw", retry["name"])
        self.assertNotIn("yellow", retry["name"].lower())
        self.assertTrue(all("please" in t["name"] for t in retry["translates"]))
        self.assertEqual(after_reply(rows, task)["name"], "Here you go.")

    def test_the_second_sun_lights_the_room_bee_showed_fox(self):
        dark, = (r for r in lines("s63", 1) if r.get("image", "").endswith("/dark.webp"))
        self.assertEqual(dark["actor"], "Bee")
        self.assertIn("dark", dark["name"])
        end = lines("s63", 6)
        self.assertFalse(any(r["actions"] for r in end))
        self.assertEqual(end[3]["actor"], "Bear")
        self.assertTrue(end[3]["bg"].endswith("/06.webp"))
        self.assertEqual(end[-2]["bg"], dark["image"])
        self.assertTrue(end[-1]["bg"].endswith("/light.webp"))
        self.assertEqual(end[-1]["optionalCardEffects"]["enter"]["type"], "dissolve")
        self.assertEqual(end[-1]["actor"], "Bee")
        self.assertNotIn("/light.webp", json.dumps(end[:-1]))
        for n in range(1, 6):
            self.assertNotIn("/light.webp", json.dumps(scene("s63", n)))
