"""The library's one surviving Tuesday, and the day two people share."""
import json
import unittest

import check_story_translations as audit
from story_actions import sequence
from test_story_actions import accepted, lines, scene, script
from test_story_genres import after_reply

KEY = "g_borrowed_lives"


class TheLastTuesday(unittest.TestCase):
    def test_overdue_card_and_the_bucket(self):
        audit.check_story(KEY)
        self.assertEqual(list(sequence(KEY)), "choice decision words write".split())
        game = audit.read("module/" + KEY + ".json")
        self.assertEqual(game["minStoryEngine"], 5)
        features = set()
        for n in range(1, 9):
            chapter = scene("bl", n)
            features.update(chapter["requiredStoryFeatures"])
            self.assertIn("resume", chapter["requiredStoryFeatures"])
            actors = {a["id"]: a["image"] for a in chapter["actors"]}
            for row in chapter["items"]:
                if row["actions"]:
                    self.assertIn(row["replyActor"], actors)
                if row.get("image"):
                    asset = audit.ROOT / row["image"].lstrip("/")
                    self.assertEqual(asset.read_bytes()[8:12], b"WEBP")
                audio = script(row).get("audio", {})
                if "effect" in audio:
                    self.assertTrue((audit.ROOT / "story/bl/audio" / audio["effect"]).is_file())
        self.assertEqual(features, set(game["requiredStoryFeatures"]))
        card, bucket = lines("bl", 1)[-2:]
        self.assertTrue(card["image"].endswith("/card.webp"))
        self.assertEqual(card["optionalCardEffects"]["enter"]["target"], "item")
        self.assertEqual(script(card)["audio"]["effect"], "paper.mp3")
        self.assertIn("bucket", bucket["name"])
        leak = lines("bl", 5)[1]
        self.assertEqual(script(bucket)["audio"]["effect"], script(leak)["audio"]["effect"])
        self.assertIn("Last night", leak["name"])
        self.assertIn("return the book yesterday", lines("bl", 5)[2]["name"])

    def test_both_memories_keep_the_kite_on_the_spine(self):
        self.assertIn("page six", lines("bl", 3)[0]["name"])
        self.assertIn("wet grass", lines("bl", 4)[-2]["name"])
        self.assertIn("take off my shoes", lines("bl", 4)[-1]["name"])
        choice, = (r for r in lines("bl", 5) if r["actions"])
        self.assertEqual(choice["replyActor"], "Milo")
        labels = {script(r)["id"]: r for r in lines("bl", 5) if "id" in script(r)}
        self.assertEqual({script(a)["next"] for a in choice["actions"]}, {"luz", "milo"})
        self.assertTrue(lines("bl", 7)[-1]["image"].endswith("/ladder.webp"))
        for a in choice["actions"]:
            self.assertFalse(a["countsAsAnswer"])
            self.assertEqual(a["score"], 0)
            state = json.loads(json.dumps(script(a)["set"]))
            reader = state["blReader"]
            self.assertEqual(script(labels[reader])["next"], "pages")
            rows = [row for row in lines("bl", 8)
                    if script(row).get("condition", {}).get("value", reader) == reader]
            self.assertEqual([r["image"].split("/")[-1] for r in rows if "image" in r],
                             ["catch.webp" if reader == "luz" else "prints.webp", "spine.webp"])
            self.assertIn("Dad was there" if reader == "luz" else "page six", rows[1]["name"])
            self.assertIn("I'll take today", rows[-4]["name"])
            self.assertIn("both our names", rows[-3]["name"])
            self.assertIn("spine", rows[-2]["name"])
            self.assertIn("boy", rows[-1]["name"])
            self.assertEqual(script(rows[-1])["audio"]["effect"], "stamp.mp3")
            self.assertFalse(any(r["actions"] for r in rows))

    def test_permission_changes_owner_and_object(self):
        self.assertIn("provided no one else", lines("bl", 1)[1]["name"])
        self.assertEqual(accepted(lines("bl", 3)[4]), {"then i have to give tuesday back"})
        owners = lines("bl", 6)[0]
        self.assertEqual(owners["replyActor"], "Luz")
        self.assertEqual(" ".join(script(owners)["words"]), "Yes, provided the owners agree to share them.")
        last = lines("bl", 7)
        self.assertIn("if you're willing", last[4]["name"])
        self.assertIn("Count me in", last[5]["name"])
        self.assertIn("spool", last[6]["name"])
        task, = (x for x in last if x["dialogType"] == "Write")
        self.assertEqual(task["meta"], "sentenceCheck")
        self.assertEqual(task["replyActor"], "Milo")
        self.assertNotIn("words", script(task))
        self.assertIn("provided", task["name"])
        forms = accepted(task)
        self.assertEqual(len(forms), len(task["actions"]))
        self.assertTrue(all("provided" in f and ("tomorrow" in f or "in the morning" in f) for f in forms))
        self.assertTrue({"provided i get it back tomorrow it's yours",
                         "you can borrow it provided you return it first thing tomorrow",
                         "yes provided it's back tomorrow morning"} <= forms)
        self.assertFalse({"provided you return it tomorrow", "yes provided you return it today",
                          "no provided you return it tomorrow", "yes you can borrow it"} & forms)
        self.assertEqual(script(last[8])["id"], script(task)["onMiss"])
        self.assertEqual(script(task)["mistakes"]["hintAfter"], 2)
        self.assertIn("First thing", after_reply(last, task)["name"])
