"""Playable clues, consequences and independent replies in the sixth group."""
import itertools
import json
import unittest

import check_story_translations as audit
from story_actions import sequence
from test_story_actions import accepted, lines, scene, script
from test_story_genres import after_reply, answer_key


class StationCourtAndMountain(unittest.TestCase):
    def test_three_stages_change_context_and_keep_the_speaker(self):
        for folder, choice, build, final, roles, recognized, assembled, fresh, wrong in [
            ("s17", 2, 3, 6, ["Vera", "Roy", "Vera"],
             "The coffee came from the café. I came by taxi.", "Do you mean the man in the tan suit?",
             "Should I talk to someone at the intelligence service?", "Do you mean the judges?"),
            ("s19", 3, 4, 5, ["Eli", "Eli", "Eli"],
             "Two on me!", "You made thirty yesterday. I trust you.",
             "Shoot it! You can do it!", "Don't shoot! You can't do it!"),
            ("s22", 2, 3, 4, ["Sam", "Sam", "Sam"],
             "To keep calling for help.", "I hurt my ankle. I need help.",
             "Please send help to the slope above Twin Lakes.", "I'm below Twin Lakes. Please help!"),
        ]:
            with self.subTest(folder=folder):
                early, = (r for r in lines(folder, choice)
                          if any(a.get("countsAsAnswer", True) for a in r["actions"]))
                middle, = (r for r in lines(folder, build) if "words" in script(r))
                mode = "Talk" if folder == "s19" else "Write"
                end, = (r for r in lines(folder, final) if r["dialogType"] == mode)
                self.assertEqual([r["replyActor"] for r in (early, middle, end)], roles)
                self.assertEqual(accepted(early), {answer_key(recognized)})
                self.assertEqual(" ".join(script(middle)["words"]), assembled)
                self.assertIn(answer_key(fresh), accepted(end))
                self.assertNotIn(answer_key(wrong), accepted(end))
                self.assertTrue(accepted(end).isdisjoint(accepted(early) | accepted(middle)))
                self.assertNotIn("condition", script(end))
                self.assertNotIn("words", script(end))

    def test_roys_clues_determine_one_train_in_every_elimination_order(self):
        key = "g_the_wrong_agent"
        self.assertEqual(list(sequence(key)), ["choice", "words", "elimination", "write"])
        self.assertTrue(any("black coffee" in r["name"].lower() for r in lines("s17", 2)))
        balcony = lines("s17", 5)
        task, = (r for r in balcony if "puzzle" in script(r))
        self.assertNotIn("replyActor", task)
        before = " ".join(r["name"].lower() for r in balcony[:balcony.index(task)])
        self.assertIn("coffee", before)
        self.assertIn("heights", before)
        self.assertNotIn("paris", before)
        step = script(task)
        p = step["puzzle"]
        self.assertEqual(p["kind"], "elimination")
        self.assertEqual(p["hint"], step["mistakes"]["hint"])
        self.assertEqual(step["mistakes"]["hintAfter"], 2)
        self.assertEqual(script(balcony[balcony.index(task) + 1])["id"], step["onMiss"])
        self.assertIn("tunnel", after_reply(balcony, task)["name"])
        options = p["options"]
        self.assertEqual(len(options), 4)
        self.assertCountEqual(p["demo"], [i for i in range(4) if i != p["answer"]])
        for removed in itertools.permutations(range(4), 3):
            last, = set(range(4)).difference(removed)
            label = options[last].lower()
            self.assertEqual(last == p["answer"], "black" in label and "tunnel" in label)
        labels = audit.read(f"module/{key}.json")["storyTranslations"]
        for lang in audit.LANGS:
            names = [labels[option][lang].split(" · ")[-1] for option in options]
            self.assertEqual(len(set(names)), len(options))
            for clue in [*p["clues"], p["hint"]]:
                self.assertTrue(labels[clue][lang].strip())
        last_car = lines("s17", 6)
        prompt, = (r for r in last_car if r["dialogType"] == "Write")
        self.assertIn("judges", after_reply(last_car, prompt)["name"].lower())
        self.assertNotIn("judges", " ".join(r["name"] for r in last_car[:last_car.index(prompt)]))

    def test_leo_needs_both_a_command_and_encouragement_without_a_script(self):
        model = lines("s19", 2)[-1]
        self.assertEqual(model["actor"], "Fran")
        self.assertEqual(model["name"], "Pass to the corner. You can do this, Eli.")
        play = scene("s19", 5)
        self.assertIn("talk", play["requiredStoryFeatures"])
        self.assertIn("write", play["requiredStoryFeatures"])
        call, = (r for r in play["items"] if r["dialogType"] == "Talk")
        self.assertNotIn("meta", call)
        self.assertEqual(call["replyActor"], "Eli")
        self.assertEqual(call["image"], next(a["image"] for a in play["actors"] if a["id"] == "Eli"))
        self.assertIn("No time for another pass", call["name"])
        for text in [call["name"], *(t["name"] for t in call["translates"])]:
            self.assertNotRegex(text.lower(), r"\b(shoot|can)\b")
        self.assertNotIn("seconds", script(call))
        self.assertNotIn("words", script(call))
        self.assertNotIn("condition", script(call))
        self.assertEqual(call["optionalCardEffects"]["correct"]["target"], "item")
        forms = accepted(call)
        for answer in ["Shoot! I believe in you!", "I trust you! Shoot it!",
                       "Leo, take the shot! You've got this!", "You have got this! Take the shot!",
                       "Take it! I trust you!", "Take it! You got this!", "Shoot now! You've got this!",
                       "Take the shot! You can do it!", "Shoot the ball! You got this!"]:
            self.assertIn(answer_key(answer), forms)
        for answer in ["Shoot!", "Take it!", "You've got this!", "Pass to the corner. You can do this, Eli.",
                       "Don't shoot! I believe in you!", "Take the shot! You can't make it!"]:
            self.assertNotIn(answer_key(answer), forms)
        retry = play["items"][play["items"].index(call) + 1]
        self.assertEqual(script(retry)["id"], script(call)["onMiss"])
        self.assertEqual(retry["actor"], "Leo")
        self.assertEqual(script(call)["mistakes"]["hint"], "✓ Shoot! You can do it!")

    def test_gesture_reaches_the_right_ending_and_never_replaces_the_call_to_leo(self):
        self.assertEqual(list(sequence("g_the_final_minute")), ["choice", "words", "decision", "talk", "write"])
        timeout = lines("s19", 4)
        task, = (r for r in timeout if any("set" in script(a) for a in r["actions"]))
        self.assertEqual(task["replyActor"], "Eli")
        targets = {script(r)["id"]: r for r in timeout if "id" in script(r)}
        states = [{}]  # Resuming chapter 5 from an older playthrough.
        for a in task["actions"]:
            self.assertTrue(a["isCorrect"])
            self.assertFalse(a["countsAsAnswer"])
            self.assertEqual(a["score"], 0)
            branch = script(a)["next"]
            saved = json.loads(json.dumps(script(a)["set"]))
            self.assertEqual(saved, {"s19Signal": branch})
            states.append(saved)
            reply = targets[branch]
            self.assertEqual(reply["actor"], "Leo")
            self.assertLess(timeout.index(task), timeout.index(reply))
            self.assertEqual(script(reply)["next"], "ready")
            self.assertLess(timeout.index(reply), timeout.index(targets["ready"]))
        self.assertCountEqual([state.get("s19Signal") for state in states], [None, "thumb", "heart"])
        for state in states:
            with self.subTest(saved=state):
                def visible(r):
                    rule = script(r).get("condition")
                    if not rule:
                        return True
                    self.assertEqual(rule["operator"], "==")
                    return state.get(rule["variable"]) == rule["value"]

                play = list(filter(visible, lines("s19", 5)))
                bench = list(filter(visible, lines("s19", 6)))
                prompt, = (r for r in play if r["dialogType"] == "Talk")
                before = " ".join(r["name"] for r in play[:play.index(prompt)])
                for token in ("thumb", "heart"):
                    chosen = state.get("s19Signal") == token
                    self.assertEqual(token in before, chosen)
                    self.assertEqual(token in bench[-1]["name"], chosen)
                    self.assertEqual(bench[-1].get("image", "").endswith(f"/{token}.webp"), chosen)
                typed = after_reply(play, prompt)
                self.assertEqual(script(typed)["id"], script(prompt)["next"])
                self.assertEqual(typed["dialogType"], "Write")
                self.assertEqual(accepted(typed), accepted(prompt))
                shot = after_reply(play, typed)
                self.assertEqual({script(a)["next"] for a in prompt["actions"]}, {script(shot)["id"]})
                self.assertIn("shoots", shot["name"])
                sounds = [script(r)["audio"]["effect"] for r in play if script(r).get("audio", {}).get("effect")]
                self.assertLess(sounds.index("buzzer.mp3"), sounds.index("swish.mp3"))
                made, = (r for r in play if script(r).get("audio", {}).get("effect") == "swish.mp3")
                self.assertTrue(made["image"].endswith("/net.webp"))
                self.assertNotIn(made["image"], json.dumps(play[:play.index(made)]))

    def test_only_the_pair_of_lakes_can_trigger_the_radio_call(self):
        self.assertEqual(list(sequence("g_seven_days_alone")), ["choice", "decision", "words", "search", "write", "talk"])
        evening = lines("s22", 4)
        task, = (r for r in evening if script(r).get("search"))
        self.assertNotIn("replyActor", task)
        before = " ".join(r["name"] for r in evening[:evening.index(task)])
        self.assertIn("trees", before)
        self.assertNotIn("Twin Lakes", before)
        step = script(task)
        board = step["search"]
        self.assertEqual((board["width"], board["height"]), (960, 640))
        self.assertEqual(step["mistakes"]["hintAfter"], 2)
        self.assertIn(step["mistakes"]["hint"], audit.read("module/g_seven_days_alone.json")["storyTranslations"])
        # No dead strips or overlapping spots on the folded map.
        spots = board["spots"]
        self.assertEqual(sum(p["w"] * p["h"] for p in spots), 960 * 640)
        for p in spots:
            for axis, size, limit in [("x", "w", 960), ("y", "h", 640)]:
                self.assertTrue(0 <= p[axis] < p[axis] + p[size] <= limit)
        for a, b in itertools.combinations(spots, 2):
            self.assertTrue(any(a[c] + a[n] <= b[c] or b[c] + b[n] <= a[c]
                                for c, n in [("x", "w"), ("y", "h")]))

        def tap(x, y):
            label, = (p["id"] for p in spots if p["x"] <= x < p["x"] + p["w"]
                      and p["y"] <= y < p["y"] + p["h"])
            if label in board["targets"]:
                return "hit"
            return step["onMiss"].get(label, step["onMiss"]["*"])

        self.assertEqual(board["targets"], ["twin"])
        self.assertEqual(tap(215, 355), "shore")
        self.assertEqual(tap(690, 90), "water")
        for x in (560, 810):
            self.assertEqual(tap(x, 350), "hit")
        replies = step["onMiss"].values()
        start = evening.index(task) + 1
        self.assertCountEqual([script(r)["id"] for r in evening[start:start + len(replies)]], replies)
        discovery = evening[start + len(replies)]
        self.assertIn("Twin Lakes", discovery["name"])
        prompt, = (r for r in evening if r["dialogType"] == "Write")
        self.assertLess(evening.index(discovery), evening.index(prompt))
        self.assertIn("Message sent", after_reply(evening, prompt)["name"])
        self.assertIn(answer_key("We're above Twin Lakes. Please help us!"), accepted(prompt))
        self.assertNotIn(answer_key("I need help above Pine Lake."), accepted(prompt))

    def test_dot_goes_quiet_but_the_call_gets_through(self):
        second = " ".join(r["name"].lower() for r in lines("s22", 2))
        self.assertIn("green light", second)
        self.assertIn("clouds", second)
        silent = lines("s22", 3)
        evening = lines("s22", 4)
        self.assertEqual(script(silent[-1])["audio"]["effect"], "switch.mp3")
        self.assertEqual(script(evening[1])["audio"]["effect"], "switch.mp3")
        self.assertIn("blinking", silent[-1]["name"])
        self.assertEqual(evening[-1]["actor"], "Dot")
        self.assertEqual(evening[-1]["name"], silent[-2]["name"])
        wind = scene("s22", 5)
        rows = wind["items"]
        rescue = next(r for r in rows if r["actor"] == "Rescue")
        self.assertIn("Twin Lakes", rescue["name"])
        rumble, = (r for r in rows if script(r).get("audio", {}).get("effect") == "rotor.mp3")
        self.assertLess(rows.index(rescue), rows.index(rumble))
        found = next(r for r in rows if r.get("image", "").endswith("/05.webp"))
        self.assertIn("helicopter", found["name"].lower())
        self.assertLess(rows.index(rumble), rows.index(found))
        self.assertNotIn(found["image"], json.dumps([wind["bg"], wind["actors"], rows[:rows.index(found)]]))
        flight = lines("s22", 6)
        call, = (r for r in rows + flight if r["actions"])
        self.assertEqual(call["dialogType"], "Talk")
        self.assertLess(rows.index(call), rows.index(rumble))
        self.assertFalse(any(r["actions"] for r in rows[rows.index(rumble):] + flight))
        self.assertIn("window seat", flight[-1]["name"])


class DoorAndTheater(unittest.TestCase):
    def puzzle(self, key, chapter, kind):
        prefix = ["choice", "words"]
        if key == "g_almost_super":
            prefix.append("talk")
        reply = ["talk", "write"] if key == "g_dont_answer_the_door" else ["write"]
        self.assertEqual(list(sequence(key)), [*prefix, kind, *reply])
        rows = chapter["items"]
        task, = (r for r in rows if "puzzle" in script(r))
        self.assertNotIn("replyActor", task)
        p = script(task)["puzzle"]
        self.assertEqual(p["kind"], kind)
        trouble = script(task)["mistakes"]
        self.assertEqual(trouble["hint"], p["hint"])
        self.assertEqual((trouble["hintAfter"], trouble["limit"], trouble["penalty"]), (2, 0, False))
        retry = rows[rows.index(task) + 1]
        self.assertEqual(script(retry)["id"], script(task)["onMiss"])
        self.assertFalse(retry["actions"])
        translations = audit.read(f"module/{key}.json")["storyTranslations"]
        for label in [p["hint"]] + [card["name"] for k in ("before", "after", "options", "slots")
                                    for card in p.get(k, [])]:
            self.assertEqual(set(translations[label]), audit.LANGS)
            self.assertTrue(all(value.strip() for value in translations[label].values()))
        return rows, task, after_reply(rows, task), p

    def test_two_observations_through_the_peephole(self):
        chapter = scene("s18", 4)
        rows, task, warning, p = self.puzzle("g_dont_answer_the_door", chapter, "changes")
        before = [card["name"] for card in p["before"]]
        after = [card["name"] for card in p["after"]]
        self.assertEqual(len(before), 4)
        changed = [i for i, pair in enumerate(zip(before, after, strict=True)) if pair[0] != pair[1]]
        self.assertEqual(p["demo"], ["look"] + [f"tile{i}" for i in changed])
        self.assertEqual([before[i] for i in changed], ["Waving", "No smoke"])
        for pair in itertools.combinations(range(4), 2):
            picked = {after[i] for i in pair}
            self.assertEqual(set(pair) == set(changed), picked == {"Pointing down", "Smoke by the door"})
        self.assertTrue(chapter["bg"].endswith("/quiet.webp"))
        self.assertTrue(warning["image"].endswith("/warn.webp"))
        prefix = rows[:rows.index(warning)]
        self.assertNotIn(warning["image"], json.dumps([prefix, chapter["actors"]]))
        self.assertFalse(any(row.get("optionalEffects") for row in prefix))
        smoke = rows[rows.index(warning) + 1]
        self.assertEqual(smoke["optionalEffects"][0]["type"], "fog")
        self.assertEqual(rows[rows.index(smoke) + 1]["optionalEffects"], [])
        outside = lines("s18", 5)
        prompt, = (r for r in outside if r["dialogType"] == "Write")
        self.assertEqual(prompt["replyActor"], "Lily")
        self.assertTrue(prompt["image"].endswith("/cap.webp"))
        self.assertNotIn("green", " ".join(r["name"].lower() for r in outside[:outside.index(prompt) + 1]))
        self.assertTrue(any("green cap" in r["name"] for r in lines("s18", 1)))
        self.assertIn("Your turn", lines("s18", 1)[2]["name"])
        self.assertIn("Your turn", lines("s18", 6)[-1]["name"])

    def test_button_ownership_and_the_costume_reveal(self):
        chapter = scene("s23", 5)
        rows, task, found, p = self.puzzle("g_almost_super", chapter, "place")
        self.assertEqual([s["name"] for s in p["slots"]], ["The king", "Val"])
        targets = [s["answer"] for s in p["slots"]]
        cards = {v["name"]: v["image"] for v in p["options"]}
        self.assertEqual(len(cards), 4)
        for label, path in cards.items():
            color, count = label.lower().split()
            self.assertTrue(path.endswith("/" + color + count.strip("()") + ".webp"))
            self.assertTrue((audit.ROOT / path[1:]).is_file())
        for assignment in itertools.permutations(cards, 2):
            self.assertEqual(list(assignment) == targets, assignment == ("Red (2)", "Gold (4)"))
        previous = " ".join(r["name"] for r in rows[:rows.index(task)])
        self.assertIn("two holes", previous)
        self.assertIn("four", previous)
        self.assertIn("gold button", " ".join(r["name"] for r in lines("s23", 3)))
        self.assertIn("red button", " ".join(r["name"] for r in lines("s23", 4)))
        self.assertIn("red button", found["name"])
        self.assertNotEqual(rows[2]["image"], chapter["bg"])
        self.assertEqual(script(rows[2])["audio"]["effect"], "buttons.mp3")
        sew = next(r for r in rows if r.get("image", "").endswith("/sew.webp"))
        stage = next(r for r in rows if r.get("image", "").endswith("/king.webp"))
        self.assertLess(rows.index(found), rows.index(sew))
        self.assertLess(rows.index(sew), rows.index(stage))
        self.assertEqual(stage["optionalCardEffects"]["enter"]["type"], "curtain")
        self.assertEqual(rows[-1]["name"], "It held!")
        interview = lines("s23", 6)
        self.assertEqual(interview[-2]["optionalCardEffects"]["enter"]["type"], "shine")
        self.assertTrue(interview[-1]["image"].endswith("/06.webp"))
        self.assertNotIn(interview[-1]["image"], json.dumps(interview[:-2]))

    def test_natural_alternatives_without_losing_the_point_of_the_reply(self):
        for folder, n, good, bad in [
            ("s17", 6, "Do you mean our intelligence service?", "I work for the intelligence service."),
            ("s18", 5, "He's wearing a green cap. I think it might be Ben.", "It might be Ben. He's wearing a red cap."),
            ("s19", 5, "Come on, Leo, shoot! You can do it!", "You can shoot later."),
            ("s22", 4, "I hurt my ankle. I'm above Twin Lakes. I need help.", "I'm below Twin Lakes. Please help!"),
            ("s23", 6, "I can sew a button back on and fix the rip.", "I can't sew a button back on or fix the rip."),
        ]:
            with self.subTest(folder=folder):
                mode = "Talk" if folder == "s19" else "Write"
                prompt, = (r for r in lines(folder, n) if r["dialogType"] == mode)
                if mode == "Write":
                    self.assertEqual(prompt["meta"], "sentenceCheck")
                answers = accepted(prompt)
                self.assertIn(answer_key(good), answers)
                self.assertNotIn(answer_key(bad), answers)
                self.assertFalse(script(prompt).get("words"))
                self.assertEqual(len(answers), len(prompt["actions"]))
                self.assertEqual(script(prompt)["mistakes"]["hintAfter"], 2)

    def test_draft_requirements_and_media_match_chapters(self):
        catalog = {c["rUrl"]: c for cat in audit.read("module/stories.json")["cats"] for c in cat["activities"]}
        for key in ["g_the_wrong_agent", "g_dont_answer_the_door", "g_the_final_minute",
                    "g_seven_days_alone", "g_almost_super"]:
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
                        audio = script(row).get("audio", {})
                        if "effect" in audio:
                            media = audit.ROOT / "story" / module["dpath"] / "audio" / audio["effect"]
                            self.assertGreater(media.stat().st_size, 0)
                            self.assertGreater(audio["pauseMs"], 0)
                self.assertEqual(features, set(module["requiredStoryFeatures"]))
                self.assertEqual(features, set(catalog[key]["requiredStoryFeatures"]))

    def test_scene_art_is_one_square_frame(self):
        for folder in ("s17", "s18", "s19", "s22", "s23"):
            for path in (audit.ROOT / "story" / folder / "bg").glob("*.webp"):
                with self.subTest(image=path.name, story=folder):
                    # Read the WebP frame size without installing an image library.
                    with path.open("rb") as source:
                        header = source.read(30)
                    self.assertEqual(header[8:12], b"WEBP")
                    if header[12:16] == b"VP8X":
                        size = tuple(1 + int.from_bytes(header[i:i + 3], "little") for i in (24, 27))
                    elif header[12:16] == b"VP8L":
                        bits = int.from_bytes(header[21:25], "little")
                        size = (1 + (bits & 0x3fff), 1 + ((bits >> 14) & 0x3fff))
                    else:
                        self.assertEqual(header[12:16], b"VP8 ")
                        size = tuple(int.from_bytes(header[i:i + 2], "little") & 0x3fff for i in (26, 28))
                    self.assertEqual(size, (406, 406))
