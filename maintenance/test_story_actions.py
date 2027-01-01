"""Regression checks for decisions in the first five B2 stories."""
import json
import unittest

import check_story_translations as audit
from story_actions import sequence
from test_story_genres import after_reply, answer_key


def scene(folder, n):
    return audit.read(f"story/{folder}/dlg/{n:02}-scene.json")


def lines(folder, n):
    return scene(folder, n)["items"]


def script(row):
    return row.get("story", {})


def accepted(row):
    return {answer_key(a["name"]) for a in row["actions"] if a["isCorrect"]}


def writing(folder, n):
    prompt, = (r for r in lines(folder, n) if r.get("meta") == "sentenceCheck")
    return accepted(prompt)


class StoryActions(unittest.TestCase):
    def test_player_sequences(self):
        for key, expected in {
            "g_city_of_lies": "contradiction choice words talk write",
            "g_parallel_worlds": "choice decision words write",
            "g_wordsmith": "choice words write talk write",
            "g_mirror_republic": "choice decision words deduction write",
            "g_second_adam": "choice words game game write",
        }.items():
            with self.subTest(story=key):
                self.assertEqual(list(sequence(key)), expected.split())

    def test_find_the_lie_before_seeing_the_crack(self):
        chapter = scene("cl", 3)
        rows = chapter["items"]
        board, = (r for r in rows if "puzzle" in script(r))
        i = rows.index(board)
        self.assertNotIn("replyActor", board)
        puzzle = script(board)["puzzle"]
        docs = {script(r)["give"]["id"]: r for r in rows[:i] if "give" in script(r)}
        self.assertEqual(set(docs), {"guestList", "stoneNote"})
        self.assertEqual(puzzle["missing"], script(docs["guestList"])["id"])
        self.assertLess(rows.index(docs["guestList"]), rows.index(docs["stoneNote"]))
        ui = audit.read("module/g_city_of_lies.json")["storyTranslations"]
        for r in docs.values():
            self.assertEqual(r["optionalCardEffects"]["collect"], "flyToBag")
            for key in ("name", "text"):
                self.assertEqual(ui[script(r)["give"][key]].keys(), audit.LANGS)
        speech = " ".join(r["name"] for r in lines("cl", 2) if r["actor"] == "Lale")
        guests, arch = puzzle["statements"]
        self.assertIn("six kings", guests)
        self.assertIn("crack", arch)
        for claim in (guests, arch):
            self.assertIn(claim, speech)
            self.assertEqual(ui[claim].keys(), audit.LANGS)
        self.assertEqual((puzzle["statement"], puzzle["evidence"]), (arch, "stoneNote"))
        # Both wrong pairs using the register get a different retry from the
        # report about a split stone paired with the invitation claim.
        self.assertEqual(script(board)["onMiss"], {"guestList": "guests", "*": "stone"})
        retries = {script(r)["id"]: r["name"] for r in rows[i + 1:i + 3]}
        self.assertIn("invitations", retries["guests"])
        self.assertIn("kings", retries["stone"])
        reveal = rows[i + 3]["image"]
        self.assertIn("crack", rows[i + 3]["name"])
        self.assertNotIn(reveal, json.dumps([chapter["bg"], chapter["actors"], rows[:i + 3]]))
        self.assertIn("i promise to pay for the repairs myself", writing("cl", 7))

    def test_roof_choice_changes_gift_but_preserves_negotiation(self):
        rows = lines("pw", 5)
        choice, = (r for r in rows if any("set" in script(a) for a in r["actions"]))
        self.assertEqual(choice["replyActor"], "Joy")
        labels = {script(r)["id"]: r for r in rows if "id" in script(r)}
        self.assertEqual({script(a)["next"] for a in choice["actions"]}, {"bench", "beans"})
        callbacks = [r for r in lines("pw", 8) if "condition" in script(r)]
        self.assertEqual(len(callbacks), 2)
        for a in choice["actions"]:
            self.assertTrue(a["isCorrect"])
            self.assertFalse(a["countsAsAnswer"])
            self.assertEqual(a["score"], 0)
            branch = script(a)["next"]
            self.assertEqual(script(labels[branch])["next"], "roofs")
            self.assertIn("roofs", labels)
            state = json.loads(json.dumps(script(a)["set"]))
            self.assertEqual(state, {"pwRoof": branch})
            shown = []
            for r in callbacks:
                check = script(r)["condition"]
                self.assertEqual(check["operator"], "==")
                if state[check["variable"]] == check["value"]:
                    shown.append(r["name"])
            self.assertEqual(len(shown), 1)
            self.assertIn("book" if branch == "bench" else "beans", shown[0])
        self.assertIn("as long as the tree stays i'll give up my roses", writing("pw", 7))

    def test_brother_can_still_say_no_after_repayment(self):
        self.assertIn("i'm sorry i'll make up for the lost wages", writing("ws", 6))
        rows = lines("ws", 7)
        answer, = (r for r in rows if r["dialogType"] == "Write")
        self.assertIn("Not tonight", " ".join(r["name"] for r in rows[:rows.index(answer)]))
        self.assertIn("take your time", accepted(answer))
        self.assertNotIn("you still have time", accepted(answer))
        self.assertEqual(answer["replyActor"], "Pru")
        self.assertIn("lent me his violin", after_reply(rows, answer)["name"])
        self.assertNotEqual(scene("ws", 7)["bg"], rows[-1]["bg"])
        self.assertEqual(rows[-1]["optionalCardEffects"]["enter"]["type"], "curtain")

    def test_stop_in_sync_before_the_check(self):
        rows = lines("mr", 4)
        board, = (r for r in rows if "puzzle" in script(r))
        puzzle = script(board)["puzzle"]
        ui = audit.read("module/g_mirror_republic.json")["storyTranslations"]
        self.assertEqual(puzzle["demo"], [step["answer"] for step in puzzle["steps"]])
        history = []
        for step in puzzle["steps"]:
            for key in [step["clue"], "\n".join(history + [step["clue"]]), *step["options"]]:
                self.assertEqual(ui[key].keys(), audit.LANGS)
            history.append("+ " + step["options"][step["answer"]])
        self.assertEqual(history, ["+ Sit down in place.", "+ Watch her fingers and sit on three."])
        self.assertIn("one finger", after_reply(rows, board)["name"])
        self.assertEqual(lines("mr", 5)[0]["optionalEffects"][0]["type"], "flash")
        guard = writing("mr", 6)
        self.assertIn("you don't have to wait until noon", guard)
        self.assertNotIn("you must not wait until noon", guard)

    def test_piano_cues_work_without_audio_or_language_points(self):
        recording = lines("sa", 3)[-1]
        self.assertIn("cough", recording["name"])
        rows = lines("sa", 6)
        bench, cough = (r for r in rows if r["actions"] and "audio" in script(r))
        self.assertIn("squeak", bench["name"])
        self.assertIn("coughs", cough["name"])
        self.assertIs(after_reply(rows, bench), cough)
        self.assertEqual(accepted(bench), {"i'll wait"})
        self.assertEqual(accepted(cough), {"i'll play"})
        for r in (bench, cough):
            self.assertEqual(r["replyActor"], "Vera")
            retry = rows[rows.index(r) + 1]
            self.assertEqual(script(retry)["id"], script(r)["onMiss"])
            self.assertEqual(retry["actor"], "Adam")
            for a in r["actions"]:
                self.assertFalse(a["countsAsAnswer"])
                self.assertEqual(a["score"], 0)
        early, = (a for a in bench["actions"] if not a["isCorrect"])
        clips = [script(r)["audio"]["effect"] for r in
                 (recording, bench, early, cough, after_reply(rows, cough))]
        self.assertEqual(clips, ["recording.mp3", "bench.mp3", "early.mp3", "cue.mp3", "entrance.mp3"])
        for clip in clips:
            self.assertGreater((audit.ROOT / "story/sa/audio" / clip).stat().st_size, 0)
        self.assertIn("can you nod when it's time to play", writing("sa", 7))
        finale = lines("sa", 8)
        self.assertFalse(any(r["actions"] for r in finale))
        self.assertEqual(finale[1]["bg"], "/story/sa/bg/08.webp")


if __name__ == "__main__":
    unittest.main()
