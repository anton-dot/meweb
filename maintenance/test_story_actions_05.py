"""Specific clues, route continuity and transfer tasks in the fifth group."""
import itertools
import json
import unittest

import check_story_translations as audit
from story_actions import sequence
from test_story_actions import accepted, lines, scene, script, writing
from test_story_genres import after_reply, answer_key


class StudioDeliveryAndBakery(unittest.TestCase):
    def test_recognition_then_assembly_then_a_new_message(self):
        # The player changes the meaning as well as the words between tasks.
        for folder, actor, assembly, final, first, built, new, wrong in [
            ("s11", "Mae", 3, 6,
             "The rest could still be live.", 'If you\'re live, say "apple pie."',
             "Are we live right now?", "Were we live?"),
            ("s12", "Ray", 4, 5,
             "You can record me for your notes only.", "You can look at it, but you can't copy it.",
             "I'm withdrawing my consent for you to record me.", "I withdraw my consent."),
            ("s13", "Liv", 3, 5,
             "Ash could block the roads. Let's leave before it starts falling.",
             "Those jars could fall. Let's go outside.",
             "The whole roof could come down. Let us stay here.",
             "The roof could collapse. Let's go back."),
        ]:
            with self.subTest(folder=folder):
                early, = (r for r in lines(folder, 2) if r["actions"])
                middle, = (r for r in lines(folder, assembly) if "words" in script(r))
                prompt, = (r for r in lines(folder, final) if r["dialogType"] == "Write")
                self.assertEqual([r["replyActor"] for r in (early, middle, prompt)], [actor] * 3)
                self.assertEqual(accepted(early), {answer_key(first)})
                self.assertEqual(" ".join(script(middle)["words"]), built)
                answers = accepted(prompt)
                self.assertIn(answer_key(new), answers)
                self.assertNotIn(answer_key(wrong), answers)
                self.assertTrue(answers.isdisjoint(accepted(early) | accepted(middle)))

    def test_tuning_the_studio_precedes_the_live_challenge(self):
        rows = lines("s11", 3)
        dial, = (r for r in rows if "puzzle" in script(r))
        step = script(dial)
        self.assertEqual(step["puzzle"]["kind"], "lock")
        self.assertEqual(step["puzzle"]["code"], str(246 + 1))
        self.assertIn("one channel up", dial["name"])
        for text in [dial["name"], *(t["name"] for t in dial["translates"])]:
            self.assertIn("246", text)
            self.assertNotIn(step["puzzle"]["code"], text)
        self.assertEqual(step["mistakes"]["hintAfter"], 2)
        self.assertEqual(step["mistakes"]["hint"], step["puzzle"]["hint"])
        self.assertEqual(script(rows[rows.index(dial) + 1])["id"], step["onMiss"])
        connected = after_reply(rows, dial)
        self.assertEqual(script(connected)["audio"]["effect"], "radio.mp3")
        challenge, = (r for r in rows if "words" in script(r))
        self.assertLess(rows.index(connected), rows.index(challenge))
        self.assertIn("apple pie", after_reply(rows, challenge)["name"].lower())
        ending = scene("s11", 6)
        rows = ending["items"]
        question, = (r for r in rows if r["dialogType"] == "Write")
        countdown = after_reply(rows, question)
        self.assertEqual(countdown["actor"], "Producer")
        broadcast, = (r for r in rows if script(r).get("audio", {}).get("effect") == "throat.mp3")
        self.assertLess(rows.index(countdown), rows.index(broadcast))
        self.assertNotIn(broadcast["image"], json.dumps(
            [ending["bg"], ending["actors"], rows[:rows.index(broadcast)]]))

    def test_log_requires_both_time_and_privacy_before_consent_is_withdrawn(self):
        rows = lines("s12", 4)
        rule, = (r for r in rows if "words" in script(r))
        log, = (r for r in rows if "puzzle" in script(r))
        self.assertLess(rows.index(after_reply(rows, rule)), rows.index(log))
        step = script(log)
        p = step["puzzle"]
        self.assertEqual(p["kind"], "identify")
        self.assertIn("promise", p["guide"]["name"])
        self.assertNotIn("2:15", p["guide"]["name"])
        self.assertIn("2:15", step["mistakes"]["hint"])
        self.assertIn("address", step["mistakes"]["hint"])
        labels = audit.read("module/g_identity_for_sale.json")["storyTranslations"]
        names = [entry["name"] for entry in p["entries"]]
        self.assertCountEqual(names, ["2:15 PM — Distance and address",
                                      "2:50 PM — Distance only", "2:15 PM — Distance only"])
        for order in itertools.permutations(names):
            right, = (s for s in order if s.startswith("2:15 PM") and s.endswith("Distance only"))
            self.assertEqual(p["answer"], right)
        for locale in audit.LANGS:
            for name in names:
                self.assertIn(name.split(" — ")[0], labels[name][locale])
            self.assertEqual(len({labels[n][locale] for n in names}), 3)
        self.assertEqual(script(rows[rows.index(log) + 1])["id"], step["onMiss"])
        result = after_reply(rows, log)
        self.assertIn("six miles", result["name"])
        self.assertNotIn(result["image"], json.dumps(rows[:rows.index(log)]))
        intro = lines("s12", 2)
        permission, = (r for r in intro if r["actions"])
        self.assertIn("red dot", " ".join(r["name"] for r in intro[intro.index(permission) + 1:]))
        meeting = lines("s12", 5)
        revoke, = (r for r in meeting if r["dialogType"] == "Write")
        stop = after_reply(meeting, revoke)
        self.assertIn("timer stops", stop["name"])
        self.assertEqual(script(stop)["audio"]["effect"], "stop.mp3")

    def test_marcus_remembers_one_job_and_the_warning_is_always_needed(self):
        bakery = lines("s13", 4)
        task, = (r for r in bakery if r["actions"])
        self.assertEqual(task["replyActor"], "Liv")
        labels = {script(r)["id"]: r for r in bakery if "id" in script(r)}
        states = [{}]  # Player reached the gate before the neighbor was added.
        for option in task["actions"]:
            self.assertTrue(option["isCorrect"])
            self.assertFalse(option["countsAsAnswer"])
            self.assertEqual(option["score"], 0)
            saved = json.loads(json.dumps(script(option)["set"]))
            states.append(saved)
            job = saved["s13Neighbor"]
            self.assertEqual(script(option)["next"], job)
            self.assertIn(job, option["name"])
            response = labels[job]
            self.assertEqual(response["actor"], "Daughter")
            self.assertEqual(script(response)["next"], "roll")
            self.assertLess(bakery.index(response), bakery.index(labels["roll"]))
        self.assertCountEqual([s.get("s13Neighbor") for s in states], [None, "bread", "cart"])
        self.assertEqual(script(labels["roll"])["audio"]["effect"], "cart.mp3")
        for saved in states:
            with self.subTest(restored=saved):
                def visible(row):
                    rule = script(row).get("condition")
                    if not rule:
                        return True
                    self.assertEqual(rule["operator"], "==")
                    return saved.get(rule["variable"]) == rule["value"]

                gate = list(filter(visible, lines("s13", 5)))
                safe = list(filter(visible, lines("s13", 6)))
                warning, = (r for r in gate if r["dialogType"] == "Write")
                self.assertIn("stay", after_reply(gate, warning)["name"])
                before = " ".join(r["name"] for r in gate[:gate.index(warning)])
                self.assertIn("tiles", before)
                self.assertIn("clay horse", before)
                ending = " ".join(r["name"] for r in safe)
                self.assertIn("ear", ending)
                for job, at_gate, later in [("bread", "loaf", "crumb"),
                                            ("cart", "pushes", "squeaking")]:
                    selected = saved.get("s13Neighbor") == job
                    self.assertEqual(at_gate in before, selected)
                    self.assertEqual(later in ending, selected)


class LilyAndSchool(unittest.TestCase):
    def test_actions_follow_the_clues(self):
        for key, order in [("g_after_the_signal", "choice lock words supplies talk write"),
                           ("g_identity_for_sale", "choice words identify write"),
                           ("g_one_day_in_pompeii", "choice changes words decision write"),
                           ("g_the_empty_tomb", "choice words search write"),
                           ("g_below_zero", "choice words overlay write")]:
            self.assertEqual(list(sequence(key)), order.split())

    def test_the_cut_is_a_clue_before_the_report(self):
        room = scene("s14", 4)
        rows = room["items"]
        search, = (r for r in rows if "search" in script(r))
        self.assertNotIn("replyActor", search)
        step = script(search)
        board = step["search"]
        self.assertEqual((board["width"], board["height"]), (960, 640))
        self.assertNotIn(board["image"], json.dumps(rows[:rows.index(search)]))
        self.assertNotEqual(room["bg"], rows[1]["image"])
        self.assertEqual(rows[0]["optionalEffects"][0]["type"], "darken")
        self.assertEqual(rows[1]["optionalEffects"][0]["type"], "sunbeams")
        self.assertEqual(rows[2]["optionalEffects"], [])
        self.assertEqual(board["targets"], ["cut"])
        spots = board["spots"]
        # Each tap reaches exactly one spot, even on a boundary or bare stone.
        self.assertEqual(sum(s["w"] * s["h"] for s in spots), 960 * 640)
        for s in spots:
            for axis, size, limit in [("x", "w", 960), ("y", "h", 640)]:
                self.assertTrue(0 <= s[axis] < s[axis] + s[size] <= limit)
        for a, b in itertools.combinations(spots, 2):
            self.assertTrue(any(a[c] + a[n] <= b[c] or b[c] + b[n] <= a[c]
                                for c, n in [("x", "w"), ("y", "h")]))

        def hit(x, y):
            spot, = (s for s in spots if s["x"] <= x < s["x"] + s["w"]
                     and s["y"] <= y < s["y"] + s["h"])
            return spot["id"]

        for x, y in [(778, 375), (795, 388), (812, 404)]:
            self.assertEqual(hit(x, y), "cut")
        self.assertEqual(step["onMiss"][hit(220, 235)], "bloom")
        for x, y in [(217, 564), (503, 241), (180, 56), (600, 510)]:
            self.assertNotIn(hit(x, y), board["targets"])
            self.assertEqual(step["onMiss"].get(hit(x, y), step["onMiss"]["*"]), "root")
        start = rows.index(search) + 1
        cues = [script(r)["id"] for r in rows[start:start + 2]]
        self.assertCountEqual(cues, step["onMiss"].values())
        self.assertIn("clean cut", rows[start + 2]["name"])
        self.assertEqual(rows[start + 2]["image"], board["image"])
        self.assertEqual(script(rows[start + 3])["audio"]["effect"], "stone.mp3")
        self.assertFalse(any(r["actions"] for r in lines("s14", 5)))
        report = lines("s14", 6)
        self.assertIn("my turn to visit", report[-1]["name"])
        self.assertEqual(report[3]["replyActor"], "Tom")
        self.assertIn(answer_key("This room might have been a memorial."), writing("s14", 6))
        self.assertNotIn(answer_key("This room was a memorial."), writing("s14", 6))

    def test_chart_lines_up_with_the_sonar_and_the_camera_waits_for_tao(self):
        maps = lines("s15", 5)
        task, = (r for r in maps if "puzzle" in script(r))
        step = script(task)
        self.assertNotIn("replyActor", task)
        p = step["puzzle"]
        self.assertEqual(p["kind"], "overlay")
        self.assertEqual(p["aspect"], 900 / 600)
        self.assertEqual([p["first"], p["second"]],
                         ["/story/s15/img/sonar.webp", "/story/s15/img/valley.webp"])
        self.assertEqual(step["mistakes"]["hint"], p["hint"])
        self.assertIn("star", after_reply(maps, task)["name"])
        self.assertNotIn("star", task["name"])
        self.assertEqual(script(maps[maps.index(task) + 1])["id"], step["onMiss"])
        # Both the tower and the two bends are duplicated at this pixel offset.
        for x, y, sx, sy in [(332, 290, 440, 218), (187, 423, 295, 351), (207, 342, 315, 270)]:
            self.assertAlmostEqual(x + p["x"] * 900, sx)
            self.assertAlmostEqual(y + p["y"] * 600, sy)
        t = p["tolerance"]
        self.assertGreater(abs(p["x"]), t)
        self.assertGreater(abs(p["y"]), t)
        self.assertAlmostEqual(3 * t, p["x"])
        self.assertAlmostEqual(-3 * t, p["y"])
        final = scene("s15", 6)
        rows = final["items"]
        request, = (r for r in rows if r["dialogType"] == "Write")
        self.assertEqual(request["replyActor"], "Tao")
        for answer in ["Go down Main Street and hover over the school.",
                       "Could you follow the street and hover directly above Grandma's school?"]:
            self.assertIn(answer_key(answer), accepted(request))
        self.assertNotIn(answer_key("Follow the street and hover beside the school."), accepted(request))
        building = after_reply(rows, request)
        self.assertTrue(building["image"].endswith("/06.webp"))
        before = json.dumps([final["bg"], final["actors"], rows[:rows.index(building)]])
        self.assertNotIn(building["image"], before)
        self.assertNotIn("class.webp", json.dumps(rows[:-2]))
        self.assertEqual(script(rows[-2])["audio"]["effect"], "click.mp3")
        self.assertTrue(rows[-2]["image"].endswith("/class.webp"))
        self.assertEqual(rows[-2]["image"], rows[-1]["image"])
        self.assertIn("Perfect attendance", rows[-1]["name"])

    def test_chapter_previews_do_not_reveal_the_next_illustration(self):
        for key, hidden in [
            ("g_after_the_signal", {"bg/02", "bg/06"}),
            ("g_identity_for_sale", {"bg/04", "bg/log"}),
            ("g_one_day_in_pompeii", {"bg/horse"}),
            ("g_the_empty_tomb", {"bg/04", "img/shaft"}),
            ("g_below_zero", {"bg/06", "bg/class"}),
        ]:
            module = audit.read(f"module/{key}.json")
            folder = module["dpath"]
            reveals = {f"/story/{folder}/{n}.webp" for n in hidden}
            shown = set()
            for i, chapter in enumerate(module["storyChapters"], 1):
                data = scene(folder, i)
                self.assertEqual(chapter["bgimg"], data["bg"])
                self.assertNotIn(chapter["bgimg"], reveals)
                shown.update(r.get("image") for r in data["items"])
            self.assertLessEqual(reveals, shown)
