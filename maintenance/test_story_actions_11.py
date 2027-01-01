"""Playable clues, consequences and independent replies in the eleventh group."""
import itertools
import json
import unittest

import check_story_translations as audit
from story_actions import sequence
from test_story_actions import accepted, lines, scene, script, writing
from test_story_genres import after_reply, answer_key


class FathersThreeSteps(unittest.TestCase):
    def test_the_sign_is_recalled_before_the_sun_touches_the_wall(self):
        side = lines("s48", 3)
        self.assertEqual(" ".join(script(side[6])["words"]), "Please wait until the side gate opens.")
        self.assertIn("walk over to the side gate", side[8]["name"])
        chapter = scene("s48", 4)
        rows = chapter["items"]
        self.assertTrue(chapter["bg"].endswith("/drill.webp"))
        self.assertIn("sun was right on top", rows[2]["name"])
        self.assertIn("above the wall", rows[3]["name"])
        ask = rows[4]
        self.assertEqual(ask["replyActor"], "Laleh")
        self.assertNotRegex(ask["name"].lower(), r"\b(until|sun|wall)\b")
        self.assertNotIn("words", script(ask))
        self.assertEqual(script(ask)["mistakes"]["hintAfter"], 2)
        self.assertIn("Where should the sun be", rows[5]["name"])
        self.assertEqual(after_reply(rows, ask), rows[6])
        self.assertEqual(rows[6]["optionalEffects"][0]["type"], "sunbeams")
        self.assertNotIn("sunbeams", json.dumps(rows[:6]))
        answers = accepted(ask)
        for yes in ("We can wait until the sun touches the wall.",
                    "Can we wait here until the sun touches the wall?",
                    "Could you wait till the sun reaches the top of the wall?",
                    "Let's wait until the sun is right on top of the wall."):
            self.assertIn(answer_key(yes), answers)
        for no in ("I'll wait until six.", "Please wait until the side gate opens.",
                   "Wait until the sun will reach the wall.", "Wait until the wall touches the sun."):
            self.assertNotIn(answer_key(no), answers)

    def test_the_new_marks_can_be_found_before_the_father_arrives(self):
        before = lines("s48", 2)[-1]
        self.assertEqual(before["image"], before["bg"])
        self.assertTrue(before["image"].endswith("/five.webp"))
        chapter = scene("s48", 4)
        self.assertIn("search", chapter["requiredStoryFeatures"])
        rows = chapter["items"]
        self.assertNotIn("Father", json.dumps(chapter))
        self.assertTrue(rows[6]["image"].endswith("/04.webp"))
        self.assertEqual(rows[6]["image"], rows[6]["bg"])
        self.assertNotIn("04.webp", json.dumps(rows[:6]))
        self.assertNotIn("replyActor", rows[7])
        step = script(rows[7])
        board = step["search"]
        self.assertEqual((board["width"], board["height"]), (768, 512))
        self.assertTrue(board["image"].endswith("/marks.webp"))
        self.assertEqual(board["targets"], ["fresh"])
        self.assertEqual(step["mistakes"]["hintAfter"], 2)
        self.assertEqual(step["onMiss"], {"old": script(rows[8])["id"], "*": script(rows[9])["id"]})
        self.assertIn("at five", rows[8]["name"])
        self.assertIn("in the sand", rows[9]["name"])
        self.assertIn("Two fresh marks", rows[10]["name"])
        self.assertIn("three steps closer to the gate", lines("s48", 5)[5]["name"])
        self.assertEqual(sum(s["w"] * s["h"] for s in board["spots"]), 768 * 512)
        for a, b in itertools.combinations(board["spots"], 2):
            self.assertTrue(any(a[p] + a[s] <= b[p] or b[p] + b[s] <= a[p]
                                for p, s in [("x", "w"), ("y", "h")]))
        for x, y, zone in [(143, 330, "old"), (180, 339, "old"), (272, 334, "fresh"),
                           (314, 336, "fresh"), (517, 332, "bench"), (338, 196, "sky")]:
            found, = (s["id"] for s in board["spots"] if s["x"] <= x < s["x"] + s["w"]
                      and s["y"] <= y < s["y"] + s["h"])
            self.assertEqual(found, zone)

    def test_distance_and_direction_both_belong_to_the_father(self):
        self.assertEqual(list(sequence("g_bench_in_yazd")), ["choice", "words", "write", "search", "identify"])
        wishes = lines("s48", 5)
        self.assertIn("three more steps toward the roses", wishes[-1]["name"])
        self.assertEqual(wishes[-1]["actor"], "Father")
        rows = lines("s48", 6)
        self.assertIn("blue cane", rows[3]["name"])
        board = script(rows[4])
        p = board["puzzle"]
        self.assertEqual(p["answer"], "Three steps toward the roses")
        self.assertEqual({o["name"] for o in p["entries"]}, {p["answer"], *board["onMiss"]})
        self.assertEqual(len({o["image"] for o in p["entries"]}), 3)
        self.assertEqual(board["onMiss"]["All the way to the roses"], script(rows[6])["id"])
        self.assertIn("three steps today", rows[6]["name"])
        self.assertEqual(board["onMiss"]["Three steps back toward the gate"], script(rows[5])["id"])
        self.assertIn("not going back", rows[5]["name"])
        self.assertEqual(script(rows[7])["audio"]["effect"], "roll.mp3")
        self.assertEqual(rows[7]["optionalCardEffects"]["enter"]["type"], "slide")
        self.assertEqual(script(rows[10])["audio"]["effect"], "brake.mp3")
        self.assertIn("both brakes", rows[9]["name"])
        self.assertEqual(rows[-1]["name"], "No. I'll do the walking.")


class AStarForCuoi(unittest.TestCase):
    def test_undo_the_two_knots_in_grandmas_order(self):
        self.assertEqual(list(sequence("g_lanterns_for_the_moon")), ["lighting", "choice", "words", "talk", "write", "search"])
        rows = lines("s52", 5)
        search, = (r for r in rows if "search" in script(r))
        self.assertIn("from left to right", search["name"])
        self.assertEqual(search["actor"], "Grandma")
        step = script(search)
        board = step["search"]
        self.assertEqual(board["image"], "/story/s52/img/string.webp")
        self.assertEqual((board["width"], board["height"]), (768, 512))
        self.assertEqual(board["targets"], ["left", "right"])
        areas = board["spots"]
        self.assertEqual(len({r["id"] for r in areas}), len(areas))
        self.assertEqual(sum(r["w"] * r["h"] for r in areas), 768 * 512)
        for r in areas:
            for pos, size, bound in [("x", "w", 768), ("y", "h", 512)]:
                self.assertTrue(0 <= r[pos] < r[pos] + r[size] <= bound)
        for a, b in itertools.combinations(areas, 2):
            self.assertTrue(any(a[p] + a[s] <= b[p] or b[p] + b[s] <= a[p]
                                for p, s in [("x", "w"), ("y", "h")]))

        def tap(x, y, found):
            spot, = (r["id"] for r in areas if r["x"] <= x < r["x"] + r["w"]
                     and r["y"] <= y < r["y"] + r["h"])
            return "hit" if spot == board["targets"][found] else step["onMiss"].get(spot, step["onMiss"]["*"])

        for x, y, first, second in [(145, 245, "hit", "second"), (625, 242, "first", "hit"),
                                    (385, 254, "keep", "keep"), (473, 135, "roof", "roof"),
                                    (345, 175, "pick", "pick"), (234, 470, "pick", "pick")]:
            self.assertEqual(tap(x, y, 0), first)
            self.assertEqual(tap(x, y, 1), second)
        i = rows.index(search)
        self.assertCountEqual([script(r)["id"] for r in rows[i+1:i+6]], step["onMiss"].values())
        self.assertEqual(script(rows[i-1])["audio"]["effect"], "landing.mp3")
        self.assertTrue(rows[i+6]["bg"].endswith("/alone.webp"))
        self.assertEqual(rows[i+6]["name"], "Now pull!")
        self.assertEqual(script(rows[i+7])["audio"]["effect"], "paper.mp3")
        self.assertEqual(rows[i+7]["optionalCardEffects"]["enter"]["type"], "float")
        end = scene("s52", 6)
        self.assertTrue(end["bg"].endswith("/sky.webp"))
        self.assertTrue(all(a["image"].endswith("/watch.webp") for a in end["actors"]))
        self.assertTrue(end["items"][2]["bg"].endswith("/06.webp"))
        self.assertIn("little red patch", end["items"][3]["name"])


class SilentBell(unittest.TestCase):
    def test_the_string_follows_the_rice_and_the_player_explains_the_idea(self):
        self.assertEqual(list(sequence("g_a_bell_for_one")), ["choice", "words", "write", "partner"])
        for n in (1, 2):
            shop = scene("s50", n)
            self.assertNotIn("/04.webp", json.dumps(shop))
            sumi, = (a for a in shop["actors"] if a["id"] == "Sumi")
            self.assertTrue(sumi["image"].endswith("/sumi.webp"))
        self.assertIn("so that he can slip out", lines("s50", 1)[4]["name"])
        bells = lines("s50", 2)[3]
        self.assertEqual(bells["replyActor"], "Ema")
        self.assertEqual(accepted(bells), {answer_key("So that the other guests can keep sleeping.")})
        rice = lines("s50", 3)
        self.assertEqual(rice[0]["optionalEffects"][0]["type"], "shake")
        self.assertEqual(" ".join(script(rice[5])["words"]), "Cover your ears so that you can't hear the hammer.")
        self.assertEqual(rice[5]["replyActor"], "Ema")
        self.assertEqual(script(after_reply(rice, rice[5]))["audio"]["effect"], "taps.mp3")
        trial = lines("s50", 4)
        self.assertIn("bracelet", trial[3]["name"])
        self.assertIn("what the baker will feel", trial[5]["name"])
        self.assertNotIn("wrist", json.dumps([r["name"] for r in trial[:6]]))
        self.assertEqual(trial[5]["replyActor"], "Ema")
        self.assertIn("A bell he can feel", after_reply(trial, trial[5])["name"])
        choices = writing("s50", 4)
        for phrase in ("I'll tie it around his wrist so he can feel a tug.",
                       "Tie the red string to his wrist so that he can feel it.",
                       "Tie the string to his wrist so he can feel it when I pull it.",
                       "I will tie it around his wrist so he can feel a tug.",
                       "We could tie it to his wrist so that he can feel it.",
                       "Loop it around his wrist so he can feel the tug."):
            self.assertIn(answer_key(phrase), choices)
        self.assertNotIn(answer_key("Tie it to the bell so that he can hear it."), choices)

    def test_the_guest_rehearses_both_sides_of_the_signal(self):
        key = "g_a_bell_for_one"
        ui = audit.read(f"module/{key}.json")["storyTranslations"]
        inn = scene("s50", 5)
        self.assertIn("partner", inn["requiredStoryFeatures"])
        rows = inn["items"]
        task, = (r for r in rows if "puzzle" in script(r))
        self.assertEqual(task["actor"], "Guest")
        self.assertNotIn("replyActor", task)
        self.assertTrue(task["bg"].endswith("/cord.webp"))
        pos = rows.index(task)
        self.assertIn("one gentle pull", rows[pos-2]["name"])
        self.assertIn("pull twice so that you know", rows[pos-1]["name"])
        step = script(task)
        p = step["puzzle"]
        self.assertEqual([s["answer"] for s in p["slots"]], ["Pull once.", "Pull twice."])
        self.assertEqual([s["voice"] for s in p["slots"]], [0, 0])
        self.assertIn("wake me up", p["slots"][0]["say"])
        self.assertIn("I'm awake", p["slots"][1]["say"])
        self.assertEqual(step["mistakes"]["hintAfter"], 2)
        self.assertFalse(step["mistakes"]["penalty"])
        self.assertEqual(p["hint"], step["mistakes"]["hint"])
        for label in p["options"] + [p["hint"]] + [s[k] for s in p["slots"] for k in ("name", "say")]:
            self.assertEqual(set(ui[label]), audit.LANGS)
        reactions = {script(r)["id"]: r for r in rows[pos+1:pos+3]}
        self.assertCountEqual(reactions, step["onMiss"].values())
        for i, slot in enumerate(p["slots"]):
            wrong, = (choice for choice in p["options"] if choice != slot["answer"])
            response = reactions[step["onMiss"][wrong]]
            self.assertEqual(response["actor"], ("Guest", "Ema")[i])
            self.assertIn(("You go first", "pulls do I get back")[i], response["name"])
        self.assertIn("I felt it", rows[pos+3]["name"])
        self.assertIn("Not a thing", rows[pos+4]["name"])

    def test_silent_signals_at_dawn_and_the_return_question(self):
        dawn = lines("s50", 6)
        self.assertTrue(dawn[0]["bg"].endswith("/cord.webp"))
        for row, repeats in zip(dawn[:2], (1, 2)):
            cue = row["optionalCardEffects"]["enter"]
            self.assertEqual((cue["type"], cue["target"]), ("pulse", "illustration"))
            self.assertEqual(cue.get("repeat", 1), repeats)
            self.assertLessEqual(cue.get("delayMs", 0) + repeats * cue["durationMs"], script(row)["audio"]["pauseMs"])
        self.assertIn("Five guests sleep", dawn[2]["name"])
        self.assertEqual(dawn[3]["optionalEffects"][0]["type"], "sunbeams")
        self.assertFalse(any(script(r).get("audio", {}).get("effect") or r["actions"]
                             for r in lines("s50", 5) + dawn))
        self.assertIn("who wakes up the bell", lines("s50", 1)[-1]["name"])
        self.assertEqual(dawn[-2]["name"], "Who wakes you up, Ema?")
        self.assertEqual((dawn[-1]["actor"], dawn[-1]["name"]), ("Ema", "Usually Ken. Today, a warm roll."))

    def test_bakers_surprise_reaches_the_other_five_and_ema(self):
        request, bells, trial, dawn = (lines("s50", n) for n in (1, 2, 5, 6))
        self.assertIn("baker", request[3]["name"])
        self.assertIn("before dawn", request[3]["name"])
        self.assertIn("the other five", request[3]["name"])
        self.assertIn("Ema rings", bells[0]["name"])
        self.assertEqual(script(bells[3])["onMiss"], script(bells[4])["id"])
        self.assertIn("bake", bells[4]["name"])
        self.assertIn("smell of fresh bread", trial[2]["name"])
        self.assertIn("falls back asleep", dawn[2]["name"])
        self.assertIn("smell of warm bread wakes Ema", dawn[3]["name"])
        self.assertIn("loop of red string", dawn[3]["name"])
        self.assertIn("basket", dawn[3]["name"])
        self.assertTrue(dawn[3]["bg"].endswith("/06.webp"))
        self.assertIn("already eating", dawn[5]["name"])
        self.assertIn("kept the loop", dawn[6]["name"])
        self.assertEqual([r["actor"] for r in dawn[4:]], ["Ema", "Guest", "Ema", "Guest", "Ema"])
        story = [scene("s50", i) for i in range(1, 7)]
        self.assertNotRegex(json.dumps(story, ensure_ascii=False).lower(),
                            r"daughter|ferry|dock|паром|пристан|доч[ьк]|渡轮|女儿|فيري|عبّارة")


class TheCarpsReport(unittest.TestCase):
    def test_smell_taste_and_texture_are_three_different_claims(self):
        opening = scene("s53", 1)
        self.assertTrue(all(a["image"].endswith("/family.webp") for a in opening["actors"]))
        self.assertNotIn("/05.webp", json.dumps(opening))
        report, warning, correction = [next(r for r in lines("s53", n) if r["actions"]) for n in (2, 3, 4)]
        for row in (report, warning, correction):
            self.assertEqual(row["replyActor"], "An")
        self.assertEqual(accepted(report), {answer_key("He says something smells burned.")})
        self.assertIn("tastes burned", report["actions"][0]["name"])
        self.assertEqual(script(lines("s53", 3)[0])["audio"]["effect"], "simmer.mp3")
        self.assertEqual(" ".join(script(warning)["words"]), "The rice is starting to burn!")
        self.assertIn("off the heat", after_reply(lines("s53", 3), warning)["name"])
        self.assertIn("which part changed color", correction["name"])
        answers = writing("s53", 4)
        for claim in ("Only the bottom browned. Grandpa likes it crispy.",
                      "Just the rice on the bottom. Grandpa likes it crunchy."):
            self.assertIn(answer_key(claim), answers)
        self.assertNotIn(answer_key("The whole pot burned. Grandpa likes it crispy."), answers)
        self.assertFalse(any("pot turned golden" in text for text in answers))

    def test_the_carp_keeps_only_the_claim_supported_by_both_clues(self):
        key = "g_carp_that_turned_back"
        self.assertEqual(list(sequence(key)), ["choice", "words", "write", "elimination"])
        previous = lines("s53", 5)
        self.assertEqual(script(previous[1])["audio"]["effect"], "crisp.mp3")
        self.assertIn("Crunch!", previous[1]["name"])
        self.assertEqual(previous[3]["optionalCardEffects"]["enter"]["type"], "ink")
        self.assertIn("ate the last piece", previous[-2]["name"])
        self.assertEqual(previous[-1]["name"], "Wrong again.")
        final = scene("s53", 6)
        self.assertTrue(final["bg"].endswith("/gift.webp"))
        rows = final["items"]
        self.assertIn("one more piece", rows[0]["name"])
        task = rows[1]
        self.assertNotIn("replyActor", task)
        step = script(task)
        self.assertEqual(step["onMiss"], script(rows[2])["id"])
        self.assertIn("crunch", rows[2]["name"])
        self.assertIn("leaf", rows[2]["name"])
        puzzle = step["puzzle"]
        self.assertEqual(step["mistakes"]["hintAfter"], 2)
        self.assertEqual(step["mistakes"]["hint"], puzzle["hint"])
        self.assertFalse(step["mistakes"]["penalty"])
        self.assertEqual(puzzle["kind"], "elimination")
        self.assertEqual(len(puzzle["options"]), 3)
        self.assertCountEqual(puzzle["demo"], set(range(3)) - {puzzle["answer"]})
        for cuts in itertools.permutations(range(3), 2):
            last, = set(range(3)) - set(cuts)
            claim = puzzle["options"][last]
            self.assertEqual(last == puzzle["answer"], claim == "Grandpa saved a piece.")
        ui = audit.read(f"module/{key}.json")["storyTranslations"]
        for lang in audit.LANGS:
            self.assertTrue(ui[puzzle["hint"]][lang] and ui[puzzle["clues"][0]][lang])
            self.assertEqual(len({ui[s][lang].split(" · ")[-1] for s in puzzle["options"]}), 3)
        amended = after_reply(rows, task)
        self.assertIn(puzzle["options"][puzzle["answer"]], amended["name"])
        self.assertIn("Who's it for?", amended["name"])
        self.assertEqual(amended["optionalCardEffects"]["enter"]["type"], "pageTurn")
        for row in (previous[3], amended):
            self.assertEqual(script(row)["audio"]["effect"], "scratch.mp3")
            self.assertTrue(row["bg"].endswith("/ink.webp" if row is previous[3] else "/saved.webp"))
        self.assertIn("Kitchen Gods", rows[4]["name"])
        self.assertEqual(rows[-2]["name"], "Have they tasted it yet?")
        self.assertIn("last line blank", rows[-1]["name"])
        self.assertTrue(rows[-1]["bg"].endswith("/06.webp"))
        self.assertEqual(rows[-1]["optionalCardEffects"]["enter"]["type"], "float")


class FourChalkMarks(unittest.TestCase):
    def test_the_bird_pays_for_every_mark_including_the_old_ones(self):
        key = "g_bird_that_paid_too_much"
        self.assertEqual(list(sequence(key)), ["choice", "sort", "words", "write"])
        ui = audit.read(f"module/{key}.json")["storyTranslations"]
        first = scene("s54", 1)
        self.assertTrue(all(a["image"].endswith("/order.webp") for a in first["actors"]))
        self.assertIn("my basket", first["items"][2]["name"])
        self.assertIn("washes the dishes", first["items"][-1]["name"])
        offer = lines("s54", 2)
        self.assertIn("One copper coin", offer[4]["name"])
        self.assertEqual(accepted(offer[5]), {answer_key("No, thanks. One gold coin is already too much.")})
        self.assertEqual(after_reply(offer, offer[5])["name"], "Keep the change!")
        rows = lines("s54", 3)
        task, = (r for r in rows if "puzzle" in script(r))
        self.assertNotIn("replyActor", task)
        i = rows.index(task)
        for clue in ("By Thursday", "for two", "for three", "Four marks", "never erase"):
            self.assertTrue(any(clue in r["name"] for r in rows[:i]))
        step = script(task)
        p = step["puzzle"]
        self.assertEqual(step["mistakes"]["hintAfter"], 2)
        self.assertFalse(step["mistakes"]["penalty"])
        self.assertEqual(step["mistakes"]["hint"], p["hint"])
        self.assertEqual(p["kind"], "sort")
        self.assertEqual([s["name"] for s in p["slots"]], [
            "Monday's fruit", "Tuesday's fruit", "Wednesday's fruit", "Thursday's fruit"])
        self.assertEqual([s["answer"] for s in p["slots"]], ["Four times", "Three times", "Twice", "Once"])
        for label in [p["hint"], *p["options"], *step["onMiss"]]:
            self.assertEqual(ui[label].keys(), audit.LANGS)
        # The engine selects the first wrong day. All four retry lines must be contiguous.
        retries = [script(r)["id"] for r in rows[i + 1:i + 5]]
        self.assertCountEqual(step["onMiss"].values(), retries)
        outcomes = []
        for inputs in itertools.product(p["options"], repeat=4):
            miss = next((s["name"] for s, value in zip(p["slots"], inputs) if s["answer"] != value), None)
            outcomes.append(step["onMiss"][miss] if miss else "correct")
        self.assertCountEqual(outcomes, ["first"]*192 + ["second"]*48 + ["third"]*12 + ["fourth"]*3 + ["correct"])
        circle = rows[i + 5]
        self.assertTrue(circle["image"].endswith("/marks.webp"))
        self.assertEqual(circle["optionalCardEffects"]["enter"]["type"], "ink")
        self.assertNotIn("/marks.webp", json.dumps(rows[:i + 5]))
        build, = (r for r in rows if script(r).get("words"))
        self.assertEqual(" ".join(script(build)["words"]), "One fruit is enough. Count it just once.")
        self.assertEqual(build["replyActor"], "Vi")
        self.assertIn("one bag", after_reply(rows, build)["name"])

    def test_refusal_and_request_lead_to_the_first_delivery(self):
        gate = lines("s54", 4)
        self.assertIn("usual order", gate[1]["name"])
        task, = (r for r in gate if r["dialogType"] == "Write")
        self.assertEqual(task["replyActor"], "Vi")
        self.assertEqual(after_reply(gate, task)["name"], "One fruit. No gold. I can do that.")
        good = "That's too much. Could you fly the boy's order over the gate?"
        self.assertIn(answer_key(good), accepted(task))
        self.assertNotIn(answer_key(good.replace("the boy's order", "the gold")), accepted(task))
        free = "You don't owe me anything. Could you carry the boy's order over the gate?"
        full = free.replace("don't", "do not")
        variants = {a["name"]: [t["name"] for t in a["translates"]] for a in task["actions"]}
        self.assertEqual(variants[free], variants[full])
        self.assertTrue(all(a != b for a, b in zip(variants[good], variants[free])))
        delivery = lines("s54", 5)
        self.assertEqual(script(delivery[0])["audio"]["effect"], "wings.mp3")
        self.assertIn("wash the dishes", delivery[2]["name"])
        self.assertEqual(delivery[-2]["name"], "Deal!")
        self.assertTrue(delivery[-1]["bg"].endswith("/open.webp"))
        self.assertEqual(script(delivery[-1])["audio"]["effect"], "gate.mp3")
        self.assertEqual(delivery[-1]["optionalCardEffects"]["enter"]["type"], "curtain")
        self.assertIn("work it off", lines("s54", 6)[3]["name"])
        self.assertEqual(lines("s54", 6)[-1]["name"], "You're hired.")


class EleventhGroup(unittest.TestCase):
    def test_independent_answers_and_near_misses(self):
        for folder, chapter, correct, wrong in [
            ("s48", 4, "Let's wait here until the sun reaches the wall.", "Let's wait until the gate opens."),
            ("s50", 4, "I'll tie it to his wrist so he can feel it when I pull.",
             "Tie it to the bell so that he can hear it."),
            ("s52", 5, "Pull the yellow cord above the door!", "Pull the blue cord above the door!"),
            ("s53", 4, "Only the bottom turned brown, and Grandpa likes it crispy.",
             "The whole pot burned. Grandpa likes it crispy."),
            ("s54", 4, "That's enough. Could you carry the fruit over the gate, please?",
             "That's enough. Could you carry the gold over the gate, please?"),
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
        for key in ["g_bench_in_yazd", "g_a_bell_for_one", "g_lanterns_for_the_moon",
                    "g_carp_that_turned_back", "g_bird_that_paid_too_much"]:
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
