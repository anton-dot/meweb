"""Signals at the bridge and directions on the two maps in group five."""
import unittest

import check_story_translations as audit
from test_broken_time import scene, prompt
from test_story_actions import accepted, script
from test_story_genres import after_reply


def red_scenes():
    module = audit.read("module/g_redr.json")
    for chapter in module["cats"]:
        activity, = chapter["activities"]
        yield audit.read("story/rr/dlg/" + activity["rUrl"] + ".json")


class DirectionsAndSignals(unittest.TestCase):
    def test_the_speaker_is_not_always_the_player(self):
        audit.check_story("g_redr")
        scenes = list(red_scenes())
        self.assertEqual([len(s["items"]) for s in scenes], [23, 17, 19, 21, 13, 22, 29])
        actors = []
        for s in scenes:
            portraits = {a["id"]: a["image"] for a in s["actors"]}
            for row in s["items"]:
                if not row["actions"]:
                    continue
                who = row["replyActor"]
                self.assertTrue((audit.ROOT / portraits[who].lstrip("/")).is_file())
                actors.append(who)
                if row["dialogType"] in ("Write", "Talk"):
                    rules = script(row)["mistakes"]
                    self.assertEqual(rules["hintAfter"], 2)
                    self.assertFalse(rules["penalty"])
        self.assertEqual(actors, ["RRH"] * 5 + ["Wolf", "Wolf", "RRH", "RRH"])
        cry = scenes[5]["items"][19]
        self.assertEqual((cry["actor"], cry["dialogType"]), ("Wolf", "Talk"))
        self.assertIn("Help!", scenes[0]["items"][21]["name"])
        self.assertIn("shout", cry["name"])
        self.assertNotIn("help", cry["name"].lower())
        self.assertNotIn("words", script(cry))
        self.assertTrue({"help me", "help me please", "a wolf", "help there's a wolf"}
                        <= accepted(cry))
        self.assertIn("hears her shout", scenes[5]["items"][20]["name"])

    def test_build_one_direction_and_leave_the_other_on_the_sign(self):
        scene = list(red_scenes())[3]
        fork = scene["items"][12]
        self.assertEqual((fork["actor"], fork["replyActor"]), ("Wolf", "RRH"))
        self.assertEqual(fork["fallback"]["actions"], fork["actions"])
        self.assertNotIn("story", fork["fallback"])
        self.assertEqual(accepted(fork), {"i'll take the path on the left"})
        tiles = script(fork)["words"]
        for option in fork["actions"]:
            unused = [t for t in tiles if t in ("left.", "right.") and not option["name"].endswith(t)]
            self.assertEqual(len(unused), 1)
            self.assertEqual(" ".join(t for t in tiles if t not in unused), option["name"])
        rules = script(fork)["mistakes"]
        self.assertEqual(rules["hintAfter"], 2)
        self.assertFalse(rules["penalty"])
        self.assertIn(rules["hint"], scene["storyTranslations"])

    def test_change_from_road_to_bedroom(self):
        home, _, _, fork, _, _, room = [s["items"] for s in red_scenes()]
        self.assertEqual(accepted(home[18]), {"left"})
        self.assertIn("teapot", home[19]["name"])
        self.assertIn("i'll take the path on the left", accepted(fork[12]))
        listen, task, reveal = room[8:11]
        self.assertIn("faces the bed", listen["name"])
        self.assertEqual(task["actor"], "Hunter")
        self.assertEqual((task["dialogType"], task["meta"]), ("Write", "sentenceCheck"))
        self.assertTrue(task["image"].endswith("/05_grandma_house.webp"))
        self.assertNotRegex(task["name"].lower(), "left|right|cupboard|___")
        self.assertNotIn("words", script(task))
        self.assertTrue({"turn left", "go left", "look left"} <= accepted(task))
        for reply in accepted(task):
            self.assertEqual(reply.split()[1:], ["left"])
        self.assertIn("cupboard", reveal["name"])
        self.assertIn("Turn right", room[-2]["name"])
        self.assertIn("teapot", room[-1]["name"])

    def test_net_must_finish_opening_before_the_second_whistle(self):
        rows = scene("13-3")
        hold = prompt(rows, "grip")
        call = prompt(rows, "netAgain")
        i = rows.index(call)
        self.assertIn("is opening", rows[rows.index(hold) - 1]["name"])
        self.assertIn("can you see", after_reply(rows, hold)["name"])
        self.assertIn("All four corners are free", rows[i - 1]["name"])
        self.assertEqual(call["replyActor"], "Rin")
        self.assertEqual((call["dialogType"], call["meta"]), ("Write", "tenseCheck"))
        self.assertNotIn("words", script(call))
        self.assertNotRegex(call["name"], r"Perfect|has opened|___")
        self.assertTrue({"the net has opened", "the net just opened", "the net's open",
                         "the net is fully open"} <= accepted(call))
        self.assertTrue(accepted(call).isdisjoint(
            {"the net is opening", "the net will open", "the net hasn't opened"}))
        self.assertEqual(script(call)["mistakes"]["hintAfter"], 2)
        self.assertFalse(script(call)["mistakes"]["penalty"])
        self.assertTrue(all(a["score"] == 1 and a["isCorrect"] for a in call["actions"]))
        word, = script(call)["results"]["words"]
        self.assertEqual(word["name"], "The net has opened.")
        self.assertEqual(word["translates"], call["actions"][0]["translates"])
        retry = rows[i + 1]
        self.assertEqual(script(retry)["id"], "netAgain")
        self.assertFalse(retry["actions"])
        self.assertNotIn("has opened", retry["name"])
        for x in rows[:i+2]:
            self.assertNotIn("signals", [j.get("id") for j in script(x).get("journal", [])])
        success = after_reply(rows, call)
        self.assertIn("second signal", success["name"])
        goal, note = script(success)["journal"]
        self.assertEqual((goal["complete"], note["id"]), ("net", "signals"))
        self.assertIn("has opened", note["text"])
        self.assertIn("taps twice", rows[i + 3]["name"])
        self.assertIn("tapped right back", scene("13-4")[6]["name"])
        self.assertIn("seven", scene("13-4")[10]["name"])

    def test_tower_with_bag_or_list_and_both_breakfast_promises(self):
        # The keepers put each part before the optional practice in the voices.
        bag = {script(row)["give"]["id"] for chapter in range(1, 13)
               for row in scene(f"{chapter:02}-keeper") if "give" in script(row)}
        self.assertEqual(len(bag), 12)
        for bits in range(16):
            items = set(bag)
            promise = bool(bits & 8)
            signals = []
            for stage in range(1, 4):
                rows = scene(f"13-{stage}")
                labels = {script(r)["id"]: i for i, r in enumerate(rows) if "id" in script(r)}
                i = 0
                while i < len(rows):
                    row = rows[i]
                    step = script(row)
                    if "give" in step:
                        items.add(step["give"]["id"])
                    if row.get("meta") == "tenseCheck":
                        signals.append(step["onMiss"])
                    good = [a for a in row["actions"] if a["isCorrect"]]
                    i += 1
                    if not good:
                        self.assertFalse(row["actions"])
                        continue
                    if any("use" in script(a) for a in good):
                        use_bag = bool(bits & (1 << (stage - 1)))
                        good = [a for a in good if ("use" in script(a)) == use_bag]
                    if any("set" in script(a) for a in good):
                        good = [a for a in good if script(a)["set"]["owesBreakfast"] == promise]
                    choice = script(good[0])
                    for k in ("needs", "use"):
                        if k in choice:
                            self.assertIn(choice[k], items)
                    if choice.get("consume"):
                        items.remove(choice["use"])
                    if "next" in choice:
                        self.assertGreater(labels[choice["next"]], i)
                        i = labels[choice["next"]]
                    elif "onMiss" in step:
                        self.assertEqual(labels[step["onMiss"]], i)
                        i += 1
            self.assertEqual(signals, ["grip", "netAgain"])
            endings = scene("13-4")
            replies = [r["name"] for r in endings if "condition" in script(r)
                       and script(r)["condition"] == {
                           "variable": "owesBreakfast", "operator": "==", "value": promise}]
            self.assertEqual(len(replies), 1)
            self.assertEqual("breakfast" in replies[0], promise)
            self.assertEqual(script(endings[-1])["results"]["ending"], "roll")
