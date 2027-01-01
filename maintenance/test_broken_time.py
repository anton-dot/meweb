"""Content checks for Broken Time, including the route that skips practice."""
import re
import unittest

import check_story_translations as audit


def scene(name):
    return audit.read(f"story/bt/dlg/clock/{name}.json")["items"]


def prompt(lines, reaction):
    matches = [x for x in lines if x.get("story", {}).get("onMiss") == reaction]
    question, = matches
    return question


def solution(question):
    answer, = (a for a in question["actions"] if a["isCorrect"])
    return answer


class BrokenTime(unittest.TestCase):
    def test_locales_even_before_release(self):
        audit.check_story("g_time")

    def test_previous_key_does_not_identify_the_only_solution(self):
        for chapter in range(1, 13):
            with self.subTest(chapter=chapter):
                lines = scene(f"{chapter:02}-road")
                key = solution(prompt(lines, "timeKey"))["name"]
                pair = prompt(lines, "turnAgain")
                names = [answer["name"] for answer in pair["actions"]]
                self.assertEqual(len(set(names)), len(names))
                if chapter in (3, 7, 8, 12):
                    self.assertEqual(pair["dialogType"], "Write")
                    self.assertEqual(pair["replyActor"], "Rin")
                    self.assertGreater(len(names), 1)
                    self.assertTrue(all(a["isCorrect"] for a in pair["actions"]))
                    self.assertNotIn("___", pair["name"])
                    self.assertEqual(pair["story"]["mistakes"]["hintAfter"], 2)
                    word, = pair["story"]["results"]["words"]
                    self.assertIn(word["name"], names)
                    self.assertNotIn(word["name"], pair["name"])
                    expected = next(a for a in pair["actions"] if a["name"] == word["name"])
                    self.assertEqual(expected["translates"], word["translates"])
                    continue
                self.assertEqual(len(names), 2)
                # A phrase shared by both choices is fine, e.g. "at ten tonight".
                pattern = re.compile(r"(?<!\w)" + re.escape(key) + r"(?!\w)", re.I)
                self.assertNotEqual(sum(bool(pattern.search(s)) for s in names), 1,
                                    (key, names))
                word, = pair["story"]["results"]["words"]
                answer = solution(pair)
                self.assertEqual(word["name"], answer["name"])
                self.assertEqual(word["translates"], answer["translates"])

    def test_skipping_practice_preserves_both_independent_decisions(self):
        for chapter in (4, 8, 12):
            with self.subTest(chapter=chapter):
                lines = scene(f"{chapter:02}-voices")
                menu, = (x for x in lines if x.get("meta") == "practiceMenu")
                target, = (a["story"]["next"] for a in menu["actions"]
                           if "next" in a.get("story", {}))
                start, = (i for i, line in enumerate(lines)
                          if line.get("story", {}).get("id") == target)
                route = lines[start:]
                for reaction in ("checkAgain", "reportAgain"):
                    task = prompt(route, reaction)
                    self.assertEqual(len(task["actions"]), 2)
                    self.assertEqual(solution(task)["score"], 1)

    def test_bakery_questions_shift_the_reference_time(self):
        for chapter, auxiliary in ((4, "have"), (8, "had"), (12, "will")):
            with self.subTest(chapter=chapter):
                lines = scene(f"{chapter:02}-road")
                i, = (i for i, line in enumerate(lines)
                      if line.get("dialogType") == "Write" and "How long ___" in line["name"])
                fill, question, build, reply = lines[i:i + 4]
                self.assertEqual(solution(fill)["name"], auxiliary)
                self.assertNotIn(auxiliary, re.findall(r"[a-z]+", fill["name"].lower()))
                stem = fill["name"].split("Write one word.")[-1].strip()
                self.assertEqual(stem.replace("___", auxiliary), question["name"])
                if chapter == 4:
                    self.assertEqual(build["meta"], "sentenceCheck")
                    self.assertEqual(build["dialogType"], "Write")
                    self.assertNotIn("words", build["story"])
                    self.assertIn(reply["name"], [a["name"] for a in build["actions"]])
                else:
                    self.assertEqual(" ".join(build["story"]["words"]), reply["name"])
                    self.assertEqual(solution(build)["name"], reply["name"])
                for task, spoken in ((fill, question), (build, reply)):
                    grammar, = task["story"]["results"]["grammar"]
                    self.assertNotIn(grammar, task["name"])
                    word, = task["story"]["results"]["words"]
                    self.assertEqual(word["name"], spoken["name"])
                    self.assertEqual(word["translates"], spoken["translates"])
                    for prompt_tr, spoken_tr in zip(task["translates"], spoken["translates"]):
                        self.assertEqual(prompt_tr["lang"], spoken_tr["lang"])
                        self.assertNotIn(grammar, prompt_tr["name"])
                        if task.get("meta") == "sentenceCheck":
                            self.assertNotIn(spoken_tr["name"], prompt_tr["name"])
                        else:
                            self.assertIn(spoken_tr["name"], prompt_tr["name"])

    def test_practice_is_a_secondary_action_on_the_current_line(self):
        for chapter in range(1, 13):
            for suffix in (("road", "voices") if chapter % 4 == 0 else ("road",)):
                with self.subTest(chapter=chapter, suffix=suffix):
                    lines = scene(f"{chapter:02}-{suffix}")
                    entry, = (x for x in lines if x.get("meta") == "practiceMenu")
                    self.assertEqual(entry["story"]["id"], "practiceLink")
                    self.assertNotIn("Want to try the other wheels", entry["name"])
                    skip, practice = entry["actions"]
                    self.assertEqual(skip["story"]["next"],
                                     "@end" if suffix == "road" else "carryOn")
                    self.assertNotIn("story", practice)
                    for action in (skip, practice):
                        self.assertTrue(action["isCorrect"])
                        self.assertEqual(action["score"], 0)
                        self.assertFalse(action["countsAsAnswer"])
                    if suffix == "road":
                        self.assertIn("journal", entry["story"])
                        self.assertLess(lines.index(prompt(lines, "turnAgain")),
                                        lines.index(entry))
                        self.assertFalse(any(x.get("meta") == "tenseCheck"
                                             for x in lines[lines.index(entry) + 1:]))
        self.assertFalse(any(x["actions"] for x in scene("07-wheels")))
        self.assertFalse(any(x["actions"] for x in scene("13-4")))

    def test_full_sentences_on_both_routes_and_new_context_after_practice(self):
        required = set()
        optional = set()
        for chapter in range(1, 13):
            lines = scene(f"{chapter:02}-road")
            entry = next(i for i, x in enumerate(lines) if x.get("meta") == "practiceMenu")
            for i, x in enumerate(lines):
                if x.get("meta") == "sentenceCheck":
                    self.assertGreater(i, entry)
                    self.assertEqual(x["dialogType"], "Write")
                    self.assertEqual(x["replyActor"], "Rin")
                    self.assertTrue(all(a["isCorrect"] for a in x["actions"]))
                    model = i + 1
                    if chapter == 11:
                        self.assertEqual(x["story"]["onMiss"], lines[model]["story"]["id"])
                        self.assertIn("lens", lines[model]["name"])
                        self.assertEqual(x["story"]["mistakes"]["hintAfter"], 2)
                        model += 1
                    self.assertIn(lines[model]["name"], [a["name"] for a in x["actions"]])
                    optional.add(chapter)
                elif x.get("meta") == "tenseCheck" and x["dialogType"] == "Write":
                    required.add(chapter)
        self.assertEqual(required, {3, 7, 8, 12})
        self.assertEqual(optional, {1, 4, 5, 9, 11})
        for chapter in (4, 8, 12):
            lines = scene(f"{chapter:02}-voices")
            start = next(i for i, x in enumerate(lines)
                         if x.get("story", {}).get("id") == "carryOn")
            seen = {a["name"] for x in lines[:start] for a in x["actions"]}
            for x in lines[start:]:
                if x.get("meta") == "tenseCheck":
                    accepted = {a["name"] for a in x["actions"] if a["isCorrect"]}
                    self.assertFalse(seen.intersection(accepted))
        wind = prompt(scene("08-voices"), "anotherTry")
        self.assertIn("The wind was blowing through the trees at noon.",
                      [a["name"] for a in wind["actions"]])
        train = prompt(scene("12-voices"), "anotherTry")
        self.assertTrue(all("tunnel" in a["name"] for a in train["actions"]))

    def test_help_and_breakfast_do_not_count_as_solutions(self):
        for name in ("13-1", "13-2", "13-3"):
            with self.subTest(scene=name):
                lines = scene(name)
                bag, = (x for x in lines if any(
                    a.get("story", {}).get("use") for a in x["actions"]))
                help_action, = (a for a in bag["actions"]
                                if not a.get("story", {}).get("use"))
                self.assertTrue(help_action["isCorrect"])
                self.assertFalse(help_action["countsAsAnswer"])
                self.assertEqual(help_action["score"], 0)
                direct, = (a for a in bag["actions"]
                           if a["isCorrect"] and a.get("story", {}).get("use"))
                listed = solution(lines[lines.index(bag) + 1])
                self.assertEqual(direct["name"], listed["name"])
                self.assertEqual(direct["score"], listed["score"])
                self.assertEqual(direct["score"], 1)

        endings = [a for x in scene("13-3") for a in x["actions"]
                   if "owesBreakfast" in a.get("story", {}).get("set", {})]
        self.assertEqual({a["story"]["set"]["owesBreakfast"] for a in endings},
                         {True, False})
        for a in endings:
            self.assertTrue(a["isCorrect"])
            self.assertFalse(a["countsAsAnswer"])
            self.assertEqual(a["score"], 0)


if __name__ == "__main__":
    unittest.main()
