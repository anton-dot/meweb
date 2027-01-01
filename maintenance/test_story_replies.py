"""Reply portraits and independent checks on both paths through the stories."""
import unittest
from collections import Counter

import check_story_translations as audit


def scenes(key):
    module = audit.read(f"module/{key}.json")
    for chapter in module["storyChapters"]:
        for activity in chapter["activities"]:
            path = activity["rUrl"]
            yield path, audit.read(f"story/{module['dpath']}/dlg/{path}.json")


class StoryReplies(unittest.TestCase):
    def portrait(self, scene, line):
        actors = [a for a in scene["actors"] if a["id"] == line["replyActor"]]
        self.assertEqual(len(actors), 1)
        self.assertTrue(actors[0]["image"])
        self.assertTrue(line.get("actions"))
        self.assertNotEqual(line.get("meta"), "practiceMenu")
        return actors[0]

    def test_snow_queen_is_available_in_the_public_catalog(self):
        catalog = audit.read("module/stories.json")
        card, = (a for c in catalog["cats"] for a in c["activities"]
                 if a["rUrl"] == "g_sq")
        self.assertFalse(card.get("fordev"))
        self.assertFalse(card.get("inProgress"))
        module = audit.read("module/g_sq.json")
        self.assertEqual(card["minStoryEngine"], module["minStoryEngine"])
        self.assertEqual(set(card["requiredStoryFeatures"]),
                         set(module["requiredStoryFeatures"]))
        self.assertTrue(module["storyChapters"])
        self.assertTrue(module["cats"])  # Older clients still need their update prompt.

    def test_snow_queen_replies_and_props(self):
        audit.check_story("g_sq")
        replies = Counter()
        props = set()
        for path, scene in scenes("g_sq"):
            for i, line in enumerate(scene["items"]):
                if not line.get("actions"):
                    continue
                with self.subTest(scene=path, index=i):
                    person = self.portrait(scene, line)
                    replies[person["name"]] += 1
                    if line.get("image"):
                        props.add(line["image"].split("/")[-1])
                    if any(a["name"] == "Kai, get back!" for a in line["actions"]):
                        self.assertEqual(line["actor"], "")
                        self.assertEqual(person["name"], "Gerda")
                        self.assertIn("gerda", person["image"])
        self.assertEqual(replies, {"Gerda": 34, "Kai": 1})
        self.assertEqual(props, {"leaf.webp", "scarf.webp", "mittens.webp", "pin.webp", "half-rose.webp"})

    def test_snow_recall_and_independent_requests(self):
        story = {name: data["items"] for name, data in scenes("g_sq")}
        first = next(x for x in story["01-roses"] if x["dialogType"] == "Talk")
        self.assertFalse(any(a["name"].lower().rstrip("!.") in ("yes, i do", "i do")
                             for a in first["actions"]))
        ask, = (x for x in story["05-palace"] if x.get("meta") == "sentenceCheck")
        self.assertEqual(ask["dialogType"], "Write")
        self.assertTrue(all("yellow scarf" in a["name"] for a in ask["actions"]))
        self.assertIn("Can you help me find a boy in a yellow scarf?",
                      [a["name"] for a in ask["actions"]])
        talk, = (x for x in story["07-snow"] if x["dialogType"] == "Talk")
        self.assertEqual(talk["story"]["next"], "waitModel")
        self.assertTrue(all(a["story"]["next"] == "nap" for a in talk["actions"]))
        for x in (ask, talk):
            self.assertGreater(len(x["actions"]), 1)
            self.assertEqual(x["story"]["mistakes"]["hintAfter"], 2)
        ride = story["02-sleigh"]
        solution = "I heard him ask the driver to stop."
        chosen = next(i for i, x in enumerate(ride)
                      if any(a["name"] == solution for a in x["actions"]))
        recorded = next(i for i, x in enumerate(ride)
                        if any(n.get("id") == "ride" for n in x.get("story", {}).get("journal", [])))
        self.assertGreater(recorded, chosen)
        self.assertFalse(any(a["name"] == solution
                             for x in story["08-ice"] for a in x["actions"]))

    def test_narrative_choices_and_hidden_roses(self):
        for name, scene in scenes("g_sq"):
            for x in scene["items"]:
                actions = x["actions"]
                if (x["dialogType"] == "Normal" and len(actions) > 1
                        and all(a["isCorrect"] for a in actions)):
                    for a in actions:
                        self.assertFalse(a["countsAsAnswer"])
                        self.assertEqual(a["score"], 0)
            if name == "04-hat":
                cast = {a["id"]: a for a in scene["actors"]}
                for x in scene["items"][7:16]:
                    if x["actor"].startswith("Gerda"):
                        self.assertTrue(cast[x["actor"]]["image"].endswith("/gerda-tea.webp"))

    def test_role_voice_is_stable_across_portraits(self):
        for key in ("g_sq", "g_time"):
            voices = {}
            for path, scene in scenes(key):
                self.assertIn("audio", scene["requiredStoryFeatures"])
                for actor in scene["actors"]:
                    voice = actor["voice"]
                    self.assertEqual(voices.setdefault(actor["name"], voice), voice)
                    for setting in ("rate", "pitch"):
                        self.assertTrue(.5 <= voice[setting] <= 2)
            self.assertGreater(len({tuple(sorted(v.items())) for v in voices.values()}), 1)

    def test_time_replies_match_their_spoken_lines(self):
        checks = Counter()
        for path, scene in scenes("g_time"):
            lines = scene["items"]
            for i, line in enumerate(lines):
                step = line.get("story", {})
                key = step.get("onMiss")
                check = key in ("turnAgain", "checkAgain", "reportAgain", "grip", "netAgain", "anotherTry")
                self.assertEqual(line.get("meta") == "tenseCheck", check, (path, i))
                if check:
                    checks[key] += 1
                if "replyActor" in line:
                    self.portrait(scene, line)
                if key in ("timeKey", "turnAgain", "reportAgain", "grip", "netAgain", "anotherTry"):
                    self.assertEqual(line["replyActor"], "Rin", (path, i))
                if step.get("words") or "Write one word." in line["name"]:
                    echo = lines[i + 1 + int(bool(key))]
                    self.assertEqual(line["replyActor"], echo["actor"], (path, i))
                    if "Lumo’s question" in line["name"]:
                        self.assertEqual(echo["actor"], "Lumo")
        self.assertEqual(checks, {"turnAgain": 12, "checkAgain": 3,
                                  "reportAgain": 3, "grip": 1, "netAgain": 1, "anotherTry": 3})

    def test_chapters_and_map_do_not_name_the_answer(self):
        module = audit.read("module/g_time.json")
        for items in [module["storyChapters"], module["startMap"]["points"]]:
            for chapter in items[1:13]:
                for row in [chapter, *chapter["translates"]]:
                    self.assertNotRegex(row["name"], r"^(Present|Past|Future) (Simple|Perfect|Continuous)")

    def test_every_block_requires_an_independent_sentence(self):
        stories = dict(scenes("g_time"))
        for block in (4, 8, 12):
            lines = stories[f"clock/{block:02}-voices"]["items"]
            menu, = (x for x in lines if x.get("meta") == "practiceMenu")
            skip, = (a["story"]["next"] for a in menu["actions"]
                     if "next" in a.get("story", {}))
            start = next(i for i, x in enumerate(lines) if x.get("story", {}).get("id") == skip)
            task, = (x for x in lines[start:] if x["dialogType"] == "Write")
            self.assertEqual(task["meta"], "tenseCheck")
            self.assertNotIn("___", task["name"])
            self.assertNotIn("words", task["story"])
            self.assertGreaterEqual(len(task["actions"]), 2)
            for answer in task["actions"]:
                self.assertTrue(answer["isCorrect"])
                self.assertEqual(answer["score"], 1)
                self.assertGreaterEqual(len(answer["name"].split()), 3)
                self.assertNotIn(answer["name"].lower(), task["name"].lower())
            step = task["story"]
            self.assertEqual(step["mistakes"]["hintAfter"], 2)
            self.assertFalse(step["mistakes"]["penalty"])
            self.assertEqual(lines[lines.index(task) + 1]["story"]["id"], step["onMiss"])
            self.assertTrue(any(a["name"] == step["results"]["words"][0]["name"]
                                for a in task["actions"]))
