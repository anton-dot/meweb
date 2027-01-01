"""Playable clues, consequences and independent replies in the tenth group."""
import itertools
import json
import unittest

import check_story_translations as audit
from story_actions import sequence
from test_story_actions import accepted, lines, scene, script, writing
from test_story_genres import after_reply, answer_key


class LinhsFirstShow(unittest.TestCase):
    def test_find_the_lock_before_grandpas_secret(self):
        self.assertEqual(list(sequence("g_key_in_the_wooden_fish")), ["choice", "words", "write", "search"])
        rows = lines("s43", 5)
        search, = (r for r in rows if "search" in script(r))
        self.assertIn("along the edge", search["name"])
        self.assertEqual(search["actor"], "Mai")
        step = script(search)
        board = step["search"]
        self.assertEqual(board["image"], "/story/s43/img/table.webp")
        self.assertEqual((board["width"], board["height"]), (768, 512))
        self.assertEqual(board["targets"], ["lock"])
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

        for x, y, reply in [(456, 344, "hit"), (454, 401, "hit"), (44, 379, "wood"),
                            (196, 341, "turn"), (633, 405, "rim"), (356, 108, "rim")]:
            self.assertEqual(tap(x, y), reply)
        i = rows.index(search)
        self.assertCountEqual([script(r)["id"] for r in rows[i+1:i+4]], step["onMiss"].values())
        self.assertNotIn("/05.webp", json.dumps(rows[:i+4]))
        self.assertIn("keyhole", rows[i+4]["name"])
        self.assertEqual(script(rows[i+6])["audio"]["effect"], "bolt.mp3")
        self.assertEqual(rows[i+7]["optionalCardEffects"]["enter"]["type"], "slide")
        self.assertTrue(rows[i+7]["bg"].endswith("/fish.webp"))

    def test_key_and_fish_drop_on_the_two_bows(self):
        one = scene("s43", 1)
        six = scene("s43", 6)
        self.assertEqual(one["actors"][1], six["actors"][1])
        self.assertTrue(one["actors"][1]["image"].endswith("/grandpa.webp"))
        self.assertEqual(one["items"][2]["name"], six["items"][2]["name"].split(", ")[1].capitalize())
        self.assertEqual(script(lines("s43", 3)[0])["audio"]["effect"], "key.mp3")
        self.assertEqual(script(six["items"][4])["audio"]["effect"], "water.mp3")
        self.assertEqual(six["items"][4]["optionalCardEffects"]["enter"]["type"], "ripple")


class TheFoalsName(unittest.TestCase):
    def test_both_guesses_lift_the_yurt_but_only_the_call_reverses_the_wind(self):
        self.assertEqual(list(sequence("g_foal_of_the_north_wind")), ["choice", "words", "talk", "write", "report"])
        self.assertNotIn("/02.webp", json.dumps(scene("s44", 1)))
        for row in (lines("s44", 2)[6], lines("s44", 3)[4]):
            self.assertEqual(row["optionalEffects"][0]["type"], "shockwave")
            self.assertEqual(script(row)["audio"]["effect"], "wind.mp3")
        rows = lines("s44", 5)
        self.assertIn("One long sound, then two short ones", rows[0]["name"])
        self.assertEqual(script(rows[0])["audio"]["effect"], "call.mp3")
        step = script(rows[4])
        p = step["puzzle"]
        self.assertEqual(p["kind"], "report")
        self.assertEqual([s["answer"] for s in p["slots"]], ["Long", "Short", "Short"])
        self.assertEqual([s["name"] for s in p["slots"]], ["First sound", "Second sound", "Last sound"])
        self.assertEqual(step["mistakes"]["hintAfter"], 2)
        self.assertFalse(step["mistakes"]["penalty"])
        outcomes = []
        for sounds in itertools.product(p["options"], repeat=3):
            error = next((v for v, slot in zip(sounds, p["slots"]) if v != slot["answer"]), None)
            if error:
                miss = step["onMiss"][error]
                self.assertIn(miss, [script(rows[i])["id"] for i in (5, 6)])
                outcomes.append(miss)
            else:
                outcomes.append("ok")
        self.assertCountEqual(outcomes, ["hold"]*4 + ["quick"]*3 + ["ok"])
        self.assertEqual(script(rows[7])["audio"]["effect"], "call.mp3")
        self.assertIn("other way", rows[8]["name"])
        self.assertEqual(script(rows[8])["audio"]["effect"], "wind.mp3")
        self.assertTrue(lines("s44", 6)[5]["bg"].endswith("/home.webp"))


class TheShadowSignsOnce(unittest.TestCase):
    def test_check_the_original_before_reporting_the_limit(self):
        key = "g_shadow_with_a_day_job"
        self.assertEqual(list(sequence(key)), ["choice", "contradiction", "words", "write"])
        ui = audit.read(f"module/{key}.json")["storyTranslations"]
        chapter = scene("s45", 4)
        self.assertTrue({"contradiction", "inventory"}.issubset(chapter["requiredStoryFeatures"]))
        rows = chapter["items"]
        task, = (r for r in rows if "puzzle" in script(r))
        self.assertNotIn("replyActor", task)
        pos = rows.index(task)
        step = script(task)
        puzzle = step["puzzle"]
        self.assertEqual(step["mistakes"]["hintAfter"], 2)
        self.assertFalse(step["mistakes"]["penalty"])
        self.assertEqual(step["mistakes"]["hint"], puzzle["hint"])
        testimony = " ".join(r["name"] for r in rows[:pos] if r["actor"] == "Director")
        for claim in puzzle["statements"]:
            self.assertIn(claim, testimony)
            self.assertEqual(set(ui[claim]), audit.LANGS)
        documents = {script(r)["give"]["id"]: script(r)["give"] for r in rows[:pos] if "give" in script(r)}
        self.assertIn("sunlight", documents["paySlip"]["text"])
        self.assertIn("One morning only", documents["signedForm"]["text"])
        start, = (i for i, r in enumerate(rows[:pos]) if script(r).get("id") == puzzle["missing"])
        for row in rows[start:pos]:
            self.assertEqual(row["optionalCardEffects"]["collect"]["type"], "flyToBag")
            doc = script(row)["give"]
            self.assertEqual(doc["image"], row["image"])
            for label in ("name", "text"):
                self.assertEqual(set(ui[doc[label]]), audit.LANGS)
        for inventory in (set(), {"signedForm"}, {"paySlip"}):
            inventory.update(script(r)["give"]["id"] for r in rows[start:pos])
            self.assertEqual(inventory, {"signedForm", "paySlip"})
        retries = {script(r)["id"]: r["name"] for r in rows[pos+1:pos+3]}
        self.assertEqual(set(retries), set(step["onMiss"].values()))
        self.assertEqual(len(puzzle["statements"]), 2)
        for claim, evidence in itertools.product(puzzle["statements"], documents):
            correct = claim == puzzle["statement"] and evidence == puzzle["evidence"]
            self.assertEqual(correct, "week" in claim and evidence == "signedForm")
            if not correct:
                reason = step["onMiss"].get(evidence, step["onMiss"]["*"])
                self.assertIn("paid me" if evidence == "paySlip" else "how long", retries[reason])
        self.assertIn("line above", rows[pos+3]["name"])
        build, = (r for r in rows if "words" in script(r))
        self.assertGreater(rows.index(build), pos+3)
        self.assertEqual(" ".join(script(build)["words"]), "She agreed to cover one shift.")
        self.assertEqual(build["replyActor"], "Raka")
        torn = after_reply(rows, build)
        self.assertIn("tears up", torn["name"])
        self.assertEqual(script(torn)["audio"]["effect"], "tear.mp3")
        self.assertEqual(torn["optionalCardEffects"]["enter"]["type"], "shake")

    def test_raka_reports_the_boundary_but_his_shadow_sets_the_terms(self):
        early, = (r for r in lines("s45", 2) if r["actions"])
        self.assertEqual(early["replyActor"], "Raka")
        self.assertEqual(accepted(early), {answer_key("She said she'd stay until noon.")})
        rows = lines("s45", 5)
        talk, = (r for r in rows if r["actions"])
        self.assertEqual(talk["replyActor"], "Raka")
        for phrase in ("give up the rest of her arm", "give you her entire arm", "give you what's left of her arm"):
            self.assertIn(answer_key("She never agreed to " + phrase), accepted(talk))
        for bad in ("She agreed to give you her arm.", "She never agreed to give you a lesson."):
            self.assertNotIn(answer_key(bad), accepted(talk))
        self.assertIn("takes his seat", after_reply(rows, talk)["name"])
        self.assertEqual(rows[-1]["actor"], "Shadow")
        end = lines("s45", 6)
        self.assertIn("My fee", end[2]["name"])
        self.assertEqual(end[2]["actor"], "Shadow")
        self.assertIn("One lesson", end[-3]["name"])
        self.assertIn("next morning", end[-2]["name"])
        self.assertIn("elbow", end[-2]["name"])
        self.assertTrue(end[-1]["bg"].endswith("/dawn.webp"))
        self.assertEqual(end[-1]["optionalEffects"][0]["type"], "sunbeams")
        self.assertNotIn("/dawn.webp", json.dumps(end[:-1]))


class SmallestLoaf(unittest.TestCase):
    def test_the_promise_needs_one_whole_loaf(self):
        self.assertEqual(list(sequence("g_smallest_loaf")), ["choice", "words", "identify", "talk", "write"])
        opening = scene("s46", 1)
        self.assertNotIn("/02.webp", json.dumps(opening))
        self.assertIn("Would you like to see", opening["items"][-2]["name"])
        rows = lines("s46", 2)
        task, = (r for r in rows if r["actions"])
        i = rows.index(task)
        self.assertEqual(task["replyActor"], "Aziz")
        self.assertIn("one whole loaf", rows[i - 1]["name"])
        self.assertEqual(accepted(task), {answer_key("Would you like one smaller loaf?")})
        feedback = {script(r)["id"]: r for r in rows[i + 1:i + 3]}
        routes = {action["name"]: script(action).get("onMiss", script(task)["onMiss"])
                  for action in task["actions"] if not action["isCorrect"]}
        self.assertCountEqual(routes.values(), feedback)
        self.assertIn("Just one", feedback[routes["Would you like two smaller loaves?"]]["name"])
        self.assertIn("herself", feedback[routes["Would you like half a loaf?"]]["name"])
        self.assertTrue(all(row["actor"] == "Boy" for row in feedback.values()))
        self.assertEqual(after_reply(rows, task)["name"], "Yes, please. A light one.")
        self.assertIn("Both handles", lines("s46", 3)[-1]["name"])

    def test_the_lid_and_the_two_handles_rule_out_different_pieces(self):
        chapter = scene("s46", 4)
        rows = chapter["items"]
        invitation, = (r for r in rows if "words" in script(r))
        self.assertEqual(invitation["replyActor"], "Aziz")
        self.assertEqual(" ".join(script(invitation)["words"]), "Would you like to watch me bake?")
        self.assertEqual(after_reply(rows, invitation)["actor"], "Sister")
        task, = (r for r in rows if "puzzle" in script(r))
        i = rows.index(task)
        self.assertLess(rows.index(invitation), i)
        self.assertIn("hands him the lid", rows[i - 1]["name"])
        self.assertIn("light", task["name"])
        self.assertIn("smaller", task["name"])
        self.assertNotIn("replyActor", task)
        step = script(task)
        board = step["puzzle"]
        self.assertEqual(step["mistakes"]["hintAfter"], 2)
        self.assertEqual(step["mistakes"]["hint"], board["hint"])
        cards = {entry["name"]: entry["image"] for entry in board["entries"]}
        self.assertEqual(len(cards), 3)
        self.assertEqual(len(set(cards.values())), 3)
        labels = audit.read("module/g_smallest_loaf.json")["storyTranslations"]
        for text in [*cards, board["guide"]["name"], board["hint"]]:
            self.assertEqual(labels[text].keys(), audit.LANGS)
        for lang in audit.LANGS:
            self.assertEqual(len({labels[name][lang].split(" · ")[-1] for name in cards}), 3)
        ends = {script(r)["id"]: r["name"] for r in rows[i + 1:i + 3]}
        self.assertCountEqual(step["onMiss"].values(), ends)
        self.assertEqual(set(step["onMiss"]), cards.keys() - {board["answer"]})
        for name, image in cards.items():
            self.assertGreater((audit.ROOT / image[1:]).stat().st_size, 0)
            fits, light = name.startswith("Short"), name.endswith("light")
            self.assertEqual(name == board["answer"], fits and light)
            if not fits:
                self.assertIn("ends stick out", ends[step["onMiss"][name]])
                self.assertTrue(image.endswith("/long.webp"))
            if not light:
                self.assertIn("handle back", ends[step["onMiss"][name]])
                self.assertTrue(image.endswith("/heavy.webp"))
        before = json.dumps([chapter["bg"], chapter["actors"], rows[:i + 3]])
        self.assertNotIn("/seat.webp", before)
        self.assertNotIn("/04.webp", before)
        self.assertTrue(rows[i + 3]["image"].endswith("/seat.webp"))
        stamp = rows[i + 4]
        self.assertTrue(stamp["image"].endswith("/04.webp"))
        self.assertEqual(script(stamp)["audio"], {"effect": "stamp.mp3", "pauseMs": 1100})
        self.assertEqual(stamp["optionalCardEffects"]["enter"]["type"], "pulse")
        self.assertIn("flower", rows[-1]["name"])

    def test_the_girl_gets_the_lid_and_her_brother_gets_the_door(self):
        rows = lines("s46", 5)
        prompt, = (r for r in rows if r["dialogType"] == "Write")
        self.assertEqual(prompt["replyActor"], "Aziz")
        self.assertNotIn("words", script(prompt))
        self.assertEqual(script(prompt)["mistakes"]["hintAfter"], 2)
        self.assertEqual(rows[rows.index(prompt) + 1]["actor"], "Boy")
        answers = writing("s46", 5)
        self.assertEqual(len(answers), len(prompt["actions"]))
        self.assertIn(answer_key("Would you like to close the lid on the basket by yourself?"), answers)
        self.assertIn(answer_key("Would you like to close the lid now?"), answers)
        self.assertNotIn(answer_key("Would you like me to close the lid?"), answers)
        for n in range(1, 6):
            for row in lines("s46", n):
                self.assertNotIn(answer_key(row["name"]), answers)
                if row == prompt:
                    break
        meanings = {r["name"]: {t["lang"]: t["name"] for t in r["translates"]} for r in prompt["actions"]}
        for lang in audit.REQUIRED:
            forms = {meanings["Would you like to " + stem + "close the " + obj + "lid" + end + "?"][lang]
                     for stem, obj, end in itertools.product(("", "try to "), ("", "basket "), ("", " yourself"))}
            self.assertEqual(len(forms), 8, lang)
        self.assertIn("hands behind your backs", after_reply(rows, prompt)["name"])
        last = scene("s46", 6)
        ending = last["items"]
        self.assertEqual(script(ending[0])["audio"], {"effect": "lid.mp3", "pauseMs": 1150})
        self.assertTrue(ending[0]["image"].endswith("/closed.webp"))
        self.assertIn("both handles", ending[1]["name"])
        self.assertNotIn("/06.webp", json.dumps([last["actors"], last["bg"], ending[:-1]]))
        self.assertIn("a handle", ending[-2]["name"])
        self.assertGreater(script(ending[-2])["audio"]["pauseMs"], 0)
        self.assertEqual(ending[-1]["name"], "Hold the door for me.")
        self.assertTrue(ending[-1]["image"].endswith("/06.webp"))


class SlowestBoat(unittest.TestCase):
    def test_priority_goes_from_the_flag_to_a_request_at_the_bend(self):
        self.assertEqual(list(sequence("g_slowest_boat")), ["choice", "words", "write", "decision"])
        for n, sound, pause in [(2, "paddle.mp3", 1350), (3, "school.mp3", 1600)]:
            rows = lines("s47", n)
            cue, = (r for r in rows if script(r).get("audio", {}).get("effect"))
            self.assertEqual(script(cue)["audio"], {"effect": sound, "pauseMs": pause})
            task, = (r for r in rows if r["actions"])
            self.assertEqual(task["replyActor"], "Mali")
            if n == 2:
                self.assertEqual(cue, after_reply(rows, task))
                self.assertIn("paddle hard", cue["name"])
            else:
                self.assertIn("bell rings", cue["name"])
                self.assertLess(rows.index(cue), rows.index(task))
                self.assertNotIn("slow down", " ".join(r["name"].lower() for r in rows[:7]))
                model = "Could you slow down a little, please?"
                self.assertEqual(" ".join(script(task)["words"]), model)
                self.assertEqual(task["actions"][0]["name"], model)
                self.assertEqual(script(task)["mistakes"]["hint"], "✓ " + model)
                self.assertIn("Faster or slower", rows[8]["name"])
                self.assertIn("take it easy", after_reply(rows, task)["name"])
        bend = scene("s47", 4)
        rows = bend["items"]
        ask, = (r for r in rows if r["actions"])
        self.assertEqual(ask["replyActor"], "Mali")
        self.assertNotIn("words", script(ask))
        self.assertNotRegex(ask["name"], r"\b(wait|let|pass)\b")
        self.assertIn("beat them", rows[2]["name"])
        answers = accepted(ask)
        self.assertEqual(len(answers), len(ask["actions"]))
        self.assertIn("could you please wait and let the kids pass first", answers)
        self.assertIn("wait a second and let their boat pass", answers)
        self.assertIn("let's wait and let them pass first", answers)
        for yes in ("Please let the children pass first.", "Could you let them go first?",
                    "Let the school boat pass.", "Let's let the kids go ahead.", "Let them go by."):
            self.assertIn(answer_key(yes), answers)
        for no in ("Could you slow down a little, please?", "Please wait.", "Let us pass first.",
                   "Wait until we pass them.", "Could you let us go first?"):
            self.assertNotIn(answer_key(no), answers)
        for text in answers:
            self.assertRegex(text, r"\b(them|the kids|the children|their boat|the school boat)\b")
            self.assertRegex(text, r"\b(pass|go|get through|give way)\b")
        self.assertEqual(script(ask)["mistakes"]["hintAfter"], 2)
        self.assertEqual(script(ask)["mistakes"]["hint"], "✓ Could you let them go first?")
        self.assertIn("Who should go first", rows[rows.index(ask) + 1]["name"])
        passing = after_reply(rows, ask)
        self.assertNotIn("04.webp", json.dumps(rows[:rows.index(passing)]))
        self.assertTrue(passing["image"].endswith("04.webp"))
        self.assertNotIn("05.webp", json.dumps(bend))

    def test_noks_rescue_changes_the_picture_and_the_next_race(self):
        chapter = scene("s47", 5)
        rows = chapter["items"]
        offer, = (r for r in rows if r["actions"])
        self.assertEqual((offer["actor"], offer["replyActor"]), ("Mali", "Nok"))
        before = rows[:rows.index(offer) + 1]
        self.assertIn("Two books", before[-2]["name"])
        for image in ("05.webp", "lift.webp"):
            self.assertNotIn(image, json.dumps([chapter["actors"], chapter["bg"], before]))
        outcomes = {"each": ("05.webp", "ripple", "a second before", "great book race"),
                    "together": ("lift.webp", "float", "side by side", "paddle together")}
        labels = {script(r)["id"]: r for r in rows if "id" in script(r)}
        self.assertCountEqual([script(a)["next"] for a in offer["actions"]], outcomes)
        for action in offer["actions"]:
            route = script(action)["next"]
            self.assertEqual(script(action)["set"], {"s47Rescue": route})
            self.assertEqual((action["isCorrect"], action["score"], action["countsAsAnswer"]), (True, 0, False))
            outcome = labels[route]
            self.assertLess(rows.index(offer), rows.index(outcome))
            self.assertLess(rows.index(outcome), rows.index(labels["math"]))
            image, effect, phrase, _ = outcomes[route]
            self.assertTrue(outcome["image"].endswith("/" + image))
            self.assertEqual(outcome["image"], outcome["bg"])
            self.assertIn(phrase, outcome["name"])
            self.assertEqual(outcome["optionalCardEffects"]["enter"]["type"], effect)
            self.assertEqual(script(outcome)["next"], "math")
        self.assertIn("blue book", labels["each"]["name"])
        self.assertIn("red one", labels["each"]["name"])
        self.assertEqual(labels["math"]["bg"], chapter["bg"])
        self.assertIn("math book", labels["math"]["name"])
        self.assertIn("wasn't your paddle", rows[-3]["name"])
        self.assertIn("late for school", rows[-2]["name"])
        self.assertIn("at nine", rows[-1]["name"])

        saved = {}
        finale = lines("s47", 6)
        self.assertEqual(script(finale[-1])["audio"], script(lines("s47", 2)[8])["audio"])
        self.assertNotIn("audio", script(finale[-2]))
        for action in [None, *offer["actions"], offer["actions"][0]]:
            if action:
                saved.update(script(action)["set"])
            state = json.loads(json.dumps(saved))
            visible = []
            for row in finale:
                rule = script(row).get("condition")
                if rule:
                    self.assertEqual(rule["operator"], "==")
                    if state.get(rule["variable"]) != rule["value"]:
                        continue
                visible.append(row["name"])
            self.assertIn("moved the race to nine", visible[0])
            self.assertIn("same two paddles", visible[1])
            self.assertIn("catching books", visible[2])
            memories = visible[3:-4]
            self.assertEqual(len(memories), int(bool(state)))
            if state:
                self.assertIn(outcomes[state["s47Rescue"]][-1], memories[0])
            self.assertEqual(visible[-4:], ["The kids are already in class.", "The red flag drops.",
                                            "Can I go faster now?", "As fast as you can!"])


class TenthGroup(unittest.TestCase):
    def test_independent_answers_and_near_misses(self):
        for folder, chapter, correct, wrong in [
            ("s43", 4, "Where did your front door use to be?", "Where does your front door go?"),
            ("s44", 4, "If you guess wrong, we'll have to walk another mile.",
             "If you guess wrong, we'll have to walk two miles."),
            ("s45", 5, "She never agreed to give up any more of her arm.",
             "She never agreed to give you any part of her arm."),
            ("s46", 5, "Would you like to close the lid yourself?", "Would you like to open the lid?"),
            ("s47", 4, "Could you wait and let them pass, please?", "Please wait until we pass them."),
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
        for key in ["g_key_in_the_wooden_fish", "g_foal_of_the_north_wind", "g_shadow_with_a_day_job",
                    "g_smallest_loaf", "g_slowest_boat"]:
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
