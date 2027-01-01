"""Playable clues, consequences and independent replies in the sixteenth group."""
import itertools
import json
import unittest

import check_story_translations as audit
from story_actions import sequence
from test_story_actions import accepted, lines, scene, script, writing
from test_story_genres import after_reply, answer_key


class RightShoe(unittest.TestCase):
    def test_explain_both_steps_then_try_one_shoe(self):
        self.assertEqual(list(sequence("g_left_shoes")), ["choice", "words", "write", "search", "search"])
        rows = lines("s83", 5)
        self.assertEqual(rows[4]["replyActor"], "Rosa")
        self.assertEqual(after_reply(rows, rows[4]), rows[6])
        self.assertEqual(rows[6]["actor"], "Luis")
        step = script(rows[6])
        board = step["search"]
        self.assertEqual(board["targets"], ["right"])
        self.assertEqual((board["width"], board["height"]), (768, 512))
        self.assertEqual(sum(s["w"] * s["h"] for s in board["spots"]), 768 * 512)
        self.assertEqual(step["mistakes"]["hintAfter"], 2)
        for x, y, zone in [(150, 155, "left"), (615, 160, "right"), (380, 375, "button"),
                           (377, 255, "hinge"), (444, 155, "slot")]:
            entry, = (s["id"] for s in board["spots"] if s["x"] <= x < s["x"] + s["w"]
                      and s["y"] <= y < s["y"] + s["h"])
            self.assertEqual(entry, zone)
        self.assertEqual(set(step["onMiss"].values()), {script(r)["id"] for r in rows[7:10]})
        self.assertEqual(step["onMiss"]["button"], "early")
        self.assertIn("another left shoe", rows[7]["name"])
        self.assertIn("right spot", rows[11]["name"])
        moved = script(rows[10])
        self.assertEqual(moved["search"]["targets"], ["button"])
        self.assertNotEqual(moved["search"]["image"], board["image"])
        self.assertEqual(moved["onMiss"], script(rows[11])["id"])

    def test_click_after_lever_and_open_warehouse_on_the_punch_line(self):
        trial = lines("s83", 5)
        self.assertEqual([script(row)["audio"]["effect"] for row in trial[10:13:2]], ["lever.mp3", "click.mp3"])
        self.assertEqual(trial[12]["optionalCardEffects"]["enter"]["type"], "pulse")
        finish = scene("s83", 6)
        final = finish["items"]
        self.assertTrue(finish["bg"].endswith("/right.webp"))
        self.assertNotIn("/06.webp", json.dumps([finish["actors"], final[:-1]]))
        self.assertIn("299", final[2]["name"])
        self.assertEqual(final[-1]["name"], "Take your pick.")
        self.assertTrue(final[-1]["bg"].endswith("/06.webp"))
        self.assertEqual(final[-1]["optionalCardEffects"]["enter"]["type"], "curtain")


class RecipeHats(unittest.TestCase):
    def test_read_the_recipe_and_give_the_children_their_jobs(self):
        key = "g_recipe_hats"
        self.assertEqual(list(sequence(key)), ["choice", "pour", "words", "write", "recipe", "write"])
        milk, eggs, halves = (lines("s82", n) for n in (2, 4, 5))
        self.assertEqual(accepted(milk[1]), {"how much milk do we have"})
        self.assertIn("eggs", milk[2]["name"])
        self.assertEqual(script(eggs[0])["audio"], {"effect": "rustle.mp3", "pauseMs": 880})
        self.assertEqual(eggs[0]["optionalCardEffects"]["enter"]["type"], "pageTurn")
        self.assertEqual(" ".join(script(eggs[6])["words"]), "How many eggs do we need?")
        self.assertIn("Three!", after_reply(eggs, eggs[6])["name"])
        self.assertEqual(halves[0]["optionalCardEffects"]["enter"]["type"], "slide")
        quantity = accepted(halves[3])
        self.assertEqual(len(halves[3]["actions"]), len(quantity))
        for yes in ["Half a cup.", "We need half a cup of sugar.", "One-half cup.", "½ a cup of sugar"]:
            self.assertIn(answer_key(yes), quantity)
        self.assertFalse({"half", "one spoonful", "two cups of sugar"} & quantity)
        # The engine drops slashes in written replies, so "1/2" also matches "12".
        self.assertIn("Spell out", halves[3]["name"])
        self.assertFalse(any("12" in form.replace("/", "") for form in quantity))
        self.assertEqual(script(halves[3])["onMiss"], script(halves[4])["id"])
        self.assertIn("Half a cup, one spoonful. Sugar, cocoa.", halves[4]["name"])
        self.assertIn("Lola brings the cocoa", after_reply(halves, halves[3])["name"])
        self.assertNotIn("replyActor", halves[6])
        board = script(halves[6])["puzzle"]
        self.assertEqual(board["kind"], "recipe")
        self.assertEqual(set(board["options"]), {"Egg", "Spoonful of cocoa"})
        slots = {s["name"]: (s["answer"], s["count"]) for s in board["slots"]}
        self.assertEqual(slots, {"Tim": ("Egg", 3), "Lola": ("Spoonful of cocoa", 1)})
        ui = audit.read("module/g_recipe_hats.json")["storyTranslations"]
        for name in [*slots, *board["options"], board["hint"]]:
            self.assertEqual(set(ui[name]), audit.LANGS)
        self.assertEqual(script(halves[6])["onMiss"],
                         {r["actor"]: script(r)["id"] for r in halves[7:9]})
        self.assertIn("One egg", halves[7]["name"])
        self.assertIn("spoonful of cocoa", halves[8]["name"])
        oven = halves[9]
        self.assertEqual(script(oven)["audio"], {"effect": "spoon.mp3", "pauseMs": 1330})

    def test_ask_about_mugs_before_the_bell_and_the_hat_reveal(self):
        end = scene("s82", 6)
        self.assertTrue(end["bg"].endswith("/bake.webp"))
        for actor in end["actors"]:
            self.assertIn("/img/", actor["image"])
        rows = end["items"]
        task = rows[1]
        self.assertEqual((task["meta"], task["replyActor"]), ("sentenceCheck", "Maya"))
        self.assertNotIn("how many", task["name"].lower())
        self.assertNotIn("words", script(task))
        self.assertEqual(script(task)["mistakes"]["hintAfter"], 2)
        choices = accepted(task)
        self.assertEqual(len(choices), len(task["actions"]))
        for yes in ["How many mugs do we need?", "How many cups should I get?",
                    "Dina, how many mugs should I bring?", "How many?"]:
            self.assertIn(answer_key(yes), choices)
        for no in ["How much mugs?", "Eight.", "How many eggs?", "How much hot chocolate?"]:
            self.assertNotIn(answer_key(no), choices)
        self.assertEqual(script(task)["onMiss"], script(rows[2])["id"])
        self.assertIn("two little ones", after_reply(rows, task)["name"])
        self.assertEqual(script(rows[4])["audio"], {"effect": "bell.mp3", "pauseMs": 1710})
        self.assertNotIn("/06.webp", json.dumps(rows[:7]))
        self.assertTrue(rows[4]["bg"].endswith("/ready.webp"))
        self.assertTrue(rows[7]["bg"].endswith("/06.webp"))
        self.assertEqual(rows[7]["optionalCardEffects"]["enter"]["type"], "curtain")
        self.assertIn("recipes", rows[-2]["name"])
        self.assertIn("napkins", rows[-1]["name"])
        self.assertFalse(any(r["actions"] for r in rows[4:]))


class TravelingCat(unittest.TestCase):
    def test_the_receipt_and_the_tag_refer_to_different_tents(self):
        self.assertEqual(list(sequence("g_tent_for_two")), ["talk", "choice", "words", "place", "write"])
        intro = scene("s85", 2)
        rows = intro["items"]
        self.assertNotIn("/02.webp", json.dumps([intro["bg"], intro["actors"], rows[:3]]))
        self.assertTrue(rows[3]["bg"].endswith("/02.webp"))
        self.assertEqual(rows[3]["optionalCardEffects"]["enter"]["type"], "slide")
        self.assertEqual(script(rows[3])["audio"], {"effect": "cat.mp3", "pauseMs": 1590})
        self.assertEqual(script(rows[5])["audio"], {"effect": "zip.mp3", "pauseMs": 1160})
        counter = lines("s85", 3)
        self.assertEqual(accepted(counter[2]), {"it's too small for us"})
        self.assertIn("refund", after_reply(counter, counter[2])["name"])
        self.assertEqual(" ".join(script(counter[5])["words"]), "Can I have a refund?")
        self.assertIn("receipt", after_reply(counter, counter[5])["name"])
        rows = lines("s85", 4)
        self.assertIn("Full-size tent for two", rows[1]["name"])
        self.assertIn("Miniature display model", rows[2]["name"])
        self.assertEqual(rows[2]["optionalCardEffects"]["enter"]["type"], "flip")
        self.assertEqual(script(rows[2])["audio"], {"effect": "paper.mp3", "pauseMs": 1240})
        self.assertNotIn("replyActor", rows[3])
        step = script(rows[3])
        game = step["puzzle"]
        self.assertEqual(game["kind"], "place")
        self.assertEqual(step["mistakes"]["hintAfter"], 2)
        options = {x["name"]: x["image"].split("/")[-1] for x in game["options"]}
        self.assertEqual(options, {"Large tent": "full.webp", "Tiny tent": "model.webp"})
        slots = {s["name"]: s["answer"] for s in game["slots"]}
        self.assertEqual(slots, {"Receipt": "Large tent", "Tag": "Tiny tent"})
        self.assertEqual([p for p in itertools.permutations(options) if p == tuple(slots.values())],
                         [("Large tent", "Tiny tent")])
        self.assertEqual(step["onMiss"], script(rows[4])["id"])
        self.assertTrue(rows[4]["image"].endswith("/model.webp"))
        self.assertIn("window", after_reply(rows, rows[3])["name"])
        self.assertIn("exchange", rows[-1]["name"])

    def test_change_the_request_before_the_cat_claims_the_whole_tent(self):
        rows = lines("s85", 5)
        request = rows[2]
        self.assertTrue(scene("s85", 5)["bg"].endswith("/04.webp"))
        self.assertTrue(rows[1]["bg"].endswith("/05.webp"))
        self.assertEqual(rows[1]["optionalCardEffects"]["enter"]["type"], "slide")
        self.assertIn("tonight", request["name"])
        self.assertEqual(request["meta"], "sentenceCheck")
        self.assertEqual(request["replyActor"], "Pia")
        self.assertNotIn("exchange", request["name"])
        self.assertNotIn("words", script(request))
        answers = accepted(request)
        self.assertEqual(len(answers), len(request["actions"]))
        for yes in ["I'd like to exchange it.", "Could I exchange this for the full-size one?",
                    "Could I get a bigger tent instead?", "I would like to exchange this for the big one.",
                    "An exchange, please.", "Can I please exchange it?", "Can I get a bigger tent?"]:
            self.assertIn(answer_key(yes), answers)
        for no in ["Can I have a refund?", "It's too small.", "Can I exchange it for a smaller one?",
                   "I want my money back.", "It's my cat."]:
            self.assertNotIn(answer_key(no), answers)
        self.assertIn("set it up", after_reply(rows, request)["name"])
        for n in range(1, 6):
            self.assertNotIn("/06.webp", json.dumps(scene("s85", n)))
        end = scene("s85", 6)
        rows = end["items"]
        self.assertTrue(end["bg"].endswith("/camp.webp"))
        self.assertNotIn("/06.webp", json.dumps([rows[:2], end["actors"]]))
        self.assertEqual(script(rows[0])["audio"], {"effect": "meow.mp3", "pauseMs": 1590})
        self.assertTrue(rows[2]["bg"].endswith("/06.webp"))
        self.assertEqual(rows[2]["optionalCardEffects"]["enter"]["type"], "curtain")
        self.assertEqual(rows[-1]["name"], "…and his tail.")


class TheMovingDate(unittest.TestCase):
    def test_hear_the_booking_and_ask_for_the_complete_date(self):
        self.assertEqual(list(sequence("g_moving_day")), ["choice", "words", "talk", "write", "identify"])
        for n in range(1, 7):
            for actor in scene("s86", n)["actors"]:
                self.assertEqual(actor["image"], f"/story/s86/img/{actor['id'].lower()}.webp")
        self.assertEqual(script(lines("s86", 1)[1])["audio"], {"effect": "bell.mp3", "pauseMs": 1710})
        call = lines("s86", 3)
        self.assertEqual((script(call[3])["listen"], call[3]["name"]), ("call", "May sixth."))
        self.assertEqual(accepted(call[3]), {"did you say may sixth"})
        self.assertIn("5/6", call[6]["name"])
        dates = lines("s86", 4)
        self.assertIn("June 5", dates[3]["name"])
        self.assertEqual(" ".join(script(dates[5])["words"]), "I need the truck on June fifth.")
        rows = lines("s86", 5)
        self.assertIn("the fifth", rows[0]["name"])
        self.assertNotIn("June", rows[0]["name"])
        ask = rows[4]
        self.assertEqual((ask["replyActor"], ask["meta"], ask["dialogType"]), ("Max", "sentenceCheck", "Write"))
        self.assertNotIn("words", script(ask))
        answers = accepted(ask)
        self.assertEqual(len(answers), len(ask["actions"]))
        for yes in ("Could you repeat the full date?", "Can you say the month and day again?",
                    "Could you repeat the date, including the month?", "The full date, please.",
                    "Could you please repeat the month and day?", "Can you say the day and month again?",
                    "What’s the full date again?"):
            self.assertIn(answer_key(yes), answers)
        for no in ("June fifth.", "May sixth.", "The fifth?", "What month?", "What day?",
                   "I need the truck on June fifth.", "Did you say June fifth?"):
            self.assertNotIn(answer_key(no), answers)
        self.assertEqual(script(ask)["onMiss"], script(rows[5])["id"])
        confirmation = after_reply(rows, ask)
        self.assertEqual((confirmation["actor"], confirmation["name"]),
                         ("Dispatcher", "June fifth. I'll write out the month this time."))

    def test_mixing_up_month_and_day_has_a_different_retry_from_moving_a_day_late(self):
        rows = lines("s86", 5)
        self.assertEqual(scene("s86", 5)["bg"], "/story/s86/bg/04.webp")
        for n in (4, 5):
            self.assertNotIn("/05.webp", json.dumps(scene("s86", n)))
            self.assertNotIn("table.webp", json.dumps(scene("s86", n)))
        self.assertNotIn("replyActor", rows[7])
        step = script(rows[7])
        board = step["puzzle"]
        self.assertEqual((board["kind"], board["answer"]), ("identify", "June 5"))
        self.assertEqual({e["name"]: e["image"].split("/")[-1] for e in board["entries"]},
                         {"May 6": "may6.webp", "June 5": "june5.webp", "June 6": "june6.webp"})
        self.assertEqual(step["onMiss"], {"May 6": script(rows[8])["id"], "June 6": script(rows[9])["id"]})
        self.assertIn("day first", rows[8]["name"])
        self.assertIn("a day earlier", rows[9]["name"])
        self.assertEqual(step["mistakes"]["hintAfter"], 2)
        self.assertIn("I'll be ready", rows[8 + len(step["onMiss"])]["name"])
        end = lines("s86", 6)
        self.assertEqual([row["bg"].split("/")[-1] for row in end if row.get("bg")],
                         ["table.webp", "06.webp", "cup.webp"])
        self.assertEqual(script(end[0])["audio"], {"effect": "papertruck.mp3", "pauseMs": 1680})
        self.assertEqual(end[0]["optionalCardEffects"]["enter"]["type"], "slide")
        self.assertEqual(script(end[2])["audio"], {"effect": "cart.mp3", "pauseMs": 1860})
        self.assertEqual(end[2]["optionalCardEffects"]["enter"]["target"], "illustration")
        self.assertIn("kitchen", lines("s86", 2)[1]["name"])
        self.assertEqual(end[-1]["name"], "The kitchen. If you're done with it.")


class BubblesInTheHall(unittest.TestCase):
    def test_find_the_detail_that_mia_remembers(self):
        d = scene("s87", 3)
        self.assertTrue({"search", "resume", "mistakes", "reactions"}.issubset(d["requiredStoryFeatures"]))
        rows = d["items"]
        self.assertIn("hand washing a plate", lines("s87", 2)[-1]["name"])
        self.assertNotIn("replyActor", rows[0])
        task = script(rows[0])
        board = task["search"]
        self.assertEqual((board["width"], board["height"]), (768, 512))
        self.assertEqual(board["targets"], ["hand"])
        self.assertEqual(task["mistakes"]["hintAfter"], 2)
        self.assertEqual(set(task["onMiss"].values()), {script(r)["id"] for r in rows[1:4]})
        self.assertNotIn("id", script(rows[4]))
        self.assertNotIn("yellow", rows[4]["name"])
        spots = board["spots"]
        self.assertEqual(sum(s["w"] * s["h"] for s in spots), 768 * 512)
        for a, b in itertools.combinations(spots, 2):
            self.assertTrue(any(p[axis] + p[size] <= q[axis] for axis, size in (("x", "w"), ("y", "h"))
                                for p, q in ((a, b), (b, a))))
        for x, y, expected in [(210, 330, "hand"), (247, 292, "hand"), (160, 388, "hand"),
                               (225, 251, "both"), (290, 332, "both"), (535, 334, "both"),
                               (550, 260, "box"), (449, 402, "box"), (22, 22, "closer")]:
            slot, = (s["id"] for s in spots if s["x"] <= x < s["x"] + s["w"] and s["y"] <= y < s["y"] + s["h"])
            actual = slot if slot == "hand" else task["onMiss"].get(slot, task["onMiss"]["*"])
            self.assertEqual(actual, expected)

    def test_explain_the_mixup_before_the_duck_swims_past(self):
        key = "g_bubbles_in_the_hall"
        self.assertEqual(list(sequence(key)), ["search", "choice", "words", "write"])
        third, fourth, fifth = (lines("s87", n) for n in (3, 4, 5))
        self.assertEqual(accepted(third[5]), {"i used the yellow bottle"})
        self.assertIn("dish soap", after_reply(third, third[5])["name"])
        self.assertEqual(" ".join(script(fourth[4])["words"]), "I loaded the dishwasher.")
        self.assertEqual(script(after_reply(fourth, fourth[4]))["audio"], {"effect": "pour.mp3", "pauseMs": 1400})
        for task in (third[5], fourth[4], fifth[2]):
            self.assertEqual(task["replyActor"], "Mia")
            self.assertEqual(script(task)["mistakes"]["hintAfter"], 2)
        answers = writing("s87", 5)
        self.assertEqual(len(answers), len(fifth[2]["actions"]))
        for good in ("I used dish soap in the dishwasher.", "I put dish soap in the dishwasher.",
                     "I poured some dish soap into the dishwasher by mistake.",
                     "I accidentally added dish soap to the dishwasher."):
            self.assertIn(answer_key(good), answers)
        for bad in ("I put soap in the dishwasher.", "I used the yellow bottle.",
                    "I use dish soap in the dishwasher.", "I put dish soap in the sink."):
            self.assertNotIn(answer_key(bad), answers)
        self.assertEqual(after_reply(fifth, fifth[2])["name"], "I'm sorry.")
        self.assertEqual(script(fifth[6])["audio"], {"effect": "squeak.mp3", "pauseMs": 1190})
        self.assertEqual(fifth[6]["optionalCardEffects"]["enter"]["type"], "float")
        self.assertEqual(fifth[7]["actor"], "Dan")
        self.assertIn("duck", fifth[7]["name"])
        self.assertIn("swam", fifth[8]["name"])

    def test_save_the_lifeguard_for_the_reveal(self):
        chapters = audit.read("module/g_bubbles_in_the_hall.json")["storyChapters"]
        for n, chapter in enumerate(chapters, 1):
            d = scene("s87", n)
            self.assertEqual(d["bg"], chapter["bgimg"])
            for actor in d["actors"]:
                portrait = "home" if n == 6 and actor["id"] == "Mia" else actor["id"].lower()
                self.assertEqual(actor["image"], f"/story/s87/img/{portrait}.webp")
        self.assertTrue(d["bg"].endswith("/clean.webp"))
        rows = d["items"]
        self.assertNotIn("06.webp", json.dumps([chapters, d["actors"], rows[:3]]))
        self.assertTrue(rows[3]["bg"].endswith("/06.webp"))
        self.assertEqual(rows[3]["name"], "Another duck?")
        self.assertEqual(rows[3]["optionalCardEffects"]["enter"]["type"], "pulse")
        self.assertIn("lifeguard", rows[-1]["name"])


class SixteenthGroup(unittest.TestCase):
    def test_independent_answers_and_near_misses(self):
        for folder, chapter, correct, wrong in [
            ("s82", 6, "How many mugs do we need?", "How much mugs do we need?"),
            ("s83", 5, "Move the lever to the right, then press the button.", "Press the button first."),
            ("s85", 5, "Can I exchange it?", "Can I have a refund?"),
            ("s86", 5, "Could you repeat the full date?", "June fifth."),
            ("s87", 5, "I put dish soap in the dishwasher.", "I put a tablet in the dishwasher."),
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
        for key in ["g_recipe_hats", "g_left_shoes", "g_tent_for_two",
                    "g_moving_day", "g_bubbles_in_the_hall"]:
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
