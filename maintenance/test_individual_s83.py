"""Six Hundred Left Shoes. Read the receipt, teach Luis, test a single shoe."""
import json
import unittest

import check_story_translations as audit
from story_actions import sequence
from test_story_actions import accepted, script
from test_story_genres import after_reply, answer_key, scenes


KEY = "g_left_shoes"


def bg(name):
    return f"/story/s83/bg/{name}.webp"


def image(name):
    return f"/story/s83/img/{name}.webp"


class LeftShoes(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.game = audit.read(f"module/{KEY}.json")
        cls.chapters = [d for _, d in scenes(KEY)]
        cls.rows = [d["items"] for d in cls.chapters]
        cls.cast = [{a["id"]: a["image"] for a in d["actors"]} for d in cls.chapters]

    def test_both_soles_and_the_latest_entry_on_top(self):
        self.assertEqual(list(sequence(KEY)), ["choice", "words", "write", "search", "search"])
        opening, soles = self.rows[:2]
        self.assertIn("Three hundred pairs", opening[1]["name"])
        self.assertIn("one box", opening[4]["name"])
        self.assertIn("First,", opening[-1]["name"])
        self.assertIn("Then turn them over", opening[-1]["name"])
        self.assertEqual(soles[0]["image"], bg("left"))
        self.assertEqual(soles[0]["optionalCardEffects"]["enter"]["type"], "flip")
        self.assertIn("L for left", soles[1]["name"])
        self.assertNotIn(bg("both"), json.dumps(soles[:2]))
        self.assertEqual(soles[2]["image"], bg("both"))
        self.assertIn("Another L", soles[3]["name"])
        report, task, retry = soles[5:8]
        self.assertEqual(report["name"], "9:01 — Lever moved. 9:00 — Button pressed.")
        for item in report, task, retry:
            self.assertEqual(item["image"], bg("report"))
        self.assertEqual(report["optionalCardEffects"]["enter"]["target"], "item")
        self.assertEqual(accepted(task), {"i pressed the button first"})
        self.assertEqual(script(task)["onMiss"], script(retry)["id"])
        self.assertIn("nine o'clock", retry["name"])

    def test_before_and_after_you_press_the_button(self):
        lesson, mistake = self.rows[2:4]
        self.assertEqual(lesson[0]["optionalEffects"][0]["type"], "memory")
        self.assertEqual(lesson[1]["optionalEffects"], [])
        self.assertEqual(lesson[1]["image"], image("panel"))
        self.assertEqual(" ".join(script(lesson[5])["words"]), "Move the lever before you press the button.")
        self.assertEqual([r["image"] for r in mistake[1:3]], [image("panel"), image("ready")])
        self.assertEqual([script(r)["audio"]["effect"] for r in mistake[1:3]], ["click.mp3", "lever.mp3"])
        self.assertIn("after I pressed", mistake[2]["name"])
        self.assertEqual(mistake[4]["image"], bg("mistake"))
        self.assertIn("first day as a teacher", mistake[-1]["name"])

    def test_instruct_luis_before_touching_the_machine(self):
        rows = self.rows[4]
        task = rows[4]
        self.assertIn("just one shoe", rows[0]["name"])
        self.assertIn("a right shoe", rows[2]["name"])
        self.assertEqual((task["replyActor"], task["dialogType"], task["meta"]),
                         ("Rosa", "Write", "sentenceCheck"))
        self.assertEqual(self.cast[4]["Rosa"], bg("happy"))
        self.assertEqual(task["image"], bg("teach"))
        self.assertEqual(rows[5]["image"], task["image"])
        self.assertNotIn("words", script(task))
        self.assertEqual(after_reply(rows, task), rows[6])
        options = accepted(task)
        self.assertEqual(len(options), len(task["actions"]))
        for text in ["Move the lever to the right. Press the button.",
                     "Move the lever right first. Push the button.",
                     "Move the lever right, then press the yellow button.",
                     "Before you press the button, move the lever to the right.",
                     "Press the button after moving the lever to the right.",
                     "After setting the lever to the right, press the button."]:
            self.assertIn(answer_key(text), options)
        for text in ["Move the lever to the right.", "Push the button!",
                     "Move the lever before you press the button.",
                     "Move the lever to the left, then press the button.",
                     "After pressing the button, move the lever to the right.",
                     "Press the button before you move the lever to the right."]:
            self.assertNotIn(answer_key(text), options)
        for data in [*self.rows[:4], rows[:5]]:
            self.assertTrue(options.isdisjoint(answer_key(t["name"]) for t in data))

    def test_same_slot_two_states_one_press_and_no_reset_on_a_miss(self):
        rows = self.rows[4]
        first, second = rows[6], rows[10]
        for item, frame, goal in [(first, "panel", "right"), (second, "ready", "button")]:
            self.assertNotIn("replyActor", item)
            self.assertEqual(item["actor"], "Luis")
            board = script(item)["search"]
            self.assertEqual(board["image"], image(frame))
            self.assertEqual(item["bg"], board["image"])
            self.assertEqual(board["targets"], [goal])
            self.assertEqual((board["width"], board["height"]), (768, 512))
            self.assertEqual(sum(s["w"]*s["h"] for s in board["spots"]), 768*512)
            for x, y, expected in [(150, 155, "left"), (620, 158, "right"), (384, 250, "hinge"),
                                   (384, 382, "button"), (312, 158, "slot"), (689, 388, "side")]:
                hit, = (s["id"] for s in board["spots"] if s["x"] <= x < s["x"] + s["w"]
                        and s["y"] <= y < s["y"] + s["h"])
                self.assertEqual(hit, expected)
        self.assertEqual(script(first)["onMiss"], {"button": "early", "left": "red", "*": "slotEnds"})
        self.assertEqual(set(script(first)["onMiss"].values()), {script(t)["id"] for t in rows[7:10]})
        self.assertTrue(all(t["image"] == image("panel") for t in rows[7:10]))
        self.assertIn("another left shoe", rows[7]["name"])
        self.assertEqual(script(second)["audio"]["effect"], "lever.mp3")
        self.assertEqual(script(second)["onMiss"], script(rows[11])["id"])
        self.assertEqual(rows[11]["image"], image("ready"))
        click = after_reply(rows, second)
        self.assertEqual(click["image"], image("ready"))
        self.assertEqual(script(click)["audio"]["effect"], "click.mp3")
        self.assertEqual(click["optionalCardEffects"]["enter"]["type"], "pulse")
        self.assertEqual(rows[-1]["image"], bg("empty"))
        self.assertEqual(script(rows[-1])["audio"]["effect"], "belt.mp3")

    def test_saving_the_first_right_shoe_and_warehouse_for_the_end(self):
        ending = self.rows[5]
        self.assertNotIn(bg("stamp"), json.dumps(self.chapters[:5]))
        self.assertNotIn(bg("06"), json.dumps([self.chapters[:5], ending[:-1]]))
        self.assertEqual(ending[0]["image"], bg("right"))
        self.assertEqual(ending[1]["image"], bg("stamp"))
        self.assertIn("R for right", ending[1]["name"])
        self.assertIn("299", ending[2]["name"])
        self.assertEqual(ending[-2]["image"], bg("door"))
        self.assertEqual(ending[-1]["image"], bg("06"))
        self.assertEqual(ending[-1]["name"], "Take your pick.")
        self.assertEqual(ending[-1]["optionalCardEffects"]["enter"]["type"], "curtain")

    def test_teachers_and_their_translations(self):
        audit.check_story(KEY)
        for i, chapter in enumerate(self.chapters):
            meta = self.game["storyChapters"][i]
            self.assertEqual(meta["bgimg"], chapter["bg"])
            self.assertEqual(meta["translates"], chapter["translations"])
            self.assertEqual(meta["translates"], self.game["startMap"]["points"][i]["translates"])
            for row in chapter["items"]:
                if row["actions"]:
                    self.assertEqual(row["replyActor"], "Rosa")
                    self.assertIn("Rosa", self.cast[i])
                    self.assertTrue(row["image"])
                else:
                    self.assertNotIn("replyActor", row)
                for item in [row, *row["actions"]]:
                    self.assertEqual({t["lang"] for t in item["translates"]}, audit.REQUIRED)
                if "mistakes" in script(row):
                    info = script(row)["mistakes"]
                    self.assertEqual((info["limit"], info["hintAfter"], info["penalty"]), (0, 2, False))
                    self.assertEqual(self.game["storyTranslations"][info["hint"]].keys(), audit.LANGS)
