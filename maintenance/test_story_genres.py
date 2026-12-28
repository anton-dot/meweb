"""Player-facing invariants for the three genre stories, including drafts."""
import unittest

import check_story_translations as audit


WAITER = "g_the_worlds_worst_waiter"
CADETS = "g_starship_academy"
SHIFT = "g_night_shift"


def scenes(key):
    module = audit.read(f"module/{key}.json")
    for chapter in module["storyChapters"]:
        for activity in chapter["activities"]:
            route = activity["rUrl"]
            yield route, audit.read(f"story/{module['dpath']}/dlg/{route}.json")


def has_task(line):
    return bool(line.get("actions") or line.get("story", {}).get("search"))


class GenreStories(unittest.TestCase):
    def assert_asset(self, path):
        self.assertTrue(path.startswith("/") and ".." not in path.split("/"), path)
        self.assertGreater((audit.ROOT / path[1:]).stat().st_size, 0)

    def test_modules_media_and_localizations(self):
        cards = {a["rUrl"]: a for c in audit.read("module/stories.json")["cats"]
                 for a in c["activities"]}
        for key in (WAITER, CADETS, SHIFT):
            audit.check_story(key)  # In-progress stories are skipped by the catalog check.
            module = audit.read(f"module/{key}.json")
            self.assert_asset(module["apath"])
            self.assert_asset(module["startMap"]["image"])
            features = set()
            for route, scene in scenes(key):
                with self.subTest(story=key, route=route):
                    features.update(scene["requiredStoryFeatures"])
                    self.assert_asset(scene["bg"])
                    cast = {actor["id"]: actor["image"] for actor in scene["actors"]}
                    self.assertEqual(len(cast), len(scene["actors"]))
                    for portrait in cast.values():
                        self.assert_asset(portrait)
                    for line in scene["items"]:
                        if line.get("actor"):
                            self.assertIn(line["actor"], cast)
                        if line.get("image"):
                            self.assert_asset(line["image"])
                        if line.get("actions"):
                            self.assertIn(line["replyActor"], cast)
                        else:
                            self.assertNotIn("replyActor", line)
                        for cue in line.get("optionalCardEffects", {}).values():
                            if cue["target"] == "item":
                                self.assertTrue(line.get("image"))
            self.assertEqual(features, set(module["requiredStoryFeatures"]))
            self.assertEqual(features, set(cards[key]["requiredStoryFeatures"]))
            self.assertTrue(features.isdisjoint({"cardEffects", "cardTargets", "cardTiming"}))

    def test_reactions_do_not_gate_the_successful_path(self):
        for key in (WAITER, CADETS, SHIFT):
            for route, scene in scenes(key):
                lines = scene["items"]
                with self.subTest(story=key, route=route):
                    for i, line in enumerate(lines):
                        if not has_task(line):
                            continue
                        label = line["story"]["onMiss"]
                        reaction, = [x for x in lines if x.get("story", {}).get("id") == label]
                        self.assertFalse(has_task(reaction))
                        self.assertEqual(reaction["story"], {"id": label})
                        self.assertIs(lines[i + 1], reaction)
                        self.assertLess(i + 2, len(lines))  # consequence after a correct reply
                        if line.get("actions"):
                            self.assertTrue(any(a["isCorrect"] for a in line["actions"]))

    def test_independent_replies_and_quiet_endings(self):
        checks = {
            WAITER: ("Boy", {"Can I have a pencil, please?", "Could I have a pencil instead, please?"}),
            CADETS: ("Jo", {"Could you repeat the distance?", "How far away are you?"}),
            SHIFT: ("Tessa", {"It can’t be your wheel.", "It cannot be your wheel."}),
        }
        for key, (role, examples) in checks.items():
            with self.subTest(story=key):
                chapters = [scene["items"] for _, scene in scenes(key)]
                self.assertFalse(any(map(has_task, chapters[-1])))
                task, = [x for chapter in chapters for x in chapter
                         if x.get("meta") == "sentenceCheck"]
                self.assertEqual(task["dialogType"], "Write")
                self.assertEqual(task["replyActor"], role)
                self.assertNotIn("words", task["story"])
                self.assertEqual(task["story"]["mistakes"]["hintAfter"], 2)
                answers = {a["name"] for a in task["actions"] if a["isCorrect"]}
                self.assertTrue(examples <= answers, examples - answers)
                self.assertFalse(any(a.lower() in task["name"].lower() for a in answers))

    def test_camera_board(self):
        board, = [x["story"]["search"] for _, scene in scenes(SHIFT)
                  for x in scene["items"] if "search" in x.get("story", {})]
        self.assert_asset(board["image"])
        self.assertEqual(board["targets"], ["ducklings"])
        # Centers of the three ducklings and the adult in the 406 px camera still.
        def hits(x, y):
            return [s["id"] for s in board["spots"]
                    if s["x"] <= x < s["x"] + s["w"] and s["y"] <= y < s["y"] + s["h"]]
        for point in [(154, 210), (184, 202), (212, 192)]:
            self.assertEqual(hits(*point), ["ducklings"])
        self.assertEqual(hits(260, 162), ["mother"])
