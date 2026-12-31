"""Playable clues, consequences and independent replies in the seventeenth group."""
import itertools
import json
import unittest

import check_story_translations as audit
from story_actions import sequence
from test_story_actions import accepted, lines, scene, script, writing
from test_story_genres import after_reply, answer_key


class PepperAndTheMagpie(unittest.TestCase):
    def test_pick_the_groomer_after_the_barbers_question(self):
        self.assertEqual(list(sequence("g_pepper_haircut")), ["choice", "search", "words", "write"])
        self.assertEqual(accepted(lines("s88", 2)[5]), {"we booked a haircut for two o'clock"})
        shops = lines("s88", 3)
        task = script(shops[8])
        self.assertEqual(task["search"]["targets"], ["groomer"])
        self.assertEqual(task["onMiss"]["barber"], "warm")
        self.assertIn("chair", shops[9]["name"])
        self.assertEqual({script(r)["id"] for r in shops[9:]}, set(task["onMiss"].values()))
        spots = task["search"]["spots"]
        self.assertEqual(sum(z["w"] * z["h"] for z in spots), 768 * 512)
        for x, y, zone in [(212, 107, "barber"), (143, 367, "barber"), (572, 120, "groomer"),
                           (512, 334, "groomer"), (399, 324, "flowers"), (555, 476, "curb")]:
            hit, = (z["id"] for z in spots if z["x"] <= x < z["x"] + z["w"]
                    and z["y"] <= y < z["y"] + z["h"])
            self.assertEqual(hit, zone)
        self.assertEqual(script(lines("s88", 4)[0])["audio"]["effect"], "chime.mp3")

    def test_book_an_hour_before_the_photo_and_save_the_chair_for_dad(self):
        self.assertEqual(" ".join(script(lines("s88", 4)[3])["words"]), "Can we move Pepper's appointment?")
        rows = lines("s88", 5)
        self.assertIn("an hour", rows[0]["name"])
        self.assertIn("noon", rows[1]["name"])
        self.assertIn("eleven", after_reply(rows, rows[2])["name"])
        chapter = scene("s88", 6)
        end = chapter["items"]
        self.assertNotIn("/06.webp", json.dumps([chapter["actors"], chapter["bg"], end[:4]]))
        self.assertEqual([r["name"] for r in end[2:4]], ["How many legs?", "Two."])
        self.assertEqual(script(end[3])["audio"]["effect"], "chair.mp3")
        self.assertEqual(end[4]["optionalCardEffects"]["enter"]["type"], "curtain")

    def test_reconstruct_the_fall_before_deciding_if_the_bird_took_the_ring(self):
        self.assertEqual(list(sequence("g_magpie_alibi")), ["place", "choice", "words", "write"])
        chapter = scene("s93", 3)
        shots = chapter["items"]
        self.assertNotIn("/03.webp", json.dumps([chapter["bg"], chapter["actors"], shots[:4]]))
        step = script(shots[0])
        puzzle = step["puzzle"]
        images = {item["name"]: item["image"].split("/")[-1] for item in puzzle["options"]}
        self.assertEqual([images[slot["answer"]] for slot in puzzle["slots"]],
                         ["bench.webp", "edge.webp", "path.webp"])
        self.assertEqual({s["name"] for s in puzzle["slots"]}, set(step["onMiss"]))
        self.assertEqual({script(r)["id"] for r in shots[1:4]}, set(step["onMiss"].values()))
        self.assertTrue(shots[4]["bg"].endswith("/03.webp"))
        self.assertEqual(shots[4]["optionalCardEffects"]["enter"]["type"], "slide")
        self.assertEqual(accepted(shots[5]), {"the ring fell the bird stayed on the branch"})
        self.assertEqual(shots[-1]["actor"], "Magpie")
        self.assertEqual(script(shots[-1])["audio"]["effect"], "call.mp3")

    def test_change_the_question_when_the_witness_becomes_the_finder(self):
        self.assertEqual(" ".join(script(lines("s93", 4)[4])["words"]), "Where did he go?")
        answers = writing("s93", 5)
        self.assertIn("where exactly did you pick it up", answers)
        self.assertFalse(answers & {"where did you see it", "where did he go", "where did you found it"})
        pond = lines("s93", 5)
        self.assertIn("path", after_reply(pond, pond[3])["name"])
        self.assertIn("stars", pond[6]["name"])
        end = lines("s93", 6)
        self.assertTrue(end[-2]["bg"].endswith("/pose.webp"))
        self.assertIn("good side", end[-1]["name"])


class TalkingBag(unittest.TestCase):
    def test_the_chef_appears_after_the_second_bag(self):
        self.assertEqual(list(sequence("g_talking_bag")), ["choice", "words", "write", "search", "letters"])
        first, second, third, fourth = (lines("s90", n) for n in range(1, 5))
        self.assertEqual(script(first[0])["audio"], {"effect": "brakes.mp3", "pauseMs": 1860})
        self.assertEqual((script(second[2])["listen"], second[2]["replyActor"]), ("call", "Lena"))
        self.assertEqual(accepted(second[2]), {"two blue stripes"})
        self.assertIn("handles", second[3]["name"])
        self.assertIn("Last stop!", first[1]["name"])
        self.assertEqual((first[2]["actor"], first[2]["name"]), ("Voice", "One more time!"))
        self.assertIn("Another trip?", first[3]["name"])
        self.assertNotEqual(third[0]["name"], third[1]["name"])
        self.assertIn("Don't forget your", third[1]["name"])
        self.assertIn("driving my bus", third[2]["name"])
        self.assertEqual(third[1]["optionalCardEffects"]["enter"]["type"], "pulse")
        self.assertTrue(third[4]["bg"].endswith("/twins.webp"))
        self.assertNotIn("/04.webp", json.dumps(scene("s90", 3)))
        self.assertTrue(scene("s90", 4)["bg"].endswith("/04.webp"))
        self.assertEqual(" ".join(script(fourth[2])["words"]), "What color are the handles?")
        self.assertEqual(fourth[2]["replyActor"], "Lena")
        self.assertIn("Dark brown", after_reply(fourth, fourth[2])["name"])
        self.assertEqual(fourth[-1]["name"], "My spoons don't do that.")
        self.assertGreater(script(fourth[-1])["audio"]["pauseMs"], 0)

    def test_follow_up_with_a_new_question_before_recognizing_idas_voice(self):
        rows = lines("s90", 5)
        for n in range(1, 7):
            d = scene("s90", n)
            self.assertNotRegex(json.dumps(d, ensure_ascii=False).lower(), r"parrot|попуга|鹦鹉|perroquet|ببغاء")
            if n < 5:
                self.assertNotIn("recorder", json.dumps(d).lower())
            for a in d["actors"]:
                self.assertEqual(a["image"], "/story/s90/img/" + a["id"].lower() + ".webp")
        prompt = rows[3]
        self.assertEqual((prompt["replyActor"], prompt["meta"], prompt["dialogType"]),
                         ("Lena", "sentenceCheck", "Write"))
        self.assertNotIn("recorder", json.dumps(rows[:5]).lower())
        answers = accepted(prompt)
        self.assertEqual(len(answers), len(prompt["actions"]))
        for yes in ("What was in your bag?", "What’s inside?", "What is inside?",
                    "What have you got in your bag?", "Could you describe the contents of your bag?",
                    "Can you tell me what you packed in it?", "What items were in your bag?",
                    "Could you tell me what you had in your bag?", "What did you pack?",
                    "Do you remember what was in your bag?", "What's in yours?"):
            self.assertIn(answer_key(yes), answers)
        for no in ("What color are the handles?", "Does it have two blue stripes?",
                   "Where did you lose your bag?", "What did you had in your bag?"):
            self.assertNotIn(answer_key(no), answers)
        self.assertEqual(script(prompt)["onMiss"], script(rows[4])["id"])
        self.assertIn("voice recorder", after_reply(rows, prompt)["name"])
        self.assertIn("last word", rows[5]["name"])
        self.assertEqual((rows[6]["actor"], rows[6]["name"]), ("Voice", "One more time!"))
        voices = {a["id"]: a["voice"] for a in scene("s90", 5)["actors"]}
        self.assertEqual(voices["Ida"], voices["Voice"])
        self.assertNotIn("effect", script(rows[6])["audio"])
        self.assertEqual(rows[6]["optionalCardEffects"], lines("s90", 3)[1]["optionalCardEffects"])

    def test_idas_clue_works_on_a_still_picture_with_the_sound_off(self):
        rows = lines("s90", 5)
        self.assertEqual(rows[5]["actor"], "Ida")
        self.assertIn("zipper pull always sticks up", rows[5]["name"])
        self.assertNotIn("replyActor", rows[7])
        self.assertIn("zipper pull Ida described", rows[7]["name"])
        self.assertNotIn("right", " ".join(r["name"] for r in rows[5:8]))
        step = script(rows[7])
        board = step["search"]
        self.assertEqual((board["width"], board["height"]), (768, 512))
        self.assertEqual(board["targets"], ["right"])
        self.assertEqual(step["mistakes"]["hintAfter"], 2)
        self.assertEqual(step["onMiss"], {"left": script(rows[8])["id"], "*": script(rows[9])["id"]})
        self.assertEqual((rows[8]["actor"], rows[9]["actor"]), ("Musa", "Ida"))
        self.assertIn("points down", rows[8]["name"])
        self.assertIn("Mine sticks up", rows[9]["name"])
        hint = step["mistakes"]["hint"]
        self.assertIn("on the right points up", hint)
        labels = audit.read("module/g_talking_bag.json")["storyTranslations"]
        self.assertEqual(set(labels[hint]), audit.LANGS)
        self.assertNotIn("Watch the zipper on the right.", labels)
        self.assertEqual(sum(s["w"] * s["h"] for s in board["spots"]), 768 * 512)
        for x, y, zone in [(665, 224, "right"), (696, 171, "right"), (537, 363, "right"),
                           (94, 288, "left"), (162, 347, "left"), (302, 29, "top"), (721, 481, "base")]:
            entry, = (s["id"] for s in board["spots"] if s["x"] <= x < s["x"] + s["w"]
                      and s["y"] <= y < s["y"] + s["h"])
            self.assertEqual(entry, zone)
        self.assertIn("in front of Ida", rows[10]["name"])
        end = scene("s90", 6)
        self.assertTrue(end["bg"].endswith("/recorder.webp"))
        self.assertTrue((audit.ROOT / end["bg"][1:]).is_file())
        final = end["items"]
        self.assertIn("pulls the zipper open", final[0]["name"])
        self.assertEqual(script(final[0])["audio"]["effect"], "zip.mp3")
        self.assertEqual(final[0]["optionalCardEffects"]["enter"]["type"], "curtain")
        self.assertIn("school play", final[1]["name"])
        self.assertIn("turns off the recorder", final[4]["name"])
        self.assertNotIn("Voice", [r["actor"] for r in final])

    def test_ida_finishes_the_line_before_musa_asks_for_an_encore(self):
        end = scene("s90", 6)
        module = audit.read("module/g_talking_bag.json")
        self.assertIn("letters", end["requiredStoryFeatures"])
        final = end["items"]
        self.assertEqual(script(final[4])["audio"]["music"], "")
        self.assertTrue(lines("s90", 3)[1]["name"].startswith(final[5]["name"]))
        task = final[6]
        self.assertFalse(task["actions"])  # The reader synthesizes this action from the letters.
        self.assertNotIn("replyActor", task)
        step = script(task)
        self.assertEqual(step["letters"], "bags")
        self.assertEqual(step["mistakes"]["hintAfter"], 2)
        self.assertEqual(set(module["storyTranslations"][step["letters"]]), audit.LANGS)
        self.assertEqual(script(final[7])["id"], step["onMiss"])
        self.assertIn("two", final[7]["name"])
        self.assertEqual(after_reply(final, task), final[8])
        self.assertIn("Don't forget your bags!", final[8]["name"])
        self.assertTrue(final[8]["bg"].endswith("/06.webp"))
        self.assertNotIn("/06.webp", json.dumps(final[:8]))
        self.assertEqual(script(final[2])["audio"]["effect"], "spoons.mp3")
        self.assertEqual(script(final[2])["audio"], script(final[9])["audio"])
        self.assertIn("clap", final[9]["name"])
        effect = final[9]["optionalCardEffects"]["enter"]
        self.assertEqual((effect["type"], effect["repeat"]), ("pulse", 2))
        self.assertLessEqual(effect["durationMs"] * effect["repeat"], script(final[9])["audio"]["pauseMs"])
        self.assertEqual(script(final[-2])["audio"]["music"], module["apath"])
        self.assertEqual((final[-1]["actor"], final[-1]["name"]), ("Musa", lines("s90", 1)[2]["name"]))


class BackstageCrowns(unittest.TestCase):
    def test_any_paper_crown_will_do(self):
        self.assertEqual(list(sequence("g_frog_crown")), ["choice", "words", "write", "identify"])
        for n in range(1, 7):
            for actor in scene("s92", n)["actors"]:
                self.assertEqual(actor["image"], f"/story/s92/img/{actor['id'].lower()}.webp")
        first = lines("s92", 2)
        self.assertIn("bring me a crown", first[4]["name"])
        self.assertEqual(first[5]["replyActor"], "Nell")
        self.assertEqual(accepted(first[5]), {"no any crown that fits flora"})
        self.assertNotIn("queen's", json.dumps(first[5]["actions"]))
        mirror = lines("s92", 3)
        self.assertEqual(script(mirror[0])["audio"]["effect"], "clink.mp3")
        self.assertIn("red stone", mirror[3]["name"])
        self.assertEqual(mirror[3]["optionalCardEffects"]["enter"]["type"], "shine")
        second = scene("s92", 4)
        trial = second["items"]
        self.assertTrue(second["bg"].endswith("/03.webp"))
        self.assertNotIn("/04.webp", json.dumps([second["actors"], trial[:5]]))
        self.assertTrue(trial[1]["bg"].endswith("/stack.webp"))
        self.assertEqual(trial[3]["replyActor"], "Nell")
        self.assertEqual(" ".join(script(trial[3])["words"]), "Please give Flora a paper crown.")
        new_crown = after_reply(trial, trial[3])
        self.assertTrue(new_crown["bg"].endswith("/04.webp"))
        self.assertEqual(script(new_crown)["audio"]["effect"], "rustle.mp3")
        self.assertEqual(new_crown["optionalCardEffects"]["enter"]["type"], "slide")

    def test_specify_the_crown_before_seeing_the_prop_table(self):
        bell = scene("s92", 5)
        self.assertTrue(bell["bg"].endswith("/curtain.webp"))
        rows = bell["items"]
        self.assertNotIn("/05.webp", json.dumps([bell["actors"], rows[:5]]))
        self.assertIn("stage crown", rows[2]["name"])
        ask = rows[3]
        self.assertEqual((ask["replyActor"], ask["meta"], ask["dialogType"]), ("Nell", "sentenceCheck", "Write"))
        self.assertNotIn("words", script(ask))
        self.assertNotIn("red", " ".join(row["name"] for row in rows[:5]))
        answers = accepted(ask)
        self.assertEqual(len(answers), len(ask["actions"]))
        self.assertTrue(all(any(f"the crown with {article} red" in answer for article in ("a", "the"))
                            for answer in answers))
        for reply in ("Return the crown with the red stone.", "Take the crown with the red jewel back.",
                      "Please put the crown with the red stone back on her cushion.",
                      "Give the crown with the red gem back to the queen."):
            self.assertIn(answer_key(reply), answers)
        for reply in ("Return a crown with the red stone.", "Return the crown with the blue stone.",
                      "Return the crown with the red stone to the palace.", "Please give Flora a paper crown."):
            self.assertNotIn(answer_key(reply), answers)
        next_room = next(a for a in ask["actions"] if a["name"] == "Take the crown with the red stone back to the next room.")
        self.assertIn("соседнюю комнату", next(t["name"] for t in next_room["translates"] if t["lang"] == "ru-RU"))
        self.assertEqual(script(ask)["onMiss"], script(rows[4])["id"])
        self.assertEqual(after_reply(rows, ask), rows[5])

    def test_each_wrong_crown_gets_its_own_reaction_before_the_curtain_rises(self):
        rows = lines("s92", 5)
        step = script(rows[5])
        self.assertNotIn("replyActor", rows[5])
        board = step["puzzle"]
        self.assertEqual((board["kind"], board["answer"]), ("identify", "Red stone"))
        self.assertEqual({e["name"]: e["image"].split("/")[-1] for e in board["entries"]},
                         {"Blue stone": "blue.webp", "Red stone": "red.webp", "Paper crown": "paper.webp"})
        self.assertEqual(step["onMiss"], {"Blue stone": script(rows[6])["id"], "Paper crown": script(rows[7])["id"]})
        self.assertIn("Blue glass", rows[6]["name"])
        self.assertIn("paper crown", rows[7]["name"])
        self.assertEqual(step["mistakes"]["hintAfter"], 2)
        self.assertTrue(rows[8]["bg"].endswith("/cushion.webp"))
        self.assertEqual(script(rows[8])["audio"], {"effect": "velvet.mp3", "pauseMs": 1380})
        final = lines("s92", 6)
        self.assertTrue(final[0]["bg"].endswith("/seated.webp"))
        self.assertEqual(final[0]["optionalCardEffects"]["enter"]["type"], "curtain")
        self.assertEqual(script(final[1])["audio"]["effect"], "applause.mp3")
        self.assertGreater(script(final[2])["audio"]["pauseMs"], 0)
        self.assertEqual(final[3]["actor"], "TomAlarm")
        self.assertIn("another one like it", final[4]["name"])


class FiveMinuteMarket(unittest.TestCase):
    def test_put_the_three_clues_back_on_the_ticket(self):
        key = "g_five_minute_market"
        self.assertEqual(list(sequence(key)), ["choice", "place", "words", "write"])
        self.assertIn("once a year", lines("s94", 1)[-1]["name"])
        self.assertIn("washed off", lines("s94", 2)[-1]["name"])
        rows = lines("s94", 3)
        self.assertTrue(rows[1]["bg"].endswith("/star.webp"))
        self.assertIn("a Saturday", rows[2]["name"])
        self.assertEqual(accepted(rows[3]), {"on the first saturday"})
        self.assertIn("tomorrow", after_reply(rows, rows[3])["name"])
        self.assertNotIn("replyActor", rows[8])
        step = script(rows[8])
        board = step["puzzle"]
        self.assertEqual(board["kind"], "place")
        cards = {c["name"]: c["image"].split("/")[-1] for c in board["options"]}
        self.assertEqual(cards, {"Rising sun": "dawn.webp", "White flowers": "flowers.webp", "Star": "star.webp"})
        pairs = {s["name"]: s["answer"] for s in board["slots"]}
        self.assertEqual(pairs, {"in May": "White flowers", "on the first Saturday": "Star", "at dawn": "Rising sun"})
        outcomes = []
        for arrangement in itertools.permutations(cards):
            miss = next((key for key, name in zip(pairs, arrangement) if pairs[key] != name), None)
            outcomes.append(step["onMiss"][miss] if miss else "done")
        self.assertCountEqual(outcomes, ["lily"] * 4 + ["week", "done"])
        self.assertEqual([script(r)["id"] for r in rows[9:11]], ["lily", "week"])
        self.assertIn("wake up", rows[11]["name"])
        self.assertEqual(step["mistakes"]["hintAfter"], 2)
        ui = audit.read("module/g_five_minute_market.json")["storyTranslations"]
        for name in [*pairs, *cards, board["hint"]]:
            self.assertEqual(set(ui[name]), audit.LANGS)

    def test_from_setting_the_alarm_to_inviting_someone_next_year(self):
        clock = lines("s94", 4)
        self.assertIn("hands are stuck", clock[1]["name"])
        self.assertEqual(" ".join(script(clock[3])["words"]), "Wake me up at dawn.")
        self.assertIn("wake up the clock", after_reply(clock, clock[3])["name"])
        market = lines("s94", 5)
        self.assertIn("little sister", market[4]["name"])
        task = market[6]
        self.assertEqual((task["meta"], task["dialogType"], task["replyActor"]), ("sentenceCheck", "Write", "Nell"))
        self.assertNotIn("words", script(task))
        answers = accepted(task)
        self.assertEqual(len(answers), len(task["actions"]))
        for yes in ("Come at dawn on the first Saturday in May.", "Meet me on the first Saturday of May at sunrise.",
                    "The market opens on the first Saturday in May when the sun comes up.",
                    "Come next year on the first Saturday in May at dawn."):
            self.assertIn(answer_key(yes), answers)
        for no in ("At dawn.", "Come at noon on the first Saturday in May.", "Come on the first Saturday in May.",
                   "Come at dawn on the last Saturday in May.", "Come at dawn on the first Saturday."):
            self.assertNotIn(answer_key(no), answers)
        self.assertEqual(script(task)["onMiss"], script(market[7])["id"])
        self.assertEqual(market[7]["actor"], "Vendor")
        self.assertEqual(after_reply(market, task)["name"], "See you both then!")

    def test_hide_sleeping_chip_until_the_snore(self):
        self.assertEqual(script(lines("s94", 1)[0])["audio"], {"effect": "rain.mp3", "pauseMs": 1950})
        scene5 = scene("s94", 5)
        self.assertEqual({a["id"] for a in scene5["actors"]}, {"Nell", "Vendor"})
        self.assertTrue(scene5["bg"].endswith("/rise.webp"))
        shop = scene5["items"]
        self.assertEqual(shop[0]["optionalEffects"][0]["type"], "sunbeams")
        self.assertEqual(script(shop[0])["audio"], {"effect": "timer.mp3", "pauseMs": 1750})
        self.assertTrue(shop[1]["bg"].endswith("/05.webp"))
        self.assertEqual(shop[1]["optionalCardEffects"]["enter"]["type"], "curtain")
        self.assertIn("five minutes", shop[3]["name"])
        tree = scene("s94", 6)
        self.assertTrue(tree["bg"].endswith("/tree.webp"))
        end = tree["items"]
        self.assertNotIn("/06.webp", json.dumps([tree["actors"], end[:2]]))
        self.assertEqual(script(end[0])["audio"], {"effect": "wings.mp3", "pauseMs": 1490})
        self.assertTrue(end[2]["bg"].endswith("/06.webp"))
        self.assertEqual(script(end[2])["audio"], {"effect": "snore.mp3", "pauseMs": 2140})
        self.assertEqual(end[2]["optionalCardEffects"]["enter"]["type"], "pulse")
        self.assertEqual(end[-1]["name"], "Five more minutes…")


class SeventeenthGroup(unittest.TestCase):
    def test_independent_answers_and_near_misses(self):
        for folder, chapter, correct, wrong in [
            ("s88", 5, "Can you cut Pepper's hair at ten?", "Can you cut Pepper's hair at three?"),
            ("s90", 5, "What was in your bag?", "What color are the handles?"),
            ("s92", 5, "Return the crown with the red stone.", "Return a crown with a red stone."),
            ("s93", 5, "Where did you find the ring?", "Where did you see the ring?"),
            ("s94", 5, "Come at dawn on the first Saturday in May.", "Come at noon on the first Saturday in May."),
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
        for key in ["g_pepper_haircut", "g_talking_bag", "g_frog_crown",
                    "g_magpie_alibi", "g_five_minute_market"]:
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
