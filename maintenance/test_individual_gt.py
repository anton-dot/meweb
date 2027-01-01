"""The released Giant Turnip keeps its seven legacy dialogue addresses."""
import json
import unittest

import check_story_translations as audit
from test_story_genres import answer_key


KEY = "g_turnip"
NAMES = ("planting-turnip", "calling-grandma", "granddaughter", "dog-cat",
         "mouse", "turnip-speaks", "tea-jam")
ROUTES = [f"rb-a1-{i:02d}-{name}" for i, name in enumerate(NAMES, 1)]


def scene(n):
    return audit.read(f"story/gt/dlg/{ROUTES[n - 1]}.json")


def line(n, i):
    return scene(n)["items"][i - 1]


class GiantTurnip(unittest.TestCase):
    def test_old_routes_and_plain_questions_still_work(self):
        module = audit.read("module/g_turnip.json")
        card, = (entry for group in audit.read("module/stories.json")["cats"]
                 for entry in group["activities"] if entry["rUrl"] == KEY)
        self.assertFalse(card["inProgress"])
        self.assertFalse(card["fordev"])
        self.assertEqual(card["level"], "A1")
        self.assertEqual(module["dpath"], "gt")
        category, = module["cats"]
        self.assertEqual([a["rUrl"] for a in category["activities"]], ROUTES)
        self.assertNotIn("storyChapters", module)
        for node in [card, module, *(scene(n) for n in range(1, 8))]:
            self.assertNotIn("minStoryEngine", node)
            self.assertNotIn("requiredStoryFeatures", node)
        self.assertEqual([len(scene(n)["items"]) for n in range(1, 8)], [13, 18, 20, 23, 19, 16, 19])
        self.assertEqual([(n, i) for n in range(1, 8) for i, r in enumerate(scene(n)["items"], 1)
                          if r["actions"]], [(1, 11), (2, 16), (3, 18), (4, 12), (4, 21),
                                             (5, 15), (6, 8), (6, 10), (7, 12)])
        audit.check_story(KEY)

    def test_each_turn_has_a_speaker_a_portrait_and_a_recoverable_answer(self):
        labels = audit.read("module/g_turnip.json")["storyTranslations"]
        for n in range(1, 8):
            chapter = scene(n)
            cast = {a["id"]: a["image"] for a in chapter["actors"]}
            for role, path in cast.items():
                self.assertTrue((audit.ROOT / path[1:]).is_file())
                self.assertEqual(set(labels[role]), audit.LANGS)
            for i, row in enumerate(chapter["items"], 1):
                with self.subTest(chapter=n, line=i):
                    self.assertIn(row["actor"], {"", *cast})
                    if not row["actions"]:
                        self.assertNotIn("replyActor", row)
                        continue
                    self.assertIn(row["replyActor"], cast)
                    plain = row["fallback"]
                    for k in ("name", "actions", "actor", "dialogType", "translates", "replyActor"):
                        self.assertEqual(plain[k], row[k])
                    self.assertNotIn("story", plain)
                    if (n, i) == (7, 12):
                        self.assertEqual(plain["dialogType"], "Write")
                    else:
                        self.assertIn(plain["dialogType"], ("Normal", "Talk"))
                    self.assertTrue(any(a["isCorrect"] for a in plain["actions"]))
                    for a in plain["actions"]:
                        self.assertEqual(a["score"], int(a["isCorrect"]))
                    step = row["story"]
                    self.assertLessEqual(set(step), {"words", "mistakes"})
                    hint = step["mistakes"]["hint"]
                    self.assertEqual(step["mistakes"]["hintAfter"], 2)
                    self.assertFalse(step["mistakes"]["penalty"])
                    self.assertEqual(hint, "✓ " + row["actions"][0]["name"])
                    self.assertEqual(set(labels[hint]), audit.LANGS)
                    for t in row["actions"][0]["translates"]:
                        self.assertEqual(labels[hint][audit.locale(t["lang"])], hint + " · " + t["name"])

    def test_the_singer_and_the_two_builds_lead_to_a_different_request(self):
        self.assertEqual(line(1, 11)["actions"][0]["name"], "Grandma! Can you help me?")
        self.assertIn("girl", line(2, 14)["name"])
        self.assertIn("Grandma! Grandpa!", line(2, 15)["name"])
        singing = line(2, 16)
        self.assertEqual((singing["actor"], singing["replyActor"]), ("Grandpa", "Grandma"))
        right, = (a for a in singing["actions"] if a["isCorrect"])
        self.assertIn("granddaughter", right["name"])
        for n, i, actor, model in [(3, 18, "Granddaughter", "Grandpa, please call the dog!"),
                                    (4, 21, "Cat", "Mouse, can you help us?")]:
            task = line(n, i)
            self.assertEqual(task["replyActor"], actor)
            self.assertEqual(" ".join(task["story"]["words"]), model)
            self.assertEqual([a["name"] for a in task["actions"] if a["isCorrect"]], [model])
            self.assertTrue(any(not a["isCorrect"] for a in task["fallback"]["actions"]))
        self.assertEqual(line(3, 19)["actor"], "Grandpa")
        self.assertIn("paw", line(5, 5)["name"])
        self.assertIn("Please stop", line(5, 11)["name"])
        self.assertEqual(line(5, 15)["replyActor"], "Mouse")
        invite = line(6, 8)
        self.assertEqual((invite["dialogType"], invite["replyActor"]), ("Talk", "Mouse"))
        invitations = {answer_key(a["name"]) for a in invite["actions"] if a["isCorrect"]}
        self.assertTrue({"have some tea", "come for tea", "join us for tea"} <= invitations)
        self.assertNotIn("come and pull", invitations)
        self.assertIn("shockwave", [e["type"] for e in line(6, 12)["optionalEffects"]])

    def test_turnip_can_ask_for_help_without_knowing_jam(self):
        end = scene(7)["items"]
        prompt = end[11]
        self.assertIn("can't reach the jam", end[9]["name"])
        self.assertIn("planted", end[10]["name"])
        # Skipping the mouse's spoken invitation must still leave a whole
        # request to write, with no printed answer or extra repetition.
        self.assertEqual((prompt["dialogType"], prompt["meta"], prompt["replyActor"]),
                         ("Write", "sentenceCheck", "Turnip"))
        self.assertEqual([r["dialogType"] for r in end if r["actions"]], ["Write"])
        self.assertNotIn("___", prompt["name"])
        self.assertNotIn("words", prompt["story"])
        self.assertNotRegex(prompt["name"].lower(), r"\b(grandpa|can|could|jam)\b")
        answers = {answer_key(a["name"]) for a in prompt["actions"] if a["isCorrect"]}
        self.assertEqual(len(answers), len(prompt["actions"]))
        for yes in ("Grandpa, can you help me?", "Could you help me, Grandpa?", "Grandpa, help!",
                    "Please help me, Grandpa!", "Grandpa, please pass the jam!",
                    "Grandpa, can you help me reach the jam?", "Can you pass me the jam, Grandpa?",
                    "Help me, please, Grandpa!", "Grandpa, could you give me a hand?",
                    "Could you please pass the jam, Grandpa?", "Pass the jam, Grandpa!"):
            self.assertIn(answer_key(yes), answers)
        for no in ("Grandma, can you help me?", "Can you help me?", "Grandpa, can I help you?",
                   "Grandpa, go away!", "Let’s pull harder!", "Grandpa, canyouhelpme?"):
            self.assertNotIn(answer_key(no), answers)
        for phrase in answers:
            self.assertIn("grandpa", phrase.split())
            self.assertRegex(phrase, r"\b(help|hand|jam)\b")
        for n in range(1, 8):
            for r in (scene(n)["items"] if n < 7 else end[:11]):
                for item in [r, *r["actions"]]:
                    self.assertNotIn(answer_key(item["name"]), answers)
        self.assertEqual(end[12]["actor"], "Grandpa")
        self.assertIn("Here's the jam", end[12]["name"])
        self.assertIn("one drop", end[13]["name"])
        self.assertIn("She said one", end[15]["name"])
        self.assertEqual([(r["actor"], r["name"]) for r in end[16:18]],
                         [("Mouse", "You heard me!"), ("Turnip", "You heard me first.")])
        closing = end[16]["image"]
        self.assertTrue((audit.ROOT / closing[1:]).is_file())
        self.assertEqual([r["image"] for r in end[16:]], [closing] * 3)
        self.assertNotIn(closing, json.dumps(end[:16]))
