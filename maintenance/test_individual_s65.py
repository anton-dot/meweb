"""A Door for Dot. One ticket, two sizes and three buttons."""
import itertools
import json
import unittest

import check_story_translations as audit
from story_actions import sequence
from test_story_actions import accepted, script
from test_story_genres import after_reply, answer_key, scenes


KEY = "g_door_for_dot"


def bg(name):
    return f"/story/s65/bg/{name}.webp"


def image(name):
    return f"/story/s65/img/{name}.webp"


class ADoorForDot(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.game = audit.read(f"module/{KEY}.json")
        cls.chapters = [d for _, d in scenes(KEY)]
        cls.rows = [d["items"] for d in cls.chapters]
        cls.casts = [{a["id"]: a["image"] for a in d["actors"]} for d in cls.chapters]

    def test_compare_two_shapes_before_the_bump(self):
        self.assertEqual(list(sequence(KEY)), ["choice", "words", "write", "place"])
        station, friends, stuck = self.rows[:3]
        self.assertEqual(station[0]["image"], image("round"))
        self.assertIn("You first", station[1]["name"])
        self.assertIn("You first", station[2]["name"])
        self.assertEqual(accepted(friends[3]), {"the circle"})
        self.assertEqual(friends[3]["image"], bg("friends"))
        self.assertEqual(friends[4]["image"], bg("friends"))
        self.assertEqual(stuck[0]["image"], bg("roll"))
        self.assertEqual(stuck[1]["image"], bg("stuck"))
        self.assertEqual(stuck[1]["optionalEffects"][0]["type"], "shake")
        self.assertEqual(stuck[2]["optionalEffects"], [])
        self.assertEqual(stuck[2]["image"], bg("speaker"))
        self.assertEqual(self.casts[2]["Conductor"], bg("speaker"))
        self.assertEqual(self.casts[3]["Conductor"], bg("speaker"))
        self.assertEqual(self.casts[4]["Conductor"], bg("conductor"))

    def test_the_ticket_teaches_why_shape_alone_is_not_enough(self):
        stuck, ticket, panel = self.rows[2:5]
        self.assertEqual(script(stuck[6])["words"], ["A", "square,", "please!"])
        self.assertEqual(ticket[0]["image"], image("window"))
        self.assertIn("small square window", ticket[0]["name"])
        self.assertEqual(ticket[3]["image"], bg("04"))
        self.assertEqual(ticket[4]["image"], bg("fly"))
        self.assertEqual(script(ticket[4])["audio"]["effect"], "paper.mp3")
        self.assertEqual(ticket[-1]["name"], "I'm not!")
        ask = panel[3]
        visible = [self.game["description"], *(d["name"] for d in self.chapters),
                   *(r["name"] for chapter in self.rows[:4] for r in chapter),
                   *(r["name"] for r in panel[:4])]
        self.assertNotIn("big square", " ".join(visible).lower())
        self.assertNotIn("words", script(ask))
        self.assertEqual(ask["image"], bg("05"))
        self.assertEqual(panel[4]["image"], ask["image"])
        self.assertEqual(len(ask["actions"]), len(accepted(ask)))
        for answer in ["Make it big and square, please!", "Big square!", "A big square, please!", "Big and square!", "The big square.",
                       "The large square, please.", "Please, a big square door!",
                       "Could I have a bigger square, please?"]:
            self.assertIn(answer_key(answer), accepted(ask))
        for answer in ["A square, please!", "A big door.", "A big circle.", "Small square.",
                       "A big round door.", "Square big."]:
            self.assertNotIn(answer_key(answer), accepted(ask))
        self.assertEqual(after_reply(panel, ask)["image"], bg("panel"))

    def test_wrong_buttons_recall_bo_or_the_ticket(self):
        panel = self.rows[4]
        before = json.dumps([*self.chapters[:4], panel[:5]])
        self.assertNotIn(bg("panel"), before)
        self.assertNotIn("/buttons/", before)
        self.assertEqual(panel[6]["bg"], bg("panel"))
        step = script(panel[6])
        puzzle = step["puzzle"]
        self.assertEqual({o["name"]: o["image"] for o in puzzle["options"]},
                         {"Small circle": image("buttons/round"),
                          "Small square": image("buttons/window"),
                          "Big square": image("buttons/big")})
        retry = {script(t)["id"]: t["image"] for t in panel[7:9]}
        routes = []
        for order in itertools.permutations(puzzle["options"]):
            for slot, button in zip(puzzle["slots"], order):
                if slot["answer"] != button["name"]:
                    routes.append(retry[step["onMiss"][slot["name"]]])
                    break
            else:
                routes.append(script(panel[9])["audio"]["effect"])
        self.assertCountEqual(routes, [bg("roll")] * 4 + [bg("04"), "click.mp3"])
        for item in puzzle["options"]:
            self.assertTrue((audit.ROOT / item["image"][1:]).is_file())
            self.assertEqual(self.game["storyTranslations"][item["name"]].keys(), audit.LANGS)

    def test_the_ticket_moves_from_the_seat_to_the_bow(self):
        end = self.rows[-1]
        before = json.dumps([*self.chapters[:-1], end[:4]])
        for scene in ["06", "seat", "bow"]:
            self.assertNotIn(bg(scene), before)
        for chapter in self.game["storyChapters"]:
            self.assertNotIn(chapter["bgimg"], [image("big"), bg("seat"), bg("panel"), bg("bow")])
        self.assertEqual(end[0]["image"], image("big"))
        self.assertEqual(end[1]["image"], bg("enter"))
        self.assertEqual(end[4]["image"], bg("06"))
        self.assertEqual(end[5]["image"], bg("seat"))
        self.assertIn("first", end[-2]["name"])
        self.assertEqual(end[-1]["actor"], "Dot")
        self.assertEqual(end[-1]["image"], bg("bow"))
        self.assertTrue(end[-1]["name"].endswith("sit here!"))

    def test_cues_and_all_replies_have_localized_help(self):
        audit.check_story(KEY)
        for i, chapter in enumerate(self.chapters):
            meta = self.game["storyChapters"][i]
            self.assertEqual(meta["bgimg"], chapter["bg"])
            self.assertEqual(meta["translates"], chapter["translations"])
            self.assertEqual(meta["translates"], self.game["startMap"]["points"][i]["translates"])
            for row in chapter["items"]:
                if row["actions"]:
                    self.assertEqual(row["replyActor"], "Dot")
                    self.assertEqual(self.casts[i]["Dot"], image("dot"))
                    self.assertTrue(row["image"])
                else:
                    self.assertNotIn("replyActor", row)
                for item in [row, *row["actions"]]:
                    self.assertEqual({t["lang"] for t in item["translates"]}, audit.REQUIRED)
                help_info = script(row).get("mistakes")
                if help_info:
                    self.assertEqual((help_info["limit"], help_info["hintAfter"], help_info["penalty"]),
                                     (0, 2, False))
                    self.assertEqual(self.game["storyTranslations"][help_info["hint"]].keys(), audit.LANGS)
