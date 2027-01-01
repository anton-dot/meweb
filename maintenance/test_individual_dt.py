"""The Daily Truth. Verify the visual evidence, radio correction and both deliveries."""
import itertools
import unittest

import check_story_translations as audit
from story_actions import sequence
from test_story_actions import accepted, scene, script, lines
from test_story_genres import after_reply, answer_key


KEY = "g_daily_truth"


class Correction(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.module = audit.read(f"module/{KEY}.json")

    def test_same_bucket_different_angle(self):
        audit.check_story(KEY)
        self.assertEqual(list(sequence(KEY)), "decision choice words proofread write".split())
        first = lines("dt", 1)[-1]["image"]
        self.assertEqual(first, lines("dt", 2)[0]["image"])
        printing = lines("dt", 3)
        self.assertIn("question mark", printing[2]["name"])
        self.assertEqual(printing[1]["image"], printing[2]["image"])
        self.assertEqual(script(printing[-1])["audio"]["effect"], "press.mp3")
        rows = lines("dt", 5)
        choice, = (r for r in rows if r["actions"])
        self.assertEqual(choice["replyActor"], "Alma")
        self.assertEqual(rows[0]["image"], first)
        self.assertNotEqual(rows[1]["image"], first)
        self.assertEqual(rows[1]["image"], choice["image"])
        self.assertFalse(any("parking" in r["name"].lower() for r in rows[:rows.index(choice)]))
        self.assertEqual(accepted(choice), {"crew digs up library parking lot"})
        targets = {script(a).get("onMiss", script(choice)["onMiss"]) for a in
                   choice["actions"] if not a["isCorrect"]}
        i = rows.index(choice)
        self.assertEqual(targets, {script(r)["id"] for r in rows[i+1:i+3]})
        self.assertEqual(after_reply(rows, choice)["image"], first)
        assembled, = (r for r in lines("dt", 6) if r["actions"])
        self.assertEqual(assembled["replyActor"], "Taro")
        self.assertIn("students design outdoor reading room", accepted(assembled))
        self.assertEqual(assembled["image"], "/story/dt/img/plan.webp")

    def test_editing_board_replaces_both_the_source_and_the_claim(self):
        chapter = scene("dt", 7)
        self.assertIn("proofread", chapter["requiredStoryFeatures"])
        self.assertIn("proofread", self.module["requiredStoryFeatures"])
        rows = chapter["items"]
        task, = (r for r in rows if "puzzle" in script(r))
        self.assertNotIn("replyActor", task)
        self.assertFalse(task["actions"])
        board = script(task)["puzzle"]
        self.assertEqual(board["kind"], "proofread")
        self.assertEqual(board["hint"], script(task)["mistakes"]["hint"])
        self.assertFalse(script(task)["mistakes"]["penalty"])
        i = rows.index(task)
        self.assertEqual(script(rows[i+1])["id"], script(task)["onMiss"])
        self.assertEqual(script(rows[i-1])["audio"]["effect"], "radio.mp3")
        # Simulate EditingBoard using its zero-based token and option IDs.
        tokens = board["tokens"]
        choices = {i: t for i, t in enumerate(tokens) if isinstance(t, dict)}
        self.assertEqual(set(choices), {0, 1})
        state = [t["options"][0] if j in choices else t for j, t in enumerate(tokens)]
        self.assertIn(" ".join(state), rows[i-1]["name"])
        target = "Our headline suggested the library would close."
        labels = self.module["storyTranslations"]
        for label in state + [target] + [w for t in choices.values() for w in t["options"]]:
            self.assertEqual(set(labels[label]), audit.LANGS)
        demo = iter(board["demo"])
        for index in demo:
            key = next(demo)
            self.assertRegex(key, "^w[0-9]+$")
            state[index] = choices[index]["options"][int(key[1:])]
        self.assertEqual(" ".join(state), target)
        for a, b in itertools.product(range(3), repeat=2):
            text = " ".join([choices[0]["options"][a], choices[1]["options"][b], *tokens[2:]])
            self.assertEqual(text == target, (a, b) == (choices[0]["answer"], choices[1]["answer"]))
        self.assertEqual(after_reply(rows, task)["name"], target)
        self.assertIn("on the air", rows[i+3]["name"])

    def test_two_readerships_get_the_same_correction(self):
        rows = lines("dt", 7)
        headline, = (r for r in rows if r["dialogType"] == "Write")
        self.assertIn("Regular hours", rows[rows.index(headline)-1]["name"])
        self.assertNotIn("words", script(headline))
        self.assertEqual(headline["replyActor"], "Taro")
        variants = accepted(headline)
        self.assertEqual(len(variants), len(headline["actions"]))
        self.assertIn("library stays open during construction", variants)
        self.assertIn("library open regular hours during construction", variants)
        self.assertNotIn("library open after construction", variants)
        self.assertNotIn("open", headline["name"].lower())
        self.assertFalse(any("open" in t["name"].lower() for t in headline["translates"]))
        self.assertIn("library keeps regular hours during construction", variants)
        self.assertIn("construction won't change library hours", variants)
        self.assertIn("library open as usual during construction", variants)
        self.assertIn("construction won't affect library access", variants)
        self.assertNotIn("library extends hours during construction", variants)
        self.assertTrue(variants.isdisjoint(answer_key(r["name"]) for r in rows[:rows.index(headline)]))
        decision, = (r for r in lines("dt", 4) if r["actions"])
        end = lines("dt", 8)
        for option in decision["actions"]:
            self.assertFalse(option["countsAsAnswer"])
            state = script(option)["set"]
            self.assertEqual(state["dtHelp"], script(option)["next"])
            callback, = (r for r in end if (c := script(r).get("condition"))
                         and state[c["variable"]] == c["value"])
            self.assertEqual(callback["image"], f"/story/dt/img/{state['dtHelp']}.webp")
        self.assertEqual(end[-2]["image"], lines("dt", 3)[1]["image"])
        self.assertEqual(end[-1]["image"], after_reply(rows, headline)["image"])
        self.assertNotEqual(end[-2]["image"], end[-1]["image"])
        self.assertEqual(end[-1]["name"], "Both editions.")
