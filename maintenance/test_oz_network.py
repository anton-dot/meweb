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


def is_knock(row):
    return bool(row["actions"]) and script(row).get("mistakes", {}).get("kind") == "game"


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
        for chapters, target, sizes in (
            (self.module["cats"], old, [1, 11, 10, 8, 7, 9, 9, 8, 6, 6]),
            (self.module["storyChapters"], new, [1, 5, 4, 3, 4, 4, 5, 3, 3, 6]),
        ):
            self.assertEqual([len(c["activities"]) for c in chapters], sizes)
            for c in chapters:
                target.extend(a["rUrl"] for a in c["activities"])
            self.assertEqual(len(set(target)), sum(sizes))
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
                if item.get("bg", scene["bg"]).endswith("09_open.webp"):
                    # Tyne is already painted into the open doorway.
                    self.assertNotIn("Tyne", stage or ())
                    self.assertNotEqual(item["actor"], "Tyne")
                    self.assertNotEqual(item.get("replyActor"), "Tyne")
                if item.get("meta") == "practiceMenu" or is_knock(item):
                    self.assertNotIn("replyActor", item)
                elif item["actions"]:
                    who = item["replyActor"]
                    self.assertEqual(who, "Lexi")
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
        gate = self.scenes[9, 3]
        self.assertIn("Tyne", {a["id"] for a in gate["actors"]})
        self.assertTrue(any(r.get("bg", "").endswith("09_open.webp") for r in gate["items"]))
        last = self.scenes[10, 5]
        reunion, = (r for r in last["items"] if script(r).get("audio", {}).get("effect") == "one.mp3")
        self.assertTrue(reunion["bg"].endswith("10_reunion.webp"))
        self.assertEqual(script(reunion)["stage"], [])
        self.assertTrue(all(a["image"].endswith("_school.webp") for a in last["actors"]
                            if a["id"] in ("Sister", "Lexi")))

    def play(self, contact, message, start=(1, 1), retry=False, resume=False,
             interrupt=False, practice=False, skip_gate=False, skip_mia=False, contact_practice=False):
        """Walk the JSON with persistent decisions and inventory, skipping reaction-only labels."""
        memory, journal, trail, questions = {}, {}, [], Counter()
        bag, grants = {}, []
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
                if "give" in s:
                    gift = s["give"]
                    grants.append((part, gift["id"] not in bag))
                    bag[gift["id"]] = gift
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
                elif is_knock(row):
                    self.assertEqual(part, (6, 2))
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
                        skip, practice_here = {(8, 3): ("backToCore", contact_practice),
                                               (10, 6): ("@end", practice)}[part]
                        self.assertEqual(s["id"], "practiceLink")
                        self.assertEqual(script(options[0]), {"next": skip})
                        self.assertNotIn("story", options[1])
                        target = script(options[int(practice_here)]).get("next")
                    else:
                        choice = {(2, 4): contact, (6, 3): message,
                                  (8, 2): "restart" if interrupt else "paw"}[part]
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
                        if part == (8, 3):
                            self.assertTrue(contact_practice)
                            self.assertEqual(s["results"]["grammar"], ["Instruction or request with if"])
                            self.assertEqual(s["condition"], {"variable": "ozContact",
                                                              "operator": "==", "value": contact})
                            self.assertEqual(correct[0]["name"], {
                                "box": "If you find Mia, tap the box twice.",
                                "mic": "If you find Mia, call me through the microphone.",
                            }[contact])
                    if kind not in ("write", "talk"):
                        self.assertEqual(s["results"]["words"][0]["name"], correct[0]["name"])
                    if kind == "talk" and {(9, 1): skip_gate, (10, 6): skip_mia}[part]:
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
                    memory, journal, bag, i = json.loads(json.dumps([memory, journal, bag, i]))
            if start == (1, 1):
                if part < (2, 5):
                    self.assertFalse(bag)
                else:
                    self.assertEqual(set(bag), {"ozBlueBox"})
                    expected = "signal_box_lit" if part == (10, 6) else "signal_box"
                    self.assertEqual(bag["ozBlueBox"]["image"], f"/story/oz1/img/{expected}.webp")
        if start == (1, 1):
            self.assertEqual(grants, [((2, 5), True), ((10, 6), False)])
        return trail, journal, questions

    def test_all_routes_and_saved_decisions(self):
        seen = set()
        # Two signal choices × two messages × both endings of the silence scene,
        # optional signal practice, gate speech or skip, and three epilogue paths.
        flag = (False, True)
        epilogues = [(False, False), (True, False), (True, True)]
        routes = itertools.product(("box", "mic"), ("seat", "laugh"), flag, flag, flag, epilogues)
        signal_rows = [r for r in self.scenes[8, 3]["items"] if "words" in script(r)]
        self.assertEqual(len(signal_rows), 2)
        prompts = {r["name"] for r in signal_rows}
        for contact, message, interrupt, contact_practice, skip_gate, (practice, skip_mia) in routes:
            choices = dict(interrupt=interrupt, practice=practice, skip_gate=skip_gate,
                           skip_mia=skip_mia, contact_practice=contact_practice)
            route = self.play(contact, message, **choices)
            self.assertEqual(route, self.play(contact, message, retry=True, resume=True, **choices))
            trail, journal, tasks = route
            self.assertEqual(tasks, Counter(
                read=10, tiles=6 + contact_practice, write=6 + 2 * practice, personal=3, tap=1,
                letter=2, search=1, partner=1,
                talk=int(not skip_gate) + int(practice and not skip_mia)))
            self.assertEqual(len(journal), 16)
            self.assertLess(trail.index(((7, 5), "Ask the Bug where he dropped the missing piece.")),
                            trail.index(((7, 5), "It fell into the Null Zone. Take the stairs.")))
            lengths = Counter(part for part, _ in trail)
            self.assertEqual(set(lengths), set(self.scenes))
            # Count only visible steps. Hidden retries and other branches
            # should never mask an accidental three-line episode.
            for part, length in lengths.items():
                self.assertGreaterEqual(length, 8, part)
            self.assertLess(trail.index(((10, 6), "I said I'd come home with you.")),
                            trail.index(((10, 6), "A big paw knocks anyway.")))
            self.assertEqual(trail[-1][1], 'Wait. Ask her to say “banana.”' if practice
                             else "A big paw knocks anyway.")
            # The dot rewinds inside OZ. The child outside reacts to Lexi exactly once.
            self.assertEqual(trail.count(((8, 2), "Mia's here at your desk. She can hear you.")), 1)
            self.assertEqual(trail.count(((8, 2), "I found Mia!")), int(contact == "mic"))
            self.assertEqual(trail.count(((8, 2), "Tap, tap. Eli kept his promise.")), int(contact == "box"))
            self.assertEqual(((8, 2), "Lexi? She heard you. She's right here.") in trail, interrupt)
            self.assertEqual(((10, 5), "You called my name. Then it went quiet.") in trail, interrupt)
            self.assertEqual(((10, 5), "Eli said you could hear us. Why didn't you answer?") in trail,
                             not interrupt)
            for scene in ((6, 3), (10, 6)):
                self.assertEqual((scene, "A little closer.") in trail, message == "seat")
            self.assertEqual(((6, 3), "Only when we try to be quiet.") in trail, message == "laugh")
            self.assertEqual(((10, 6), "They try to be quiet. That makes it worse.") in trail,
                             message == "laugh")
            self.assertEqual(sum(trail.count(((8, 3), text)) for text in prompts), int(contact_practice))
            self.assertEqual(trail.count(((8, 3), "So… did he find her?")), int(contact_practice))
            self.assertEqual(trail.count(((8, 3), "From the first word to the last.")), 1)
            self.assertEqual(trail.count(((8, 3), "Mia's at my desk. We need her to hear us from the core.")), 1)
            self.assertEqual(((9, 1), "Until someone answers from outside. We found the rest.")
                             in trail, skip_gate)
            self.assertLess(trail.index(((9, 1), "The gatekeeper turns the card over. The back is blank.")),
                            trail.index(((9, 1), "All these years, I've only had half a rule?")))
            self.assertEqual(((10, 6), "Did you see it yesterday?") in trail,
                             practice and skip_mia)
            self.assertEqual(((10, 5), "Was I too loud?") in trail, contact == "mic")
            self.assertEqual(((10, 5), "Eli puts Lexi's pen back on her desk.") in trail, contact == "box")
            self.assertEqual(((10, 6), "Always.") in trail, message == "seat")
            self.assertEqual(((10, 6), "Mia snorts. So does Lexi.") in trail, message == "laugh")
            seen.update(trail)
        for part, scene in self.scenes.items():
            for line in scene["items"]:
                if not script(line).get("id", "").startswith("retry"):
                    self.assertIn((part, line["name"]), seen)
        for start in ((8, 2), (8, 3), (10, 5), (10, 6)):
            trail, _, _ = self.play(None, None, start=start)
            self.assertFalse(any(((8, 3), text) in trail for text in prompts))
            self.assertEqual(self.play(None, None, start=start, contact_practice=True)[0], trail)
            self.assertEqual(trail[-1][1], "A big paw knocks anyway.")
            if start > (8, 2):
                self.assertFalse(any("You called my name." in t or "Why didn't you answer?" in t
                                     for _, t in trail))
            self.assertFalse(any("I got your message" in text for _, text in trail))

    def test_language_credit_follows_the_matched_answer(self):
        past, condition = "Past question with did", "Instruction or request with if"
        samples = {
            (4, 1): ("What did you see in the mirror?", "What did you saw in the mirror?"),
            (6, 2): ("Did you hear a break between the taps?", "Did you heard a pause?"),
            (7, 5): ("Where did you drop it?", "Where did you dropped it?"),
            (9, 1): ("When we get an answer from outside.", "When someone answers inside."),
            (9, 3): ("Let go if the light turns blue.", "If the light turns pink, let go."),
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
                    if part != (9, 1):
                        self.assertFalse(prior.intersection(answers))
                    for text, action in answers.items():
                        result = script(action)["results"]
                        self.assertEqual(result["words"], [{"name": action["name"],
                                                           "translates": action["translates"]}])
                        expected = []
                        if re.search(r"\b(did|where'd|what'd)\b", text):
                            expected = [past]
                        elif "if" in text.split() and (part in ((9, 3), (10, 3))
                                                      or good.startswith("Call me")):
                            expected = [condition]
                        self.assertEqual(result.get("grammar", []), expected, text)
                    if part == (7, 5):
                        self.assertIn("where'd you drop it", answers)
                        self.assertIn("where did you lose it", answers)
                        for phrase in ("where is it", "could you tell me where you dropped it"):
                            self.assertNotIn("grammar", script(answers[phrase])["results"])
                    if part == (9, 1):
                        self.assertEqual({script(a)["next"] for a in answers.values()}, {"heardRule"})
                        flip, = (r for r in scene["items"] if script(r).get("id") == "heardRule")
                        self.assertEqual(flip["name"], "The gatekeeper turns the card over. The back is blank.")
                        wrong, = (r for r in scene["items"] if r["name"] == "We're all inside. Where's Mia?")
                        self.assertNotEqual(script(wrong)["id"], script(item)["onMiss"])
                        self.assertTrue(any("inside" in a["name"].lower() and
                                            script(a).get("onMiss") == script(wrong)["id"]
                                            for a in item["actions"] if not a["isCorrect"]))
                    if part == (9, 3):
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
        for part, sample, tiles in [((2, 2), "Did she take her headset off?", False),
                                    ((2, 2), "Where did she go?", True),
                                    ((3, 2), "Why did you turn Buzz off?", True),
                                    ((3, 4), "Did you see his face?", True),
                                    ((5, 1), "What did you lose?", True)]:
            row, = (r for r in self.scenes[part]["items"]
                    if r["actions"] and ("words" in script(r)) == tiles)
            self.assertEqual(row["replyActor"], "Lexi")
            self.assertIn(sample, [a["name"] for a in row["actions"] if a["isCorrect"]])
            if part == (3, 2):
                self.assertIn("turn Buzz off?", script(row)["words"])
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
        for part, wrong, label in [((3, 3), "the red button.", "retryRedButton"),
                                   ((3, 4), "saw", "retrySaw"),
                                   ((5, 1), "lost?", "retryLost")]:
            row, = (r for r in self.scenes[part]["items"] if "words" in script(r))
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
            ((4, 1), "What did you saw in the mirror?", "retryMirrorSee", "see"),
            ((4, 1), "What you saw?", "retryMirrorOrder", "did"),
            ((6, 2), "Did you heard a pause?", "retryPauseHear", "hear"),
            ((7, 5), "Where did you dropped it?", "retryPieceDrop", "drop"),
            ((9, 3), "If the light will turn blue, let go.", "retryBlueIf", "will"),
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

        board = at((4, 2), "search")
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
        for part, earlier, actor in [((5, 3), (4, 2), "Leon"), ((10, 2), (8, 2), "Vel")]:
            parts = at(part, "puzzle")["parts"]
            self.assertEqual(len(set(parts)), 3)
            self.assertIn(" ".join(parts), [r["name"] for r in self.scenes[earlier]["items"]
                                            if r["actor"] == actor])
            for phrase in parts:
                self.assertIn(phrase, texts)
        cart = at((7, 2), "puzzle")
        self.assertEqual([(s["say"], s["answer"]) for s in cart["slots"]],
                         [("Turn right!", "Turn left!"), ("Slow down!", "Speed up!")])
        for slot in cart["slots"]:
            self.assertIn(slot["name"], texts)
            self.assertIn(slot["answer"], cart["options"])
        for option in cart["options"]:
            self.assertIn(option, texts)
        self.assertNotIn("three", self.scenes[7, 4]["name"].lower())
        silence = self.scenes[8, 2]["items"]
        self.assertTrue(all("timeout" not in script(r) for r in silence))
        pause, = (r for r in silence if script(r).get("audio", {}).get("pauseMs") == 2720)
        self.assertEqual(pause["name"], "…until someone answers from outside.")
        self.assertLess(next(i for i, r in enumerate(silence) if script(r).get("id") == "paw"),
                        silence.index(pause))

    def test_box_light_and_recurring_props(self):
        def illustration(chapter, episode, cue):
            row, = (r for r in self.scenes[chapter, episode]["items"] if cue in r["name"])
            return row["image"]

        closed = illustration(2, 1, "under Lexi's shoe")
        opened = illustration(2, 1, "That was loud!")
        lit = illustration(10, 6, "blue light comes on")
        self.assertEqual(len({closed, opened, lit}), 3)
        self.assertEqual(illustration(2, 5, "taking the box"), closed)
        self.assertEqual(illustration(8, 2, "box shakes"), closed)
        self.assertEqual(illustration(10, 4, "Lexi taps the box"), opened)
        # The indicator comes on only after the sisters have reunited.
        self.assertEqual([part for part, scene in self.scenes.items()
                          for r in scene["items"] if r.get("image") == lit], [(10, 6)])
        self.assertEqual(illustration(2, 4, "A soft roll"), illustration(10, 5, "pen back"))
        self.assertNotEqual(illustration(3, 1, "Three little robots"),
                            illustration(3, 1, "take his hands"))
        self.assertTrue(illustration(5, 2, "BEFORE, six seconds").endswith("/mia_recordings.webp"))

    def test_one_box_changes_on_the_light_cue(self):
        labels = self.module["storyTranslations"]
        pickup, light = [r for scene in self.scenes.values() for r in scene["items"]
                         if "give" in script(r)]
        self.assertEqual(pickup["name"], "I'm taking the box with me.")
        self.assertEqual(light["name"], "A little blue light comes on inside the box.")
        self.assertEqual(pickup["optionalCardEffects"]["collect"], "flyToBag")
        self.assertNotIn("collect", light["optionalCardEffects"])
        for part, row in (((2, 5), pickup), ((10, 6), light)):
            self.assertIn("inventory", self.scenes[part]["requiredStoryFeatures"])
            gift = script(row)["give"]
            self.assertEqual(gift["image"], row["image"])
            self.assertEqual(gift["name"], "Blue box")
            self.assertFalse(row["actions"])
            for field in ("name", "text"):
                self.assertEqual(set(labels[gift[field]]), audit.LANGS)
        before, after = (labels[script(r)["give"]["text"]] for r in (pickup, light))
        self.assertTrue(all(before[lang] != after[lang] for lang in audit.LANGS))
        shake = self.scenes[8, 2]["items"][0]
        self.assertEqual(shake["image"], pickup["image"])
        for item, kind in ((shake, "shake"), (light, "shine")):
            cue = item["optionalCardEffects"]["enter"]
            self.assertEqual((cue["type"], cue["target"]), (kind, "item"))
        self.assertEqual(script(light)["audio"]["effect"], "wings.mp3")
        finale = self.scenes[10, 6]["items"]
        self.assertEqual(finale[finale.index(light) + 1]["actor"], "Buzz")
        self.assertLess(finale.index(light), next(i for i, r in enumerate(finale)
                                                 if r.get("meta") == "practiceMenu"))

    def test_recording_and_knock_pattern(self):
        call, = (r for r in self.scenes[1, 1]["items"] if script(r).get("listen") == "call")
        self.assertEqual(call["name"], "Lexi? I'm still in…")
        self.assertEqual(call["actor"], "Sister")
        for part, count in [((2, 5), 1), ((5, 2), 2), ((7, 4), 1)]:
            copies = [r for r in self.scenes[part]["items"] if r["name"] == call["name"]]
            self.assertEqual(len(copies), count, part)
            for copy in copies:
                self.assertEqual(copy["actor"], call["actor"])
                self.assertEqual(copy["translates"], call["translates"])
        pieces = self.scenes[7, 4]["items"]
        join, = (r for r in pieces if r["actions"])
        self.assertEqual(join["dialogType"], "Normal")
        self.assertNotIn("words", script(join))
        self.assertEqual(len(join["actions"]), 2)
        self.assertEqual({key(a["name"]): a["isCorrect"] for a in join["actions"]},
                         {"the classroom": True, "but i'm still here": False})
        start, = (r for r in pieces if r["name"] == call["name"])
        full, = (r for r in pieces if r["name"] == "Lexi? I'm still in the classroom.")
        self.assertEqual(script(start)["listen"], "call")
        clips = [r for r in pieces if script(r).get("listen") == "message"]
        voices = {a["id"]: a["voice"] for a in self.scenes[7, 4]["actors"]}
        self.assertEqual(len(clips), len(join["actions"]))
        for answer in join["actions"]:
            clip, = (r for r in clips if r["name"] == answer["name"])
            self.assertLess(pieces.index(start), pieces.index(clip))
            self.assertLess(pieces.index(clip), pieces.index(join))
            self.assertEqual(clip["actor"], "")  # Caption must not identify the speaker.
            self.assertEqual(clip["translates"], answer["translates"])
            speaker = "Sister" if answer["isCorrect"] else "Leon"
            self.assertEqual(script(clip)["audio"]["voice"], voices[speaker])
        self.assertLess(pieces.index(join), pieces.index(full))
        knock, = (line for line in self.scenes[6, 2]["items"] if is_knock(line))
        self.assertEqual({a["name"]: (a["isCorrect"], script(a).get("audio", {}).get("effect"))
                          for a in knock["actions"]},
                         {"Tap once.": (True, None), "Tap twice.": (False, "two.mp3"),
                          "Tap three times.": (False, "three.mp3")})
        for part, sounds in [((6, 2), ["three.mp3", "two.mp3", "one.mp3"]),
                             ((10, 4), ["two.mp3", "one.mp3", "switch.mp3"])]:
            cues = [script(line)["audio"] for line in self.scenes[part]["items"]
                    if "effect" in script(line).get("audio", {})]
            self.assertEqual([cue["effect"] for cue in cues], sounds)
            self.assertGreater(cues[sounds.index("two.mp3")]["pauseMs"], 900)


if __name__ == "__main__":
    unittest.main()
