"""Check scene regrouping against the old map, separately from the legacy 3D campaign."""
from collections import Counter
import unittest

import check_story_translations as audit


# Rows are old activities in order. Values are one-based *new* episode numbers.
# Two old activities span two new episodes. Re-enter at the earlier one so
# resuming never assumes the learner has already seen a clue or made a choice.
EARLIEST = (
    (1,),
    (1, 1, 1, 2, 2, 4, 4, 4, 5, 5, 5),
    (1, 1, 1, 2, 2, 3, 3, 3, 4, 4),
    (1, 1, 1, 2, 2, 3, 3, 3),
    (1, 1, 2, 2, 3, 4, 4),
    (1, 1, 1, 2, 2, 2, 3, 4, 4),
    (1, 1, 2, 2, 3, 4, 4, 5, 5),
    (1, 1, 1, 2, 2, 2, 3, 3),
    (1, 1, 2, 2, 3, 3),
    (1, 2, 3, 4, 5, 6),
)


def dialog(path):
    return audit.read(f"story/oz1/dlg/{path}.json")


def notes(lines):
    return {r["story"]["journal"]["id"] for r in lines if "journal" in r.get("story", {})}


def decisions(lines):
    return Counter((name, value) for r in lines for a in r["actions"]
                   for name, value in a.get("story", {}).get("set", {}).items())


class OzEdition(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.chapters = audit.read("module/g_oz_a2.json")["storyChapters"]
        cls.episodes = [[dialog(a["rUrl"])["items"] for a in c["activities"]] for c in cls.chapters]

    def test_old_entry_points_still_exist_and_match_story_order(self):
        self.assertEqual(sum(map(len, EARLIEST)), 75)
        visited = 0
        for n, (positions, episodes) in enumerate(zip(EARLIEST, self.episodes, strict=True), 1):
            self.assertEqual(max(positions), len(episodes))
            self.assertEqual(sorted(positions), list(positions))
            # Anchor an earlier save by dialogue shared with its new episode.
            # The old 2.5 and 9.4 each have material in the following one too.
            for j, k in enumerate(positions, 1):
                with self.subTest(chapter=n, old=j, new=k):
                    old = dialog(f"loc{n}/echo-{j:02}")["items"]
                    last = k + int((n, j) in ((2, 5), (9, 4)))
                    span = episodes[k - 1:last]
                    for rows in span:
                        self.assertTrue({r["name"] for r in old} & {r["name"] for r in rows})
                    combined = [r for rows in span for r in rows]
                    self.assertTrue(notes(old) <= notes(combined))
                    self.assertTrue(decisions(old) <= decisions(combined))
                    for r in old:
                        if r["dialogType"] in ("Talk", "Write"):
                            updated, = (row for row in combined if row["name"] == r["name"])
                            for version in (r, updated):
                                self.assertEqual(version["dialogType"], r["dialogType"])
                                self.assertEqual(version["replyActor"], "Lexi")
                            # All original answers, localizations, scores and results must survive.
                            original = [a for a in r["actions"] if a["isCorrect"]]
                            current = [a for a in updated["actions"] if a["isCorrect"]]
                            self.assertEqual(original, current[:len(original)])
                            extras = {(9, 1): 4, (10, 3): 2, (10, 6): 64 if r["name"].startswith("Mia may see") else 0}
                            self.assertEqual(len(current) - len(original), extras.get((n, k), 0))
                    visited += 1
        self.assertEqual(visited, 75)

    def test_headset_request_accepts_see_and_retains_the_if_correction(self):
        row, = (r for r in self.episodes[9][5] if r["name"].startswith("Mia may see"))
        by_name = {a["name"]: a for a in row["actions"]}
        for phrase in ("Please call me if you see it.", "Can you call me if you see the headset?"):
            answer = by_name[phrase]
            self.assertTrue(answer["isCorrect"])
            word, = answer["story"]["results"]["words"]
            self.assertEqual(word["name"], phrase)
            for obj in (answer, word):
                self.assertEqual({t["lang"] for t in obj["translates"]}, audit.REQUIRED)
        self.assertFalse(by_name["If you will find it, call me."]["isCorrect"])

    def test_punch_lines_and_payoffs_do_not_require_another_launch(self):
        for chapter, number, setup, payoff in (
            (2, 1, "Something under Lexi", "I can hear your wings."),
            (3, 3, "Green. On the right.", "The gate opens."),
            (4, 3, "Open the door", "Can I breathe now?"),
            (5, 4, "Buzz lands on the page.", "…go home with Lexi."),
            (6, 2, "Mia taps on the wall.", "Lexi taps once."),
            (7, 5, "Ask the Bug", "It fell into the Null Zone."),
            (8, 2, "Leon squeezes her hand.", "…until someone answers from outside."),
            (9, 3, "But how will I know", "Tyne pushes the doors apart"),
        ):
            rows = self.episodes[chapter-1][number-1]
            start, end = [next(i for i, r in enumerate(rows) if r["name"].startswith(s))
                          for s in (setup, payoff)]
            self.assertLess(start, end)
            if chapter == 8:
                self.assertEqual(end, start + 1)
                self.assertFalse(any(r.get("story", {}).get("audio", {}).get("music")
                                     for r in rows[:end+1]))

    def test_voices_and_symbols_survive_the_change_of_scene(self):
        self.assertTrue(any("strip of paper" in r["name"] for r in self.episodes[4][2]))
        self.assertTrue(any("strip of paper" in r["name"] for r in self.episodes[8][1]))
        gate = self.episodes[2][2]
        prompt = next(i for i, r in enumerate(gate) if "words" in r.get("story", {}))
        clues = [r for r in gate[:prompt] if "green" in r["name"].lower()]
        self.assertEqual([r["actor"] for r in clues], ["Tyne"])
        self.assertTrue(any(r["actor"] == "Buzz" for r in gate[gate.index(clues[0])+1:prompt]))
        self.assertNotIn("Three seconds of silence.", [r["name"] for r in self.episodes[4][1]])
        self.assertFalse(any("All in a row." in r["name"] for r in self.episodes[5][1]))

    def test_mia_finishes_the_message_in_person_in_every_locale(self):
        call, = (r for r in self.episodes[0][0] if r.get("story", {}).get("listen") == "call")
        ending, = (r for r in self.episodes[6][3] if r["name"] == "…the classroom.")
        reunion = self.episodes[9][4]
        response = next(k for k, r in enumerate(reunion) if r["name"].startswith("…the classroom!"))
        question, answer = reunion[response-1:response+1]
        self.assertEqual((question["actor"], answer["actor"]), ("Lexi", "Sister"))
        # The two alternate reactions and the sisters' conversation share the same shot.
        for line in reunion[response+2:-1]:
            self.assertEqual(line.get("bg"), reunion[response+2]["bg"])
        self.assertTrue(reunion[response+2]["bg"].endswith("/10_reunion.webp"))

        def variants(row):
            return {"en": row["name"], **{t["lang"]: t["name"] for t in row["translates"]}}

        first, last = variants(call), variants(ending)
        lexi, mia = variants(question), variants(answer)
        self.assertEqual(len(first), 13)
        for lang, fragment in first.items():
            with self.subTest(lang=lang):
                self.assertIn(fragment, lexi[lang])
                self.assertIn(last[lang].strip("…。.।"), mia[lang])

    def test_leon_keeps_his_promise_before_optional_practice(self):
        self.assertTrue(any(r["actor"] == "Leon" and "Even if the door's open." in r["name"]
                            for r in self.episodes[9][1]))
        school = self.episodes[9][5]
        pos = next(i for i, r in enumerate(school) if r.get("meta") == "practiceMenu")
        self.assertEqual(school[pos]["actions"][0]["story"]["next"], "@end")
        door, knock, teacher = school[pos-1:pos+2]
        self.assertEqual(knock["name"], "A big paw knocks anyway.")
        self.assertEqual(knock["actions"][1]["name"], "Help Eli")
        self.assertIn("At ten the next morning", door["name"])
        self.assertEqual(door["story"]["stage"], [])
        self.assertEqual(door["bg"], dialog("loc10/pause-01")["bg"])
        self.assertEqual(knock["bg"], door["bg"])
        self.assertEqual(knock["story"]["audio"]["effect"], "one.mp3")
        self.assertEqual(teacher["actor"], "Teacher")
        self.assertEqual(teacher["bg"], dialog("loc10/pause-06")["bg"])

    def test_extra_answers_preserve_the_meaning_and_score(self):
        for part, expected in (
            ((9, 1), ("When Mia answers from outside.",
                      "He can leave when Mia answers from outside.",
                      "Until Mia answers from outside.",
                      "When Mia answers from outside OZ.")),
            ((10, 3), ("If you hear a tap, turn it blue.", "When you hear a tap, turn it blue.")),
        ):
            chapter, episode = part
            prompt, = (r for r in self.episodes[chapter-1][episode-1] if r['actions'])
            for reply in expected:
                ans, = (a for a in prompt["actions"] if a["name"] == reply)
                self.assertTrue(ans["isCorrect"])
                self.assertEqual(ans["score"], 1)
                self.assertEqual(len(ans["translates"]), 12)
                self.assertEqual(ans["story"]["results"]["words"][0]["translates"], ans["translates"])
                self.assertEqual("grammar" in ans["story"]["results"], reply.startswith("If "))
                if chapter == 9:
                    self.assertEqual(ans["story"]["next"], "heardRule")

    def test_seat_request_and_pilot_story_carry_over_in_translation(self):
        def localized(chapter, episode, text):
            line, = (r for r in self.episodes[chapter-1][episode-1] if r["name"] == text)
            return {v["lang"]: v["name"] for v in line["translates"]}

        self.assertEqual(localized(6, 3, "A little closer."), localized(10, 6, "A little closer."))
        question = localized(2, 4, 'Our teacher asked me what I wanted to be. Mia said, “A pilot.”')
        for lang, answer in localized(10, 5, "A pilot.").items():
            with self.subTest(language=lang):
                self.assertIn(answer.rstrip(".。।").casefold(), question[lang].casefold())
