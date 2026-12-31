"""Where the Bell family waited, what Blackwood heard and what Lucy meant."""
import unittest

import check_story_translations as audit
from story_actions import sequence
from test_story_actions import accepted, script
from test_story_genres import HOTEL, after_reply, scenes


class Switchboard(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.chapters = [d["items"] for _, d in scenes(HOTEL)]

    def test_caller_and_destination_change(self):
        self.assertEqual(list(sequence(HOTEL)), "choice choice write words words choice write talk".split())
        laundry = self.chapters[4]
        phone, = (r for r in laundry if r["actions"])
        self.assertEqual(phone["replyActor"], "Maya")
        self.assertEqual(" ".join(script(phone)["words"]), "Could you put me through to Detective Miller?")
        self.assertIn("on the line", after_reply(laundry, phone)["name"])
        self.assertIn("garage phone", self.chapters[9][-2]["name"])
        cue, = (r for r in self.chapters[-1] if r["actions"])
        self.assertEqual((cue["dialogType"], cue["replyActor"]), ("Talk", "Maya"))
        self.assertNotIn("words", script(cue))
        self.assertNotIn("garage", cue["name"].lower())
        forms = accepted(cue)
        self.assertEqual(len(forms), len(cue["actions"]))
        self.assertTrue({"could you put me through to the garage", "please connect me to the garage",
                         "can you transfer my call to the parking garage"} <= forms)
        self.assertTrue(all("garage" in f.split() for f in forms))
        self.assertFalse(forms & {"the garage", "could you put me through to detective miller",
                                  "transfer me to room 1307", "could you put me on hold"})

    def test_no_extra_ring_or_model_on_success(self):
        room = self.chapters[-1]
        cue, = (r for r in room if r["actions"])
        i = room.index(cue)
        retry, model, ring, father, call = room[i+1:i+6]
        self.assertEqual(script(cue)["onMiss"], script(retry)["id"])
        self.assertIn("wait", retry["name"])
        self.assertEqual(script(cue)["mistakes"]["hintAfter"], 2)
        self.assertFalse(script(cue)["mistakes"]["penalty"])
        self.assertEqual(model["name"], script(cue)["results"]["words"][0]["name"])
        self.assertEqual(model["actor"], "Maya")
        self.assertEqual({script(a)["next"] for a in cue["actions"]}, {script(ring)["id"]})
        self.assertEqual(script(ring)["audio"]["effect"], "once.mp3")
        self.assertIn("Once", ring["name"])
        self.assertEqual(father["actor"], "Walter")
        self.assertIn("12:13", call["name"])
        self.assertIn("last note", room[19]["name"])
        self.assertIn("12:14", room[22]["name"])
        self.assertIn("six", room[-2]["name"])
        self.assertFalse(any(r["actions"] for r in room[i+1:]))

    def test_clues_are_disclosed_in_order(self):
        office, manager, garage = (self.chapters[i-1] for i in (6, 9, 10))
        self.assertEqual(script(office[6])["audio"]["effect"], "rewind.mp3")
        self.assertIn("twice", office[7]["name"])
        self.assertIn("12:13", office[9]["name"])
        self.assertIn("12:30", script(manager[7])["journal"][0]["text"])
        self.assertIn("Wake Dad at 12:13", garage[6]["name"])
        for rows, reveal, img in ((manager, 7, "09"), (garage, 6, "10")):
            path = "/story/h13/img/" + img + ".webp"
            self.assertFalse(any(r.get("image") == path for r in rows[:reveal]))
            self.assertEqual(rows[reveal]["image"], path)
            self.assertEqual((audit.ROOT / path[1:]).read_bytes()[8:12], b"WEBP")
