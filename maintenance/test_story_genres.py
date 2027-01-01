"""Player-facing invariants for the genre stories, including drafts."""
import re
import unittest

import check_story_translations as audit


WAITER = "g_the_worlds_worst_waiter"
CADETS = "g_starship_academy"
SHIFT = "g_night_shift"
WITNESS = "g_last_witness"
ISLAND = "g_island_of_if"
CITY = "g_phrasal_city"
STORIES = (WAITER, CADETS, SHIFT, WITNESS, ISLAND, CITY)
KINGDOM = "g_modal_kingdom"
ROAD = "g_lost_in_america"
HOTEL = "g_hotel_13"
ESCAPE = "g_great_escape"
TIDE = "g_thirteenth_island"
BATCH_ONE = (KINGDOM, ROAD, HOTEL, ESCAPE, TIDE)
CHOICES = {(SHIFT, "03-footage"), (WITNESS, "08-scene"), (ISLAND, "11-scene"),
           (KINGDOM, "07-scene"), (ROAD, "13-scene")}


def scenes(key):
    module = audit.read(f"module/{key}.json")
    for chapter in module["storyChapters"]:
        for activity in chapter["activities"]:
            route = activity["rUrl"]
            yield route, audit.read(f"story/{module['dpath']}/dlg/{route}.json")


def has_task(line):
    return bool(line.get("actions") or line.get("story", {}).get("search"))


def answer_key(text):
    # Compare these English fixtures without depending on quote style or punctuation.
    return " ".join(re.sub(r"[.!?,]", "", text.lower().replace("’", "'")).split())


def miss_labels(line):
    return {x["story"]["onMiss"] for x in [line, *line.get("actions", [])]
            if "onMiss" in x.get("story", {})}


def after_reply(lines, task):
    """On a correct answer the dialogue skips the adjacent retry cues."""
    return lines[lines.index(task) + 1 + len(miss_labels(task))]


class GenreStories(unittest.TestCase):
    def assert_asset(self, path):
        self.assertTrue(path.startswith("/") and ".." not in path.split("/"), path)
        self.assertGreater((audit.ROOT / path[1:]).stat().st_size, 0)

    def test_modules_media_and_localizations(self):
        cards = {a["rUrl"]: a for c in audit.read("module/stories.json")["cats"]
                 for a in c["activities"]}
        for key in STORIES + BATCH_ONE:
            audit.check_story(key)  # In-progress stories are skipped by the catalog check.
            module = audit.read(f"module/{key}.json")
            self.assert_asset(module["apath"])
            self.assert_asset(module["startMap"]["image"])
            for chapter in module["storyChapters"]:
                self.assert_asset(chapter["bgimg"])
            features = set()
            for route, scene in scenes(key):
                with self.subTest(story=key, route=route):
                    features.update(scene["requiredStoryFeatures"])
                    self.assert_asset(scene["bg"])
                    cast = {actor["id"]: actor["image"] for actor in scene["actors"]}
                    self.assertEqual(len(cast), len(scene["actors"]))
                    self.assertTrue(cast.keys() <= module["storyTranslations"].keys())
                    for portrait in cast.values():
                        self.assert_asset(portrait)
                    for line in scene["items"]:
                        if line.get("actor"):
                            self.assertIn(line["actor"], cast)
                        for field in ("image", "bg"):
                            if line.get(field):
                                self.assert_asset(line[field])
                        effect = line.get("story", {}).get("audio", {}).get("effect")
                        if effect:
                            self.assert_asset(f"/story/{module['dpath']}/audio/{effect}")
                        if line.get("actions"):
                            self.assertIn(line["replyActor"], cast)
                            # Keep the entire shuffled list when offering help so a
                            # saved choice can be restored on the same route.
                            if any(not a["isCorrect"] for a in line["actions"]):
                                help_rule = line["story"]["mistakes"]
                                self.assertEqual(help_rule.get("simplifyAfter", 0), 0)
                                self.assertEqual(help_rule["hintAfter"], 2)
                                self.assertTrue(help_rule["hint"].strip())
                        else:
                            self.assertNotIn("replyActor", line)
                        for cue in line.get("optionalCardEffects", {}).values():
                            if cue["target"] == "item":
                                self.assertTrue(line.get("image"))
            self.assertEqual(features, set(module["requiredStoryFeatures"]))
            self.assertEqual(features, set(cards[key]["requiredStoryFeatures"]))
            choices = (SHIFT, WITNESS, ISLAND, KINGDOM, ROAD)
            # A successful call skips the model answer without saving a story choice.
            self.assertEqual("branch" in features, key in choices + (HOTEL, CADETS, TIDE))
            self.assertEqual("memory" in features, key in choices)
            self.assertTrue(features.isdisjoint({"cardEffects", "cardTargets", "cardTiming"}))

    def test_reactions_do_not_gate_the_successful_path(self):
        for key in STORIES + BATCH_ONE:
            for route, scene in scenes(key):
                lines = scene["items"]
                with self.subTest(story=key, route=route):
                    labels = [x["story"]["id"] for x in lines if "id" in x.get("story", {})]
                    self.assertEqual(len(labels), len(set(labels)))
                    for i, line in enumerate(lines):
                        if not has_task(line):
                            continue
                        actions = line.get("actions", [])
                        if actions and not any(a.get("countsAsAnswer", True) for a in actions):
                            self.assertIn((key, route), CHOICES)
                            self.assertFalse(miss_labels(line))
                            continue
                        targets = miss_labels(line)
                        self.assertTrue(line["story"]["onMiss"])
                        self.assertTrue(targets <= set(labels))
                        reactions = lines[i + 1:i + 1 + len(targets)]
                        self.assertEqual({x["story"]["id"] for x in reactions}, targets)
                        for reaction in reactions:
                            self.assertFalse(has_task(reaction))
                            self.assertEqual(set(reaction["story"]), {"id"})
                        self.assertLess(i + 1 + len(targets), len(lines))
                        if actions:
                            self.assertTrue(any(a["isCorrect"] for a in actions))
                            for action in actions:
                                self.assertEqual(action["score"], int(action["isCorrect"]))
                                self.assertTrue(action.get("countsAsAnswer", True))
                        if "words" in line["story"]:
                            answer = " ".join(line["story"]["words"])
                            self.assertEqual(answer, actions[0]["name"])
                            self.assertNotIn(answer, line["story"]["mistakes"]["hint"])
                            self.assertNotEqual(answer, after_reply(lines, line)["name"])

    def test_batch_one_transfer(self):
        checks = {
            (KINGDOM, 4): ("Bernard", "May I pass?", "I must pass."),
            (KINGDOM, 14): ("Oliver", "The captain must open the gates.", "The captain may open the gates."),
            (ROAD, 8): ("Alex", "How long will it take?", "How much will it cost?"),
            (ROAD, 10): ("Alex", "Can we record your story?", "We recorded your story."),
            (ROAD, 17): ("Alex", "How much longer will it take?", "How long will it take?"),
            (HOTEL, 4): ("Maya", "What time should I call you?", "What is your room number?"),
            (HOTEL, 12): ("Maya", "Could I have your sister's phone number, please?", "What is your number?"),
            (ESCAPE, 6): ("Bruno", "Who stopped the pumps?", "When did the pumps stop?"),
            (ESCAPE, 12): ("Jack", "The gate has to be closed from inside.",
                           "The gate must be closed from outside."),
            (TIDE, 8): ("May", "Turn right at the fork!", "Turn left at the fork!"),
            (TIDE, 13): ("May", "Keep the red buoy on your right.", "Keep the red buoy on your left."),
        }
        passed = set()
        for key in BATCH_ONE:
            for index, (_, scene) in enumerate(scenes(key), 1):
                for line in scene["items"]:
                    if line["dialogType"] != "Write":
                        continue
                    with self.subTest(module=key, chapter=index):
                        role, good, wrong = checks[key, index]
                        self.assertEqual(line["replyActor"], role)
                        self.assertEqual(line["meta"], "sentenceCheck")
                        self.assertNotIn("words", line["story"])
                        forms = {answer_key(a["name"]) for a in line["actions"] if a["isCorrect"]}
                        self.assertIn(answer_key(good), forms)
                        self.assertNotIn(answer_key(wrong), forms)
                        self.assertFalse(any(form in answer_key(line["name"]) for form in forms))
                        passed.add((key, index))
        self.assertEqual(passed, set(checks))

    def test_hotel_wake_up_and_phone_request(self):
        hotel = [scene["items"] for _, scene in scenes(HOTEL)]
        wake, number = [[line for line in hotel[ch - 1] if line["dialogType"] == "Write"][0]
                        for ch in (4, 12)]
        for answer in wake["actions"]:
            # The call is due at six on the same morning. It is already past midnight.
            self.assertNotIn("tomorrow", answer_key(answer["name"]).split())
            self.assertGreater(len(answer_key(answer["name"]).split()), 2)
        for lines, task in ((hotel[3], wake), (hotel[11], number)):
            first_retry = lines[lines.index(task) + 1]
            self.assertNotIn(answer_key(first_retry["name"]),
                             {answer_key(a["name"]) for a in task["actions"]})

    def test_batch_one_choices(self):
        for key, index, var, join, returns, routes in [
            (KINGDOM, 7, "mkWhistle", "road", (8, 14), {"signal", "dents"}),
            (ROAD, 13, "laOpener", "opening", (18,), {"subway", "duet"}),
        ]:
            chapters = [scene["items"] for _, scene in scenes(key)]
            lines = chapters[index - 1]
            choice, = filter(has_task, lines)
            labels = {x["story"]["id"]: i for i, x in enumerate(lines)
                      if "id" in x.get("story", {})}
            self.assertCountEqual([a["story"]["set"][var] for a in choice["actions"]], routes)
            for a in choice["actions"]:
                self.assertTrue(a["isCorrect"])
                self.assertFalse(a["countsAsAnswer"])
                self.assertEqual(a["score"], 0)
                target = a["story"]["set"][var]
                self.assertEqual(a["story"]["next"], target)
                self.assertLess(labels[target], labels[join])
                response = lines[labels[target]]
                self.assertEqual(response["story"]["next"], join)
                if key == KINGDOM:
                    self.assertEqual(response["story"]["journal"][0]["id"], "mk" + target)
            for number in returns:
                conditions = [line["story"]["condition"] for line in chapters[number - 1]
                              if "condition" in line.get("story", {})]
                self.assertCountEqual(conditions, [
                    {"variable": var, "operator": "==", "value": value} for value in routes
                ])

    def test_batch_one_localized_options(self):
        for key in BATCH_ONE:
            for route, scene in scenes(key):
                for line in scene["items"]:
                    actions = line["actions"]
                    if len(actions) < 2 or line["dialogType"] in ("Write", "Talk"):
                        continue
                    for lang in audit.REQUIRED:
                        with self.subTest(story=key, scene=route, locale=lang):
                            names = [next(t["name"] for t in a["translates"] if t["lang"] == lang)
                                     for a in actions]
                            self.assertEqual(len(names), len(set(names)))

    def test_independent_replies_and_quiet_endings(self):
        # The first two examples for each task must differ in meaning in every locale.
        checks = {
            (WITNESS, 5): ("Ethan", [
                "Jake said he last saw Nora on Tuesday.", "Jake told us he last saw Nora on Tuesday.",
                "Jake told us he had last seen Nora on Tuesday.",
                "Jake said that he hadn’t seen Nora since Tuesday."],
                ["Jake saw Nora.", "Jake said he last saw Nora on Thursday."]),
            (WITNESS, 14): ("Ethan", [
                "Nora couldn’t have locked herself in.", "Someone else must have locked Nora in."],
                ["Nora locked herself in.", "Hale locked Nora in."]),
            (ISLAND, 6): ("Alex", [
                "If we open the door, water will come in.", "If we open the door, water will flood the room.",
                "The water will come in if we open the door.", "If you open the door, the water will come in."],
                ["If we open the door.", "If we open the door, water won't come in."]),
            (ISLAND, 13): ("Professor Vale", [
                "If I’d left the safety lock on, the ring wouldn’t have cracked.",
                "If the safety lock had been on, the ring wouldn’t have cracked.",
                "The ring wouldn't have cracked if I had kept the lock on.",
                "If I hadn't turned off the safety lock, the ring wouldn't have cracked."],
                ["If I leave the lock on, the ring won't crack.",
                 "If I had left the safety lock on, the ring would have cracked."]),
            (CITY, 5): ("Leo", ["Plug it in!", "Please plug it in.", "Could you please plug it in?"],
                        ["Plug in it.", "Turn it on."]),
            (CITY, 13): ("Leo", ["Look for it!", "Please look for it.", "Could you look for it?",
                                 "Grace, could you please look for it on the tape?"],
                         ["Look it for!", "Look for him!", "Look it up!"]),
            (CITY, 14): ("Grace", ["Put it off!", "Please put it off.", "Please push it back."],
                         ["Put off it.", "Call it off."]),
            (WAITER, 3): ("Toby", [
                "Sorry! I'll get your pizza right now.", "I'm sorry! I will bring you a pizza.",
                "I am sorry! I'll bring you a small pizza.",
                "Sorry about that! I’ll get your pizza.", "I’m really sorry! I’ll get your pizza.",
                "I'm sorry! I'll bring you the right pizza."],
                ["Sorry! I'll get your salad.", "I'll get your pizza.", "Sorry!"]),
            (WAITER, 5): ("Boy", [
                "Could I borrow your pencil instead, please?", "Could I borrow your pencil, please?",
                "Toby, can I have a pencil, please?", "Could I use a pencil instead, please?",
                "Can I have a pencil, please?", "Could you pass me a pencil, please?",
                "Can I have a pencil, please, Toby?", "Please, could you get me a pencil?",
                "May I borrow your pencil?", "Could I have a pencil?",
                "Toby, may I have a pencil, please?"],
                ["Can I have a pen, please?", "Give me that pencil."]),
            (CADETS, 5): ("Jo", [
                "Could you confirm the distance?", "Could you tell me the distance?",
                "Could you repeat the distance?", "Could you please confirm the distance?",
                "What was the distance again?", "How far away are you now?",
                "How many meters did you say?", "Could you repeat the number?",
                "How far are you from the bay?", "How far away are you from the bay?",
                "How many meters away did you say you were?",
                "Could you repeat the number of meters?", "Can you repeat the number of meters?",
                "What’s your distance in meters?", "Can you repeat how far away you are?"],
                ["How many meters?", "Could you say that again?", "Can we dock now?",
                 "How many meters did you say away you were?",
                 "How many meters did you say away you are?"]),
            (SHIFT, 4): ("Tessa", [
                "That can’t have been your wheel.", "That can’t be your wheel.",
                "It can’t be your wheel.", "It cannot be your wheel.",
                "It can't be coming from your wheel.", "No, it can't be coming from your wheel.",
                "It can't be your wheel because it isn't moving.", "It couldn't have been your wheel.",
                "Your wheel can't be the source of that sound.",
                "Your wheel can't be the source of that noise.",
                "That can’t be your wheel because it’s not moving.",
                "It can’t be your wheel. That sounded like a duck.",
                "Your wheel doesn’t quack.", "It can’t be your wheel. It’s a duck!"],
                ["It could be your wheel.", "It must be your wheel."]),
        }
        for key in STORIES:
            chapters = [scene["items"] for _, scene in scenes(key)]
            self.assertFalse(any(map(has_task, chapters[-1])))
            for number, lines in enumerate(chapters, 1):
                with self.subTest(story=key, chapter=number):
                    tasks = [x for x in lines if x["dialogType"] == "Write"]
                    if (key, number) not in checks:
                        self.assertFalse(tasks)
                        continue
                    task, = tasks
                    role, accepted, rejected = checks[key, number]
                    self.assertEqual(task["meta"], "sentenceCheck")
                    self.assertEqual(task["replyActor"], role)
                    self.assertNotIn("words", task["story"])
                    self.assertEqual(task["story"]["mistakes"]["hintAfter"], 2)
                    answers = {answer_key(a["name"]): {t["lang"]: t["name"] for t in a["translates"]}
                               for a in task["actions"] if a["isCorrect"]}
                    self.assertEqual(len(answers), len(task["actions"]))
                    for text in accepted:
                        self.assertTrue(answer_key(text) in answers, text)
                    for text in rejected:
                        self.assertFalse(answer_key(text) in answers, text)
                    first, second = [answers[answer_key(x)] for x in accepted[:2]]
                    for lang in first:
                        self.assertNotEqual(first[lang], second[lang], lang)
                    prompt = answer_key(task["name"])
                    self.assertFalse(any(text in prompt for text in answers))
                    # Describe the situation before the first try. The model forms
                    # belong in feedback, even when the prompt is translated.
                    for entry in [task, *task["translates"]]:
                        self.assertNotRegex(answer_key(entry["name"]),
                                            r"\b(sorry|i'll|i will|can|could|can't|please)\b")
                    hint = task["story"]["mistakes"]["hint"].lstrip("✓ ")
                    self.assertTrue(answer_key(hint) in answers, hint)

    def test_investigation_choices_rejoin_and_carry_over(self):
        # Each approach has a private journal entry and a later payoff. Both
        # approaches must still lead to the same independent closing task.
        for key, chapter, role, variable, join, recall, final, routes in [
            (WITNESS, 8, "Ethan", "lwWatch", "photo", 12, 14,
             {"borrow": ("lwLoan", "Through Arthur's telescope"),
              "lookout": ("lwLookout", "A screen just lit up")}),
            (ISLAND, 11, "Alex", "ifTape", "takeReel", 13, 13,
             {"mom": ("ifArchiveMom", "Five seconds with Mom"),
              "wife": ("ifArchiveWife", "my dinner was getting cold")}),
        ]:
            chapters = [scene["items"] for _, scene in scenes(key)]
            choice, = filter(has_task, chapters[chapter - 1])
            self.assertEqual(choice["replyActor"], role)
            self.assertCountEqual([a["story"]["set"][variable] for a in choice["actions"]], routes)
            for action in choice["actions"]:
                self.assertTrue(action["isCorrect"])
                self.assertFalse(action["countsAsAnswer"])
                self.assertEqual(action["score"], 0)
                state = action["story"]["set"]
                note, payoff = routes[state[variable]]
                with self.subTest(story=key, choice=state):
                    path = []
                    for number, lines in enumerate(chapters[chapter - 1:], chapter):
                        labels = {x["story"]["id"]: i for i, x in enumerate(lines)
                                  if "id" in x.get("story", {})}
                        misses = set().union(*(miss_labels(x) for x in lines))
                        i = labels[action["story"]["next"]] if number == chapter else 0
                        seen = set()
                        while i < len(lines):
                            self.assertNotIn(i, seen)
                            seen.add(i)
                            step = lines[i].get("story", {})
                            condition = step.get("condition")
                            if condition:
                                self.assertEqual(condition["operator"], "==")
                                if state[condition["variable"]] != condition["value"]:
                                    i += 1
                                    continue
                            if step.get("id") not in misses:
                                path.append((number, lines[i]))
                            i = labels[step["next"]] if "next" in step else i + 1
                        if number == chapter:
                            self.assertIn(labels[join], seen)
                    self.assertEqual([j["id"] for n, x in path if n == chapter
                                      for j in x.get("story", {}).get("journal", [])], [note])
                    callbacks = [x["name"] for n, x in path if n == recall]
                    self.assertEqual([text for _, text in routes.values()
                                      if any(text in line for line in callbacks)], [payoff])
                    self.assertEqual([n for n, x in path if x["dialogType"] == "Write"], [final])
                    self.assertIs(path[-1][1], chapters[-1][-1])

    def test_waiter_changes_roles_and_the_customer_responds(self):
        chapters = [scene["items"] for _, scene in scenes(WAITER)]
        self.assertEqual([[x["replyActor"] for x in lines if has_task(x)] for lines in chapters],
                         [["Toby", "Toby"], [], ["Toby"], [], ["Toby", "Boy"], []])
        apology, = filter(has_task, chapters[2])
        self.assertEqual(after_reply(chapters[2], apology)["actor"], "Boy")
        menu = chapters[4]
        order, request = filter(has_task, menu)
        self.assertEqual(request["dialogType"], "Write")
        self.assertEqual(after_reply(menu, request)["actor"], "Toby")
        self.assertEqual(order["image"], "/story/s26/img/order.webp")
        self.assertIn(order["image"], [x.get("image") for x in menu[:menu.index(order)]])
        self.assertEqual(order["story"]["mistakes"]["kind"], "game")
        outcomes = {a["name"]: "ok" if a["isCorrect"] else
                    a.get("story", {}).get("onMiss", order["story"]["onMiss"]) for a in order["actions"]}
        self.assertEqual(outcomes, {
            "A small pizza and one little leaf, right?": "ok",
            "A large pizza and one little leaf, right?": "checkPizza",
            "A small pizza and one big leaf, right?": "checkLeaf",
            "A large pizza and one big leaf, right?": "checkSizes",
        })
        boy = after_reply(menu, order)
        self.assertEqual(boy["actor"], "Boy")
        self.assertIn("rabbit", boy["name"])
        self.assertIn("/story/s26/img/plates.webp",
                      [x.get("image") for x in menu[menu.index(boy):menu.index(request)]])

    def test_illustrations_reveal_the_solution_in_the_dialogue_only(self):
        for key, hidden in (
            (WAITER, {"bg/06", "img/plates"}),
            (CADETS, {"bg/02", "bg/05", "bg/06"}),
            (SHIFT, {"bg/03", "bg/05", "bg/06", "bg/07", "bg/08", "img/family"}),
        ):
            module = audit.read(f"module/{key}.json")
            previews = {c["bgimg"] for c in module["storyChapters"]}
            frames = {x.get("image") for _, scene in scenes(key) for x in scene["items"]}
            reveals = {f"/story/{module['dpath']}/{name}.webp" for name in hidden}
            self.assertTrue(reveals.isdisjoint(previews))
            self.assertTrue(reveals <= frames)

    def test_academy_linear_and_readback(self):
        chapters = [scene for _, scene in scenes(CADETS)]
        for i, chapter in enumerate(chapters, 1):
            for line in chapter["items"]:
                if i in (1, 6):
                    self.assertFalse(has_task(line))
                for item in [line, *line.get("actions", [])]:
                    state = item.get("story", {})
                    self.assertTrue({"set", "condition", "onSuccess"}.isdisjoint(state))
                    # The one technical jump only avoids a duplicate voice line.
                    if i == 4 and line["dialogType"] == "Talk":
                        self.assertEqual(state["next"], "askAgain" if item is line else "ring")
                    else:
                        self.assertNotIn("next", state)
        wave = chapters[1]["items"]
        readback, = filter(has_task, wave)
        self.assertEqual((readback["actor"], readback["replyActor"]), ("", "Jo"))
        model = wave[wave.index(readback) - 1]
        self.assertEqual(model["actor"], "Jo")
        self.assertIn("wait here", model["name"])
        self.assertIn("Could you repeat that?", readback["name"])
        step = readback["story"]
        self.assertEqual(step["listen"], "call")
        self.assertEqual(step["audio"]["effect"], "radio.mp3")
        self.assertGreaterEqual(step["audio"]["pauseMs"], 650)
        self.assertEqual(" ".join(step["words"]), "We’ll stay where we are.")
        answer, = readback["actions"]
        self.assertEqual(step["results"]["words"][0]["translates"], answer["translates"])
        self.assertEqual(set(readback["optionalCardEffects"]), {"correct", "wrong"})
        retry = wave[wave.index(readback) + 1]
        self.assertEqual((retry["actor"], retry["story"]["id"]), ("Max", step["onMiss"]))
        self.assertIn("staying put", after_reply(wave, readback)["name"])
        eva = chapters[3]
        self.assertEqual({a["image"] for a in eva["actors"]},
                         {f"/story/s01/npc/{name}-eva.webp" for name in ("jo", "max")})
        cargo = chapters[2]["items"]
        stop, = filter(has_task, cargo)
        self.assertEqual((stop["actor"], stop["replyActor"]), ("Max", "Jo"))
        self.assertIn("Coming in slowly", cargo[cargo.index(stop) - 1]["name"])
        self.assertEqual([a["name"] for a in stop["actions"] if a["isCorrect"]],
                         ["Stay where you are. Wait for my call."])
        self.assertEqual(len(miss_labels(stop)), 2)
        self.assertIn("tug stops", after_reply(cargo, stop)["name"])
        rope = eva["items"]
        radio, = filter(has_task, rope)
        self.assertEqual((radio["dialogType"], radio["replyActor"]), ("Talk", "Max"))
        self.assertTrue({"branch", "talk", "mistakes", "reactions"} <= set(eva["requiredStoryFeatures"]))
        self.assertNotIn("words", radio["story"])
        self.assertEqual(radio["story"]["audio"]["effect"], "radio.mp3")
        self.assertGreaterEqual(radio["story"]["audio"]["pauseMs"], 650)
        self.assertEqual(rope[rope.index(radio) - 1]["name"], "Tie it to the…")
        answers = {answer_key(a["name"]) for a in radio["actions"] if a["isCorrect"]}
        self.assertEqual(len(answers), len(radio["actions"]))
        for example in ("Could you repeat that?", "Can you say that again, please?",
                        "Jo, could you repeat the last word?", "Say again.", "Tie it to what?"):
            self.assertIn(answer_key(example), answers)
        for wrong in ("Got it.", "Repeat the distance.", "Hold your position.", "The ring."):
            self.assertNotIn(answer_key(wrong), answers)
        for line in rope[:rope.index(radio) + 1]:
            self.assertNotIn(answer_key(line["name"]), answers)
            self.assertNotIn("Could you repeat that?", line["name"])
            self.assertNotIn("ring", line["name"].lower().split())
        correction, fallback, instruction, confirmation = rope[rope.index(radio) + 1:rope.index(radio) + 5]
        self.assertEqual(correction["story"]["id"], radio["story"]["onMiss"])
        self.assertIn("captain", correction["name"])
        self.assertNotIn("repeat that", correction["name"])
        self.assertEqual(fallback["story"]["id"], "askAgain")
        self.assertEqual((fallback["actor"], fallback["name"]), ("Max", "Could you repeat that?"))
        self.assertEqual(radio["story"]["mistakes"]["hintAfter"], 2)
        self.assertEqual(radio["story"]["mistakes"]["hint"], fallback["name"])
        self.assertEqual(radio["story"]["results"]["words"], [
            {"name": fallback["name"], "translates": fallback["translates"]}])
        self.assertEqual(instruction["story"]["id"], "ring")
        self.assertEqual(instruction["actor"], "Jo")
        self.assertIn("ring on the box", instruction["name"])
        self.assertEqual(confirmation["name"], "The ring. Got it.")
        question, call = filter(has_task, chapters[4]["items"])
        self.assertEqual(question["dialogType"], "Write")
        docking = chapters[4]["items"]
        reveal, = [i for i, x in enumerate(docking) if x.get("image") == "/story/s01/bg/05.webp"]
        self.assertGreater(reveal, docking.index(call) + len(miss_labels(call)))
        self.assertEqual((call["replyActor"], call["story"]["listen"]), ("Jo", "call"))
        outcomes = {a["name"]: "ok" if a["isCorrect"] else
                    a.get("story", {}).get("onMiss", call["story"]["onMiss"]) for a in call["actions"]}
        self.assertEqual(outcomes, {
            "Twenty meters. You’re clear to dock.": "ok",
            "Thirty meters. You’re clear to dock.": "distanceOff",
            "Twenty meters. Hold your position.": "orderOff",
            "Thirty meters. Hold your position.": "bothOff",
        })

    def test_the_detective_can_hear_or_read_both_clues_before_answering(self):
        chapters = [scene["items"] for _, scene in scenes(SHIFT)]
        report, = filter(has_task, chapters[0])
        self.assertIn("It could be a bird.", [w["name"] for w in report["story"]["results"]["words"]])
        vent = chapters[3]
        answer, = filter(has_task, vent)
        before = vent[:vent.index(answer)]
        sounds = [(i, line["story"]["audio"]["effect"]) for i, line in enumerate(before)
                  if "effect" in line.get("story", {}).get("audio", {})]
        self.assertEqual([name for _, name in sounds], ["squeak.mp3", "quack_echo.mp3"])
        first, echo = (i for i, _ in sounds)
        self.assertTrue(any("wheel" in x["name"] and "still" in x["name"]
                            for x in before[first + 1:echo]))
        self.assertIn("quack", before[echo]["name"])
        self.assertIn("echo", before[echo]["name"])
        self.assertNotIn("rule out", answer["name"].lower())
        lemon = chapters[4]
        clue = next(i for i, x in enumerate(lemon) if x.get("image") == "/story/ns/bg/05.webp")
        self.assertNotIn("condition", lemon[clue].get("story", {}))
        self.assertTrue(all(i > clue for i, x in enumerate(lemon)
                            if "condition" in x.get("story", {})))

    def test_camera_and_trail_rejoin_and_keep_their_clue(self):
        chapters = [scene["items"] for _, scene in scenes(SHIFT)]
        footage = chapters[2]
        choice, = [x for x in footage if any("next" in a.get("story", {}) for a in x.get("actions", []))]
        preview = footage[:footage.index(choice)]
        self.assertFalse(any(map(has_task, preview)))
        self.assertIn("/story/ns/bg/03.webp", [x.get("image") for x in preview])
        self.assertEqual(choice["replyActor"], "Tessa")
        self.assertEqual(len(choice["actions"]), 2)
        self.assertEqual({a["story"]["next"] for a in choice["actions"]}, {"camera", "trail"})
        labels = {x["story"]["id"]: i for i, x in enumerate(footage) if "id" in x.get("story", {})}
        reactions = set().union(*(miss_labels(x) for x in footage))
        common, = filter(has_task, chapters[3])
        self.assertEqual(common["meta"], "sentenceCheck")
        self.assertNotIn("condition", common["story"])
        callbacks = [x["story"]["condition"] for x in chapters[4] if "condition" in x.get("story", {})]
        self.assertEqual(len(callbacks), 2)
        for action in choice["actions"]:
            route = action["story"]["next"]
            state = action["story"]["set"]
            self.assertEqual(state, {"nsRoute": route})
            self.assertTrue(action["isCorrect"])
            self.assertFalse(action["countsAsAnswer"])
            self.assertEqual(action["score"], 0)
            # Walk the successful path. The camera route must skip the trail entirely.
            seen, clues, tasks = set(), [], []
            i = labels[route]
            while i < len(footage):
                self.assertNotIn(i, seen)
                seen.add(i)
                step = footage[i].get("story", {})
                if step.get("id") not in reactions:
                    clues.extend(note["id"] for note in step.get("journal", []))
                    if has_task(footage[i]):
                        self.assertEqual(step["mistakes"]["kind"], "game")
                        tasks.append(step["onMiss"])
                i = labels[step["next"]] if "next" in step else i + 1
            self.assertIn(labels["vent"], seen)
            self.assertEqual(clues, ["nsHeart" if route == "camera" else "nsTurn"])
            self.assertEqual(tasks, ["countAgain" if route == "camera" else "lookCloser"])
            self.assertEqual([test for test in callbacks if test["operator"] == "==" and
                              state.get(test["variable"]) == test["value"]],
                             [{"variable": "nsRoute", "operator": "==", "value": route}])
        guide, = filter(has_task, chapters[5])
        self.assertEqual((guide["dialogType"], guide["replyActor"]), ("Talk", "Tessa"))
        self.assertFalse(any(has_task(line) for chapter in chapters[6:] for line in chapter))
