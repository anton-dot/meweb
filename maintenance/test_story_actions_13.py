"""Playable clues, consequences and independent replies in the thirteenth group."""
import itertools
import json
import unittest

import check_story_translations as audit
from story_actions import sequence
from test_story_actions import accepted, lines, scene, script, writing
from test_story_genres import after_reply, answer_key


class YellowPaw(unittest.TestCase):
    def test_trace_the_splash_before_repainting_the_sun(self):
        self.assertEqual(list(sequence("g_green_sun")), ["choice", "words", "identify", "write"])
        sun = lines("s63", 3)
        self.assertTrue(sun[5]["bg"].endswith("/drop.webp"))
        self.assertEqual(sun[5]["optionalCardEffects"]["enter"]["type"], "ink")
        self.assertTrue(sun[-1]["bg"].endswith("/03.webp"))
        trail = lines("s63", 4)
        step = script(trail[-3])
        paw = step["puzzle"]
        self.assertEqual(paw["kind"], "identify")
        self.assertEqual(paw["answer"], "Bear's paw")
        self.assertEqual({entry["name"]: entry["image"].split("/")[-1] for entry in paw["entries"]},
                         {"Fox's paw": "paw.webp", "Bear's paw": "bear.webp"})
        self.assertEqual(step["mistakes"]["hintAfter"], 2)
        self.assertEqual(step["onMiss"], script(trail[-2])["id"])
        self.assertEqual(after_reply(trail, trail[-3]), trail[-1])
        self.assertEqual(script(trail[5])["audio"]["effect"], "buzz.mp3")
        final = scene("s63", 6)
        first = final["items"][:3]
        self.assertNotIn("/06.webp", json.dumps([first, final["actors"], final["bg"]]))
        self.assertTrue(first[0]["bg"].endswith("/paint.webp"))
        self.assertEqual([script(x)["audio"]["effect"] for x in first[:2]], ["brush.mp3", "sun.mp3"])
        self.assertEqual(final["items"][-1]["name"], "Good morning, little sun!")


class SneezingRobot(unittest.TestCase):
    def test_the_two_noses_make_different_sounds(self):
        self.assertEqual(list(sequence("g_two_noses")), ["choice", "words", "search", "write"])
        first = scene("s67", 1)
        self.assertNotIn("/02.webp", json.dumps(first["actors"]))
        self.assertEqual(script(lines("s67", 3)[4])["audio"]["effect"], "whir.mp3")
        rows = lines("s67", 4)
        stage = script(rows[6])
        board = stage["search"]
        self.assertEqual(board["targets"], ["bottom"])
        self.assertEqual((board["width"], board["height"]), (768, 512))
        for x, y, name in [(386, 241, "top"), (386, 361, "bottom"), (732, 216, "right"),
                           (215, 155, "left"), (380, 50, "above"), (383, 501, "below")]:
            hit, = (s["id"] for s in board["spots"] if s["x"] <= x < s["x"] + s["w"]
                    and s["y"] <= y < s["y"] + s["h"])
            self.assertEqual(hit, name)
        self.assertEqual(stage["onMiss"], {"top": script(rows[7])["id"], "*": script(rows[8])["id"]})
        self.assertEqual(script(rows[7])["audio"], script(first["items"][1])["audio"])
        self.assertTrue(rows[9]["bg"].endswith("/hole.webp"))
        self.assertEqual(script(rows[9])["audio"]["effect"], "pop.mp3")
        lid = lines("s67", 5)
        self.assertNotIn("/06.webp", json.dumps(lid[:-1]))
        self.assertTrue(lid[-1]["bg"].endswith("/06.webp"))
        self.assertEqual(script(lid[-1])["audio"]["effect"], "click.mp3")
        final = lines("s67", 6)
        self.assertTrue(final[-2]["bg"].endswith("/spare.webp"))
        self.assertEqual(script(final[-2])["audio"], script(first["items"][2])["audio"])
        self.assertEqual(final[-1]["name"], "Bless you!")


class TenLittleBoots(unittest.TestCase):
    def test_count_pairs_then_add_the_boot_in_the_water(self):
        key = "g_ten_boots"
        audit.check_story(key)
        self.assertEqual(list(sequence(key)), ["choice", "words", "talk", "write", "place", "write"])
        group = lines("s64", 1)[3]["bg"]
        self.assertEqual(group, lines("s64", 1)[1]["bg"])
        jump = scene("s64", 2)
        self.assertEqual(group, jump["bg"])
        self.assertFalse(any(r.get("bg") for r in jump["items"][:-1]))
        splash = jump["items"][-1]
        self.assertTrue(splash["bg"].endswith("/02.webp"))
        self.assertEqual(splash["optionalCardEffects"]["enter"]["type"], "ripple")
        self.assertEqual(script(splash)["audio"], {"effect": "boots.mp3", "pauseMs": 955})
        tracks = lines("s64", 3)
        self.assertEqual(script(tracks[0])["audio"]["effect"], "slap.mp3")
        self.assertNotIn("one", tracks[3]["name"].lower())
        self.assertEqual((tracks[4]["replyActor"], accepted(tracks[4])), ("Kit", {"one"}))
        count = lines("s64", 4)
        self.assertEqual(script(count[3])["words"], ["How", "many", "boots?"])
        self.assertIn("Stand still", after_reply(count, count[3])["name"])
        self.assertEqual(count[6]["name"], "How many boots do we have on?")
        self.assertTrue({"nine", "nine boots", "we have nine boots"} <= accepted(count[6]))
        self.assertIn("two, four, six, eight", count[7]["name"].lower())
        self.assertEqual(count[8]["name"], "Nine.")
        self.assertIn("missing a boot", count[9]["name"])
        pond = lines("s64", 5)
        self.assertEqual(pond[0]["optionalCardEffects"]["enter"]["type"], "float")
        self.assertIn("Count that one", pond[2]["name"])
        self.assertNotIn("ten", " ".join(r["name"].lower() for r in pond[:4]))
        self.assertIn("Nine on our feet", pond[4]["name"])
        self.assertIn("in my boot", after_reply(pond, pond[3])["name"])
        for n in range(1, 6):
            self.assertNotIn("frog", json.dumps(scene("s64", n)).lower())

    def test_two_assignments_only_one_keeps_both_feet_dry(self):
        chapter = scene("s64", 6)
        self.assertTrue({"place", "write", "resume"}.issubset(chapter["requiredStoryFeatures"]))
        rows = chapter["items"]
        self.assertTrue(chapter["bg"].endswith("/05.webp"))
        self.assertTrue(rows[1]["bg"].endswith("/06.webp"))
        self.assertIn("Your boat? My boot!", rows[2]["name"])
        self.assertEqual(rows[3]["actor"], "Frog")
        self.assertIn("need a boat", rows[3]["name"])
        task = rows[4]
        self.assertNotIn("replyActor", task)
        game = script(task)
        puzzle = game["puzzle"]
        self.assertEqual(game["mistakes"]["hintAfter"], 2)
        self.assertFalse(game["mistakes"]["penalty"])
        self.assertEqual(game["mistakes"]["hint"], puzzle["hint"])
        targets = {s["name"]: s["answer"] for s in puzzle["slots"]}
        self.assertEqual(targets, {"Frog": "Leaf", "Max": "Boot"})
        cards = {o["name"]: o["image"] for o in puzzle["options"]}
        self.assertEqual(cards, {"Boot": "/story/s64/bg/05.webp", "Leaf": "/story/s64/img/leaf.webp"})
        ui = audit.read("module/g_ten_boots.json")["storyTranslations"]
        for label in [*targets, *cards, puzzle["hint"]]:
            self.assertEqual(set(ui[label]), audit.LANGS)
        for image in cards.values():
            self.assertTrue((audit.ROOT / image[1:]).is_file())
        solutions = []
        for fill in itertools.permutations(cards):
            if dict(zip(targets, fill)) == targets:
                solutions.append(fill)
            else:
                self.assertEqual(script(rows[5])["id"], game["onMiss"])
                self.assertEqual(rows[5]["actor"], "Max")
                self.assertIn("leaf on my foot", rows[5]["name"])
        self.assertEqual(solutions, [("Leaf", "Boot")])
        self.assertIn("Here, Frog", after_reply(rows, task)["name"])
        landing = rows[7]
        self.assertTrue(landing["bg"].endswith("/bg/return.webp"))
        self.assertNotIn(landing["bg"], json.dumps([chapter["actors"], rows[:7]]))
        self.assertEqual(script(landing)["audio"], {"effect": "leaf.mp3", "pauseMs": 1330})
        self.assertEqual(landing["optionalCardEffects"]["enter"]["type"], "ripple")
        self.assertEqual(rows[8]["actor"], "FrogBoat")
        self.assertIn("Your boot!", rows[8]["name"])
        self.assertTrue(rows[9]["bg"].endswith("/bg/leaf.webp"))
        self.assertEqual(rows[10]["name"], "How many boats? Say it in words.")
        self.assertEqual(after_reply(rows, rows[10])["actor"], "FrogBoat")
        self.assertIn("No wet feet", after_reply(rows, rows[10])["name"])
        self.assertEqual(rows[-1]["name"], "Splash! Splash!")

    def test_a_different_number_for_a_different_noun(self):
        prompts = {
            4: (["Nine.", "Nine boots.", "We have nine boots."], ["Ten.", "Nine boats.", "Nine boot."]),
            5: (["Ten.", "We have ten boots.", "We've got ten boots.", "Ten in all!", "Ten red boots."],
                ["Nine.", "One.", "Ten boats.", "Ten boot.", "Ten feet."]),
            6: (["One.", "Only one.", "Just one boat.", "One boat.", "There's one boat.", "I see one."],
                ["Ten.", "One boot.", "One boats.", "One leaf.", "Two boats."]),
        }
        for n, (yes, no) in prompts.items():
            chapter = scene("s64", n)
            avatars = {a["id"]: a["image"] for a in chapter["actors"]}
            self.assertEqual(avatars["Kit"], avatars["Max"])
            self.assertTrue(avatars["Kit"].endswith("/img/ducks.webp"))
            mode = "Talk" if n == 4 else "Write"
            task, = (r for r in chapter["items"] if r["dialogType"] == mode)
            self.assertEqual((task["actor"], task["replyActor"]), ("Max", "Kit"))
            self.assertNotIn("words", script(task))
            self.assertEqual(script(task)["mistakes"]["hintAfter"], 2)
            self.assertFalse(script(task)["mistakes"]["penalty"])
            forms = accepted(task) if n == 4 else writing("s64", n)
            self.assertEqual(len(forms), len(task["actions"]))
            prior = chapter["items"][:chapter["items"].index(task) + 1] if n == 4 else chapter["items"]
            self.assertTrue(forms.isdisjoint(answer_key(r["name"]) for r in prior))
            for phrase in yes:
                self.assertIn(answer_key(phrase), forms)
            for phrase in no:
                self.assertNotIn(answer_key(phrase), forms)


class ASeatForDot(unittest.TestCase):
    def test_dot_asks_for_both_size_and_shape_before_seeing_the_buttons(self):
        key = "g_door_for_dot"
        audit.check_story(key)
        self.assertEqual(list(sequence(key)), ["choice", "words", "write", "place"])
        two, three, four, five = (lines("s65", n) for n in range(2, 6))
        self.assertEqual(accepted(two[3]), {"the circle"})
        self.assertIn("small circle", two[1]["name"])
        self.assertIn("A big one", two[2]["name"])
        self.assertEqual(three[0]["optionalCardEffects"]["enter"]["type"], "slide")
        self.assertEqual(three[1]["optionalEffects"][0]["type"], "shake")
        self.assertEqual(script(three[1])["audio"]["effect"], "bump.mp3")
        self.assertEqual(" ".join(script(three[6])["words"]), "A square, please!")
        self.assertEqual(script(four[0])["audio"], {"effect": "click.mp3", "pauseMs": 900})
        self.assertEqual(four[-1]["name"], "I'm not!")
        write = five[3]
        for row in (two[3], three[6], write):
            self.assertEqual(row["replyActor"], "Dot")
        self.assertIn("size and shape", write["name"])
        answers = writing("s65", 5)
        self.assertEqual(len(answers), len(write["actions"]))
        self.assertTrue({"big square", "a big square please", "a larger square door please",
                         "open a big square door please", "could you please open the big square door"} <= answers)
        self.assertFalse({"a square please", "a big door", "a big circle"} & answers)
        before = [*lines("s65", 1), *two, *three, *four, *five[:4]]
        self.assertFalse(any("big square" in row["name"].lower() for row in before))
        self.assertNotIn("/big.webp", json.dumps(before))
        self.assertIn("buttons", after_reply(five, write)["name"])
        self.assertTrue(scene("s65", 5)["actors"][0]["image"].endswith("/dot.webp"))

    def test_bo_and_ticket_leave_exactly_one_button_for_dot(self):
        chapter = scene("s65", 5)
        self.assertIn("place", chapter["requiredStoryFeatures"])
        rows = chapter["items"]
        task = rows[6]
        self.assertNotIn("replyActor", task)
        puzzle = script(task)["puzzle"]
        cards = {a["name"]: a["image"].split("/")[-1] for a in puzzle["options"]}
        self.assertEqual(cards, {"Small circle": "round.webp", "Small square": "window.webp",
                                 "Big square": "big.webp"})
        slots = {s["name"]: s["answer"] for s in puzzle["slots"]}
        self.assertEqual(slots, {"Bo": "Small circle", "Ticket": "Small square", "Dot": "Big square"})
        ui = audit.read("module/g_door_for_dot.json")["storyTranslations"]
        for key in [*cards, *slots, puzzle["hint"]]:
            self.assertEqual(set(ui[key]), audit.LANGS)
        self.assertEqual(script(task)["mistakes"]["hintAfter"], 2)
        replies = {script(r)["id"]: r["actor"] for r in rows[7:9]}
        feedback = script(task)["onMiss"]
        # AssignmentRun tests the first wrong slot and tries the selected card's name first.
        outcomes = []
        for buttons in itertools.permutations(cards):
            for (slot, correct), pressed in zip(slots.items(), buttons):
                if pressed != correct:
                    outcomes.append(replies[feedback.get(pressed, feedback.get(slot))])
                    break
            else:
                outcomes.append("in")
        self.assertCountEqual(outcomes, ["Bo"] * 4 + ["Dot", "in"])
        self.assertEqual(rows[9]["name"], "Stand back!")
        end = lines("s65", 6)
        self.assertEqual(script(end[0])["audio"], {"effect": "door.mp3", "pauseMs": 1390})
        self.assertEqual(end[0]["optionalCardEffects"]["enter"]["direction"], "right")
        self.assertTrue(end[1]["bg"].endswith("/enter.webp"))
        self.assertNotIn("/06.webp", json.dumps(end[:4]))
        self.assertTrue(end[4]["bg"].endswith("/06.webp"))
        self.assertIn("first", end[-2]["name"])
        self.assertTrue(end[-1]["name"].endswith("sit here!"))
        self.assertEqual(end[-1]["actor"], "Dot")


class TwoStripedTails(unittest.TestCase):
    def test_kit_changes_my_to_your_then_whispers_a_new_answer(self):
        self.assertEqual(list(sequence("g_whose_tail")), ["choice", "words", "talk", "search", "write"])
        photo, game, curtain = [lines("s66", n) for n in (2, 3, 4)]
        for task in (photo[5], game[0], curtain[3]):
            self.assertEqual(task["replyActor"], "Kit")
            self.assertFalse(script(task)["mistakes"]["penalty"])
        self.assertIn("yellow ribbon", photo[2]["name"])
        self.assertIn("My dad has a blue ribbon", photo[4]["name"])
        self.assertEqual(accepted(photo[5]), {"your dad"})
        self.assertIn("rabbit", photo[6]["name"])
        self.assertEqual(" ".join(script(game[0])["words"]), "Your mom.")
        self.assertIn("my sister", game[2]["name"])
        self.assertIn("pink bow", game[3]["name"])
        self.assertNotIn("sister", " ".join(r["name"] for r in curtain[:4]).lower())
        self.assertEqual(curtain[3]["dialogType"], "Talk")
        replies = accepted(curtain[3])
        self.assertTrue({"your sister", "it's your sister", "she is your sister",
                         "your sister ben", "i think it's your sister"}.issubset(replies))
        self.assertFalse({"my sister", "your mom", "your dad", "sister"} & replies)
        talk, retry, model, boo = curtain[3:7]
        self.assertNotIn("next", script(talk))
        self.assertEqual(script(talk)["onMiss"], script(retry)["id"])
        self.assertEqual((model["actor"], model["name"]), ("Kit", "Your sister!"))
        self.assertNotIn("bg", model)
        self.assertEqual({script(a)["next"] for a in talk["actions"]}, {script(boo)["id"]})
        self.assertEqual((boo["actor"], boo["name"]), ("Sister", "Boo!"))
        self.assertTrue(boo["bg"].endswith("/boo.webp"))
        self.assertEqual(boo["optionalCardEffects"]["enter"]["type"], "curtain")
        self.assertEqual(script(boo)["audio"]["effect"], "rustle.mp3")

    def test_find_dad_before_mom_and_keep_the_ears_hidden_during_the_count(self):
        sofa = lines("s66", 5)
        self.assertIn("Dad always wins", sofa[0]["name"])
        task = sofa[2]
        self.assertEqual(task["name"], "Find Dad first. Then Mom!")
        self.assertNotIn("replyActor", task)
        step = script(task)
        board = step["search"]
        self.assertEqual(board["image"], "/story/s66/img/tails.webp")
        self.assertEqual((board["width"], board["height"]), (768, 512))
        self.assertEqual(board["targets"], ["dad", "mom"])
        spots = board["spots"]
        self.assertEqual(len({a["id"] for a in spots}), len(spots))
        self.assertEqual(sum(a["w"] * a["h"] for a in spots), 768 * 512)
        for a in spots:
            for p, size, limit in [("x", "w", 768), ("y", "h", 512)]:
                self.assertTrue(0 <= a[p] < a[p] + a[size] <= limit)
        for a, b in itertools.combinations(spots, 2):
            self.assertTrue(any(a[p] + a[s] <= b[p] or b[p] + b[s] <= a[p]
                                for p, s in [("x", "w"), ("y", "h")]))
        misses = {script(r)["id"]: r["name"] for r in sofa[3:6]}
        self.assertCountEqual(misses, step["onMiss"].values())
        self.assertIn("Dad first", misses[step["onMiss"]["mom"]])
        self.assertIn("Now Mom", misses[step["onMiss"]["dad"]])
        self.assertIn("tails", misses[step["onMiss"]["*"]])
        self.assertFalse(step["mistakes"]["penalty"])
        self.assertEqual(step["mistakes"]["hintAfter"], 2)
        self.assertEqual(step["mistakes"]["hint"], "Blue first. Then yellow.")
        # Both bows, both tail tips, both pillows and the seam between the tails.
        for x, y, expected in [(620, 143, "dad"), (542, 322, "dad"),
                               (220, 145, "mom"), (282, 328, "mom"),
                               (163, 413, "*"), (639, 401, "*"), (409, 223, "*")]:
            hit, = (a["id"] for a in spots if a["x"] <= x < a["x"] + a["w"]
                    and a["y"] <= y < a["y"] + a["h"])
            self.assertEqual(hit if hit in board["targets"] else "*", expected)
        self.assertNotIn("found.webp", json.dumps(sofa[:6]))
        self.assertTrue(sofa[6]["bg"].endswith("/found.webp"))
        self.assertEqual(script(sofa[6])["audio"], {"effect": "sofa.mp3", "pauseMs": 1240})
        self.assertEqual(sofa[6]["optionalCardEffects"]["enter"]["type"], "sway")
        self.assertIn("My tail is tiny", sofa[-1]["name"])
        end = scene("s66", 6)
        counter, = (a for a in end["actors"] if a["id"] == "Ben")
        self.assertTrue(counter["image"].endswith("/ben.webp"))
        self.assertTrue(end["bg"].endswith("/01.webp"))
        self.assertTrue(end["items"][1]["bg"].endswith("/06.webp"))
        final = end["items"][5]
        self.assertEqual((final["dialogType"], final["replyActor"]), ("Write", "Sister"))
        self.assertIn("your ears", accepted(final))
        self.assertIn("Too late!", after_reply(end["items"], final)["name"])


class ThirteenthGroup(unittest.TestCase):
    def test_independent_answers_and_near_misses(self):
        for folder, chapter, correct, wrong in [
            ("s63", 5, "Could I have some yellow paint, please?", "Red, please."),
            ("s64", 5, "Ten boots!", "Nine boots!"),
            ("s64", 6, "Just one!", "Two boats!"),
            ("s65", 5, "A big square, please!", "A little square, please!"),
            ("s66", 6, "Your ears!", "My ears!"),
            ("s67", 5, "It's his mouth!", "It's his nose!"),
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
        for key in ["g_green_sun", "g_ten_boots", "g_door_for_dot",
                    "g_whose_tail", "g_two_noses"]:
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
