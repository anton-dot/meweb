"""Assets, continuity and language checks for the two Hanoi legends."""
import filecmp
import json
import re
import unittest

import check_story_translations as audit
from story_actions import sequence
from test_story_actions import accepted, lines, script, writing
from test_story_genres import answer_key, scenes


SWORD = "g_returned_sword"
PAGODA = "g_one_pillar_pagoda"


class HanoiLegends(unittest.TestCase):
    def test_each_legend_has_its_own_music(self):
        for key in (SWORD, PAGODA):
            game = audit.read(f"module/{key}.json")
            folder = game["dpath"]
            self.assertEqual(game["apath"], f"/story/{folder}/mus/{folder}.mp3")
            track = audit.ROOT / game["apath"].lstrip("/")
            self.assertTrue(track.is_file())
            for other in (audit.ROOT / "story").glob("*/mus/*.mp3"):
                if other != track:
                    self.assertFalse(filecmp.cmp(track, other, shallow=False),
                                     f"{key} reuses {other.name}")

    def test_cards_scenes_and_art(self):
        catalog = [a for group in audit.read("module/stories.json")["cats"]
                   for a in group["activities"]]
        for key, style in ((SWORD, "lacquer"), (PAGODA, "paperCut")):
            with self.subTest(key=key):
                card, = (a for a in catalog if a["rUrl"] == key)
                audit.check_story(key)
                game = audit.read(f"module/{key}.json")
                self.assertEqual(card["artStyle"], style)
                for field in ("name", "description", "translates", "learningFocus", "category",
                              "artStyle", "minStoryEngine", "requiredStoryFeatures"):
                    self.assertEqual(card[field], game[field])
                route = list(scenes(key))
                self.assertEqual(len(route), len(game["startMap"]["points"]))
                self.assertEqual(len({name for name, _ in route}), 6)
                prefix = f"/story/{game['dpath']}/"
                features = set()
                files = set()
                for index, (_, data) in enumerate(route):
                    chapter = game["storyChapters"][index]
                    point = game["startMap"]["points"][index]
                    self.assertEqual(point["translates"], data["translations"])
                    self.assertEqual(chapter["translates"], data["translations"])
                    self.assertEqual(chapter["bgimg"], data["bg"])
                    self.assertEqual(int(point["name"]), index)
                    for axis, dimension in (("X", "W"), ("Y", "H")):
                        self.assertTrue(0 < point["point"+axis] < game["startMap"]["image"+dimension])
                    cast = {actor["id"] for actor in data["actors"]}
                    self.assertTrue(cast <= game["storyTranslations"].keys())
                    features.update(data["requiredStoryFeatures"])
                    for n, row in enumerate(data["items"]):
                        step = script(row)
                        self.assertIn(row["actor"], cast | {""})
                        if any(a.get("countsAsAnswer", True) for a in row["actions"]):
                            self.assertIn(row["replyActor"], cast)
                            self.assertTrue(any(a["isCorrect"] for a in row["actions"]))
                        else:
                            self.assertNotIn("replyActor", row)
                        if "onMiss" in step:
                            target = step["onMiss"]
                            if isinstance(target, dict):
                                target = target["*"]
                            self.assertEqual(script(data["items"][n + 1])["id"], target)
                            self.assertIn(step["mistakes"]["hint"], game["storyTranslations"])
                        if "effect" in step.get("audio", {}):
                            files.add(prefix + "audio/" + step["audio"]["effect"])
                self.assertEqual(features, set(game["requiredStoryFeatures"]))
                manifest = json.dumps([card, game, route])
                files.update(re.findall(r'/story/[^"]+?\.(?:webp|mp3)', manifest))
                for path in files:
                    self.assertTrue(path.startswith(prefix), path)
                    self.assertGreater((audit.ROOT / path[1:]).stat().st_size, 0)
                actual = {"/" + f.relative_to(audit.ROOT).as_posix()
                          for f in (audit.ROOT / prefix[1:]).rglob("*")
                          if f.suffix in (".webp", ".mp3")}
                self.assertEqual(files, actual)

    def test_one_sword_changes_hands(self):
        self.assertEqual(list(sequence(SWORD)), "choice words combine talk use write".split())
        rows = lines("s112", 3)
        combine, = (r for r in rows if "puzzle" in script(r))
        puzzle = script(combine)["puzzle"]
        gifts = [script(r)["give"]["id"] for r in rows[:rows.index(combine)] if "give" in script(r)]
        self.assertCountEqual(gifts, ["blade", "handle"])
        self.assertCountEqual(gifts, puzzle["inputs"])
        self.assertTrue(puzzle["consume"])
        self.assertEqual(puzzle["result"]["id"], "sword")
        self.assertTrue(any(script(r).get("set", {}).get("assembled")
                            for r in rows[rows.index(combine)+1:]))
        reveal = lines("s112", 5)
        give_back, = (r for r in reveal if r["actions"])
        use, fallback = give_back["actions"]
        self.assertEqual(script(use), {"use": "sword", "consume": True})
        self.assertEqual(script(fallback)["condition"],
                         {"variable": "assembled", "operator": "!=", "value": True})
        for option in (use, fallback):
            self.assertFalse(option["countsAsAnswer"])
            self.assertEqual(option["score"], 0)
        self.assertLess(next(i for i, r in enumerate(reveal) if "planting rice" in r["name"]),
                        reveal.index(give_back))
        self.assertTrue(reveal[reveal.index(give_back)+1]["bg"].endswith("/return.webp"))
        answers = writing("s112", 6)
        self.assertTrue({"can i borrow your oar", "could you lend me your oar"} <= answers)
        self.assertIn("could you lend the oar to me", answers)
        self.assertIn("is it okay if i borrow the oar", answers)
        self.assertNotIn("could i lend you my oar", answers)

    def test_return_question_after_assembly_before_the_oar(self):
        rows = lines("s112", 3)
        task, = (r for r in rows if r["dialogType"] == "Talk")
        self.assertEqual(task["replyActor"], "loi")
        self.assertNotIn("words", script(task))
        self.assertNotIn("next", script(task))
        self.assertNotIn("meta", task)
        forms = accepted(task)
        self.assertEqual(len(forms), len(task["actions"]))
        for s in ("Who do we give this back to?", "Thận, who should we give the sword back to?",
                  "Who should I return the sword to?", "Who gets it back?"):
            self.assertIn(answer_key(s), forms)
        for s in ("Who gave you this?", "Could you lend me the blade?", "Can we keep it?"):
            self.assertNotIn(answer_key(s), forms)
        i = rows.index(task)
        self.assertTrue(script(rows[i-1])["set"]["assembled"])
        retry, model, reply, promise = rows[i+1:]
        self.assertEqual(script(task)["onMiss"], script(retry)["id"])
        self.assertEqual((retry["actor"], model["actor"], reply["actor"]), ("than", "loi", "than"))
        self.assertIn(answer_key(model["name"]), forms)
        self.assertEqual(model["translates"], script(task)["results"]["words"][0]["translates"])
        self.assertEqual({script(a)["next"] for a in task["actions"]}, {script(reply)["id"]})
        self.assertTrue(all(r["bg"].endswith("/joined.webp") for r in rows[i:]))
        self.assertNotIn("consume", json.dumps(rows[i:]))
        self.assertIn("Ask the river", reply["name"])
        self.assertIn("promise", promise["name"])

    def test_frog_and_roof_reveals(self):
        self.assertEqual(list(sequence(PAGODA)), "search choice words write".split())
        pond = lines("s113", 3)
        board = script(pond[0])["search"]
        self.assertEqual(board["targets"], ["frog"])
        self.assertEqual((board["width"], board["height"]), (504, 504))
        for x, y, hit in [(357, 344, True), (310, 407, True), (411, 421, True),
                          (210, 311, False), (255, 117, False), (464, 428, False)]:
            spot, = (s["id"] for s in board["spots"]
                     if s["x"] <= x < s["x"]+s["w"] and s["y"] <= y < s["y"]+s["h"])
            self.assertEqual(spot == "frog", hit)
        for chapter, task, picture in [(4, "words", "/04.webp"), (5, "Write", "/rescue.webp")]:
            rows = lines("s113", chapter)
            step, = (i for i, row in enumerate(rows)
                     if task in script(row) or row["dialogType"] == task)
            self.assertFalse(any(r.get("bg", "").endswith(picture) for r in rows[:step+1]))
            self.assertTrue(rows[step+2]["bg"].endswith(picture))
        answers = writing("s113", 5)
        self.assertIn("put the leaf under the frog", answers)
        self.assertIn("could you put the leaf underneath the frog", answers)
        self.assertIn("grandpa could you put the leaf under the frog", answers)
        self.assertIn("could you put the leaf under the frog please", answers)
        self.assertNotIn("put the leaf on the frog", answers)

    def test_three_catches_prepare_the_signal_on_the_lake(self):
        first = lines("s112", 1)
        hits = [n for n, r in enumerate(first)
                if script(r).get("audio", {}).get("effect") == "clunk.mp3"]
        self.assertEqual(len(hits), 3)
        self.assertIn("bottom of his boat", first[hits[0]]["name"])
        self.assertIn("same piece", first[hits[1]]["name"])
        self.assertIn("third", first[hits[2]]["name"])
        self.assertFalse(any("/01.webp" in r.get("bg", "") for r in first[:hits[-1]]))
        self.assertTrue(first[hits[-1]]["bg"].endswith("/01.webp"))
        lake = lines("s112", 4)
        knock, = (n for n, r in enumerate(lake)
                  if script(r).get("audio", {}).get("effect") == "knocks.mp3")
        self.assertIn("three times", lake[knock+1]["name"])

    def test_balancing_the_roof_and_rescuing_the_passenger(self):
        fall = lines("s113", 2)
        self.assertIn("one side", fall[4]["name"])
        self.assertTrue(fall[5]["bg"].endswith("/fall.webp"))
        self.assertIn("middle", lines("s113", 4)[0]["name"])
        answers = writing("s113", 5)
        for form in ("Gently put the frog on the leaf.", "Put the leaf carefully under the frog.",
                     "Put the frog on the leaf.", "Put the frog onto the leaf.",
                     "Grandpa, can you put the big leaf under the frog?",
                     "Put your leaf under the little frog.",
                     "Put the leaf under the frog in the bucket.",
                     "Put the leaf under the frog and lift her out.",
                     "Put the frog on the leaf and lift her out."):
            self.assertIn(answer_key(form), answers)
        for form in ("Gently put the frog under the leaf.", "Put the leaf carefully on the frog.",
                     "Put the frog under the leaf.", "Put the leaf on the frog.",
                     "Put the leaf in the bucket.", "Put the roof on the model."):
            self.assertNotIn(answer_key(form), answers)
        self.assertFalse(any(r["actions"] for r in lines("s113", 6)))

    def test_asking_to_row_home(self):
        offers = writing("s112", 6)
        for form in ("Could I borrow your oar on the way back?", "Can you lend me the oar to row us back?",
                     "Than, could I borrow your oar?", "Could I borrow your oar for a bit?", "Thận, can I borrow the oar?",
                     "Could you lend me your oar for a second?",
                     "May I borrow the oar until we reach shore?",
                     "Could I borrow your oar to row us home?",
                     "Do you mind lending me your oar?"):
            self.assertIn(answer_key(form), offers)
        for form in ("Could I borrow your lamp?", "Could you borrow my oar?",
                     "Could I lend you my oar?", "Can you lend me your sword?"):
            self.assertNotIn(answer_key(form), offers)

    def test_independent_prompts_and_both_examples_in_review(self):
        for key, folder, chapter, actor, expected in (
            (SWORD, "s112", 6, "loi", {"Could I borrow your oar?", "Could you lend me your oar?"}),
            (PAGODA, "s113", 5, "Mai", {"Put the leaf under the frog.", "Put the frog on the leaf."}),
        ):
            with self.subTest(key=key):
                rows = lines(folder, chapter)
                task, = (r for r in rows if r["dialogType"] == "Write")
                self.assertEqual(task["replyActor"], actor)
                self.assertEqual(task["meta"], "sentenceCheck")
                self.assertNotIn("words", script(task))
                answers = writing(folder, chapter)
                self.assertEqual(len(answers), len(task["actions"]))
                earlier = [r for n in range(1, chapter) for r in lines(folder, n)]
                self.assertNotIn(answer_key(task["name"]), answers)
                for r in earlier + rows[:rows.index(task)]:
                    self.assertNotIn(answer_key(r["name"]), answers)
                    for a in r["actions"]:
                        self.assertNotIn(answer_key(a["name"]), answers)
                retry = rows[rows.index(task)+1]
                self.assertEqual(script(retry)["id"], script(task)["onMiss"])
                self.assertFalse(retry["actions"])
                help_rule = script(task)["mistakes"]
                self.assertFalse(help_rule["penalty"])
                self.assertEqual(help_rule["hintAfter"], 2)
                examples = script(task)["results"]["words"]
                self.assertEqual({r["name"] for r in examples}, expected)
                for example in examples:
                    match, = (a for a in task["actions"] if a["name"] == example["name"])
                    self.assertEqual(example["translates"], match["translates"])
