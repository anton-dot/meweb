"""Playable clues, consequences and independent replies in the fourteenth group."""
import itertools
import json
import unittest

import check_story_translations as audit
from story_actions import sequence
from test_story_actions import accepted, lines, scene, script, writing
from test_story_genres import after_reply, answer_key


class MeowingMouse(unittest.TestCase):
    def test_the_toy_is_pressed_before_the_real_cat_answers(self):
        self.assertEqual(list(sequence("g_meowing_shoe")), ["choice", "words", "search", "write"])
        self.assertIn("shelf", lines("s69", 1)[-1]["name"])
        self.assertEqual(script(lines("s69", 2)[0])["audio"]["effect"], "torch.mp3")
        shoe = lines("s69", 2)[3]
        self.assertTrue(shoe["bg"].endswith("under.webp"))
        self.assertEqual(accepted(shoe), {"under the bed"})
        r = lines("s69", 4)
        task = script(r[2])
        board = task["search"]
        self.assertEqual(board["targets"], ["button"])
        self.assertEqual(task["onMiss"], {"shoe": script(r[3])["id"], "*": script(r[4])["id"]})
        for x, y, zone in [(342, 319, "button"), (691, 323, "shoe"),
                           (305, 156, "ears"), (222, 319, "paw"), (341, 468, "feet")]:
            hit, = (s["id"] for s in board["spots"] if s["x"] <= x < s["x"] + s["w"]
                    and s["y"] <= y < s["y"] + s["h"])
            self.assertEqual(hit, zone)
        self.assertEqual(sum(s["w"] * s["h"] for s in board["spots"]), 768 * 512)
        self.assertEqual(script(r[5])["audio"], script(lines("s69", 1)[4])["audio"])
        self.assertEqual(script(r[7])["audio"]["effect"], "cat.mp3")
        mirror = scene("s69", 5)
        self.assertNotIn("/05.webp", json.dumps([mirror["actors"], mirror["items"][:2], mirror["bg"]]))
        self.assertTrue(mirror["items"][2]["bg"].endswith("/05.webp"))
        zoom, = mirror["items"][2]["optionalEffects"]
        self.assertEqual((zoom["type"], zoom["x"], zoom["y"]), ("zoom", .7, .26))
        where = accepted(mirror["items"][4])
        self.assertTrue({"on the shelf", "on the bookcase", "on the books", "on the shelf by the books"} <= where)
        self.assertTrue({"under the shelf", "in the mirror"}.isdisjoint(where))
        self.assertEqual(script(lines("s69", 6)[4])["audio"], script(r[5])["audio"])
        self.assertTrue(lines("s69", 6)[-1]["bg"].endswith("/sleep.webp"))


class CandlesAndBalloons(unittest.TestCase):
    def test_two_different_numbers_on_the_same_call(self):
        self.assertEqual(list(sequence("g_candle_mixup")), ["choice", "words", "talk", "write", "choice"])
        rows = lines("s74", 5)
        for ch, i, heard, said, other in [(2, 4, "Thirteen.", "13, right?", "30, right?"),
                                          (5, 9, "Thirty.", "30 balloons, right?", "13 balloons, right?")]:
            dialog = scene("s74", ch)
            self.assertIn("listen", dialog["requiredStoryFeatures"])
            group = dialog["items"]
            r = group[i]
            self.assertEqual((r["actor"], r["replyActor"], r["name"]), ("Lily", "Jo", heard))
            self.assertEqual(script(r)["listen"], "call")
            self.assertEqual(script(r)["mistakes"]["hintAfter"], 2)
            self.assertEqual(accepted(r), {answer_key(said)})
            self.assertEqual([a["name"] for a in r["actions"] if not a["isCorrect"]], [other])
            self.assertEqual(script(r)["results"]["words"][0]["name"], said)
            self.assertEqual(script(r)["onMiss"], script(group[i + 1])["id"])
            self.assertEqual(after_reply(group, r), group[i + 2])
        self.assertEqual(script(rows[2])["audio"]["effect"], "timer.mp3")
        self.assertEqual(rows[5]["dialogType"], "Talk")
        self.assertEqual(rows[7]["dialogType"], "Write")
        self.assertNotIn("guests", json.dumps(rows[:11]))
        self.assertIn("Thirty guests", rows[11]["name"])
        self.assertEqual(script(rows[12])["audio"]["effect"], "pump.mp3")
        ending = scene("s74", 6)
        self.assertNotIn("/06.webp", json.dumps([ending["bg"], ending["actors"], ending["items"][:2]]))
        self.assertTrue(ending["items"][2]["bg"].endswith("/06.webp"))
        self.assertEqual(ending["items"][-1]["name"], "One.")


class TwoDoorsOneNumber(unittest.TestCase):
    def test_walk_across_the_hall_before_the_teacher_opens_the_door(self):
        self.assertEqual(list(sequence("g_two_sevens")), ["choice", "words", "search", "write", "search"])
        self.assertEqual(accepted(lines("s70", 2)[5]), {answer_key("Where's Room 7?")})
        guard = lines("s70", 3)
        self.assertEqual(" ".join(script(guard[1])["words"]), "Excuse me, where's Room 7?")
        self.assertIn("across from the library", guard[3]["name"])
        hall = scene("s70", 4)
        rows = hall["items"]
        self.assertNotIn("/04.webp", json.dumps([hall["actors"], hall["bg"], rows[:4]]))
        self.assertNotIn("replyActor", rows[1])
        step = script(rows[1])
        board = step["search"]
        self.assertEqual(board["image"], "/story/s70/img/hall.webp")
        self.assertEqual((board["width"], board["height"]), (768, 512))
        self.assertEqual(board["targets"], ["blue"])
        spots = board["spots"]
        self.assertEqual(len({s["id"] for s in spots}), len(spots))
        self.assertEqual(sum(s["w"] * s["h"] for s in spots), 768 * 512)
        for spot in spots:
            for pos, size, limit in [("x", "w", 768), ("y", "h", 512)]:
                self.assertTrue(0 <= spot[pos] < spot[pos] + spot[size] <= limit)
        for a, b in itertools.combinations(spots, 2):
            self.assertTrue(any(a[p] + a[s] <= b[p] or b[p] + b[s] <= a[p]
                                for p, s in [("x", "w"), ("y", "h")]))
        for x, y, expected in [(628, 268, "blue"), (742, 407, "blue"), (418, 261, "green"),
                               (382, 228, "green"), (112, 175, "books"), (520, 202, "frames")]:
            hit, = (s["id"] for s in spots if s["x"] <= x < s["x"] + s["w"]
                    and s["y"] <= y < s["y"] + s["h"])
            self.assertEqual(hit, expected)
        self.assertFalse(step["mistakes"]["penalty"])
        self.assertEqual(step["mistakes"]["hintAfter"], 2)
        self.assertEqual(step["onMiss"], {"green": script(rows[2])["id"], "*": script(rows[3])["id"]})
        self.assertIn("stage", rows[2]["name"])
        self.assertIn("books", rows[3]["name"])
        self.assertEqual(script(rows[4])["audio"]["effect"], "door.mp3")
        self.assertTrue(rows[4]["bg"].endswith("/04.webp"))
        self.assertEqual(rows[4]["optionalCardEffects"]["enter"]["type"], "slide")
        self.assertEqual(rows[5]["actor"], "Teacher")

    def test_ana_asks_for_a_new_destination_before_the_kings_move_the_door(self):
        minute = lines("s70", 5)
        request = minute[3]
        self.assertEqual(request["replyActor"], "Ana")
        self.assertEqual(request["meta"], "sentenceCheck")
        self.assertIn("backstage", minute[0]["name"])
        self.assertNotIn("backstage", request["name"])
        answers = accepted(request)
        self.assertEqual(len(answers), len(request["actions"]))
        for good in ["How do I get backstage?", "Can you show me how to get backstage?",
                     "How do I get there?", "Could you please show me the way?",
                     "Where's the backstage entrance?", "Which way do I go?"]:
            self.assertIn(answer_key(good), answers)
        for bad in ["Where's Room 7?", "Where's the stage?", "How do I get to the library?"]:
            self.assertNotIn(answer_key(bad), answers)
        self.assertIn("Wait for the bell", after_reply(minute, request)["name"])
        stage = scene("s70", 6)
        rows = stage["items"]
        self.assertNotIn("/05.webp", json.dumps([scene("s70", 5)["bg"], scene("s70", 5)["actors"], minute[:5]]))
        self.assertTrue(after_reply(minute, request)["bg"].endswith("/05.webp"))
        self.assertIn("crown", minute[-2]["name"])
        self.assertNotIn("/06.webp", json.dumps([stage["actors"], stage["bg"], rows[:6]]))
        self.assertTrue(rows[6]["bg"].endswith("/06.webp"))
        self.assertNotIn("replyActor", rows[1])
        cue = script(rows[1])
        self.assertEqual(cue["mistakes"]["hintAfter"], 2)
        self.assertEqual(set(cue["onMiss"].values()), {script(r)["id"] for r in rows[2:5]})
        self.assertEqual(script(rows[5])["audio"]["effect"], "drum.mp3")
        board = cue["search"]
        self.assertEqual(board["targets"], ["drum"])
        self.assertEqual(board["image"], "/story/s70/img/instruments.webp")
        self.assertEqual((board["width"], board["height"]), (768, 512))
        image = bytearray(768 * 512)
        for i, spot in enumerate(board["spots"], 1):
            x, y, w, h = (spot[k] for k in ("x", "y", "w", "h"))
            self.assertTrue(0 <= x < x + w <= 768 and 0 <= y < y + h <= 512)
            for j in range(y, y + h):
                start = 768 * j + x
                self.assertFalse(any(image[start:start + w]))
                image[start:start + w] = bytes([i]) * w
        self.assertNotIn(0, image)
        for x, y, expected in ((105, 230, "triangle"), (382, 310, "drum"),
                               (638, 267, "tambourine"), (745, 40, "rightTop")):
            self.assertEqual(board["spots"][image[768*y + x]-1]["id"], expected)
        self.assertEqual([script(row)["audio"]["effect"] for row in rows if "audio" in script(row)],
                         ["bell.mp3", "drum.mp3", "wheels.mp3"])
        self.assertEqual(rows[8]["optionalCardEffects"]["enter"]["type"], "slide")
        self.assertEqual(rows[-1]["name"], "Where do you want it?")


class OneBlackEar(unittest.TestCase):
    def test_only_the_photo_from_the_laundromat_matches_milo(self):
        key = "g_milos_sock"
        self.assertEqual(list(sequence(key)), ["choice", "words", "identify", "write", "search"])
        photo = lines("s71", 2)
        self.assertEqual(photo[2]["image"], photo[3]["image"])
        self.assertIn("one black ear", photo[3]["name"])
        self.assertEqual(photo[2]["optionalCardEffects"]["enter"]["type"], "slide")
        self.assertEqual(accepted(photo[5]), {answer_key("I'll go past the fountain.")})
        scene3 = scene("s71", 3)
        self.assertTrue(scene3["bg"].endswith("/fish.webp"))
        self.assertIn("identify", scene3["requiredStoryFeatures"])
        rows = scene3["items"]
        self.assertNotIn("/03.webp", json.dumps([scene3["actors"], rows[:4]]))
        self.assertEqual(script(rows[0])["audio"], {"effect": "fountain.mp3", "pauseMs": 1640})
        self.assertEqual(" ".join(script(rows[2])["words"]), "Did you see a white dog?")
        self.assertTrue(after_reply(rows, rows[2])["bg"].endswith("/03.webp"))
        step = script(rows[5])
        self.assertNotIn("replyActor", rows[5])
        self.assertEqual(step["mistakes"]["hintAfter"], 2)
        self.assertEqual(step["onMiss"], script(rows[6])["id"])
        board = step["puzzle"]
        self.assertEqual(board["kind"], "identify")
        self.assertEqual(board["answer"], "One black ear")
        views = {x["name"]: x["image"] for x in board["entries"]}
        self.assertEqual(views[board["answer"]], photo[2]["image"])
        self.assertEqual(rows[6]["image"], views["Two white ears"])
        self.assertEqual(after_reply(rows, rows[5])["image"], views[board["answer"]])
        self.assertFalse(after_reply(rows, rows[5])["name"].startswith("No"))
        self.assertIn("bus stop", rows[-1]["name"])
        self.assertNotIn("sock", rows[-1]["name"])

    def test_describe_the_sock_before_learning_who_it_belongs_to(self):
        task = lines("s71", 4)[3]
        correct = accepted(task)
        self.assertEqual(len(correct), len(task["actions"]))
        self.assertEqual(task["replyActor"], "Leo")
        self.assertNotIn("sock", task["name"])
        self.assertNotIn("words", script(task))
        self.assertEqual(script(task)["mistakes"]["hintAfter"], 2)
        for yes in ["Did you see a dog with a little red sock?", "Have you seen a dog holding a red sock?",
                    "Did you see a dog carrying a small red sock?", "Have you seen a dog carrying a red sock?", "Did you see him carrying a sock?",
                    "Did you see my white dog with the red sock?", "Have you seen the one with the red sock?"]:
            self.assertIn(answer_key(yes), correct)
        for no in ["Did you see a white dog?", "Did you see a dog with a red collar?",
                   "A red sock.", "Did you see a dog with a red shoe?"]:
            self.assertNotIn(answer_key(no), correct)
        white, = (a for a in task["actions"] if a["name"] == "Did you see my white dog with a sock in his mouth?")
        self.assertIn("моего белого пса", white["translates"][0]["name"])
        self.assertNotIn("красным", white["translates"][0]["name"])
        for n in range(1, 6):
            self.assertNotIn("/06.webp", json.dumps(scene("s71", n)))
            self.assertNotIn("gift.webp", json.dumps(scene("s71", n)))
        self.assertIn("Two white stripes", lines("s71", 5)[1]["name"])
        gift = lines("s71", 6)
        self.assertIn("bare foot", gift[0]["name"])
        self.assertEqual(script(gift[2])["audio"], {"effect": "woof.mp3", "pauseMs": 1320})
        self.assertTrue(gift[3]["bg"].endswith("/gift.webp"))
        self.assertEqual(gift[3]["optionalCardEffects"]["enter"]["type"], "dissolve")
        self.assertIn("my socks back", gift[-1]["name"])


class BeachAtHome(unittest.TestCase):
    def test_june_has_to_remember_what_she_packed(self):
        self.assertEqual(list(sequence("g_grandpas_beach")), ["choice", "words", "write", "search"])
        rain, towels, shade, castle = [lines("s72", n) for n in (1, 2, 3, 4)]
        self.assertIn("red bucket", rain[2]["name"])
        self.assertIn("two towels", rain[3]["name"])
        self.assertIn("spoon", towels[2]["name"])
        self.assertEqual(accepted(towels[4]), {"i'll get the towels"})
        self.assertEqual(" ".join(script(shade[5])["words"]), "Can you bring us the umbrella?")
        request = castle[5]
        for row in [towels[4], shade[5], request]:
            self.assertEqual(row["replyActor"], "June")
        self.assertNotIn("bucket", " ".join(row["name"] for row in castle[:6]).lower())
        self.assertIn("handle", castle[6]["name"])
        self.assertEqual(after_reply(castle, request)["name"], "Here you go, June.")
        self.assertIn("turn it over", castle[-1]["name"])
        answers = writing("s72", 4)
        for reply in ["My red bucket, please!", "Can I have my red bucket?", "Can you please bring us the bucket?",
                      "Dad, can you get me my bucket?", "Could you bring me the red bucket, please?"]:
            self.assertIn(answer_key(reply), answers)
        self.assertTrue(all(("bucket" in a or "pail" in a) and "umbrella" not in a for a in answers))
        self.assertIn("Bucket, please!", [a["name"] for a in request["actions"]])
        for a in request["actions"]:
            if "red" in a["name"].lower():
                translations = {x["lang"]: x["name"].lower() for x in a["translates"]}
                self.assertIn("красн", translations["ru-RU"])
                self.assertIn("rojo", translations["es-ES"])

    def test_lift_the_bucket_then_leave_the_rowing_to_grandpa(self):
        chapter = scene("s72", 5)
        rows = chapter["items"]
        self.assertNotIn("/05.webp", json.dumps([chapter["actors"], rows[:2], chapter["bg"]]))
        task = rows[0]
        self.assertNotIn("replyActor", task)
        self.assertIn("on three", task["name"])
        board = script(task)["search"]
        self.assertTrue(board["image"].endswith("/tower.webp"))
        self.assertEqual((board["width"], board["height"]), (768, 512))
        self.assertEqual(board["targets"], ["bucket"])
        self.assertEqual(script(task)["onMiss"], script(rows[1])["id"])
        self.assertEqual(script(task)["mistakes"]["hintAfter"], 2)
        for x, y, spot in [(390, 130, "bucket"), (390, 380, "bucket"), (128, 393, "left"),
                           (636, 387, "right"), (385, 31, "sky"), (399, 461, "tray")]:
            hit, = (a["id"] for a in board["spots"] if a["x"] <= x < a["x"] + a["w"]
                    and a["y"] <= y < a["y"] + a["h"])
            self.assertEqual(hit, spot)
        reveal = after_reply(rows, task)
        self.assertTrue(reveal["bg"].endswith("/05.webp"))
        self.assertEqual(reveal["optionalCardEffects"]["enter"]["type"], "float")
        self.assertEqual(script(reveal)["audio"]["effect"], "sand.mp3")
        start = lines("s72", 1)[0]
        end = lines("s72", 6)
        self.assertEqual(script(start)["audio"]["effect"], "rain.mp3")
        self.assertEqual(end[3]["optionalCardEffects"]["enter"]["type"], "sway")
        self.assertIn("sink", end[5]["name"])
        self.assertEqual(end[-1]["optionalCardEffects"]["enter"]["type"], "ripple")
        self.assertEqual(script(end[-1])["audio"]["effect"], "waves.mp3")


class FourteenthGroup(unittest.TestCase):
    def test_independent_answers_and_near_misses(self):
        for folder, chapter, correct, wrong in [
            ("s69", 5, "He's on the upper shelf!", "He's under the shelf."),
            ("s70", 5, "How do I get backstage?", "How do I get to the stage?"),
            ("s71", 4, "Did you see a dog with a little red sock?", "Did you see a red collar?"),
            ("s72", 4, "Can you hand me the bucket?", "Can you hand me the towels?"),
            ("s74", 5, "Sorry, did you say thirteen or thirty balloons?", "Did you say thirty balloons?"),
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
        for key in ["g_meowing_shoe", "g_two_sevens", "g_milos_sock",
                    "g_grandpas_beach", "g_candle_mixup"]:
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
