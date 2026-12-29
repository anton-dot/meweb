"""Regression checks for the story routes reviewed from batch 02 onward."""
import unittest

import check_story_translations as audit
from test_story_genres import answer_key, miss_labels, scenes


BATCH_TWO = (
    "g_impossible_journey", "g_last_passenger", "g_department_of_lost_things",
    "g_memory_thief", "g_mission_mars",
)


def written_answers(key, scene_id):
    return [{a["name"] for a in item["actions"] if a["isCorrect"]}
            for scene, data in scenes(key) if scene == scene_id for item in data["items"]
            if item["dialogType"] == "Write"]


class StoryBatches(unittest.TestCase):
    def asset(self, path):
        self.assertTrue(path.startswith("/story/"), path)
        self.assertNotIn("..", path.split("/"))
        self.assertGreater((audit.ROOT / path[1:]).stat().st_size, 0)

    def test_cast_media_and_compatibility(self):
        cards = {c["rUrl"]: c for group in audit.read("module/stories.json")["cats"]
                 for c in group["activities"]}
        for key in BATCH_TWO:
            audit.check_story(key)
            module = audit.read("module/" + key + ".json")
            features = set()
            self.asset(cards[key]["img"])
            self.asset(module["startMap"]["image"])
            if module.get("apath"):
                self.asset(module["apath"])
            self.assertEqual(cards[key]["minStoryEngine"], module["minStoryEngine"])
            self.assertEqual(len(module["startMap"]["points"]), len(module["storyChapters"]))
            for chapter in module["storyChapters"]:
                self.asset(chapter["bgimg"])
            for route, data in scenes(key):
                with self.subTest(story=key, scene=route):
                    features.update(data["requiredStoryFeatures"])
                    self.assertLessEqual(data["minStoryEngine"], module["minStoryEngine"])
                    self.asset(data["bg"])
                    cast = {x["id"]: x for x in data["actors"]}
                    self.assertEqual(len(cast), len(data["actors"]))
                    self.assertTrue(cast.keys() <= module["storyTranslations"].keys())
                    for actor in cast.values():
                        self.asset(actor["image"])
                    for item in data["items"]:
                        for field in ("image", "bg"):
                            if item.get(field):
                                self.asset(item[field])
                        if item.get("actor"):
                            self.assertIn(item["actor"], cast)
                        if item.get("actions"):
                            self.assertIn(item["replyActor"], cast)
                        else:
                            self.assertNotIn("replyActor", item)
                        effect = item.get("story", {}).get("audio", {}).get("effect")
                        if effect:
                            self.asset(f"/story/{module['dpath']}/audio/{effect}")
            self.assertEqual(features, set(module["requiredStoryFeatures"]))
            self.assertEqual(features, set(cards[key]["requiredStoryFeatures"]))

    def test_help_and_unassisted_replies(self):
        for key in BATCH_TWO:
            modes = set()
            for route, data in scenes(key):
                lines = data["items"]
                for n, item in enumerate(lines):
                    choices = item.get("actions", [])
                    if not choices or not any(a.get("countsAsAnswer", True) for a in choices):
                        continue
                    with self.subTest(story=key, scene=route, line=n):
                        script = item["story"]
                        targets = miss_labels(item)
                        self.assertTrue(targets)
                        retry = lines[n+1:n+1+len(targets)]
                        self.assertEqual({x["story"]["id"] for x in retry}, targets)
                        self.assertTrue(all(not x["actions"] for x in retry))
                        self.assertLess(n+1+len(targets), len(lines))
                        self.assertEqual(script["mistakes"]["hintAfter"], 2)
                        self.assertFalse(script["mistakes"].get("simplifyAfter"))
                        self.assertTrue(script["mistakes"]["hint"])
                        correct = {a["name"] for a in choices if a["isCorrect"]}
                        self.assertTrue(correct)
                        self.assertTrue(all(a["score"] == int(a["isCorrect"]) for a in choices))
                        if item["dialogType"] == "Write":
                            modes.add("write")
                            self.assertEqual(item["meta"], "sentenceCheck")
                            self.assertNotIn("words", script)
                            self.assertGreater(len(correct), 1)
                            self.assertTrue({answer_key(x) for x in correct}.isdisjoint(
                                answer_key(x["name"]) for x in lines[:n+1]))
                        elif "words" in script:
                            modes.add("sentence")
                            self.assertIn(" ".join(script["words"]), correct)
                        else:
                            modes.add("recognition")
                            self.assertTrue(any(not a["isCorrect"] for a in choices))
            self.assertEqual(modes, {"recognition", "sentence", "write"}, key)

    def test_both_paths_return_the_laugh_and_keep_the_two_replies(self):
        chapters = dict(scenes("g_department_of_lost_things"))
        lines = chapters["03-scene"]["items"]
        positions = {l["story"]["id"]: i for i, l in enumerate(lines) if "id" in l.get("story", {})}
        for choice in lines[0]["actions"]:
            self.assertFalse(choice["countsAsAnswer"])
            self.assertEqual(choice["score"], 0)
            state = choice["story"]["set"]
            cursor = choice["story"]["next"]
            path = []
            while cursor:
                self.assertNotIn(cursor, path)
                path.append(cursor)
                cursor = lines[positions[cursor]]["story"].get("next")
            self.assertEqual(path[-1], "teacher")
            self.assertEqual(path[0], state["dlLaugh"])
            # Use only the saved choice when visiting the later scene.
            callbacks = []
            writes = []
            for name in ("07-scene", "08-scene"):
                for line in chapters[name]["items"]:
                    condition = line.get("story", {}).get("condition")
                    if condition:
                        self.assertEqual(condition["operator"], "==")
                        if state[condition["variable"]] != condition["value"]:
                            continue
                        callbacks.append(line["name"])
                    if line["dialogType"] == "Write":
                        writes.append(name)
            self.assertEqual(len(callbacks), 1)
            self.assertIn("teacher" if path[0] == "borrow" else "jar shut", callbacks[0])
            self.assertEqual(writes, ["07-scene", "08-scene"])

    def test_answers_carry_the_new_information(self):
        landing, = written_answers("g_impossible_journey", "11-scene")
        self.assertIn("I'm getting used to landing on both feet.", landing)
        invite, = written_answers("g_last_passenger", "08-scene")
        self.assertIn("Will you walk back here with me tomorrow?", invite)
        self.assertTrue(all("tomorrow" in a and ("here" in a or "back" in a) for a in invite))
        flock, = written_answers("g_department_of_lost_things", "07-scene")
        self.assertTrue(all("duck" in a for a in flock))
        guess, = written_answers("g_memory_thief", "06-scene")
        self.assertIn("You might have been sitting behind me.", guess)
        self.assertFalse(any("must have" in a for a in guess))
        charge, time = written_answers("g_mission_mars", "07-scene")
        self.assertTrue(all("battery" in a.lower() for a in charge))
        self.assertTrue(all("five" in a.lower() or "5" in a for a in time))
        self.assertFalse(any("15" in a for a in time))


if __name__ == "__main__":
    unittest.main()
