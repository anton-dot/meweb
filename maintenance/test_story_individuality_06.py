"""Independent rescue orders, editable tickets and the intent behind two locks."""
import itertools
import unittest

import check_story_translations as audit
from story_actions import sequence
from test_story_actions import accepted, script
from test_story_genres import SHIFT, WAITER, scenes, after_reply, answer_key


class Rescue(unittest.TestCase):
    def test_elevator_gives_the_direction_but_not_the_speed(self):
        chapters = [s["items"] for _, s in scenes(SHIFT)]
        support, = (r for r in chapters[1] if r["actions"])
        self.assertEqual(script(support)["words"], ["Back", "up", "a", "little."])
        self.assertEqual(support["replyActor"], "Tessa")
        self.assertIn("slides free", after_reply(chapters[1], support)["name"])
        scene = chapters[5]
        cue, = (r for r in scene if r["actions"])
        self.assertEqual((cue["replyActor"], cue["dialogType"]), ("Tessa", "Talk"))
        self.assertNotIn("words", script(cue))
        self.assertNotIn("condition", script(cue))
        self.assertNotRegex(cue["name"].lower(), r"slow|back|reverse")
        forms = accepted(cue)
        self.assertEqual(len(forms), len(cue["actions"]))
        self.assertTrue({"back up slowly", "dot back up slowly", "slowly move back",
                         "roll backwards slowly", "reverse slowly", "back away slowly"} <= forms)
        self.assertFalse({"move forward", "back up", "go slowly", "back up fast"} & forms)
        self.assertTrue(all("slow" in s or "nice and easy" in s for s in forms))
        self.assertFalse(any(answer_key(row["name"]) in forms for ch in chapters[:5] for row in ch))
        i = scene.index(cue)
        for row, file, written in zip(scene[i-2:i], ["squeak.mp3", "quack.mp3"], ["Squeak", "Quack"]):
            sound = script(row)["audio"]
            self.assertTrue((audit.ROOT / "story/ns/audio" / sound["effect"]).is_file())
            self.assertEqual(sound["effect"], file)
            self.assertIn(written, row["name"])
            self.assertGreaterEqual(sound["pauseMs"], 836)
        retry, model, print_row = scene[i+1:i+4]
        self.assertEqual(script(cue)["onMiss"], script(retry)["id"])
        self.assertIn("elevator", retry["name"])
        self.assertEqual(script(cue)["mistakes"]["hintAfter"], 2)
        self.assertEqual(model["actor"], "Tessa")
        self.assertEqual(model["name"], script(cue)["results"]["words"][0]["name"])
        self.assertEqual({script(a)["next"] for a in cue["actions"]}, {script(print_row)["id"]})
        self.assertIn("footprint", print_row["name"])
        self.assertIn("dad", scene[-1]["name"])
        self.assertIn("family", chapters[-1][-1]["name"])
        self.assertFalse(any(r["actions"] or script(r).get("puzzle")
                             for c in chapters[6:] for r in c))


class Orders(unittest.TestCase):
    def test_fix_both_soups_before_the_salad(self):
        self.assertEqual(list(sequence(WAITER)), ["choice", "words", "proofread", "write", "choice", "write"])
        chapters = [s["items"] for _, s in scenes(WAITER)]
        soup = chapters[1]
        task, = (x for x in soup if "puzzle" in script(x))
        self.assertFalse(task["actions"])
        self.assertNotIn("replyActor", task)
        i = soup.index(task)
        self.assertIn("mom orders tomato soup", soup[1]["name"])
        self.assertIn("dad orders chicken soup", soup[1]["name"])
        self.assertEqual(script(task)["onMiss"], script(soup[i + 1])["id"])
        self.assertFalse(script(task)["mistakes"]["penalty"])
        puzzle = script(task)["puzzle"]
        self.assertEqual(puzzle["kind"], "proofread")
        self.assertEqual(puzzle["hint"], script(task)["mistakes"]["hint"])
        words = puzzle["tokens"]
        # Mirror EditingBoard's zero-based token and w<index> commands.
        choices = {i: t for i, t in enumerate(words) if isinstance(t, dict)}
        state = [t["options"][0] if i in choices else t for i, t in enumerate(words)]
        self.assertEqual(state, ["Mom", "chicken", "soup", "Dad", "tomato", "soup"])
        labels = audit.read("module/" + WAITER + ".json")["storyTranslations"]
        for name in state + [puzzle["hint"]]:
            self.assertEqual(set(labels[name]), audit.LANGS)
        for token in choices.values():
            for name in token["options"]:
                self.assertEqual(set(labels[name]), audit.LANGS)
        moves = iter(puzzle["demo"])
        for pos in moves:
            key = next(moves)
            self.assertRegex(key, "^w[0-9]+$")
            state[pos] = choices[pos]["options"][int(key[1:])]
        goal = ["Mom", "tomato", "soup", "Dad", "chicken", "soup"]
        self.assertEqual(state, goal)
        for first, second in itertools.product(range(3), repeat=2):
            correct = (first, second) == (choices[1]["answer"], choices[4]["answer"])
            self.assertEqual(correct, (choices[1]["options"][first], choices[4]["options"][second])
                             == ("tomato", "chicken"))
        self.assertIn("S or a P", soup[-2]["name"])
        self.assertIn("salad", soup[-1]["name"])
        self.assertIn("small pizza", chapters[2][5]["name"])
        self.assertEqual(script(soup[i+2])["audio"], script(chapters[3][4])["audio"])
        self.assertTrue((audit.ROOT / "story/s26/audio/pencil.mp3").is_file())
        self.assertEqual(chapters[-1][-1]["name"], "My Favorite Waiter.")
