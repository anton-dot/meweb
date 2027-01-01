"""Only Lia can release her replacement take. Keep the first one private."""
from itertools import product
import unittest

import check_story_translations as audit
from test_story_actions import accepted, lines, scene, script
from test_story_genres import after_reply


class RadioDesk(unittest.TestCase):
    def test_a_pause_and_two_explicit_limits(self):
        interview = lines("s110", 2)
        self.assertTrue(interview[3]["bg"].endswith("/pause.webp"))
        self.assertLessEqual(2000, script(interview[4])["audio"]["pauseMs"])
        self.assertTrue(scene("s110", 3)["bg"].endswith("/edit.webp"))
        tape = lines("s110", 3)
        self.assertEqual([script(tape[i])["listen"] for i in (3, 5)], ["message", "message"])
        self.assertIn("off the record", tape[3]["name"])
        self.assertIn("own words", tape[5]["name"])

    def test_consent_is_specific(self):
        rows = lines("s110", 5)
        request = rows[2]
        self.assertEqual(request["replyActor"], "Sam")
        replies = accepted(request)
        self.assertIn("do we have your permission to play only the second take and name you", replies)
        self.assertIn("would it be okay if we air just the new ending and credit you by name", replies)
        self.assertFalse({"can we play both", "may we name you", "can we air the first take"} & replies)
        self.assertIn("do we have your permission to broadcast only the new ending and identify you as the speaker", replies)
        self.assertIn("do we have your permission to air only the new ending and use your name", replies)
        self.assertIn("may we air just the purple track and name you", replies)
        self.assertNotIn("is just the new take on the record", replies)
        self.assertNotIn("may we air just the green track and name you", replies)
        self.assertEqual(after_reply(rows, request)["actor"], "Lia")

    def test_only_one_of_sixteen_mixes_is_permitted(self):
        rows = lines("s110", 6)
        step = script(rows[0])
        board = step["puzzle"]
        labels = audit.read("module/g_off_the_record.json")["storyTranslations"]
        for name in board["options"] + [x["name"] for x in board["slots"]]:
            self.assertEqual(set(labels[name]), set("ru vi zh hi th tr pt de id fr es ar".split()))
        valid = []
        for mix in product(board["options"], repeat=4):
            errors = [s["name"] for s, v in zip(board["slots"], mix) if v != s["answer"]]
            if errors:
                cue = step["onMiss"].get(errors[0], step["onMiss"]["*"])
                self.assertEqual(cue, "private" if errors[0].startswith("Take") else "person")
            else:
                valid.append({s["name"] for s, v in zip(board["slots"], mix) if v == "Air"})
        self.assertEqual(valid, [{"Take 2", "Lia's name"}])
        self.assertIn("herself", rows[3]["name"])
        self.assertTrue(all("listen" not in script(r) for r in rows))
