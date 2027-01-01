"""The City Below. Locate the shared leak, explain it, then stop the flow."""
import itertools
import unittest

import check_story_translations as audit
from story_actions import sequence
from test_story_actions import accepted, script
from test_story_genres import after_reply, answer_key, scenes
from test_story_repairs import connected


KEY = "g_city_below"


class TwoCities(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.module = audit.read("module/g_city_below.json")
        cls.data = [d for _, d in scenes(KEY)]
        cls.chapters = [d["items"] for d in cls.data]

    def test_map_and_reason_for_going_left(self):
        audit.check_story(KEY)
        self.assertEqual(list(sequence(KEY)), "choice words talk write write pipes".split())
        square, well, cup, plan, boat = self.chapters[:5]
        self.assertIn("We should", well[4]["name"])
        self.assertIn("because", cup[6]["name"])
        self.assertIn("Wednesday", cup[7]["name"])
        self.assertIn("Turn the map over", plan[4]["name"])
        self.assertIn("splits in two", plan[4]["name"])
        diagram = plan[4]["image"]
        self.assertTrue(diagram.endswith("/diagram.webp"))
        self.assertFalse(any(r.get("image") == diagram for r in plan[:4]))
        self.assertTrue(all(r["image"] == r["bg"] == diagram for r in plan[4:8]))
        self.assertIn("tracks", plan[6]["name"])
        self.assertNotIn("station", plan[6]["name"])
        right, wrong = sorted(plan[6]["actions"], key=lambda a: not a["isCorrect"])
        self.assertIn("main pipe", right["name"])
        self.assertIn("fountain", wrong["name"])
        self.assertTrue(all(a["name"].startswith("We should") and " because " in a["name"]
                            for a in (right, wrong)))
        task = boat[5]
        self.assertEqual(" ".join(script(task)["words"]), "We should go left because we hear water there.")
        self.assertIn("left", task["name"])
        self.assertNotIn("left", boat[6]["name"])
        self.assertTrue(task["image"].endswith("/arches.webp"))
        self.assertEqual(script(task)["audio"]["effect"], "distant.mp3")
        self.assertEqual(script(after_reply(boat, task))["audio"]["effect"], "approach.mp3")
        self.assertEqual(script(square[1])["audio"]["effect"], script(self.chapters[5][0])["audio"]["effect"])

    def test_call_from_station_or_send_a_message(self):
        chapter = self.chapters[5]
        task, written = (r for r in chapter if r["actions"])
        index = chapter.index(task)
        self.assertEqual((task["dialogType"], task["replyActor"]), ("Talk", "Yusuf"))
        self.assertIn("because", task["name"])
        self.assertNotIn("words", script(task))
        self.assertNotRegex(task["name"].lower(), "leak|crack|burst|broke")
        question = chapter[index-1]
        self.assertIn("dig up the square", question["name"])
        retry, message, again, response = chapter[index+1:index+5]
        self.assertEqual(script(task)["onMiss"], script(retry)["id"])
        self.assertIn("Wednesday", retry["name"])
        self.assertEqual(script(task)["mistakes"]["hintAfter"], 2)
        self.assertFalse(script(task)["mistakes"]["penalty"])
        self.assertIs(message, written)
        self.assertEqual(script(task)["next"], script(written)["id"])
        self.assertEqual(script(written)["onMiss"], script(again)["id"])
        self.assertEqual((written["replyActor"], written["dialogType"]), ("Yusuf", "Write"))
        self.assertIn("message", written["name"])
        self.assertNotRegex(written["name"].lower(), "leak|crack|burst|broke")
        self.assertEqual(script(task)["results"], script(written)["results"])
        self.assertEqual(accepted(task), accepted(written))
        self.assertIs(after_reply(chapter, written), response)
        self.assertEqual(script(written)["mistakes"]["hintAfter"], 2)
        self.assertIn("wrenches", response["name"])
        self.assertEqual(script(question)["audio"]["effect"], "radio.mp3")
        self.assertEqual(script(response)["audio"]["effect"], "radio.mp3")
        self.assertEqual({script(a)["next"] for a in task["actions"]}, {script(response)["id"]})
        self.assertIn("Our pipe.", chapter[-3]["name"])
        forms = accepted(task)
        self.assertEqual(len(forms), len(task["actions"]))
        self.assertTrue({"the fountain is dry because the pipe burst",
                         "the fountain's dry because the main pipe is leaking",
                         "because the pipe broke the fountain ran dry"} <= forms)
        self.assertTrue(all({"pipe", "because"} <= set(s.replace("pipe's", "pipe is").split()) for s in forms))
        self.assertFalse(forms & {"the pipe burst", "the fountain is dry because the valve is closed",
                                  "the fountain is dry because the pipe is dry"})
        previous = self.chapters[:5] + [chapter[:index]]
        self.assertFalse(forms & {answer_key(q["name"]) for rows in previous for r in rows
                                  for q in [r, *r["actions"]]})

    def test_valve_before_joint_and_return_of_the_water(self):
        repair, morning = self.chapters[-2:]
        scene = self.data[6]
        self.assertTrue(all("/npc/" in a["image"] for a in scene["actors"]))
        valve, = (r for r in repair if r["dialogType"] == "Write")
        self.assertIn("we should close the valve", accepted(valve))
        self.assertNotIn("we should open the valve", accepted(valve))
        stop = repair[5]
        self.assertIn("stuck", after_reply(repair, valve)["name"])
        self.assertEqual(script(stop)["audio"]["effect"], "cutoff.mp3")
        self.assertTrue(all(r["bg"] == stop["image"] for r in repair[5:9]))
        job = repair[7]
        pipe = script(job)["puzzle"]
        self.assertFalse(connected(pipe, []))
        for order in itertools.permutations(pipe["demo"]):
            self.assertFalse(connected(pipe, order[:-1]))
            self.assertTrue(connected(pipe, order))
        done = after_reply(repair, job)
        self.assertIn("opens the valve", done["name"])
        self.assertEqual(script(done)["audio"]["effect"], "rush.mp3")
        self.assertEqual(script(morning[0])["audio"]["effect"], "fountain.mp3")
        self.assertIn("Dry socks", morning[2]["name"])
        self.assertIn("glasses", self.chapters[1][-1]["name"])
        self.assertIn("glasses", morning[-2]["name"])
        self.assertFalse(any(r["actions"] for r in morning))
