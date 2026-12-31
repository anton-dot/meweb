"""Milo's black ear and the sock still hanging under the bench."""
import itertools
import json
import unittest

import check_story_translations as audit
from story_actions import sequence
from test_story_actions import accepted, lines, scene, script
from test_story_genres import answer_key, after_reply


KEY = "g_milos_sock"


class BehindTheBench(unittest.TestCase):
    def test_stroller_then_sock_then_an_empty_floor_before_the_photo(self):
        self.assertEqual(list(sequence(KEY)), ["choice", "words", "identify", "write", "search"])
        door = scene("s71", 1)
        self.assertTrue(door["bg"].endswith("/stroller.webp"))
        rows = door["items"]
        self.assertIn("my socks", rows[1]["name"])
        self.assertIn("two white stripes", rows[2]["name"])
        self.assertTrue(rows[2]["bg"].endswith("/01.webp"))
        self.assertTrue(rows[4]["bg"].endswith("/shop.webp"))
        photo = scene("s71", 2)
        self.assertEqual(rows[4]["bg"], photo["bg"])
        self.assertNotIn("/02.webp", json.dumps([door, photo["actors"], photo["items"][:2]]))
        reveal = photo["items"][2]
        self.assertTrue(reveal["bg"].endswith("/02.webp"))
        self.assertTrue(reveal["image"].endswith("/img/milo.webp"))
        self.assertEqual(reveal["optionalCardEffects"]["enter"]["target"], "item")
        self.assertIn("Did you see my dog", photo["items"][0]["name"])

    def test_the_florist_needs_the_object_not_just_a_white_dog(self):
        rows = lines("s71", 4)
        task, = (r for r in rows if r["dialogType"] == "Write")
        self.assertNotIn("words", script(task))
        self.assertNotRegex(task["name"].lower(), r"sock|red|did you see")
        self.assertIn("mouth", task["name"])
        self.assertIn("Did you see", rows[rows.index(task)+1]["name"])
        self.assertIn("behind that bench", after_reply(rows, task)["name"])
        variants = accepted(task)
        self.assertEqual(len(variants), len(task["actions"]))
        for a in task["actions"]:
            self.assertEqual({t["lang"] for t in a["translates"]}, audit.REQUIRED)
        for yes in [
            "Did you see a dog carrying a red sock with two white stripes?",
            "Have you seen a white dog with one black ear and a red sock?",
            "Did you see my dog? He had a red sock.",
            "Have you seen him? He was carrying a red sock.",
            "Did you see a dog with a striped sock?",
        ]:
            self.assertIn(answer_key(yes), variants)
        for no in ["Did you see a white dog?", "Did you see a dog with one black ear?",
                   "Did you see my dog? He had a red collar.", "Two white stripes."]:
            self.assertNotIn(answer_key(no), variants)

    def test_ear_sock_stroller_and_photo_have_distinct_outcomes(self):
        chapter = scene("s71", 5)
        rows = chapter["items"]
        self.assertTrue({"search", "mistakes", "reactions"} <= set(chapter["requiredStoryFeatures"]))
        task, = (r for r in rows if "search" in script(r))
        self.assertNotIn("replyActor", task)
        step = script(task)
        board = step["search"]
        self.assertEqual(board["image"], chapter["bg"])
        self.assertEqual((board["width"], board["height"]), (406, 406))
        self.assertEqual(board["targets"], ["ear"])
        self.assertEqual(step["mistakes"]["hintAfter"], 2)
        self.assertFalse(step["mistakes"]["penalty"])
        self.assertIn("one black ear", step["mistakes"]["hint"])
        spots = board["spots"]
        self.assertEqual(len({s["id"] for s in spots}), len(spots))
        for s in spots:
            self.assertTrue(0 <= s["x"] < s["x"]+s["w"] <= board["width"])
            self.assertTrue(0 <= s["y"] < s["y"]+s["h"] <= board["height"])
        self.assertEqual(sum(s["w"]*s["h"] for s in spots), board["width"]*board["height"])
        for a, b in itertools.combinations(spots, 2):
            self.assertTrue(any(a[p]+a[k] <= b[p] or b[p]+b[k] <= a[p]
                                for p, k in (("x", "w"), ("y", "h"))))

        def tap(x, y):
            hit, = (s["id"] for s in spots if s["x"] <= x < s["x"]+s["w"]
                    and s["y"] <= y < s["y"]+s["h"])
            return "hit" if hit in board["targets"] else step["onMiss"].get(hit, step["onMiss"]["*"])

        for point in [(321, 81), (351, 100), (367, 88), (393, 84)]:
            self.assertEqual(tap(*point), "hit")
        for x, y, feedback in [(365, 278, "stripes"), (353, 316, "stripes"),
                               (240, 29, "wheels"), (325, 45, "wheels"),
                               (115, 140, "photo"), (330, 207, "photo")]:
            self.assertEqual(tap(x, y), feedback)
        i = rows.index(task)
        retries = {script(r)["id"]: r for r in rows[i+1:i+4]}
        self.assertEqual(set(retries), set(step["onMiss"].values()))
        self.assertIn("sock", retries["stripes"]["name"])
        self.assertIn("stroller", retries["wheels"]["name"])
        self.assertEqual(retries["photo"]["image"], lines("s71", 2)[2]["image"])
        self.assertNotIn("/second.webp", json.dumps(rows[:i+4]))
        self.assertTrue(rows[i+4]["bg"].endswith("/second.webp"))
        self.assertIn("Two socks?", rows[i+5]["name"])
        self.assertNotIn("woof.mp3", json.dumps(rows))
        self.assertIn("bare foot", lines("s71", 6)[0]["name"])
        self.assertIn("my socks back", lines("s71", 6)[-1]["name"])
