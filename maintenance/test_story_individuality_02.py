"""The two signals have distinct rules, feedback and payoffs."""
import unittest

import check_story_translations as audit


def scene(name):
    return audit.read(f"story/{name}.json")


class Signals(unittest.TestCase):
    def test_gerda_answers_first_then_asks(self):
        module = audit.read("module/g_sq.json")
        first = scene("sq/dlg/01-roses")
        chapter = module["storyChapters"][0]
        for label in (chapter, chapter["activities"][0], module["startMap"]["points"][0]):
            self.assertEqual(label["translates"], first["translations"])
        self.assertEqual(first["name"], chapter["name"])
        self.assertEqual(first["name"], chapter["activities"][0]["name"])
        self.assertEqual(module["startMap"]["points"][0]["name"], "0")
        window = first["items"]
        trail = scene("sq/dlg/09-01-the-northern-trail")["items"]
        ice = scene("sq/dlg/08-ice")["items"]
        home = scene("sq/dlg/09-home")["items"]

        def find_row(rows, prefix):
            matched, = (row for row in rows if row["name"].startswith(prefix))
            return matched

        note, = window[2]["story"]["journal"]
        self.assertEqual(note["id"], "taps")  # Existing journal entries use this key.
        self.assertIn(note["text"], module["storyTranslations"])
        for prompt, correct in (
            (window[5], "Finish the rose."),
            (find_row(ice, "Gerda finds a blank spot"), "Draw half a rose."),
        ):
            self.assertEqual(prompt["story"]["mistakes"]["hint"], note["text"])
            self.assertEqual(prompt["replyActor"], "Gerda")
            self.assertEqual([a["name"] for a in prompt["actions"] if a["isCorrect"]], [correct])
            self.assertTrue(all(a["score"] == int(a["isCorrect"]) for a in prompt["actions"]))
        questions = [window[5], find_row(trail, "In the ice palace, Kai draws"),
                     find_row(ice, "At the gate, Gerda looks back"), home[-2]]
        answers = [find_row(window, "So can the whole street"), find_row(ice, "Gerda finishes her half"),
                   find_row(ice, "Kai goes back"), home[-1]]
        for image, rows in (("half-rose", questions), ("rose", answers)):
            path = f"story/sq/img/{image}.webp"
            self.assertTrue((audit.ROOT / path).is_file())
            for line in rows:
                self.assertEqual(line["image"], "/" + path)
        self.assertIn("petal", find_row(trail, "This time, Kai draws")["name"])
        self.assertIn("finish", find_row(ice, "Wait. Let her")["name"])
        self.assertEqual([effect["type"] for line in ice
                          for effect in line.get("story", {}).get("effects", [])], ["night", "day"])
        self.assertEqual(home[-1]["story"]["results"]["ending"], "home")

    def test_description_without_a_sentence_starter(self):
        ask, = (r for r in scene("sq/dlg/05-palace")["items"] if r.get("meta") == "sentenceCheck")
        self.assertNotRegex(ask["name"].lower(), r"\b(can|could|find|help|look)\b")
        answers = [a["name"] for a in ask["actions"]]
        self.assertTrue(any("help me look for" in s for s in answers))
        self.assertTrue(any("help me find" in s for s in answers))
        self.assertIn("yellow scarf", ask["story"]["mistakes"]["hint"])

    def test_oz_two_taps_get_one_reply(self):
        module = audit.read("module/g_oz_a2.json")

        def rows(chapter, episode):
            activity = module["storyChapters"][chapter - 1]["activities"][episode - 1]
            return scene(f"{module['dpath']}/dlg/{activity['rUrl']}")["items"]

        wall = rows(6, 2)
        triple, = (r for r in wall if r.get("story", {}).get("audio", {}).get("effect") == "three.mp3")
        question, = (r for r in wall if r.get("story", {}).get("audio", {}).get("effect") == "two.mp3")
        choice, = (r for r in wall if any(a["name"] == "Tap once." for a in r["actions"]))
        self.assertLess(wall.index(triple), wall.index(question))
        between = wall[wall.index(question) + 1:wall.index(choice)]
        self.assertIn("This time the girl waits.", [r["name"] for r in between])
        self.assertFalse(any(r["actions"] or "effect" in r.get("story", {}).get("audio", {})
                             for r in between))
        reunion, = (r for r in rows(10, 5) if r["name"] == "Lexi taps once on Mia's hand. Mia holds on.")
        call, reply = (r for r in rows(10, 4)
                       if r.get("story", {}).get("audio", {}).get("effect") in ("one.mp3", "two.mp3"))
        for row, sound, count in ((triple, "three.mp3", 3), (question, "two.mp3", 2),
                                  (call, "two.mp3", 2), (reply, "one.mp3", 1), (reunion, "one.mp3", 1)):
            self.assertEqual(row["story"]["audio"]["effect"], sound)
            self.assertTrue((audit.ROOT / "story/oz1/audio" / sound).is_file())
            cue = row["optionalCardEffects"]["enter"]
            self.assertEqual((cue["target"], cue["type"], cue.get("repeat", 1)), ("dialog", "pulse", count))
            self.assertEqual(cue["durationMs"], 260)
        answer, = (a for a in choice["actions"] if a["isCorrect"])
        self.assertNotIn("audio", answer.get("story", {}))
        self.assertNotIn("correct", choice.get("optionalCardEffects", {}))
        self.assertEqual(answer["name"], "Tap once.")
        for rows_with_taps in (wall, scene("oz1/dlg/loc6/echo-06")["items"]):
            # The spoken answer finishes before the one-tap pulse and sound.
            question_row, retry, success = rows_with_taps[-3:]
            self.assertEqual(question_row["story"]["onMiss"], retry["story"]["id"])
            self.assertEqual(success["name"], "Lexi taps once.")
            self.assertEqual(success["optionalCardEffects"]["enter"], reunion["optionalCardEffects"]["enter"])
            self.assertEqual(success["story"]["audio"]["effect"], "one.mp3")
            self.assertGreaterEqual(success["story"]["audio"]["pauseMs"], 390)
        self.assertTrue(all(not a["countsAsAnswer"] and not a["score"] for a in choice["actions"]))
        practice = rows(10, 6)
        spoken, = (r for r in practice if r["dialogType"] == "Talk")
        self.assertEqual({a["story"]["next"] for a in spoken["actions"] if a["isCorrect"]}, {"piano"})
        piano, = (r for r in practice if r.get("story", {}).get("id") == "piano")
        request, = (r for r in practice if r["dialogType"] == "Write" and "phone" in r["name"])
        self.assertLess(practice.index(spoken), practice.index(piano))
        self.assertLess(practice.index(piano), practice.index(request))
        self.assertNotRegex(request["name"].lower(), r"\b(if|call|find)\b")
        self.assertIn("If you see it first, call me.", [a["name"] for a in request["actions"]])
        for action in request["actions"]:
            if not action["isCorrect"]:
                self.assertIn("onMiss", action["story"])
                continue
            word = action["story"]["results"]["words"][0]
            self.assertEqual(action["name"], word["name"])
            self.assertEqual(action["translates"], word["translates"])
