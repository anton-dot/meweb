"""Exercise Snow Queen story data, including both ways to handle the mittens."""
import itertools
import unittest
from collections import Counter

import check_story_translations as audit


def reactions(rows):
    """A reaction to a miss is not part of the successful route."""
    labels = set()
    for row in rows:
        for part in [row, *row["actions"]]:
            miss = part.get("story", {}).get("onMiss", {})
            labels.update([miss] if isinstance(miss, str) else miss.values())
    return labels


class SnowQueen(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        game = audit.read("module/g_sq.json")
        cls.chapters = [
            audit.read("story/sq/dlg/" + chapter["activities"][0]["rUrl"] + ".json")
            for chapter in game["storyChapters"]
        ]

    def test_routes(self):
        self.assertEqual(len(self.chapters), 12)
        for route in itertools.product((False, True), repeat=9):
            with self.subTest(route=route):
                self.walk(*route)

    def walk(self, skip_window, show, bring_kai, ask, skip_sleigh, driver, stay, skip_wait, use_bag):
        bag, journal, flags, lines = {}, set(), {}, []
        gifts, completed = [], set()
        for chapter, scene in enumerate(self.chapters, 1):
            rows = scene["items"]
            indexes = {r["story"]["id"]: i for i, r in enumerate(rows)
                       if "id" in r.get("story", {})}
            misses = reactions(rows)
            self.assertLessEqual(misses, indexes.keys())
            i = 0
            while i < len(rows):
                row = rows[i]
                state = row.get("story", {})
                if state.get("id") in misses:
                    i += 1
                    continue
                if "condition" in state:
                    test = state["condition"]
                    self.assertEqual(test["operator"], "==")
                    if flags[test["variable"]] != test["value"]:
                        i += 1
                        continue
                lines.append(row["name"])
                if "give" in state:
                    gift = state["give"]
                    key = gift["id"]
                    if key in bag:
                        self.assertIsNone(row["optionalCardEffects"]["collect"])
                    bag[key] = gift
                    gifts.append((chapter, key, gift["image"].split("/")[-1]))
                for entry in state.get("journal", []):
                    if "complete" in entry:
                        self.assertIn(entry["complete"], journal)
                        completed.add(entry["complete"])
                    else:
                        self.assertNotIn(entry["id"], journal)
                        journal.add(entry["id"])
                target = state.get("next")
                answers = [a for a in row["actions"] if a["isCorrect"]]
                skip = {1: skip_window, 8: skip_sleigh, 10: skip_wait}.get(chapter, False)
                if answers and not (row["dialogType"] == "Talk" and skip):
                    if row["dialogType"] == "Normal" and len(answers) > 1:
                        second = {5: bring_kai, 6: ask, 8: driver, 10: not stay, 12: not use_bag}
                        index = show if "use" in answers[-1].get("story", {}) else second[chapter]
                        answer = answers[index]
                    else:
                        answer = answers[0]
                    effect = answer.get("story", {})
                    if "use" in effect:
                        self.assertIn(effect["use"], bag)
                        self.assertFalse(effect.get("consume", False))
                        self.assertFalse(answer["countsAsAnswer"])
                        self.assertEqual(answer["score"], 0)
                    flags.update(effect.get("set", {}))
                    target = effect.get("next", target)
                if target == "@end":
                    break
                nxt = indexes[target] if target else i + 1
                self.assertGreater(nxt, i)
                i = nxt
        self.assertEqual(flags, {"bringKai": bring_kai, "stayFear": stay})
        self.assertEqual(gifts, [
            (3, "kaiMitten", "kai-mitten.webp"), (7, "crowFeather", "feather.webp"),
            (8, "redMittens", "mittens.webp"), (11, "kaiMitten", "kai-mitten.webp"),
            (12, "redMittens", "mittens.webp"), (12, "crowFeather", "letter.webp"),
        ])
        self.assertEqual(completed, {"tower", "findKai", "redPromise"})
        self.assertEqual(len(journal), 11)
        self.assertEqual(lines.count("I can hear you!"), int(skip_window))
        self.assertEqual("I’ll come too. I promise." in lines, driver)
        self.assertEqual("Of course, silly! Now hold on tight!" in lines, not driver)
        self.assertEqual("Look for a yellow scarf. And he’s lost one mitten." in lines, ask)
        self.assertEqual(lines.count("Have you seen a boy in a white sleigh?"), int(skip_sleigh))
        self.assertEqual(lines.count("Yes. He waved at me with his bare hand. The Queen flew north with him."), 1)
        self.assertFalse(any(line.startswith("The driver’s drawing!") for line in lines))
        clue = next(i for i, line in enumerate(lines) if line.startswith("A boy in a white sleigh."))
        prompt = next(i for i, line in enumerate(lines) if line.startswith("Ask the reindeer if"))
        self.assertLess(clue, prompt)
        self.assertEqual(lines.count("Will you wait for me?"), int(skip_wait))
        self.assertEqual(lines.count("It still smells like our kitchen."), int(not show))
        self.assertEqual(sum("smells like our kitchen" in line for line in lines), 1)
        self.assertEqual("You brought him! I saved his cup." in lines, bring_kai)
        self.assertEqual("You said it was your turn to pour." in lines, not bring_kai)
        self.assertEqual("You can stay if you want. I’ll wait by the door." in lines, stay)
        self.assertEqual("Would you like to come home with me?" in lines, not stay)
        self.assertIn("Ask the princess to join your search for a boy. Mention his scarf and its color.", lines)
        self.assertEqual(lines[-1], "This time, Gerda’s finger is already there.")

    def test_description_and_question_transfer(self):
        crow, palace, camp = self.chapters[5:8]
        build, = (r for r in crow["items"] if r["name"].startswith("A boy?"))
        tiles = Counter(build["story"]["words"])
        for answer in build["actions"]:
            self.assertFalse(Counter(answer["name"].split()) - tiles)
            self.assertEqual(answer["isCorrect"], answer["name"] == "He wears a yellow scarf.")
        self.assertEqual(build["story"]["onMiss"]["blue"], "mirrorBlue")
        ask, = (r for r in palace["items"] if r["dialogType"] == "Write")
        accepted = {a["name"] for a in ask["actions"] if a["isCorrect"]}
        for sentence in ("Can you help me find the boy with the yellow scarf?",
                         "Could you help me look for the boy in the yellow scarf, please?",
                         "Please help me find a boy in a yellow scarf."):
            self.assertIn(sentence, accepted)

        self.assertIn("talk", camp["requiredStoryFeatures"])
        talk, = (r for r in camp["items"] if r["dialogType"] == "Talk")
        self.assertNotIn("white", talk["name"].lower())
        self.assertNotIn("words", talk["story"])
        self.assertIn(talk["replyActor"], {a["id"] for a in camp["actors"] if a["name"] == "Gerda"})
        actions = talk["actions"]
        names = {a["name"] for a in actions}
        self.assertEqual(len(names), len(actions))
        self.assertIn("Have you seen a boy in a white sleigh?", names)
        self.assertIn("Did you see the boy riding in the white sleigh?", names)
        self.assertTrue(all("white sleigh" in n and "boy" in n for n in names))
        self.assertTrue(all(a["isCorrect"] and a["story"]["next"] == "bareHand" for a in actions))
        self.assertEqual(talk["story"]["next"], "sleighQuestion")
        self.assertEqual(talk["story"]["mistakes"]["hintAfter"], 2)
        self.assertEqual(talk["story"]["onMiss"], "picture")
        feedback, = (r for r in camp["items"] if r.get("story", {}).get("id") == "picture")
        self.assertIn("Have you seen", feedback["name"])
        self.assertNotIn("white", feedback["name"].lower())

    def test_cards_and_positions(self):
        def find(chapter, start):
            scene = self.chapters[chapter - 1]
            row, = [r for r in scene["items"] if r["name"].startswith(start)]
            return row

        self.assertTrue(find(2, "A spot of light")["bg"].endswith("/sheet.webp"))
        self.assertTrue(find(2, "Kai wipes")["bg"].endswith("/looking-glass.webp"))
        self.assertEqual(self.chapters[1]["bg"], "/story/sq/bg/mirror.webp")
        self.assertEqual(self.chapters[9]["bg"], "/story/sq/bg/tent.webp")
        self.assertTrue(find(7, "A boy in a white sleigh")["image"].endswith("/driver-sketch.webp"))
        self.assertTrue(find(12, "Gerda colors")["image"].endswith("/lit-windows.webp"))
        hat = find(5, "Wait. We had a flower")["story"]
        for x, y, target in [(69, 206, "blue"), (336, 97, "blueRight"),
                             (159, 141, "daisies"), (244, 104, "rose")]:
            hit = [s["id"] for s in hat["search"]["spots"]
                   if 0 <= x - s["x"] < s["w"] and 0 <= y - s["y"] < s["h"]]
            self.assertEqual(hit, [target])
            if target not in hat["search"]["targets"]:
                self.assertEqual(hat["onMiss"][target], "white")
