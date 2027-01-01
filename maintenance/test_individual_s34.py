"""Nina can decline a call and still decide whether to give an interview."""
import json
import unittest

import check_story_translations as audit
from story_actions import sequence
from test_story_actions import accepted, lines, scene, script
from test_story_genres import after_reply


KEY = "g_the_art_of_saying_no"


class TheFourthBook(unittest.TestCase):
    def test_one_favor_is_not_the_whole_shift(self):
        audit.check_story(KEY)
        self.assertEqual(list(sequence(KEY)), "choice words schedule write decision".split())
        books = lines("s34", 1)
        self.assertIn("fourth book", books[2]["name"])
        self.assertIn("I'd rather you didn't toss", books[3]["name"])
        self.assertIn("reporter at the window", books[4]["name"])
        self.assertIn("camera comes down", books[4]["name"])
        booth = lines("s34", 2)
        task, = (r for r in booth if r["actions"])
        self.assertIn("leave at five", booth[booth.index(task)-1]["name"])
        self.assertEqual(len(task["actions"]), 2)
        self.assertTrue(all("help with the sleeves" in a["name"] for a in task["actions"]))
        self.assertEqual(accepted(task), {"i can help with the sleeves but i can't take a shift"})
        self.assertIn("until six", booth[booth.index(task)+1]["name"])
        self.assertIn("Two sleeves", after_reply(booth, task)["name"])
        boxes = lines("s34", 4)
        form, = (r for r in boxes if r["actions"])
        self.assertEqual(" ".join(script(form)["words"]), "I'd rather you kept that between us.")
        self.assertIn("won't say a word", after_reply(boxes, form)["name"])
        self.assertEqual(boxes[-3]["image"], boxes[-2]["image"])
        self.assertIn("small job", boxes[-1]["name"])

    def test_the_card_only_appears_after_the_written_refusal(self):
        fair = lines("s34", 5)
        task, = (r for r in fair if r["dialogType"] == "Write")
        self.assertEqual(task["meta"], "sentenceCheck")
        self.assertNotIn("words", script(task))
        earlier = fair[:fair.index(task)]
        self.assertIn("reporter at the window", earlier[-3]["name"])
        self.assertIn("Three", earlier[-1]["name"])
        for prompt in [task, *task["translates"]]:
            for token in ("rather", "give", "number"):
                self.assertIn(token, prompt["name"])
        for line in earlier + [task]:
            self.assertNotIn("I'd rather you didn't give", line["name"])
        forms = accepted(task)
        self.assertEqual(len(forms), len(task["actions"]))
        self.assertTrue({"rick i'd rather you didn't give her my number",
                         "i'd rather you didn't give her my number",
                         "i'd rather you not give anybody my phone number",
                         "i would rather you did not give out my number to anyone",
                         "i'd rather not give my phone number to the reporter",
                         "i would rather not give the reporter my number"} <= forms)
        self.assertTrue(all(("n't" in s or " not " in s) and "rather" in s and
                            "give" in s and "number" in s for s in forms))
        self.assertFalse({"i'd rather you gave her my number",
                          "i'd rather you didn't give her your number",
                          "i'd rather you didn't", "rather give number"} & forms)
        reply = after_reply(fair, task)
        self.assertIn("I won't", reply["name"])
        self.assertTrue(reply["image"].endswith("/card.webp"))
        self.assertNotIn(reply["image"], json.dumps(fair[:fair.index(reply)]))
        enter = reply["optionalCardEffects"]["enter"]
        self.assertEqual((enter["target"], enter["type"]), ("item", "flip"))

    def test_one_question_or_none_both_make_the_concert(self):
        chapter = scene("s34", 5)
        self.assertIn("branch", chapter["requiredStoryFeatures"])
        self.assertIn("branch", audit.read(f"module/{KEY}.json")["requiredStoryFeatures"])
        fair = chapter["items"]
        question, = (r for r in fair if any("next" in script(a) for a in r["actions"]))
        self.assertEqual((question["actor"], question["replyActor"]), ("Rick", "Nina"))
        self.assertGreater(fair.index(question), next(i for i, r in enumerate(fair) if r["dialogType"] == "Write"))
        labels = {script(r)["id"]: i for i, r in enumerate(fair) if "id" in script(r)}
        self.assertEqual({script(a)["next"] for a in question["actions"]}, {"question", "pass"})
        for option in question["actions"]:
            self.assertEqual((option["score"], option["isCorrect"], option["countsAsAnswer"]), (0, True, False))
            dest = script(option)["next"]
            index = labels[dest]
            path = []
            while index < len(fair):
                line = fair[index]
                self.assertFalse(line["actions"])
                path.append(line)
                nxt = script(line).get("next")
                target = labels[nxt] if nxt else index + 1
                self.assertGreater(target, index)
                index = target
            if dest == "question":
                self.assertIn("No photos", option["name"])
                self.assertEqual([r["actor"] for r in path], ["Reporter", "Nina", ""])
                self.assertIn("camera stays off", path[0]["name"])
                self.assertIn("three books", path[0]["name"])
                self.assertIn("no to the fourth", path[1]["name"])
            else:
                self.assertIn("skip the interview", option["name"])
                self.assertEqual([r["actor"] for r in path], ["", ""])
                self.assertTrue(path[0]["image"].endswith("/pocket.webp"))
                self.assertIn("It never comes", path[0]["name"])
            self.assertEqual(script(path[-1])["id"], "gate")
            self.assertTrue(path[-1]["image"].endswith("/ticket.webp"))
            self.assertIn("At five", path[-1]["name"])

    def test_joy_gets_an_answer_before_she_waves(self):
        messages = scene("s34", 3)
        joy, = (a for a in messages["actors"] if a["id"] == "Joy")
        self.assertTrue(joy["image"].endswith("/text.webp"))
        self.assertIn("I'll try", messages["items"][-2]["name"])
        self.assertIn("I'll be there", messages["items"][-1]["name"])
        concert = scene("s34", 6)
        wave, = (a for a in concert["actors"] if a["id"] == "Joy")
        self.assertTrue(wave["image"].endswith("/wave.webp"))
        self.assertNotIn(wave["image"], json.dumps([scene("s34", i) for i in range(1, 6)]))
        rows = concert["items"]
        self.assertEqual(rows[-2]["name"], lines("s34", 1)[1]["name"])
        self.assertNotIn(rows[-1]["image"], json.dumps([concert["bg"], concert["actors"], rows[:-1]]))
        self.assertTrue(rows[-1]["image"].endswith("/06.webp"))

    def test_every_retry_and_every_spoken_choice_has_a_portrait(self):
        tasks = 0
        for chapter in range(1, 7):
            d = scene("s34", chapter)
            rows = d["items"]
            portraits = {a["id"]: a["image"] for a in d["actors"]}
            for image in [*portraits.values(), d["bg"], *(r["image"] for r in rows if "image" in r)]:
                self.assertTrue((audit.ROOT / image[1:]).is_file())
            for i, r in enumerate(rows):
                if r["actor"]:
                    self.assertIn(r["actor"], portraits)
                if r["actions"]:
                    self.assertEqual(r["replyActor"], "Nina")
                    self.assertTrue(portraits["Nina"].endswith("/nina.webp"))
                else:
                    self.assertNotIn("replyActor", r)
                if "onMiss" not in script(r):
                    continue
                tasks += 1
                rule = script(r)["mistakes"]
                self.assertEqual((rule["hintAfter"], rule["penalty"], rule["limit"]), (2, False, 0))
                self.assertEqual(script(rows[i+1]), {"id": script(r)["onMiss"]})
                self.assertIs(after_reply(rows, r), rows[i+2])
        self.assertEqual(tasks, 4)
