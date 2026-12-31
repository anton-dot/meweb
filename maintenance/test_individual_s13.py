"""The two tremors and the baker's daughter in One Day in Pompeii."""
import itertools
import unittest

import check_story_translations as audit
from story_actions import sequence
from test_story_actions import accepted, lines, scene, script
from test_story_genres import after_reply, answer_key


KEY = "g_one_day_in_pompeii"


class Pompeii(unittest.TestCase):
    def test_only_two_changes_in_the_bakery(self):
        audit.check_story(KEY)
        self.assertEqual(list(sequence(KEY)), "choice changes words decision write".split())
        game = audit.read(f"module/{KEY}.json")
        chapter = scene("s13", 3)
        rows = chapter["items"]
        for header in (game, chapter):
            self.assertIn("changes", header["requiredStoryFeatures"])
        task, = (r for r in rows if "puzzle" in script(r))
        self.assertNotIn("replyActor", task)
        step = script(task)
        board = step["puzzle"]
        self.assertEqual(board["kind"], "changes")
        self.assertEqual(len(board["before"]), 4)
        self.assertEqual(len(board["after"]), 4)
        self.assertEqual(chapter["bg"], board["before"][2]["image"])
        self.assertEqual(chapter["bg"], game["storyChapters"][2]["bgimg"])
        labels = game["storyTranslations"]
        for card in board["before"] + board["after"]:
            image = audit.ROOT / card["image"].lstrip("/")
            self.assertGreater(image.stat().st_size, 0)
            self.assertEqual(set(labels[card["name"]]), audit.LANGS)
        # The same two cards must change even when only translated text is available.
        pairs = list(zip(board["before"], board["after"]))
        for lang in audit.LANGS:
            for changed in ([a["image"] != b["image"] for a, b in pairs],
                            [labels[a["name"]][lang] != labels[b["name"]][lang] for a, b in pairs]):
                solutions = [pair for pair in itertools.combinations(range(4), 2)
                             if all(changed[i] for i in pair)]
                self.assertEqual(solutions, [(1, 2)])
        self.assertEqual(board["demo"], ["look", "tile1", "tile2"])
        self.assertFalse(step["mistakes"]["penalty"])
        self.assertEqual(step["mistakes"]["hintAfter"], 2)
        self.assertEqual(step["mistakes"]["hint"], board["hint"])
        retry = rows[rows.index(task)+1]
        self.assertEqual((script(retry)["id"], retry["actor"]), (step["onMiss"], "Felix"))
        reveal = after_reply(rows, task)
        self.assertIn("stripe", reveal["name"])
        self.assertEqual(reveal["optionalCardEffects"]["enter"]["type"], "shake")
        self.assertNotIn(reveal["image"], [r.get("image") for r in rows[:rows.index(task)]])
        self.assertEqual(script(rows[0])["audio"]["effect"], "jars.mp3")
        self.assertLess(rows.index(reveal), next(i for i, r in enumerate(rows) if r["actions"]))

    def test_the_ear_the_horse_and_the_price_of_breakfast(self):
        arrival = lines("s13", 1)
        clay, = (r for r in arrival if "clay horse" in r["name"])
        self.assertIn("ear", clay["name"])
        self.assertIn("bread sing", arrival[arrival.index(clay)+1]["name"])
        task, = (script(r)["puzzle"] for r in lines("s13", 3) if "puzzle" in script(r))
        self.assertEqual(task["after"][3]["image"], clay["image"])
        for n in range(1, 7):
            chapter = scene("s13", n)
            portraits = {a["image"] for a in chapter["actors"]}
            self.assertEqual(len(portraits), len(chapter["actors"]))
            self.assertNotIn(chapter["bg"], portraits)
        gate = lines("s13", 5)
        toy, = (r for r in gate if "clay horse" in r["name"])
        self.assertEqual(toy["actor"], "Daughter")
        self.assertTrue(toy["image"].endswith("/ear.webp"))
        morning = lines("s13", 6)
        gift, = (r for r in morning if "folds one ear" in r["name"])
        self.assertEqual(gift["optionalCardEffects"], clay["optionalCardEffects"])
        self.assertTrue(gift["image"].endswith("/bg/horse.webp"))
        for n in range(1, 6):
            self.assertNotIn(gift["image"], [r.get("image") for r in lines("s13", n)])
        self.assertIn("breakfast", morning[-1]["name"])

    def test_liv_transfers_the_warning_to_a_different_listener(self):
        self.assertIn("You could burn your hands.", lines("s13", 1)[1]["name"])
        first, = (r for r in lines("s13", 2) if r["actions"])
        build, = (r for r in lines("s13", 3) if "words" in script(r))
        self.assertEqual(accepted(first), {answer_key(
            "Ash could block the roads. Let's leave before it starts falling.")})
        self.assertIn("before", next(a["name"] for a in first["actions"] if a["isCorrect"]))
        self.assertIn("after", next(a["name"] for a in first["actions"] if not a["isCorrect"]))
        self.assertEqual(" ".join(script(build)["words"]), "Those jars could fall. Let's go outside.")
        rows = lines("s13", 5)
        task, = (r for r in rows if r["dialogType"] == "Write")
        self.assertEqual({r["replyActor"] for r in (first, build, task)}, {"Liv"})
        danger = rows[rows.index(task)-1]
        self.assertIn("tiles", danger["name"])
        self.assertTrue(danger["image"].endswith("/tiles.webp"))
        self.assertEqual(script(danger)["audio"]["effect"], "tiles.mp3")
        self.assertGreaterEqual(script(danger)["audio"]["pauseMs"], 758)
        self.assertNotIn("words", script(task))
        self.assertNotIn("condition", script(task))
        retry = rows[rows.index(task)+1]
        self.assertEqual(script(task)["onMiss"], script(retry)["id"])
        for form in ("could", "let's"):
            self.assertNotIn(form, task["name"].lower())
            self.assertIn(form, retry["name"].lower())
        self.assertEqual(script(task)["mistakes"]["hintAfter"], 2)
        correct = accepted(task)
        self.assertEqual(len(correct), len(task["actions"]))
        self.assertTrue(correct.isdisjoint(accepted(first) | accepted(build)))
        for yes in ("The roof could collapse. Let's stay out here.",
                    "That roof could come down on you. Let us stay here.",
                    "The roof could fall in, so let's stay here."):
            self.assertIn(answer_key(yes), correct)
        for no in ("The roof could collapse. Let's go back.",
                   "The roof could collapse.", "Let's stay here."):
            self.assertNotIn(answer_key(no), correct)
        daughter = after_reply(rows, task)
        self.assertEqual(daughter["actor"], "Daughter")
        self.assertIn("I'll stay", daughter["name"])
        self.assertIn("listen", daughter["name"])
