"""The mark on Grandpa's workbench, the bowl and the customer's bag."""
import json
import shutil
import subprocess
import unittest

import check_story_translations as audit
from story_actions import sequence
from test_story_actions import accepted, lines, scene, script
from test_story_genres import after_reply


KEY = "g_room_for_one_name"


class OneName(unittest.TestCase):
    def test_two_artists_leave_two_marks_before_the_rule_is_announced(self):
        audit.check_story(KEY)
        self.assertEqual(list(sequence(KEY)), "choice words differences write write".split())
        workshop = lines("s51", 1)
        self.assertIn("was fired", workshop[3]["name"])
        self.assertTrue(workshop[5]["image"].endswith("/tulip.webp"))
        application = lines("s51", 2)
        choice, = (r for r in application if r["actions"])
        self.assertEqual(accepted(choice), {"the bowl was painted by elif and fired by kemal"})
        counter = lines("s51", 3)
        self.assertIn("tulip is mine", counter[1]["name"])
        self.assertIn("three dots", counter[1]["name"])
        self.assertIn("photo", counter[2]["name"])
        self.assertEqual(counter[1]["image"], counter[2]["image"])
        request, = (r for r in counter if r["actions"])
        self.assertEqual(" ".join(script(request)["words"]), "Could both names be printed on the sign?")
        self.assertIn("one name per stall", after_reply(counter, request)["name"])
        self.assertIn("touched the bowl last", counter[-1]["name"])

    def test_find_the_third_signature_before_meeting_the_last_artist(self):
        game = audit.read(f"module/{KEY}.json")
        chapter = scene("s51", 4)
        for item in (game, chapter):
            self.assertIn("differences", item["requiredStoryFeatures"])
        rows = chapter["items"]
        question, reveal = rows[:2]
        puzzle = script(question)["puzzle"]
        self.assertEqual((puzzle["kind"], puzzle["aspect"]), ("differences", 1))
        self.assertNotIn("replyActor", question)
        self.assertFalse(question["actions"])
        self.assertEqual(set(game["storyTranslations"][puzzle["hint"]]), audit.LANGS)
        self.assertEqual(puzzle["first"], lines("s51", 3)[2]["image"])
        self.assertNotEqual(puzzle["first"], puzzle["second"])
        spot, = puzzle["spots"]

        def hit(x, y):
            return spot["x"] <= x < spot["x"] + spot["w"] and spot["y"] <= y < spot["y"] + spot["h"]

        self.assertTrue(hit(.37, .67) and hit(.60, .57) and hit(.5, .87))
        self.assertFalse(hit(.25, .27) or hit(.74, .34))
        self.assertNotIn("cat", question["name"].lower())
        self.assertNotIn("paw", question["name"].lower())
        self.assertNotIn("/04.webp", json.dumps([chapter["bg"], chapter["actors"], question]))
        self.assertIn("paw print", reveal["name"])
        self.assertTrue(reveal["image"].endswith("/04.webp"))
        self.assertEqual(reveal["optionalCardEffects"]["enter"]["type"], "ink")
        self.assertIn("enter the cat", rows[3]["name"])

    @unittest.skipUnless(shutil.which("ffmpeg"), "Image check needs FFmpeg")
    def test_both_blue_motifs_stay_put_and_the_new_mud_is_tappable(self):
        puzzle = script(lines("s51", 4)[0])["puzzle"]
        spot, = puzzle["spots"]
        photos = []
        size = 260
        for key in ("first", "second"):
            path = audit.ROOT / puzzle[key][1:]
            pixels = subprocess.check_output(["ffmpeg", "-v", "error", "-i", str(path),
                                              "-pix_fmt", "rgb24", "-f", "rawvideo", "-"])
            self.assertEqual(len(pixels), size*size*3)
            photos.append(pixels)
            for lo, hi in [(0, 130), (130, 260)]:
                blue = sum(pixels[i+2]-pixels[i] > 38 for i in range(0, 122*size*3, 3)
                           if lo <= i//3 % size < hi)
                self.assertGreater(blue, 800)
        inside = outside = 0
        a, b = photos
        for i in range(0, len(a), 3):
            if max(abs(a[j]-b[j]) for j in range(i, i+3)) < 80:
                continue
            x, y = i//3 % size / size, i//3 // size / size
            if spot["x"] <= x <= spot["x"]+spot["w"] and spot["y"] <= y <= spot["y"]+spot["h"]:
                inside += 1
            else:
                outside += 1
        self.assertGreater(inside, 4500)
        self.assertLess(outside, inside*.05)

    def test_the_sign_changes_only_once_registration_succeeds(self):
        registration = lines("s51", 4)
        task, = (r for r in registration if r["actions"])
        self.assertIn("business address", registration[registration.index(task)-1]["name"])
        self.assertNotIn("workshop", task["name"])
        choices = accepted(task)
        self.assertTrue({"could we register as a workshop",
                         "could the bowl be entered under our workshop's name",
                         "can our bowl be registered under our business name",
                         "may we enter under our business name",
                         "how about signing up as a workshop"} <= choices)
        self.assertNotIn("could both names be printed on the sign", choices)
        self.assertIn("One workshop, one name", after_reply(registration, task)["name"])
        morning = scene("s51", 5)
        rows = morning["items"]
        self.assertIn("blank space", rows[0]["name"])
        self.assertNotIn("/sign.webp", json.dumps([rows[0], morning["actors"], morning["bg"]]))
        self.assertIn("Elif & Kemal", rows[1]["name"])
        self.assertTrue(rows[1]["image"].endswith("/sign.webp"))
        self.assertEqual(rows[1]["bg"], rows[1]["image"])
        self.assertIn("Youngest first", rows[-1]["name"])

    def test_the_customer_gets_an_explanation_before_her_bag_is_signed(self):
        visit = scene("s51", 6)
        rows = visit["items"]
        task, = (r for r in rows if r["actions"])
        self.assertEqual(rows[0]["image"], script(lines("s51", 4)[0])["puzzle"]["second"])
        self.assertIn("passive voice", task["name"])
        self.assertNotIn("cat", task["name"])
        ways = accepted(task)
        self.assertTrue({"the third mark was left by the cat",
                         "the paw print was made by a cat",
                         "the cat left a muddy paw print on the bowl",
                         "the cat signed it"} <= ways)
        self.assertFalse({"the cat", "the bowl was fired by the cat", "it was left by elif"} & ways)
        self.assertNotIn("/bag.webp", json.dumps([visit["actors"], visit["bg"], rows[:-1]]))
        self.assertIn("signing my bag", rows[-1]["name"])
        self.assertTrue(rows[-1]["image"].endswith("/bag.webp"))
        for i in (2, 3, 4, 6):
            page = scene("s51", i)
            items = page["items"]
            prompt, = (r for r in items if r["actions"])
            self.assertEqual(prompt["replyActor"], "Elif")
            self.assertTrue(any(a["id"] == "Elif" and a["image"] for a in page["actors"]))
            if i in (4, 6):
                self.assertEqual((prompt["dialogType"], prompt["meta"]), ("Write", "sentenceCheck"))
                self.assertNotIn("words", script(prompt))
                self.assertEqual(len(accepted(prompt)), len(prompt["actions"]))
            hint = script(prompt)["mistakes"]
            self.assertEqual((hint["limit"], hint["hintAfter"], hint["penalty"]), (0, 2, False))
            self.assertEqual(script(items[items.index(prompt)+1])["id"], script(prompt)["onMiss"])
