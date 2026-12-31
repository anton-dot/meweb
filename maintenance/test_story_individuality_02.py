"""The two signals have distinct rules, feedback and payoffs."""
import unittest

import check_story_translations as audit


def scene(name):
    return audit.read(f"story/{name}.json")


class Signals(unittest.TestCase):
    def test_gerda_answers_first_then_asks(self):
        module = audit.read("module/g_sq.json")
        first = scene("sq/dlg/01-roses")
        chapter = module["storyChapters"][0]
        for label in (chapter, chapter["activities"][0], module["startMap"]["points"][0]):
            self.assertEqual(label["translates"], first["translations"])
        self.assertEqual(first["name"], chapter["name"])
        self.assertEqual(first["name"], chapter["activities"][0]["name"])
        self.assertEqual(module["startMap"]["points"][0]["name"], "0")
        window = first["items"]
        trail = scene("sq/dlg/09-01-the-northern-trail")["items"]
        ice = scene("sq/dlg/08-ice")["items"]
        home = scene("sq/dlg/09-home")["items"]
        note, = window[2]["story"]["journal"]
        self.assertEqual(note["id"], "taps")  # Existing journal entries use this key.
        self.assertIn(note["text"], module["storyTranslations"])
        for prompt, correct in ((window[5], "Finish the rose."), (ice[31], "Draw half a rose.")):
            self.assertEqual(prompt["story"]["mistakes"]["hint"], note["text"])
            self.assertEqual(prompt["replyActor"], "Gerda")
            self.assertEqual([a["name"] for a in prompt["actions"] if a["isCorrect"]], [correct])
            self.assertTrue(all(a["score"] == int(a["isCorrect"]) for a in prompt["actions"]))
        for image, rows in (("half-rose", [window[5], trail[23], ice[50], home[-2]]),
                            ("rose", [window[7], ice[34], ice[52], home[-1]])):
            path = f"story/sq/img/{image}.webp"
            self.assertTrue((audit.ROOT / path).is_file())
            for line in rows:
                self.assertEqual(line["image"], "/" + path)
        self.assertIn("petal", trail[27]["name"])
        self.assertIn("finish", ice[33]["name"])
        self.assertEqual([effect["type"] for line in ice
                          for effect in line.get("story", {}).get("effects", [])], ["night", "day"])
        self.assertEqual(home[-1]["story"]["results"]["ending"], "home")

    def test_description_without_a_sentence_starter(self):
        ask, = (r for r in scene("sq/dlg/05-palace")["items"] if r.get("meta") == "sentenceCheck")
        self.assertNotRegex(ask["name"].lower(), r"\b(can|could|find|help|look)\b")
        answers = [a["name"] for a in ask["actions"]]
        self.assertTrue(any("help me look for" in s for s in answers))
        self.assertTrue(any("help me find" in s for s in answers))
        self.assertIn("yellow scarf", ask["story"]["mistakes"]["hint"])

    def test_oz_two_taps_get_one_reply(self):
        question, choice = scene("oz1/dlg/loc6/echo-06")["items"][3:5]
        reunion = scene("oz1/dlg/loc10/echo-05")["items"][7]
        for row, sound, count in ((question, "two.mp3", 2), (reunion, "one.mp3", 1)):
            self.assertEqual(row["story"]["audio"]["effect"], sound)
            self.assertTrue((audit.ROOT / "story/oz1/audio" / sound).is_file())
            cue = row["optionalCardEffects"]["enter"]
            self.assertEqual((cue["target"], cue["type"], cue.get("repeat", 1)), ("dialog", "pulse", count))
        self.assertEqual(choice["optionalCardEffects"]["correct"], reunion["optionalCardEffects"]["enter"])
        answer, = (a for a in choice["actions"] if a["isCorrect"])
        self.assertEqual(answer["story"]["audio"]["effect"], "one.mp3")
        self.assertTrue(all(not a["countsAsAnswer"] and not a["score"] for a in choice["actions"]))
        practice = scene("oz1/dlg/loc10/echo-06")["items"]
        self.assertTrue(all(a["story"]["next"] == "piano" for a in practice[16]["actions"] if a["isCorrect"]))
        self.assertEqual(practice[19]["story"]["id"], "piano")
        request = practice[21]
        self.assertNotRegex(request["name"].lower(), r"\b(if|call|find)\b")
        self.assertIn("If you see it first, call me.", [a["name"] for a in request["actions"]])
        for action in request["actions"]:
            if not action["isCorrect"]:
                self.assertIn("onMiss", action["story"])
                continue
            word = action["story"]["results"]["words"][0]
            self.assertEqual(action["name"], word["name"])
            self.assertEqual(action["translates"], word["translates"])
