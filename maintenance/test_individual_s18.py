"""Three knocks, evidence and guesses in Don't Answer the Door."""
import json
import unittest

import check_story_translations as audit
from test_story_actions import accepted, scene, lines, script
from test_story_genres import after_reply, answer_key


KEY = "g_dont_answer_the_door"


class Door(unittest.TestCase):
    def test_the_card_game_and_the_echo(self):
        audit.check_story(KEY)
        opening = lines("s18", 1)
        self.assertIn("deck of cards", opening[0]["name"])
        self.assertIn("for luck", opening[1]["name"])
        self.assertIn("same rhythm", opening[3]["name"])
        self.assertNotEqual(opening[0]["image"], opening[3]["image"])
        self.assertEqual(scene("s18", 2)["bg"], opening[3]["image"])
        self.assertNotEqual(scene("s18", 2)["bg"], lines("s18", 2)[0]["image"])
        self.assertIn("holding my cards", lines("s18", 2)[-1]["name"])
        self.assertEqual(script(lines("s18", 3)[0])["audio"]["effect"], "cards.mp3")
        ending = lines("s18", 6)
        self.assertIn("Three times", ending[-2]["name"])
        self.assertIn("Your turn", opening[2]["name"])
        self.assertIn("Your turn", ending[-1]["name"])
        for r in [opening[0], opening[3], lines("s18", 5)[-4], ending[-2]]:
            cue = script(r)["audio"]
            self.assertEqual(cue["effect"], "knocks.mp3")
            self.assertGreater(cue["pauseMs"], 1542)

    def test_mirror_then_matching_left_hands(self):
        rows = lines("s18", 3)
        self.assertIn("left hand", rows[2]["name"])
        self.assertTrue(rows[2]["image"].endswith("/03.webp"))
        task, = (r for r in rows if r["actions"])
        self.assertTrue(task["image"].endswith("/quiet.webp"))
        self.assertNotIn("right hand", " ".join(r["name"] for r in rows[:rows.index(task)]))
        self.assertIn("right hand", after_reply(rows, task)["name"])
        self.assertIn("reflection", rows[-1]["name"])
        ending = lines("s18", 6)
        reveal = ending[-3]
        self.assertIn("left hand", reveal["name"])
        self.assertTrue(reveal["image"].endswith("/both.webp"))
        self.assertGreater(script(reveal)["audio"]["pauseMs"], 1000)
        self.assertNotIn(reveal["image"], json.dumps(ending[:-3]))
        game = audit.read(f"module/{KEY}.json")
        for n, chapter in enumerate(game["storyChapters"], 1):
            data = scene("s18", n)
            self.assertEqual(chapter["bgimg"], data["bg"])
            self.assertNotEqual(chapter["bgimg"], reveal["image"])
            self.assertEqual(len({a["image"] for a in data["actors"]}), len(data["actors"]))
            if n < 6:
                self.assertNotIn(reveal["image"], json.dumps(data))

    def test_what_changes_outside_the_door(self):
        rows = lines("s18", 4)
        task, = (r for r in rows if "puzzle" in script(r))
        board = script(task)["puzzle"]
        cards = list(zip(board["before"], board["after"], strict=True))
        self.assertEqual([i for i, (a, b) in enumerate(cards) if a["image"] != b["image"]], [2, 3])
        for before, after in cards:
            self.assertEqual(before["image"] == after["image"], before["name"] == after["name"])
            for c in [before, after]:
                self.assertTrue((audit.ROOT / c["image"].lstrip("/")).is_file())
        self.assertEqual(script(rows[-1])["audio"]["effect"], "window.mp3")
        self.assertTrue(rows[-1]["image"].endswith("/window.webp"))

    def test_fact_or_guess(self):
        first, build, final = (next(r for r in lines("s18", n) if r["actions"] and r["dialogType"] != "Talk")
                               for n in (2, 3, 5))
        self.assertEqual({r["replyActor"] for r in (first, build, final)}, {"Lily"})
        self.assertEqual(first["image"], lines("s18", 2)[0]["image"])
        for a in first["actions"]:
            self.assertIn("wearing a red sweater", a["name"])
            self.assertEqual("might" in a["name"], a["isCorrect"])
            self.assertEqual("definitely" in a["name"], not a["isCorrect"])
        self.assertEqual(" ".join(script(build)["words"]),
                         "He might be copying you. He's wearing a bandage too.")
        self.assertNotIn("words", script(final))
        for detail in ("green", "Ben"):
            self.assertNotIn(detail, final["name"])
        for form in ("wearing", "might"):
            self.assertIn(form, final["name"])
        answers = accepted(final)
        self.assertEqual(len(answers), len(final["actions"]))
        for text in ["It might be Ben. He's wearing a green cap.",
                     "He's wearing a green cap. I think it might be Ben.",
                     "The man wearing a green cap might be Ben."]:
            self.assertIn(answer_key(text), answers)
        for text in ["It's Ben. He's wearing a green cap.",
                     "It might be Ben. He's wearing a red cap.",
                     "It might be Fred. He's wearing a green cap."]:
            self.assertNotIn(answer_key(text), answers)
        self.assertIn("Ben!", after_reply(lines("s18", 5), final)["name"])
