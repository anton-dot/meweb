"""Player choices, assembly, retry feedback and independent replies in group three."""
import itertools
import json
import unittest

import check_story_translations as audit
from test_story_actions import accepted, lines, scene, script, writing
from test_story_genres import after_reply, answer_key


class TowerAndSpaceStories(unittest.TestCase):
    def test_secret_returns_only_if_lin_shared_it(self):
        rows = lines("et", 2)
        choice, = (r for r in rows if r["actions"])
        self.assertEqual(choice["replyActor"], "Lin")
        labels = {script(r)["id"]: r for r in rows if "id" in script(r)}
        states = [{}]  # A save from before this conversation has no private memory.
        for action in choice["actions"]:
            self.assertTrue(action["isCorrect"])
            self.assertFalse(action["countsAsAnswer"])
            self.assertEqual(action["score"], 0)
            key = script(action)["next"]
            state = json.loads(json.dumps(script(action)["set"]))
            self.assertEqual(state, {"etMemory": key})
            states.append(state)
            reply = labels[key]
            # The private key is in existing saves. Only the shared memory changes.
            self.assertIn("her palm" if key == "knock" else "yesterday", action["name"])
            self.assertIn("fix that L" if key == "knock" else "goodbye", reply["name"])
            self.assertEqual(reply["actor"], "Ravi")
            if key == "knock":
                self.assertIn("L backward", action["name"])
                for line in (action, reply):
                    self.assertTrue(all("L" in t["name"] for t in line["translates"]))
            self.assertEqual(script(reply)["next"], "lastPage")
            self.assertLess(rows.index(choice), rows.index(reply))
            self.assertLess(rows.index(reply), rows.index(labels["lastPage"]))
        self.assertCountEqual([s.get("etMemory") for s in states], [None, "knock", "joke"])
        for state in states:
            end = []
            for row in lines("et", 8):
                condition = script(row).get("condition")
                if condition:
                    self.assertEqual(condition["operator"], "==")
                    if state.get(condition["variable"]) != condition["value"]:
                        continue
                end.append(row)
            text = " ".join(r["name"] for r in end)
            effects = [script(r)["audio"]["effect"] for r in end if "effect" in script(r).get("audio", {})]
            palm = state.get("etMemory") == "knock"
            joke = state.get("etMemory") == "joke"
            self.assertEqual("my name on my palm" in text, palm)
            self.assertEqual("that backward L" in text, palm)
            self.assertNotIn("knock.mp3", effects)
            self.assertNotRegex(text, r"\b(knock\w*|taps?)\b")
            if palm:
                motion, memory = end[3:5]
                self.assertEqual([motion["actor"], memory["actor"]], ["Lin", "Lin"])
                self.assertGreater(script(motion)["audio"]["pauseMs"], 0)
                self.assertTrue(all("L" in t["name"] for t in memory["translates"]))
            self.assertEqual("See you yesterday" in text, joke)
            self.assertEqual("See you tomorrow, Lin" in text, joke)
            self.assertIn("She woke me up with it", text)
            self.assertIn("dinner tomorrow", end[-1]["name"])

    def board(self, folder, n, module, kind):
        rows = lines(folder, n)
        task, = (r for r in rows if "puzzle" in script(r))
        self.assertNotIn("replyActor", task)
        step = script(task)
        puzzle = step["puzzle"]
        self.assertEqual(puzzle["kind"], kind)
        self.assertEqual(step["mistakes"]["hintAfter"], 2)
        self.assertEqual(step["mistakes"]["hint"], puzzle["hint"])
        ui = audit.read(f"module/{module}.json")["storyTranslations"]
        for key in [*puzzle["options"], puzzle["hint"], *(s["name"] for s in puzzle["slots"])]:
            self.assertEqual(ui[key].keys(), audit.LANGS)
            self.assertTrue(all(t.strip() for t in ui[key].values()))
        for lang in audit.LANGS:
            self.assertEqual(len({ui[k][lang] for k in puzzle["options"]}), len(puzzle["options"]))
        i = rows.index(task)
        targets = set(step["onMiss"].values())
        replies = rows[i + 1:i + 1 + len(targets)]
        self.assertEqual({script(r)["id"] for r in replies}, targets)
        self.assertTrue(all(not r["actions"] for r in replies))
        feedback = {script(r)["id"]: r["name"] for r in replies}

        def check(first, second):
            # AssignmentRun points to the first incorrect slot, then tries card and slot keys.
            for slot, (name, count) in zip(puzzle["slots"], (first, second), strict=True):
                if name != slot["answer"] or count != slot.get("count", 1):
                    miss = step["onMiss"]
                    return feedback[miss[name] if name in miss else miss[slot["name"]]]
            return None

        return rows[:i], puzzle["options"], check, rows[i + 1 + len(targets):]

    def test_pips_order_uses_three_minutes_and_the_requested_colors(self):
        before, options, check, after = self.board("s02", 4, "g_table_for_six", "recipe")
        self.assertIn("Three minutes", before[-1]["name"])
        self.assertIn("yellow with a little orange", before[-1]["name"])
        self.assertCountEqual(options, ["Yellow", "Orange", "Blue"])
        for a, b, i, j in itertools.product(options, options, range(1, 5), range(1, 5)):
            response = check((a, i), (b, j))
            if (a, i, b, j) == ("Yellow", 2, "Orange", 1):
                self.assertIsNone(response)
            else:
                first_wrong = (a, i) != ("Yellow", 2)
                blue = (a if first_wrong else b) == "Blue"
                self.assertIn("ice cream" if blue else "lamp" if first_wrong else "orange", response)
        self.assertTrue(after[0]["image"].endswith("/bowl.webp"))
        self.assertNotIn(after[0]["image"], json.dumps(before))
        self.assertIn("a little more power", " ".join(r["name"] for r in lines("s02", 3)))
        ending = scene("s02", 6)
        reveal = next(r for r in ending["items"] if "battery" in r["name"])
        self.assertNotEqual(ending["bg"], reveal["image"])
        self.assertNotIn(reveal["image"], json.dumps(ending["items"][:ending["items"].index(reveal)]))

    def test_beacon_targets_sol_at_the_station_before_launch(self):
        before, options, check, after = self.board("s05", 5, "g_one_seat_to_earth", "report")
        self.assertIn("pickup mode", before[-1]["name"])
        self.assertCountEqual(options, ["Bea", "Sol", "Station coordinates", "Capsule coordinates"])
        for person, place in itertools.product(options, repeat=2):
            response = check((person, 1), (place, 1))
            if person == "Sol" and place == "Station coordinates":
                self.assertIsNone(response)
            else:
                self.assertIn("seat" if person != "Sol" else "Where", response)
        self.assertFalse(any("effect" in script(r).get("audio", {}) for r in before))
        launch, = (r for r in after if script(r).get("audio", {}).get("effect") == "beacon.mp3")
        self.assertIn("Sol's name and the station's coordinates", launch["name"])
        self.assertTrue(launch["image"].endswith("/launch.webp"))
        self.assertNotIn(launch["image"], json.dumps(before))
        self.assertIn("Fifty minutes", after[-1]["name"])
        self.assertIn("Sol, we see you", lines("s05", 6)[0]["name"])

    def test_lin_can_express_hope_without_being_given_the_grammar(self):
        rows = lines("et", 6)
        prompt, = (r for r in rows if r["dialogType"] == "Write")
        step = script(prompt)
        self.assertNotIn("words", step)
        self.assertIn("can't promise", prompt["name"])
        self.assertNotRegex(prompt["name"].lower(), r"\b(if|might|may|could)\b")
        for t in prompt["translates"]:
            self.assertNotRegex(t["name"], r"\b(if|wait|might)\b")
        retry = rows[rows.index(prompt) + 1]
        self.assertIn("If we wait", retry["name"])
        self.assertEqual(retry["actor"], "Ravi")
        self.assertEqual(step["mistakes"]["hintAfter"], 2)
        self.assertEqual(step["mistakes"]["hint"], "✓ If we wait, Mom might remember me tomorrow.")
        answers = accepted(prompt)
        for phrase in answers:
            self.assertRegex(phrase, r"\bif (?:we wait|you wait|we leave the key alone|we (?:don't|do not) turn the key)\b")
            self.assertRegex(phrase, r"\b(remember|recognize)\b")
            self.assertRegex(phrase, r"\b(might|may|could|maybe|hope)\b")
            self.assertRegex(phrase, r"\b(tomorrow|next day|next morning)\b")
        self.assertNotIn(answer_key("If we wait, Mom will remember me tomorrow."), answers)
        self.assertNotIn(answer_key("If we wait, Mom might remember me."), answers)

    def test_independent_prompts_preserve_intent_and_required_words(self):
        for folder, module, n, actor, words, valid, invalid, outcome in [
            ("et", "g_end_of_time", 6, "Lin", "",
             ["If we wait, Mom might remember who I am tomorrow.",
              "If we wait, Mom may remember my name tomorrow.",
              "Mom could remember me tomorrow if we wait.",
              "If we wait, I hope Mom will remember me tomorrow.",
              "If we wait, she might recognize me tomorrow.",
              "Maybe she will remember me tomorrow if we wait.",
              "Mom might remember my name tomorrow if we wait."],
             "If we wait, Mom might forget me tomorrow.", "keep you safe"),
            ("s02", "g_table_for_six", 5, "Pip", "more light",
             ["Would you mind bringing me some more light?", "Could I get a little bit more light?"],
             "Could I have some more salad?", "Keep pedaling"),
            ("s05", "g_one_seat_to_earth", 6, "Bea", "but",
             ["Going around the station would take five minutes longer, but it would be safer.",
              "The detour will take longer, but it's safer."],
             "Going around is safer but takes longer.", "ship swings around"),
        ]:
            with self.subTest(story=folder):
                audit.check_story(module)
                rows = lines(folder, n)
                mode = "Talk" if folder == "s05" else "Write"
                prompt, = (r for r in rows if r["dialogType"] == mode)
                self.assertEqual(prompt["replyActor"], actor)
                self.assertNotIn("condition", script(prompt))
                answers = accepted(prompt) if mode == "Talk" else writing(folder, n)
                self.assertEqual(answers, accepted(prompt))
                self.assertEqual(len(answers), len(prompt["actions"]))
                for key in words.split():
                    self.assertTrue(all(key in t["name"] for t in prompt["translates"]))
                    self.assertTrue(all(key in phrase.split() for phrase in answers))
                for phrase in valid:
                    self.assertIn(answer_key(phrase), answers)
                self.assertNotIn(answer_key(invalid), answers)
                model, = script(prompt)["results"]["words"]
                self.assertTrue(any(all(a[k] == model[k] for k in ("name", "translates"))
                                    for a in prompt["actions"]))
                self.assertEqual(script(rows[rows.index(prompt) + 1])["id"], script(prompt)["onMiss"])
                response = after_reply(rows, prompt)
                if mode == "Talk":
                    self.assertEqual(response["dialogType"], "Write")  # On skip only
                    self.assertEqual(script(prompt)["next"], script(response)["id"])
                    self.assertEqual(accepted(response), answers)
                    self.assertNotIn(model["name"], response["name"])
                    target, = {script(a)["next"] for a in prompt["actions"]}
                    response, = (row for row in rows if script(row).get("id") == target)
                self.assertIn(outcome, response["name"])


class SignalStories(unittest.TestCase):
    def challenge(self, folder, key, kind):
        rows = lines(folder, 6)
        prompt, = (r for r in rows if "puzzle" in script(r))
        step = script(prompt)
        puzzle = step["puzzle"]
        self.assertEqual(puzzle["kind"], kind)
        self.assertNotIn("replyActor", prompt)
        self.assertEqual(step["mistakes"]["hint"], puzzle["hint"])
        self.assertEqual(step["mistakes"]["hintAfter"], 2)
        retry = rows[rows.index(prompt) + 1]
        self.assertEqual(script(retry)["id"], step["onMiss"])
        self.assertFalse(retry["actions"])
        ui = audit.read(f"module/{key}.json")["storyTranslations"]
        self.assertEqual(ui[puzzle["hint"]].keys(), audit.LANGS)
        return puzzle, ui, retry, after_reply(rows, prompt)

    def test_relay_timing_and_blinding_precede_the_result(self):
        puzzle, ui, retry, success = self.challenge("le", "g_last_experiment", "deduction")
        steps = puzzle["steps"]
        self.assertEqual(len(steps), 2)
        self.assertEqual(puzzle["demo"], [s["answer"] for s in steps])
        for step, verb in zip(steps, ["Vary", "Block out"], strict=True):
            self.assertEqual(len(step["options"]), 2)
            self.assertIn(verb, step["options"][step["answer"]])
            for key in [step["clue"], *step["options"]]:
                self.assertEqual(ui[key].keys(), audit.LANGS)
        self.assertIn("see a pulse", retry["name"])
        self.assertIn("earmuffs", success["name"])
        self.assertTrue(success["image"].endswith("/trial.webp"))
        self.assertNotIn(success["image"], json.dumps([scene("le", 6)["bg"], retry]))
        rows = lines("le", 6)
        compare, = (r for r in rows if "notebooks" in r["name"])
        self.assertGreater(rows.index(compare), rows.index(success))
        trial, = (r for r in rows if "quick succession" in r["name"])
        self.assertLess(rows.index(success), rows.index(trial))
        self.assertLess(rows.index(trial), rows.index(compare))
        self.assertEqual(script(trial)["audio"]["effect"], "trials.mp3")
        before = lines("le", 8)
        prompt, = (r for r in before if r["dialogType"] == "Write")
        self.assertIn("buzz.mp3", [script(r).get("audio", {}).get("effect")
                                   for r in before[:before.index(prompt)]])
        outcome = after_reply(before, prompt)
        self.assertEqual(script(outcome)["audio"]["effect"], "test.mp3")
        self.assertIn("keeps buzzing", outcome["name"])

    def test_both_mirrors_must_aim_the_reply_at_the_visitors(self):
        p, _, retry, success = self.challenge("s04", "g_we_come_in_peace", "mirrors")
        width, height = p["width"], p["height"]
        self.assertEqual(len(p["tiles"]), width * height)
        mirrors = [i for i, tile in enumerate(p["tiles"]) if tile]
        self.assertEqual(len(mirrors), 2)
        self.assertCountEqual(p["demo"], mirrors)
        self.assertNotIn(p["start"], mirrors)
        self.assertNotIn(p["end"], mirrors)

        def hits(moves):
            # As in MachineBoard, directions are N, E, S, W in clockwise order.
            tiles = p["tiles"].copy()
            for i in moves:
                self.assertIn(tiles[i], (1, 2))
                tiles[i] = 3 - tiles[i]
            pos, direction = p["start"], p["dir"]
            seen = set()
            while (pos, direction) not in seen:
                seen.add((pos, direction))
                dx, dy = [(0, -1), (1, 0), (0, 1), (-1, 0)][direction]
                x, y = pos % width + dx, pos // width + dy
                if not (0 <= x < width and 0 <= y < height):
                    return False
                pos = y * width + x
                if pos in p.get("walls", []):
                    return False
                if pos == p["end"]:
                    return True
                direction ^= [0, 1, 3][tiles[pos]]
            return False

        for length in range(3):
            for moves in itertools.permutations(mirrors, length):
                self.assertEqual(hits(moves), length == 2)
        self.assertIn("missing their ship", retry["name"])
        rows = lines("s04", 6)
        self.assertEqual(script(rows[0])["audio"]["effect"], "signal.mp3")
        self.assertEqual(script(success)["audio"]["effect"], "reply.mp3")
        self.assertIn("nine flashes", success["name"])
        self.assertIn("first word", rows[-1]["name"])
        self.assertLess(rows.index(next(r for r in rows if r["dialogType"] == "Write")),
                        rows.index(retry) - 1)

    def test_predictions_and_guesses_allow_natural_variants(self):
        for folder, chapter, examples, counterexample in [
            ("le", 8, ["If the student turns off the orange radio, the buzz should stop.",
                       "The buzzing should disappear if we switch the orange radio off."],
             "If we turn off the purple radio, the buzz should stop."),
            ("s04", 6, ["They might be thanking the crew for their help.",
                        "They may be thanking the rescue crew.",
                        "It looks like they're thanking us."],
             "They are thanking the crew."),
            ("s05", 6, ["Going around takes longer, but is safer."],
             "Going around is faster, but it's safer."),
        ]:
            if folder == "s05":
                call, = (r for r in lines(folder, chapter) if r["dialogType"] == "Talk")
                answers = accepted(call)
            else:
                answers = writing(folder, chapter)
            for phrase in examples:
                self.assertIn(answer_key(phrase), answers)
            self.assertNotIn(answer_key(counterexample), answers)

    def test_more_changes_the_order_before_the_birthday_meal(self):
        rows = lines("s02", 1)
        order, = (r for r in rows if r["actions"])
        self.assertEqual(accepted(order), {answer_key("Five salads, coming right up!")})
        self.assertTrue(any("more salads" in a["name"] for a in order["actions"]))
        self.assertIn("first five", rows[rows.index(order) + 1]["name"])
        self.assertEqual(after_reply(rows, order)["name"], "And for you?")


if __name__ == "__main__":
    unittest.main()
