"""Check Kit's two choices and the difference between time and space."""
import shutil
import subprocess
import unittest
from array import array

import check_story_translations as audit
from test_story_genres import after_reply, answer_key, scenes

KEY = "g_department_of_lost_things"


class DepartmentOfLostThings(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.module = audit.read(f"module/{KEY}.json")
        cls.chapters = [data for _, data in scenes(KEY)]

    def lines(self, chapter):
        return self.chapters[chapter - 1]["items"]

    def test_kit_can_leave_the_jar_shut(self):
        audit.check_story(KEY)
        self.assertEqual(len(self.chapters), 8)
        choice, *rest = self.lines(3)
        self.assertEqual(choice["replyActor"], "Kit")
        labels = {row["story"]["id"]: row for row in rest}
        outcomes = {a["story"]["set"]["dlLaugh"]: a for a in choice["actions"]}
        self.assertEqual(outcomes.keys(), {"wait", "borrow"})
        for value, option in outcomes.items():
            self.assertFalse(option["countsAsAnswer"])
            self.assertEqual(option["score"], 0)
            path = []
            index = option["story"]["next"]
            while index:
                self.assertNotIn(index, path)
                path.append(index)
                index = labels[index]["story"].get("next")
            self.assertEqual(path[-1], "teacher")
            sounds = [labels[i]["story"]["audio"]["effect"] for i in path
                      if "audio" in labels[i]["story"]]
            self.assertEqual(sounds, ["laugh.mp3"] if value == "borrow" else [])
            line, = [row for row in self.lines(7)
                     if row.get("story", {}).get("condition") ==
                     {"variable": "dlLaugh", "operator": "==", "value": value}]
            self.assertIn("teacher" if value == "borrow" else "jar shut", line["name"])

    def assert_reveal(self, chapter, image, when):
        view = self.chapters[chapter - 1]
        self.assertNotEqual(self.module["storyChapters"][chapter - 1]["bgimg"], image)
        self.assertNotEqual(view["bg"], image)
        self.assertNotIn(image, [a["image"] for a in view["actors"]])
        for item in self.lines(chapter):
            if item is when:
                self.assertEqual(item["image"], image)
                return
            self.assertNotIn(image, [item.get("image"), item.get("bg")])
        self.fail("The illustration never appears")

    def test_kit_keeps_the_stair_in_company_before_describing_his_laugh(self):
        request, choice, retry, result = self.lines(1)[-4:]
        self.assertIn("leave the door open", request["name"])
        self.assertEqual(choice["replyActor"], "Kit")
        self.assertEqual(choice["story"]["onMiss"], retry["story"]["id"])
        self.assertEqual([a["name"] for a in choice["actions"] if a["isCorrect"]],
                         ["Sure. I'll leave it open."])
        self.assertIn("door shut", retry["name"])
        self.assertIn("hiccuped back", result["name"])
        self.assertIs(after_reply(self.lines(1), choice), result)

    def test_applause_for_a_little_longer(self):
        items = self.lines(4)
        self.assertEqual(items[0]["story"]["audio"]["effect"], "claps.mp3")
        task, = [item for item in items if item["actions"]]
        self.assertEqual(task["replyActor"], "Kit")
        self.assertEqual(task["dialogType"], "Talk")
        self.assertTrue(all(a["isCorrect"] for a in task["actions"]))
        correct = {answer_key(a["name"]) for a in task["actions"]}
        self.assertEqual(len(correct), len(task["actions"]))
        self.assertTrue({"can we leave it open a little longer", "could you keep the jar open a few more seconds",
                         "a few more seconds please"} <= correct)
        self.assertNotIn("can we close it for a while", correct)
        skipped = after_reply(items, task)
        self.assertEqual((skipped["actor"], skipped["name"]), ("Kit", task["actions"][0]["name"]))
        response = items[items.index(skipped) + 1]
        self.assertEqual({a["story"]["next"] for a in task["actions"]}, {response["story"]["id"]})
        self.assertEqual(response["story"]["audio"]["effect"], "applause.mp3")
        self.assertIn("takes a bow", response["name"])
        self.assert_reveal(4, "/story/dl/bg/04.webp", items[-1])

    def test_from_one_duck_to_many(self):
        guided = self.lines(2)[0]
        self.assertEqual(" ".join(guided["story"]["words"]), "My laugh. It sounds like a duck.")
        bird = self.lines(5)[2]
        self.assertEqual(bird["story"]["audio"]["effect"], "wings.mp3")
        self.assertEqual(bird["optionalCardEffects"]["enter"]["type"], "float")
        self.assertIn("both hands", self.lines(6)[-2]["name"])
        items = self.lines(7)
        sounds = [row["story"]["audio"]["effect"] for row in items if "audio" in row.get("story", {})]
        self.assertEqual(sounds, ["quack.mp3", "flock.mp3"])
        self.assertIn("ducks", items[4]["name"])  # Audible clue also works in silent mode.
        self.assertNotIn("flock of ducks", " ".join(row["name"] for row in items[:6]))
        answers = self.accepted(items[5])
        self.assertIn("you sound like a whole flock of ducks", answers)
        self.assertIn("your laugh sounds like ducks", answers)
        self.assertTrue(all("ducks" in a for a in answers))

    def accepted(self, task):
        self.assertEqual((task["dialogType"], task["meta"], task["replyActor"]),
                         ("Write", "sentenceCheck", "Kit"))
        self.assertNotIn("words", task["story"])
        rules = task["story"]["mistakes"]
        self.assertEqual((rules["hintAfter"], rules["penalty"], rules["limit"]), (2, False, 0))
        answers = {answer_key(a["name"]) for a in task["actions"] if a["isCorrect"]}
        self.assertEqual(len(answers), len(task["actions"]))
        return answers

    def test_leave_room_instead_of_asking_for_more_time(self):
        items = self.lines(8)
        task, retry, response, ending = items[-4:]
        self.assertEqual(task["story"]["onMiss"], retry["story"]["id"])
        self.assertIn("finger", retry["name"])
        self.assertNotIn("longer", retry["name"])
        self.assertTrue(after_reply(items, task) is response)
        answers = self.accepted(task)
        self.assertTrue({"could you please leave the drawer open just a crack",
                         "can we leave a little gap", "could you leave a tiny gap please",
                         "would you mind leaving it slightly open",
                         "can you leave a tiny gap so the laugh can get out"} <= answers)
        self.assertFalse(any("longer" in answer for answer in answers))
        self.assert_reveal(8, "/story/dl/bg/08.webp", response)
        self.assertEqual(response["optionalCardEffects"]["enter"]["type"], "slide")
        self.assertEqual(ending["bg"], response["image"])
        self.assertIn("way home", ending["name"])

    @unittest.skipUnless(shutil.which("ffmpeg"), "Audio verification requires ffmpeg")
    def test_sounds_fit_and_applause_lasts_longer(self):
        durations = {}
        for scene in self.chapters:
            for row in scene["items"]:
                event = row.get("story", {}).get("audio", {})
                if not event.get("effect"):
                    continue
                name = event["effect"]
                path = audit.ROOT / "story/dl/audio" / name
                pcm = subprocess.check_output(["ffmpeg", "-v", "error", "-i", str(path),
                                               "-ac", "1", "-ar", "16000", "-f", "s16le", "-"])
                samples = array("h")
                samples.frombytes(pcm)
                self.assertGreater(max(map(abs, samples)), 1000, name)
                durations[name] = len(samples) / 16
                self.assertLessEqual(durations[name], event["pauseMs"], name)
        self.assertGreater(durations["applause.mp3"], 2 * durations["claps.mp3"])
