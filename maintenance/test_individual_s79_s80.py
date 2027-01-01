"""The two orders and the midnight shift from the player's side."""
import itertools
import json
import unittest

import check_story_translations as audit
from story_actions import sequence
from test_individual_s52 import light
from test_story_actions import accepted, lines, scene, script
from test_story_genres import answer_key, after_reply


class RedBoxes(unittest.TestCase):
    def test_ear_is_only_confirmed_after_matching_the_spoken_order(self):
        self.assertEqual(list(sequence("g_two_red_boxes")), ["choice", "words", "voices", "write", "talk"])
        order = scene("s79", 4)
        self.assertIn("voices", order["requiredStoryFeatures"])
        self.assertTrue(next(a["image"] for a in order["actors"] if a["id"] == "Sam").endswith("/call.webp"))
        rows = order["items"]
        task = rows[2]
        self.assertNotRegex(task["name"].lower(), r"sheep|ear\b|sail")
        step = script(task)
        board = step["puzzle"]
        slot, = board["slots"]
        self.assertEqual(slot["say"], "A sheep, please.")
        labels = audit.read("module/g_two_red_boxes.json")["storyTranslations"]
        for label in [slot["name"], slot["say"], board["hint"], *(e["name"] for e in board["options"])]:
            self.assertEqual(labels[label].keys(), audit.LANGS)
        for pair in itertools.permutations(board["options"]):
            self.assertEqual([x["image"].split("/")[-1] for x in pair if x["name"] == slot["answer"]], ["ear.webp"])
            self.assertEqual([x["image"].split("/")[-1] for x in pair if x["name"] != slot["answer"]], ["sail.webp"])
        self.assertEqual(step["onMiss"], script(rows[3])["id"])
        self.assertIn("sleep", rows[3]["name"])
        self.assertEqual(after_reply(rows, task)["actor"], "Nina")
        self.assertTrue(after_reply(rows, task)["image"].endswith("/ear.webp"))

    def test_ask_about_both_toys_without_copying_the_address_request(self):
        self.assertIn("A sail or an ear?", lines("s79", 1)[1]["name"])
        helmet = scene("s79", 5)
        self.assertTrue(helmet["bg"].endswith("/helmet.webp"))
        rows = helmet["items"]
        task = rows[3]
        self.assertEqual((task["dialogType"], task["meta"], task["replyActor"]),
                         ("Write", "sentenceCheck", "Tom"))
        self.assertNotIn("words", script(task))
        self.assertIn("both toys", task["name"])
        self.assertIn("“or”", task["name"])
        for row in rows[:4]:
            self.assertNotRegex(row["name"].lower(), r"ship|sheep")
        forms = accepted(task)
        self.assertEqual(len(forms), len(task["actions"]))
        self.assertTrue(all({"or", "ship", "sheep"} <= set(form.split()) for form in forms))
        for line in ["Ship or sheep?", "A sheep or a ship?", "Did you say a ship or a sheep?",
                     "Does Sam want a sheep or a ship?", "Should I take the ship or the sheep?",
                     "What's in the box, a ship or a sheep?", "What is in the box, a sheep or a ship?"]:
            self.assertIn(answer_key(line), forms)
        for line in ["A ship.", "A sheep.", "What was the address?", "Can you repeat that?",
                     "What did Sam order?", "Which toy?", "Pardon?", "Sorry?", "A ship and a sheep."]:
            self.assertNotIn(answer_key(line), forms)
        self.assertFalse(forms & accepted(lines("s79", 3)[4]))
        self.assertEqual(script(task)["onMiss"], script(rows[4])["id"])
        self.assertIn("sail", rows[4]["name"])
        self.assertIn("ear", rows[4]["name"])
        self.assertEqual(script(task)["mistakes"]["hintAfter"], 2)
        self.assertIn("A sheep for Sam", after_reply(rows, task)["name"])
        self.assertTrue(after_reply(rows, task)["image"].endswith("/ear.webp"))
        self.assertIn("ears like that", rows[-1]["name"])

    def test_the_lamb_hears_one_request_even_when_speech_is_skipped(self):
        farm = scene("s79", 6)
        self.assertTrue({"branch", "talk", "results", "reactions", "mistakes"}
                        <= set(farm["requiredStoryFeatures"]))
        rows = farm["items"]
        self.assertNotIn("/06.webp", json.dumps([farm["bg"], farm["actors"], rows[:6]]))
        self.assertTrue(rows[2]["bg"].endswith("/lamb.webp"))
        self.assertEqual(script(rows[2])["audio"]["effect"], "lamb.mp3")
        task, retry, model, choir, last = rows[3:]
        self.assertEqual((task["dialogType"], task["replyActor"]), ("Talk", "Tom"))
        self.assertNotIn("words", script(task))
        self.assertNotIn("next", script(task))
        forms = accepted(task)
        self.assertEqual(len(forms), len(task["actions"]))
        self.assertTrue({"can you say that again", "could you repeat that", "one more time",
                         "can you baa again", "please make that sound again"} <= forms)
        self.assertFalse({"ship or sheep", "a sheep", "baa", "no"} & forms)
        self.assertEqual(script(task)["onMiss"], script(retry)["id"])
        self.assertEqual(retry["actor"], "Sam")
        self.assertIs(after_reply(rows, task), model)
        self.assertEqual(model["actor"], "Tom")
        self.assertEqual(model["name"], task["actions"][0]["name"])
        self.assertEqual({script(a)["next"] for a in task["actions"]}, {script(choir)["id"]})
        self.assertTrue(choir["bg"].endswith("/06.webp"))
        self.assertEqual(script(choir)["audio"]["effect"], "sheep.mp3")
        self.assertEqual(last["actor"], "Tom")
        self.assertIn("I heard you", last["name"])

    def test_clarification_by_name_and_polite_requests_to_the_lamb(self):
        toys = accepted(lines("s79", 5)[3])
        for phrase in ("Nina, should I take the sheep or the ship?",
                       "Should I take a ship or a sheep, Nina?",
                       "Nina, which toy should I take, a sheep or a ship?"):
            self.assertIn(answer_key(phrase), toys)
        self.assertIn("nina did you mean a ship or a sheep", toys)
        self.assertIn("sorry should i take the ship or the sheep", toys)
        self.assertFalse({"is sam getting ship or sheep", "should i take ship or sheep"} & toys)
        requests = accepted(lines("s79", 6)[3])
        for phrase in ("Can you make that sound again, please?", "Could you do that again, please?",
                       "Can I hear that again?", "May I hear that sound again, please?",
                       "Could you please make that noise again?"):
            self.assertIn(answer_key(phrase), requests)
        self.assertTrue(toys.isdisjoint(requests))

    def test_hints_and_results_match_the_new_speaker_and_form(self):
        audit.check_story("g_two_red_boxes")
        labels = audit.read("module/g_two_red_boxes.json")["storyTranslations"]
        for task in [lines("s79", 3)[4], lines("s79", 5)[3], lines("s79", 6)[3]]:
            model = task["actions"][0]
            word, = script(task)["results"]["words"]
            self.assertEqual(word, {k: model[k] for k in ("name", "translates")})
            key = script(task)["mistakes"]["hint"]
            self.assertEqual(key, "✓ " + model["name"])
            self.assertEqual(labels[key], {t["lang"].split("-")[0]: key + " · " + t["name"]
                                            for t in model["translates"]})


class MidnightShift(unittest.TestCase):
    def test_every_way_to_light_the_four_paths(self):
        chapter = scene("s80", 5)
        self.assertIn("lighting", chapter["requiredStoryFeatures"])
        rows = chapter["items"]
        task, = (r for r in rows if "puzzle" in script(r))
        self.assertNotIn("replyActor", task)
        board = script(task)["puzzle"]
        self.assertEqual(board["kind"], "lighting")
        self.assertEqual((board["width"], board["height"]), (4, 4))
        paths = [(2, 3), (4, 5), (10, 11), (12, 13)]
        slots = sorted(set(range(16)) - set(board["walls"]))
        self.assertEqual(slots, sorted(itertools.chain(*paths)))
        valid = set()
        for selected in itertools.product([False, True], repeat=8):
            taps = tuple(itertools.compress(slots, selected))
            if light(board, taps) == (set(), False):
                valid.add(taps)
        self.assertEqual(valid, set(itertools.product(*paths)))
        self.assertIn(tuple(board["demo"]), valid)
        self.assertEqual(light(board, [2, 2]), (set(slots), False))
        self.assertEqual(script(task)["onMiss"], script(rows[rows.index(task) + 1])["id"])
        self.assertEqual(script(task)["mistakes"]["hint"], board["hint"])
        self.assertFalse(script(task)["mistakes"]["penalty"])

    def test_answer_before_the_bell_or_hear_bea_once(self):
        fifth = scene("s80", 5)
        self.assertTrue({"talk", "branch"} <= set(fifth["requiredStoryFeatures"]))
        owl, retry, bea, hats = fifth["items"][3:7]
        self.assertEqual((owl["actor"], owl["replyActor"], owl["dialogType"]), ("Owl", "Bea", "Talk"))
        self.assertEqual(script(owl)["onMiss"], script(retry)["id"])
        self.assertNotIn("next", script(owl))
        self.assertIs(after_reply(fifth["items"], owl), bea)
        self.assertEqual((bea["actor"], bea["name"]), ("Bea", "The Leaves!"))
        self.assertEqual({script(a)["next"] for a in owl["actions"]}, {script(hats)["id"]})
        self.assertIn("puts down the bell", hats["name"])
        self.assertTrue({"green hats", "the leaves do", "the green hats do"} <= accepted(owl))
        self.assertFalse({"the stars", "the suns", "all of them"} & accepted(owl))

    def test_advice_includes_a_new_action_and_the_right_time(self):
        question, prompt, retry, result = lines("s80", 6)[8:12]
        self.assertEqual(question["actor"], "Hedgehog")
        self.assertIn("When should I get up", question["name"])
        self.assertEqual((prompt["replyActor"], prompt["dialogType"], prompt["meta"]),
                         ("Bea", "Write", "sentenceCheck"))
        self.assertIn("what to do and when", prompt["name"])
        self.assertNotRegex(prompt["name"].lower(), r"sunrise|wake up|get up")
        self.assertEqual(script(prompt)["onMiss"], script(retry)["id"])
        self.assertIn("orange hats", retry["name"])
        self.assertIn("go to bed", result["name"])
        choices = accepted(prompt)
        self.assertEqual(len(choices), len(prompt["actions"]))
        self.assertTrue({"get up at sunrise", "wake up when the sun comes up", "wake up with the sun",
                         "wake up at sunrise please", "get up at sunrise tomorrow"} <= choices)
        self.assertFalse({"sunrise", "at sunrise", "wake up", "go to bed at sunrise",
                          "you go to bed at midnight", "wake up at midnight"} & choices)
        for answer in choices:
            self.assertRegex(answer, "get up|wake up|be up|be awake")
            self.assertRegex(answer, "sun|dawn|daybreak|first light")
        word, = script(prompt)["results"]["words"]
        key = script(prompt)["mistakes"]["hint"]
        self.assertEqual(key, "✓ " + word["name"])
        self.assertEqual(word["translates"], prompt["actions"][0]["translates"])
        labels = audit.read("module/g_moon_night_off.json")["storyTranslations"]
        self.assertEqual(labels[key], {t["lang"].split("-")[0]: key + " · " + t["name"]
                                       for t in word["translates"]})

    def test_the_bedtime_changes_with_the_speaker(self):
        self.assertEqual(list(sequence("g_moon_night_off")), ["choice", "words", "talk", "lighting", "write"])
        self.assertTrue(lines("s80", 4)[3]["bg"].endswith("/dark.webp"))
        self.assertEqual(accepted(lines("s80", 3)[5]), {"you go to bed at midnight"})
        for chapter, number, good, bad in [(5, 3, "The Leaves!", "The Stars!"),
                                           (6, 9, "You should get up at sunrise.", "At midnight.")]:
            task = lines("s80", chapter)[number]
            self.assertEqual(task["replyActor"], "Bea")
            self.assertNotIn("words", script(task))
            self.assertIn(answer_key(good), accepted(task))
            self.assertNotIn(answer_key(bad), accepted(task))
        final = scene("s80", 6)
        rows = final["items"]
        self.assertTrue(final["bg"].endswith("/dark.webp"))
        self.assertTrue(rows[1]["bg"].endswith("/door.webp"))
        self.assertTrue(rows[2]["bg"].endswith("/06.webp"))
        self.assertTrue(rows[-1]["bg"].endswith("/bed.webp"))
        self.assertIn("upside down", rows[-1]["name"])
