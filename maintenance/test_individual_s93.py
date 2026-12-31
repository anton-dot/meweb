"""The Magpie's Alibi. The first picture and the last one tell different stories."""
import json
import unittest

import check_story_translations as audit
from story_actions import sequence
from test_story_actions import accepted, lines, scene, script
from test_story_genres import after_reply, answer_key


class MagpiesAlibi(unittest.TestCase):
    def test_what_nick_actually_saw(self):
        audit.check_story("g_magpie_alibi")
        self.assertEqual(list(sequence("g_magpie_alibi")), ["place", "choice", "words", "write"])
        camera = lines("s93", 1)[-1]
        self.assertEqual(camera["name"].count("Click."), 3)
        self.assertEqual(script(camera)["audio"]["effect"], "camera.mp3")
        self.assertEqual(len(camera["optionalEffects"]), 1)
        self.assertLessEqual(camera["optionalEffects"][0]["intensity"], .2)
        blame = lines("s93", 2)
        self.assertIn("first picture", blame[1]["name"])
        self.assertEqual(blame[2]["image"], "/story/s93/img/bench.webp")
        self.assertIn("stole", blame[3]["name"])
        self.assertFalse(any(name in json.dumps(blame) for name in ("edge.webp", "path.webp", "03.webp")))
        cue = blame[2]["optionalCardEffects"]["enter"]
        self.assertEqual((cue["target"], cue["type"]), ("item", "iris"))

    def test_the_ring_falls_in_both_versions(self):
        shots = lines("s93", 3)
        puzzle = script(shots[0])["puzzle"]
        frames = {o["name"]: o["image"] for o in puzzle["options"]}
        self.assertEqual([frames[slot["answer"]] for slot in puzzle["slots"]],
                         [lines("s93", 2)[2]["image"], "/story/s93/img/edge.webp", lines("s93", 5)[2]["image"]])
        self.assertEqual(set(script(shots[0])["onMiss"].values()), {script(r)["id"] for r in shots[1:4]})
        self.assertIn("landed", shots[3]["name"])
        self.assertEqual(script(shots[4])["audio"]["effect"], "prints.mp3")
        self.assertTrue(shots[4]["bg"].endswith("/03.webp"))
        self.assertEqual(accepted(shots[5]), {"the ring fell the bird stayed on the branch"})
        self.assertTrue(all(x["name"].startswith("The ring fell. The bird ") for x in shots[5]["actions"]))
        self.assertEqual(len(shots[5]["actions"]), 2)
        for a, b in zip(*(x["translates"] for x in shots[5]["actions"])):
            self.assertEqual(a["lang"], b["lang"])
            self.assertNotEqual(a["name"], b["name"])
        self.assertIn("feet", shots[6]["name"])
        self.assertEqual(shots[-1]["name"], "I kept watching.")
        self.assertEqual(script(shots[-1])["audio"]["effect"], "call.mp3")

    def test_ask_the_witness_before_showing_the_finder_the_last_shot(self):
        bird = lines("s93", 4)
        self.assertEqual(bird[2]["name"], "What did you see after it fell?")
        self.assertIn("picked it up", bird[3]["name"])
        self.assertEqual(" ".join(script(bird[4])["words"]), "Where did he go?")
        self.assertIn("pond", after_reply(bird, bird[4])["name"])
        pond = lines("s93", 5)
        self.assertEqual(pond[2]["image"], "/story/s93/img/path.webp")
        prompt = pond[3]
        self.assertIn("show him the photo", prompt["name"])
        self.assertEqual(pond[2]["image"], prompt["image"])
        self.assertEqual(pond[4]["image"], prompt["image"])
        self.assertEqual(script(prompt)["onMiss"], script(pond[4])["id"])
        self.assertEqual(script(prompt)["mistakes"]["hintAfter"], 2)
        self.assertNotIn("words", script(prompt))
        self.assertEqual((prompt["dialogType"], prompt["meta"]), ("Write", "sentenceCheck"))
        self.assertEqual({row["replyActor"] for row in [lines("s93", 3)[5], bird[4], prompt]}, {"Ira"})
        answers = accepted(prompt)
        self.assertEqual(len(answers), len(prompt["actions"]))
        for sentence in ("Where did you find it?", "Where'd you find the ring?",
                         "Could you tell me where you found it?", "Where exactly did you pick it up?",
                         "Did you find it on the path by the bench?", "Did you pick up the ring here?",
                         "Did you find the ring near the bench?", "Is this where you found it?"):
            self.assertIn(answer_key(sentence), answers)
        for sentence in ("Where did you found it?", "Where did he go?", "Did you find it at the pond?",
                         "Did you find it on the bench?", "Where did you see it?", "Is this your ring?"):
            self.assertNotIn(answer_key(sentence), answers)
        self.assertTrue(answers.isdisjoint(answer_key(r["name"]) for n in range(1, 6)
                                        for r in (lines("s93", n) if n < 5 else pond[:4])))
        self.assertIn("path by the bench", after_reply(pond, prompt)["name"])

    def test_two_stars_only_after_ira_names_them(self):
        pond = scene("s93", 5)
        rows = pond["items"]
        picture = rows[7]["image"]
        self.assertTrue(picture.endswith("/stars.webp"))
        self.assertTrue((audit.ROOT / picture.lstrip("/")).is_file())
        self.assertNotIn(picture, json.dumps([scene("s93", n) for n in range(1, 5)]))
        self.assertNotIn(picture, json.dumps([pond["bg"], pond["actors"], rows[:7]]))
        self.assertIn("inside", rows[5]["name"])
        self.assertEqual(rows[6]["name"], "Two tiny stars.")
        self.assertEqual(rows[6]["actor"], "Ira")
        self.assertEqual(rows[7]["actor"], "Boy")
        self.assertIn("yours", rows[7]["name"])
        cue = rows[7]["optionalCardEffects"]["enter"]
        self.assertEqual((cue["target"], cue["type"]), ("item", "iris"))
        end = lines("s93", 6)
        self.assertIn("I'm sorry", end[1]["name"])
        self.assertIn("good side", end[-1]["name"])
        self.assertFalse(any(r["actions"] for r in rows[5:] + end))


if __name__ == "__main__":
    unittest.main()
