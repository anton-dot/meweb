"""Playable clues, consequences and independent replies in the fifteenth group."""
import itertools
import json
import unittest

import check_story_translations as audit
from story_actions import sequence
from test_story_actions import accepted, lines, scene, script, writing
from test_story_genres import after_reply, answer_key


class HarborAndGarden(unittest.TestCase):
    def hit(self, step, spots):
        board = step["search"]
        self.assertEqual((board["width"], board["height"]), (768, 512))
        self.assertEqual(sum(s["w"] * s["h"] for s in board["spots"]), 768 * 512)
        self.assertEqual(step["mistakes"]["hintAfter"], 2)
        for x, y, zone in spots:
            entry, = (s["id"] for s in board["spots"] if s["x"] <= x < s["x"] + s["w"]
                      and s["y"] <= y < s["y"] + s["h"])
            self.assertEqual(entry, zone)

    def test_check_both_landmarks_between_phone_calls(self):
        self.assertEqual(list(sequence("g_boat_tickets")), ["choice", "words", "search", "talk", "write"])
        self.assertEqual(accepted(lines("s75", 2)[3]), {"the island boat at eight fifteen the mainland boat at eight fifty"})
        model = lines("s75", 4)
        self.assertEqual(script(model[3])["words"], ["Go", "straight."])
        self.assertIn("mainland", model[5]["name"])
        self.assertEqual(script(model[-1])["audio"]["effect"], "line.mp3")
        call = lines("s75", 5)
        task = script(call[0])
        self.assertEqual(task["search"]["targets"], ["boat", "island"])
        self.hit(task, [(387, 193, "boat"), (175, 198, "island"), (587, 197, "mainland"),
                        (105, 62, "sea"), (389, 443, "walk")])
        self.assertEqual(set(task["onMiss"].values()), {script(r)["id"] for r in call[1:5]})
        self.assertTrue(all(r["actor"] == "Luz" for r in call[1:5]))
        self.assertEqual(script(call[5])["audio"]["effect"], "ring.mp3")
        self.assertEqual(call[8]["dialogType"], "Talk")
        self.assertEqual(call[10]["dialogType"], "Write")
        self.assertEqual(call[8]["replyActor"], "Luz")
        self.assertIn("Luz!", after_reply(call, call[10])["name"])
        cups = lines("s75", 6)
        self.assertTrue(cups[5]["bg"].endswith("/cups.webp"))
        self.assertEqual(script(cups[5])["audio"]["effect"], "cups.mp3")
        self.assertEqual(cups[-1]["name"], "Me, too?")

    def test_keep_the_sheets_dry_until_the_cloud_reaches_the_right_plants(self):
        self.assertEqual(list(sequence("g_cloud_on_a_string")), ["choice", "words", "search", "write"])
        self.assertNotIn("/02.webp", json.dumps(scene("s77", 1)))
        self.assertEqual(accepted(lines("s77", 3)[4]), {"wait please"})
        hill = lines("s77", 4)
        self.assertEqual(script(hill[5])["audio"]["effect"], "wind.mp3")
        step = script(hill[8])
        self.assertEqual(step["search"]["targets"], ["pots"])
        self.hit(step, [(117, 278, "sheets"), (410, 227, "water"), (565, 288, "pots"),
                        (697, 441, "pots"), (91, 435, "yard")])
        self.assertEqual(step["onMiss"], {"sheets": "dry", "water": "wet", "*": "down"})
        self.assertEqual(set(step["onMiss"].values()), {script(r)["id"] for r in hill[9:12]})
        garden = lines("s77", 5)
        self.assertEqual(garden[4]["replyActor"], "Oskar")
        self.assertEqual(after_reply(garden, garden[4])["name"], "With pleasure!")
        final = lines("s77", 6)
        self.assertEqual(script(final[0])["audio"]["effect"], "rain.mp3")
        self.assertEqual(final[1]["optionalCardEffects"]["enter"]["type"], "float")
        self.assertIn("another ride, please", final[-1]["name"])


class AVoiceInThePocket(unittest.TestCase):
    def test_ama_asks_about_the_bird_then_names_a_new_owner(self):
        self.assertEqual(list(sequence("g_pocket_hello")), ["choice", "words", "talk", "write", "search"])
        self.assertIn("Esi", lines("s76", 1)[3]["name"])
        self.assertIn("Ama's", lines("s76", 1)[5]["name"])
        one = lines("s76", 2)[4]
        self.assertEqual(accepted(one), {"from my pocket"})
        third = scene("s76", 3)
        surprise = third["items"]
        self.assertTrue(third["bg"].endswith("/pocket.webp"))
        self.assertNotIn("Kiki", json.dumps(surprise[:2]))
        self.assertTrue(surprise[2]["bg"].endswith("/03.webp"))
        self.assertEqual(surprise[2]["optionalCardEffects"]["enter"]["type"], "slide")
        self.assertEqual(" ".join(script(surprise[3])["words"]), "Whose parrot is this?")
        self.assertEqual(surprise[6]["name"], "Nothing!")
        self.assertIn("button", surprise[7]["name"])
        fifth = lines("s76", 5)
        for task in [one, surprise[3], fifth[2]]:
            self.assertEqual(task["replyActor"], "Ama")
            self.assertEqual(script(task)["mistakes"]["hintAfter"], 2)
        answers = writing("s76", 5)
        for good in ["It's Esi's!", "My sister's!", "It belongs to my little sister.",
                     "The button is Esi's.", "This belongs to my sister."]:
            self.assertIn(answer_key(good), answers)
        for bad in ["My sister.", "It's Esi.", "It's your sister's.", "It's Kiki's."]:
            self.assertNotIn(answer_key(bad), answers)
        self.assertIn("Kiki", after_reply(fifth, fifth[2])["name"])

    def test_find_the_missing_button_before_the_parrot_says_nothing_again(self):
        d = scene("s76", 6)
        self.assertTrue({"search", "resume", "reactions", "mistakes"}.issubset(d["requiredStoryFeatures"]))
        r = d["items"]
        self.assertEqual(script(r[0])["audio"]["effect"], "flap.mp3")
        task = script(r[1])
        board = task["search"]
        self.assertEqual((board["width"], board["height"]), (768, 512))
        self.assertEqual(board["targets"], ["gap"])
        self.assertEqual(task["mistakes"]["hintAfter"], 2)
        self.assertEqual(set(task["onMiss"].values()), {script(r[2])["id"], script(r[3])["id"], script(r[4])["id"]})
        self.assertNotIn("sewn.webp", json.dumps([d["bg"], d["actors"], r[:5]]))
        self.assertTrue(r[5]["bg"].endswith("/sewn.webp"))
        self.assertEqual(script(r[5])["audio"], {"effect": "stitch.mp3", "pauseMs": 1370})
        self.assertEqual(r[5]["optionalCardEffects"]["enter"]["type"], "pulse")
        self.assertEqual(r[-2]["name"], "Nothing! Nothing!")
        self.assertEqual(r[-1]["name"], "Esi, count your buttons.")
        spots = board["spots"]
        self.assertEqual(sum(s["w"] * s["h"] for s in spots), 768 * 512)
        for x, y, expected in [(384, 260, "gap"), (384, 105, "full"), (384, 404, "below"),
                               (146, 318, "row"), (624, 316, "row")]:
            slot, = (s["id"] for s in spots if s["x"] <= x < s["x"] + s["w"] and s["y"] <= y < s["y"] + s["h"])
            actual = slot if slot == "gap" else task["onMiss"].get(slot, task["onMiss"]["*"])
            self.assertEqual(actual, expected)


class AStoveLearnsToStop(unittest.TestCase):
    def test_no_pies_or_stove_in_the_first_frame_then_two_movements_to_choose_from(self):
        self.assertEqual(list(sequence("g_stove_on_skates")), ["choice", "words", "identify", "talk", "write"])
        intro = scene("s78", 1)
        self.assertNotIn("Stove", json.dumps(intro["actors"]))
        self.assertNotIn("/02.webp", json.dumps(intro))
        self.assertEqual(intro["items"][3]["actor"], "Skater")
        self.assertTrue(intro["items"][1]["image"].endswith("/skates.webp"))
        lesson = lines("s78", 2)
        self.assertIn("can't see behind me", lesson[5]["name"])
        self.assertEqual(accepted(lesson[6]), {answer_key("Let's practice turns.")})
        tree = lines("s78", 3)
        self.assertEqual(script(tree[3])["words"], ["Turn", "left!"])
        scene4 = scene("s78", 4)
        self.assertIn("identify", scene4["requiredStoryFeatures"])
        self.assertTrue(scene4["bg"].endswith("/mitten.webp"))
        rows = scene4["items"]
        self.assertNotIn("/04.webp", json.dumps([scene4["actors"], rows[:3]]))
        self.assertNotIn("replyActor", rows[1])
        step = script(rows[1])
        board = step["puzzle"]
        self.assertEqual(board["kind"], "identify")
        self.assertEqual(board["answer"], "Jump!")
        self.assertEqual({e["name"]: e["image"].split("/")[-1] for e in board["entries"]},
                         {"Jump!": "jump.webp", "Skate backward!": "back.webp"})
        self.assertEqual(step["onMiss"], script(rows[2])["id"])
        self.assertIn("eyes", rows[2]["name"])
        self.assertEqual(step["mistakes"]["hintAfter"], 2)
        flight = after_reply(rows, rows[1])
        self.assertEqual(flight["optionalCardEffects"]["enter"]["type"], "float")
        self.assertTrue(flight["bg"].endswith("/04.webp"))
        self.assertEqual(script(flight)["audio"], {"effect": "jump.mp3", "pauseMs": 1250})
        self.assertEqual(script(rows[5])["audio"]["effect"], "skates.mp3")
        self.assertIn("can't stop", rows[-1]["name"])

    def test_reverse_the_direction_and_keep_the_pies_hidden_until_the_door_opens(self):
        fort = lines("s78", 5)
        task = fort[6]
        self.assertEqual(task["replyActor"], "Vera")
        correct = accepted(task)
        self.assertEqual(len(correct), len(task["actions"]))
        for command in ["Turn right!", "Skate to your right!", "Into the snowbank!", "Go for the soft snow!",
                        "Turn right and skate into the snow!", "Slide into the snowbank!", "Quick, turn right!"]:
            self.assertIn(answer_key(command), correct)
        for danger in ["Turn left!", "Go straight ahead!", "Turn right or left!", "Jump over the fort!"]:
            self.assertNotIn(answer_key(danger), correct)
        self.assertNotIn("words", script(task))
        landing = after_reply(fort, task)
        self.assertEqual(script(landing)["audio"], {"effect": "snow.mp3", "pauseMs": 1570})
        self.assertEqual(landing["optionalEffects"][0]["type"], "shake")
        ending = scene("s78", 6)
        rows = ending["items"]
        self.assertNotIn("/pies.webp", json.dumps([ending["actors"], ending["bg"], rows[:3]]))
        self.assertTrue(rows[1]["bg"].endswith("/06.webp"))
        self.assertEqual(rows[1]["optionalEffects"][0]["type"], "snow")
        self.assertTrue(rows[3]["bg"].endswith("/pies.webp"))
        self.assertEqual(script(rows[3])["audio"]["effect"], "pop.mp3")
        self.assertEqual(rows[3]["optionalCardEffects"]["enter"]["type"], "slide")
        self.assertEqual(rows[-1]["name"], "Ask it for a lesson!")


class RiversideCafe(unittest.TestCase):
    def test_separate_plates_let_the_guest_answer(self):
        key = "g_capybara_lunch"
        self.assertEqual(list(sequence(key)), ["choice", "words", "place", "write"])
        first, drink, menu, dishes = (lines("s81", n) for n in (1, 2, 3, 4))
        self.assertIn("salad with onions", first[2]["name"])
        self.assertIn("without sugar", drink[2]["name"])
        self.assertTrue(drink[5]["bg"].endswith("/tracks.webp"))
        self.assertIn("towel", drink[-1]["name"])
        self.assertEqual(script(menu[0])["audio"], {"effect": "tap.mp3", "pauseMs": 980})
        self.assertEqual(menu[0]["optionalCardEffects"]["enter"]["type"], "pulse")
        self.assertEqual(accepted(menu[3]), {"she'd like a salad"})
        self.assertEqual(" ".join(script(dishes[2])["words"]), "Onions on the side, please.")
        self.assertIn("bowl", after_reply(dishes, dishes[2])["name"])
        self.assertNotIn("replyActor", dishes[5])
        game = script(dishes[5])
        board = game["puzzle"]
        self.assertEqual(board["kind"], "place")
        self.assertEqual(game["mistakes"]["hintAfter"], 2)
        self.assertEqual(game["onMiss"], script(dishes[6])["id"])
        self.assertIn("whole bowl of onions", dishes[6]["name"])
        cards = {x["name"]: x["image"].split("/")[-1] for x in board["options"]}
        self.assertEqual(cards, {"Lettuce": "salad.webp", "Onions": "onions.webp"})
        slots = {s["name"]: s["answer"] for s in board["slots"]}
        ui = audit.read("module/g_capybara_lunch.json")["storyTranslations"]
        for name in [*slots, *cards, board["hint"]]:
            self.assertEqual(set(ui[name]), audit.LANGS)
        wins = [x for x in itertools.permutations(cards) if list(x) == list(slots.values())]
        self.assertEqual(wins, [("Lettuce", "Onions")])
        self.assertEqual(list(slots), ["Bowl", "Small plate"])
        self.assertTrue(after_reply(dishes, dishes[5])["bg"].endswith("/04.webp"))
        self.assertTrue(dishes[8]["bg"].endswith("/away.webp"))
        self.assertEqual(dishes[8]["optionalCardEffects"]["enter"]["type"], "slide")
        self.assertEqual(script(dishes[8])["audio"], {"effect": "plate.mp3", "pauseMs": 1270})

    def test_leave_out_the_onions_then_count_the_towels(self):
        task = lines("s81", 5)[1]
        answers = accepted(task)
        self.assertEqual(len(task["actions"]), len(answers))
        self.assertEqual(task["meta"], "sentenceCheck")
        self.assertEqual(script(task)["mistakes"]["hintAfter"], 2)
        self.assertNotIn("without onions", task["name"])
        self.assertNotIn("words", script(task))
        for yes in ["Salad, no onions.", "A salad without onions, please.",
                    "She'd like a green salad with no onions.", "Can she have a salad without onions?",
                    "No onions in her salad.", "A salad, hold the onions.", "She'll have a salad without onions."]:
            self.assertIn(answer_key(yes), answers)
        for no in ["She'd like a salad.", "No onions.", "A salad with onions.",
                   "A salad with onions on the side.", "Soup without onions."]:
            self.assertNotIn(answer_key(no), answers)
        for n in range(1, 6):
            chapter = scene("s81", n)
            self.assertNotIn("/06.webp", json.dumps(chapter))
            for row in chapter["items"]:
                if row["actions"]:
                    self.assertEqual(row["replyActor"], "Joana")
                self.assertNotIn(answer_key(row["name"]), answers)
        end = scene("s81", 6)
        self.assertNotIn("/06.webp", json.dumps([end["actors"], end["bg"], end["items"][0]]))
        guests = end["items"][1]
        self.assertEqual(guests["optionalCardEffects"]["enter"]["type"], "ripple")
        self.assertEqual(script(guests)["audio"], {"effect": "splash.mp3", "pauseMs": 1710})
        self.assertEqual(end["items"][-1]["name"], "Five more towels.")


class FifteenthGroup(unittest.TestCase):
    def test_independent_answers_and_near_misses(self):
        for folder, chapter, correct, wrong in [
            ("s75", 5, "Go straight until you reach the blue boat, then turn left.", "Go straight, then turn right."),
            ("s76", 5, "I think it's Esi's.", "I think it's Kiki's."),
            ("s77", 5, "Please rain now!", "Rain on the sheets, please!"),
            ("s78", 5, "Turn right and stop in the snow!", "Turn left and stop in the snow!"),
            ("s81", 5, "She wants salad without onions.", "She wants salad with onions."),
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
        for key in ["g_boat_tickets", "g_pocket_hello", "g_cloud_on_a_string",
                    "g_stove_on_skates", "g_capybara_lunch"]:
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
