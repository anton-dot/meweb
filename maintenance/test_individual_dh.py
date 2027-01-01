"""Day 100. Keep the birdwatchers' field notes honest until the reveal."""
import itertools
import json
import unittest

import check_story_translations as audit
from story_actions import sequence
from test_story_actions import accepted, lines, scene, script
from test_story_genres import after_reply


KEY = "g_day_100"


class Day100(unittest.TestCase):
    def test_field_notes_teach_two_different_messages(self):
        audit.check_story(KEY)
        self.assertEqual(list(sequence(KEY)), "choice logicGrid words write write".split())
        first = lines("dh", 2)
        self.assertIn("might have moved", first[2]["name"])
        self.assertEqual(accepted(first[4]), {"this nest is empty"})
        self.assertIn("ever come back", first[5]["name"])
        tracks = lines("dh", 4)
        self.assertEqual(script(tracks[3])["audio"]["effect"], "clatter.mp3")
        self.assertEqual(tracks[3]["name"].lower().count("click"), 5)
        self.assertEqual(" ".join(script(tracks[7])["words"]), "I hear clicking. It could be a stork.")

        where = lines("dh", 6)[5]
        guess = lines("dh", 7)[2]
        for row in (where, guess):
            self.assertEqual((row["dialogType"], row["meta"]), ("Write", "sentenceCheck"))
            self.assertNotIn("words", script(row))
            self.assertEqual(len(accepted(row)), len(row["actions"]))
            self.assertNotIn(script(row)["mistakes"]["hint"][2:], row["name"])
        self.assertTrue({"there's a nest on your tractor", "the nest is on the red tractor",
                         "we saw a nest on the roof of your tractor"} <= accepted(where))
        self.assertFalse({"there might be a nest on the tractor", "the nest is near the tractor"}
                         & accepted(where))
        self.assertTrue({"there might be chicks in the nest", "the stork may be feeding its chicks",
                         "maybe it's feeding chicks", "we can't see inside but there could be chicks"}
                        <= accepted(guess))
        self.assertFalse({"there are chicks in the nest", "i see two chicks", "there are no chicks",
                          "the stork is feeding its chicks"} & accepted(guess))

    def test_sort_the_three_locations_before_following_the_tracks(self):
        module = audit.read("module/g_day_100.json")
        labels = module["storyTranslations"]
        rows = lines("dh", 3)
        self.assertIn("windmill", rows[1]["name"])
        self.assertIn("wind could", rows[2]["name"])
        self.assertIn("canal", rows[4]["name"])
        self.assertIn("tire tracks", rows[5]["name"])
        self.assertIn("backs of my pictures", rows[6]["name"])
        task, retry, route = rows[-3:]
        self.assertFalse(task["actions"])
        self.assertNotIn("replyActor", task)
        board = script(task)["puzzle"]
        self.assertEqual(board["kind"], "logicGrid")
        self.assertEqual(script(task)["onMiss"], script(retry)["id"])
        self.assertEqual(script(task)["mistakes"]["hint"], board["hint"])
        self.assertFalse(script(task)["mistakes"]["penalty"])
        self.assertIn("follow the tracks", route["name"])
        self.assertIs(after_reply(rows, task), route)
        obs, questions = board["tables"]
        self.assertEqual(board["demo"], obs["answer"] + questions["answer"])
        subjects = board["subjects"]
        for table in board["tables"]:
            self.assertEqual(sorted(table["answer"]), [0, 1, 2])
            for key in [*subjects, *table["options"], table["name"], board["hint"],
                        *(s + " · " + table["name"] for s in subjects)]:
                self.assertEqual(set(labels[key]), audit.LANGS)
        expected = {"Pole": ("Empty nest", "Will the storks return?"),
                    "Windmill": ("First feather", "Did the wind bring it?"),
                    "Canal": ("Tire tracks", "Where do they lead?")}
        for a, b in itertools.product(itertools.permutations(range(3)), repeat=2):
            actual = {place: (obs["options"][i], questions["options"][j])
                      for place, i, j in zip(subjects, a, b)}
            self.assertEqual(actual == expected, list(a + b) == board["demo"])

    def test_uma_retries_each_observation_before_the_pickup_is_canceled(self):
        for n, signal in ((2, "left the valley"), (4, "open door"), (6, "typing"), (7, "canceled")):
            with self.subTest(chapter=n):
                chapter = scene("dh", n)
                self.assertIn("resume", chapter["requiredStoryFeatures"])
                rows = chapter["items"]
                prompt, = (row for row in rows if row["actions"])
                self.assertEqual(prompt["replyActor"], "Uma")
                self.assertIn("Uma", {a["id"] for a in chapter["actors"] if a["image"]})
                retry = rows[rows.index(prompt) + 1]
                self.assertEqual(script(prompt)["onMiss"], script(retry)["id"])
                self.assertEqual(retry["actor"], "Ned")
                self.assertEqual(script(prompt)["mistakes"]["hintAfter"], 2)
                self.assertIn(signal, after_reply(rows, prompt)["name"])

    def test_only_the_adult_is_visible_during_the_exchange(self):
        module = audit.read("module/g_day_100.json")
        conversation = scene("dh", 7)
        chapter = module["storyChapters"][6]
        self.assertEqual(chapter["translates"], conversation["translations"])
        self.assertEqual(chapter["translates"], module["startMap"]["points"][6]["translates"])
        self.assertEqual(chapter["name"], chapter["activities"][0]["name"])
        self.assertEqual(conversation["bg"], chapter["bgimg"])
        self.assertTrue(all(a["image"].endswith("/message.webp") for a in conversation["actors"]))
        rows = conversation["items"]
        self.assertEqual(script(rows[0])["audio"]["effect"], "phone.mp3")
        self.assertIn("beak", rows[1]["name"])
        self.assertTrue(rows[1]["image"].endswith("/watch.webp"))
        self.assertIn("bring some rope", rows[4]["name"])
        self.assertTrue(rows[5]["image"].endswith("/07.webp"))
        self.assertNotIn(rows[5]["image"], json.dumps([chapter, conversation["actors"], rows[:5]]))
        end = scene("dh", 8)
        last = end["items"]
        self.assertEqual(end["bg"], rows[1]["image"])
        self.assertIn("Two little heads", last[2]["name"])
        self.assertTrue(last[2]["image"].endswith("/08.webp"))
        self.assertEqual(last[2]["optionalCardEffects"]["enter"]["type"], "iris")
        self.assertNotIn(last[2]["image"], json.dumps([module["storyChapters"], conversation,
                                                       end["actors"], last[:2]]))

    def test_uma_fills_the_last_page_for_neds_class(self):
        self.assertIn("ninety-nine pictures", lines("dh", 1)[-1]["name"])
        before = lines("dh", 2)[0]
        self.assertTrue(before["image"].endswith("/notebook.webp"))
        self.assertEqual(before["optionalCardEffects"]["enter"]["type"], "pageTurn")
        self.assertIn("camera away", lines("dh", 6)[0]["name"])
        last = lines("dh", 8)
        after = last[4]
        self.assertIn("sketches", after["name"])
        self.assertTrue(after["image"].endswith("/drawing.webp"))
        self.assertEqual(after["optionalCardEffects"]["enter"]["type"], "ink")
        for row, clip in ((before, "paper.mp3"), (after, "pencil.mp3")):
            self.assertEqual(script(row)["audio"]["effect"], clip)
            self.assertGreater(script(row)["audio"]["pauseMs"], row["optionalCardEffects"]["enter"]["durationMs"])
        self.assertEqual(last[-1]["bg"], after["image"])
        self.assertEqual(last[-1]["name"], "Twenty-nine for the kids. And one for me.")
