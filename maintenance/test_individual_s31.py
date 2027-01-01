"""Startup in Trouble. Keep the orders separate and combine the trips."""
import itertools
import json
import unittest

import check_story_translations as audit
from story_actions import sequence
from test_story_actions import accepted, script
from test_story_genres import after_reply, answer_key, scenes


KEY = "g_startup_in_trouble"


class StartupInTrouble(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.module = audit.read(f"module/{KEY}.json")
        cls.data = [data for _, data in scenes(KEY)]
        cls.chapters = [data["items"] for data in cls.data]

    def test_loss_or_profit_and_the_price_of_one_trip(self):
        audit.check_story(KEY)
        self.assertEqual(list(sequence(KEY)), "choice words report budget write".split())
        opening, costs, route, *_ = self.chapters
        self.assertIn("penny", opening[0]["name"])
        self.assertIn("revenue", opening[-1]["name"])
        self.assertIn("profit of two dollars", costs[1]["name"])
        self.assertIn("two fifty", costs[1]["name"])
        choice = costs[3]
        self.assertEqual(accepted(choice), {"we lose fifty cents per order"})
        retry = {script(t)["id"]: t["name"] for t in costs if "id" in script(t)}
        missed = {a["name"]: retry[script(a).get("onMiss", script(choice)["onMiss"])]
                  for a in choice["actions"] if not a["isCorrect"]}
        self.assertIn("ahead or behind", missed["We make fifty cents per order."])
        self.assertIn("cost of the trip", missed["We lose two dollars and fifty cents per order."])
        self.assertIn("not to order", after_reply(costs, choice)["name"])
        slips = route[2]
        self.assertIn("four order tickets", slips["name"])
        self.assertIn("City Hospital", route[3]["name"])
        self.assertEqual(slips["image"], "/story/s31/bg/tickets.webp")
        self.assertEqual(slips["optionalCardEffects"]["enter"]["type"], "slide")
        self.assertEqual(script(slips)["audio"]["effect"], "paper.mp3")
        task, = (t for t in route if t["actions"])
        self.assertEqual(" ".join(script(task)["words"]), "We'd make a profit of five dollars and fifty cents.")
        self.assertIn("two fifty", route[route.index(task)+1]["name"])

    def test_the_four_names_and_the_single_delivery(self):
        order, offer, _ = self.chapters[3:]
        self.assertIn("Jo from City Hospital", order[0]["name"])
        task, = (t for t in order if "puzzle" in script(t))
        i = order.index(task)
        names = order[i-1]
        self.assertIn("each wrapper", names["name"])
        self.assertEqual(names["image"], "/story/s31/bg/names.webp")
        self.assertEqual(names["optionalCardEffects"]["enter"]["type"], "ink")
        self.assertEqual(script(names)["audio"]["effect"], "pencil.mp3")
        self.assertNotIn("replyActor", task)
        step = script(task)
        slips = {s["name"]: s["answer"] for s in step["puzzle"]["slots"]}
        self.assertEqual(slips, {"Delivery time": "11:45 p.m.", "Meeting point": "Staff entrance",
                                 "Number of trips": "One trip"})
        self.assertEqual(step["onMiss"].keys(), slips.keys())
        retries = order[i + 1:i + 4]
        self.assertCountEqual([script(row)["id"] for row in retries], step["onMiss"].values())
        self.assertTrue(all(not t["actions"] for t in retries))
        door = order[i+4]
        self.assertEqual(door["image"], "/story/s31/bg/door.webp")
        self.assertNotIn(door["image"], json.dumps([self.data[3]["actors"], order[:i+4]]))
        self.assertEqual(script(door)["audio"]["effect"], "bike.mp3")
        self.assertEqual(door["optionalEffects"][0]["type"], "night")
        self.assertEqual(order[-2]["optionalEffects"], [])
        self.assertEqual(order[-2]["image"], names["image"])
        self.assertIn("picture", order[-2]["name"])
        self.assertIn("bike", order[-1]["name"])
        self.assertEqual(order[-1]["image"], door["image"])
        self.assertIn("photo", offer[1]["name"])
        self.assertEqual(offer[2]["actor"], "Nurse")
        self.assertIn("Three other hospitals", offer[2]["name"])
        self.assertIn("credit card", offer[2]["name"])
        self.assertIn("pays online", offer[3]["name"])
        self.assertIn("legs", offer[4]["name"])
        self.assertIn("one box per hospital", offer[5]["name"])

    def test_only_one_delivery_plan_feeds_every_hospital_within_budget(self):
        offer = self.chapters[4]
        task, = (row for row in offer if "puzzle" in script(row))
        puzzle = script(task)["puzzle"]
        self.assertEqual(puzzle["kind"], "budget")
        self.assertEqual(puzzle["units"], ["Lunches", "Trips", "Cents"])
        self.assertEqual(puzzle["min"], [100, 4, 0])
        self.assertEqual(puzzle["max"], [100, 4, 1000])
        self.assertEqual(len(puzzle["items"]), 4)
        self.assertTrue({"budget", "hints"} <= set(self.data[4]["requiredStoryFeatures"]))
        self.assertIn("25 lunches", task["name"])
        self.assertIn("ten dollars", task["name"])
        self.assertEqual(script(offer[offer.index(task) + 1])["id"], script(task)["onMiss"])
        plans = []
        for flags in itertools.product((False, True), repeat=4):
            selected = [i for i, flag in enumerate(flags) if flag]
            totals = [sum(puzzle["items"][i]["values"][j] for i in selected) for j in range(3)]
            if all(lo <= amount <= hi for lo, amount, hi in zip(puzzle["min"], totals, puzzle["max"])):
                plans.append((selected, totals))
        self.assertEqual(plans, [([1, 3], [100, 4, 1000])])
        self.assertEqual(puzzle["demo"], plans[0][0])
        self.assertIn("Deal", after_reply(offer, task)["name"])

    def test_a_forecast_and_the_bike_joke(self):
        last = self.chapters[-1]
        question, = (r for r in last if r["actions"])
        self.assertEqual((question["dialogType"], question["meta"]), ("Write", "sentenceCheck"))
        self.assertNotIn("words", script(question))
        self.assertIn("full sentence", question["name"])
        self.assertNotRegex(" ".join(t["name"] for t in last[:4]), "190|ninety")
        accepted_phrases = accepted(question)
        self.assertEqual(len(accepted_phrases), len(question["actions"]))
        for phrase in ("We expect to make a profit of $190.", "We'll make a $190 profit.",
                       "After delivery costs, our profit will be $190.", "Our profit will be 190 dollars.",
                       "We're going to make $190 in profit.", "We are going to make $190 in profit.",
                       "We'll make a profit of one hundred ninety dollars."):
            self.assertIn(answer_key(phrase), accepted_phrases)
        for phrase in ("$190", "Our profit will be $200.", "Our revenue will be $190.",
                       "We'll lose $190.", "We expect a profit of $800."):
            self.assertNotIn(answer_key(phrase), accepted_phrases)
        dawn = after_reply(last, question)
        self.assertIn("How are your legs", dawn["name"])
        self.assertEqual(dawn["optionalEffects"][0]["type"], "day")
        self.assertIn("hand", last[-4]["name"])
        self.assertEqual(last[-4]["optionalEffects"], [])
        self.assertIn("down to the penny", last[-3]["name"])
        self.assertIn("both our names", last[-2]["name"])
        self.assertIn("penny", last[-1]["name"])
        self.assertEqual(last[-1]["image"], "/story/s31/bg/pizza.webp")

    def test_pete_answers_and_can_try_again(self):
        for data in self.data:
            self.assertIn("resume", data["requiredStoryFeatures"])
            cast = {a["id"]: a["image"] for a in data["actors"]}
            self.assertEqual(len(cast), len(set(cast.values())))
            for i, row in enumerate(data["items"]):
                step = script(row)
                if row["actor"]:
                    self.assertIn(row["actor"], cast)
                if row["actions"]:
                    self.assertEqual(row["replyActor"], "Pete")
                    self.assertEqual(cast[row["replyActor"]], "/story/s31/bg/pete.webp")
                    self.assertEqual(script(data["items"][i+1])["id"], step["onMiss"])
                else:
                    self.assertNotIn("replyActor", row)
                if "mistakes" in step:
                    help_ = step["mistakes"]
                    self.assertEqual((help_["limit"], help_["hintAfter"]), (0, 2))
                    self.assertFalse(help_["penalty"])
                    self.assertEqual(self.module["storyTranslations"][help_["hint"]].keys(), audit.LANGS)
