"""Story routes, in-scene puzzles and independent replies in the fourth group."""
import itertools
import json
import unittest

import check_story_translations as audit
from test_story_actions import accepted, lines, scene, script, writing
from test_story_genres import after_reply, answer_key


class HarvestRanchesAndCrew(unittest.TestCase):
    def test_sky_choice_survives_the_shuttle_and_old_saves_still_allow_writing(self):
        cabin = scene("s06", 5)
        rows = cabin["items"]
        choice, = (r for r in rows if r["actions"])
        self.assertEqual(choice["replyActor"], "Oren")
        positions = {script(r)["id"]: i for i, r in enumerate(rows) if "id" in script(r)}
        states = [{}]  # Saved before a child could choose the chart or glass.
        for action in choice["actions"]:
            self.assertTrue(action["isCorrect"])
            self.assertFalse(action["countsAsAnswer"])
            self.assertEqual(action["score"], 0)
            branch = script(action)["next"]
            state = json.loads(json.dumps(script(action)["set"]))
            self.assertEqual(state, {"s06Sky": branch})
            states.append(state)
            self.assertIn(branch, action["name"])
            self.assertLess(rows.index(choice), positions[branch])
            reaction = rows[positions[branch]]
            self.assertIn("stars" if branch == "chart" else "sky", reaction["name"])
            self.assertEqual(script(reaction)["next"], "ownPage")
            self.assertLess(positions[branch], positions["ownPage"])

        self.assertCountEqual([s.get("s06Sky") for s in states], [None, "glass", "chart"])
        reveal, = (r for r in rows if script(r).get("audio", {}).get("effect") == "shutters.mp3")
        self.assertLess(positions["ownPage"], rows.index(reveal))
        self.assertNotIn(reveal["image"], json.dumps([cabin["bg"], cabin["actors"], rows[:rows.index(reveal)]]))
        ground = scene("s06", 6)
        for state in states:
            with self.subTest(saved=state):
                visible = []
                for row in ground["items"]:
                    rule = script(row).get("condition")
                    if rule:
                        self.assertEqual(rule["operator"], "==")
                        if state.get(rule["variable"]) != rule["value"]:
                            continue
                    visible.append(row)
                prompt, = (r for r in visible if r["dialogType"] == "Write")
                before = " ".join(r["name"] for r in visible[:visible.index(prompt)])
                self.assertEqual("constellation" in before, state.get("s06Sky") == "chart")
                self.assertEqual("bluer" in before, state.get("s06Sky") == "glass")
                self.assertIn("soil report", before)
                self.assertIn("signs his own name", after_reply(visible, prompt)["name"])
                self.assertIn("green shoot", visible[-1]["name"])
                self.assertNotIn(visible[-1]["image"], json.dumps([ground["bg"], ground["actors"], visible[:-1]]))

    def puzzle(self, folder, key, kind):
        rows = lines(folder, 4)
        task, = (r for r in rows if "puzzle" in script(r))
        self.assertNotIn("replyActor", task)
        step = script(task)
        p = step["puzzle"]
        self.assertEqual(p["kind"], kind)
        self.assertEqual(step["mistakes"]["hintAfter"], 2)
        self.assertEqual(step["mistakes"]["hint"], p["hint"])
        i = rows.index(task)
        retry = rows[i + 1]
        self.assertEqual(script(retry)["id"], step["onMiss"])
        self.assertFalse(retry["actions"])
        labels = audit.read(f"module/{key}.json")["storyTranslations"]
        keys = [p["hint"], *p.get("clues", []), *p.get("subjects", [])]
        if kind == "schedule":
            table, = p["tables"]
            keys += [table["name"], *(s + " · " + table["name"] for s in p["subjects"])]
            options = table["options"]
        else:
            options = p["options"]
        for label in keys + options:
            self.assertEqual(labels[label].keys(), audit.LANGS)
        for locale in audit.LANGS:
            self.assertEqual(len({labels[o][locale] for o in options}), len(options))
        return p, rows[:i], retry["name"], after_reply(rows, task)

    def test_two_dry_ditches_rule_out_theft_before_the_gate_opens(self):
        p, before, retry, result = self.puzzle("s09", "g_high_noon_in_dustwood", "elimination")
        self.assertIn("before it splits", before[-1]["name"])
        self.assertIn("dry", " ".join(p["clues"]))
        self.assertEqual(len(p["options"]), 3)
        self.assertIn("gate", p["options"][p["answer"]])
        self.assertEqual(len(p["demo"]), 2)
        for crossed in itertools.permutations(range(3), 2):
            # The player crosses out both false explanations, in either order.
            self.assertEqual(p["answer"] not in crossed, set(crossed) == set(p["demo"]))
        self.assertIn("boots", retry)
        self.assertIn("bank", result["name"])
        scene5 = scene("s09", 5)
        rows = scene5["items"]
        turn, = (r for r in rows if script(r).get("words"))
        self.assertEqual(turn["replyActor"], "Ned")
        self.assertIn("Ned pulls", after_reply(rows, turn)["name"])
        splash, = (r for r in rows if script(r).get("audio", {}).get("effect") == "gate.mp3")
        self.assertIn("three", splash["name"])
        self.assertNotIn(splash["image"], json.dumps([scene5["bg"], scene5["actors"], rows[:rows.index(splash)]]))
        self.assertIn("door", lines("s09", 6)[-1]["name"])

    def test_vacation_covers_eight_days_with_someone_always_on_board(self):
        p, before, retry, result = self.puzzle("s10", "g_the_pirates_contract", "schedule")
        self.assertIn("shore", before[-1]["name"])
        self.assertIn("watching", retry)
        self.assertIn("ink", result["name"])
        self.assertIn("Pearl", p["subjects"][0])
        self.assertEqual(len(p["subjects"]), 2)
        table, = p["tables"]
        self.assertEqual(p["demo"], table["answer"])
        self.assertEqual(table["options"], ["Days 1–4", "Days 3–6", "Days 5–8"])
        periods = [set(range(start, start + 4)) for start in (1, 3, 5)]
        for pair in itertools.permutations(range(len(periods)), 2):
            captain, crew = (periods[i] for i in pair)
            feasible = 1 in crew and not captain & crew and len(captain | crew) == 8
            self.assertEqual(feasible, list(pair) == table["answer"])
        signature, = (r for r in lines("s10", 4) if script(r).get("audio", {}).get("effect") == "pen.mp3")
        self.assertIn("clause seven", signature["name"])
        self.assertIn("eighth day", lines("s10", 5)[0]["name"])
        self.assertIn("Clause seven", " ".join(r["name"] for r in lines("s10", 6)))

    def test_free_replies_preserve_the_source_the_order_and_the_bargain(self):
        for folder, chapter, actor, required, valid, invalid in [
            ("s06", 6, "Oren", ["report", "wheat", "grow"],
             "Based on the soil report, wheat may grow well in this field.",
             "According to the report, wheat will grow here."),
            ("s09", 6, "Rosa", ["this week", "next week"],
             "How about we clear the gate this week and you clear it next week?",
             "You clear the gate this week and we'll take next week."),
            ("s10", 5, "Pearl", ["provided", "row", "wheel"],
             "I will row us back to the ship, provided you take over at the wheel.",
             "I'll take the wheel, provided you row."),
        ]:
            with self.subTest(folder=folder):
                rows = lines(folder, chapter)
                prompt, = (r for r in rows if r["dialogType"] == "Write")
                self.assertEqual(prompt["replyActor"], actor)
                answers = writing(folder, chapter)
                self.assertEqual(answers, accepted(prompt))
                self.assertEqual(len(answers), len(prompt["actions"]))
                self.assertIn(answer_key(valid), answers)
                self.assertNotIn(answer_key(invalid), answers)
                for phrase in required:
                    self.assertTrue(all(phrase in t["name"] for t in prompt["translates"]))
                    self.assertTrue(all(f" {phrase} " in f" {answer} " for answer in answers))
                cue = rows[rows.index(prompt) + 1]
                self.assertEqual(script(cue)["id"], script(prompt)["onMiss"])
                self.assertEqual(script(prompt)["mistakes"]["hintAfter"], 2)
                self.assertNotIn("condition", script(prompt))


class CamerasAndComplaints(unittest.TestCase):
    def test_find_the_missing_match_then_compare_the_recordings(self):
        charts = lines("s07", 4)
        task, = (r for r in charts if "search" in script(r))
        search = script(task)["search"]
        self.assertNotIn("replyActor", task)
        self.assertTrue((audit.ROOT / search["image"].lstrip("/")).is_file())
        self.assertEqual((search["width"], search["height"]), (960, 640))
        self.assertEqual(charts[charts.index(task) + 1]["story"]["id"], script(task)["onMiss"])
        report = after_reply(charts, task)
        self.assertEqual(report["replyActor"], "Noor")
        self.assertIn("except", script(report)["words"])
        spots = search["spots"]
        # Coordinates in the downscaled WebP. A tap on either adjacent white
        # star must miss even though the diamond gets a larger touch target.
        def hits(x, y):
            return [s["id"] for s in spots if s["x"] <= x < s["x"] + s["w"]
                    and s["y"] <= y < s["y"] + s["h"]]

        self.assertEqual(hits(624, 356), search["targets"])
        for point in ((567, 358), (685, 357), (0, 0), (959, 639)):
            self.assertTrue(hits(*point))
            self.assertTrue(set(hits(*point)).isdisjoint(search["targets"]))
        # Each part of the image has exactly one outcome, including boundaries.
        for x in {0, *(s["x"] for s in spots)}:
            for y in {0, *(s["y"] for s in spots)}:
                self.assertEqual(len(hits(x, y)), 1)
        ending = scene("s07", 6)
        rows = ending["items"]
        photo = rows[-1]
        self.assertNotIn(photo["image"], json.dumps([ending["bg"], ending["actors"], rows[:-1]]))
        self.assertIn("Mom", rows[-2]["name"])
        self.assertEqual(photo["optionalEffects"][0]["type"], "flash")
        for row in (lines("s07", 5)[-1], photo):
            self.assertEqual(script(row)["audio"]["effect"], "camera.mp3")

    def test_the_attachment_is_not_revealed_until_leo_sends_it(self):
        scene3 = scene("s08", 3)
        rows = scene3["items"]
        task, = (r for r in rows if "puzzle" in script(r))
        self.assertNotIn("replyActor", task)
        p = script(task)["puzzle"]
        self.assertEqual(p["kind"], "identify")
        self.assertEqual(script(rows[rows.index(task) + 1])["id"], script(task)["onMiss"])
        self.assertEqual(script(task)["mistakes"]["hintAfter"], 2)
        captions = audit.read("module/g_customer_support_universe.json")["storyTranslations"]
        names = [a["name"] for a in p["entries"]]
        self.assertEqual(len(set(names)), 3)
        for key in [*names, p["guide"]["name"], script(task)["mistakes"]["hint"]]:
            self.assertEqual(captions[key].keys(), audit.LANGS)
        for entry in p["entries"]:
            self.assertTrue((audit.ROOT / entry["image"].lstrip("/")).is_file())
        for order in itertools.permutations(p["entries"]):
            right, = (e["image"] for e in order if e["name"] == p["answer"])
            self.assertEqual(right, "/story/s08/bg/03.webp")
        self.assertNotIn(right, json.dumps([scene3["bg"], scene3["actors"], rows[:rows.index(task)]]))
        self.assertEqual(right, after_reply(rows, task)["image"])
        self.assertEqual(script(lines("s08", 5)[1])["audio"]["effect"], "coffee.mp3")

    def test_reports_keep_the_cause_open_and_requests_address_the_operator(self):
        for folder, role, examples, wrong in [
            ("s07", "Nura", ["We saw the same bright spot on both cameras.",
                             "I can see the bright spot on both cameras."],
             "Both cameras recorded a dying star."),
            ("s08", "Leo", ["Could you please reopen my support ticket?",
                            "Would you mind reopening my case?"],
             "May I reopen my case?"),
        ]:
            rows = lines(folder, 6)
            prompt, = (r for r in rows if r["dialogType"] == "Write")
            self.assertEqual(prompt["replyActor"], role)
            answers = accepted(prompt)
            self.assertEqual(len(answers), len(prompt["actions"]))
            self.assertNotIn(answer_key(wrong), answers)
            self.assertTrue(all(answer_key(t) in answers for t in examples))
            self.assertEqual(script(prompt)["mistakes"]["hintAfter"], 2)
            self.assertTrue(all(answer_key(r["name"]) not in answers for r in rows[:rows.index(prompt)]))
            if folder == "s08":
                # Asking Pax to act is different from asking permission to do it yourself.
                indirect = {t for t in answers if t.startswith(("may i ", "could i ", "can i "))}
                self.assertIn("could i have my case reopened", indirect)
                self.assertIn("can i get case 404 reopened", indirect)
                for text in indirect:
                    self.assertRegex(text, r"^(may|could|can) i (have|get) .+ reopened( please)?$")
                self.assertNotIn("could i reopen my case", answers)
            else:
                self.assertTrue(all({"both", "cameras", "spot"} <= set(t.split()) for t in answers))


if __name__ == "__main__":
    unittest.main()
