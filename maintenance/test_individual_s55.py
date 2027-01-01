"""The roc must learn what will support the boat and then his own weight."""
import json
import unittest

import check_story_translations as audit
from story_actions import sequence
from test_story_actions import accepted, lines, scene, script
from test_story_genres import after_reply, answer_key


KEY = "g_rocs_first_landing"


def portraits(n):
    return {a["id"]: a for a in scene("s55", n)["actors"]}


class FirstLanding(unittest.TestCase):
    def test_the_voice_above_the_boat_and_the_first_two_instructions(self):
        audit.check_story(KEY)
        self.assertEqual(list(sequence(KEY)), ["choice", "words", "write", "letter"])
        opening = lines("s55", 1)
        speaker = portraits(1)[opening[3]["actor"]]
        self.assertNotIn("roc", speaker["name"].lower())
        self.assertEqual(speaker["voice"], portraits(2)["Roc"]["voice"])
        self.assertEqual(opening[3]["actor"], opening[5]["actor"])
        self.assertTrue(opening[2]["image"].endswith("/asleep.webp"))
        self.assertTrue(portraits(1)[opening[4]["actor"]]["image"].endswith("/salim.webp"))
        for n in (2, 3, 4):
            cast = portraits(n)
            self.assertNotEqual(cast["Salim"]["image"], cast["Roc"]["image"])
            task, = (r for r in lines("s55", n) if r["actions"])
            self.assertEqual(task["replyActor"], "Salim")
            self.assertTrue(cast[task["replyActor"]]["image"].endswith("/salim.webp"))
        turn = lines("s55", 2)
        self.assertEqual(accepted(turn[6]), {"first turn left then fly straight ahead"})
        self.assertIn("mountains", turn[7]["name"])
        self.assertEqual(after_reply(turn, turn[6])["image"], scene("s55", 2)["bg"])
        roof = lines("s55", 3)
        self.assertTrue(roof[1]["image"].endswith("/father.webp"))
        self.assertIn("lower", roof[5]["name"])
        self.assertEqual(" ".join(script(roof[6])["words"]), "Wait until we're over the water.")
        self.assertEqual(roof[6]["image"], roof[7]["image"])

    def test_two_commands_with_a_specific_release_condition(self):
        rows = lines("s55", 4)
        task, = (r for r in rows if r["dialogType"] == "Write")
        i = rows.index(task)
        self.assertEqual(task["image"], rows[i+1]["image"])
        self.assertEqual(task["image"], scene("s55", 4)["bg"])
        for title in [task, *task["translates"]]:
            self.assertIn("water", title["name"])
            self.assertIn("float", title["name"])
        self.assertNotIn("words", script(task))
        self.assertFalse(any("lower" in r["name"].lower() for r in rows[:i+1]))
        answers = accepted(task)
        self.assertEqual(len(answers), len(task["actions"]))
        self.assertTrue(all("water" in text or "float" in text for text in answers))
        for text in ("Gently lower the boat until it floats. Then let go.",
                     "Lower the boat until it floats. Then let go.",
                     "Lower the boat into the water, then open your claws.",
                     "Lower the boat. Don't let go until it floats.",
                     "Lower the boat. Do not let go until it floats.",
                     "Lower the boat until it's floating. Then let go.",
                     "First put the boat in the water. Then let go.",
                     "Set the boat down on the water and then let go."):
            self.assertIn(answer_key(text), answers)
        for text in ("Lower the boat first. Then let go.", "Wait until we're over the water.",
                     "Lower it, then open your claws.", "Lower the boat until it floats.",
                     "Release the boat, then lower it into the water."):
            self.assertNotIn(answer_key(text), answers)
        model, = script(task)["results"]["words"]
        hint = script(task)["mistakes"]["hint"]
        self.assertEqual(hint, "✓ " + model["name"])
        self.assertIn("until it floats", model["name"])
        labels = audit.read(f"module/{KEY}.json")["storyTranslations"][hint]
        for t in model["translates"]:
            self.assertEqual(labels[t["lang"][:2]], hint + " · " + t["name"])
        for n in range(1, 4):
            self.assertTrue(answers.isdisjoint(answer_key(r["name"]) for r in lines("s55", n)))

    def test_the_water_supports_the_boat_before_the_claws_open(self):
        rows = lines("s55", 4)
        splash = after_reply(rows, rows[4])
        at = rows.index(splash)
        self.assertEqual(script(splash)["audio"]["effect"], "splash.mp3")
        self.assertTrue(splash["image"].endswith("/hold.webp"))
        self.assertEqual(splash["image"], splash["bg"])
        self.assertIn("so light", rows[at+1]["name"])
        self.assertIn("holding us up", rows[at+2]["name"])
        for r in rows[at+1:at+3]:
            self.assertEqual(r["image"], splash["image"])
        released = rows[at+3]
        self.assertTrue(released["image"].endswith("/afloat.webp"))
        self.assertIn("waves back", released["name"])
        for item in [splash, released]:
            self.assertNotIn(item["image"], json.dumps(rows[:rows.index(item)]))

    def test_the_bird_transfers_the_lesson_to_the_sand(self):
        rows = lines("s55", 5)
        cast = portraits(5)
        self.assertTrue(cast["Salim"]["image"].endswith("/shore.webp"))
        self.assertIn("water held you", rows[4]["name"])
        task = rows[5]
        self.assertNotIn("replyActor", task)
        parts = script(task)["puzzle"]["parts"]
        for r in rows[:5] + [rows[6]]:
            if r["actor"]:
                image = cast[r["actor"]]["image"]
                self.assertNotIn(image, [parts[1]["image"], parts[2]["image"], scene("s55", 6)["bg"]])
        touch = after_reply(rows, task)
        self.assertEqual(touch["image"], parts[1]["image"])
        self.assertIn("wide open", touch["name"])
        self.assertEqual(cast[rows[-1]["actor"]]["image"], parts[2]["image"])
        self.assertEqual(cast[rows[-1]["actor"]]["voice"], cast["Roc"]["voice"])
        end = lines("s55", 6)
        self.assertTrue(end[-2]["image"].endswith("/little.webp"))
        self.assertTrue(end[-1]["image"].endswith("/06.webp"))
        self.assertIn("other sandal", end[-1]["name"])
