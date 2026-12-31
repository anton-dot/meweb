"""Playable clues, consequences and independent replies in the twelfth group."""
import itertools
import json
import unittest

import check_story_translations as audit
from story_actions import sequence
from test_story_actions import accepted, lines, scene, script, writing
from test_story_genres import after_reply, answer_key


class LearningToLand(unittest.TestCase):
    def test_the_boat_before_the_bird(self):
        self.assertEqual(list(sequence("g_rocs_first_landing")), ["choice", "words", "write", "letter"])
        opening = scene("s55", 1)
        self.assertNotIn("02.webp", json.dumps(opening["actors"]))
        self.assertTrue(opening["items"][2]["image"].endswith("/asleep.webp"))
        turn = lines("s55", 2)[8]
        self.assertEqual(script(turn)["audio"]["effect"], "glide.mp3")
        self.assertEqual(turn["optionalCardEffects"]["enter"]["type"], "sway")
        self.assertIn("splash", script(lines("s55", 4)[6])["audio"]["effect"])
        shore = scene("s55", 5)
        self.assertTrue(shore["bg"].endswith("/glide.webp"))
        rows = shore["items"]
        puzzle = script(rows[5])["puzzle"]
        self.assertEqual(puzzle["kind"], "letter")
        self.assertEqual([x["name"] for x in puzzle["parts"]],
                         ["Fly low over the sand.", "Put both feet down.", "Fold your wings."])
        self.assertEqual([x["image"].split("/")[-1] for x in puzzle["parts"]],
                         ["glide.webp", "sand.webp", "fold.webp"])
        self.assertEqual(script(rows[5])["onMiss"], script(rows[6])["id"])
        self.assertEqual(script(rows[5])["mistakes"]["hintAfter"], 2)
        landing = after_reply(rows, rows[5])
        self.assertEqual(script(landing)["audio"]["effect"], "sand.mp3")
        self.assertEqual(landing["bg"], puzzle["parts"][1]["image"])
        self.assertEqual(rows[-1]["bg"], puzzle["parts"][2]["image"])
        self.assertIn("other sandal", lines("s55", 6)[-1]["name"])


class TheDonkeyKnocks(unittest.TestCase):
    def test_pick_out_the_friends_bag_only_after_the_knock(self):
        self.assertEqual(list(sequence("g_ask_the_donkey")), ["choice", "words", "write", "identify"])
        self.assertNotIn("/04.webp", json.dumps(scene("s58", 3)["actors"]))
        self.assertIn("pink", lines("s58", 4)[2]["name"])
        knock = lines("s58", 5)
        self.assertEqual(script(knock[0])["audio"]["effect"], "hoof.mp3")
        task = knock[5]
        self.assertEqual(script(task)["audio"]["effect"], "door.mp3")
        question = script(task)["puzzle"]
        self.assertEqual(question["guide"]["name"], "Which backpack goes inside?")
        self.assertEqual(question["answer"], "The pink backpack")
        self.assertEqual([(a["name"], a["image"].split("/")[-1]) for a in question["entries"]],
                         [("The blue backpack", "blue.webp"), ("The pink backpack", "pink.webp")])
        self.assertIn("That's mine!", knock[6]["name"])
        self.assertEqual(knock[6]["actor"], "Sister")
        self.assertEqual(script(task)["onMiss"], script(knock[6])["id"])
        self.assertTrue(after_reply(knock, task)["bg"].endswith("/hand.webp"))
        self.assertNotIn("hand.webp", json.dumps(knock[:7]))
        self.assertEqual(script(lines("s58", 6)[3])["audio"]["effect"], "cart.mp3")


class ASignalInTheFog(unittest.TestCase):
    def test_hamad_tests_the_rhythm_and_the_sailor_remembers_it(self):
        key = "g_pearl_for_baba_darya"
        self.assertEqual(list(sequence(key)), ["choice", "decision", "words", "write", "write"])
        for n in (1, 2):
            self.assertNotIn("/03.webp", json.dumps(scene("s57", n)))
        first = lines("s57", 3)
        self.assertEqual(accepted(first[4]), {"it might be him"})
        self.assertTrue(after_reply(first, first[4])["bg"].endswith("/fog.webp"))
        fourth = scene("s57", 4)
        self.assertTrue({"memory", "branch"}.issubset(fourth["requiredStoryFeatures"]))
        rows = fourth["items"]
        self.assertTrue(rows[1]["bg"].endswith("/closed.webp"))
        self.assertEqual(script(rows[1])["audio"], {"effect": "chest.mp3", "pauseMs": 1200})
        self.assertEqual(rows[1]["optionalEffects"][0]["type"], "darken")
        self.assertTrue(rows[3]["bg"].endswith("/04.webp"))
        choice = rows[4]
        self.assertEqual((choice["actor"], choice["replyActor"]), ("Hamad", "Maryam"))
        self.assertTrue(choice["bg"].endswith("/closed.webp"))
        destinations = {script(r)["id"]: r for r in rows if "id" in script(r)}
        cases = {"quick": ("twice", 2, "twice"), "steady": ("count to three", 1, "count to three")}
        self.assertCountEqual([script(a)["next"] for a in choice["actions"]], cases)
        for a in choice["actions"]:
            self.assertTrue(a["isCorrect"])
            self.assertIs(a["countsAsAnswer"], False)
            self.assertEqual(a["score"], 0)
            route = script(a)["next"]
            phrase, pulses, memory = cases[route]
            self.assertIn(phrase, a["name"])
            self.assertEqual(script(a)["set"], {"s57Signal": route})
            reaction = destinations[route]
            self.assertTrue(reaction["bg"].endswith("/fog.webp"))
            glow = reaction["optionalCardEffects"]["enter"]
            self.assertEqual((glow["type"], glow["repeat"]), ("glow", pulses))
            self.assertLess(glow["durationMs"] * pulses, script(reaction)["audio"]["pauseMs"])
            self.assertEqual(script(reaction)["next"], "evidence")
            self.assertLess(rows.index(reaction), rows.index(destinations["evidence"]))
        task = rows[rows.index(destinations["evidence"]) + 1]
        self.assertEqual(" ".join(script(task)["words"]), "They must be answering our light.")
        self.assertIn("who wants", after_reply(rows, task)["name"])

        final = scene("s57", 6)
        self.assertIn("memory", final["requiredStoryFeatures"])
        self.assertTrue(final["bg"].endswith("/port.webp"))
        saved = {}
        for selected in [None, *choice["actions"], choice["actions"][0]]:
            if selected:
                saved.update(script(selected)["set"])
            state = json.loads(json.dumps(saved))
            visible = []
            for r in final["items"]:
                condition = script(r).get("condition")
                if condition:
                    self.assertEqual(condition["operator"], "==")
                    self.assertEqual(condition["variable"], "s57Signal")
                    if state.get(condition["variable"]) != condition["value"]:
                        continue
                visible.append(r)
            greeting = [r["name"] for r in visible if "that sailor" in r["name"]]
            self.assertEqual(len(greeting), int(bool(selected)))
            if selected:
                self.assertIn(cases[state["s57Signal"]][2], greeting[0])
            self.assertTrue(visible[-3]["bg"].endswith("/06.webp"))
            self.assertIn("as long as an oar", visible[-3]["name"])
            self.assertEqual(visible[-1]["name"], "I went by his shoe size.")

    def test_it_is_a_reply_but_we_can_only_guess_why(self):
        fog = scene("s57", 5)
        rows = fog["items"]
        task, = (r for r in rows if r["dialogType"] == "Write")
        step = script(task)
        self.assertNotIn("words", step)
        self.assertEqual(step["mistakes"]["hintAfter"], 2)
        self.assertFalse(step["mistakes"]["penalty"])
        self.assertEqual(task["replyActor"], "Maryam")
        forms = writing("s57", 5)
        self.assertEqual(len(forms), len(task["actions"]))
        for example in ["Maybe they are following us. Could you raise it higher?",
                        "They could be following the pearl. Hold the pearl up.",
                        "They might be following our light. Hold it higher, please."]:
            self.assertIn(answer_key(example), forms)
        for example in ["They must be following us. Hold it higher.", "Maybe they're following us.",
                        "They might be following our light. Shut the lid."]:
            self.assertNotIn(answer_key(example), forms)
        for lang in audit.LANGS:
            meanings = set()
            for target in ("us", "our light", "the pearl", "the light"):
                name = f"They might be following {target}. Hold it higher."
                a, = (a for a in task["actions"] if a["name"] == name)
                label, = (t["name"] for t in a["translates"] if t["lang"].split("-")[0] == lang)
                meanings.add(label)
            self.assertEqual(len(meanings), 4, lang)
        self.assertNotIn("/05.webp", json.dumps([fog["bg"], fog["actors"], rows[:7]]))
        self.assertIn("reach higher", after_reply(rows, task)["name"])
        self.assertIn("Three boats", rows[7]["name"])
        self.assertEqual(rows[7]["optionalCardEffects"]["enter"]["type"], "dissolve")
        self.assertEqual(script(rows[7])["audio"], {"effect": "boats.mp3", "pauseMs": 1650})


class AmirasFirstAudience(unittest.TestCase):
    def test_each_transfer_changes_the_person_in_the_report(self):
        self.assertEqual(list(sequence("g_last_word_in_marrakesh")), ["choice", "words", "write", "decision"])
        boy, hold, report = (next(row for row in lines("s59", i) if row["actions"]) for i in (2, 3, 5))
        self.assertTrue(all(row["replyActor"] == "Amira" for row in (boy, hold, report)))
        self.assertEqual(accepted(boy), {"he said you could tell a short one"})
        self.assertEqual(" ".join(script(hold)["words"]), "He asked me to hold the ring for him.")
        for n, i in [(2, 0), (3, 4)]:
            cue = lines("s59", n)[i]
            self.assertIn("ring", cue["name"])
            self.assertEqual(script(cue)["audio"]["effect"], "ring.mp3")
        pause = scene("s59", 4)
        self.assertTrue(pause["bg"].endswith("/stork.webp"))
        self.assertIn("like wings", pause["items"][0]["name"])
        self.assertEqual(pause["items"][4]["name"], "You.")
        self.assertEqual(lines("s59", 5)[1]["optionalEffects"][0]["type"], "zoom")
        answers = accepted(report)
        self.assertEqual(len(answers), len(report["actions"]))
        for answer in ("He said that it was my turn.", "He said I was next.", "He said it was me.",
                       "The storyteller said that I'd tell it next.", "He told me I would be next."):
            self.assertIn(answer_key(answer), answers)
        for wrong in ("You.", "He said it was your turn.", "He chose me.", "He said the boy was next."):
            self.assertNotIn(answer_key(wrong), answers)
        self.assertIn("more than two words", after_reply(lines("s59", 5), report)["name"])

    def test_either_the_boy_or_the_storyteller_joins_amiras_joke(self):
        d = scene("s59", 6)
        rows = d["items"]
        self.assertIn("branch", d["requiredStoryFeatures"])
        self.assertTrue(d["bg"].endswith("/rug.webp"))
        self.assertTrue(all(a["image"] == d["bg"] for a in d["actors"]))
        labels = {script(row)["id"]: i for i, row in enumerate(rows) if "id" in script(row)}
        fork, = [row for row in rows if row["actions"]]
        self.assertEqual((fork["actor"], fork["replyActor"]), ("Boy", "Amira"))
        self.assertEqual({script(a)["next"] for a in fork["actions"]}, {"ring", "faces"})
        self.assertIn("a hundred faces", lines("s59", 2)[6]["name"])
        self.assertIn("both hands", lines("s59", 3)[3]["name"])
        for option in fork["actions"]:
            self.assertEqual((option["isCorrect"], option["score"], option["countsAsAnswer"]), (True, 0, False))
            tag = script(option)["next"]
            i = labels[tag]
            seen = []
            while i < len(rows):
                self.assertNotIn(i, seen)
                seen.append(i)
                target = script(rows[i]).get("next")
                i = labels[target] if target else i + 1
            self.assertEqual(seen[-3:], [labels["laugh"], len(rows)-2, len(rows)-1])
            story = [rows[j] for j in seen[:-3]]
            self.assertNotIn("/06.webp", json.dumps(rows[:labels["laugh"]]))
            if tag == "faces":
                self.assertIn("hundred stories", option["name"])
                self.assertIn("a hundred faces", story[0]["name"])
                self.assertTrue(story[1]["bg"].endswith("/faces.webp"))
                self.assertEqual(story[-1]["actor"], "Boy")
                self.assertEqual(story[-1]["name"], "Ninety-nine! Try now!")
            else:
                self.assertIn("stork", option["name"])
                self.assertTrue(story[0]["bg"].endswith("/hands.webp"))
                self.assertEqual(story[-1]["actor"], "Storyteller")
                self.assertIn("both wings", story[-1]["name"])
        self.assertEqual(rows[-3]["optionalCardEffects"]["enter"]["type"], "dissolve")
        self.assertTrue(rows[-3]["bg"].endswith("/06.webp"))
        self.assertEqual([r["name"] for r in rows[-2:]], ["Worth the wait?", "For that laugh? Every night."])


class WeddingInTwoVoices(unittest.TestCase):
    def test_a_tray_changes_the_last_word_that_reaches_nadia(self):
        key = "g_wedding_in_two_voices"
        self.assertEqual(list(sequence(key)), ["choice", "voices", "words", "write"])
        module = audit.read("module/" + key + ".json")
        ui = module["storyTranslations"]
        hall = scene("s60", 1)
        self.assertTrue(all(a["image"].endswith("/welcome.webp") for a in hall["actors"]))
        self.assertIn("Do you mean", hall["items"][-2]["name"])
        verse = lines("s60", 3)
        self.assertIn("tray to the far wall", verse[0]["name"])
        self.assertIn("family can go", verse[4]["name"])
        self.assertEqual(script(verse[5])["audio"]["effect"], "tray.mp3")
        self.assertGreaterEqual(script(verse[5])["audio"]["pauseMs"], 1051)
        self.assertTrue(verse[5]["bg"].endswith("/crash.webp"))
        self.assertEqual(verse[5]["optionalEffects"][0]["type"], "shake")
        self.assertIn("First.", verse[6]["name"])
        rows = lines("s60", 4)
        task = rows[3]
        step = script(task)
        p = step["puzzle"]
        self.assertNotIn("replyActor", task)
        self.assertEqual(p["kind"], "voices")
        self.assertEqual(p["hint"], step["mistakes"]["hint"])
        self.assertFalse(step["mistakes"]["penalty"])
        self.assertEqual(step["mistakes"]["hintAfter"], 2)
        self.assertEqual([s["name"] for s in p["slots"]], ["Rima by the stage", "Nadia by the far wall"])
        self.assertEqual([s["voice"] for s in p["slots"]], [0, 1])
        self.assertIn("every word", p["slots"][0]["say"])
        self.assertIn("we could go", p["slots"][1]["say"])
        for label in p["options"] + [p["hint"]] + [s[k] for s in p["slots"] for k in ("name", "say")]:
            self.assertEqual(set(ui[label]), audit.LANGS)
        for lang in audit.LANGS:
            self.assertNotEqual(ui["Go"][lang].split(" · ")[-1], ui["Leave"][lang].split(" · ")[-1])
        self.assertEqual(ui["Go"]["fr"], "Go · y aller")
        self.assertEqual(ui["Go"]["es"], "Go · ir")
        self.assertEqual([s["answer"] for s in p["slots"]], ["First", "Go"])
        self.assertEqual(step["onMiss"], {"Go": "more", "Leave": "meaning", "First": "noise"})
        self.assertCountEqual(step["onMiss"].values(), [script(t)["id"] for t in rows[4:7]])
        outcomes = []
        for words in itertools.product(p["options"], repeat=2):
            wrong = next((v for v, s in zip(words, p["slots"]) if v != s["answer"]), None)
            outcomes.append(step["onMiss"].get(wrong, "matched"))
        self.assertCountEqual(outcomes, ["matched", "noise"] + ["meaning"] * 4 + ["more"] * 3)
        self.assertIn("actually say", rows[7]["name"])
        self.assertEqual(rows[9]["replyActor"], "Rima")
        self.assertEqual(" ".join(script(rows[9])["words"]), "I heard him say one more word.")
        self.assertIn("better be a good one", after_reply(rows, rows[9])["name"])

    def test_tactful_clarification_and_the_return_of_the_tray(self):
        order, = (r for r in lines("s60", 2) if r["actions"])
        self.assertIn(answer_key("Could he have meant a short speech?"), accepted(order))
        self.assertNotIn(answer_key("He obviously meant a short speech."), accepted(order))
        door = lines("s60", 5)
        self.assertEqual(door[2]["replyActor"], "Rima")
        answers = writing("s60", 5)
        for question in ("Could he have been talking about the opening dance?",
                         "Was he talking about the first dance?", "Maybe he meant the first dance?",
                         "Could he have meant that we should dance first?"):
            self.assertIn(answer_key("He said go first. " + question), answers)
        self.assertNotIn(answer_key("He said leave. Could he have meant the first dance?"), answers)
        self.assertIn("heads back", after_reply(door, door[2])["name"])
        closing = lines("s60", 6)
        beat = closing[-3]
        self.assertEqual(script(beat)["audio"]["effect"], "tap.mp3")
        self.assertTrue(beat["image"].endswith("/tap.webp"))
        cue = beat["optionalCardEffects"]["enter"]
        self.assertEqual((cue["type"], cue["target"], cue["repeat"]), ("pulse", "item", 2))
        self.assertLessEqual(cue["repeat"] * cue["durationMs"], script(beat)["audio"]["pauseMs"])
        self.assertIn("You go first!", closing[-2]["name"])
        self.assertEqual(closing[-1]["name"], "This time, everyone hears the last word.")


class TwelfthGroup(unittest.TestCase):
    def test_independent_answers_and_near_misses(self):
        for folder, chapter, correct, wrong in [
            ("s55", 4, "Lower the boat until it touches the water. Then let go.",
             "Let go of the boat first, then lower it."),
            ("s57", 5, "They may be following us. Hold the pearl up high.",
             "They must be following us. Hold the pearl up high."),
            ("s58", 4, "Who are you waiting to pick up?", "Where are you going?"),
            ("s59", 5, "He said it was my turn to tell the next story.", "He said it was your turn."),
            ("s60", 5, "He said go first. Was he talking about the first dance?",
             "He said leave. Was he talking about the first dance?"),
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
        for key in ["g_rocs_first_landing", "g_pearl_for_baba_darya", "g_ask_the_donkey",
                    "g_last_word_in_marrakesh", "g_wedding_in_two_voices"]:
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
