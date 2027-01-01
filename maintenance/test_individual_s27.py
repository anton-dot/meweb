"""Friday's playbill, the borrowed line and the last two knocks."""
import json
import unittest

import check_story_translations as audit
from test_story_actions import accepted, lines, scene, script
from test_story_genres import after_reply, answer_key


class MilosAudition(unittest.TestCase):
    def test_both_roles_and_the_unopened_program(self):
        audit.check_story("g_doctor_i_feel_strange")
        for n in range(1, 7):
            d = scene("s27", n)
            for actor in d["actors"]:
                prefix = "show-" if n == 6 else ""
                image = "/story/s27/img/" + prefix + actor["id"].lower() + ".webp"
                self.assertEqual(actor["image"], image)
                self.assertTrue((audit.ROOT / image[1:]).is_file())
            if n < 6:
                self.assertNotIn("/show-", json.dumps(d))
            if n < 4:
                self.assertNotIn("/acts.webp", json.dumps(d))
        program = lines("s27", 4)
        open_book, = (r for r in program if "Four acts" in r["name"])
        self.assertEqual(open_book["optionalCardEffects"]["enter"]["type"], "pageTurn")
        self.assertTrue(open_book["image"].endswith("/acts.webp"))
        self.assertNotIn(open_book["image"], json.dumps(program[:program.index(open_book)]))
        ask, = (r for r in program if "puzzle" in script(r))
        for r in [ask, program[program.index(ask)+1], after_reply(program, ask)]:
            self.assertEqual(r["image"], open_book["image"])

    def test_shaking_hands_then_the_bus_joke(self):
        self.assertIn("shaking", lines("s27", 2)[-1]["name"])
        office = lines("s27", 5)
        task, = (r for r in office if r["actions"])
        self.assertTrue(office[0]["image"].endswith("/hands.webp"))
        self.assertEqual(task["image"], office[0]["image"])
        self.assertEqual(task["image"], office[office.index(task)+1]["image"])
        self.assertIn(answer_key("My hands shake before every show."), accepted(task))
        self.assertIn("my hands shake before every show starts", accepted(task))
        self.assertIn("before each show starts my hands tremble", accepted(task))
        self.assertNotIn("my hands shake after each show starts", accepted(task))
        self.assertNotIn("shake", task["name"])
        self.assertIn("bus", lines("s27", 1)[3]["name"])
        bridge = after_reply(office, task)
        self.assertIn("both parts on the bus", bridge["name"])
        self.assertEqual([x["actor"] for x in office[office.index(bridge):][:4]],
                         ["Milo", "Milo", "Rose", "Milo"])

    def test_the_second_pair_of_knees_belongs_to_rose(self):
        stage = lines("s27", 6)
        laugh = next(r for r in stage if "wiggles" in r["name"])
        self.assertTrue(laugh["image"].endswith("/ear.webp"))
        self.assertEqual(script(laugh)["audio"]["effect"], "laugh.mp3")
        self.assertEqual(script(stage[-2])["audio"]["effect"], "two.mp3")
        last = stage[-1]
        self.assertEqual(last["actor"], "Rose")
        self.assertTrue(last["image"].endswith("/knees.webp"))
        self.assertNotIn(last["image"], json.dumps(stage[:-1]))
        self.assertEqual(last["optionalCardEffects"]["enter"]["type"], "sway")
