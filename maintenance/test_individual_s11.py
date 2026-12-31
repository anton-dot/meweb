"""Old footage, a two-handed wave and a live answer."""
import unittest

from test_story_actions import accepted, lines, scene, script
from test_story_genres import after_reply, answer_key


def sound(row):
    return script(row).get("audio", {}).get("effect")


class AfterTheSignal(unittest.TestCase):
    def test_the_report_contains_the_woman_before_we_meet_her(self):
        tape, = (r["image"] for r in lines("s11", 2) if "woman turns" in r["name"])
        roof = scene("s11", 5)
        producer, = (a for a in roof["actors"] if a["id"] == "Producer")
        rows = roof["items"]
        self.assertEqual(tape, next(r["image"] for r in rows if "That's me." in r["name"]))
        self.assertNotEqual(producer["image"], tape)
        request, = (i for i, r in enumerate(rows) if "both hands" in r["name"])
        self.assertTrue(rows[request + 1]["image"].endswith("/wave.webp"))
        self.assertIn("laugh", rows[request + 2]["name"])
        self.assertIn("ask me to wave", " ".join(r["name"] for r in lines("s11", 2)))

    def test_father_and_daughter_echo_the_tape_only_after_the_question(self):
        cough, = (r for r in lines("s11", 1) if sound(r) == "throat.mp3")
        self.assertIn("clears his throat", cough["name"])
        final = lines("s11", 6)
        prompt, = (r for r in final if r["dialogType"] == "Write")
        self.assertNotIn("Are we live?", prompt["name"])
        self.assertIn(answer_key("Are we live?"), accepted(prompt))
        self.assertNotIn(answer_key("Is this a live recording?"), accepted(prompt))
        count = after_reply(final, prompt)
        self.assertEqual([sound(r) for r in final[final.index(count):] if sound(r)],
                         [sound(cough), "laugh.mp3"])
        self.assertEqual(final[-3]["image"], lines("s11", 5)[-2]["image"])
        self.assertEqual(final[-1]["name"], "Anybody but Dad.")
