"""Flight 404. Follow two boarding passes, one scarf and the right gate."""
import itertools
import json
import unittest

import check_story_translations as audit
from story_actions import sequence
from test_story_actions import accepted, script
from test_story_genres import after_reply, scenes


KEY = "g_flight_404"


class Flight404(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.module = audit.read(f"module/{KEY}.json")
        cls.data = [d for _, d in scenes(KEY)]
        cls.chapters = [d["items"] for d in cls.data]

    def test_board_then_two_passes_then_the_right_one(self):
        audit.check_story(KEY)
        self.assertEqual(list(sequence(KEY)), "choice words talk write identify".split())
        checkin, board, passes, bag, _, _ = self.chapters
        self.assertIn("Where do I check my bag", checkin[2]["name"])
        self.assertEqual(script(checkin[0])["audio"]["effect"], "zip.mp3")
        self.assertEqual(checkin[0]["image"], "/story/s25/bg/zip.webp")
        self.assertIn("Where's Boston", board[0]["name"])
        self.assertEqual(board[0]["image"], "/story/s25/bg/board.webp")
        self.assertEqual(board[0]["image"], board[2]["image"])
        self.assertIn("flight number", board[1]["name"])
        self.assertRegex(board[2]["name"], r"404.*Chicago")
        self.assertNotIn("Chicago", board[1]["name"])
        self.assertIn("change planes", board[3]["name"])
        task, = (r for r in passes if r["actions"])
        self.assertEqual(accepted(task), {"the one for chicago"})
        self.assertIn("The one for Boston.", {a["name"] for a in task["actions"] if not a["isCorrect"]})
        self.assertEqual(task["image"], "/story/s25/bg/passes.webp")
        self.assertEqual(task["image"], self.data[2]["bg"])
        self.assertEqual(task["image"], passes[4]["image"])
        top = after_reply(passes, task)
        self.assertEqual(top["image"], "/story/s25/bg/chicago.webp")
        self.assertNotIn(top["image"], json.dumps(passes[:-1]))
        self.assertEqual(top["optionalCardEffects"]["enter"]["target"], "item")
        self.assertEqual(" ".join(script(bag[2])["words"]), "Where do I pick up my bag?")
        self.assertIn("In Boston", after_reply(bag, bag[2])["name"])

    def test_lucy_can_ask_for_directions_and_retry(self):
        for scene in self.data:
            cast = {a["id"]: a["image"] for a in scene["actors"]}
            self.assertIn("resume", scene["requiredStoryFeatures"])
            self.assertEqual(cast["Lucy"], "/story/s25/bg/lucy.webp")
            self.assertEqual(cast["Dan"], "/story/s25/bg/dan.webp")
            for n, row in enumerate(scene["items"]):
                flow = script(row)
                if row["actions"]:
                    self.assertEqual(row["replyActor"], "Lucy")
                else:
                    self.assertNotIn("replyActor", row)
                if not (row["actions"] or "puzzle" in flow):
                    continue
                self.assertEqual(script(scene["items"][n+1])["id"], flow["onMiss"])
                help_ = flow["mistakes"]
                self.assertEqual((help_["limit"], help_["hintAfter"]), (0, 2))
                self.assertFalse(help_["penalty"])
                self.assertEqual(self.module["storyTranslations"][help_["hint"]].keys(), audit.LANGS)
        shuttle = self.chapters[4]
        self.assertEqual(shuttle[0]["image"], "/story/s25/bg/speaker.webp")
        voice, = (a for a in self.data[4]["actors"] if a["id"] == shuttle[1]["actor"])
        self.assertEqual(voice["image"], shuttle[0]["image"])
        self.assertEqual(script(shuttle[0])["audio"]["effect"], "ding.mp3")
        self.assertRegex(shuttle[1]["name"], r"Flight 404.*Chicago.*Gate Twelve")
        speech, voice_retry, request, retry, answer = shuttle[2:7]
        self.assertEqual(speech["dialogType"], "Talk")
        self.assertEqual(script(speech)["next"], script(request)["id"])
        self.assertEqual(script(speech)["onMiss"], script(voice_retry)["id"])
        self.assertEqual(script(request)["onMiss"], script(retry)["id"])
        self.assertEqual(accepted(speech), accepted(request))
        self.assertEqual({script(a)["next"] for a in speech["actions"]}, {script(answer)["id"]})
        self.assertNotRegex(speech["name"], r"12|Twelve|404")
        for row in (voice_retry, retry):
            self.assertIn("Where is", row["name"])
            for label in [row, *row["translates"]]:
                self.assertNotRegex(label["name"].lower(), r"12|twelve|404|двенадцать")
        self.assertEqual((request["dialogType"], request["meta"]), ("Write", "sentenceCheck"))
        self.assertNotIn("words", script(request))
        self.assertNotRegex(request["name"], r"12|Twelve|404")
        self.assertIn("Where is", shuttle[3]["name"])
        answers = accepted(request)
        self.assertEqual(len(answers), len(request["actions"]))
        for number in ("12", "twelve"):
            self.assertTrue({f"where's gate {number}", f"how do i get to gate {number}",
                             f"excuse me which way to gate {number}",
                             f"excuse me where can i find gate {number}",
                             f"can you point me to gate {number}"} <= answers)
        self.assertFalse({"gate twelve", "how do i get to gate 404", "where's flight twelve",
                          "where do i pick up my bag"} & answers)
        self.assertIn("Terminal B", after_reply(shuttle, request)["name"])

    def test_the_bus_uses_both_parts_of_the_answer(self):
        shuttle = self.chapters[4]
        question = shuttle[7]
        game = script(question)["puzzle"]
        self.assertEqual(game["kind"], "identify")
        self.assertNotIn("replyActor", question)
        for permutation in itertools.permutations(game["entries"]):
            choices = []
            for slot in permutation:
                label = slot["name"]
                limits = [int(x) for x in label.split()[-1].split("–")]
                if "Terminal B" in label and limits[0] <= 12 <= limits[1]:
                    choices.append(label)
            self.assertEqual(choices, [game["answer"]])
        self.assertIn("both parts", shuttle[8]["name"])
        bus = after_reply(shuttle, question)
        self.assertEqual(script(bus)["audio"]["effect"], "bus.mp3")
        self.assertNotIn(bus["image"], json.dumps(shuttle[:shuttle.index(bus)]))

    def test_race_to_the_plane_then_baggage_claim(self):
        bag, _, gate = self.chapters[-3:]
        self.assertEqual(bag[0]["image"], "/story/s25/bg/match.webp")
        self.assertIn("Race you to the plane", bag[-1]["name"])
        self.assertEqual(bag[-1]["image"], "/story/s25/bg/bye.webp")
        self.assertIn("Gate Twelve", gate[0]["name"])
        self.assertIn("Did I win", gate[0]["name"])
        self.assertEqual(gate[2]["image"], "/story/s25/bg/first.webp")
        self.assertIn("yellow scarf", gate[2]["name"])
        self.assertEqual(gate[2]["optionalEffects"][0]["type"], "zoom")
        self.assertEqual(gate[3]["optionalEffects"], [])
        self.assertIn("first", gate[3]["name"])
        self.assertIn("One more race", gate[4]["name"])
        self.assertIn("second boarding pass", gate[-2]["name"])
        self.assertEqual(gate[-2]["image"], "/story/s25/bg/second.webp")
        self.assertEqual(gate[-1]["image"], "/story/s25/bg/boston.webp")
        self.assertRegex(gate[-1]["name"], "Boston.*win again")
        for line in (bag[-1], gate[-1]):
            self.assertEqual(script(line)["audio"]["effect"], "belt.mp3")
        for i in (2, 5, 6):
            previous = [self.module, self.chapters[:-1], gate[:i]]
            self.assertNotIn(gate[i]["image"], json.dumps(previous))
        self.assertFalse(any(row["actions"] for row in gate))
