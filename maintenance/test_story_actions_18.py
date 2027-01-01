"""Playable clues, consequences and independent replies in the eighteenth group."""
import itertools
import json
import unittest

import check_story_translations as audit
from story_actions import sequence
from test_story_actions import accepted, lines, scene, script, writing
from test_story_genres import after_reply, answer_key


class TheCartAndTheArm(unittest.TestCase):
    def test_ask_about_the_bag_before_the_second_bucket_is_poured(self):
        self.assertEqual(list(sequence("g_giant_pancake")), ["choice", "words", "write", "pack"])
        self.assertEqual(accepted(lines("s95", 3)[2]), {"six buckets of flour"})
        bag = scene("s95", 4)
        self.assertTrue(bag["bg"].endswith("/03.webp"))
        rows = bag["items"]
        self.assertEqual(" ".join(script(rows[1])["words"]), "How much flour is in one bag?")
        self.assertEqual(after_reply(rows, rows[1]), rows[3])
        self.assertEqual(script(rows[3])["audio"]["effect"], "flour.mp3")
        self.assertTrue(rows[3]["bg"].endswith("/04.webp"))
        self.assertIn("Two buckets", rows[4]["name"])

    def test_load_only_after_rosa_orders_and_keep_the_forks_hidden(self):
        cart = scene("s95", 5)
        rows = cart["items"]
        self.assertNotIn("/three.webp", json.dumps([cart["bg"], cart["actors"], rows[:3]]))
        self.assertEqual(after_reply(rows, rows[1]), rows[3])
        self.assertIn("could you bring us three bags of flour", writing("s95", 5))
        step = script(rows[3])
        load = step["puzzle"]
        self.assertEqual(load["units"], ["Spaces", "Buckets", "Milk"])
        self.assertEqual(load["min"], load["max"])
        self.assertEqual(load["max"], [4, 6, 1])
        self.assertEqual(step["onMiss"], {"0": "milk", "*": "short"})
        self.assertEqual(set(step["onMiss"].values()), {script(r)["id"] for r in rows[4:6]})
        self.assertIn("head", rows[4]["name"])
        self.assertIn("each bag", rows[5]["name"].lower())
        self.assertEqual(rows.index(rows[3]) + 1 + len(set(step["onMiss"].values())), 6)
        self.assertTrue(rows[6]["bg"].endswith("/three.webp"))
        crowd = scene("s95", 6)
        self.assertTrue(crowd["bg"].endswith("/pan.webp"))
        self.assertTrue(crowd["items"][1]["bg"].endswith("/fork.webp"))
        self.assertTrue(crowd["items"][4]["bg"].endswith("/feast.webp"))
        self.assertEqual(script(crowd["items"][4])["audio"]["effect"], "fork.mp3")

    def test_a_new_skill_does_not_erase_the_invention(self):
        self.assertEqual(list(sequence("g_magic_badges")), ["choice", "compounds", "words", "write", "search"])
        self.assertEqual(accepted(lines("s97", 2)[5]), {"the pianist badge please"})
        drawer = lines("s97", 3)
        repair, = (row for row in drawer if "puzzle" in script(row))
        self.assertEqual(script(repair)["puzzle"]["kind"], "compounds")
        self.assertIn("drawer slides open", after_reply(drawer, repair)["name"])
        self.assertEqual(" ".join(script(lines("s97", 4)[4])["words"]), "Can I try the inventor badge?")
        wall = lines("s97", 5)
        self.assertIn("portrait", wall[3]["name"])
        self.assertEqual(after_reply(wall, wall[5])["optionalCardEffects"]["enter"]["type"], "shine")
        self.assertIn("may i try the climber badge", writing("s97", 5))
        self.assertIn("metal arm", lines("s97", 6)[0]["name"])

    def test_get_the_arm_out_before_reaching_the_key(self):
        end = scene("s97", 6)
        self.assertNotIn("bg/06.webp", json.dumps(end))
        rows = end["items"]
        step = script(rows[1])
        board = step["search"]
        self.assertEqual(board["targets"], ["window", "key"])
        self.assertEqual(sum(s["w"] * s["h"] for s in board["spots"]), 768 * 512)
        for x, y, zone in [(363, 58, "window"), (465, 291, "key"), (390, 276, "pane"),
                           (73, 265, "shelf"), (715, 98, "rightShelf"), (325, 155, "glass")]:
            entry, = (s["id"] for s in board["spots"] if s["x"] <= x < s["x"] + s["w"]
                      and s["y"] <= y < s["y"] + s["h"])
            self.assertEqual(entry, zone)
        self.assertEqual(step["onMiss"]["key"], "otherSide")
        self.assertEqual(set(step["onMiss"].values()), {script(r)["id"] for r in rows[2:6]})
        self.assertTrue(rows[6]["bg"].endswith("/climb.webp"))
        self.assertEqual(script(rows[7])["audio"]["effect"], "key.mp3")
        self.assertTrue(rows[8]["bg"].endswith("/gift.webp"))
        self.assertIn("detective", rows[-1]["name"])


class PedalPower(unittest.TestCase):
    def test_switch_is_a_control_and_the_lights_are_not(self):
        self.assertEqual(list(sequence("g_keep_pedaling")), ["choice", "search", "words", "talk", "write", "write"])
        first, second, third = (lines("s96", n) for n in range(1, 4))
        self.assertEqual(script(first[2])["audio"]["effect"], "pedals.mp3")
        self.assertIn("stopped to drink", second[4]["name"])
        self.assertIn("stopped drinking", second[5]["name"])
        self.assertEqual(accepted(second[6]), {"so you didn't have any more coffee"})
        task = script(third[2])
        self.assertNotIn("replyActor", third[2])
        self.assertEqual(task["search"]["targets"], ["switch"])
        self.assertEqual(set(task["onMiss"].values()), {script(r)["id"] for r in third[3:6]})
        self.assertEqual(task["onMiss"]["lamp"], "light")
        self.assertEqual(task["onMiss"]["gear"], "symbol")
        zones = task["search"]["spots"]
        self.assertEqual(sum(s["w"] * s["h"] for s in zones), 768 * 512)
        for x, y, target in [(208, 146, "lamp"), (210, 359, "lamp"), (530, 89, "gear"),
                             (535, 224, "switch"), (610, 434, "switch"), (48, 163, "edge")]:
            zone, = (s["id"] for s in zones if s["x"] <= x < s["x"] + s["w"]
                     and s["y"] <= y < s["y"] + s["h"])
            self.assertEqual(zone, target)
        self.assertEqual([script(r)["audio"]["effect"] for r in third[6:8]], ["switch.mp3", "motor.mp3"])
        self.assertIn("stays red", third[7]["name"])
        self.assertIn("leave the pedals", third[-1]["name"])

    def test_wait_for_green_even_when_the_motor_is_running(self):
        tilt, safe = (lines("s96", n) for n in (4, 5))
        self.assertEqual(tilt[0]["optionalEffects"][0]["type"], "shake")
        self.assertEqual(script(tilt[2])["audio"]["effect"], "pedals.mp3")
        self.assertEqual(" ".join(script(tilt[5])["words"]), "Keep pedaling until the green light comes on.")
        self.assertEqual(safe[0]["optionalCardEffects"]["enter"]["type"], "glow")
        self.assertEqual(safe[2]["replyActor"], "Liv")
        self.assertEqual(after_reply(safe, safe[4])["name"], "Gus jumps off the bike.")
        answers = writing("s96", 5)
        self.assertTrue({"you can stop pedaling now", "gus you can stop pedaling", "you no longer have to pedal"}
                        <= answers)
        self.assertFalse(any("stop to pedal" in a or "pedalling" in a or a.count("gus") > 1 for a in answers))

    def test_explain_the_purpose_of_a_stop_in_guss_voice(self):
        last = lines("s96", 6)
        prompt = last[4]
        self.assertEqual((prompt["replyActor"], prompt["dialogType"]), ("Gus", "Write"))
        self.assertEqual(script(prompt)["mistakes"]["hintAfter"], 2)
        self.assertNotIn("stop to", prompt["name"].lower())
        self.assertNotIn("stopped to", prompt["name"].lower())
        self.assertNotIn("coffee.webp", json.dumps(last[:3]))
        self.assertTrue(last[3]["bg"].endswith("/coffee.webp"))
        self.assertEqual(last[3]["optionalEffects"][0]["type"], "zoom")
        self.assertEqual(script(last[3])["audio"]["effect"], "coffee.mp3")
        answers = writing("s96", 6)
        self.assertEqual(len(answers), len(prompt["actions"]))
        self.assertTrue({"i stopped to turn off the coffee maker", "i stopped to turn it off",
                         "i stopped to tell you about the coffee maker", "i stopped to turn off the hot plate",
                         "i stopped to ask you to switch it off"} <= answers)
        self.assertFalse(answers & {"i stopped drinking coffee", "i stopped turning it off", "i turned it off"})
        self.assertEqual(after_reply(last, prompt)["name"], "I'll turn it off. Go!")


class WhenPigsFly(unittest.TestCase):
    def test_the_tracks_cast_doubt_on_the_ladder_before_we_see_any_wings(self):
        self.assertEqual(list(sequence("g_when_pigs_fly")), ["choice", "search", "words", "write"])
        for n in range(1, 4):
            d = scene("s98", n)
            for actor in d["actors"]:
                self.assertEqual(actor["image"], "/story/s98/img/" + actor["id"].lower() + ".webp")
            for later in ("/03.webp", "/04.webp", "/05.webp", "/06.webp", "wings"):
                self.assertNotIn(later, json.dumps(d))
        landing = lines("s98", 2)
        self.assertEqual(landing[0]["optionalEffects"][0]["type"], "shake")
        self.assertEqual([script(r)["audio"]["effect"] for r in landing[:2]], ["hoof.mp3", "cup.mp3"])
        self.assertEqual(accepted(landing[3]), {"you meant “never”"})
        roof = scene("s98", 3)
        self.assertTrue(roof["bg"].endswith("/roof.webp"))
        rows = roof["items"]
        self.assertNotIn("replyActor", rows[2])
        task = script(rows[2])
        board = task["search"]
        self.assertEqual((board["width"], board["height"]), (768, 512))
        self.assertEqual(board["targets"], ["tracks"])
        self.assertEqual(task["mistakes"]["hintAfter"], 2)
        self.assertEqual(task["onMiss"], {"ladder": script(rows[3])["id"], "*": script(rows[4])["id"]})
        self.assertEqual(sum(s["w"] * s["h"] for s in board["spots"]), 768 * 512)
        for x, y, name in [(72, 137, "ladder"), (142, 345, "ladder"), (331, 330, "tiles"),
                           (685, 131, "tracks"), (568, 335, "tracks"), (628, 242, "tracks"),
                           (583, 395, "wall"), (649, 52, "sky")]:
            hit, = (s["id"] for s in board["spots"] if s["x"] <= x < s["x"] + s["w"]
                    and s["y"] <= y < s["y"] + s["h"])
            self.assertEqual(hit, name)
        self.assertIn("far from the ladder", rows[5]["name"])
        flight = lines("s98", 4)
        self.assertEqual(flight[0]["optionalCardEffects"]["enter"]["type"], "float")
        self.assertEqual(script(flight[0])["audio"]["effect"], "flap.mp3")
        self.assertEqual(" ".join(script(flight[3])["words"]), "You promised me a ride if a pig flew.")
        self.assertIn("Captain Mae", after_reply(flight, flight[3])["name"])

    def test_a_second_idiom_without_an_answer_in_the_localized_line(self):
        chapter = scene("s98", 5)
        rows = chapter["items"]
        self.assertTrue(chapter["bg"].endswith("/cake.webp"))
        self.assertNotIn("/05.webp", json.dumps([chapter["actors"], rows[:9]]))
        self.assertIn("How hard", rows[1]["name"])
        self.assertIn("one finger", rows[2]["name"])
        self.assertEqual(rows[3]["name"], "Piece of cake!")
        literal = rows[3]["translates"]
        self.assertEqual(len(literal), 12)
        self.assertEqual(literal[0]["name"], "Piece of cake! · Кусок торта!")
        self.assertTrue(all(t["name"].startswith("Piece of cake! · ") for t in literal))
        self.assertTrue(all("easy" not in r["name"].lower() for r in rows[:7]))
        prompt = rows[6]
        self.assertEqual((prompt["replyActor"], prompt["dialogType"], prompt["meta"]),
                         ("Mae", "Write", "sentenceCheck"))
        answers = accepted(prompt)
        self.assertEqual(len(prompt["actions"]), len(answers))
        for good in ["I meant it'd be easy.", "It means it's easy.", "I meant it wouldn't be hard.",
                     "I meant it would be easy to get you down here.", "It won't be difficult."]:
            self.assertIn(answer_key(good), answers)
        for bad in ["A big piece, please.", "I meant it would be hard.", "You meant never."]:
            self.assertNotIn(answer_key(bad), answers)
        self.assertEqual(script(prompt)["onMiss"], script(rows[7])["id"])
        self.assertIn("easier with cake", after_reply(rows, prompt)["name"])
        self.assertIn("points at the cake", rows[9]["name"])
        self.assertTrue(rows[9]["bg"].endswith("/05.webp"))
        self.assertEqual(rows[9]["optionalCardEffects"]["enter"]["type"], "slide")
        self.assertEqual(script(rows[9])["audio"]["effect"], "hoof.mp3")

    def test_dad_thinks_twice_before_the_next_promise(self):
        rows = lines("s98", 6)
        self.assertEqual(script(rows[0])["audio"]["effect"], "balloon.mp3")
        self.assertEqual(rows[0]["optionalCardEffects"]["enter"]["type"], "float")
        self.assertEqual((rows[2]["actor"], rows[2]["name"]), ("Dad", "When…"))
        self.assertGreater(script(rows[2])["audio"]["pauseMs"], 0)
        self.assertEqual(script(rows[3])["audio"]["effect"], "flap.mp3")
        self.assertTrue(rows[4]["name"].startswith("Next Saturday."))
        self.assertEqual(rows[-1]["actor"], "Piglet")
        self.assertIn("Same cake?", rows[-1]["name"])


class BubblesAtTheFountain(unittest.TestCase):
    def test_check_the_rumor_and_give_dan_the_correction_off_air(self):
        self.assertEqual(list(sequence("g_fountain_whale")), ["choice", "words", "talk", "write", "search"])
        rumor = lines("s99", 2)
        self.assertEqual(rumor[4]["actor"], "Dan")
        self.assertIn("in the fountain", rumor[4]["name"])
        interview = lines("s99", 3)
        self.assertEqual(script(interview[1])["audio"]["effect"], "water.mp3")
        self.assertEqual(accepted(interview[3]), {"so you heard part of what she said"})
        self.assertIn("I only saw the girl", interview[4]["name"])
        private = scene("s99", 4)
        self.assertEqual({a["id"] for a in private["actors"]}, {"Lily", "Ellie", "Dan"})
        rows = private["items"]
        self.assertIn("turns off", rows[0]["name"])
        self.assertEqual(rows[0]["optionalEffects"][0]["type"], "zoom")
        self.assertEqual(script(rows[0])["audio"]["effect"], "mic.mp3")
        self.assertEqual(rows[4]["actor"], "Dan")
        self.assertIn("spot", rows[4]["name"])
        self.assertEqual(rows[5]["replyActor"], "Ellie")
        self.assertEqual(" ".join(script(rows[5])["words"]), "She said she lost her toy whale by the fountain.")
        self.assertEqual(after_reply(rows, rows[5])["actor"], "Dan")
        self.assertIn("A toy?", after_reply(rows, rows[5])["name"])
        self.assertIn("listeners", rows[-2]["name"])
        self.assertEqual((rows[-1]["actor"], rows[-1]["name"]), ("Lily", "Please!"))

    def test_change_the_pronoun_and_keep_the_mark_in_the_broadcast(self):
        rows = lines("s99", 5)
        self.assertEqual(rows[1]["actor"], "Lily")
        self.assertTrue(rows[1]["name"].startswith("My whale"))
        self.assertEqual(script(rows[2])["audio"]["effect"], "mic.mp3")
        self.assertEqual(rows[2]["optionalCardEffects"]["enter"]["type"], "pulse")
        prompt = rows[6]
        self.assertEqual((prompt["dialogType"], prompt["meta"], prompt["replyActor"]),
                         ("Write", "sentenceCheck", "Ellie"))
        self.assertNotIn("said", prompt["name"])
        self.assertNotIn("told me", prompt["name"])
        self.assertIn("She said", rows[5]["name"])
        self.assertIn("Lily told me", rows[5]["name"])
        self.assertEqual(script(prompt)["mistakes"]["hintAfter"], 2)
        answers = accepted(prompt)
        self.assertEqual(len(answers), len(prompt["actions"]))
        for good in ("She said her whale has a yellow star on its tail.",
                     "Lily told me that her toy whale had a yellow star on his tail.",
                     "Lily said there’s a yellow star on Bubbles’ tail.",
                     "Lily said there was a yellow star on his tail.",
                     "She told me there is a yellow star on its tail.",
                     "Lily told me there was a yellow star on her whale's tail.",
                     "She told me Bubbles has a yellow star on his tail."):
            self.assertIn(answer_key(good), answers)
        for bad in ("My whale has a yellow star on its tail.", "She said my whale has a yellow star on its tail.",
                    "Lily told me her toy whale had a blue star on its tail.", "Lily said her whale has a yellow star."):
            self.assertNotIn(answer_key(bad), answers)
        self.assertIn("step back", after_reply(rows, prompt)["name"])
        self.assertEqual(rows[9]["optionalCardEffects"]["enter"]["type"], "slide")

    def test_distinguish_three_stars_before_the_whale_fits_on_a_palm(self):
        rows = lines("s99", 5)
        task = rows[10]
        self.assertNotIn("replyActor", task)
        step = script(task)
        board = step["search"]
        self.assertEqual((board["width"], board["height"], board["targets"]), (768, 512, ["tail"]))
        self.assertEqual(sum(s["w"] * s["h"] for s in board["spots"]), 768 * 512)
        self.assertEqual(step["onMiss"], {"ball": "color", "bag": "where", "*": "floor"})
        self.assertEqual({script(r)["id"] for r in rows[11:14]}, set(step["onMiss"].values()))
        self.assertIn("blue", rows[11]["name"])
        self.assertIn("bag", rows[12]["name"])
        for x, y, zone in [(353, 280, "tail"), (301, 257, "tail"), (401, 260, "tail"),
                           (101, 328, "ball"), (666, 292, "bag"), (365, 406, "under"), (500, 25, "sky")]:
            actual, = (s["id"] for s in board["spots"] if s["x"] <= x < s["x"] + s["w"]
                       and s["y"] <= y < s["y"] + s["h"])
            self.assertEqual(actual, zone)
        chapter = scene("s99", 6)
        end = chapter["items"]
        self.assertNotIn("/06.webp", json.dumps([rows, chapter["bg"], chapter["actors"], end[:4]]))
        self.assertEqual(script(end[0])["audio"]["effect"], "squeak.mp3")
        self.assertIn("hands cupped", end[0]["name"])
        self.assertTrue(end[4]["bg"].endswith("/06.webp"))
        self.assertEqual(end[4]["optionalCardEffects"]["enter"]["type"], "curtain")
        self.assertEqual((end[-1]["actor"], end[-1]["name"]), ("Ellie", "By the fountain."))


class EighteenthGroup(unittest.TestCase):
    def test_independent_answers_and_near_misses(self):
        for folder, chapter, correct, wrong in [
            ("s95", 5, "We need three bags of flour.", "We need six bags of flour."),
            ("s96", 5, "You can stop pedaling now.", "You can stop to pedal now."),
            ("s96", 6, "I stopped to turn off the coffee maker.", "I stopped drinking coffee."),
            ("s97", 5, "Could I try the climber badge?", "Could I try the inventor badge?"),
            ("s98", 5, "I meant it would be easy.", "A big piece, please."),
            ("s99", 5, "Lily said there was a yellow star on his tail.", "Lily said he was in the fountain."),
        ]:
            with self.subTest(folder=folder):
                answers = writing(folder, chapter)
                task, = (r for r in lines(folder, chapter) if r["dialogType"] == "Write")
                self.assertEqual(len(task["actions"]), len(answers))
                self.assertEqual(script(task)["mistakes"]["hintAfter"], 2)
                self.assertIn(answer_key(correct), answers)
                self.assertNotIn(answer_key(wrong), answers)
                self.assertNotIn("words", script(task))
                for n in range(1, chapter):
                    self.assertTrue(answers.isdisjoint(answer_key(r["name"]) for r in lines(folder, n)))

    def test_draft_requirements_and_media_match_chapters(self):
        catalog = {c["rUrl"]: c for cat in audit.read("module/stories.json")["cats"] for c in cat["activities"]}
        for key in ["g_giant_pancake", "g_keep_pedaling", "g_magic_badges",
                    "g_when_pigs_fly", "g_fountain_whale"]:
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
