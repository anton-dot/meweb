"""The Museum of Humans. From Tor's certainty to Pip's hypothesis."""
import json
import unittest

import check_story_translations as audit
from story_actions import sequence
from test_story_actions import accepted, script
from test_story_genres import after_reply, answer_key, scenes


KEY = "g_the_museum_of_humans"


class MuseumOfHumans(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.module = audit.read(f"module/{KEY}.json")
        cls.data = [d for _, d in scenes(KEY)]
        cls.chapters = [d["items"] for d in cls.data]

    def test_portraits_do_not_display_the_next_exhibit(self):
        audit.check_story(KEY)
        self.assertEqual(list(sequence(KEY)), "silhouettes choice combine words write".split())
        for scene in self.data:
            self.assertIn("resume", scene["requiredStoryFeatures"])
            actors = {p["id"]: p for p in scene["actors"]}
            for who in ("Pip", "Tor"):
                self.assertEqual(actors[who]["image"], "/story/s36/bg/" + who.lower() + ".webp")
            self.assertNotEqual(actors["Pip"]["isRight"], actors["Tor"]["isRight"])
            for row in scene["items"]:
                if row["actor"]:
                    self.assertIn(row["actor"], actors)
                if row["actions"]:
                    self.assertIn(row["replyActor"], actors)
                else:
                    self.assertNotIn("replyActor", row)
                if "mistakes" in script(row):
                    help_ = script(row)["mistakes"]
                    self.assertEqual((help_["limit"], help_["hintAfter"]), (0, 2))
                    self.assertFalse(help_["penalty"])
                    self.assertEqual(self.module["storyTranslations"][help_["hint"]].keys(), audit.LANGS)
        for i in (1, 2):
            preview = self.chapters[i][0]["image"]
            self.assertEqual(self.data[i]["bg"], preview)
            self.assertNotIn(preview, json.dumps(self.data[:i]))

    def test_both_the_evidence_and_the_uncertainty_matter(self):
        intro, crown, socks = self.chapters[:3]
        self.assertIn("All of them", intro[0]["name"])
        self.assertIn("guide", intro[4]["name"])
        self.assertIn("royal jewels", intro[-1]["name"])
        self.assertIn("might have used", crown[-1]["name"])
        self.assertEqual(script(socks[3])["audio"]["effect"], "puff.mp3")
        self.assertIn("shoe", socks[4]["name"])
        self.assertEqual(script(socks[5])["audio"]["effect"], "switch.mp3")
        choice = socks[6]
        self.assertEqual(choice["replyActor"], "Pip")
        self.assertIn("guess", choice["name"])
        self.assertEqual(accepted(choice), {"people might have worn them to keep their feet warm"})
        responses = {script(row)["id"]: row["name"] for row in socks if "id" in script(row)}
        missed = {a["name"]: responses[script(a).get("onMiss", script(choice)["onMiss"])]
                  for a in choice["actions"] if not a["isCorrect"]}
        self.assertIn("lunch", missed["People might have used them to keep their lunch warm."])
        self.assertIn("like me", missed["People definitely wore them to keep their feet warm."])
        self.assertIn("Might", after_reply(socks, choice)["name"])

    def test_a_replica_can_lift_the_potato_before_tor_revises_the_guide(self):
        lab = self.chapters[3]
        gifts = lab[1:4]
        self.assertEqual([script(t)["give"]["id"] for t in gifts], ["crownCopy", "cushion", "potato"])
        for gift in gifts:
            self.assertEqual(gift["image"], script(gift)["give"]["image"])
        self.assertIn("four sharp points", gifts[0]["name"])
        self.assertEqual(gifts[0]["image"], "/story/s36/img/crown.webp")
        self.assertEqual(script(lab[4])["puzzle"]["missing"], script(gifts[0])["id"])
        self.assertNotIn(gifts[2]["image"], json.dumps(lab[:3]))
        self.assertEqual(script(lab[4])["onMiss"], script(lab[5])["id"])
        self.assertIn("democratic", lab[6]["name"])
        self.assertIn("lift", lab[7]["name"])
        self.assertEqual(lab[8]["image"], "/story/s36/bg/lift.webp")
        self.assertNotIn(lab[8]["image"], json.dumps(lab[:8]))
        task = lab[9]
        self.assertEqual(task["replyActor"], "Tor")
        self.assertIn("doubt", task["name"])
        self.assertEqual(" ".join(script(task)["words"]), "It might have been used to pick up food.")
        self.assertEqual(task["image"], lab[10]["image"])
        self.assertEqual(script(lab[10])["id"], script(task)["onMiss"])
        self.assertIn("royal collection", after_reply(lab, task)["name"])

    def test_a_tap_on_the_canopy_and_a_new_professor(self):
        weather, guide = self.chapters[-2:]
        self.assertEqual(weather[2]["optionalEffects"][0]["type"], "rain")
        self.assertEqual(weather[3]["optionalEffects"], [])
        self.assertEqual([t["image"].split("/")[-1] for t in weather[2:]],
                         ["closed.webp", "closed.webp", "reach.webp", "05.webp", "rim.webp",
                          "rim.webp", "06.webp"])
        self.assertIn("opens up", weather[5]["name"])
        self.assertEqual(script(weather[5])["audio"]["effect"], "pop.mp3")
        self.assertEqual(script(weather[6])["audio"]["effect"], "drop.mp3")
        self.assertEqual(weather[6]["optionalCardEffects"]["enter"]["type"], "ripple")
        self.assertIn("signal", weather[7]["name"])
        self.assertIn("you hold it", weather[-1]["name"])
        self.assertIn("floor", guide[0]["name"])
        self.assertEqual(guide[0]["image"], "/story/s36/bg/floor.webp")
        self.assertEqual(guide[3]["image"], guide[0]["image"])
        task = guide[2]
        self.assertEqual((task["dialogType"], task["meta"], task["replyActor"]),
                         ("Write", "sentenceCheck", "Pip"))
        self.assertNotIn("words", script(task))
        self.assertNotIn("might have", " ".join(t["name"] for t in guide[:3]))
        self.assertIn("might and dry", task["name"])
        self.assertEqual(script(guide[3])["id"], script(task)["onMiss"])
        answers = accepted(task)
        self.assertEqual(len(answers), len(task["actions"]))
        for phrase in ("They might have stood under it to stay dry.",
                       "People might have used it to keep their clothes dry.",
                       "It might have been used to keep people dry."):
            self.assertIn(answer_key(phrase), answers)
            self.assertIn(answer_key(phrase.replace("might have", "might've")), answers)
        self.assertFalse({"it was used to keep people dry", "they might use it to stay dry",
                          "people might have used it to stay warm"} & answers)
        self.assertIn("raindrop", after_reply(guide, task)["name"])
        self.assertEqual(after_reply(guide, task)["image"], weather[6]["image"])
        final = guide[-1]
        self.assertIn("Professor", final["name"])
        self.assertEqual(final["image"], "/story/s36/bg/professor.webp")
        self.assertNotIn(final["image"], json.dumps([self.data[:-1], guide[:-1]]))
        self.assertEqual(final["optionalCardEffects"]["enter"]["type"], "pageTurn")
        self.assertEqual(script(final)["audio"]["effect"], "paper.mp3")
