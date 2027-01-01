"""Mai's back room, the two strings and the only star with a patch."""
import itertools
import unittest

import check_story_translations as audit
from story_actions import sequence
from test_story_actions import accepted, lines, scene, script
from test_story_genres import after_reply, answer_key


KEY = "g_lanterns_for_the_moon"


def light(board, taps):
    """Lighting toggles lanterns and casts four straight rays up to a wall."""
    width, height = board["width"], board["height"]
    floor = set(range(width * height)) - set(board["walls"])
    bulbs = set()
    for i in taps:
        if i not in floor:
            raise ValueError(i)
        bulbs.symmetric_difference_update([i])
    bright = bulbs.copy()
    glare = False
    for i in bulbs:
        for dx, dy in [(0, -1), (1, 0), (0, 1), (-1, 0)]:
            y, x = divmod(i, width)
            x, y = x + dx, y + dy
            while 0 <= x < width and 0 <= y < height:
                j = x + y * width
                if j not in floor:
                    break
                bright.add(j)
                glare |= j in bulbs
                x, y = x + dx, y + dy
    return floor - bright, glare


class Lanterns(unittest.TestCase):
    def test_every_lighting_pattern_and_grandmas_hint(self):
        board, = (script(r)["puzzle"] for r in lines("s52", 1) if "puzzle" in script(r))
        self.assertEqual(board["kind"], "lighting")
        self.assertEqual((board["width"], board["height"], board["walls"]), (3, 3, [4]))
        with self.assertRaises(ValueError):
            light(board, [4])
        floor = [i for i in range(9) if i != 4]
        solutions = set()
        for k in range(9):
            for taps in itertools.combinations(floor, k):
                if light(board, taps) == (set(), False):
                    solutions.add(taps)
        self.assertEqual(len(solutions), 7)
        self.assertIn((0, 8), solutions)
        self.assertIn((2, 6), solutions)
        self.assertEqual(set(board["demo"]), {1, 3, 5, 7})
        self.assertEqual(light(board, board["demo"]), (set(), False))
        self.assertTrue(light(board, [1])[0])
        self.assertEqual(light(board, [0, 1, 8]), (set(), True))
        self.assertEqual(light(board, [0, 1, 8, 1]), (set(), False))

    def test_glue_before_repair_and_the_view_from_the_moon(self):
        audit.check_story(KEY)
        self.assertEqual(list(sequence(KEY)), "lighting choice words talk write search".split())
        game = audit.read(f"module/{KEY}.json")
        first = scene("s52", 1)
        for source in (first, game):
            self.assertIn("lighting", source["requiredStoryFeatures"])
        rows = first["items"]
        task, = (r for r in rows if "puzzle" in script(r))
        pos = rows.index(task)
        self.assertNotIn("replyActor", task)
        self.assertIn("glue", rows[pos-3]["name"])
        self.assertIn("dark", rows[pos-2]["name"])
        self.assertIn("middle", rows[pos-1]["name"])
        self.assertIn("remove", task["name"])
        step = script(task)
        self.assertEqual(step["puzzle"]["hint"], step["mistakes"]["hint"])
        self.assertIn("above", step["puzzle"]["hint"])
        self.assertIn("below", step["puzzle"]["hint"])
        self.assertEqual(step["mistakes"]["hintAfter"], 2)
        self.assertFalse(step["mistakes"]["penalty"])
        self.assertEqual(step["onMiss"], script(rows[pos+1])["id"])
        for cue in [rows[pos+1], *rows[pos+1]["translates"]]:
            self.assertIn("×", cue["name"])
        found = after_reply(rows, task)
        self.assertEqual(found, rows[-1])
        self.assertTrue(found["image"].endswith("/glue.webp"))
        self.assertIn("between the stars", found["name"])
        self.assertIn("look the same", found["name"])
        self.assertEqual(found["optionalCardEffects"]["enter"]["type"], "shine")
        self.assertNotIn(found["image"], [r.get("image") for r in rows[:-1]])
        cuoi = [r["name"] for r in lines("s52", 4) if r["actor"] == "Cuoi"]
        self.assertTrue(any("shop light up" in name and "toes" in name for name in cuoi))
        self.assertEqual(cuoi[-1], "Oh. I can't pay for all that.")

    def test_mai_uses_a_new_landmark_to_guide_cuoi(self):
        for n in range(1, 6):
            data = scene("s52", n)
            cast = {a["id"]: a["image"] for a in data["actors"]}
            for actor, image in cast.items():
                self.assertEqual(image, f"/story/s52/img/{actor.lower()}.webp")
            for i, r in enumerate(data["items"]):
                if r["actions"]:
                    self.assertEqual(r["replyActor"], "Mai")
                    self.assertNotEqual(r["image"], cast["Mai"])
                    self.assertEqual(r["image"], data["items"][i+1]["image"])
        choice = lines("s52", 2)[2]
        self.assertEqual(choice["image"], scene("s52", 1)["bg"])
        self.assertEqual(accepted(choice), {"the one between the two fish"})
        self.assertIn("glues", after_reply(lines("s52", 2), choice)["name"])
        words = lines("s52", 3)[3]
        self.assertTrue(words["image"].endswith("/03.webp"))
        self.assertEqual(" ".join(script(words)["words"]), "The blue string is tied to the roof.")
        landing = lines("s52", 5)
        task, = (r for r in landing if r["dialogType"] == "Write")
        self.assertNotIn("words", script(task))
        self.assertIn("door", task["name"])
        self.assertNotIn("yellow", task["name"])
        self.assertNotIn("above", task["name"])
        voice, = (r for r in landing if r["dialogType"] == "Talk")
        self.assertIs(after_reply(landing, voice), task)
        self.assertEqual(accepted(voice), accepted(task))
        self.assertEqual(script(voice)["onMiss"], script(landing[landing.index(voice)+1])["id"])
        self.assertEqual({script(a)["next"] for a in voice["actions"]},
                         {script(after_reply(landing, task))["id"]})
        self.assertIn("pull the yellow one that's above the door", accepted(task))
        search, = (r for r in landing if "search" in script(r))
        self.assertEqual(task["image"], script(search)["search"]["image"])
        variants = accepted(task)
        self.assertEqual(len(variants), len(task["actions"]))
        for text in ["The yellow one, just above the door!", "Pull the yellow cord over the door.",
                     "Above the door, the yellow string!", "The yellow string is right above the door.",
                     "Pull on the yellow string over the door!"]:
            self.assertIn(answer_key(text), variants)
        for text in ["The yellow one!", "The blue one above the door.", "The yellow one below the door."]:
            self.assertNotIn(answer_key(text), variants)
        self.assertTrue(all("door" in s and "yellow" in s for s in variants))
        landed = after_reply(landing, task)
        self.assertIn("lets go of the blue string", landed["name"])
        self.assertEqual(script(landed)["audio"]["effect"], "landing.mp3")
        self.assertEqual(lines("s52", 6)[-1]["name"], "No. That's how I know it's mine.")
