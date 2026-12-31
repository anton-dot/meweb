"""Which way do the hands point? Whose words clear the bridge?"""
import unittest

import check_story_translations as audit
from story_actions import sequence
from test_story_actions import accepted, script, lines
from test_story_genres import scenes


class Jury(unittest.TestCase):
    def test_reflect_both_hands_before_seeing_the_program(self):
        key = "g_last_juror"
        self.assertEqual(list(sequence(key)), "choice words identify write".split())
        chapters = [d for _, d in scenes(key)]
        labels = audit.read(f"module/{key}.json")["storyTranslations"]
        photo = chapters[2]["items"][3]["image"]
        self.assertIn("nine fifty", chapters[2]["items"][3]["name"])
        self.assertNotEqual(chapters[3]["bg"], chapters[3]["items"][-1]["bg"])
        rows = chapters[4]["items"]
        task = rows[5]
        self.assertNotIn("replyActor", task)
        self.assertFalse(task["actions"])
        board = script(task)["puzzle"]
        self.assertEqual(board["guide"]["image"], photo)
        images = {c["name"]: c["image"] for c in board["entries"]}
        self.assertEqual(images["9:50"], photo)
        self.assertEqual(len(set(images.values())), 3)
        for text in [*images, board["guide"]["name"], board["hint"]]:
            self.assertEqual(labels[text].keys(), audit.LANGS)
        for path in images.values():
            data = (audit.ROOT / path[1:]).read_bytes()
            self.assertEqual(data[8:12], b"WEBP")
        # A clock hand travels 30 degrees an hour or 6 degrees a minute.
        # Photographed at 9:50, they lie at 295 and 300 degrees clockwise.
        h, m = map(int, board["answer"].split(":"))
        self.assertEqual((30*h + m/2, 6*m), (360-295, 360-300))
        self.assertEqual(script(task)["onMiss"], {"9:50": script(rows[6])["id"],
                                                  "10:10": script(rows[7])["id"]})
        self.assertIn("hour hand", rows[7]["name"])
        self.assertFalse(any("two ten" in r["name"].lower() for r in rows[:8]))
        self.assertEqual(rows[8]["image"], images[board["answer"]])
        self.assertEqual(rows[8]["actor"], "Leon")
        self.assertIn("Two ten", rows[8]["name"])
        self.assertIn("program", rows[9]["name"])

    def test_ask_whether_airtime_establishes_the_alibi(self):
        scene = lines("lj", 6)
        question = scene[5]
        self.assertNotRegex(question["name"].lower(), "live|record|earlier")
        self.assertEqual(question["replyActor"], "Leon")
        forms = accepted(question)
        self.assertTrue({"was it live", "could it have been taped earlier", "when did he actually play",
                         "does that prove when he played"} <= forms)
        self.assertNotIn("when did it air", forms)
        self.assertIn("a day earlier", scene[6]["name"])
        self.assertIn("live", scene[7]["name"])
        decision = lines("lj", 7)
        self.assertTrue(all(not r["actions"] for r in decision))
        self.assertEqual(script(decision[4])["audio"]["effect"], "tear.mp3")
        self.assertIn("reasons", decision[5]["name"])
        self.assertIn("twice", lines("lj", 8)[-1]["name"])


class Bridge(unittest.TestCase):
    def test_reveals_wait_for_lales_words(self):
        key = "g_city_of_lies"
        chapters = [d for _, d in scenes(key)]
        cards = audit.read(f"module/{key}.json")["storyChapters"]
        for n, at in ((2, 6), (4, 3), (6, 6), (8, 5)):
            with self.subTest(chapter=n):
                chapter = chapters[n-1]
                reveal = f"/story/cl/bg/{n:02}.webp"
                self.assertNotEqual(cards[n-1]["bgimg"], reveal)
                self.assertNotEqual(chapter["bg"], reveal)
                self.assertNotIn(reveal, [a["image"] for a in chapter["actors"]])
                for row in chapter["items"][:at-1]:
                    self.assertNotIn(reveal, [row.get("image"), row.get("bg")])
                self.assertEqual(chapter["items"][at-1]["bg"], reveal)
        last = chapters[7]["items"]
        self.assertIn("enjoying", last[-2]["name"])
        self.assertEqual(script(last[-1])["audio"]["effect"], "flap.mp3")
        self.assertIn("bird", last[-1]["name"])

    def test_from_one_child_to_the_whole_crowd(self):
        self.assertIn("Get off that railing", lines("cl", 5)[2]["name"])
        rows = lines("cl", 6)
        task = rows[2]
        self.assertEqual((task["dialogType"], task["replyActor"]), ("Talk", "Lale"))
        self.assertIn("lied", rows[0]["name"])
        self.assertNotIn("get off", task["name"].lower())
        forms = accepted(task)
        self.assertEqual(len(forms), len(task["actions"]))
        self.assertTrue({"get off the bridge", "everyone leave the bridge",
                         "please evacuate the bridge", "clear the bridge now"} <= forms)
        self.assertFalse({"the bridge", "get off that railing", "cross the bridge"} & forms)
        self.assertTrue(all("bridge" in f.split() for f in forms))
        self.assertEqual(script(task)["onMiss"], script(rows[3])["id"])
        self.assertEqual(rows[4]["name"], script(task)["results"]["words"][0]["name"])
        self.assertEqual({script(a)["next"] for a in task["actions"]}, {script(rows[5])["id"]})
        self.assertEqual(script(rows[5])["audio"]["effect"], "wings.mp3")
        self.assertEqual(script(rows[-1])["audio"]["effect"], "alarm.mp3")
        self.assertIn("i promise to pay for the repairs myself", accepted(lines("cl", 7)[4]))
