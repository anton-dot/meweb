"""Playable clues, consequences and independent replies in the twentieth group."""
import itertools
import json
import unittest

import check_story_translations as audit
from story_actions import sequence
from test_story_actions import accepted, lines, scene, script, writing
from test_story_genres import after_reply, answer_key


class TwoDrafts(unittest.TestCase):
    def test_the_icebreaker_does_not_grant_permission(self):
        self.assertEqual(list(sequence("g_waiting_for_ice")), ["choice", "words", "place", "write"])
        chart = lines("s108", 4)
        self.assertIn("lower in the water", chart[1]["name"])
        self.assertEqual(script(chart[1])["audio"]["effect"], "chart.mp3")
        self.assertIn("clearance from the harbor master", " ".join(script(chart[3])["words"]))
        self.assertEqual(script(after_reply(chart, chart[3]))["audio"]["effect"], "radio.mp3")
        page = scene("s108", 5)
        self.assertTrue(page["bg"].endswith("/board.webp"))
        rows = page["items"]
        self.assertIn("shallower draft", rows[0]["name"])
        self.assertNotIn("/05.webp", json.dumps([page["actors"], rows[:3]]))
        step = script(rows[1])
        p = step["puzzle"]
        self.assertEqual({x["name"]: x["image"].split("/")[-1] for x in p["options"]},
                         {"Lina’s ship": "blue.webp", "Owen’s ship": "red.webp"})
        self.assertEqual({x["name"]: x["answer"] for x in p["slots"]},
                         {"Cleared to depart": "Lina’s ship", "Awaiting clearance": "Owen’s ship"})
        self.assertEqual(step["onMiss"], script(rows[2])["id"])
        self.assertEqual(step["mistakes"]["hintAfter"], 2)
        self.assertTrue(rows[2]["image"].endswith("/04.webp"))
        self.assertEqual(after_reply(rows, rows[1]), rows[3])
        self.assertTrue(rows[3]["bg"].endswith("/05.webp"))
        self.assertEqual(rows[3]["optionalCardEffects"]["enter"]["type"], "glow")

    def test_neither_ship_can_be_left_without_shelter(self):
        rule = lines("s108", 5)
        self.assertEqual(rule[7]["replyActor"], "Lina")
        self.assertIn("put that in writing", after_reply(rule, rule[7])["name"].lower())
        self.assertEqual(script(rule[-1])["audio"]["effect"], "pencil.mp3")
        self.assertEqual(rule[-1]["optionalCardEffects"]["enter"]["type"], "ink")
        self.assertIn("we'll share the berth until both of us have permission to leave", writing("s108", 5))
        self.assertTrue(all(any(cue in s for cue in ("both", "each ", "the two "))
                            for s in writing("s108", 5)))
        dawn = scene("s108", 6)
        self.assertTrue(dawn["bg"].endswith("/05.webp"))
        self.assertTrue(dawn["items"][3]["bg"].endswith("/06.webp"))
        self.assertIn("in writing", dawn["items"][-1]["name"])


class OnBackground(unittest.TestCase):
    def test_the_guest_chooses_what_she_will_say_herself(self):
        self.assertEqual(list(sequence("g_off_the_record")), ["choice", "words", "write", "sort"])
        self.assertEqual(script(lines("s110", 2)[4])["audio"]["effect"], "breath.mp3")
        self.assertIn("paraphrase", next(iter(accepted(lines("s110", 3)[6]))))
        talk = lines("s110", 4)
        self.assertEqual(" ".join(script(talk[2])["words"]), "May we paraphrase that without naming you?")
        self.assertIn("if I say it myself", talk[-1]["name"])
        takes = lines("s110", 5)
        self.assertIn("second purple", takes[0]["name"])
        self.assertEqual(script(takes[0])["audio"]["effect"], "record.mp3")
        self.assertEqual(after_reply(takes, takes[2]), takes[-1])
        for question in ["May we play only the second take and introduce you by name?",
                         "Could we broadcast just the new ending and identify you by name?"]:
            self.assertIn(answer_key(question), writing("s110", 5))

    def test_no_unauthorized_audio_is_broadcast(self):
        page = scene("s110", 6)
        rows = page["items"]
        self.assertTrue(page["bg"].endswith("/studio.webp"))
        self.assertNotIn("/06.webp", json.dumps([page["actors"], rows[:4]]))
        step = script(rows[0])
        board = step["puzzle"]
        self.assertEqual(board["kind"], "sort")
        self.assertEqual({x["name"]: x["image"].split("/")[-1] for x in board["slots"] if x.get("image")},
                         {"Take 1": "green.webp", "Take 2": "purple.webp"})
        self.assertEqual({x["name"]: x["answer"] for x in board["slots"]},
                         {"Take 1": "Leave out", "Take 2": "Air", "Lia's name": "Air", "The fan's name": "Leave out"})
        self.assertEqual({script(r)["id"] for r in rows[1:3]}, set(step["onMiss"].values()))
        self.assertFalse(any("audio" in script(r) for r in rows[:3]))
        self.assertTrue(rows[3]["bg"].endswith("/purple.webp"))
        self.assertEqual(script(rows[4])["audio"]["effect"], "beep.mp3")
        self.assertEqual(rows[4]["optionalCardEffects"]["enter"]["type"], "glow")
        self.assertTrue(rows[4]["bg"].endswith("/06.webp"))
        self.assertEqual([r["actor"] for r in rows[5:]], ["Lia"] * 3)
        self.assertNotIn("Mom!", json.dumps(rows[:6]))
        self.assertIn("Mom!", rows[-2]["name"])


class LettersFromSunday(unittest.TestCase):
    def test_two_clues_in_either_order_and_a_different_phone_call(self):
        self.assertEqual(list(sequence("g_letters_from_sunday")), ["choice", "decision", "words", "write"])
        last, mail, call = [lines("s106", i) for i in (2, 3, 4)]
        self.assertEqual(accepted(last[6]), {"i let it ring and regretted it"})
        self.assertEqual(last[5]["optionalCardEffects"]["enter"]["type"], "flip")
        self.assertEqual(after_reply(last, last[6]), last[8])
        self.assertEqual(mail[0]["replyActor"], "Ada")
        self.assertIn("branch", scene("s106", 3)["requiredStoryFeatures"])
        self.assertIn("memory", scene("s106", 4)["requiredStoryFeatures"])
        self.assertTrue(scene("s106", 3)["bg"].endswith("/02.webp"))
        self.assertEqual(mail[2]["optionalEffects"][0]["type"], "memory")
        self.assertTrue(mail[2]["bg"].endswith("/03.webp"))
        self.assertEqual(script(mail[2])["audio"]["effect"], "photos.mp3")
        labels = {script(r)["id"]: i for i, r in enumerate(mail) if "id" in script(r)}
        self.assertEqual({script(a)["next"] for a in mail[0]["actions"]}, {"photos", "letter"})

        def visible(rows, state):
            shown = []
            for row in rows:
                gate = script(row).get("condition")
                if gate:
                    self.assertEqual(gate["operator"], "==")
                    if state.get(gate["variable"]) != gate["value"]:
                        continue
                shown.append(row)
            return shown

        self.assertEqual(visible(call, {})[-1]["name"], "I set two places. Just in case.")
        for action in mail[0]["actions"]:
            self.assertEqual((action["score"], action["countsAsAnswer"], action["isCorrect"]), (0, False, True))
            first = script(action)["next"]
            state = json.loads(json.dumps(script(action)["set"]))
            self.assertEqual(state, {"s106First": first})
            path = visible(mail[labels[first]:], state)
            back, = [r for r in path if "ten minutes" in r["name"]]
            table, = [r for r in path if "One plate" in r["name"]]
            self.assertEqual(path.index(back) < path.index(table), first == "letter")
            self.assertEqual(back["optionalCardEffects"]["enter"]["type"], "flip")
            self.assertEqual(script(back)["audio"]["effect"], "rustle.mp3")
            task, = [r for r in path if "words" in script(r)]
            self.assertEqual(" ".join(script(task)["words"]), "If only I hadn't canceled lunch.")
            self.assertIn("Skip dinner", after_reply(path, task)["name"])
            callbacks = visible(call, state)[6:]
            self.assertEqual(len(callbacks), 1)
            self.assertIn("door" if first == "letter" else "plates", callbacks[0]["name"])

    def test_ada_speaks_for_herself_before_nora_confides_in_her(self):
        phone, dinner = (scene("s106", i) for i in (4, 5))
        self.assertNotIn("/05.webp", json.dumps(phone))
        self.assertTrue(all(a["image"].endswith(a["id"].lower() + ".webp") for a in phone["actors"]))
        rows = dinner["items"]
        task = rows[4]
        self.assertGreaterEqual(script(rows[2])["audio"]["pauseMs"], 1000)
        self.assertEqual((task["replyActor"], task["meta"]), ("Ada", "sentenceCheck"))
        self.assertEqual(script(task)["mistakes"]["hintAfter"], 2)
        answers = writing("s106", 5)
        self.assertEqual(len(answers), len(task["actions"]))
        self.assertTrue({"i wish i'd told you i was scared you'd stay", "if only i'd told you how scared i was", "i'm sorry i didn't tell you how afraid i was",
                         "i should have told you earlier that i was scared", "i wish i'd told you sooner that i was scared",
                         "i regret not telling you i was afraid"} <= answers)
        self.assertFalse({"i wish i had asked you to stay", "i wish you were scared", "i was scared",
                          "i wish i'd told you to leave"} & answers)
        self.assertIn("scared, too", after_reply(rows, task)["name"])

    def test_the_two_gloves_replace_the_envelope(self):
        chapter = scene("s106", 6)
        first, note, promise = chapter["items"]
        self.assertTrue(chapter["bg"].endswith("/empty.webp"))
        self.assertNotIn("gloves.webp", json.dumps([first, chapter["actors"]]))
        self.assertEqual(script(first)["audio"]["effect"], "latch.mp3")
        self.assertTrue(note["bg"].endswith("/gloves.webp"))
        self.assertEqual(script(note)["audio"]["effect"], "rustle.mp3")
        self.assertEqual((promise["actor"], promise["name"]), ("Nora", "Look what turned up. See you tonight."))


class SevenMinutes(unittest.TestCase):
    def test_the_kettle_precedes_recognition(self):
        self.assertEqual(list(sequence("g_right_to_forget")), ["choice", "words", "elimination", "write", "talk", "write"])
        for chapter in (1, 2):
            self.assertTrue(scene("s107", chapter)["bg"].endswith("/blank.webp"))
        notice = lines("s107", 2)
        self.assertEqual(notice[3]["replyActor"], "Mira")
        self.assertIn("without naming", next(iter(accepted(notice[3]))))
        preview = after_reply(notice, notice[3])
        self.assertTrue(preview["bg"].endswith("/kettle.webp"))
        self.assertEqual(preview["optionalEffects"][0]["type"], "memory")
        self.assertEqual(script(preview)["audio"]["effect"], "kettle.mp3")
        scar = lines("s107", 3)
        self.assertIn("Same scar", scar[1]["name"])
        self.assertIn("Someone else", scar[-1]["name"])
        self.assertEqual(lines("s107", 4)[1]["actor"], "Reviewer")
        close = lines("s107", 6)
        self.assertEqual(script(close[-3])["audio"]["effect"], "kettle.mp3")
        self.assertIn("both whistle", close[-3]["name"])
        self.assertIn("out of tune", close[-2]["name"])
        self.assertTrue(close[-1]["bg"].endswith("/smile.webp"))
        self.assertIn("sing along", close[-1]["name"])

    def test_a_duty_and_two_timestamps_do_not_identify_an_operator(self):
        contract, log = (lines("s107", n) for n in (4, 5))
        self.assertIn("failed to retain", " ".join(script(contract[4])["words"]))
        self.assertIn("who erased it", after_reply(contract, contract[4])["name"])
        task = log[2]
        self.assertNotIn("replyActor", task)
        step = script(task)
        p = step["puzzle"]
        self.assertIn("12:07", p["clues"][0])
        self.assertNotIn("Server owner", json.dumps(log[:3]))
        self.assertEqual(step["onMiss"], script(log[3])["id"])
        self.assertEqual(step["mistakes"]["hintAfter"], 2)
        self.assertEqual(step["mistakes"]["hint"], p["hint"])
        self.assertEqual(p["options"][p["answer"]], "Who erased it?")
        self.assertCountEqual(p["demo"], set(range(4)) - {p["answer"]})
        for strikes in itertools.permutations(range(4), 3):
            last, = set(range(4)) - set(strikes)
            self.assertEqual(last == p["answer"], p["options"][last].startswith("Who "))
        full = after_reply(log, task)
        self.assertEqual(script(full)["audio"]["effect"], "log.mp3")
        self.assertEqual(log[5]["optionalCardEffects"]["enter"]["type"], "scan")
        self.assertIn("Verified operator", log[5]["name"])
        ui = audit.read("module/g_right_to_forget.json")["storyTranslations"]
        for lang in audit.LANGS:
            self.assertEqual(len({ui[s][lang].split(" · ")[-1] for s in p["options"]}), 4)
            self.assertIn("12:07", ui[p["clues"][0]][lang])

    def test_the_finding_can_use_either_voice_but_needs_the_agent(self):
        log = lines("s107", 5)
        task = log[6]
        self.assertEqual((task["actor"], task["replyActor"], task["meta"]), ("", "Mira", "sentenceCheck"))
        forms = writing("s107", 5)
        self.assertEqual(len(forms), len(task["actions"]))
        self.assertTrue({"the server owner deleted the original memory",
                         "it was the server owner who erased the original memory",
                         "it was the owner of the server who deleted the original recording",
                         "the original recording was erased by the owner of the server",
                         "at 12:07 pm the server owner deleted the original memory",
                         "the original memory was erased by the server owner at 12:07"} <= forms)
        self.assertFalse(forms & {"the original was erased", "the server owner erased a copy",
                                  "the client deleted the original", "the server owner deleted the original at noon"})
        for a in task["actions"]:
            if "12:07" in a["name"]:
                self.assertTrue(all("12:07" in t["name"] for t in a["translates"]))
        self.assertIn("overturning the fine", after_reply(log, task)["name"])


class TheMayorsRibbon(unittest.TestCase):
    def test_what_vic_left_out(self):
        self.assertEqual(list(sequence("g_mayors_ribbon")), ["choice", "words", "identify", "write"])
        covered = scene("s109", 2)
        self.assertTrue(covered["bg"].endswith("/01.webp"))
        self.assertTrue(all("/img/" in a["image"] for a in covered["actors"]))
        unveiling = covered["items"][2]
        self.assertEqual(unveiling["optionalCardEffects"]["enter"]["type"], "curtain")
        self.assertTrue(unveiling["bg"].endswith("/02.webp"))
        voice, square = lines("s109", 3), lines("s109", 4)
        self.assertEqual(script(voice[2])["listen"], "call")
        self.assertEqual(accepted(voice[2]), {"you left out who else would be allowed across"})
        self.assertEqual(script(square[0])["audio"]["effect"], "bells.mp3")
        self.assertEqual(" ".join(script(square[2])["words"]), "Does that include people riding bicycles?")
        self.assertIn("walk across", after_reply(square, square[2])["name"])

    def test_the_close_up_is_ruths_now(self):
        ramp = scene("s109", 5)
        rows = ramp["items"]
        self.assertNotIn("/05.webp", json.dumps([ramp["actors"], ramp["bg"]]))
        self.assertNotIn("replyActor", rows[0])
        step = script(rows[0])
        board = step["puzzle"]
        self.assertEqual(board["kind"], "identify")
        self.assertEqual(step["mistakes"]["hintAfter"], 2)
        self.assertEqual(step["onMiss"], script(rows[1])["id"])
        self.assertIn("easy way", rows[1]["name"])
        image = {e["name"]: e["image"] for e in board["entries"]}
        self.assertEqual({f.split("/")[-1] for f in image.values()}, {"ramp.webp", "steps.webp"})
        shot = after_reply(rows, rows[0])
        self.assertEqual(shot["bg"], image[board["answer"]])
        self.assertTrue(shot["bg"].endswith("/ramp.webp"))
        self.assertIn("close-up", shot["name"])
        self.assertEqual(script(shot)["audio"]["effect"], "camera.mp3")
        self.assertEqual(shot["optionalEffects"][0]["type"], "flash")
        self.assertIn("schedule", rows[6]["name"])
        self.assertIn("stairs twice", rows[7]["name"])

    def test_a_date_and_a_ride_not_a_walk(self):
        ramp = lines("s109", 5)
        prompt = ramp[8]
        self.assertEqual(prompt["replyActor"], "Ruth")
        self.assertIn("today", prompt["name"])
        forms = writing("s109", 5)
        self.assertGreaterEqual(forms, {"can people ride their bikes all the way across the bridge today",
                                        "will cyclists be able to ride across the whole bridge today",
                                        "can cyclists ride the entire length of the bridge today",
                                        "will cyclists be able to ride from one end of the bridge to the other today",
                                        "will cyclists need to walk their bikes across the bridge today"})
        self.assertTrue(forms.isdisjoint({"can cyclists ride across the bridge", "can cyclists walk across today"}))
        self.assertIn("one bank to the other", after_reply(ramp, prompt)["name"])
        last = scene("s109", 6)
        self.assertTrue(last["bg"].endswith("/snip.webp"))
        self.assertEqual(script(last["items"][0])["audio"]["effect"], "snip.mp3")
        self.assertEqual(last["items"][0]["optionalCardEffects"]["enter"]["type"], "shine")
        self.assertTrue(last["items"][-1]["bg"].endswith("/preschool.webp"))
        self.assertIn("tricycles", last["items"][-1]["name"])


class TwentiethGroup(unittest.TestCase):
    def test_equivalent_requests_keep_the_original_constraints(self):
        for folder, good, bad in [
            ("s106", "I wish I'd opened up to you about how scared I was.", "I wish you'd opened up to me."),
            ("s108", "Let's share the berth until both ships have clearance to leave.", "Let's share the berth until my ship has clearance to leave."),
            ("s109", "Can cyclists ride across the bridge from end to end today?", "Can cyclists walk across the bridge from end to end today?"),
            ("s110", "Would it be all right if we aired just the new ending and credited you by name?", "Would it be all right if we aired both takes?"),
        ]:
            with self.subTest(folder=folder):
                self.assertIn(answer_key(good), writing(folder, 5))
                self.assertNotIn(answer_key(bad), writing(folder, 5))

    def test_independent_answers_and_near_misses(self):
        for folder, chapter, correct, wrong in [
            ("s106", 5, "I wish I'd told you I was scared you'd stay.", "I wish I'd canceled dinner."),
            ("s107", 5, "It was the server owner who erased the original memory.", "A memory was erased."),
            ("s108", 5, "We'll share the berth until both ships are cleared to leave.", "We'll share the berth until one ship is cleared to leave."),
            ("s109", 5, "Can people ride their bikes all the way across the bridge today?", "Can cyclists walk across today?"),
            ("s110", 5, "May we air just the new ending and credit you by name?", "May we air both takes?"),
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
        for key in ["g_letters_from_sunday", "g_right_to_forget", "g_waiting_for_ice",
                    "g_mayors_ribbon", "g_off_the_record"]:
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
