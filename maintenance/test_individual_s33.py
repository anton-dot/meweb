"""What lift means in the lobby and at the end of the evening."""
import itertools
import json
import unittest

import check_story_translations as audit
from story_actions import sequence
from test_story_actions import accepted, script
from test_story_genres import after_reply, answer_key, scenes


KEY = "g_the_great_british_mix_up"


class ConcertRide(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.game = audit.read(f"module/{KEY}.json")
        cls.data = [s for _, s in scenes(KEY)]
        cls.rows = [s["items"] for s in cls.data]

    def test_london_rehearsal_map_and_portraits(self):
        audit.check_story(KEY)
        self.assertEqual(list(sequence(KEY)), "search choice words groups write".split())
        board = self.game["startMap"]
        self.assertEqual((board["imageW"], board["imageH"]), (768, 1152))
        self.assertEqual([(p["pointX"], p["pointY"]) for p in board["points"]],
                         [(171, 269), (559, 280), (599, 641), (186, 657), (155, 1028), (543, 1056)])
        for chapter, intro in zip(self.data, self.game["storyChapters"]):
            self.assertIn("resume", chapter["requiredStoryFeatures"])
            self.assertEqual(chapter["bg"], intro["bgimg"])
            cast = {a["id"]: a["image"] for a in chapter["actors"]}
            self.assertEqual(cast, {"Zoe": "/story/s33/img/zoe.webp", "Miles": "/story/s33/img/miles.webp"})
            for path in cast.values():
                self.assertTrue((audit.ROOT / path[1:]).is_file())
            for r in chapter["items"]:
                if r["actions"]:
                    self.assertEqual(r["replyActor"], "Zoe")
                else:
                    self.assertNotIn("replyActor", r)

    def test_the_trumpet_hasnt_paid_yet(self):
        hall, curb = self.rows[:2]
        self.assertIn("bus driver", hall[2]["name"])
        self.assertIn("suitcase", hall[4]["name"])
        self.assertEqual(hall[4]["image"], self.data[0]["bg"])
        self.assertEqual(self.data[0]["bg"], self.data[1]["bg"])
        task, = (r for r in curb if "search" in script(r))
        flow = script(task)
        self.assertEqual(flow["search"]["targets"], ["lid"])
        i = curb.index(task)+1
        retry = {script(r)["id"]: r for r in curb[i:i+3]}
        self.assertEqual(set(retry), set(flow["onMiss"].values()))
        self.assertTrue(all(r["image"] == flow["search"]["image"] for r in retry.values()))
        self.assertIn("pay for a seat", retry[flow["onMiss"]["door"]]["name"])
        self.assertNotIn("/02.webp", json.dumps([hall, curb[:i+3]]))
        self.assertNotIn("/detail.webp", json.dumps([hall, curb[:i+3]]))
        self.assertIn("brown case", curb[i+3]["name"])
        self.assertIn("trunk", curb[i+4]["name"])
        self.assertEqual(curb[i+4]["actor"], "Zoe")
        self.assertIn("by the lift", curb[i+6]["name"])

    def test_both_speakers_try_the_others_word(self):
        lobby, balcony, cafe, concert = self.rows[2:]
        self.assertIn("elevator", lobby[0]["name"])
        self.assertIn("ground floor", lobby[3]["name"])
        self.assertIn("stairs", balcony[1]["name"])
        self.assertIn("bag of chips", balcony[3]["name"])
        floor, snack, offer = [next(r for r in rows if r["actions"]) for rows in (lobby, cafe, concert)]
        self.assertEqual(accepted(floor), {"so you mean one flight up"})
        self.assertEqual(script(snack)["words"], ["Do", "you", "mean", "fries?"])
        self.assertIn("crisps", after_reply(cafe, snack)["name"])
        self.assertIn("chips are mine", cafe[5]["name"])
        self.assertIn("I mean fries", cafe[5]["name"])
        self.assertIn("my chips", cafe[6]["name"])
        self.assertIn("crisps", cafe[6]["name"])
        self.assertNotIn("ride", offer["name"].lower())
        self.assertNotIn("take you home", offer["name"].lower())
        self.assertNotIn("words", script(offer))
        self.assertNotIn("drive", offer["name"])
        self.assertIn("lift home", concert[concert.index(offer)-1]["name"])
        self.assertTrue(all("lift" in t["name"] for t in concert[concert.index(offer)-1]["translates"]))
        answers = accepted(offer)
        self.assertEqual(len(answers), len(offer["actions"]))
        self.assertTrue(answers.isdisjoint(answer_key(r["name"]) for c in self.rows[:5] for r in c))
        for p in ("When you say a lift, do you mean a ride home?", "Is a lift the same as a ride home?",
                  "Are you saying you are giving me a ride home?", "Are you saying you're giving me a ride home?"):
            self.assertIn(answer_key(p), answers)
        for p in ("Shall I give you a ride home?", "Do you mean an elevator?", "Are you offering a ride to work?"):
            self.assertNotIn(answer_key(p), answers)
        for task in (floor, snack, offer):
            self.assertFalse(script(task)["mistakes"]["penalty"])
            self.assertEqual(script(task)["mistakes"]["hintAfter"], 2)

    def test_the_three_napkin_entries_work_in_any_order(self):
        cafe = self.rows[4]
        self.assertTrue({"groups", "hints"} <= set(self.data[4]["requiredStoryFeatures"]))
        setup, task, payoff = cafe[-3:]
        self.assertIn("napkin", setup["name"])
        self.assertIn("ketchup", payoff["name"])
        self.assertEqual((task["dialogType"], task["actions"]), ("Normal", []))
        self.assertNotIn("replyActor", task)
        board = script(task)["puzzle"]
        self.assertEqual(board["kind"], "groups")
        pairs = [set(g["words"]) for g in board["groups"]]
        self.assertEqual(pairs, [{"boot", "trunk"}, {"lift", "elevator"}, {"chips", "fries"}])
        labels = self.game["storyTranslations"]
        words = sorted(set.union(*pairs))
        self.assertEqual(len(words), 6)
        for label in [board["hint"], *words, *(g["name"] for g in board["groups"])]:
            self.assertEqual(set(labels[label]), audit.LANGS)
        # GroupBoard keeps original button IDs after removal. Repeated taps
        # undo a selection, a wrong pair clears itself, any pair can go first.
        def solve(taps):
            picked, removed = set(), set()
            for i in taps:
                self.assertNotIn(words[i], removed)
                picked.symmetric_difference_update([words[i]])
                if len(picked) == 2:
                    if picked in pairs:
                        removed.update(picked)
                    picked.clear()
            return len(removed) == len(words)
        self.assertTrue(solve(board["demo"]))
        self.assertTrue(solve([0, 0, 0, 1] + board["demo"]))
        self.assertEqual(sum(solve(p) for p in itertools.permutations(range(6))), 48)
        self.assertNotIn("ride", " ".join(words))
        reply, = (r for r in self.rows[5] if r["actions"])
        self.assertTrue({"are you offering to drive me home", "do you mean a ride home",
                         "you'll take me home", "are you driving me home"} <= accepted(reply))
        self.assertFalse({"a lift home", "you mean the elevator", "a ride to work"} & accepted(reply))

    def test_the_same_click_now_buckles_in_the_case(self):
        concert = self.rows[-1]
        self.assertEqual(concert[0]["optionalCardEffects"]["enter"]["target"], "item")
        self.assertEqual(concert[0]["image"], self.data[5]["bg"])
        prompt, = (r for r in concert if r["dialogType"] == "Write")
        self.assertIn("keys", concert[concert.index(prompt)+1]["name"])
        yes, click, last = concert[-3:]
        self.assertEqual(after_reply(concert, prompt), yes)
        self.assertIn("front seat", yes["name"])
        self.assertIn("last note paid the fare", yes["name"])
        first, = (r for r in self.rows[1] if "brown case" in r["name"])
        self.assertEqual(script(click)["audio"], script(first)["audio"])
        self.assertIn("buckles the brown case", click["name"])
        self.assertEqual(click["optionalCardEffects"]["enter"]["type"], "slide")
        self.assertTrue(click["image"].endswith("/seat.webp"))
        self.assertEqual(click["image"], last["image"])
        self.assertNotIn(click["image"], json.dumps([self.game, self.rows[:5], concert[:-2]]))
        self.assertEqual(last["actor"], "Zoe")
        self.assertIn("elevator", last["name"])
