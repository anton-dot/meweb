"""Playable clues, consequences and independent replies in the eighth group."""
import itertools
import json
import unittest

import check_story_translations as audit
from story_actions import sequence
from test_story_actions import accepted, lines, scene, script, writing
from test_story_genres import after_reply, answer_key


class LondonConcert(unittest.TestCase):
    def test_find_the_instrument_before_zoe_names_the_trunk(self):
        key = "g_the_great_british_mix_up"
        self.assertEqual(list(sequence(key)), ["search", "choice", "words", "groups", "write"])
        self.assertIn("boot", lines("s33", 1)[-1]["name"])
        scene2 = scene("s33", 2)
        rows = scene2["items"]
        search, = (r for r in rows if "search" in script(r))
        self.assertNotIn("replyActor", search)
        self.assertIn("back of the car", rows[rows.index(search) - 1]["name"])
        step = script(search)
        board = step["search"]
        self.assertEqual(board["image"], "/story/s33/img/cab.webp")
        self.assertEqual((board["width"], board["height"]), (768, 512))
        self.assertEqual(board["targets"], ["lid"])
        areas = board["spots"]
        self.assertEqual(len({r["id"] for r in areas}), len(areas))
        self.assertEqual(sum(r["w"] * r["h"] for r in areas), 768 * 512)
        for r in areas:
            for pos, size, bound in [("x", "w", 768), ("y", "h", 512)]:
                self.assertTrue(0 <= r[pos] < r[pos] + r[size] <= bound)
        for a, b in itertools.combinations(areas, 2):
            self.assertTrue(any(a[p] + a[s] <= b[p] or b[p] + b[s] <= a[p]
                                for p, s in [("x", "w"), ("y", "h")]))

        def tap(x, y):
            spot, = (r["id"] for r in areas if r["x"] <= x < r["x"] + r["w"]
                     and r["y"] <= y < r["y"] + r["h"])
            return "hit" if spot in board["targets"] else step["onMiss"].get(spot, step["onMiss"]["*"])

        for x, y, reply in [(200, 275, "hit"), (227, 174, "hit"), (568, 184, "fare"),
                            (592, 440, "foot"), (702, 452, "foot"), (415, 12, "back")]:
            self.assertEqual(tap(x, y), reply)
        first = rows.index(search) + 1
        misses = rows[first:first + len(step["onMiss"])]
        self.assertCountEqual([script(r)["id"] for r in misses], step["onMiss"].values())
        self.assertTrue(all(r["actor"] == "Miles" for r in misses))
        self.assertEqual(step["mistakes"]["hintAfter"], 2)
        self.assertFalse(step["mistakes"]["penalty"])
        hints = audit.read(f"module/{key}.json")["storyTranslations"][step["mistakes"]["hint"]]
        self.assertEqual(set(hints), audit.LANGS)
        hit = rows[first + len(misses)]
        setup = json.dumps([scene2["bg"], scene2["actors"], rows[:rows.index(hit)], hints])
        self.assertNotIn("trunk", setup.lower())
        self.assertNotIn("/02.webp", setup)
        self.assertIn("Click", hit["name"])
        self.assertTrue(hit["image"].endswith("/02.webp"))
        self.assertEqual(script(hit)["audio"]["effect"], "latch.mp3")
        trunk, trumpet = rows[rows.index(hit) + 1:rows.index(hit) + 3]
        self.assertEqual(trunk["actor"], "Zoe")
        self.assertIn("trunk", trunk["name"])
        self.assertTrue(trumpet["image"].endswith("/detail.webp"))
        self.assertEqual(trumpet["optionalCardEffects"]["enter"]["type"], "shine")

    def test_clarifying_a_floor_a_snack_and_a_new_meaning_of_lift(self):
        lobby, cafe, concert = [lines("s33", n) for n in (3, 5, 6)]
        floor, snack, ride = (next(r for r in rows if r["actions"]) for rows in (lobby, cafe, concert))
        self.assertTrue(all(r["replyActor"] == "Zoe" for r in [floor, snack, ride]))
        self.assertEqual(accepted(floor), {answer_key("So you mean one flight up?")})
        self.assertIn("lift", after_reply(lobby, floor)["name"])
        self.assertEqual(script(lobby[-2])["audio"]["effect"], "ding.mp3")
        self.assertIn("stairs", lobby[-2]["name"])
        self.assertTrue(scene("s33", 5)["bg"].endswith("/snack.webp"))
        self.assertEqual(" ".join(script(snack)["words"]), "Do you mean fries?")
        self.assertIn("crisps", after_reply(cafe, snack)["name"])
        self.assertIn("chips", after_reply(cafe, snack)["name"])
        self.assertEqual(script(concert[0])["audio"]["effect"], "applause.mp3")
        self.assertIn("lift home", concert[concert.index(ride) - 1]["name"])
        self.assertNotIn("words", script(ride))
        phrases = writing("s33", 6)
        self.assertEqual(len(phrases), len(ride["actions"]))
        for reply in ["Do you mean a ride home?", "Are you offering me a ride home?",
                      "Does that mean you'll give me a ride home?", "Are you giving me a ride home?",
                      "Are you asking if I'd like a ride home?"]:
            self.assertIn(answer_key(reply), phrases)
        for bad in ["Will you take the elevator?", "I'll give you a ride home.", "Do you mean a ride to work?"]:
            self.assertNotIn(answer_key(bad), phrases)
        self.assertIn("front seat", after_reply(concert, ride)["name"])
        self.assertIn("elevator", concert[-1]["name"])


class TwoSleeves(unittest.TestCase):
    def test_rick_can_make_the_concert_without_adding_a_shift_for_nina(self):
        key = "g_the_art_of_saying_no"
        self.assertEqual(list(sequence(key)), ["choice", "words", "schedule", "write", "decision"])
        fair = lines("s34", 5)
        task, = (r for r in fair if "puzzle" in script(r))
        self.assertNotIn("replyActor", task)
        self.assertIn("five to nine", fair[fair.index(task) - 1]["name"])
        self.assertIn("first and last hours are taken", fair[fair.index(task) - 1]["name"])
        self.assertIn("leave by seven", task["name"])
        self.assertIn("before seven", task["name"])
        game = script(task)["puzzle"]
        self.assertEqual(game["kind"], "schedule")
        self.assertEqual(game["subjects"], ["Rick", "Tess"])
        table, = game["tables"]
        self.assertEqual(table["name"], "Shift")
        self.assertCountEqual(table["options"], ["5–6 p.m.", "6–7 p.m.", "7–8 p.m."])
        self.assertEqual(game["demo"], table["answer"])
        starts = [int(slot.split("–")[0]) for slot in table["options"]]
        for pair in itertools.product(range(len(starts)), repeat=2):
            rick, tess = (starts[i] for i in pair)
            covered = {5, rick, tess, 8} == set(range(5, 9))
            self.assertEqual(covered and rick + 1 <= 7 <= tess, list(pair) == table["answer"])
        labels = audit.read(f"module/{key}.json")["storyTranslations"]
        for item in [*game["subjects"], *table["options"], "Shift", "Rick · Shift", "Tess · Shift", game["hint"]]:
            self.assertEqual(set(labels[item]), audit.LANGS)
        for locale in audit.LANGS:
            self.assertEqual(len({labels[item][locale] for item in table["options"]}), 3)
        self.assertEqual(script(task)["mistakes"]["hint"], game["hint"])
        self.assertEqual(script(task)["onMiss"], script(fair[fair.index(task) + 1])["id"])
        self.assertIn("Tess takes over at seven", after_reply(fair, task)["name"])
        self.assertIn("Two sleeves", fair[fair.index(task) + 4]["name"])
        self.assertIn("Tess took over at seven", lines("s34", 6)[2]["name"])

    def test_nina_declines_a_shift_then_protects_two_different_secrets(self):
        opening = lines("s34", 2)
        choice, = (r for r in opening if r["actions"])
        self.assertEqual(accepted(choice), {answer_key("I can help with the sleeves, but I can't take a shift.")})
        self.assertIn("Two sleeves", after_reply(opening, choice)["name"])
        boxes = lines("s34", 4)
        build, = (r for r in boxes if script(r).get("words"))
        self.assertEqual(" ".join(script(build)["words"]), "I'd rather you kept that between us.")
        self.assertIn("won't say a word", after_reply(boxes, build)["name"])
        fair = lines("s34", 5)
        request, = (r for r in fair if r["dialogType"] == "Write")
        self.assertTrue(all(r["replyActor"] == "Nina" for r in (choice, build, request)))
        self.assertNotIn("words", script(request))
        answers = writing("s34", 5)
        self.assertEqual(len(answers), len(request["actions"]))
        for reply in ("I'd rather you didn't give her my number.", "I would rather you not give anyone my number.",
                      "I'd rather not give out my phone number.", "No, thanks. I'd rather you didn't give her my number."):
            self.assertIn(answer_key(reply), answers)
        for reply in ("I'd rather you gave her my number.", "I'd rather you kept that between us.", "Don't."):
            self.assertNotIn(answer_key(reply), answers)
        self.assertIn("her card", after_reply(fair, request)["name"])

    def test_empty_seat_and_full_hands(self):
        memory = lines("s34", 3)
        self.assertFalse(any(r["actions"] for r in memory))
        self.assertEqual(memory[2]["optionalEffects"][0]["type"], "memory")
        self.assertTrue(memory[2]["image"].endswith("/seat.webp"))
        self.assertEqual(script(memory[6])["audio"]["effect"], "phone.mp3")
        self.assertEqual(memory[6]["optionalCardEffects"]["enter"]["type"], "glow")
        self.assertIn("I'll be there", memory[-1]["name"])
        concert = scene("s34", 6)
        rows = concert["items"]
        self.assertTrue(concert["bg"].endswith("/flowers.webp"))
        self.assertEqual(script(rows[0])["audio"]["effect"], "hall.mp3")
        self.assertIn("seven twenty-five", rows[0]["name"])
        self.assertIn("I can see you", rows[3]["name"])
        self.assertEqual(rows[3]["actor"], "Joy")
        portraits = {a["id"]: a["image"] for a in concert["actors"]}
        final = rows[-1]
        self.assertTrue(final["bg"].endswith("/06.webp"))
        self.assertEqual(final["image"], final["bg"])
        self.assertTrue(portraits["Joy"].endswith("/wave.webp"))
        self.assertNotIn(final["bg"], json.dumps([rows[:-1], portraits, concert["bg"]]))
        self.assertIn("waving at us", rows[4]["name"])
        self.assertIn("Hold my coat", rows[4]["name"])
        self.assertEqual(rows[-2]["name"], lines("s34", 1)[1]["name"])
        self.assertIn("her coat in her lap", final["name"])
        self.assertTrue(final["name"].endswith("both hands. Joy starts to play."))


class LastHuman(unittest.TestCase):
    def test_one_dinner_signal_and_one_answer_before_the_visitors(self):
        self.assertEqual(list(sequence("g_the_last_human")), ["choice", "words", "decision", "write"])
        crossing = lines("s35", 4)
        choice, = (r for r in crossing if r["actions"])
        self.assertEqual((choice["actor"], choice["replyActor"]), ("Rune", "Iris"))
        self.assertEqual(crossing[0]["optionalEffects"][0]["type"], "memory")
        self.assertTrue(choice["image"].endswith("/beacon.webp"))
        self.assertNotIn("/05.webp", json.dumps(scene("s35", 4)))
        targets = {script(r)["id"]: r for r in crossing if "id" in script(r)}
        expected = {"knock": ["tap.mp3", "echo.mp3"], "beam": ["switch.mp3"]}
        self.assertCountEqual([script(a)["next"] for a in choice["actions"]], expected)
        for a in choice["actions"]:
            self.assertEqual((a["score"], a["countsAsAnswer"], a["isCorrect"]), (0, False, True))
            route = script(a)["next"]
            self.assertEqual(script(a)["set"], {"s35Signal": route})
            previous, label = choice, route
            for cue in expected[route]:
                row = targets[label]
                self.assertLess(crossing.index(previous), crossing.index(row))
                self.assertEqual(script(row)["audio"]["effect"], cue)
                self.assertEqual(row["image"], choice["image"])
                previous, label = row, script(row)["next"]
            self.assertEqual(label, "more")
            self.assertLess(crossing.index(previous), crossing.index(targets[label]))
        self.assertIn("three times", targets["knock"]["name"])
        self.assertIn("single soft tap", targets["echo"]["name"])
        self.assertIn("circle", targets["beam"]["name"])
        self.assertEqual(targets["beam"]["optionalEffects"][0]["type"], "flash")
        self.assertIn("Look up", crossing[-1]["name"])

    def test_both_signals_and_an_older_save_reach_the_same_reunion(self):
        plate = script(lines("s35", 1)[1])["audio"]["effect"]
        self.assertEqual(plate, "plate.mp3")
        for signal in ["knock", "beam", None]:
            saved = json.loads(json.dumps({"s35Signal": signal} if signal else {}))

            def visible(row):
                rule = script(row).get("condition")
                if not rule:
                    return True
                self.assertEqual(rule["operator"], "==")
                return saved.get(rule["variable"]) == rule["value"]

            visitors, glass = (list(filter(visible, lines("s35", i))) for i in [5, 6])
            prompt, = (r for r in visitors if r["dialogType"] == "Write")
            self.assertEqual(prompt["replyActor"], "Iris")
            self.assertIn("coming to the window", after_reply(visitors, prompt)["name"])
            self.assertNotIn("/06.webp", json.dumps(visitors))
            self.assertFalse(scene("s35", 6)["bg"].endswith("/06.webp"))
            self.assertTrue(glass[0]["image"].endswith("/06.webp"))
            self.assertEqual(glass[0]["optionalEffects"][0]["type"], "zoom")
            for s, echo in [("knock", "Three taps"), ("beam", "draws a circle")]:
                self.assertEqual(any(echo in r["name"] for r in glass), signal == s)
            self.assertFalse(any(r["actions"] for r in glass))
            self.assertTrue(any("both breathe air" in r["name"] for r in glass))
            self.assertIn("three of us", glass[-2]["name"])
            self.assertIn("third plate", glass[-1]["name"])
            self.assertEqual(script(glass[-1])["audio"]["effect"], plate)
            self.assertTrue(glass[-1]["bg"].endswith("/table.webp"))
            self.assertNotIn(glass[-1]["bg"], json.dumps(glass[:-1]))

    def test_iris_learns_to_ask_for_evidence_before_proposing_a_family_tie(self):
        knot, = (r for r in lines("s35", 2) if r["actions"])
        self.assertEqual(accepted(knot), {answer_key("She might have tied it herself.")})
        prints = lines("s35", 3)
        build, = (r for r in prints if "words" in script(r))
        self.assertEqual(" ".join(script(build)["words"]), "What makes you think it was a child?")
        self.assertTrue(any(r["name"].startswith("If ") and "might" in r["name"] for r in prints))
        self.assertNotIn("granddaughter", json.dumps([lines("s35", n) for n in range(1, 5)]))
        visitors = lines("s35", 5)
        prompt, = (r for r in visitors if r["dialogType"] == "Write")
        self.assertIn("signed", visitors[visitors.index(prompt) - 1]["name"])
        self.assertNotIn("words", script(prompt))
        self.assertEqual(script(prompt)["mistakes"]["hintAfter"], 2)
        answers = writing("s35", 5)
        self.assertEqual(len(answers), len(prompt["actions"]))
        for text in ("If that woman is my daughter, then that child might be my granddaughter.",
                     "The girl might be my granddaughter if the woman is my daughter.",
                     "If that's my daughter, her little girl might be my granddaughter."):
            self.assertIn(answer_key(text), answers)
        for text in ("The girl must be my granddaughter.", "If that woman is my daughter, I'm her sister.",
                     "If I am her daughter, the girl might be my granddaughter."):
            self.assertNotIn(answer_key(text), answers)


class MidnightDelivery(unittest.TestCase):
    def test_three_fields_and_a_distinct_response_to_each_error(self):
        key = "g_startup_in_trouble"
        self.assertEqual(list(sequence(key)), ["choice", "words", "report", "budget", "write"])
        group = lines("s31", 4)
        task, = (r for r in group if "puzzle" in script(r))
        clues = " ".join(r["name"] for r in group[:group.index(task)])
        for clue in ("eleven forty-five", "one bag", "staff entrance"):
            self.assertIn(clue, clues)
        form = script(task)["puzzle"]
        self.assertEqual(form["kind"], "report")
        fields = [s["name"] for s in form["slots"]]
        self.assertEqual(fields, ["Delivery time", "Meeting point", "Number of trips"])
        self.assertCountEqual(form["options"], [
            "One trip", "Four trips", "Main entrance", "Staff entrance", "8:00 p.m.", "11:45 p.m."])
        self.assertEqual(script(task)["onMiss"], dict(zip(fields, ("break", "door", "trips"))))
        self.assertEqual([s["answer"] for s in form["slots"]], ["11:45 p.m.", "Staff entrance", "One trip"])
        for label, clue in zip(fields, ("break", "unlock", "one bag")):
            retry, = (r for r in group if script(r).get("id") == script(task)["onMiss"][label])
            self.assertIn(clue, retry["name"])
        delivery = group[group.index(task) + 1 + len(set(script(task)["onMiss"].values()))]
        self.assertIn("11:45", delivery["name"])
        self.assertIn("staff entrance", delivery["name"])
        self.assertIn("one bag", delivery["name"])
        self.assertEqual(script(delivery)["audio"]["effect"], "bike.mp3")
        self.assertEqual(delivery["optionalEffects"][0]["type"], "night")
        self.assertNotEqual(scene("s31", 4)["bg"], delivery["bg"])

    def test_a_loss_per_order_but_a_profit_per_group(self):
        opening = lines("s31", 1)[0]
        self.assertEqual(script(opening)["audio"]["effect"], "coin.mp3")
        first, build, write = [next(r for r in lines("s31", c) if r["actions"]) for c in (2, 3, 6)]
        self.assertTrue(all(row["replyActor"] == "Pete" for row in (first, build, write)))
        self.assertEqual(accepted(first), {answer_key("We lose fifty cents per order.")})
        self.assertEqual(" ".join(script(build)["words"]), "We'd make a profit of five dollars and fifty cents.")
        deliveries = lines("s31", 6)
        self.assertIn("four hospitals", deliveries[0]["name"])
        self.assertIn("Ten dollars", deliveries[2]["name"])
        for amount in ("$190", "190 dollars", "one hundred ninety dollars"):
            self.assertIn(answer_key(f"We expect to make a profit of {amount}."), accepted(write))
        self.assertIn("penny", deliveries[-1]["name"])
        self.assertTrue(deliveries[-1]["image"].endswith("/pizza.webp"))


class AlienMuseum(unittest.TestCase):
    def test_crown_experiment_has_two_orders_and_a_recovery_route(self):
        self.assertEqual(list(sequence("g_the_museum_of_humans")), ["silhouettes", "choice", "combine", "words", "write"])
        gallery = scene("s36", 4)
        rows = gallery["items"]
        task, = (r for r in rows if "puzzle" in script(r))
        puzzle = script(task)["puzzle"]
        self.assertEqual(puzzle["kind"], "combine")
        restart, = (r for r in rows if script(r).get("id") == puzzle["missing"])
        gifts = [script(r)["give"] for r in rows[rows.index(restart):rows.index(task)]]
        by_id = {obj["id"]: obj for obj in gifts}
        self.assertCountEqual(by_id, ["crownCopy", "cushion", "potato"])
        self.assertEqual(len(gifts), 3)
        self.assertEqual(len({x["image"] for x in gifts}), 3)
        self.assertEqual(restart["optionalCardEffects"]["collect"]["type"], "flyToBag")
        self.assertTrue(puzzle["consume"])
        self.assertCountEqual(puzzle["inputs"], ["crownCopy", "potato"])
        self.assertEqual(puzzle["result"]["id"], "lunch")
        self.assertIn("replica", restart["name"])
        self.assertNotIn("potato", task["name"])
        self.assertIn("holes", rows[rows.index(task) + 1]["name"])
        # A partial inventory replays the same three gifts by id, never accumulating duplicates.
        for keep in itertools.product((True, False), repeat=3):
            saved = {x["id"]: x for x, present in zip(gifts, keep) if present}
            bag = json.loads(json.dumps(saved))
            if not set(puzzle["inputs"]) <= bag.keys():
                bag.update(by_id)
                self.assertEqual(bag, by_id)
            self.assertLessEqual(set(puzzle["inputs"]), bag.keys())
        for choice in itertools.permutations(by_id, 2):
            valid = set(choice) == set(puzzle["inputs"])
            self.assertEqual(valid, "cushion" not in choice)
            if valid:
                remaining = set(by_id).difference(choice) | {puzzle["result"]["id"]}
                self.assertEqual(remaining, {"cushion", "lunch"})
        self.assertEqual(after_reply(rows, task)["image"], puzzle["result"]["image"])
        self.assertNotIn("/04.webp", json.dumps([gallery["actors"], gallery["bg"], rows[:rows.index(task)]]))
        lifted, = (r for r in rows if "comes with it" in r["name"])
        self.assertTrue(lifted["image"].endswith("/lift.webp"))
        self.assertEqual(lifted["optionalCardEffects"]["enter"]["type"], "float")

    def test_theory_sentence_and_a_new_experiment_in_the_rain(self):
        guess = next(r for r in lines("s36", 3) if r["actions"])
        self.assertEqual(accepted(guess), {answer_key("People might have worn them to keep their feet warm.")})
        build = next(r for r in lines("s36", 4) if r["actions"])
        self.assertEqual(" ".join(script(build)["words"]), "It might have been used to pick up food.")
        rainfall = lines("s36", 5)
        self.assertTrue(rainfall[2]["image"].endswith("/closed.webp"))
        self.assertEqual(script(rainfall[2])["audio"]["effect"], "rain.mp3")
        opened, = (r for r in rainfall if "opens up" in r["name"])
        self.assertEqual(script(opened)["audio"]["effect"], "pop.mp3")
        self.assertNotIn(opened["image"], json.dumps(rainfall[:rainfall.index(opened)]))
        last = lines("s36", 6)
        self.assertEqual([r["replyActor"] for r in [guess, build, last[2]]], ["Pip", "Tor", "Pip"])
        self.assertIn("clothes", last[0]["name"])
        self.assertIn("Professor", last[-1]["name"])
        for option in last[2]["actions"]:
            if "umbrella" in option["name"]:
                translations = {t["lang"]: t["name"] for t in option["translates"]}
                self.assertIn("Regenschirm", translations["de-DE"])
                self.assertIn("paraguas", translations["es-ES"])


class EighthGroup(unittest.TestCase):
    def test_independent_answers_and_near_misses(self):
        for folder, chapter, correct, wrong in [
            ("s31", 6, "We'll make a $190 profit.", "We'll make a $200 profit."),
            ("s33", 6, "You mean a ride home, right?", "Shall I give you a ride home?"),
            ("s34", 5, "I'd rather you not give my number to her.", "I'd rather you give her my number."),
            ("s35", 5, "If this is my daughter, the girl might be my granddaughter.",
             "If this is my daughter, the girl must be my granddaughter."),
            ("s36", 6, "People might have used it to keep their clothes dry.", "People wore it to keep dry."),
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
        for key in ["g_startup_in_trouble", "g_the_great_british_mix_up", "g_the_art_of_saying_no",
                    "g_the_last_human", "g_the_museum_of_humans"]:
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
                        for gift in [step.get("give"), step.get("puzzle", {}).get("result")]:
                            if gift:
                                self.assertTrue((audit.ROOT / gift["image"][1:]).is_file())
                                for key_name in ("name", "text"):
                                    self.assertEqual(set(module["storyTranslations"][gift[key_name]]), audit.LANGS)
                        audio = script(row).get("audio", {})
                        if "effect" in audio:
                            media = audit.ROOT / "story" / module["dpath"] / "audio" / audio["effect"]
                            self.assertGreater(media.stat().st_size, 0)
                            self.assertGreater(audio["pauseMs"], 0)
                self.assertEqual(features, set(module["requiredStoryFeatures"]))
                self.assertEqual(features, set(catalog[key]["requiredStoryFeatures"]))
