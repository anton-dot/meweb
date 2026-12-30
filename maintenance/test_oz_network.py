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


def miss_targets(row):
    # ME Story 5 supports a fallback, a map by first bad tile and
    # individual answers that route a known mistake to a specific line.
    miss = script(row).get("onMiss")
    targets = set()
    if isinstance(miss, dict):
        targets.update(miss.values())
    elif miss:
        targets.add(miss)
    targets.update(script(a)["onMiss"] for a in row["actions"] if "onMiss" in script(a))
    return targets


def tile_reply(row, selection):
    """Resolve a builder mistake in the same priority order as StoryPlay."""
    miss = script(row)["onMiss"]
    if isinstance(miss, str):
        return miss
    text = " ".join(selection)
    if text in miss:
        return miss[text]
    solutions = [a["name"].lower() + " " for a in row["actions"] if a["isCorrect"]]
    for i, tile in enumerate(selection, 1):
        prefix = " ".join(selection[:i]).lower() + " "
        if not any(answer.startswith(prefix) for answer in solutions):
            return miss.get(tile, miss["*"])
    return miss["*"]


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

    def test_meanings_are_not_locale_codes(self):
        for part, scene in self.scenes.items():
            for line in scene["items"]:
                for entry in [line, *line["actions"]]:
                    for label in entry["translates"]:
                        self.assertNotIn(label["name"].strip(), {label["lang"], label["lang"][:2]},
                                         (part, entry["name"], label["lang"]))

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
                if item["actions"] and (item.get("meta") == "practiceMenu" or part == (6, 6)):
                    self.assertNotIn("replyActor", item)
                elif item["actions"]:
                    who = item["replyActor"]
                    self.assertIn(who, cast)
                    self.assertFalse(cast[who]["isRight"])
                    if stage is not None:
                        self.assertIn(who, stage)
                for option in item["actions"]:
                    effect = script(option).get("audio", {}).get("effect")
                    if effect:
                        self.asset("/story/oz1/audio/" + effect)
                        sounds.add(effect)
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

    def play(self, contact, message, start=(1, 1), retry=False, resume=False,
             interrupt=False, practice=False, skip_gate=False, skip_mia=False):
        """Walk the JSON with persistent decisions, skipping reaction-only labels."""
        memory, journal, trail, questions = {}, {}, [], Counter()
        for part, scene in self.scenes.items():
            if part < start:
                continue
            lines = scene["items"]
            labels = {script(x)["id"]: i for i, x in enumerate(lines) if "id" in script(x)}
            self.assertEqual(len(labels), sum("id" in script(x) for x in lines))
            replies = set().union(*(miss_targets(x) for x in lines))
            self.assertEqual(replies, {label for label in labels if label.startswith("retry")})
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
                if retry and "onMiss" in s:
                    responses = [lines[labels[label]] for label in miss_targets(row)]
                    self.assertTrue(responses)
                    for response in responses:
                        self.assertFalse(response["actions"])
                        self.assertEqual(set(script(response)), {"id"})
                        self.assertEqual(response["dialogType"], "Normal")
                    self.assertEqual(s["mistakes"]["limit"], 0)
                    self.assertFalse(s["mistakes"]["penalty"])
                    self.assertEqual(s["mistakes"]["hintAfter"], 2)
                    hint = s["mistakes"]["hint"]
                    self.assertIn(hint, self.module["storyTranslations"])
                    for response in responses:
                        self.assertNotIn(response["name"], hint)
                if "puzzle" in s or "search" in s:
                    self.assertEqual(options, [])
                    self.assertIn("onMiss", s)
                    self.assertEqual(s["mistakes"]["kind"], "game")
                    questions[s["puzzle"]["kind"] if "puzzle" in s else "search"] += 1
                elif options and part == (6, 6):
                    self.assertEqual(s["mistakes"]["kind"], "game")
                    self.assertTrue(all(not a["score"] and not a["countsAsAnswer"] for a in options))
                    questions["tap"] += 1
                elif options and options[0].get("countsAsAnswer") is False:
                    self.assertEqual(len(options), 2)
                    for a in options:
                        self.assertTrue(a["isCorrect"])
                        self.assertEqual(a["score"], 0)
                        self.assertFalse(a["countsAsAnswer"])
                    if row.get("meta") == "practiceMenu":
                        self.assertEqual(s["id"], "practiceLink")
                        self.assertEqual(script(options[0]), {"next": "@end"})
                        self.assertNotIn("story", options[1])
                        target = script(options[int(practice)]).get("next")
                    else:
                        choice = {(2, 8): contact, (6, 7): message,
                                  (8, 4): "restart" if interrupt else "paw"}[part]
                        selected, = (a for a in options if script(a)["next"] == choice)
                        target = script(selected)["next"]
                        memory.update(script(selected).get("set", {}))
                        questions["personal"] += 1
                elif options:
                    kind = row["dialogType"].lower()
                    if kind == "normal":
                        kind = "tiles" if "words" in s else "read"
                    self.assertIn("onMiss", s)
                    self.assertEqual(s["mistakes"]["kind"], "language")
                    correct = [a for a in options if a["isCorrect"]]
                    self.assertTrue(correct)
                    self.assertTrue(all(a["score"] == 1 for a in correct))
                    self.assertIn(correct[0]["name"], s["mistakes"]["hint"])
                    if kind == "read":
                        self.assertTrue(any(not a["isCorrect"] and not a["score"] for a in options))
                    if kind == "tiles":
                        pool = list(s["words"])
                        if isinstance(s["onMiss"], dict):
                            self.assertIn("*", s["onMiss"])
                            for tile in s["onMiss"].keys() - {"*"}:
                                pool.remove(tile)
                        self.assertEqual(" ".join(pool), correct[0]["name"])
                    if kind not in ("write", "talk"):
                        self.assertEqual(s["results"]["words"][0]["name"], correct[0]["name"])
                    if kind == "talk" and (skip_gate if part == (9, 2) else skip_mia):
                        continue
                    questions[kind] += 1
                    target = script(correct[0]).get("next", target)
                if target == "@end":
                    self.assertEqual(part, (10, 6))
                    break
                if target:
                    self.assertNotIn(target, replies)
                    i = labels[target]
                if resume:
                    self.assertIn("resume", scene["requiredStoryFeatures"])
                    memory, journal, i = json.loads(json.dumps([memory, journal, i]))
        return trail, journal, questions

    def test_all_routes_and_saved_decisions(self):
        seen = set()
        routes = itertools.product(("box", "mic"), ("seat", "laugh"),
                                   (False, True), (False, True), (False, True), (False, True))
        for contact, message, interrupt, practice, skip_gate, skip_mia in routes:
            if not practice and skip_mia:
                continue
            choices = dict(interrupt=interrupt, practice=practice, skip_gate=skip_gate,
                           skip_mia=skip_mia)
            route = self.play(contact, message, **choices)
            self.assertEqual(route, self.play(contact, message, retry=True, resume=True, **choices))
            trail, journal, tasks = route
            self.assertEqual(tasks, Counter(
                read=10, tiles=6, write=6 + 2 * practice, personal=3, tap=1,
                letter=2, search=1, partner=1,
                talk=int(not skip_gate) + int(practice and not skip_mia)))
            self.assertEqual(len(journal), 16)
            self.assertIn(((7, 8), "Ask the Bug where he dropped the missing piece."), trail)
            self.assertIn(((7, 9), "It fell into the Null Zone. Take the stairs."), trail)
            if interrupt:
                self.assertEqual(trail.count(((8, 4), "I found Mia!")), 2 if contact == "mic" else 0)
                self.assertEqual(trail.count(((8, 4), "Tap, tap. Eli kept his promise.")),
                                 2 if contact == "box" else 0)
            self.assertEqual(len(set(part for part, _ in trail)), 75)
            self.assertEqual(trail[-1][1], 'Wait. Ask her to say “banana.”' if practice
                             else "I said I'd come home with you.")
            self.assertEqual(trail.count(((8, 4), "Mia's here at your desk. She can hear you.")),
                             1 + interrupt)
            self.assertEqual(((9, 2), "Until someone answers from outside. We found the rest.")
                             in trail, skip_gate)
            self.assertEqual(((10, 6), "Did you see it yesterday?") in trail,
                             practice and skip_mia)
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

    def test_language_credit_follows_the_matched_answer(self):
        past, condition = "Past question with did", "Instruction or request with if"
        samples = {
            (4, 3): ("What did you see in the mirror?", "What did you saw in the mirror?"),
            (6, 5): ("Did you hear a break between the taps?", "Did you heard a pause?"),
            (7, 8): ("Where did you drop it?", "Where did you dropped it?"),
            (9, 2): ("When we get an answer from outside.", "When someone answers inside."),
            (9, 5): ("Let go if the light turns blue.", "If the light turns pink, let go."),
            (10, 2): ("Did you change the first rule?", "Did you changed the first rule?"),
            (10, 3): ("If you hear one tap, turn the light blue.", "If you hear two taps, turn the light blue."),
        }
        school = iter([("Where did you leave it?", "Where did you left it?"),
                       ("Did you see it yesterday?", "Did you saw it yesterday?"),
                       ("Call me if you find it.", "Call me if you lose it.")])
        prior = set()
        for part, scene in self.scenes.items():
            for item in scene["items"]:
                if item["dialogType"] in ("Write", "Talk"):
                    if item["dialogType"] == "Write":
                        self.assertEqual(item["meta"], "sentenceCheck")
                    self.assertNotIn("results", script(item))
                    answers = {key(a["name"]): a for a in item["actions"] if a["isCorrect"]}
                    keys = [key(a["name"]) for a in item["actions"]]
                    self.assertEqual(len(set(keys)), len(keys))
                    if item["dialogType"] == "Talk":
                        self.assertEqual(len({k.replace(" ", "") for k in keys}), len(keys))
                    for a in item["actions"]:
                        if a["isCorrect"]:
                            continue
                        self.assertEqual(a["score"], 0)
                        self.assertEqual(set(script(a)), {"onMiss"})
                        self.assertNotIn(key(a["name"]), answers)
                    good, bad = next(school) if part == (10, 6) else samples[part]
                    self.assertIn(key(good), answers)
                    self.assertNotIn(key(bad), answers)
                    self.assertNotIn(key(good), key(item["name"]))
                    if part != (9, 2):
                        self.assertFalse(prior.intersection(answers))
                    for text, action in answers.items():
                        result = script(action)["results"]
                        self.assertEqual(result["words"], [{"name": action["name"],
                                                           "translates": action["translates"]}])
                        expected = []
                        if re.search(r"\b(did|where'd|what'd)\b", text):
                            expected = [past]
                        elif "if" in text.split() and (part in ((9, 5), (10, 3))
                                                      or good.startswith("Call me")):
                            expected = [condition]
                        self.assertEqual(result.get("grammar", []), expected, text)
                    if part == (7, 8):
                        self.assertIn("where'd you drop it", answers)
                        self.assertIn("where did you lose it", answers)
                        for phrase in ("where is it", "could you tell me where you dropped it"):
                            self.assertNotIn("grammar", script(answers[phrase])["results"])
                    if part == (9, 2):
                        self.assertEqual({script(a)["next"] for a in answers.values()}, {"heardRule"})
                    if part == (9, 5):
                        self.assertIn("hold the gate until the light turns blue", answers)
                        self.assertIn("don't let go until the light turns blue", answers)
                    if part == (10, 3):
                        self.assertIn(key("When you hear one tap, turn the light blue."), answers)
                        self.assertTrue(all("blue" in ans and "two" not in ans for ans in answers))
                    if good.startswith("Did you see"):
                        self.assertEqual({script(a)["next"] for a in answers.values()}, {"piano"})
                        self.assertIn("do you remember if you saw it yesterday", answers)
                        self.assertTrue(all("yesterday" in text for text in answers))
                    if good.startswith("Call me"):
                        self.assertIn("when you find it call me", answers)
                prior.update(key(x["name"]) for x in [item, *item["actions"]])

    def test_learn_before_writing(self):
        route, journal, _ = self.play("box", "seat", practice=True)
        prompts = [text for _, text in route]
        for part, sample in [((2, 4), "Did she take her headset off?"),
                             ((2, 5), "Where did she go?"),
                             ((3, 9), "Did you see his face?"),
                             ((5, 2), "What did you lose?")]:
            row, = (r for r in self.scenes[part]["items"] if r["actions"])
            self.assertEqual(row["replyActor"], "Lexi")
            self.assertIn(sample, [a["name"] for a in row["actions"] if a["isCorrect"]])
        self.assertLess(prompts.index("Did you see Mia before I put on my headset?"),
                        prompts.index("Ask Tyne if he saw the lion's face. Leave one word out."))
        self.assertIn("Did she go home?", journal["ozWhereDid"])
        self.assertIn("Where did she go?", journal["ozWhereDid"])
        self.assertIn("Why did you turn Buzz off?", journal["ozWhyDid"])
        self.assertIn("Wait if the light is red.", journal["ozIf"])
        seen = set()
        for scene in self.scenes.values():
            for row in scene["items"]:
                if script(row).get("id", "").startswith("retry"):
                    continue
                if row.get("meta") == "sentenceCheck":
                    for answer in row["actions"]:
                        if answer["isCorrect"]:
                            self.assertNotIn(key(answer["name"]), seen)
                if "journal" in script(row):
                    note = script(row)["journal"]
                    for line in note["text"].splitlines():
                        seen.update(key(x) for x in line.split(" — "))
                seen.add(key(row["name"]))
                if row["dialogType"] == "Normal":
                    seen.update(key(a["name"]) for a in row["actions"])

    def test_first_wrong_tile_gets_help(self):
        for part, wrong, label in [((3, 7), "the red button.", "retryRedButton"),
                                   ((3, 9), "saw", "retrySaw"),
                                   ((5, 2), "lost?", "retryLost")]:
            row, = (r for r in self.scenes[part]["items"] if r["actions"])
            pool = script(row)["words"]
            self.assertIn("Leave one", row["name"])
            self.assertEqual(tile_reply(row, [pool[0], wrong]), label)
            self.assertEqual(tile_reply(row, [pool[1]]), script(row)["onMiss"]["*"])
            # The player may submit a proper subset. The unused tile is never required.
            solutions = [a["name"] for a in row["actions"] if a["isCorrect"]]
            possible = [seq for n in range(1, len(pool) + 1)
                        for seq in itertools.permutations(pool, n) if " ".join(seq) in solutions]
            self.assertEqual(len(possible), 1)
            self.assertEqual(Counter(pool) - Counter(possible[0]), Counter([wrong]))

    def test_targeted_errors_do_not_advance(self):
        examples = [
            ((4, 3), "What did you saw in the mirror?", "retryMirrorSee", "see"),
            ((4, 3), "What you saw?", "retryMirrorOrder", "did"),
            ((6, 5), "Did you heard a pause?", "retryPauseHear", "hear"),
            ((7, 8), "Where did you dropped it?", "retryPieceDrop", "drop"),
            ((9, 5), "If the light will turn blue, let go.", "retryBlueIf", "will"),
            ((10, 2), "Did you changed the first rule?", "retryRuleChange", "change"),
            ((10, 3), "If you will hear one tap, turn it blue.", "retryTapIf", "will"),
            ((10, 6), "Where did you left it?", "retryHeadsetLeave", "leave"),
            ((10, 6), "Did you saw it yesterday?", "retryPianoSee", "see"),
            ((10, 6), "Did you see it?", "retryPianoDay", "yesterday"),
            ((10, 6), "If you will find it, call me.", "retryFindIf", "will"),
        ]
        for part, answer, target, term in examples:
            lines = self.scenes[part]["items"]
            row, = (r for r in lines if any(key(a["name"]) == key(answer) for a in r["actions"]))
            match, = (a for a in row["actions"] if key(a["name"]) == key(answer.upper().rstrip("?.!")))
            self.assertFalse(match["isCorrect"])
            self.assertEqual(script(match), {"onMiss": target})
            self.assertNotEqual(script(row)["onMiss"], target)
            response, = (r for r in lines if script(r).get("id") == target)
            for lang in response["translates"]:
                self.assertIn(term, lang["name"].lower(), (part, target, lang["lang"]))

    def test_clues_and_actions(self):
        def at(part, field):
            values = [script(x)[field] for x in self.scenes[part]["items"] if field in script(x)]
            self.assertEqual(len(values), 1)
            return values[0]

        board = at((4, 5), "search")
        self.asset(board["image"])
        self.assertEqual(board["targets"], ["c"])
        right = 0
        for spot, name in zip(board["spots"], "abc", strict=True):
            self.assertEqual(spot["id"], name)
            self.assertGreaterEqual(spot["x"], right)
            right = spot["x"] + spot["w"]
            self.assertLessEqual(right, board["width"])
            self.assertLessEqual(spot["y"] + spot["h"], board["height"])
        texts = self.module["storyTranslations"]
        for part, model in [((5, 5), self.scenes[4, 4]["items"][0]),
                            ((10, 2), self.scenes[8, 6]["items"][2])]:
            parts = at(part, "puzzle")["parts"]
            self.assertEqual(len(set(parts)), 3)
            self.assertEqual(" ".join(parts), model["name"])
            for phrase in parts:
                self.assertIn(phrase, texts)
        cart = at((7, 3), "puzzle")
        self.assertEqual([(s["say"], s["answer"]) for s in cart["slots"]],
                         [("Turn right!", "Turn left!"), ("Slow down!", "Speed up!")])
        for slot in cart["slots"]:
            self.assertIn(slot["name"], texts)
            self.assertIn(slot["answer"], cart["options"])
        for option in cart["options"]:
            self.assertIn(option, texts)
        self.assertNotIn("three", self.scenes[7, 6]["name"].lower())
        self.assertTrue(all("timeout" not in script(r) for r in self.scenes[8, 4]["items"]))
        self.assertGreater(script(self.scenes[8, 4]["items"][-1])["audio"]["pauseMs"], 2000)

    def test_recording_and_knock_pattern(self):
        call = self.scenes[1, 1]["items"][9]
        for c, j, i in [(2,9,4), (5,4,1), (5,4,4), (7,7,1)]:
            line = self.scenes[c, j]["items"][i-1]
            for field in ("name", "actor", "translates"):
                self.assertEqual(call[field], line[field])
        knock, = (line for line in self.scenes[6, 6]["items"] if line["actions"])
        self.assertEqual({a["name"]: (a["isCorrect"], script(a)["audio"]["effect"])
                          for a in knock["actions"]},
                         {"Tap once.": (True, "one.mp3"), "Tap twice.": (False, "two.mp3"),
                          "Tap three times.": (False, "three.mp3")})
        for part, sounds in [((6, 5), ["three.mp3"]), ((6, 6), ["two.mp3"]),
                             ((10, 4), ["two.mp3", "one.mp3", "switch.mp3"])]:
            cues = [script(line)["audio"] for line in self.scenes[part]["items"]
                    if "effect" in script(line).get("audio", {})]
            self.assertEqual([cue["effect"] for cue in cues], sounds)
            if sounds[0] == "two.mp3":
                self.assertGreater(cues[0]["pauseMs"], 900)


if __name__ == "__main__":
    unittest.main()
