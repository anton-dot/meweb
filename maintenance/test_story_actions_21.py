"""Playable clues, consequences and independent replies in Room for Two Pianos."""
import json
import unittest

import check_story_translations as audit
from story_actions import sequence
from test_story_actions import accepted, lines, scene, script, writing
from test_story_genres import after_reply, answer_key



class TwoPianos(unittest.TestCase):
    key = "g_room_for_two_pianos"

    def test_the_same_words_can_mean_different_things(self):
        self.assertEqual(list(sequence(self.key)), ["choice", "words", "search", "write", "decision"])
        box, pause = (lines("s111", i) for i in (2, 3))
        replies = (box[1], box[4], pause[4])
        self.assertEqual({r["name"] for r in replies}, {"By all means, take it."})
        self.assertTrue(all(r["actor"] == "Vera" for r in replies))
        self.assertEqual(script(box[2])["audio"]["effect"], "box.mp3")
        self.assertGreaterEqual(script(pause[3])["audio"]["pauseMs"], 1500)
        self.assertTrue(pause[3]["bg"].endswith("/hand.webp"))
        self.assertEqual(script(pause[4])["listen"], "call")
        self.assertEqual(accepted(pause[4]), {answer_key("You'd rather keep it, wouldn't you?")})
        self.assertIn("underneath", after_reply(pause, pause[4])["name"])
        self.assertEqual(pause[4]["replyActor"], "Nora")

    def test_the_marks_are_hidden_until_ray_turns_the_stool(self):
        for i in (1, 2, 3, 4):
            d = scene("s111", i)
            early = json.dumps([d["bg"], d["actors"], d["items"][:3] if i == 4 else d["items"]])
            self.assertNotIn("/04.webp", early)
            self.assertNotIn("/marks.webp", early)
        r = lines("s111", 4)
        self.assertEqual(" ".join(script(r[1])["words"]), "Would you mind turning the seat over?")
        self.assertEqual(after_reply(r, r[1]), r[3])
        self.assertEqual(script(r[3])["audio"]["effect"], "tilt.mp3")
        self.assertEqual(r[3]["optionalEffects"][0]["type"], "zoom")
        self.assertIn("left one first", r[4]["name"])
        step = script(r[4])
        search = step["search"]
        self.assertEqual((search["width"], search["height"]), (768, 512))
        self.assertEqual(search["targets"], ["left", "right"])
        self.assertEqual(step["onMiss"], {"screw": "metal", "right": "order", "*": "wood"})
        self.assertEqual(step["mistakes"]["hintAfter"], 2)
        self.assertEqual({script(x)["id"] for x in r[5:8]}, set(step["onMiss"].values()))
        self.assertEqual(sum(p["w"] * p["h"] for p in search["spots"]), 768 * 512)
        for x, y, expected in [(174, 311, "left"), (279, 265, "left"), (489, 244, "right"),
                               (589, 205, "right"), (381, 388, "screw"), (47, 181, "rim")]:
            spot, = [p["id"] for p in search["spots"] if p["x"] <= x < p["x"] + p["w"]
                     and p["y"] <= y < p["y"] + p["h"]]
            self.assertEqual(spot, expected)
        self.assertIn("Dad's marks", r[8]["name"])
        self.assertIn("carried the stool himself", r[9]["name"])
        self.assertIn("three turns", r[10]["name"])
        self.assertIn("Two and a half", r[11]["name"])

    def test_nora_offers_a_shared_trial_before_vera_wins_the_bet(self):
        rows = lines("s111", 5)
        q = rows[3]
        self.assertEqual((q["replyActor"], q["meta"]), ("Nora", "sentenceCheck"))
        self.assertEqual(len(q["actions"]), len(writing("s111", 5)))
        self.assertEqual(script(q)["mistakes"]["hintAfter"], 2)
        self.assertNotIn("words", script(q))
        offers = writing("s111", 5)
        for form in ("Vera, would you like to try both heights together?",
                     "What if we tried both heights together?",
                     "Would you like to compare the two settings together?",
                     "Would you mind if we tried both heights?",
                     "Would you be willing to try both heights with me?",
                     "Can we test both seat heights together?"):
            self.assertIn(answer_key(form), offers)
        for form in ("Could we check both marks?", "Give me the stool.", "Try both heights.",
                     "Can I try my height?", "Would you mind turning the seat over?"):
            self.assertNotIn(answer_key(form), offers)
        for i in range(1, 5):
            self.assertTrue(offers.isdisjoint(answer_key(r["name"]) for r in lines("s111", i)))
        self.assertEqual(after_reply(rows, q), rows[5])
        self.assertEqual(rows[5]["replyActor"], "Nora")
        self.assertEqual({script(a)["next"] for a in rows[5]["actions"]}, {"noraFirst", "veraFirst"})
        for i, sound in ((7, "screw.mp3"), (11, "screw.mp3"), (14, "three.mp3")):
            self.assertTrue(rows[i]["bg"].endswith("/turn.webp"))
            self.assertEqual(script(rows[i])["audio"]["effect"], sound)
        self.assertIn("low", rows[8]["name"])
        self.assertIn("high", rows[12]["name"])
        for i, image in [(9, "/keys.webp"), (13, "/nora-keys.webp")]:
            self.assertIn("half turn", rows[i]["name"].lower().replace("-", " "))
            self.assertEqual(script(rows[i])["audio"]["effect"], "half.mp3")
            self.assertTrue(rows[i]["bg"].endswith(image))
        self.assertIn("You win", rows[15]["name"])

    def test_ray_answers_with_a_page_turn(self):
        last = scene("s111", 6)
        rows = last["items"]
        self.assertTrue(last["bg"].endswith("/chair.webp"))
        self.assertEqual(script(rows[0])["audio"]["effect"], "chair.mp3")
        self.assertTrue(rows[1]["bg"].endswith("/duet.webp"))
        self.assertEqual(rows[2]["name"], lines("s111", 3)[1]["name"])
        self.assertNotIn("/06.webp", json.dumps([last["actors"], rows[:6]]))
        self.assertEqual(rows[-2]["name"], "Should we stop?")
        self.assertTrue(rows[-1]["bg"].endswith("/06.webp"))
        self.assertEqual(script(rows[-1])["audio"]["effect"], "rustle.mp3")
        self.assertEqual(rows[-1]["optionalCardEffects"]["enter"]["type"], "pageTurn")
        self.assertFalse(any(x["actions"] or "search" in script(x) for x in rows))

    def test_draft_requirements_and_media_match_chapters(self):
        catalog = {c["rUrl"]: c for cat in audit.read("module/stories.json")["cats"] for c in cat["activities"]}
        for key in [self.key]:
            with self.subTest(key=key):
                audit.check_story(key)
                module = audit.read(f"module/{key}.json")
                features = set()
                for i, info in enumerate(module["storyChapters"], 1):
                    dialog = scene(module["dpath"], i)
                    self.assertEqual(info["bgimg"], dialog["bg"])
                    features.update(dialog["requiredStoryFeatures"])
                    portraits = {a["id"]: a["image"] for a in dialog["actors"]}
                    for row in dialog["items"]:
                        if row.get("actions"):
                            self.assertTrue(portraits[row["replyActor"]])
                        if script(row).get("puzzle") or script(row).get("search"):
                            self.assertNotIn("replyActor", row)
                        step = script(row)
                        audio = step.get("audio", {})
                        if "effect" in audio:
                            media = audit.ROOT / "story" / module["dpath"] / "audio" / audio["effect"]
                            self.assertGreater(media.stat().st_size, 0)
                            self.assertGreater(audio["pauseMs"], 0)
                self.assertEqual(features, set(module["requiredStoryFeatures"]))
                self.assertEqual(features, set(catalog[key]["requiredStoryFeatures"]))
