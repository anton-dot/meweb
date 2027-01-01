"""The Wedding Disaster. What the guests hear, and what only Dean hears."""
import json
import unittest

import check_story_translations as audit
from story_actions import sequence
from test_story_actions import accepted, script
from test_story_genres import after_reply, answer_key, scenes


KEY = "g_the_wedding_disaster"


class WeddingDisaster(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.book = audit.read(f"module/{KEY}.json")
        cls.data = [s for _, s in scenes(KEY)]
        cls.chapters = [s["items"] for s in cls.data]

    def test_each_voice_has_its_own_portrait(self):
        audit.check_story(KEY)
        self.assertEqual(list(sequence(KEY)), "choice words write search talk".split())
        self.assertTrue({"talk", "branch", "search"} <= set(self.book["requiredStoryFeatures"]))
        self.assertTrue({"talk", "branch", "results", "search"} <= set(self.data[5]["requiredStoryFeatures"]))
        cast = {}
        for chapter in self.data:
            self.assertIn("resume", chapter["requiredStoryFeatures"])
            actors = {a["id"]: a["image"] for a in chapter["actors"]}
            for actor, image in actors.items():
                self.assertEqual(cast.setdefault(actor, image), image)
                self.assertTrue((audit.ROOT / image[1:]).is_file())
            for r in chapter["items"]:
                if r["actor"]:
                    self.assertIn(r["actor"], actors)
                if r["actions"]:
                    self.assertEqual(r["replyActor"], "Lia")
                    self.assertIn("Lia", actors)
                else:
                    self.assertNotIn("replyActor", r)
        self.assertEqual(set(cast), {"Lia", "Dean", "Aunt May", "Grandma", "Judge"})
        self.assertEqual(len(set(cast.values())), 5)
        self.assertTrue(cast["Aunt May"].endswith("/may.webp"))

    def test_audience_moves_from_one_bank_to_both(self):
        bridge, arch, call, boarding, barge, _ = self.chapters
        self.assertIn("Next to Lia, Grandma", bridge[3]["name"])
        self.assertIn("Change of plans", bridge[-1]["name"])
        self.assertIn("dock", bridge[-1]["name"])
        self.assertIn("Dean's brother", arch[-1]["name"])
        self.assertIn("cake tray", call[4]["name"])
        choice, build, write = [next(r for r in chapter if r["actions"]) for chapter in (arch, boarding, barge)]
        self.assertEqual(accepted(choice), {"the bridge is out please wait by the arch"})
        self.assertIn("Dean's side", arch[arch.index(choice)+1]["name"])
        self.assertIn("roses", boarding[boarding.index(build)-1]["name"])
        self.assertEqual(" ".join(script(build)["words"]), "The barge is full. Please stay on shore.")
        self.assertIn("steps back", after_reply(boarding, build)["name"])
        self.assertEqual(write["dialogType"], "Write")
        self.assertNotIn("words", script(write))
        answers = accepted(write)
        self.assertEqual(len(answers), len(write["actions"]))
        self.assertTrue(answers.isdisjoint(answer_key(r["name"]) for c in self.chapters[:4] for r in c))
        for t in ("We're getting married here on this barge. Wave if you can hear me!",
                  "We're getting married right here. Give us a wave if you can hear us!",
                  "Change of plans! We're getting married right here. Please wave if you can hear me!",
                  "Change of plans! We are getting married here. Wave if you can hear us!",
                  "If you can hear us, wave! We're getting married here."):
            self.assertIn(answer_key(t), answers)
        self.assertTrue(all("here" in t and "wave" in t and "hear" in t and "can't" not in t for t in answers))
        self.assertEqual(after_reply(barge, write)["image"], bridge[3]["image"])
        self.assertIn("both banks", barge[-2]["name"])

    def test_the_clink_and_cake_precede_the_vows(self):
        rows = self.chapters[-1]
        search, = (r for r in rows if "search" in script(r))
        p = rows.index(search)
        self.assertIn("white glove", rows[p-2]["name"])
        self.assertEqual(script(rows[p-1])["audio"]["effect"], "clink.mp3")
        flow = script(search)
        tray = flow["search"]["image"]
        self.assertNotIn(tray, json.dumps(rows[:p]))
        retry = rows[p+1:p+4]
        self.assertEqual(set(flow["onMiss"].values()), {script(r)["id"] for r in retry})
        self.assertTrue(all(r["image"] == tray for r in retry))
        self.assertEqual(rows[p+4]["image"], tray)
        self.assertEqual(rows[p+4]["optionalCardEffects"]["enter"]["type"], "shine")
        self.assertIn("Two rings", rows[p+4]["name"])

    def test_answer_or_skip_then_one_cheer_and_one_private_reply(self):
        rows = self.chapters[-1]
        prompt, = (r for r in rows if r["dialogType"] == "Talk")
        self.assertEqual(prompt["actor"], "Judge")
        self.assertIn("do you take Dean", prompt["name"])
        i = rows.index(prompt)
        retry, fallback, cheer = rows[i+1:i+4]
        self.assertEqual(script(retry)["id"], script(prompt)["onMiss"])
        self.assertIn("leans closer", retry["name"])
        self.assertEqual(script(prompt)["mistakes"]["hintAfter"], 2)
        self.assertFalse(script(prompt)["mistakes"]["penalty"])
        self.assertNotIn("words", script(prompt))
        self.assertTrue({"i do", "yes i do", "i sure do"} <= accepted(prompt))
        self.assertFalse({"i don't", "no", "do i"} & accepted(prompt))
        self.assertEqual(len(accepted(prompt)), len(prompt["actions"]))
        self.assertTrue(accepted(prompt).isdisjoint(answer_key(r["name"]) for r in rows[:i]))
        self.assertEqual(after_reply(rows, prompt), fallback)
        self.assertEqual(fallback["name"], "I do!")
        self.assertEqual(fallback["actor"], "Lia")
        self.assertEqual(script(prompt)["results"]["words"][0]["name"], fallback["name"])
        # On recognized speech the action jumps right over the fallback.
        ids = {script(r)["id"]: j for j, r in enumerate(rows) if "id" in script(r)}
        for a in prompt["actions"]:
            target = json.loads(json.dumps(script(a)))["next"]
            self.assertEqual(ids[target], i+3)
            self.assertEqual(rows[ids[target]], cheer)
        self.assertEqual(cheer["optionalCardEffects"]["enter"]["type"], "petals")
        self.assertNotIn(cheer["image"], json.dumps(rows[:i+3]))
        self.assertEqual(sum(script(r).get("audio", {}).get("effect") == "cheers.mp3" for r in rows), 1)
        self.assertIn("can you hear me now", rows[-3]["name"])
        self.assertIn("Say it again", rows[-2]["name"])
        self.assertEqual(rows[-1]["name"], "I do.")
        self.assertFalse(any(r["actions"] for r in rows[i+1:]))
