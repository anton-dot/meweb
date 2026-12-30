"""Regression checks for the negative, greenhouse and first contact."""
import json
import unittest

import check_story_translations as audit
from test_story_genres import after_reply, answer_key


def lines(folder, chapter):
    return audit.read(f"story/{folder}/dlg/{chapter:02}-scene.json")["items"]


def accepted(prompt):
    return {answer_key(a["name"]) for a in prompt["actions"] if a["isCorrect"]}


def script(row):
    return row.get("story", {})


class StoryClues(unittest.TestCase):
    def test_negative_identifies_a_hand_before_nico_makes_a_guess(self):
        rows = lines("mt", 6)
        find, = [r for r in rows if "search" in script(r)]
        board = script(find)["search"]
        self.assertNotIn("replyActor", find)
        self.assertEqual(rows[rows.index(find) - 1]["image"], board["image"])
        self.assertEqual((board["width"], board["height"]), (960, 640))
        self.assertEqual(board["targets"], ["ring"])
        # The stone at (516, 378) in negative.webp must have a unique hit.
        hits = []
        for spot in board["spots"]:
            x, y = spot["x"], spot["y"]
            right, bottom = x + spot["w"], y + spot["h"]
            self.assertTrue(0 <= x < right <= board["width"])
            self.assertTrue(0 <= y < bottom <= board["height"])
            if x <= 516 < right and y <= 378 < bottom:
                hits.append(spot["id"])
        self.assertEqual(hits, board["targets"])
        replies = script(find)["onMiss"]
        i = rows.index(find)
        retries = {script(r)["id"]: r for r in rows[i + 1:i + 3]}
        self.assertIn("shirt", retries[replies["shirt"]]["name"])
        self.assertIn("hand", retries[replies["*"]]["name"])
        self.assertTrue(all(set(script(r)) == {"id"} for r in retries.values()))
        self.assertIn("my ring", rows[i + 3]["name"])
        guess, = [r for r in rows if r["dialogType"] == "Write"]
        self.assertGreater(rows.index(guess), i + 3)
        self.assertIn("you might have been sitting behind me", accepted(guess))
        self.assertIn("maybe you sat behind me", accepted(guess))
        self.assertNotIn("you must have sat behind me", accepted(guess))

    def test_mars_choice_survives_resume_and_both_routes_reach_the_reports(self):
        fork = lines("mm", 4)
        decision, = [r for r in fork if any("set" in script(a) for a in r["actions"])]
        self.assertEqual(decision["replyActor"], "Dev")
        labels = {script(r)["id"]: r for r in fork if "id" in script(r)}
        self.assertEqual({script(a)["next"] for a in decision["actions"]}, {"log", "vent"})
        for action in decision["actions"]:
            self.assertTrue(action["isCorrect"])
            self.assertFalse(action["countsAsAnswer"])
            self.assertEqual(action["score"], 0)
            branch = script(action)["next"]
            with self.subTest(branch=branch):
                self.assertEqual(script(labels[branch])["next"], "ducts")
                self.assertIn("air ducts", labels["ducts"]["name"])
                state = json.loads(json.dumps(script(action)["set"]))
                self.assertEqual(state, {"mmCheck": branch})
                route = [labels[branch], labels["ducts"]]
                for chapter in (5, 6, 7):
                    for row in lines("mm", chapter):
                        condition = script(row).get("condition")
                        if condition:
                            self.assertEqual(condition["operator"], "==")
                            if state[condition["variable"]] != condition["value"]:
                                continue
                        route.append(row)
                text = [r["name"] for r in route]
                self.assertEqual(sum("1:17 a.m." in t for t in text), 1)
                self.assertEqual("1:17 a.m." in text[0], branch == "log")
                self.assertEqual(any("log again" in t for t in text), branch == "log")
                self.assertEqual(any("napkin's sticking" in t for t in text), branch == "vent")
                beam, = [r for r in route if script(r).get("effects")]
                self.assertEqual(script(beam)["effects"][0]["type"], "highlight")
                self.assertFalse(beam["actor"])
                self.assertEqual(script(route[route.index(beam) + 1])["effects"], [])
                charge, forecast = [r for r in route if r["dialogType"] == "Write"]
                self.assertIn("the battery is draining", accepted(charge))
                self.assertIn("the battery dropped from 30% to 10%", accepted(charge))
                self.assertIn("it should last another five minutes", accepted(forecast))
                self.assertNotIn("it will last fifteen minutes", accepted(forecast))

    def test_sound_cues_follow_the_actions_in_order(self):
        for folder, chapters, expected in (
            ("mt", (7,), ["tear.mp3", "oldprint.mp3"]),
            ("mm", (7, 8), ["drop.mp3", "crunch.mp3"]),
            ("sp", (3,), ["wheel2.mp3", "wheel1.mp3"]),
        ):
            with self.subTest(folder=folder):
                cues = [script(r).get("audio", {}) for n in chapters for r in lines(folder, n)]
                sounds = [cue for cue in cues if cue.get("effect")]
                self.assertEqual([cue["effect"] for cue in sounds], expected)
                for cue in sounds:
                    self.assertGreater(cue["pauseMs"], 0)
                    asset = audit.ROOT / "story" / folder / "audio" / cue["effect"]
                    self.assertGreater(asset.stat().st_size, 0)
        prints = [script(r)["effects"] for r in lines("mt", 7) if "effects" in script(r)]
        self.assertEqual(prints[0][0]["type"], "memory")
        self.assertEqual(prints[1], [])

    def test_wheel_observations_keep_the_evidence_visible_on_both_retries(self):
        rows = lines("sp", 3)
        task, = [r for r in rows if r["actions"]]
        i = rows.index(task)
        for r in rows[i - 1:i + 3]:
            self.assertEqual(r["image"], "/story/sp/img/signals.webp")
        self.assertEqual(accepted(task), {"the flashes were brighter the second time"})
        wrong = [a for a in task["actions"] if not a["isCorrect"]]
        replies = {script(r)["id"]: r["name"] for r in rows[i + 1:i + 3]}
        for a in wrong:
            target = script(a).get("onMiss", script(task)["onMiss"])
            self.assertIn("gaps" if "farther" in a["name"] else "Danger", replies[target])
        self.assertEqual(len(wrong), 2)
        self.assertIn("three flashes", after_reply(rows, task)["name"])

    def test_rover_waits_then_follows_the_tracks_before_the_next_prediction(self):
        rows = lines("sp", 6)
        guide, = [r for r in rows if "puzzle" in script(r)]
        puzzle = script(guide)["puzzle"]
        self.assertEqual(puzzle["kind"], "deduction")
        self.assertEqual(guide["actor"], "Neve")
        self.assertEqual(script(rows[rows.index(guide) - 1])["effects"][0]["type"], "zoom")
        self.assertEqual(script(guide)["effects"], [])
        answers = []
        for step in puzzle["steps"]:
            self.assertTrue(0 <= step["answer"] < len(step["options"]))
            answers.append(step["options"][step["answer"]])
        self.assertEqual(answers, ["Hold still.", "Back up to your left."])
        self.assertEqual(puzzle["demo"], [step["answer"] for step in puzzle["steps"]])
        retry = rows[rows.index(guide) + 1]
        self.assertEqual(script(retry), {"id": script(guide)["onMiss"]})
        self.assertIn("tracks", after_reply(rows, guide)["name"])
        observed, forecast = [r for r in lines("sp", 7) if r["dialogType"] == "Write"]
        self.assertIn("the branches have bent", accepted(observed))
        self.assertIn("the arch should widen", accepted(forecast))
        self.assertFalse(accepted(observed) & accepted(forecast))
