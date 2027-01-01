"""Playable clues, consequences and independent replies in the seventh group."""
import itertools
import json
import unittest

import check_story_translations as audit
from story_actions import sequence
from test_story_actions import accepted, lines, scene, script, writing
from test_story_genres import after_reply, answer_key


class ProofAndDirections(unittest.TestCase):
    def test_the_photo_and_bill_establish_facts_but_not_intent_or_payment(self):
        self.assertEqual(list(sequence("g_the_trial_of_humanity")), ["choice", "words", "sort", "write", "switches"])
        net = lines("s24", 2)
        objection, = (r for r in net if r["actions"])
        self.assertEqual(objection["replyActor"], "Ruth")
        self.assertEqual(accepted(objection), {answer_key("Objection. The mark doesn't prove intent.")})
        self.assertTrue(after_reply(net, objection)["name"].startswith("Sustained."))
        for chapter in (1, 2):
            self.assertNotIn("/03.webp", json.dumps(scene("s24", chapter)))
        hearing = lines("s24", 3)
        self.assertIn("Two employees", hearing[1]["name"])
        self.assertEqual(script(hearing[2])["audio"]["effect"], "bill.mp3")
        self.assertEqual(hearing[2]["optionalCardEffects"]["enter"]["type"], "pageTurn")
        self.assertTrue(hearing[2]["image"].endswith("/bill.webp"))
        task, = (r for r in hearing if "puzzle" in script(r))
        self.assertNotIn("replyActor", task)
        game = script(task)["puzzle"]
        self.assertEqual(game["kind"], "sort")
        choices = {v["name"] for v in game["options"]}
        self.assertEqual(choices, {"Proven", "Unproven"})
        facts = {"Two employees cut him free.", "The company billed him for the damage."}
        inferences = {"The crew meant to catch the seal.", "The seal paid the bill."}
        self.assertCountEqual([s["name"] for s in game["slots"]], facts | inferences)
        for group in itertools.product(choices, repeat=4):
            proven = {s["name"] for s, a in zip(game["slots"], group) if a == "Proven"}
            self.assertEqual(proven == facts, group == tuple(s["answer"] for s in game["slots"]))
        retry = hearing[hearing.index(task) + 1]
        self.assertEqual(script(task)["onMiss"], script(retry)["id"])
        self.assertIn("intent", retry["name"])
        self.assertIn("payment", retry["name"])
        self.assertIn("lawyer", after_reply(hearing, task)["name"])

    def test_concession_then_a_new_dispute_and_the_effect_of_the_verdict(self):
        build, = (r for r in lines("s24", 3) if "words" in script(r))
        self.assertEqual(" ".join(script(build)["words"]), "Granted, they saved him. But the company sent him a bill.")
        beach = lines("s24", 5)
        prompt, = (r for r in beach if r["dialogType"] == "Write")
        self.assertEqual((build["replyActor"], prompt["replyActor"]), ("Corvin", "Corvin"))
        self.assertIn("blackout", after_reply(beach, prompt)["name"])
        shutters, = (r for r in beach if script(r).get("puzzle", {}).get("kind") == "switches")
        self.assertIn("Keep the beach dark", beach[beach.index(shutters) - 2]["name"])
        self.assertEqual(script(beach[-1])["audio"]["effect"], "surf.mp3")
        self.assertTrue(beach[-1]["image"].endswith("/dark.webp"))
        self.assertNotIn(beach[-1]["image"], json.dumps(beach[:-1]))
        self.assertIn("finding their net", lines("s24", 6)[-1]["name"])

    def test_use_the_announced_gate_twice_without_mistaking_it_for_the_flight(self):
        self.assertEqual(list(sequence("g_flight_404")), ["choice", "words", "talk", "write", "identify"])
        ticket, = (r for r in lines("s25", 3) if r["actions"])
        self.assertEqual(accepted(ticket), {answer_key("The one for Chicago.")})
        baggage, = (r for r in lines("s25", 4) if "words" in script(r))
        self.assertEqual(" ".join(script(baggage)["words"]), "Where do I pick up my bag?")
        shuttle = lines("s25", 5)
        ask, = (r for r in shuttle if r["dialogType"] == "Write")
        self.assertEqual([r["replyActor"] for r in (ticket, baggage, ask)], ["Lucy"] * 3)
        self.assertIn("404 to Chicago", shuttle[1]["name"])
        self.assertIn("Gate Twelve", shuttle[1]["name"])
        self.assertIn("Terminal B", after_reply(shuttle, ask)["name"])
        task, = (r for r in shuttle if "puzzle" in script(r))
        self.assertNotIn("replyActor", task)
        game = script(task)["puzzle"]
        self.assertEqual(game["kind"], "identify")
        self.assertEqual(len({entry["image"] for entry in game["entries"]}), 3)
        self.assertCountEqual([entry["name"] for entry in game["entries"]],
                              ["Terminal A · Gates 10–15", "Terminal B · Gates 1–9", "Terminal B · Gates 10–15"])
        for entry in game["entries"]:
            sign = entry["name"]
            self.assertTrue((audit.ROOT / entry["image"][1:]).is_file())
            low, high = map(int, sign.split()[-1].split("–"))
            self.assertEqual(sign == game["answer"], sign.startswith("Terminal B") and low <= 12 <= high)
        self.assertEqual(script(task)["onMiss"], script(shuttle[shuttle.index(task) + 1])["id"])
        bus = after_reply(shuttle, task)
        self.assertEqual(script(bus)["audio"]["effect"], "bus.mp3")
        self.assertTrue(bus["image"].endswith("/shuttle.webp"))
        self.assertNotIn(bus["image"], json.dumps(shuttle[:shuttle.index(bus)]))
        gate = scene("s25", 6)
        self.assertTrue(gate["bg"].endswith("/wait.webp"))
        reveal = gate["items"][2]
        self.assertIn("yellow scarf", reveal["name"])
        self.assertEqual(reveal["optionalEffects"][0]["type"], "zoom")
        self.assertNotIn(reveal["image"], json.dumps([gate["bg"], gate["actors"], gate["items"][:2]]))


class MilosFridayShow(unittest.TestCase):
    def test_either_question_order_identifies_the_usual_act(self):
        key = "g_doctor_i_feel_strange"
        self.assertEqual(list(sequence(key)), ["choice", "words", "questions", "write"])
        theater = lines("s27", 4)
        task, = (r for r in theater if "puzzle" in script(r))
        game = script(task)["puzzle"]
        self.assertNotIn("replyActor", task)
        self.assertEqual(game["kind"], "questions")
        self.assertEqual(game["options"], ["One singer", "Two clowns", "Two singers", "One clown"])
        self.assertEqual(game["limit"], 2)
        answer = game["answer"]
        self.assertEqual(game["options"][answer], "Two clowns")
        questions = game["questions"]
        self.assertEqual(len(questions), 2)
        self.assertEqual(set(questions[0]["yes"]), {0, 2})
        self.assertEqual(set(questions[1]["yes"]), {1, 2})
        self.assertIn("singers", questions[0]["name"])
        self.assertIn("usually", questions[1]["name"])
        self.assertEqual(game["demo"][-1], str(answer))
        self.assertCountEqual(game["demo"][:-1], ["q0", "q1"])
        for order in itertools.permutations(questions):
            remaining = set(range(4))
            for n, q in enumerate(order):
                yes = set(q["yes"])
                remaining = {i for i in remaining if (i in yes) == (answer in yes)}
                self.assertEqual(len(remaining), 2 if n == 0 else 1)
            self.assertEqual(remaining, {answer})
        help_text = script(task)["mistakes"]
        self.assertEqual((help_text["hintAfter"], help_text["limit"], help_text["penalty"]), (2, 0, False))
        self.assertEqual(help_text["hint"], game["hint"])
        self.assertEqual(script(theater[theater.index(task) + 1])["id"], script(task)["onMiss"])
        self.assertEqual(after_reply(theater, task)["name"], "Two clowns?")
        self.assertNotIn("clown", " ".join(r["name"] for r in theater[:theater.index(task)]).lower())
        labels = audit.read(f"module/{key}.json")["storyTranslations"]
        for lang in audit.LANGS:
            for group in (game["options"], [q["name"] for q in questions], ["Yes", "No"]):
                translations = {labels[label][lang].split(" · ")[-1].strip() for label in group}
                self.assertNotIn("", translations)
                self.assertEqual(len(translations), len(group))
            self.assertTrue(labels[game["hint"]][lang].strip())

    def test_milo_moves_from_now_to_every_friday_to_every_performance(self):
        early, = (r for r in lines("s27", 2) if r["actions"])
        middle, = (r for r in lines("s27", 3) if "words" in script(r))
        prompt, = (r for r in lines("s27", 5) if r["dialogType"] == "Write")
        self.assertTrue(all(r["replyActor"] == "Milo" for r in (early, middle, prompt)))
        self.assertEqual(accepted(early), {answer_key("No, but my heart is racing.")})
        self.assertEqual(" ".join(script(middle)["words"]), "It happens every Friday at about six.")
        self.assertNotIn("words", script(prompt))
        self.assertNotIn("condition", script(prompt))
        self.assertNotIn("shake", prompt["name"])
        self.assertIn("every time", prompt["name"])
        choices = accepted(prompt)
        self.assertEqual(len(choices), len(prompt["actions"]))
        for reply in ["Before every show, my hands shake.", "No, I can't keep my hands still before each show.",
                      "My hands always start shaking before the show.", "My hands shake every Friday before the show."]:
            self.assertIn(answer_key(reply), choices)
        for wrong in ["My hands shake after every show.", "My hands shake before tonight's show.",
                      "My hands don't shake before every show.", "My heart is racing before the show."]:
            self.assertNotIn(answer_key(wrong), choices)

    def test_the_answer_to_the_knock_becomes_a_role(self):
        module = audit.read("module/g_doctor_i_feel_strange.json")
        bag = scene("s27", 5)
        acts = bag["items"]
        self.assertTrue(bag["bg"].endswith("/bag.webp"))
        reveal = next(r for r in acts if "rolls out" in r["name"])
        self.assertEqual(script(reveal)["audio"]["effect"], "roll.mp3")
        self.assertEqual(reveal["optionalCardEffects"]["enter"]["type"], "sway")
        self.assertNotIn(reveal["image"], json.dumps(acts[:acts.index(reveal)]))
        self.assertNotIn("Red Nose", module["storyChapters"][4]["name"])
        turn = next(i for i, r in enumerate(acts) if r["name"] == "Who's there?")
        self.assertEqual(acts[turn]["actor"], "Rose")
        self.assertIn("Knock, knock", acts[turn - 1]["name"])
        self.assertEqual(acts[turn + 1]["actor"], "Milo")
        self.assertIn("her line", acts[turn + 1]["name"])
        stage = lines("s27", 6)
        self.assertFalse(any(r["actions"] for r in stage))
        self.assertNotIn("/06.webp", module["storyChapters"][5]["bgimg"])
        laugh, = (r for r in stage if script(r).get("audio", {}).get("effect") == "laugh.mp3")
        self.assertIn("left ear", laugh["name"])
        self.assertLess(stage.index(laugh), len(stage) - 2)
        self.assertEqual(script(stage[-2])["audio"]["effect"], script(lines("s27", 3)[0])["audio"]["effect"])
        self.assertEqual(stage[-1]["actor"], "Rose")
        self.assertIn("hear mine", stage[-1]["name"])


class Babysitter(unittest.TestCase):
    def test_eddies_role_changes_who_saves_whom_and_the_bedtime_callback(self):
        self.assertEqual(list(sequence("g_the_accidental_babysitter")), ["choice", "words", "decision", "search", "write"])
        dinner = lines("s28", 3)
        choice, = (r for r in dinner if any("set" in script(a) for a in r["actions"]))
        self.assertEqual(choice["replyActor"], "Eddie")
        self.assertEqual(choice["actor"], "June")
        targets = {script(r)["id"]: r for r in dinner if "id" in script(r)}
        states = [{}]  # Older saves can enter after the decision.
        for a in choice["actions"]:
            self.assertEqual((a["isCorrect"], a["countsAsAnswer"], a["score"]), (True, False, 0))
            role = script(a)["next"]
            state = json.loads(json.dumps(script(a)["set"]))
            self.assertEqual(state, {"s28Role": role})
            states.append(state)
            reaction = targets[role]
            self.assertEqual(reaction["actor"], "June")
            self.assertLess(dinner.index(choice), dinner.index(reaction))
            self.assertEqual(script(reaction)["next"], "race")
            self.assertLess(dinner.index(reaction), dinner.index(targets["race"]))
        self.assertCountEqual([s.get("s28Role") for s in states], [None, "guard", "light"])
        for saved in states:
            with self.subTest(previous=saved):
                def visible(row):
                    rule = script(row).get("condition")
                    if not rule:
                        return True
                    self.assertEqual(rule["operator"], "==")
                    return saved.get(rule["variable"]) == rule["value"]

                race, orders, bedtime = (list(filter(visible, lines("s28", i))) for i in (4, 5, 6))
                for role, rescue, callback in [("guard", "hoodie", "next shift"),
                                               ("light", "flashlight", "lighthouse")]:
                    expected = saved.get("s28Role") == role
                    self.assertEqual(any(rescue in r["name"] for r in race), expected)
                    self.assertEqual(any(callback in r["name"] for r in bedtime), expected)
                task, = (r for r in orders if r["dialogType"] == "Write")
                self.assertEqual(task["replyActor"], "June")
                self.assertFalse(any(r["actions"] for r in race + bedtime))
                self.assertIn("both to sleep", bedtime[-1]["name"])

    def test_wet_captain_needs_new_orders_before_he_gets_the_blanket(self):
        delivery = lines("s28", 1)
        self.assertTrue(any("first. Then tuck him in." in r["name"] for r in delivery))
        egg, = (r for r in lines("s28", 2) if r["actions"])
        self.assertEqual(egg["replyActor"], "Eddie")
        self.assertEqual(accepted(egg), {answer_key("I'll catch it first. Then I'll wash my hands.")})
        practice, = (r for r in lines("s28", 3) if "words" in script(r))
        self.assertEqual(practice["replyActor"], "June")
        self.assertEqual(" ".join(script(practice)["words"]),
                         "I'll clear the table first. Then you can wash the dishes.")
        orders = lines("s28", 5)
        task, = (r for r in orders if r["dialogType"] == "Write")
        self.assertNotIn("words", script(task))
        self.assertEqual(script(task)["mistakes"]["hintAfter"], 2)
        self.assertEqual(script(task)["onMiss"], script(orders[orders.index(task) + 1])["id"])
        answers = writing("s28", 5)
        self.assertTrue(answers.isdisjoint(accepted(egg) | accepted(practice)))
        for text in ("First, dry off the captain. Then tuck him in.",
                     "Dry him off with the towel, then tuck him in with the blanket.",
                     "Please dry him first. Then tuck him in."):
            self.assertIn(answer_key(text), answers)
        for text in ("Tuck him in first. Then dry him off.", "Dry the captain.", "Tuck him in."):
            self.assertNotIn(answer_key(text), answers)
        self.assertNotIn("/05.webp", json.dumps(orders[:orders.index(task) + 2]))
        self.assertTrue(after_reply(orders, task)["bg"].endswith("/05.webp"))

    def test_pancake_splash_and_snore_reveal(self):
        kitchen = scene("s28", 3)
        self.assertFalse(kitchen["bg"].endswith("/03.webp"))
        pan = kitchen["items"]
        self.assertTrue(pan[1]["image"].endswith("/03.webp"))
        self.assertIn("sock", pan[2]["name"])
        race = scene("s28", 4)
        self.assertTrue(race["bg"].endswith("/race.webp"))
        splash, = (r for r in race["items"] if script(r).get("audio", {}).get("effect") == "splash.mp3")
        self.assertIn("fell into the tub", splash["name"])
        self.assertTrue(splash["image"].endswith("/water.webp"))
        self.assertNotIn(splash["image"], json.dumps(race["items"][:race["items"].index(splash)]))
        self.assertTrue(scene("s28", 5)["bg"].endswith("/04.webp"))
        chapter = scene("s28", 6)
        bedtime = chapter["items"]
        snore, = (r for r in bedtime if script(r).get("audio", {}).get("effect") == "snore.mp3")
        self.assertIn("snores", snore["name"])
        self.assertTrue(snore["bg"].endswith("/06.webp"))
        self.assertEqual(snore["optionalEffects"][0]["type"], "night")
        self.assertNotIn(snore["bg"], json.dumps([chapter["bg"], chapter["actors"], bedtime[:bedtime.index(snore)]]))


class WeddingBanks(unittest.TestCase):
    def test_announcement_reaches_grandma_before_the_whole_crowd(self):
        self.assertEqual(list(sequence("g_the_wedding_disaster")), ["choice", "words", "write", "search", "talk"])
        opening = lines("s30", 1)
        choice, build, reply = (next(r for r in lines("s30", chapter) if r["actions"]) for chapter in (2, 4, 5))
        self.assertIn("if you can hear me", opening[2]["name"])
        self.assertIn("white glove", opening[3]["name"])
        self.assertEqual(accepted(choice), {answer_key("The bridge is out. Please wait by the arch.")})
        self.assertEqual(" ".join(script(build)["words"]), "The barge is full. Please stay on shore.")
        for task in [choice, build, reply]:
            self.assertEqual(task["replyActor"], "Lia")
        self.assertEqual(reply["dialogType"], "Write")
        self.assertNotIn("words", script(reply))
        self.assertEqual(script(reply)["mistakes"]["hintAfter"], 2)
        phrases = writing("s30", 5)
        self.assertEqual(len(phrases), len(reply["actions"]))
        for good in ("We're getting married here on the barge. Wave if you can hear me!",
                     "If you can hear us, please wave! We are getting married right here.",
                     "We'll get married right here. Please wave if you can hear us."):
            self.assertIn(answer_key(good), phrases)
        for bad in ("We're getting married here.", "Wave if you can hear us!",
                    "We're getting married here. Wave if you can't hear us!"):
            self.assertNotIn(answer_key(bad), phrases)
        river = scene("s30", 5)
        rows = river["items"]
        first = after_reply(rows, reply)
        together = rows[rows.index(first) + 1]
        self.assertEqual(script(rows[0])["audio"]["effect"], "engine.mp3")
        self.assertIn("white glove", first["name"])
        self.assertEqual(first["image"], opening[3]["image"])
        self.assertNotIn(first["image"], json.dumps(rows[:rows.index(first)]))
        self.assertIn("both banks", together["name"])
        self.assertEqual(together["optionalCardEffects"]["enter"]["type"], "float")
        self.assertNotIn(together["image"], json.dumps([river["bg"], river["actors"], rows[:rows.index(first)]]))

    def test_tray_clue_has_one_hit_and_recoverable_misses(self):
        chapter = scene("s30", 6)
        self.assertNotIn("tray", chapter["name"].lower())
        self.assertNotIn("ring", chapter["name"].lower())
        rows = chapter["items"]
        task, = (r for r in rows if "search" in script(r))
        self.assertNotIn("replyActor", task)
        before = rows[:rows.index(task)]
        self.assertTrue(any("tray" in r["name"] for r in lines("s30", 3)))
        self.assertIn("white glove", " ".join(r["name"] for r in before))
        self.assertIn("clink", before[-1]["name"])
        self.assertEqual(script(before[-1])["audio"]["effect"], "clink.mp3")
        step = script(task)
        board = step["search"]
        width, height = board["width"], board["height"]
        self.assertEqual((width, height), (768, 512))
        self.assertEqual(board["targets"], ["rings"])
        spots = board["spots"]
        self.assertEqual(sum(p["w"] * p["h"] for p in spots), width * height)
        self.assertEqual(len({p["id"] for p in spots}), len(spots))
        for p in spots:
            self.assertTrue(0 <= p["x"] < p["x"] + p["w"] <= width)
            self.assertTrue(0 <= p["y"] < p["y"] + p["h"] <= height)
        for a, b in itertools.combinations(spots, 2):
            self.assertTrue(any(a[k] + a[w] <= b[k] or b[k] + b[w] <= a[k]
                                for k, w in [("x", "w"), ("y", "h")]))

        def tap(x, y):
            label, = (p["id"] for p in spots if p["x"] <= x < p["x"] + p["w"]
                      and p["y"] <= y < p["y"] + p["h"])
            if label in board["targets"]:
                return "hit"
            return step["onMiss"].get(label, step["onMiss"]["*"])

        self.assertEqual(tap(510, 371), "hit")
        self.assertEqual(tap(564, 363), "hit")
        self.assertEqual(tap(380, 125), "frosting")
        self.assertEqual(tap(121, 172), "silver")
        self.assertEqual(tap(629, 162), "rim")
        self.assertEqual(tap(675, 460), "rim")
        offset = rows.index(task) + 1
        retry = rows[offset:offset + 3]
        self.assertCountEqual([script(r)["id"] for r in retry], step["onMiss"].values())
        self.assertEqual([r["actor"] for r in retry], ["Dean", "Lia", "Lia"])
        self.assertEqual(step["mistakes"]["hintAfter"], 2)
        self.assertEqual(step["mistakes"]["limit"], 0)
        self.assertFalse(step["mistakes"]["penalty"])
        translations = audit.read("module/g_the_wedding_disaster.json")["storyTranslations"]
        self.assertEqual(set(translations[step["mistakes"]["hint"]]), audit.LANGS)
        found = rows[offset + len(retry)]
        self.assertIn("Two rings", found["name"])
        self.assertEqual(found["image"], board["image"])
        self.assertNotIn(board["image"], json.dumps(before))
        self.assertEqual(found["optionalCardEffects"]["enter"]["type"], "shine")
        vows = [i for i, r in enumerate(rows) if answer_key(r["name"]) == "i do"]
        self.assertEqual(len(vows), 2)
        self.assertGreater(vows[0], rows.index(found))
        cheer, = (r for r in rows if script(r).get("audio", {}).get("effect") == "cheers.mp3")
        self.assertTrue(vows[0] < rows.index(cheer) < vows[1])
        self.assertTrue(cheer["image"].endswith("/06.webp"))
        self.assertNotIn(cheer["image"], json.dumps([chapter["bg"], chapter["actors"], rows[:rows.index(cheer)]]))
        self.assertIn("can you hear me now", rows[-3]["name"])
        self.assertEqual(vows[-1], len(rows) - 1)


class IndependentReplies(unittest.TestCase):
    def test_alternate_wording_preserves_the_meaning(self):
        for folder, good, bad in [
            ("s24", "Just because they own the hotels doesn't mean they own the beach.",
             "The beach belongs to them, but the hotels don't."),
            ("s24", "The hotels belong to them. The beach doesn't.", "The hotels and the beach belong to them."),
            ("s25", "Excuse me, how do I get to Gate 12?", "How do I get to Gate 404?"),
            ("s25", "Which terminal is Gate Twelve in?", "Where is Flight Twelve?"),
            ("s27", "My hands shake every time I have a show.", "My hands shook once."),
            ("s28", "First dry him, then tuck him into bed.", "Tuck him in, then dry him."),
            ("s30", "We're getting married here. Wave your hand if you can hear me!",
             "We're getting married here. Wave if you can't hear me!"),
        ]:
            with self.subTest(folder=folder, phrase=good):
                prompt, = (r for r in lines(folder, 5) if r["dialogType"] == "Write")
                variants = accepted(prompt)
                self.assertIn(answer_key(good), variants)
                self.assertNotIn(answer_key(bad), variants)
                self.assertEqual(len(variants), len(prompt["actions"]))
                self.assertNotIn("words", script(prompt))
                self.assertEqual(script(prompt)["mistakes"]["hintAfter"], 2)
                self.assertFalse(any(answer_key(r["name"]) in variants
                                     for n in range(1, 5) for r in lines(folder, n)))

    def test_draft_requirements_and_media_match_chapters(self):
        catalog = {c["rUrl"]: c for cat in audit.read("module/stories.json")["cats"] for c in cat["activities"]}
        for key in ["g_the_trial_of_humanity", "g_flight_404", "g_doctor_i_feel_strange",
                    "g_the_accidental_babysitter", "g_the_wedding_disaster"]:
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
                        audio = script(row).get("audio", {})
                        if "effect" in audio:
                            media = audit.ROOT / "story" / module["dpath"] / "audio" / audio["effect"]
                            self.assertGreater(media.stat().st_size, 0)
                            self.assertGreater(audio["pauseMs"], 0)
                self.assertEqual(features, set(module["requiredStoryFeatures"]))
                self.assertEqual(features, set(catalog[key]["requiredStoryFeatures"]))
