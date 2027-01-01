"""June runs the rescue. Eddie only thinks he's the babysitter."""
import itertools
import json
import unittest

import check_story_translations as audit
from story_actions import sequence
from test_story_actions import accepted, script
from test_story_genres import after_reply, answer_key, scenes


KEY = "g_the_accidental_babysitter"


class AccidentalBabysitter(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.book = audit.read(f"module/{KEY}.json")
        cls.data = [s for _, s in scenes(KEY)]
        cls.chapters = [s["items"] for s in cls.data]

    def test_cast_and_board(self):
        audit.check_story(KEY)
        self.assertEqual(list(sequence(KEY)), "choice words decision search write".split())
        self.assertIn("search", self.book["requiredStoryFeatures"])
        for chapter in self.data:
            self.assertIn("resume", chapter["requiredStoryFeatures"])
            cast = {a["id"]: a["image"] for a in chapter["actors"]}
            self.assertEqual(cast, {"June": "/story/s28/img/june.webp", "Eddie": "/story/s28/img/eddie.webp"})
            for path in cast.values():
                self.assertTrue((audit.ROOT / path[1:]).is_file())
            for row in chapter["items"]:
                if row["actions"]:
                    self.assertIn(row["replyActor"], cast)
                else:
                    self.assertNotIn("replyActor", row)
        self.assertIn("search", self.data[3]["requiredStoryFeatures"])

    def test_the_rescuer_needs_saving(self):
        delivery, _, kitchen, race, _, bedtime = self.chapters
        self.assertEqual(delivery[-1]["actor"], "June")
        self.assertIn("One job down", delivery[-1]["name"])
        decision, = (r for r in kitchen if any("set" in script(a) for a in r["actions"]))
        self.assertEqual(decision["replyActor"], "Eddie")
        saved = [json.loads(json.dumps(script(a)["set"])) for a in decision["actions"]]
        self.assertCountEqual(saved, [{"s28Role": "guard"}, {"s28Role": "light"}])
        splash, = (r for r in race if "audio" in script(r))
        self.assertEqual(script(splash)["audio"]["effect"], "splash.mp3")
        self.assertEqual(splash["optionalCardEffects"]["enter"]["type"], "ripple")
        self.assertNotIn(splash["image"], json.dumps(race[:race.index(splash)]))
        for state in saved + [{}]:  # resume from just before the race in an old save
            def visible(r):
                rule = script(r).get("condition")
                return not rule or state.get(rule["variable"]) == rule["value"]

            route = list(filter(visible, race))
            ending = list(filter(visible, bedtime))
            rescue, = (r for r in route if "search" in script(r))
            for role, cue, last in (("guard", "sway", "next shift"), ("light", "shine", "lighthouse")):
                frames = [r for r in route if r.get("image") == f"/story/s28/img/{role}.webp"]
                self.assertEqual(len(frames), int(state.get("s28Role") == role))
                self.assertEqual(any(last in r["name"] for r in ending), bool(frames))
                for r in frames:
                    self.assertLess(route.index(splash), route.index(r))
                    self.assertLess(route.index(r), route.index(rescue))
                    self.assertEqual(r["optionalCardEffects"]["enter"]["type"], cue)
            self.assertIn("both to sleep", ending[-1]["name"])

    def test_both_flukes_count_but_not_the_whales_face_or_either_boat(self):
        rows = self.chapters[3]
        task, = (r for r in rows if "search" in script(r))
        self.assertIn("tail", task["name"])
        flow = script(task)
        board = flow["search"]
        self.assertEqual(board["image"], rows[rows.index(task)-1]["image"])
        self.assertEqual((board["width"], board["height"]), (406, 406))
        self.assertEqual(board["targets"], ["tail"])
        miss = flow["onMiss"]
        retries = rows[rows.index(task)+1:-1]
        self.assertEqual({script(r)["id"] for r in retries}, set(miss.values()))
        self.assertTrue(all(r["image"] == board["image"] and r["actor"] == "June" for r in retries))
        self.assertEqual(rows[-1]["image"], self.data[4]["bg"])
        self.assertIn("groceries", rows[-1]["name"])
        self.assertEqual(self.book["storyTranslations"][flow["mistakes"]["hint"]].keys(), audit.LANGS)
        self.assertFalse(flow["mistakes"]["penalty"])
        self.assertEqual(flow["mistakes"]["hintAfter"], 2)

        def tap(x, y):
            hit, = (p["id"] for p in board["spots"] if p["x"] <= x < p["x"]+p["w"]
                    and p["y"] <= y < p["y"]+p["h"])
            return hit if hit in board["targets"] else miss.get(hit, miss["*"])

        axes = [{p[k]+d for p in board["spots"] for d in (0, p[span])}
                for k, span in (("x", "w"), ("y", "h"))]
        for axis in axes:
            self.assertEqual((min(axis), max(axis)), (0, 406))
        for x, y in itertools.product(*(axis-{406} for axis in axes)):
            self.assertIn(tap(x, y), {"tail", "head", "boat", "blue"})
        for x, y in ((259, 78), (337, 106), (281, 156)):
            self.assertEqual(tap(x, y), "tail")
        for x, y in ((147, 209), (205, 164), (245, 203)):
            self.assertEqual(tap(x, y), "head")
        for x, y in ((91, 310), (319, 280)):
            self.assertEqual(tap(x, y), "boat")
        self.assertEqual(tap(44, 138), "blue")

    def test_an_egg_dishes_and_unrehearsed_orders(self):
        _, eggs, dinner, _, orders, bedtime = self.chapters
        egg, = (r for r in eggs if r["actions"])
        self.assertEqual(accepted(egg), {"i'll catch it first then i'll wash my hands"})
        self.assertIn("then washes his hands", after_reply(eggs, egg)["name"])
        build, = (r for r in dinner if "words" in script(r))
        self.assertEqual(" ".join(script(build)["words"]), "I'll clear the table first. Then you can wash the dishes.")
        write, = (r for r in orders if r["dialogType"] == "Write")
        self.assertEqual([r["replyActor"] for r in (egg, build, write)], ["Eddie", "June", "June"])
        self.assertNotIn("words", script(write))
        self.assertIn("tuck and dry", write["name"])
        self.assertEqual(script(write)["mistakes"]["hintAfter"], 2)
        self.assertIn("towel or the blanket", orders[orders.index(write)+1]["name"])
        answers = accepted(write)
        self.assertTrue(answers.isdisjoint(accepted(egg) | accepted(build)))
        for text in ("Dry the captain off with the towel first. Then tuck him in.",
                     "Dry him off first. Then tuck him in under the blanket.",
                     "First, dry him. Then tuck him in.", "Dry the captain before you tuck him in."):
            self.assertIn(answer_key(text), answers)
        self.assertTrue(all(a.index("dry ") < a.index("tuck ") for a in answers))
        self.assertIn("dry and tucked in", after_reply(orders, write)["name"])
        self.assertIn("June tucks him in", bedtime[3]["name"])
        self.assertIn("page one", bedtime[4]["name"])
