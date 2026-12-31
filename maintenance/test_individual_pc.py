"""Phrasal City: carry the bell to the premiere and find a sound on the tape."""
import unittest

import check_story_translations as audit


KEY = "g_phrasal_city"


class PhrasalCity(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.game = audit.read(f"module/{KEY}.json")
        cls.scenes = [audit.read(f"story/pc/dlg/{a['rUrl']}.json")
                      for chapter in cls.game["storyChapters"]
                      for a in chapter["activities"]]

    def line(self, chapter, index):
        return self.scenes[chapter - 1]["items"][index - 1]

    def test_both_rings_follow_the_players_instruction(self):
        self.assertIn("pick her up", self.line(1, 17)["actions"][1]["name"])
        self.assertIn("bell rings twice", self.line(6, 4)["name"])
        task, reminder = self.line(8, 7), self.line(8, 8)
        self.assertEqual((task["actor"], task["replyActor"]), ("", "Leo"))
        self.assertEqual(" ".join(task["story"]["words"]), "Pick it up. Ring it twice!")
        self.assertEqual(task["actions"][0]["name"], " ".join(task["story"]["words"]))
        self.assertIn("Pick her up", reminder["name"])
        self.assertEqual(reminder["story"], {"id": task["story"]["onMiss"]})
        self.assertIn("door slides open", self.line(8, 9)["name"])
        for chapter in [8, 15]:
            result = self.line(chapter, 9)
            self.assertEqual(result["image"], "/story/pc/img/08.webp")
            self.assertEqual(result["story"]["audio"]["effect"], "bell.mp3")
            cue = result["optionalCardEffects"]["enter"]
            self.assertEqual((cue["type"], cue["target"], cue["repeat"]), ("sway", "item", 2))
            self.assertLessEqual(cue["delayMs"] + 2 * cue["durationMs"],
                                 result["story"]["audio"]["pauseMs"])
        final = self.scenes[-1]["items"]
        self.assertFalse(any(row.get("actions") for row in final))
        self.assertIn("leading man", final[-1]["name"])

    def test_the_search_for_a_person_transfers_to_a_sound(self):
        self.assertIn("Look for him", self.line(3, 6)["name"])
        self.assertIn("if he’s alive", self.line(3, 6)["name"])
        self.assertIn("catch up with him", self.line(11, 4)["actions"][0]["name"])
        self.assertIn("That laugh", self.line(13, 13)["name"])
        task = self.line(13, 14)
        self.assertEqual((task["dialogType"], task["replyActor"], task["meta"]),
                         ("Write", "Leo", "sentenceCheck"))
        self.assertNotIn("words", task["story"])
        self.assertNotIn("look for it", task["name"].lower())
        answers = {option["name"] for option in task["actions"]}
        self.assertIn("Grace, look for it!", answers)
        self.assertIn("Could you look for it in the recording?", answers)
        self.assertIn("Would you mind looking for it?", answers)
        for answer in answers:
            self.assertRegex(answer.lower(), r"\blook(ing)? for it\b")
        self.assertEqual(self.line(13, 15)["story"], {"id": "findLaugh"})
        self.assertEqual(self.line(13, 16)["actor"], "Grace")
        self.assertIn("just before", self.line(13, 16)["name"])
        self.assertIn("stunt driver", self.line(13, 17)["name"])
        self.assertIn("my audition", self.line(13, 18)["name"])
        self.assertIn("laughing at me", self.line(13, 19)["name"])

    def test_retries_do_not_charge_the_player_or_skip_the_next_clue(self):
        audit.check_story(KEY)
        self.assertEqual(len(self.scenes), 15)
        self.assertEqual(self.game["minStoryEngine"], 5)
        features = set()
        for scene in self.scenes:
            features.update(scene["requiredStoryFeatures"])
            actors = {actor["id"] for actor in scene["actors"]}
            rows = scene["items"]
            for i, row in enumerate(rows):
                if not row["actions"]:
                    continue
                self.assertIn(row["replyActor"], actors)
                reaction = rows[i + 1]
                self.assertEqual(reaction["story"], {"id": row["story"]["onMiss"]})
                self.assertFalse(reaction["actions"])
                self.assertTrue(rows[i + 2]["name"])
                policy = row["story"]["mistakes"]
                self.assertEqual(policy["hintAfter"], 2)
                self.assertFalse(policy["penalty"])
                self.assertEqual(policy["limit"], 0)
                self.assertEqual(policy["simplifyAfter"], 0)
                self.assertEqual(set(self.game["storyTranslations"][policy["hint"]]), audit.LANGS)
        self.assertEqual(features, set(self.game["requiredStoryFeatures"]))

    def test_props_match_their_owners(self):
        self.assertIn("Two coins?", self.line(9, 17)["name"])
        self.assertIn("cropped photo", self.line(10, 6)["name"])
        self.assertIn("full photo", self.line(10, 7)["name"])
        self.assertIn("puts it on", self.line(11, 10)["name"])
        self.assertEqual(self.line(11, 11)["actor"], "The Stranger")
        self.assertIn("blue hat", self.line(14, 2)["name"])
        self.assertIn("returns the last page to Eddie", self.line(14, 18)["name"])
