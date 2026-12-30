"""OZ Network fixtures for the map player and the separate 3D campaign."""
import itertools
import json
import math
import re
import unittest
from collections import Counter

import check_story_translations as audit


def key(value):
    return " ".join(re.sub("[^a-z0-9' ]", "", value.lower().replace("’", "'")).split())


def script(item):
    return item.get("story", {})


class OzNetwork(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.module = audit.read("module/g_oz_a2.json")
        cls.card, = (a for group in audit.read("module/stories.json")["cats"]
                     for a in group["activities"] if a["rUrl"] == "g_oz_a2")
        cls.scenes = {}
        for c, chapter in enumerate(cls.module["storyChapters"], 1):
            for j, entry in enumerate(chapter["activities"], 1):
                cls.scenes[c, j] = audit.read("story/oz1/dlg/" + entry["rUrl"] + ".json")

    def asset(self, name):
        self.assertTrue(name.startswith("/") and ".." not in name.split("/"), name)
        self.assertGreater((audit.ROOT / name[1:]).stat().st_size, 0)

    def test_catalog_and_map(self):
        audit.check_story("g_oz_a2")
        self.assertEqual(self.card["level"], "A2")
        for field in ("inProgress", "fordev"):
            self.assertNotIn(field, self.card)
        for field in ("name", "description", "learningFocus", "category", "translates",
                      "minStoryEngine", "requiredStoryFeatures"):
            self.assertEqual(self.card[field], self.module[field])
        self.assertEqual(self.module["minStoryEngine"], 5)
        self.assertTrue(self.module["journal"])
        self.assertEqual(self.module["dpath"], "oz1")
        panel = self.module["startMap"]
        for uri in (self.card["img"], panel["image"], self.module["apath"]):
            self.asset(uri)
        points = panel["points"]
        self.assertEqual(len(points), 10)
        for i, (pt, chapter) in enumerate(zip(points, self.module["storyChapters"])):
            self.assertEqual(pt["name"], str(i))
            self.assertEqual(pt["translates"], chapter["translates"])
            self.asset(chapter["bgimg"])
            for j, entry in enumerate(chapter["activities"], 1):
                scene = self.scenes[i + 1, j]
                self.assertEqual(entry["name"], scene["name"])
                self.assertEqual(entry["translates"], scene["translations"])
                self.asset(entry["img"])
        for width in (180, 240, 320, 768, 1200):
            scale = width / panel["imageW"]
            size = min(82, max(30, 72 * scale))
            for p, q in itertools.combinations(points, 2):
                self.assertGreater(math.hypot(p["pointX"] - q["pointX"],
                                              p["pointY"] - q["pointY"]) * scale, size)

    def test_legacy_routes_are_separate(self):
        old, new = [], []
        for chapters, target in ((self.module["cats"], old), (self.module["storyChapters"], new)):
            self.assertEqual([len(c["activities"]) for c in chapters], [1,11,10,8,7,9,9,8,6,6])
            for c in chapters:
                target.extend(a["rUrl"] for a in c["activities"])
            self.assertEqual(len(set(target)), 75)
        self.assertEqual(old[0], "loc1/yellow-pathway-full")
        self.assertTrue(set(old).isdisjoint(new))
        for path in old:
            audit.check_dialog(f"story/oz1/dlg/{path}.json")

    def test_cast_audio_and_stage(self):
        features, sounds = set(), set()
        for part, scene in self.scenes.items():
            self.asset(scene["bg"])
            features.update(scene["requiredStoryFeatures"])
            self.assertEqual(scene["minStoryEngine"], self.module["minStoryEngine"])
            cast = {a["id"]: a for a in scene["actors"]}
            self.assertEqual(len(cast), len(scene["actors"]))
            for actor in cast.values():
                self.asset(actor["image"])
                self.assertIn(actor["name"], self.module["storyTranslations"])
                self.assertIn(actor["sex"], ("m", "f"))
            stage = None
            for item in scene["items"]:
                s = script(item)
                if item["actor"]:
                    self.assertIn(item["actor"], cast)
                for k in ("bg", "image"):
                    if item.get(k):
                        self.asset(item[k])
                if "stage" in s:
                    self.assertIn("stage", scene["requiredStoryFeatures"])
                    if stage is None or not s["stage"]:
                        stage = set()
                    for cue in s["stage"]:
                        who = cue["actor"]
                        self.assertIn(who, cast)
                        if "image" in cue:
                            self.asset(cue["image"])
                        if "exit" in cue:
                            stage.remove(who)
                        else:
                            stage.add(who)
                    self.assertLessEqual(len(stage), 3)
                if item["actions"]:
                    who = item["replyActor"]
                    self.assertIn(who, cast)
                    self.assertFalse(cast[who]["isRight"])
                    if stage is not None:
                        self.assertIn(who, stage)
                audio = s.get("audio", {})
                if audio.get("music"):
                    self.asset(audio["music"])
                if "effect" in audio:
                    sounds.add(audio["effect"])
                    self.asset("/story/oz1/audio/" + audio["effect"])
        self.assertEqual(features, set(self.card["requiredStoryFeatures"]))
        self.assertEqual(sounds, {p.name for p in (audit.ROOT / "story/oz1/audio").glob("*.mp3")})
        self.assertNotIn("Tyne", {a["id"] for a in self.scenes[9, 6]["actors"]})
        last = self.scenes[10, 5]
        self.assertTrue(last["items"][7]["bg"].endswith("10_reunion.webp"))
        self.assertEqual(script(last["items"][7])["stage"], [])
        self.assertTrue(all(a["image"].endswith("_school.webp") for a in last["actors"]
                            if a["id"] in ("Sister", "Lexi")))

    def play(self, contact, message, start=(1, 1), retry=False, resume=False):
        """Walk the JSON with persistent decisions, skipping reaction-only labels."""
        memory, journal, trail, questions = {}, {}, [], Counter()
        for part, scene in self.scenes.items():
            if part < start:
                continue
            lines = scene["items"]
            labels = {script(x)["id"]: i for i, x in enumerate(lines) if "id" in script(x)}
            self.assertEqual(len(labels), sum("id" in script(x) for x in lines))
            replies = {script(x)["onMiss"] for x in lines if "onMiss" in script(x)}
            i, visits = 0, set()
            while i < len(lines):
                self.assertNotIn(i, visits)
                visits.add(i)
                row = lines[i]
                s = script(row)
                i += 1
                if s.get("id") in replies:
                    continue
                if "condition" in s:
                    test = s["condition"]
                    self.assertIn(test["operator"], ("==", "!="))
                    equal = memory.get(test["variable"], "") == test["value"]
                    if equal != (test["operator"] == "=="):
                        continue
                trail.append((part, row["name"]))
                if "journal" in s:
                    note = s["journal"]
                    self.assertNotIn(note["id"], journal)
                    journal[note["id"]] = note["text"]
                target = s.get("next")
                options = row["actions"]
                if options and options[0].get("countsAsAnswer") is False:
                    choice = {(2, 8): contact, (6, 7): message}[part]
                    self.assertEqual(len(options), 2)
                    for a in options:
                        self.assertTrue(a["isCorrect"])
                        self.assertEqual(a["score"], 0)
                        self.assertFalse(a["countsAsAnswer"])
                    selected, = (a for a in options if script(a)["next"] == choice)
                    target = script(selected)["next"]
                    memory.update(script(selected)["set"])
                    questions["personal"] += 1
                elif options:
                    kind = "write" if row["dialogType"] == "Write" else "tiles" if "words" in s else "read"
                    questions[kind] += 1
                    correct = [a for a in options if a["isCorrect"]]
                    self.assertTrue(correct)
                    self.assertTrue(all(a["score"] == 1 for a in correct))
                    if kind == "read":
                        self.assertTrue(any(not a["isCorrect"] and not a["score"] for a in options))
                    if kind == "tiles":
                        self.assertEqual(" ".join(s["words"]), correct[0]["name"])
                    if retry:
                        response = lines[labels[s["onMiss"]]]
                        self.assertFalse(response["actions"])
                        self.assertEqual(set(script(response)), {"id"})
                        self.assertEqual(s["mistakes"]["limit"], 0)
                        self.assertFalse(s["mistakes"]["penalty"])
                        self.assertEqual(s["mistakes"]["hintAfter"], 2)
                        hint = s["mistakes"]["hint"]
                        self.assertIn(hint, self.module["storyTranslations"])
                        self.assertIn(correct[0]["name"], hint)
                    self.assertEqual(s["results"]["words"][0]["name"], correct[0]["name"])
                if target:
                    self.assertNotIn(target, replies)
                    i = labels[target]
                if resume:
                    self.assertIn("resume", scene["requiredStoryFeatures"])
                    memory, journal, i = json.loads(json.dumps([memory, journal, i]))
        return trail, journal, questions

    def test_all_routes_and_saved_decisions(self):
        seen = set()
        for contact, message in itertools.product(("box", "mic"), ("seat", "laugh")):
            route = self.play(contact, message)
            self.assertEqual(route, self.play(contact, message, retry=True, resume=True))
            trail, journal, tasks = route
            self.assertEqual(tasks, {"read": 9, "tiles": 5, "write": 5, "personal": 2})
            self.assertEqual(len(journal), 13)
            self.assertEqual(len(set(part for part, _ in trail)), 75)
            self.assertEqual(trail[-1][1], "I said I'd come home with you.")
            self.assertEqual(((8, 4), "I found Mia!") in trail, contact == "mic")
            self.assertEqual(((8, 4), "Tap, tap. Eli kept his promise.") in trail, contact == "box")
            self.assertEqual(((10, 5), "Was I too loud?") in trail, contact == "mic")
            self.assertEqual(((10, 5), "Eli puts Lexi's pen back on her desk.") in trail, contact == "box")
            self.assertEqual(((10, 6), "Always.") in trail, message == "seat")
            self.assertEqual(((10, 6), "Mia snorts. So does Lexi.") in trail, message == "laugh")
            seen.update(trail)
        for part, scene in self.scenes.items():
            for line in scene["items"]:
                if not script(line).get("id", "").startswith("retry"):
                    self.assertIn((part, line["name"]), seen)
        for start in ((8, 4), (10, 5), (10, 6)):
            trail, _, _ = self.play(None, None, start=start)
            self.assertEqual(trail[-1][1], "I said I'd come home with you.")
            self.assertFalse(any("I got your message" in text for _, text in trail))

    def test_new_questions_and_signals(self):
        samples = {
            (4, 3): ("What did you see in the mirror?", "What did you saw in the mirror?"),
            (6, 5): ("Did you hear a break between the taps?", "Did you heard a pause?"),
            (9, 5): ("Let go if the light turns blue.", "If the light turns pink, let go."),
            (10, 2): ("Did you change the first rule?", "Did you changed the first rule?"),
            (10, 3): ("If you hear one tap, turn the light blue.", "If you hear two taps, turn the light blue."),
        }
        prior = set()
        for part, scene in self.scenes.items():
            for item in scene["items"]:
                if item["dialogType"] == "Write":
                    self.assertEqual(item["meta"], "sentenceCheck")
                    answers = {key(a["name"]) for a in item["actions"] if a["isCorrect"]}
                    self.assertEqual(len(answers), len(item["actions"]))
                    good, bad = samples[part]
                    self.assertIn(key(good), answers)
                    self.assertNotIn(key(bad), answers)
                    self.assertNotIn(key(good), prior)
                    self.assertNotIn(key(good), key(item["name"]))
                    if part == (10, 3):
                        self.assertIn(key("When you hear one tap, turn the light blue."), answers)
                        self.assertTrue(all("blue" in ans and "two" not in ans for ans in answers))
                prior.update(key(x["name"]) for x in [item, *item["actions"]])

    def test_recording_and_knock_pattern(self):
        call = self.scenes[1, 1]["items"][9]
        for c, j, i in [(2,9,4), (5,4,1), (5,4,4), (7,7,1)]:
            line = self.scenes[c, j]["items"][i-1]
            for field in ("name", "actor", "translates"):
                self.assertEqual(call[field], line[field])
        for part, sounds in [((6, 5), ["three.mp3"]), ((6, 6), ["two.mp3", "one.mp3"]),
                             ((10, 4), ["two.mp3", "one.mp3", "switch.mp3"])]:
            cues = [script(line)["audio"] for line in self.scenes[part]["items"]
                    if "effect" in script(line).get("audio", {})]
            self.assertEqual([cue["effect"] for cue in cues], sounds)
            if sounds[0] == "two.mp3":
                self.assertGreater(cues[0]["pauseMs"], 900)


if __name__ == "__main__":
    unittest.main()
