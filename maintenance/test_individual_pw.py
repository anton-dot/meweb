"""Trade a drawing for a lesson. Both rooftop choices have to save the tree."""
import json
import unittest

import check_story_translations as audit
from story_actions import sequence
from test_story_actions import accepted, script
from test_story_genres import after_reply, answer_key, scenes


KEY = "g_parallel_worlds"


class ParallelWorlds(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.module = audit.read("module/g_parallel_worlds.json")
        cls.data = [d for _, d in scenes(KEY)]
        cls.chapters = [d["items"] for d in cls.data]

    def test_map_and_no_early_reveals(self):
        audit.check_story(KEY)
        self.assertEqual(len(self.data), 8)
        self.assertEqual(list(sequence(KEY)), "choice decision words write".split())
        for point, chapter, scene in zip(self.module["startMap"]["points"],
                                         self.module["storyChapters"], self.data):
            activity, = chapter["activities"]
            self.assertEqual(chapter["name"], activity["name"])
            self.assertEqual(chapter["name"], scene["name"])
            self.assertEqual(chapter["translates"], activity["translates"])
            self.assertEqual(chapter["translates"], point["translates"])
            self.assertEqual(scene["translations"], point["translates"])
            cast = {a["id"]: a["image"] for a in scene["actors"]}
            for row in scene["items"]:
                if row["actions"]:
                    self.assertIn(row["replyActor"], cast)
                for key in ("image", "bg"):
                    if row.get(key):
                        data = (audit.ROOT / row[key][1:]).read_bytes()
                        self.assertEqual(data[8:12], b"WEBP")
                audio = script(row).get("audio", {})
                if audio.get("effect"):
                    file = audit.ROOT / "story/pw/audio" / audio["effect"]
                    self.assertGreater(file.stat().st_size, 0)
        for chapter_no, through, reveal in [(5, 7, "05"), (6, 2, "06"), (7, 8, "07"), (8, 5, "08")]:
            entry = self.module["storyChapters"][chapter_no-1]
            scene = self.data[chapter_no-1]
            art = f"/story/pw/bg/{reveal}.webp"
            self.assertNotIn(art, json.dumps([entry, scene["bg"], scene["actors"], scene["items"][:through]]))
            self.assertEqual(scene["items"][through]["image"], art)

    def test_rooftop_drawings_and_gifts_survive_restore(self):
        roof, fall = self.chapters[4], self.chapters[7]
        choice, = (r for r in roof if r["actions"])
        self.assertEqual(choice["replyActor"], "Joy")
        labels = {script(r)["id"]: r for r in roof if "id" in script(r)}
        expected = {"bench": ("bench", "book", "Sitting down"), "beans": ("trellis", "beans", "six more")}
        self.assertEqual(len(choice["actions"]), len(expected))
        for action in choice["actions"]:
            self.assertFalse(action["countsAsAnswer"])
            self.assertEqual(action["score"], 0)
            state = json.loads(json.dumps(script(action)["set"]))
            which = state["pwRoof"]
            self.assertEqual(script(action)["next"], which)
            sketch, present, phrase = expected[which]
            response = labels[which]
            self.assertEqual(response["image"], f"/story/pw/img/{sketch}.webp")
            self.assertEqual(script(response)["audio"]["effect"], "pencil.mp3")
            handover = labels[script(response)["next"]]
            self.assertEqual(script(handover)["audio"]["effect"], "paper.mp3")
            self.assertIn("through the gap", handover["name"])
            gift, = (r for r in fall if (c := script(r).get("condition")) and
                     c["operator"] == "==" and state[c["variable"]] == c["value"])
            self.assertEqual(gift["image"], f"/story/pw/img/{present}.webp")
            self.assertIn(phrase, gift["name"])
            self.assertIn("your daughter", gift["name"])
        self.assertTrue(self.chapters[2][4]["image"].endswith("/leaves.webp"))
        self.assertTrue(fall[-1]["image"].endswith("/apples.webp"))
        self.assertIn("Square apples", fall[-1]["name"])
        self.assertEqual(script(fall[-1])["audio"]["effect"], "paper.mp3")

    def test_offer_changes_the_vote_and_precedes_construction(self):
        _, _, towers, tents, _, exchange, vote, fall = self.chapters
        self.assertIn("if the tree could stay", towers[3]["name"])
        self.assertIn("another winter", tents[6]["name"])
        self.assertEqual(accepted(tents[5]), {"i'd give up my roses for a place for her"})
        lesson = exchange[0]
        self.assertEqual(lesson["replyActor"], "Ken")
        self.assertEqual(" ".join(script(lesson)["words"]), "Only if you teach me how to grow marigolds.")
        self.assertIn("I teach you", exchange[1]["name"])
        self.assertIn("Let go of your end", after_reply(exchange, lesson)["name"])
        offer, = (r for r in vote if r["actions"])
        self.assertIn("my mic's on", vote[2]["name"])
        self.assertNotRegex(offer["name"].lower(), "tree|roses|if ")
        self.assertEqual(offer["replyActor"], "Joy")
        self.assertEqual(offer["meta"], "sentenceCheck")
        self.assertNotIn("words", script(offer))
        self.assertFalse(any("condition" in script(row) for row in vote))
        self.assertIn("plant together", vote[4]["name"])
        self.assertEqual(script(offer)["onMiss"], script(vote[4])["id"])
        self.assertIn("calls for a vote", after_reply(vote, offer)["name"])
        self.assertIn("tree stays", vote[7]["name"])
        self.assertIn("spring", vote[8]["name"])
        self.assertIn("keys", vote[-1]["name"])
        self.assertIn("fall", fall[0]["name"])
        forms = accepted(offer)
        self.assertEqual(len(forms), len(offer["actions"]))
        self.assertTrue({"i'll give up my roses if you keep the apple tree",
                         "as long as the tree stays i will give up my roses",
                         "if you save the tree i'll give up my roses"} <= forms)
        self.assertFalse(forms & {"you can have my roses", "you can have my tree if you save my roses"})
        self.assertFalse(forms & {answer_key(r["name"]) for rows in self.chapters[:6] for r in rows})
        for rows in (tents, exchange, vote):
            task, = (r for r in rows if r["actions"])
            mistakes = script(task)["mistakes"]
            self.assertEqual(mistakes["hintAfter"], 2)
            self.assertFalse(mistakes["penalty"])
            self.assertEqual(set(self.module["storyTranslations"][mistakes["hint"]]), audit.LANGS)
