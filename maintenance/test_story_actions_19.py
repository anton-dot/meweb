"""Playable clues, consequences and independent replies in the nineteenth group."""
import itertools
import json
import unittest

import check_story_translations as audit
from story_actions import sequence
from test_story_actions import accepted, lines, scene, script, writing
from test_story_genres import after_reply, answer_key


class OurFirstTour(unittest.TestCase):
    def test_a_plan_covers_the_first_word(self):
        self.assertEqual(list(sequence("g_tour_by_ferry")), ["choice", "words", "write", "identify"])
        first, second = (lines("s100", i) for i in (4, 5))
        self.assertEqual([script(t)["audio"]["effect"] for t in first[5:7]], ["drum.mp3", "ding.mp3"])
        self.assertTrue(second[1]["bg"].endswith("/lamp.webp"))
        self.assertTrue(second[7]["bg"].endswith("/sticks.webp"))
        self.assertTrue(first[7]["name"].endswith("Dock…"))
        self.assertEqual(script(first[8])["audio"]["effect"], "drum.mp3")
        self.assertEqual(script(second[7])["audio"]["effect"], "ding.mp3")
        self.assertEqual(after_reply(second, second[3]), second[5])
        forms = writing("s100", 5)
        self.assertTrue(all("light" in x for x in forms))
        self.assertIn("how about pausing as soon as the light comes on", forms)
        self.assertIn("let's be quiet when the yellow light comes on", forms)

    def test_the_audience_can_hear_the_dock_number(self):
        rows = lines("s100", 5)
        self.assertEqual(rows[6]["actor"], "Brother")
        self.assertIn("sign", rows[6]["name"])
        self.assertNotIn("Dock Four", " ".join(r["name"] for r in rows[:8]))
        announcement = rows[8]
        step = script(announcement)
        self.assertIn("listen", scene("s100", 5)["requiredStoryFeatures"])
        self.assertEqual((announcement["actor"], step["listen"]), ("Announcer", "announcement"))
        self.assertIn("Dock Four", announcement["name"])
        self.assertEqual(step["puzzle"]["hint"], step["mistakes"]["hint"])
        self.assertNotRegex(step["puzzle"]["hint"].lower(), "four|4")
        self.assertNotRegex(" ".join(r["name"] for r in rows[9:11]).lower(), "four|4")
        self.assertEqual(step["puzzle"]["answer"], "Dock 4")
        self.assertEqual(set(step["onMiss"]), {"Dock 2", "Dock 12"})
        for entry in step["puzzle"]["entries"]:
            number = entry["name"].split()[-1]
            self.assertTrue(entry["image"].endswith(f"/dock{number}.webp"))
        self.assertEqual({script(r)["id"] for r in rows[9:11]}, set(step["onMiss"].values()))
        self.assertIn("Four!", rows[11]["name"])

    def test_music_waits_until_the_number_and_the_encore_are_heard(self):
        music = audit.read("module/g_tour_by_ferry.json")["apath"]
        self.assertTrue(music and (audit.ROOT / music.lstrip("/")).is_file())
        for chapter, stop_at, resume_at in ((5, 7, 11), (6, 2, 5)):
            with self.subTest(chapter=chapter):
                steps = [script(row).get("audio", {}) for row in lines("s100", chapter)]
                self.assertEqual(steps[stop_at]["effect"], "ding.mp3")
                self.assertEqual(steps[stop_at]["music"], "")
                self.assertLess(steps[stop_at]["fadeMs"], steps[stop_at]["pauseMs"])
                self.assertFalse(any("music" in cue for cue in steps[stop_at + 1:resume_at]))
                self.assertEqual(steps[resume_at]["music"], music)
        self.assertEqual(script(lines("s100", 6)[-1])["audio"]["effect"], "cheer.mp3")

    def test_the_passenger_who_checked_his_watch_now_keeps_the_beat(self):
        crowd = scene("s100", 3)
        first, last = crowd["items"], lines("s100", 6)
        self.assertIn("checks his watch", first[0]["name"])
        self.assertEqual((first[2]["actor"], first[2]["name"]), ("Brother", "Just me."))
        self.assertIn("city ferry", first[3]["name"])
        self.assertIn("One fan", first[4]["name"])
        self.assertIn("One more song!", last[-2]["name"])
        self.assertIn("beat on his watch", last[-1]["name"])
        self.assertTrue(crowd["bg"].endswith("/passengers.webp"))
        self.assertTrue(last[2]["bg"].endswith("/encore.webp"))
        portraits = {a["image"] for i in range(2, 6)
                     for a in scene("s100", i)["actors"] if a["id"] == "Brother"}
        self.assertEqual(portraits, {"/story/s100/img/lou-brother.webp"})
        for image in [crowd["bg"], last[2]["bg"], *portraits]:
            self.assertTrue((audit.ROOT / image.lstrip("/")).is_file())


class ElephantShortcut(unittest.TestCase):
    def test_align_before_explaining(self):
        self.assertEqual(list(sequence("g_elephant_path")), ["choice", "words", "overlay", "write", "search"])
        old, calendar, line = (scene("s101", i) for i in (3, 4, 5))
        self.assertTrue(calendar["bg"].endswith("/calendar.webp"))
        self.assertNotIn("crossing.webp", json.dumps([old, calendar]))
        row = calendar["items"][-2]
        step = script(row)
        p = step["puzzle"]
        self.assertEqual(p["first"], old["items"][3]["bg"])
        self.assertTrue(p["second"].endswith("/plan.webp"))
        self.assertEqual((p["aspect"], p["x"], p["y"]), (1.5, 0, 0))
        self.assertEqual(script(calendar["items"][-1])["id"], step["onMiss"])
        self.assertEqual(p["hint"], step["mistakes"]["hint"])
        self.assertTrue(line["bg"].endswith("/crossing.webp"))
        self.assertEqual(line["items"][0]["optionalCardEffects"]["enter"]["type"], "ink")
        self.assertEqual(line["items"][3]["actor"], "Foreman")
        self.assertTrue(line["items"][3]["bg"].endswith("/05.webp"))

    def test_the_roll_survives_the_detour(self):
        report = lines("s101", 5)
        self.assertEqual(report[4]["replyActor"], "Nina")
        self.assertIn("they walk through the bakery because the fence cuts across the path", writing("s101", 5))
        self.assertIn("which section", after_reply(report, report[4])["name"])
        last = lines("s101", 6)
        self.assertEqual(script(last[2])["audio"]["effect"], "tap.mp3")
        self.assertTrue(last[4]["bg"].endswith("/roll.webp"))
        self.assertIn("fresh", last[5]["name"])


class TheWorkshop(unittest.TestCase):
    def test_change_only_the_window_first(self):
        self.assertEqual(list(sequence("g_leonardos_apprentice")), ["choice", "words", "identify", "write", "talk"])
        first = lines("s102", 2)
        self.assertEqual(accepted(first[5]), {"the model would reach the table"})
        self.assertEqual(first[5]["replyActor"], "Pietro")
        self.assertIn("Just the window", after_reply(first, first[5])["name"])
        test = lines("s102", 3)
        self.assertEqual(script(test[0])["audio"]["effect"], "latch.mp3")
        self.assertEqual([r["name"] for r in test[1:3]], ["A perfect landing.", "Under the table."])
        self.assertIn("wasn't just the wind", test[-1]["name"])

    def test_select_the_fold_that_matches_the_suggestion(self):
        rows = lines("s102", 4)
        self.assertTrue(rows[1]["bg"].endswith("/models.webp"))
        self.assertEqual(rows[1]["optionalCardEffects"]["enter"]["type"], "slide")
        self.assertIn("right", rows[1]["name"])
        self.assertEqual(" ".join(script(rows[3])["words"]), "What if we fold the tips up?")
        self.assertEqual(rows[3]["replyActor"], "Pietro")
        step = script(rows[6])
        self.assertNotIn("replyActor", rows[6])
        self.assertEqual(step["puzzle"]["answer"], "Both tips up")
        self.assertEqual({e["name"]: e["image"].split("/")[-1] for e in step["puzzle"]["entries"]},
                         {"Flat tips": "flat.webp", "One tip up": "one.webp", "Both tips up": "both.webp"})
        self.assertEqual(step["onMiss"], {"Flat tips": "unchanged", "One tip up": "uneven"})
        self.assertEqual(set(step["onMiss"].values()), {script(r)["id"] for r in rows[7:]})
        self.assertEqual(script(lines("s102", 5)[0])["audio"]["effect"], "fold.mp3")

    def test_predict_a_place_or_manner_before_the_chair_changes_hands(self):
        rows = lines("s102", 5)
        self.assertIn("where or how", rows[2]["name"])
        self.assertEqual(rows[2]["replyActor"], "Pietro")
        self.assertIn("how", rows[3]["name"].lower())
        predictions = writing("s102", 5)
        self.assertGreaterEqual(predictions, {"i think it'll land on the table", "it would land more gently",
                                              "it would land more softly on the table", "it will land next to the other model",
                                              "it'll land beside the other one", "i think it might land next to the other one",
                                              "it might land safely", "it'd land softly", "it's going to land gently"})
        self.assertTrue(predictions.isdisjoint({"it landed safely", "the model landed on the table", "on the table"}))
        self.assertEqual(script(after_reply(rows, rows[2]))["audio"]["effect"], "rustle.mp3")
        last = scene("s102", 6)
        self.assertTrue(last["bg"].endswith("/flight.webp"))
        self.assertNotIn("/06.webp", json.dumps([last["actors"], last["items"][:2]]))
        self.assertEqual(last["items"][0]["optionalCardEffects"]["enter"]["type"], "sway")
        self.assertIn("levels out", last["items"][1]["name"])
        example = after_reply(last["items"], last["items"][3])
        self.assertEqual(example["actor"], "Pietro")
        chair = last["items"][last["items"].index(example) + 1]
        self.assertIn("opens the window", chair["name"])
        self.assertTrue(chair["bg"].endswith("/06.webp"))
        self.assertEqual(script(chair)["audio"]["effect"], "click.mp3")
        self.assertEqual(chair["optionalCardEffects"]["enter"]["type"], "curtain")
        self.assertIn("safest seat", last["items"][-1]["name"])


class SixClocks(unittest.TestCase):
    def test_distinguish_waking_up_from_being_ready(self):
        self.assertEqual(list(sequence("g_bed_by_window")), ["choice", "place", "words", "write", "search"])
        outside = lines("s103", 1)
        self.assertIn("free until six", outside[2]["name"])
        clocks = lines("s103", 3)
        self.assertIn("five fifty-five", clocks[0]["name"])
        self.assertEqual(accepted(clocks[4]), {"you wanted it free until six in the morning"})
        self.assertIn("by six", after_reply(clocks, clocks[4])["name"])
        step = script(clocks[7])
        self.assertNotIn("replyActor", clocks[7])
        puzzle = step["puzzle"]
        choices = {x["name"]: x["image"].split("/")[-1] for x in puzzle["options"]}
        self.assertEqual(choices, {"5:55 a.m.": "alarm.webp", "6:00 a.m.": "ship.webp"})
        self.assertEqual({s["name"]: s["answer"] for s in puzzle["slots"]},
                         {"The alarms go off.": "5:55 a.m.", "Everyone's at the window.": "6:00 a.m."})
        self.assertEqual(step["onMiss"], script(clocks[8])["id"])
        self.assertEqual(step["mistakes"]["hintAfter"], 2)
        self.assertIn("wake up at six", clocks[8]["name"])
        self.assertIn("not one set for six", clocks[9]["name"])

    def test_joe_asks_for_the_screen_to_be_moved_in_time(self):
        photo, morning = (lines("s103", n) for n in (4, 5))
        self.assertIn("all six of us", photo[2]["name"])
        self.assertEqual(" ".join(script(photo[6])["words"]), "What would block your view?")
        self.assertIn("privacy screen", after_reply(photo, photo[6])["name"])
        self.assertEqual(morning[0]["optionalCardEffects"]["enter"]["type"], "shake")
        self.assertEqual(script(morning[0])["audio"]["effect"], "alarms.mp3")
        self.assertIn("green privacy screen", morning[2]["name"])
        task = morning[4]
        self.assertEqual((task["dialogType"], task["replyActor"]), ("Write", "Joe"))
        self.assertNotIn("by six", task["name"])
        self.assertEqual(script(task)["mistakes"]["hintAfter"], 2)
        forms = writing("s103", 5)
        self.assertEqual(len(forms), len(task["actions"]))
        self.assertTrue({"could you move the screen by six", "would you mind pulling the screen back before six",
                         "could you move the green privacy screen by six",
                         "could you roll back the screen by six", "would you mind pulling back the screen before six",
                         "could you move the green screen by six", "would you please move the screen by six",
                         "could you move that screen before six", "could you roll the screen aside by six", "could you move the privacy screen by 6:00"}
                        <= forms)
        green = next(a for a in task["actions"] if a["name"] == "Could you move the green screen by six?")
        self.assertIn("зелёную ширму", green["translates"][0]["name"])
        self.assertFalse(forms & {"could you move the screen", "could you move the screen until six",
                                  "could you move the bed by six", "could you move the screen by seven"})
        self.assertEqual(after_reply(morning, task), morning[6])
        self.assertEqual(script(morning[7])["audio"]["effect"], "screen.mp3")
        self.assertEqual(morning[7]["optionalCardEffects"]["enter"]["type"], "slide")
        self.assertTrue(morning[7]["bg"].endswith("/dawn.webp"))
        self.assertFalse(any(r.get("bg") for r in morning[:7]))

    def test_gus_sees_the_ship_before_joe_opens_the_bag(self):
        end = scene("s103", 6)
        rows = end["items"]
        self.assertTrue(end["bg"].endswith("/window.webp"))
        self.assertNotIn("/06.webp", json.dumps([end["actors"], rows[:2]]))
        self.assertEqual(script(rows[0])["audio"]["effect"], "horn.mp3")
        self.assertIn("At six", rows[0]["name"])
        self.assertIn("orange jacket", rows[1]["name"])
        self.assertTrue(rows[2]["bg"].endswith("/06.webp"))
        self.assertNotIn("/wave.webp", json.dumps(rows[:-4]))
        self.assertTrue(rows[-4]["bg"].endswith("/wave.webp"))
        self.assertEqual(rows[-3]["optionalEffects"][0]["type"], "zoom")
        self.assertIn("stops waving", rows[-2]["name"])
        self.assertNotIn("/binoculars.webp", json.dumps(rows[:-1]))
        self.assertTrue(rows[-1]["bg"].endswith("/binoculars.webp"))
        self.assertEqual((rows[-1]["actor"], rows[-1]["name"]), ("Gus", "She brought binoculars, too."))
        self.assertNotIn("effect", script(rows[-1])["audio"])
        self.assertFalse(any(r["actions"] for r in rows))
        for row in (lines("s103", 5)[-1], rows[-4], rows[-1]):
            self.assertTrue((audit.ROOT / row["bg"].lstrip("/")).is_file())

    def test_joe_guides_gus_toward_his_daughter(self):
        end = scene("s103", 6)
        rows = end["items"]
        step = script(rows[3])
        board = step["search"]
        self.assertEqual(board["image"], end["bg"])
        self.assertEqual((board["width"], board["height"]), (406, 406))
        self.assertEqual(board["targets"], ["jacket"])
        self.assertNotIn("replyActor", rows[3])
        self.assertEqual(step["mistakes"]["hintAfter"], 2)
        self.assertFalse(step["mistakes"]["penalty"])
        replies = {script(r)["id"]: r for r in rows[4:-4]}
        self.assertEqual(set(replies), set(step["onMiss"].values()))
        for x, y, direction in [(250, 183, None), (239, 172, None), (261, 192, None),
                                (129, 138, "right"), (316, 190, "left"),
                                (250, 142, "lower"), (250, 245, "Up")]:
            with self.subTest(x=x, y=y):
                spot, = (s["id"] for s in board["spots"] if s["x"] <= x < s["x"] + s["w"]
                         and s["y"] <= y < s["y"] + s["h"])
                if direction is None:
                    self.assertEqual(spot, "jacket")
                else:
                    reply = replies[step["onMiss"][spot]]
                    self.assertEqual(reply["actor"], "Joe")
                    self.assertIn(direction, reply["name"])


class NoSuchStreet(unittest.TestCase):
    def test_the_neighbor_cannot_confirm_veras_account(self):
        self.assertEqual(list(sequence("g_postman_at_war")), ["choice", "words", "sort", "write"])
        address, cot, neighbor, steps = (lines("s105", n) for n in range(1, 5))
        self.assertIn("8 Mill Street", address[1]["name"])
        self.assertEqual(address[3]["optionalCardEffects"]["enter"]["type"], "flip")
        self.assertEqual(script(address[3])["audio"]["effect"], "paper.mp3")
        self.assertEqual(script(cot[1])["audio"]["effect"], "tin.mp3")
        self.assertEqual(accepted(neighbor[3]), {"so you heard about it from someone else"})
        self.assertEqual(" ".join(script(steps[1])["words"]), "She is thought to have left yesterday.")
        self.assertIn("crooked eight", cot[2]["name"])
        self.assertIn("red thermos", steps[4]["name"])
        self.assertIn("North Station", steps[5]["name"])
        self.assertIn("lends that thermos out", steps[6]["name"])
        task = script(steps[7])
        self.assertNotIn("replyActor", steps[7])
        puzzle = task["puzzle"]
        slots = puzzle["slots"]
        by_source = {item["answer"]: item["name"] for item in slots}
        self.assertEqual(by_source, {"No source": "Ruth carried a red thermos at dawn.",
                                     "Hearsay": "Ruth took yesterday’s train north.",
                                     "Eyewitness": "Someone carried a red thermos at dawn."})
        self.assertEqual(set(puzzle["options"]), set(by_source))
        self.assertEqual(task["onMiss"][by_source["No source"]], "loan")
        self.assertEqual(task["onMiss"][by_source["Hearsay"]], "soup")
        self.assertEqual(task["onMiss"][by_source["Eyewitness"]], "steps")
        self.assertEqual(set(task["onMiss"].values()), {script(row)["id"] for row in steps[8:11]})
        self.assertEqual([r["actor"] for r in steps[8:11]], ["Vera", "Sam", "Vera"])
        self.assertIn("who was carrying it", steps[8]["name"])
        self.assertIn("soup line", steps[9]["name"])
        self.assertIn("red thermos myself", steps[10]["name"])
        self.assertEqual(steps[11]["optionalCardEffects"]["enter"]["type"], "ink")
        self.assertIn("for a name blank", steps[11]["name"])
        labels = audit.read("module/g_postman_at_war.json")["storyTranslations"]
        for label in [*by_source, *by_source.values(), puzzle["hint"]]:
            self.assertEqual(set(labels[label]), audit.LANGS)

    def test_the_postmaster_needs_a_lead_without_a_claim_of_identity(self):
        rows = lines("s105", 5)
        prompt = rows[3]
        self.assertEqual((prompt["replyActor"], prompt["meta"]), ("Sam", "sentenceCheck"))
        self.assertIn("Vera", rows[1]["name"])
        self.assertNotRegex(prompt["name"].lower(), r"\b(north station|red|thermos|saw|seen)\b")
        answers = writing("s105", 5)
        self.assertTrue({"vera saw someone carrying a red thermos toward north station",
                         "vera saw someone heading for north station with a red thermos this morning",
                         "vera saw somebody with a red thermos headed for north station",
                         "at dawn vera saw someone with a red thermos walking toward north station",
                         "according to vera someone was heading toward north station with a red thermos",
                         "someone with a red thermos was seen heading towards north station",
                         "a witness saw someone with a red thermos heading for north station"} <= answers)
        self.assertEqual(len(answers), len(prompt["actions"]))
        for text in answers:
            self.assertIn("red thermos", text)
            self.assertIn("north station", text)
            self.assertRegex(text, r"\b(someone|somebody|a person)\b")
            self.assertRegex(text, r"\b(vera|was seen|witness saw)\b")
            self.assertNotRegex(text, r"\b(ruth|bell|her|woman|boarded|train|arrived)\b")
        step = script(prompt)
        self.assertEqual(step["onMiss"], script(rows[4])["id"])
        self.assertEqual(rows[4]["actor"], "Postmaster")
        self.assertIn("Vera saw someone", rows[4]["name"])
        self.assertNotIn("thermos", rows[4]["name"])
        self.assertIn("could be Ruth", after_reply(rows, prompt)["name"])
        self.assertEqual(after_reply(rows, prompt)["actor"], "Postmaster")
        self.assertEqual(step["mistakes"]["hintAfter"], 2)
        model, = step["results"]["words"]
        self.assertEqual(step["mistakes"]["hint"], "✓ " + model["name"])
        translations = {a["name"]: a["translates"] for a in prompt["actions"]}
        self.assertEqual(model["translates"], translations[model["name"]])
        for name, localized in translations.items():
            self.assertEqual({t["lang"] for t in localized}, audit.REQUIRED)
            if "heading toward " in name:
                for wording in ("heading for", "headed for", "headed toward"):
                    self.assertEqual(localized, translations[name.replace("heading toward ", wording + " ")])
        russian = {name: tr[0]["name"] for name, tr in translations.items()}
        stem = "Vera saw someone with a red thermos heading toward North Station"
        self.assertIn("на рассвете", russian[stem + " at dawn."].lower())
        self.assertIn("Вера сказала", russian[stem.replace("Vera saw", "Vera said she saw") + "."])
        self.assertNotIn("утром", russian[stem + "."])

    def test_the_thermos_precedes_the_cups_and_the_crooked_eight(self):
        final = scene("s105", 6)
        self.assertTrue(final["bg"].endswith("/platform.webp"))
        rows = final["items"]
        self.assertTrue(all(not row["actions"] and not script(row).get("puzzle") for row in rows))
        self.assertEqual(script(rows[0])["audio"]["effect"], "train.mp3")
        self.assertIn("red thermos", rows[0]["name"])
        self.assertNotIn("/cups.webp", json.dumps(rows[:4]))
        self.assertTrue(rows[3]["bg"].endswith("/06.webp"))
        self.assertTrue(rows[4]["bg"].endswith("/cups.webp"))
        self.assertEqual(script(rows[4])["audio"]["effect"], "cups.mp3")
        self.assertTrue(rows[5]["bg"].endswith("/eight.webp"))
        self.assertEqual(rows[5]["optionalEffects"][0]["type"], "zoom")
        self.assertIn("when he was ten", rows[6]["name"])
        self.assertIn("top loop", rows[-1]["name"])


class NineteenthGroup(unittest.TestCase):
    def test_independent_answers_and_near_misses(self):
        for folder, chapter, correct, wrong in [
            ("s100", 5, "Let's pause when the light comes on.", "Let's pause during announcements."),
            ("s101", 5, "They walk through here because the fence blocks their way to the pond.", "They walk around the bakery."),
            ("s102", 5, "It would land more gently.", "It landed on the table."),
            ("s103", 5, "Could you move the green screen by six?", "Could you move the screen at seven?"),
            ("s105", 5, "Vera saw someone with a red thermos heading for North Station.",
             "Vera saw Ruth with a red thermos heading for North Station."),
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
        for key in ["g_tour_by_ferry", "g_elephant_path", "g_leonardos_apprentice",
                    "g_bed_by_window", "g_postman_at_war"]:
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
