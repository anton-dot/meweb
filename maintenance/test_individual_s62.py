"""A0. Mia calls one chick out of a chorus, then meets a new one."""
import json
import unittest

import check_story_translations as audit
from story_actions import sequence
from test_story_actions import accepted, lines, scene, script
from test_story_genres import after_reply, answer_key

KEY = "g_hello_egg"


class HelloEgg(unittest.TestCase):
    def test_first_word_before_the_crack_and_a_name_before_hatching(self):
        audit.check_story(KEY)
        self.assertEqual(list(sequence(KEY)), ["choice", "words", "talk", "write"])
        first = scene("s62", 1)
        self.assertNotIn("/02.webp", json.dumps(first))
        self.assertEqual(first["items"][1]["name"], "Hi!")
        self.assertEqual(script(first["items"][1])["audio"]["effect"], "peep.mp3")
        eye = lines("s62", 2)
        self.assertEqual(accepted(eye[2]), {"i'm mia"})
        self.assertEqual(" ".join(script(eye[5])["words"]), "What's your name?")
        self.assertIn("Pip", after_reply(eye, eye[5])["name"])
        for n in (1, 2):
            self.assertNotIn("/pip.webp", json.dumps(scene("s62", n)))
        self.assertEqual(lines("s62", 3)[0]["optionalCardEffects"]["enter"]["type"], "iris")

    def test_one_reply_with_a_name_gets_one_chick(self):
        fair = scene("s62", 4)
        rows = fair["items"]
        group, hello, retry, model, one, answer = rows[-6:]
        self.assertTrue(group["bg"].endswith("/chorus.webp"))
        self.assertIn("talk", fair["requiredStoryFeatures"])
        self.assertEqual((hello["dialogType"], hello["replyActor"]), ("Talk", "Mia"))
        self.assertNotIn("meta", hello)
        self.assertNotIn("words", script(hello))
        self.assertTrue({"hi pip", "pip hello", "hey pip"} <= accepted(hello))
        self.assertTrue({"hi", "pip", "hi mia", "hi bea"}.isdisjoint(accepted(hello)))
        self.assertEqual(script(hello)["onMiss"], script(retry)["id"])
        self.assertNotIn("/one.webp", json.dumps(rows[:-2]))
        self.assertNotIn("next", script(hello))
        self.assertEqual((model["actor"], model["name"]), ("Mia", "Hi, Pip!"))
        self.assertEqual(model["translates"], script(hello)["results"]["words"][0]["translates"])
        self.assertEqual({script(a)["next"] for a in hello["actions"]}, {script(one)["id"]})
        self.assertTrue(one["bg"].endswith("/one.webp"))
        self.assertEqual(one["optionalCardEffects"]["enter"]["direction"], "right")
        self.assertEqual((answer["actor"], answer["name"]), ("Pip", "Hi, Mia!"))

    def test_a_new_name_and_the_secret(self):
        cast = scene("s62", 5)["actors"]
        self.assertEqual(len({a["image"] for a in cast}), 3)
        rows = lines("s62", 5)
        task = rows[4]
        self.assertEqual((task["dialogType"], task["meta"]), ("Write", "sentenceCheck"))
        self.assertTrue({answer_key(t) for t in ["What's your name?", "What is your name?", "And you? What's your name?"]} <= accepted(task))
        self.assertIn(answer_key("Hi, little chick! What's your name?"), accepted(task))
        self.assertNotIn("Bea", " ".join(r["name"] for r in rows[:6]))
        self.assertEqual(after_reply(rows, task)["name"], "I'm Bea!")
        self.assertEqual(rows[-1]["name"], "Hi, Bea!")
        home = lines("s62", 6)
        self.assertTrue(home[2]["bg"].endswith("/chorus.webp"))
        self.assertTrue(home[3]["bg"].endswith("/eggs.webp"))
        for row in (home[2], home[4]):
            self.assertEqual(script(row)["audio"]["effect"], "peep.mp3")
            self.assertGreater(script(row)["audio"]["pauseMs"], 470)
        self.assertNotIn("/secret.webp", json.dumps(home[:-1]))
        self.assertTrue(home[-1]["image"].endswith("/secret.webp"))
        self.assertEqual(home[-1]["name"], "I only told one!")
