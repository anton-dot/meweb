"""Playable clues, consequences and independent replies in the ninth group."""
import itertools
import json
import unittest

import check_story_translations as audit
from story_actions import sequence
from test_story_actions import accepted, lines, scene, script, writing
from test_story_genres import after_reply, answer_key


class DiplomaticMinutes(unittest.TestCase):
    def test_a_clerk_can_record_talks_without_naming_a_chair(self):
        key = "g_the_man_who_never_lied"
        self.assertEqual(list(sequence(key)), ["choice", "words", "elimination", "talk", "write"])
        rows = lines("s37", 3)
        board, = (r for r in rows if "puzzle" in script(r))
        i = rows.index(board)
        self.assertNotIn("replyActor", board)
        self.assertIn("standing up", rows[i - 2]["name"])
        self.assertIn("chairs aside", rows[i - 1]["name"])
        self.assertEqual(script(rows[i - 1])["audio"]["effect"], "chairs.mp3")
        step = script(board)
        p = step["puzzle"]
        self.assertIn("Neither is in charge", p["clues"][0])
        self.assertEqual(script(rows[i + 1])["id"], step["onMiss"])
        self.assertIn("chair a meeting", rows[i + 1]["name"])
        self.assertEqual(step["mistakes"]["hintAfter"], 2)
        self.assertEqual(step["mistakes"]["hint"], p["hint"])
        self.assertEqual(len(p["options"]), 4)
        self.assertCountEqual(p["demo"], set(range(4)) - {p["answer"]})
        for cuts in itertools.permutations(range(4), 3):
            last, = set(range(4)) - set(cuts)
            text = p["options"][last]
            truthful = "took their seats" not in text and "chaired" not in text
            self.assertEqual(last == p["answer"], truthful)
        recorded = after_reply(rows, board)
        self.assertEqual(recorded["actor"], "Clerk")
        self.assertIn(p["options"][p["answer"]], recorded["name"])
        self.assertIn("past tense", rows[-1]["name"])
        ui = audit.read(f"module/{key}.json")["storyTranslations"]
        for lang in audit.LANGS:
            unique = {ui[s][lang].split(" · ")[-1] for s in p["options"]}
            self.assertEqual(len(unique), 4)
            self.assertTrue(ui[p["hint"]][lang] and ui[p["clues"][0]][lang])
        for n in (3, 6):
            clerk, = (a for a in scene("s37", n)["actors"] if a["id"] == "Clerk")
            self.assertTrue(clerk["image"].endswith("/clerk.webp"))

    def test_understatement_saves_the_son_and_the_eggs(self):
        self.assertIn("a little tight", lines("s37", 1)[-2]["name"])
        choice, = (r for r in lines("s37", 2) if r["actions"])
        self.assertEqual(choice["replyActor"], "Ren")
        self.assertEqual(accepted(choice), {answer_key("You still haven't answered my question.")})
        self.assertIn("first boat", lines("s37", 2)[-1]["name"])
        seats, = (r for r in lines("s37", 3) if "words" in script(r))
        self.assertIn("slight problem", " ".join(script(seats)["words"]))
        danger = scene("s37", 5)
        self.assertTrue(all(a["image"].endswith("/boat.webp") for a in danger["actors"]))
        rows = danger["items"]
        self.assertEqual(script(rows[0])["audio"]["effect"], "gull.mp3")
        eggs, = (r for r in rows if "every nest" in r["name"])
        self.assertTrue(eggs["image"].endswith("/flags.webp"))
        self.assertEqual(eggs["optionalEffects"][0]["type"], "zoom")
        task, = (r for r in rows if r["dialogType"] == "Write")
        self.assertEqual([seats["replyActor"], task["replyActor"]], ["Basil", "Basil"])
        self.assertLess(rows.index(eggs), rows.index(task))
        answers = writing("s37", 5)
        self.assertIn(answer_key("I think landing here is a little dangerous."), answers)
        self.assertIn(answer_key("Landing may be a little risky."), answers)
        self.assertNotIn(answer_key("Landing here is a little safer."), answers)
        self.assertIn("crush", after_reply(rows, task)["name"])
        self.assertIn("waves back", rows[-1]["name"])
        by_text = {a["name"]: {t["lang"]: t["name"] for t in a["translates"]} for a in task["actions"]}
        for lang in audit.REQUIRED:
            locations = {by_text[s + " might be a little risky."][lang]
                         for s in ("Landing here", "Landing on the island", "Landing troops here")}
            self.assertEqual(len(locations), 3)
        ending = lines("s37", 6)
        self.assertEqual(script(ending[1])["audio"]["effect"], "pen.mp3")
        self.assertIn("both flags", ending[1]["name"])
        self.assertIn("saved my neck", ending[-1]["name"])


class UniverseInterview(unittest.TestCase):
    def test_the_towns_decide_only_after_the_independent_proposal(self):
        key = "g_the_universe_is_hiring"
        self.assertEqual(list(sequence(key)), ["choice", "words", "write", "decision"])
        thaw, = (r for r in lines("s39", 4) if "ice cracks" in r["name"])
        self.assertEqual(script(thaw)["audio"]["effect"], "thaw.mp3")
        self.assertEqual(thaw["optionalEffects"][0]["type"], "sunbeams")
        lever = lines("s39", 5)
        proposal, offer = (r for r in lever if r["actions"])
        self.assertEqual(proposal["dialogType"], "Write")
        self.assertEqual(proposal["replyActor"], "Tavi")
        self.assertIn("if, might, and share", proposal["name"])
        self.assertIn("If we let them decide", lever[lever.index(proposal) + 1]["name"])
        self.assertIn("When would you use", after_reply(lever, proposal)["name"])
        self.assertIn("they might share it if we left it up to them", accepted(proposal))
        self.assertIn("if they had a choice they might share the boat", accepted(proposal))
        self.assertNotIn("if they had a choice they would share the boat", accepted(proposal))
        removal = lever[lever.index(offer) - 1]
        self.assertEqual(script(removal)["audio"]["effect"], "lever.mp3")
        self.assertEqual(removal["optionalCardEffects"]["enter"]["type"], "dissolve")
        self.assertEqual(offer["image"], removal["bg"])
        self.assertEqual((offer["actor"], offer["replyActor"]), ("Orr", "Tavi"))
        outcomes = {"crew": "scrub the deck", "cargo": "flour mill"}
        labels = {script(r)["id"]: r for r in lever if "id" in script(r)}
        self.assertCountEqual([script(a)["next"] for a in offer["actions"]], outcomes)
        for a in offer["actions"]:
            route = script(a)["next"]
            self.assertEqual((a["isCorrect"], a["score"], a["countsAsAnswer"]), (True, 0, False))
            self.assertEqual(script(a)["set"], {"s39Help": route})
            self.assertIn(outcomes[route], labels[route]["name"])
            self.assertEqual(script(labels[route])["next"], "letters")
            self.assertLess(lever.index(offer), lever.index(labels[route]))
            self.assertLess(lever.index(labels[route]), lever.index(labels["letters"]))
        self.assertIn("writing to each other", labels["letters"]["name"])

    def test_joint_reference_remembers_the_offer_and_handles_old_saves(self):
        choices, = (r["actions"] for r in lines("s39", 5) if any("set" in script(a) for a in r["actions"]))
        finale = lines("s39", 6)
        self.assertNotIn("ferry.webp", json.dumps(scene("s39", 5)))
        saved = {}
        for offer in [None, *choices, choices[0]]:
            if offer:
                saved.update(script(offer)["set"])
            state = json.loads(json.dumps(saved))

            def visible(row):
                rule = script(row).get("condition")
                if not rule:
                    return True
                self.assertEqual(rule["operator"], "==")
                return state.get(rule["variable"]) == rule["value"]

            rows = list(filter(visible, finale))
            joint, = (r for r in rows if "Hire her" in r["name"])
            trial, = (r for r in rows if "test run" in r["name"])
            self.assertIn("ferry", joint["name"])
            expected = {"crew": "six captains", "cargo": "Warm bread"}.get(state.get("s39Help"))
            notes = rows[rows.index(joint) + 1:rows.index(trial)]
            self.assertEqual(len(notes), int(bool(expected)))
            if expected:
                self.assertIn(expected, notes[0]["name"])
            self.assertEqual(script(trial)["audio"]["effect"], "horn.mp3")
            self.assertEqual(trial["image"], "/story/s39/bg/ferry.webp")
            self.assertNotIn(trial["image"], json.dumps(rows[:rows.index(trial)]))
            self.assertEqual(rows[rows.index(trial) + 1]["bg"], scene("s39", 6)["bg"])
            self.assertIn("Navigation for Beginners", rows[-3]["name"])
            self.assertIn("Two whole towns", rows[-1]["name"])


class TheLastBus(unittest.TestCase):
    def test_the_first_stop_rebuilds_the_map(self):
        key = "g_one_stop_for_a_fare"
        audit.check_story(key)
        self.assertEqual(list(sequence(key)), ["choice", "place", "words", "talk", "write"])
        opening = scene("s41", 1)
        self.assertIn("just past the school, before the park", opening["items"][3]["name"])
        self.assertEqual(script(opening["items"][-1])["audio"]["effect"], "knock.mp3")
        doors = scene("s41", 2)
        entry, = (r for r in doors["items"] if r["actions"])
        self.assertEqual(entry["replyActor"], "Jisu")
        self.assertIn("front", after_reply(doors["items"], entry)["name"])
        self.assertNotIn("/02.webp", json.dumps([opening, doors["bg"], doors["actors"]]))
        self.assertTrue(after_reply(doors["items"], entry)["image"].endswith("/02.webp"))
        ticket = lines("s41", 3)[3]
        self.assertEqual(script(ticket)["audio"]["effect"], "fold.mp3")
        self.assertIn("folds", ticket["name"])
        chapter = scene("s41", 4)
        self.assertIn("place", chapter["requiredStoryFeatures"])
        rows = chapter["items"]
        self.assertEqual(rows[0]["optionalCardEffects"]["enter"]["type"], "dissolve")
        task, = (r for r in rows if "puzzle" in script(r))
        self.assertNotIn("replyActor", task)
        start = rows.index(task)
        self.assertIn("Dad's map", rows[start - 2]["name"])
        self.assertIn("past the school", rows[start - 1]["name"])
        self.assertIn("park's up ahead, then the store", rows[start - 1]["name"])
        board = script(task)["puzzle"]
        targets = {s["name"]: s["answer"] for s in board["slots"]}
        self.assertEqual(targets, {"Just after the stop": "Park", "Just before the stop": "School"})
        cards = {o["name"]: o["image"] for o in board["options"]}
        self.assertEqual(set(cards), {"School", "Store", "Park"})
        ui = audit.read(f"module/{key}.json")["storyTranslations"]
        for label in [*targets, *cards, board["hint"]]:
            self.assertEqual(set(ui[label]), audit.LANGS)
        for name, path in cards.items():
            self.assertEqual(path, f"/story/s41/img/{name.lower()}.webp")
            self.assertTrue((audit.ROOT / path[1:]).is_file())
        replies = rows[start + 1:start + 4]
        self.assertTrue(all(r["actor"] == "Pul" and not r["actions"] for r in replies))
        misses = {script(r)["id"]: r["name"] for r in replies}
        feedback = script(task)["onMiss"]
        self.assertEqual(set(misses), set(feedback.values()))
        self.assertEqual(script(task)["mistakes"]["hintAfter"], 2)
        self.assertFalse(script(task)["mistakes"]["penalty"])
        # As in AssignmentRun, inspect the first incorrect slot in reading order.
        wins = []
        for fill in itertools.permutations(cards, 2):
            wrong = next((x for x, y in zip(fill, targets.values()) if x != y), None)
            if wrong is None:
                wins.append(fill)
            else:
                clue = {"Store": "too far", "Park": "swings", "School": "clock"}[wrong]
                self.assertIn(clue, misses[feedback[wrong]])
        self.assertEqual(wins, [("Park", "School")])
        restored = rows[start + 4]
        self.assertIn("blue dot", restored["name"])
        self.assertEqual(restored["image"], cards["Store"])
        request, = (r for r in rows if r["actions"])
        self.assertLess(rows.index(restored), rows.index(request))
        self.assertEqual(request["replyActor"], "Jisu")
        self.assertEqual(" ".join(script(request)["words"]), "Could you go past the store, please?")
        self.assertIn("slides past", after_reply(rows, request)["name"])

    def test_a_new_pair_of_landmarks_then_the_paper_sneezes(self):
        stop = scene("s41", 5)
        rows = stop["items"]
        self.assertIn("blue dot", rows[0]["name"])
        task, written = (r for r in rows if r["actions"])
        self.assertEqual(task["replyActor"], "Jisu")
        self.assertNotIn("past the bakery", json.dumps(rows[:rows.index(task)]).lower())
        options = writing("s41", 5)
        self.assertEqual(len(options), len(task["actions"]))
        for reply in ["Let me off just past the bakery, before the bridge.",
                      "Could you please stop just past the bakery and before the bridge?",
                      "Can I get off just past the bakery but before the bridge?",
                      "Before the bridge, just past the bakery, please."]:
            self.assertIn(answer_key(reply), options)
        for reply in ["Past the bridge, before the bakery.", "Past the bakery.", "Before the bridge."]:
            self.assertNotIn(answer_key(reply), options)
        self.assertIn("brakes", after_reply(rows, written)["name"])
        self.assertFalse(rows[-2]["actor"])
        self.assertIn("inside the paper", rows[-2]["name"])
        self.assertNotIn("Dad", {a["id"] for a in stop["actors"]})
        ending = scene("s41", 6)
        home = ending["items"]
        first = next(a["image"] for a in ending["actors"] if a["id"] == home[0]["actor"])
        self.assertNotIn("/06.webp", json.dumps([stop, ending["bg"], first, home[:2]]))
        self.assertEqual(script(home[1])["audio"]["effect"], "unfold.mp3")
        self.assertTrue(home[2]["bg"].endswith("/06.webp"))
        self.assertEqual(home[2]["optionalCardEffects"]["enter"]["type"], "pageTurn")
        self.assertIn("your dumplings", home[3]["name"])
        self.assertNotIn("plate", " ".join(r["name"] for r in home[:-1]))
        self.assertIn("horn", home[-2]["name"])
        self.assertEqual(home[-1]["actor"], "Pul")
        self.assertTrue(home[-1]["image"].endswith("/faces.webp"))
        self.assertEqual(home[-1]["name"], "You drew me first.")


class TheEighthRib(unittest.TestCase):
    def test_pick_the_screw_between_bell_and_red_pencil(self):
        key = "g_umbrella_under_the_bed"
        self.assertEqual(list(sequence(key)), ["choice", "search", "words", "write", "decision"])
        rows = lines("s40", 2)
        search, = (r for r in rows if "search" in script(r))
        self.assertIn("below the bell, next to the red pencil", search["name"])
        self.assertEqual(search["actor"], "Nao")
        step = script(search)
        board = step["search"]
        self.assertEqual(board["image"], "/story/s40/img/desk.webp")
        self.assertEqual((board["width"], board["height"]), (768, 512))
        self.assertEqual(board["targets"], ["screw"])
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


        # Probe both ends of the stem and the two matching screws, then both landmarks.
        for x, y, reply in [(369, 363, "hit"), (369, 415, "hit"), (125, 111, "lamp"),
                            (653, 237, "truck"), (425, 395, "metal"), (350, 114, "metal")]:
            self.assertEqual(tap(x, y), reply)
        i = rows.index(search)
        self.assertCountEqual([script(r)["id"] for r in rows[i+1:i+4]], step["onMiss"].values())
        self.assertIn("tightens the screw", rows[i+4]["name"])
        self.assertTrue(rows[i+4]["image"].endswith("/02.webp"))
        self.assertEqual(step["mistakes"]["hintAfter"], 2)
        self.assertFalse(step["mistakes"]["penalty"])

    def test_sitting_down_and_opening_the_umbrella_follow_their_cues(self):
        bedroom = scene("s40", 3)
        rows = bedroom["items"]
        task, = (r for r in rows if r["actions"])
        self.assertEqual(task["replyActor"], "Ren")
        self.assertEqual(" ".join(script(task)["words"]), "Please sit next to me.")
        self.assertNotIn("/03.webp", json.dumps([bedroom["bg"], bedroom["actors"], rows[:rows.index(task)]]))
        self.assertTrue(after_reply(rows, task)["bg"].endswith("/03.webp"))
        self.assertEqual(script(rows[0])["audio"]["effect"], "click.mp3")
        directions, = (r for r in lines("s40", 4) if r["actions"])
        self.assertTrue(directions["image"].endswith("/04.webp"))
        self.assertEqual(directions["replyActor"], "Ren")
        city = scene("s40", 5)
        self.assertTrue(city["bg"].endswith("/04.webp"))
        self.assertTrue(city["items"][0]["bg"].endswith("/05.webp"))
        self.assertEqual(city["items"][0]["optionalEffects"][0]["type"], "zoom")
        self.assertEqual(script(city["items"][0])["audio"]["effect"], "lid.mp3")
        last = lines("s40", 6)
        self.assertEqual(script(last[3])["audio"]["effect"], "click.mp3")
        self.assertTrue(last[3]["bg"].endswith("/tear.webp"))
        self.assertTrue(last[-1]["image"].endswith("/street.webp"))
        self.assertIn("I brought it", last[-1]["name"])


class AMapForBlot(unittest.TestCase):
    def test_use_both_clues_then_give_the_dragon_directions(self):
        key = "g_dragon_in_the_margins"
        self.assertEqual(list(sequence(key)), ["bridges", "choice", "identify", "words", "write"])
        opening = scene("s42", 1)
        self.assertEqual(opening["items"][6]["actor"], "")
        self.assertTrue(opening["items"][8]["bg"].endswith("/02.webp"))
        ferry = scene("s42", 3)
        self.assertNotIn("/03.webp", json.dumps([ferry["actors"], ferry["items"][:6]]))
        self.assertEqual(script(ferry["items"][6])["audio"]["effect"], "dry.mp3")
        chapter = scene("s42", 4)
        rows = chapter["items"]
        pick, = (r for r in rows if "puzzle" in script(r))
        step = script(pick)
        puzzle = step["puzzle"]
        choices = {c["name"]: c["image"] for c in puzzle["entries"]}
        self.assertIn("paths are yellow", pick["name"])
        self.assertIn("to the dock", pick["name"])
        self.assertEqual(choices, {
            "Blue line to the dock": "/story/s42/img/blue.webp",
            "Yellow line to the stove": "/story/s42/img/stove.webp",
            "Yellow line to the dock": "/story/s42/img/dock.webp",
        })
        labels = audit.read(f"module/{key}.json")["storyTranslations"]
        for title in [*choices, puzzle["guide"]["name"], puzzle["hint"]]:
            self.assertEqual(set(labels[title]), audit.LANGS)
        for picture in choices.values():
            self.assertTrue((audit.ROOT / picture[1:]).is_file())
        self.assertEqual(puzzle["answer"], "Yellow line to the dock")
        self.assertEqual(set(step["onMiss"]), choices.keys() - {puzzle["answer"]})
        replies = {script(r).get("id"): r["name"] for r in rows}
        self.assertIn("full", replies[step["onMiss"]["Blue line to the dock"]])
        self.assertIn("fire", replies[step["onMiss"]["Yellow line to the stove"]])
        self.assertNotIn("/04.webp", json.dumps([chapter["bg"], chapter["actors"], rows[:rows.index(pick)]]))
        self.assertTrue(rows[rows.index(pick)+3]["bg"].endswith("/04.webp"))
        task, = (r for r in rows if r["actions"])
        self.assertEqual(task["replyActor"], "Lan")
        self.assertEqual(" ".join(script(task)["words"]), "Follow the yellow line. Stop at the dock.")

    def test_the_ferry_moves_only_after_the_water_returns(self):
        rows = lines("s42", 5)
        task, = (r for r in rows if r["actions"])
        self.assertTrue(task["image"].endswith("/05.webp"))
        self.assertEqual(task["replyActor"], "Lan")
        self.assertNotIn("/06.webp", json.dumps(rows[:rows.index(task)]))
        reveal = after_reply(rows, task)
        self.assertEqual(reveal["optionalCardEffects"]["enter"]["type"], "ink")
        self.assertEqual(script(reveal)["audio"]["effect"], "ink.mp3")
        self.assertTrue(reveal["image"].endswith("/06.webp"))
        end = scene("s42", 6)
        self.assertTrue(end["bg"].endswith("/bridge.webp"))
        self.assertIn("new bridge", end["items"][0]["name"])
        pond = end["items"][5]
        self.assertIn("Hic!", end["items"][4]["name"])
        self.assertTrue(pond["image"].endswith("/lake.webp"))
        self.assertEqual(script(pond)["audio"]["effect"], "drop.mp3")
        self.assertEqual(pond["optionalCardEffects"]["enter"]["type"], "ripple")
        self.assertEqual(end["items"][-1]["name"], "Lake Hiccup.")


class NinthGroup(unittest.TestCase):
    def test_independent_answers_and_near_misses(self):
        self.assertIn("you might finish", lines("s39", 1)[-1]["name"])
        for folder, chapter, correct, wrong in [
            ("s37", 5, "Landing here might be a little risky.", "Landing here is safe."),
            ("s39", 5, "If we leave the decision to them, they might share the boat.",
             "If we leave the decision to them, they must share the boat."),
            ("s40", 4, "The yellow handle is under the bed, next to the box.",
             "The yellow handle is on the bed, next to the box."),
            ("s41", 5, "Before the bridge, just past the bakery, please.", "Past the bridge, before the bakery."),
            ("s42", 5, "Follow the blue line. Stop when you reach the fork.",
             "Follow the blue line. Stop at the stove."),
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

    def test_special_effects_mark_the_change_in_each_scene(self):
        minutes = scene("s37", 6)
        words = minutes["items"]
        self.assertNotIn("/06.webp", json.dumps([minutes["bg"], minutes["actors"], words[:5]]))
        self.assertIn("captured both flags", words[5]["name"])
        self.assertTrue(words[5]["bg"].endswith("/06.webp"))
        for folder, chapter, text, kind in [
            ("s37", 6, "captured both flags", "curtain"),
            ("s39", 6, "test run", "sway"),
            ("s40", 6, "opens over Dad", "iris"),
            ("s41", 5, "hits the brakes", "shake"),
            ("s42", 4, "unrolls the map", "pageTurn"),
        ]:
            with self.subTest(folder=folder):
                row, = (r for r in lines(folder, chapter) if text in r["name"])
                fx = row["optionalCardEffects"]["enter"]
                self.assertEqual((fx["type"], fx["target"]), (kind, "illustration"))
                self.assertFalse(row["actions"])

    def test_draft_requirements_and_media_match_chapters(self):
        catalog = {c["rUrl"]: c for cat in audit.read("module/stories.json")["cats"] for c in cat["activities"]}
        for key in ["g_the_man_who_never_lied", "g_the_universe_is_hiring", "g_umbrella_under_the_bed",
                    "g_one_stop_for_a_fare", "g_dragon_in_the_margins"]:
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
