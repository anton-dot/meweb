"""Regression checks for the story routes reviewed from batch 02 onward."""
import json
import re
import unittest

import check_story_translations as audit
from test_story_genres import answer_key, miss_labels, scenes


# Batch 01 has its own route checks in test_story_genres. Include every
# later reviewed story even while its catalog card is still in progress.
REGISTRY = (audit.ROOT / "docs/story-registry.md").read_text(encoding="utf-8")
STORIES = tuple(key for batch, key in re.findall(
    r"\[Проверено\]\(story-reviews/(\d+)\.md#(g_\w+)\)", REGISTRY
) if int(batch) >= 2)


def written_answers(key, scene_id):
    return [{a["name"] for a in item["actions"] if a["isCorrect"]}
            for scene, data in scenes(key) if scene == scene_id for item in data["items"]
            if item["dialogType"] == "Write"]


class StoryBatches(unittest.TestCase):
    def test_registry_selects_all_batches_after_the_first(self):
        completed = int(re.search(r"Завершено (\d+) из", REGISTRY)[1])
        self.assertEqual(len(STORIES), completed - 5)
        self.assertEqual(len(set(STORIES)), len(STORIES))

    def asset(self, path):
        self.assertTrue(path.startswith("/story/"), path)
        self.assertNotIn("..", path.split("/"))
        self.assertGreater((audit.ROOT / path[1:]).stat().st_size, 0)

    def test_cast_media_and_compatibility(self):
        cards = {c["rUrl"]: c for group in audit.read("module/stories.json")["cats"]
                 for c in group["activities"]}
        for key in STORIES:
            audit.check_story(key)
            module = audit.read("module/" + key + ".json")
            features = set()
            self.asset(cards[key]["img"])
            self.asset(module["startMap"]["image"])
            if module.get("apath"):
                self.asset(module["apath"])
            self.assertEqual(cards[key]["minStoryEngine"], module["minStoryEngine"])
            self.assertEqual(len(module["startMap"]["points"]), len(module["storyChapters"]))
            for chapter in module["storyChapters"]:
                self.asset(chapter["bgimg"])
            for route, data in scenes(key):
                with self.subTest(story=key, scene=route):
                    features.update(data["requiredStoryFeatures"])
                    self.assertLessEqual(data["minStoryEngine"], module["minStoryEngine"])
                    self.asset(data["bg"])
                    cast = {x["id"]: x for x in data["actors"]}
                    self.assertEqual(len(cast), len(data["actors"]))
                    self.assertTrue(cast.keys() <= module["storyTranslations"].keys())
                    for actor in cast.values():
                        self.asset(actor["image"])
                    for item in data["items"]:
                        for field in ("image", "bg"):
                            if item.get(field):
                                self.asset(item[field])
                        if item.get("actor"):
                            self.assertIn(item["actor"], cast)
                        if item.get("actions"):
                            self.assertIn(item["replyActor"], cast)
                        else:
                            self.assertNotIn("replyActor", item)
                        effect = item.get("story", {}).get("audio", {}).get("effect")
                        if effect:
                            self.asset(f"/story/{module['dpath']}/audio/{effect}")
            self.assertEqual(features, set(module["requiredStoryFeatures"]))
            self.assertEqual(features, set(cards[key]["requiredStoryFeatures"]))

    def test_help_and_unassisted_replies(self):
        for key in STORIES:
            modes = set()
            for route, data in scenes(key):
                lines = data["items"]
                for n, item in enumerate(lines):
                    choices = item.get("actions", [])
                    if not choices or not any(a.get("countsAsAnswer", True) for a in choices):
                        continue
                    with self.subTest(story=key, scene=route, line=n):
                        script = item["story"]
                        targets = miss_labels(item)
                        self.assertTrue(targets)
                        retry = lines[n+1:n+1+len(targets)]
                        self.assertEqual({x["story"]["id"] for x in retry}, targets)
                        self.assertTrue(all(not x["actions"] for x in retry))
                        self.assertLess(n+1+len(targets), len(lines))
                        self.assertEqual(script["mistakes"]["hintAfter"], 2)
                        self.assertFalse(script["mistakes"].get("simplifyAfter"))
                        self.assertTrue(script["mistakes"]["hint"])
                        correct = {a["name"] for a in choices if a["isCorrect"]}
                        self.assertTrue(correct)
                        for result in script.get("results", {}).get("words", []):
                            self.assertIn(result["name"], correct)
                            model = next(a for a in choices if a["name"] == result["name"])
                            self.assertEqual(result["translates"], model["translates"])
                        self.assertTrue(all(a["score"] == int(a["isCorrect"]) for a in choices))
                        if item["dialogType"] in {"Write", "Talk"}:
                            modes.add(item["dialogType"].lower())
                            if item["dialogType"] == "Write":
                                self.assertEqual(item["meta"], "sentenceCheck")
                            else:
                                self.assertNotIn("meta", item)
                                self.assertIn(item["replyActor"], {a["id"] for a in data["actors"]})
                            self.assertNotIn("words", script)
                            self.assertGreater(len(correct), 1)
                            self.assertTrue({answer_key(x) for x in correct}.isdisjoint(
                                answer_key(x["name"]) for x in lines[:n+1]))
                        elif "words" in script:
                            modes.add("sentence")
                            self.assertIn(" ".join(script["words"]), correct)
                        else:
                            modes.add("recognition")
                            self.assertTrue(any(not a["isCorrect"] for a in choices))
            expected = {"recognition", "sentence", "write"}
            if key in {"g_the_final_minute", "g_one_seat_to_earth", "g_behind_the_scenes",
                       "g_seven_days_alone", "g_pocket_hello", "g_ink_on_your_cuff",
                       "g_city_of_lies", "g_city_below", "g_customer_support_universe",
                       "g_the_wedding_disaster", "g_hello_egg", "g_leonardos_apprentice",
                       "g_tent_for_two", "g_chalk_lines", "g_two_red_boxes",
                       "g_moon_night_off", "g_last_passenger", "g_department_of_lost_things",
                       "g_interview", "g_wordsmith", "g_my_first_apartment",
                       "g_radio_midnight", "g_table_for_six", "g_high_noon_in_dustwood",
                       "g_after_the_signal", "g_dont_answer_the_door", "g_almost_super",
                       "g_flight_404", "g_the_neighbor_from_hell", "g_the_man_who_never_lied",
                       "g_the_happiness_department", "g_one_stop_for_a_fare", "g_foal_of_the_north_wind",
                       "g_smallest_loaf", "g_lanterns_for_the_moon", "g_jinni_needs_a_signature",
                       "g_why_artists_paint", "g_ten_boots", "g_whose_tail",
                       "g_dragon_lunch", "g_candle_mixup", "g_boat_tickets",
                       "g_stove_on_skates", "g_moving_day", "g_floating_picnic",
                       "g_keep_pedaling", "g_fountain_whale", "g_right_to_forget"}:
                expected.add("talk")  # An authored spoken reply accompanies the writing task.
            self.assertEqual(modes, expected, key)

    def assert_paths(self, key, fork, join, variable, outcomes, required):
        chapters = dict(scenes(key))
        lines = chapters[fork]["items"]
        positions = {l["story"]["id"]: i for i, l in enumerate(lines) if "id" in l.get("story", {})}
        decision, = [l for l in lines if l.get("actions")]
        self.assertEqual({a["story"]["set"][variable] for a in decision["actions"]}, set(outcomes))
        for choice in decision["actions"]:
            self.assertFalse(choice["countsAsAnswer"])
            self.assertEqual(choice["score"], 0)
            state = choice["story"]["set"]
            cursor = choice["story"]["next"]
            path = []
            while cursor:
                self.assertNotIn(cursor, path)
                path.append(cursor)
                cursor = lines[positions[cursor]]["story"].get("next")
            self.assertEqual(path[-1], join)
            self.assertEqual(path[0], state[variable])
            # Only the saved choice should be needed to resolve the later callback.
            callbacks = []
            writes = []
            for name, chapter in chapters.items():
                if name <= fork:
                    continue
                for line in chapter["items"]:
                    condition = line.get("story", {}).get("condition")
                    if condition:
                        self.assertEqual(condition["operator"], "==")
                        if state[condition["variable"]] != condition["value"]:
                            continue
                        callbacks.append(line["name"])
                    if line["dialogType"] == "Write":
                        writes.append(name)
            self.assertEqual(len(callbacks), 1)
            self.assertIn(outcomes[state[variable]], callbacks[0])
            self.assertEqual(writes, required)

    def test_both_paths_return_the_laugh_and_keep_the_two_replies(self):
        self.assert_paths("g_department_of_lost_things", "03-scene", "teacher", "dlLaugh",
                          {"borrow": "teacher", "wait": "jar shut"}, ["07-scene", "08-scene"])

    def test_both_interview_choices_survive_the_trial_period(self):
        self.assert_paths("g_interview", "05-scene", "approved", "ivPlan",
                          {"timers": "timers", "sensors": "sensors"}, ["07-scene"])

    def test_sleeper_has_a_choice_before_helping(self):
        self.assert_paths("g_the_sleeper", "04-scene", "paintbox", "s03Trust",
                          {"log": "log", "latch": "latch"}, ["05-scene"])
        brush, = written_answers("g_the_sleeper", "05-scene")
        self.assertIn("The brush might have fallen out.", brush)
        self.assertNotIn("The brush fell out.", brush)

    def test_batch_07_reports_and_recommendations(self):
        intent, = written_answers("g_we_come_in_peace", "06-scene")
        self.assertIn("They might be thanking the crew.", intent)
        self.assertNotIn("They are thanking the crew.", intent)
        last = dict(scenes("g_one_seat_to_earth"))["06-scene"]
        call, = (r for r in last["items"] if r["dialogType"] == "Talk")
        for reply in call["actions"]:
            self.assertRegex(reply["name"].lower(),
                             r"(longer|(?:five|5) (?:extra minutes|more minutes|minutes more)|costs us (?:five|5) minutes).*"
                             r"\bbut\b.*(safer|less risk|avoid the antenna|won't hit the antenna)")
        field, = written_answers("g_the_generation_ship", "06-scene")
        self.assertIn("According to the report, wheat might grow here.", field)
        self.assertTrue(all("report" in s.lower() and "wheat" in s.lower() for s in field))
        observation, = written_answers("g_the_other_earth", "06-scene")
        self.assertIn("Both cameras recorded the same bright spot.", observation)
        self.assertTrue(all("star" not in s.lower() for s in observation))

    def test_customs_booth_and_dragon_improvisation_survive_until_the_finale(self):
        self.assert_paths("g_ambassador", "04-scene", "terms", "amBooth",
                          {"post": "post office", "fruit": "fruit stand"}, ["07-scene"])
        self.assert_paths("g_behind_the_scenes", "06-scene", "crowd", "bsDragon",
                          {"rematch": "cucumber", "chef": "colander"}, ["07-scene"])

    def test_batch_06_conditions_commands_and_requests(self):
        treaty, = written_answers("g_ambassador", "07-scene")
        self.assertIn("Neither city may change the treaty alone.", treaty)
        self.assertIn("Both cities must approve any changes to the treaty.", treaty)
        buzz, = written_answers("g_last_experiment", "08-scene")
        self.assertTrue(all("orange" in x.lower() and "should" in x.lower() for x in buzz))
        wings, = written_answers("g_behind_the_scenes", "07-scene")
        self.assertTrue(all(all(word in x.lower() for word in ("wings", "flap", "roar")) for x in wings))
        time, = written_answers("g_end_of_time", "06-scene")
        self.assertIn("If we wait, Mom might remember me tomorrow.", time)
        self.assertIn("Mom might remember me tomorrow if we wait.", time)
        seconds, = written_answers("g_table_for_six", "05-scene")
        self.assertIn("Could you get me some more light, please?", seconds)
        self.assertTrue(all("more" in x and "light" in x for x in seconds))

    def test_correction_reaches_readers_on_both_paths(self):
        self.assert_paths("g_daily_truth", "04-scene", "check", "dtHelp",
                          {"club": "every door", "paper": "school paper"}, ["07-scene"])
        titles, = written_answers("g_daily_truth", "07-scene")
        self.assertIn("Library Open During Construction", titles)
        self.assertTrue(all({"library", "construction"} <= set(t.lower().split()) for t in titles))
        self.assertTrue(all({"open", "hours", "access"} & set(t.lower().split()) for t in titles))
        self.assertIn("Library Hours Unchanged During Construction", titles)

    def test_batch_05_replies_keep_the_evidence_and_the_signal(self):
        nest, = written_answers("g_day_100", "06-scene")
        self.assertTrue(all("nest" in s.lower() and "tractor" in s.lower() for s in nest))
        chicks, = written_answers("g_day_100", "07-scene")
        self.assertIn("There might be chicks in the nest.", chicks)
        self.assertNotIn("There are chicks in the nest.", chicks)
        scratch, = written_answers("g_my_first_apartment", "07-scene")
        self.assertTrue(all("hallway" in s.lower() and "floor" in s.lower() for s in scratch))
        cue, = written_answers("g_radio_midnight", "07-scene")
        for line in cue:
            self.assertRegex(line.lower(), r"\b(three|3)\b")
            self.assertRegex(line.lower(), r"\b(twice|two|2)\b")
        quote, = written_answers("g_undercover", "08-scene")
        self.assertTrue(all("quote" in s.lower() and "chicks" in s and s.endswith("?") for s in quote))

    def test_contact_name_returns_over_coffee(self):
        self.assert_paths("g_a_date_with_a_stranger", "03-scene", "wave", "s20Contact",
                          {"chair": "Chair Thief", "client": "toughest client"}, ["05-scene"])
        invitations, = written_answers("g_a_date_with_a_stranger", "05-scene")
        self.assertIn("Coffee tomorrow?", invitations)
        for text in invitations:
            self.assertIn("coffee", text.lower())
            self.assertIn("tomorrow", text.lower())

    def test_batch_10_transfer_replies(self):
        guess, = written_answers("g_dont_answer_the_door", "05-scene")
        for text in guess:
            for word in ("Ben", "green", "cap", "might", "wearing"):
                self.assertIn(word, text)
        attack = dict(scenes("g_the_final_minute"))["05-scene"]
        call, = (row for row in attack["items"] if row["dialogType"] == "Talk")
        team = {a["name"] for a in call["actions"] if a["isCorrect"]}
        self.assertIn("Shoot! You can do it!", team)
        self.assertIn("You can do it! Shoot!", team)
        for text in team:
            self.assertRegex(text.lower(), r"\b(shoot|take the shot|take it)\b")
            self.assertRegex(text.lower(), r"\b(can|trust|believe|got this|come on)\b")
        memory, = written_answers("g_dads_old_car", "05-scene")
        self.assertIn("I remember losing my shoe in the creek.", memory)
        for text in memory:
            self.assertRegex(text, r"remember.*(shoe|sneaker).*(creek|stream)")
        empathy, = written_answers("g_dads_old_car", "06-scene")
        self.assertIn("I understand why it's hard to say goodbye.", empathy)
        self.assertIn("I can see why saying goodbye is hard for you.", empathy)
        for text in empathy:
            self.assertIn("why", text)
            self.assertIn("hard", text)
            self.assertIn("goodbye", text)
        distress, = written_answers("g_seven_days_alone", "04-scene")
        for text in distress:
            self.assertIn("above Twin Lakes", text)
            self.assertIn("help", text.lower())
        self.assertEqual(len(distress), len({answer_key(text) for text in distress}))

    def test_confession_changes_title_without_skipping_the_tour(self):
        self.assert_paths("g_the_honest_thieves", "03-scene", "curator", "s16Confession",
                          {"nell": "The Loan That Never Was", "wes": "I'm the Thief"}, ["06-scene"])
        tour, = written_answers("g_the_honest_thieves", "06-scene")
        for text in tour:
            self.assertRegex(text.lower(), r"first.*then.*tell")
            self.assertRegex(text.lower(), r"(welcome|greet).*then")

    def test_batch_09_transfer_replies(self):
        warning, = written_answers("g_one_day_in_pompeii", "05-scene")
        for text in warning:
            self.assertRegex(text.lower(), r"roof (?:could|might|may).*let('s| us).*here")
        report, = written_answers("g_the_empty_tomb", "06-scene")
        for text in report:
            self.assertRegex(text, r"(?:(?:may|might|could) have|(?:might|could)['’]ve) .*memorial")
            self.assertNotIn("tomb", text)
        course, = written_answers("g_below_zero", "06-scene")
        for text in course:
            self.assertRegex(text.lower(), r"street.*hover.*(above|over).*school")
        clarify, = written_answers("g_the_wrong_agent", "06-scene")
        self.assertIn("Do you mean the intelligence service?", clarify)
        self.assertTrue(all("intelligence service" in text and text.endswith("?")
                            for text in clarify))

    def test_batch_08_agreements_and_requests(self):
        case, = written_answers("g_customer_support_universe", "06-scene")
        self.assertIn("Would you mind reopening my case?", case)
        self.assertTrue(all("reopen" in t.lower() for t in case))
        schedule, = written_answers("g_high_noon_in_dustwood", "06-scene")
        for text in schedule:
            self.assertLess(text.lower().index("this week"), text.lower().index("next week"))
            self.assertNotIn("check", text.lower())
        contract, = written_answers("g_the_pirates_contract", "05-scene")
        self.assertIn("Provided you take the wheel, I'll row.", contract)
        self.assertTrue(all("provided" in t.lower() and "you be at" not in t for t in contract))
        live, = written_answers("g_after_the_signal", "06-scene")
        self.assertIn("Are we live?", live)
        self.assertTrue(all("live" in t and t.endswith("?") for t in live))
        revoke, = written_answers("g_identity_for_sale", "05-scene")
        self.assertIn("I withdraw my consent to be recorded.", revoke)
        self.assertIn("I withdraw my consent to being recorded.", revoke)
        for text in revoke:
            self.assertIn("withdraw", text)
            self.assertIn("consent", text)
            self.assertIn("record", text)
            self.assertNotIn("going to withdraw", text)

    def test_batch_04_replies_resolve_the_scene(self):
        wishes, = written_answers("g_wordsmith", "06-scene")
        self.assertTrue(all("sorry" in t.lower() and "wages" in t for t in wishes))
        guard, = written_answers("g_mirror_republic", "06-scene")
        self.assertIn("You don't have to wait until noon.", guard)
        self.assertTrue(all(".." not in t and "you" in t.lower() for t in guard))
        cue, = written_answers("g_second_adam", "07-scene")
        self.assertTrue(all("nod" in t and "when" in t.lower() and t.endswith("?") for t in cue))
        repair, = written_answers("g_city_below", "07-scene")
        self.assertTrue(all("we should" in t.lower() and "open" not in t for t in repair))
        loan, = written_answers("g_borrowed_lives", "07-scene")
        self.assertTrue(all("provided" in t.lower() and ("tomorrow" in t or "in the morning" in t)
                            for t in loan))

    def test_claims_and_concessions(self):
        broadcast, = written_answers("g_last_juror", "06-scene")
        self.assertIn("Could the broadcast have been recorded earlier?", broadcast)
        self.assertNotIn("Was it recorded?", broadcast)
        pledge, = written_answers("g_city_of_lies", "07-scene")
        for line in pledge:
            self.assertRegex(line.lower(), r"repair|(?:fix|rebuil).*bridge|bridge to be (?:fixed|rebuilt)")
        offer, = written_answers("g_parallel_worlds", "07-scene")
        self.assertTrue(all("rose" in s.lower() and "tree" in s.lower() for s in offer))
        observed, predicted = written_answers("g_silent_planet", "07-scene")
        self.assertTrue(all("branches" in s.lower() for s in observed))
        self.assertTrue(all("arch" in s.lower() for s in predicted))

    def test_answers_carry_the_new_information(self):
        landing, = written_answers("g_impossible_journey", "11-scene")
        self.assertIn("I'm getting used to landing on both feet.", landing)
        invite, = written_answers("g_last_passenger", "08-scene")
        self.assertIn("Will you walk back here with me tomorrow?", invite)
        self.assertIn("Would you walk back to the bridge with me tomorrow?", invite)
        self.assertIn("Can we walk to the bridge together tomorrow?", invite)
        self.assertTrue(all("tomorrow" in a.lower() and
                            any(place in a.lower() for place in ("here", "back", "bridge"))
                            for a in invite))
        flock, = written_answers("g_department_of_lost_things", "07-scene")
        self.assertTrue(all("duck" in a for a in flock))
        guess, = written_answers("g_memory_thief", "06-scene")
        self.assertIn("You might have been sitting behind me.", guess)
        self.assertFalse(any("must have" in a for a in guess))
        charge, time = written_answers("g_mission_mars", "07-scene")
        self.assertTrue(all("battery" in a.lower() for a in charge))
        self.assertTrue(all("five" in a.lower() or "5" in a for a in time))
        self.assertFalse(any("15" in a for a in time))

    def test_costumes_objections_and_gate_numbers(self):
        repairs, = written_answers("g_almost_super", "06-scene")
        self.assertTrue(all("can" in x and "sew" in x and "fix" in x for x in repairs))
        counter, = written_answers("g_the_trial_of_humanity", "05-scene")
        self.assertIn("Granted, they own the hotels, but they don't own the beach.", counter)
        self.assertTrue(all("hotels" in x and "beach" in x for x in counter))
        gates, = written_answers("g_flight_404", "05-scene")
        self.assertIn("Where's Gate Twelve?", gates)
        self.assertIn("How do I get to Gate 12?", gates)
        self.assertTrue(all("Gate" in x and "404" not in x for x in gates))

    def test_the_last_knock_and_the_sleeping_sitter(self):
        symptoms, = written_answers("g_doctor_i_feel_strange", "05-scene")
        self.assertIn("My hands shake before every show.", symptoms)
        self.assertIn("No, my hands tremble before each show.", symptoms)
        stage = dict(scenes("g_doctor_i_feel_strange"))["06-scene"]
        self.assertEqual(stage["items"][-2]["story"]["audio"]["effect"], "two.mp3")
        orders, = written_answers("g_the_accidental_babysitter", "05-scene")
        for order in orders:
            self.assertRegex(order.lower(), r"dry .*tuck .* in")
        last = dict(scenes("g_the_accidental_babysitter"))["06-scene"]
        self.assertFalse(last["bg"].endswith("06.webp"))
        reveal, = [x for x in last["items"] if x.get("bg", "").endswith("06.webp")]
        self.assertIn("snores", reveal["name"])

    def test_rescheduling_announcements_and_expected_profit(self):
        move, = written_answers("g_my_boss_is_a_robot", "05-scene")
        notes, = written_answers("g_my_boss_is_a_robot", "06-scene")
        self.assertIn("Could we move the meeting to six?", move)
        self.assertIn("Can you move the meeting to 6?", move)
        self.assertNotIn("Could we move the meeting to five?", move)
        self.assertTrue(all("until Wednesday" in a and "notes" in a for a in notes))
        wedding, = written_answers("g_the_wedding_disaster", "05-scene")
        self.assertTrue(all("here" in a and "wave" in a.lower() and "hear" in a for a in wedding))
        self.assertIn("We're getting married here. Wave if you can hear me!", wedding)
        self.assertIn("We're getting married right here. Wave if you can hear us!", wedding)
        profit, = written_answers("g_startup_in_trouble", "06-scene")
        self.assertTrue(all("profit" in a and ("$190" in a or "190 dollars" in a or "ninety dollars" in a) for a in profit))
        self.assertIn("We expect to make a profit of $190.", profit)
        self.assertNotIn("Our profit will be $200.", profit)
        ride, = written_answers("g_the_great_british_mix_up", "06-scene")
        for question in ride:
            self.assertTrue(question.endswith("?"))
            self.assertRegex(question.lower(), r"\b(home|my place|my house)\b")
            self.assertRegex(question.lower(), r"\b(ride|drive|driving|take|taking|car|drop|dropping)\b")
        self.assertIn("Are you offering to drive me home?", ride)
        self.assertNotIn("Do you mean an elevator?", ride)
        self.assertIn("Are you offering me a ride home?", ride)

    def test_apology_depends_on_the_unresolved_complaint(self):
        story = dict(scenes("g_the_neighbor_from_hell"))
        fork = story["03-scene"]["items"]
        choice, = (item for item in fork if item.get("actions"))
        labels = {item["story"]["id"]: item for item in fork if "id" in item.get("story", {})}
        self.assertEqual({act["story"]["next"] for act in choice["actions"]}, {"calls", "broom"})
        for act in choice["actions"]:
            self.assertEqual(act["score"], 0)
            self.assertFalse(act["countsAsAnswer"])
            state = act["story"]["set"]
            branch = state["s32Promise"]
            self.assertEqual(act["story"]["next"], branch)
            self.assertEqual(labels[branch]["story"]["next"], "yarn")
            self.assertIn("yarn", labels)
            visible = []
            for line in story["06-scene"]["items"]:
                cond = line.get("story", {}).get("condition")
                if cond:
                    self.assertEqual(cond["operator"], "==")
                    if state[cond["variable"]] != cond["value"]:
                        continue
                visible.append(line)
            answer, = (item for item in visible if item["dialogType"] == "Write")
            self.assertEqual(visible[visible.index(answer) + 1]["story"]["id"], answer["story"]["onMiss"])
            topic, ending = ("ceiling", "breakfast") if branch == "calls" else ("midnight", "broom")
            self.assertTrue(all(topic in a["name"] for a in answer["actions"]))
            self.assertIn(ending, visible[-1]["name"])
        request, = (r for r in story["05-scene"]["items"] if r["dialogType"] == "Talk")
        dryer = [a["name"] for a in request["actions"]]
        self.assertTrue(dryer)
        self.assertTrue(all(a.startswith("Could you") and "dryer" in a for a in dryer))

    def test_privacy_family_evidence_and_umbrella(self):
        number, = written_answers("g_the_art_of_saying_no", "05-scene")
        self.assertIn("I'd rather you didn't give her my number.", number)
        self.assertIn("I'd rather you not give my number to her.", number)
        self.assertTrue(all("n't" in s or " not " in s for s in number))
        family, = written_answers("g_the_last_human", "05-scene")
        self.assertIn("If that's my daughter, the girl might be my granddaughter.", family)
        self.assertIn("The child might be my granddaughter if that woman is my daughter.", family)
        self.assertTrue(all("might" in s and "if " in s.lower() for s in family))
        shelter, = written_answers("g_the_museum_of_humans", "06-scene")
        self.assertIn("It might have been used to keep people dry.", shelter)
        self.assertIn("People might have used it to stay dry.", shelter)
        rain = dict(scenes("g_the_museum_of_humans"))["05-scene"]
        self.assertFalse(rain["bg"].endswith("05.webp"))
        reveal, = [l for l in rain["items"] if l.get("bg", "").endswith("05.webp")]
        self.assertIn("opens up", reveal["name"])

    def test_the_landing_and_the_complaints_box(self):
        warning, = written_answers("g_the_man_who_never_lied", "05-scene")
        self.assertIn("Landing here might be a little risky.", warning)
        self.assertTrue(all("a little" in s and "landing" in s.lower() for s in warning))
        argument, offer = written_answers("g_the_happiness_department", "06-scene")
        self.assertIn("Fewer complaints don't necessarily mean people are happier.", argument)
        self.assertTrue(all("necessarily" in s and "happier" in s for s in argument))
        self.assertIn("If you'd like to talk, I'm here to listen.", offer)
        self.assertTrue(all("if " in s.lower() and "listen" in s for s in offer))
        tea = dict(scenes("g_the_happiness_department"))
        self.assertEqual(tea["03-scene"]["items"][-1]["name"], tea["06-scene"]["items"][-1]["name"])
        self.assertFalse(any(l.get("actions") for l in tea["05-scene"]["items"]))

    def test_sharing_a_boat_and_localizing_an_object(self):
        ferry, = written_answers("g_the_universe_is_hiring", "05-scene")
        self.assertIn("If we let them decide, they might share the boat.", ferry)
        self.assertIn("They might share it if they could choose.", ferry)
        self.assertTrue(all("if " in s.lower() and "might share" in s for s in ferry))
        handle, = written_answers("g_umbrella_under_the_bed", "04-scene")
        self.assertIn("Under the bed, next to the box.", handle)
        self.assertIn("It's beside the box, under the bed.", handle)
        self.assertTrue(all("under" in s.lower() and "box" in s and "bed" in s for s in handle))
        stops, = written_answers("g_one_stop_for_a_fare", "05-scene")
        self.assertIn("Past the bakery, before the bridge.", stops)
        self.assertIn("Could you let me off just past the bakery, before the bridge?", stops)
        self.assertTrue(all("past the bakery" in s.lower() and "before the bridge" in s.lower()
                            for s in stops))

    def test_fork_in_the_river_and_puppet_reveal(self):
        path, = written_answers("g_dragon_in_the_margins", "05-scene")
        self.assertIn("Follow the blue line to the fork and stop.", path)
        self.assertTrue(all("blue" in s and "stop" in s.lower() for s in path))
        old, = written_answers("g_key_in_the_wooden_fish", "04-scene")
        self.assertIn("Where did the door use to be before you moved it?", old)
        self.assertTrue(all("did " in s and "door use to" in s for s in old))
        show = dict(scenes("g_key_in_the_wooden_fish"))["06-scene"]
        self.assertTrue(show["bg"].endswith("01.webp"))
        change, = [x for x in show["items"] if x.get("bg", "").endswith("06.webp")]
        self.assertIn("Leaf bows", change["name"])

    def test_illustrated_stories_keep_their_own_art_and_music(self):
        cards = {c["rUrl"]: c for group in audit.read("module/stories.json")["cats"]
                 for c in group["activities"]}
        for key in ("g_umbrella_under_the_bed", "g_one_stop_for_a_fare",
                    "g_dragon_in_the_margins", "g_key_in_the_wooden_fish"):
            module = audit.read("module/" + key + ".json")
            prefix = f"/story/{module['dpath']}/"
            self.assertTrue(module["apath"].startswith(prefix + "mus/"))
            self.assertEqual(module["artStyle"], cards[key]["artStyle"])
            self.assertEqual(cards[key]["img"], prefix + "ico.webp")
            map_file = "map/v1/map.webp" if key == "g_one_stop_for_a_fare" else "map.webp"
            self.assertEqual(module["startMap"]["image"], prefix + map_file)
            self.assertTrue((audit.ROOT / prefix[1:] / "map.webp").is_file())
            for scene, data in scenes(key):
                self.assertTrue(data["bg"].startswith(prefix))
                self.assertTrue(all(a["image"].startswith(prefix) for a in data["actors"]))

    def test_the_mile_and_the_limit_of_the_agreement(self):
        warning, = written_answers("g_foal_of_the_north_wind", "04-scene")
        self.assertIn("If you guess again, we'll have to walk another mile.", warning)
        self.assertIn("We will have to walk one more mile if you guess again.", warning)
        self.assertTrue(all("guess" in s and "mile" in s and "if " in s.lower() for s in warning))
        mare = dict(scenes("g_foal_of_the_north_wind"))["05-scene"]
        self.assertEqual(mare["items"][0]["story"]["audio"]["effect"], "call.mp3")
        self.assertIn("two short", mare["items"][0]["name"])
        terms, = written_answers("g_shadow_with_a_day_job", "05-scene")
        self.assertIn("She never agreed to give you her arm.", terms)
        self.assertTrue(all(re.match(r"She (?:never agreed|didn't agree|did not agree|never promised|didn't promise|did not promise) to give\b", s)
                            and "arm" in s for s in terms))

    def test_offers_waiting_and_priorities(self):
        lid, = written_answers("g_smallest_loaf", "05-scene")
        self.assertIn("Would you like to close the lid yourself?", lid)
        self.assertTrue(all(("close" in s or "shut" in s or re.search(r"put the (?:basket )?lid (?:back )?on\b", s))
                            and "lid" in s and s.endswith("?") for s in lid))
        chapter = dict(scenes("g_slowest_boat"))["04-scene"]
        stop, = written_answers("g_slowest_boat", "04-scene")
        self.assertIn("Wait. Let them pass first.", stop)
        self.assertIn("Please wait and let the kids pass.", stop)
        self.assertTrue(chapter["bg"].endswith("03.webp"))
        action, = [i for i, x in enumerate(chapter["items"]) if x.get("bg", "").endswith("04.webp")]
        self.assertEqual(chapter["items"][action - 2]["dialogType"], "Write")
        time, = written_answers("g_bench_in_yazd", "04-scene")
        self.assertIn("Let's wait until the sun reaches the wall.", time)
        self.assertIn("Can we wait here until the sun touches the wall?", time)
        self.assertIn("We can wait till the sun reaches the wall.", time)
        self.assertTrue(all(re.search(r"\b(?:until|till) the sun\b", s) and "wall" in s for s in time))

    def test_new_story_resume_addresses_and_unassisted_prompts(self):
        cards = {c["rUrl"]: c for group in audit.read("module/stories.json")["cats"]
                 for c in group["activities"]}
        directories = set()
        for key in STORIES:
            module = audit.read(f"module/{key}.json")
            directory = module["dpath"]
            if not re.fullmatch("s[0-9]+", directory) or int(directory[1:]) < 49:
                continue
            with self.subTest(story=key):
                self.assertNotIn(directory, directories)
                directories.add(directory)
                routes = list(scenes(key))
                self.assertEqual(len(dict(routes)), len(routes))
                self.assertEqual(module["startMap"]["name"], directory)
                self.assertEqual(module["translates"], cards[key]["translates"])
                for j, (route, scene) in enumerate(routes):
                    point = module["startMap"]["points"][j]
                    self.assertEqual(int(point["name"]), j)
                    self.assertIn("resume", scene["requiredStoryFeatures"])
                    self.assertEqual(scene["translations"], point["translates"])
                    self.assertEqual(scene["translations"], module["storyChapters"][j]["translates"])
                    labels = [i["story"]["id"] for i in scene["items"] if i.get("story", {}).get("id")]
                    self.assertEqual(len(set(labels)), len(labels))
                    for item in scene["items"]:
                        if item["dialogType"] == "Write":
                            self.assertNotRegex(item["name"], r"\bUse (the words |\w+ and )")
                            self.assertNotIn("words", item["story"])
                            self.assertFalse(item["story"]["mistakes"]["penalty"])

    def test_shared_border_and_silent_wake_up(self):
        key = "g_a_strip_of_indigo"
        cloth = dict(scenes(key))["04-scene"]
        puzzle, = (r["story"]["puzzle"] for r in cloth["items"] if "puzzle" in r.get("story", {}))
        self.assertEqual(puzzle["kind"], "jigsaw")
        self.assertEqual((puzzle["width"], puzzle["height"]), (3, 1))
        self.asset(puzzle["image"])
        owners, = written_answers(key, "05-scene")
        self.assertIn("It belongs to all three families.", owners)
        self.assertTrue(all("three" in answer for answer in owners))
        key = "g_a_bell_for_one"
        answers, = written_answers(key, "04-scene")
        self.assertIn("Tie the string to his wrist so that he can feel it.", answers)
        self.assertIn("Loop it around his wrist so he can feel a tug.", answers)
        self.assertTrue(all("feel" in a and "wrist" in a for a in answers))
        effects = [line["story"]["audio"]["effect"] for _, scene in scenes(key)
                   for line in scene["items"] if line.get("story", {}).get("audio", {}).get("effect")]
        self.assertEqual(effects, ["large.mp3", "tiny.mp3", "taps.mp3"])
        dawn = dict(scenes(key))["06-scene"]
        self.assertTrue(dawn["bg"].endswith("05.webp"))
        self.assertTrue(dawn["items"][3]["bg"].endswith("06.webp"))

    def test_workshop_registration_and_new_customer(self):
        key = "g_room_for_one_name"
        request, = written_answers(key, "04-scene")
        self.assertIn("Could we register as a workshop?", request)
        self.assertIn("May we enter under our business name?", request)
        mark, = written_answers(key, "06-scene")
        self.assertIn("The third mark was left by the cat.", mark)
        self.assertIn("The cat signed it.", mark)
        self.assertTrue(all("cat" in reply for reply in mark))

    def test_door_landmark_and_crispy_bottom(self):
        key = "g_lanterns_for_the_moon"
        cord, = written_answers(key, "05-scene")
        self.assertIn("The yellow one, just above the door!", cord)
        self.assertIn("It's the yellow string over the door!", cord)
        self.assertTrue(all("yellow" in s and "door" in s and "blue" not in s for s in cord))
        landing = dict(scenes(key))["05-scene"]["items"]
        when, = [i for i, line in enumerate(landing) if line["dialogType"] == "Write"]
        self.assertEqual(landing[when + 2]["story"]["audio"]["effect"], "landing.mp3")
        key = "g_carp_that_turned_back"
        dinner, = written_answers(key, "04-scene")
        self.assertIn("No, just the bottom. Grandpa likes it crispy.", dinner)
        self.assertIn("Only the rice at the bottom. My grandpa likes it crunchy.", dinner)
        self.assertTrue(all("bottom" in s and "grandpa" in s.lower() for s in dinner))
        meal = dict(scenes(key))["05-scene"]["items"]
        self.assertEqual(meal[1]["story"]["audio"]["effect"], "crisp.mp3")
        self.assertIn("Crunch", meal[1]["name"])

    def test_fruit_order_and_landing_sequence(self):
        order, = written_answers("g_bird_that_paid_too_much", "04-scene")
        self.assertIn("That's enough. Could you carry some fruit over the gate instead?", order)
        self.assertIn("No more gold, please. Could you carry the fruit over the gate?", order)
        self.assertTrue(all("gate" in s for s in order))
        key = "g_rocs_first_landing"
        lower, = written_answers(key, "04-scene")
        self.assertIn("Lower the boat until it floats. Then let go.", lower)
        self.assertIn("Lower the boat into the water, then open your claws.", lower)
        self.assertNotIn("Lower the boat first. Then let go.", lower)
        self.assertNotIn("Let go of the boat first, then lower it.", lower)
        self.assertIn("Set the boat down on the water and then let go.", lower)
        self.assertTrue(all(re.search(r"(lower|set|put|bring).+(let go|release|open your claws)", s.lower())
                            and ("water" in s.lower() or "float" in s.lower())
                            for s in lower))
        landing = dict(scenes(key))["04-scene"]["items"]
        task, = [i for i, item in enumerate(landing) if item["dialogType"] == "Write"]
        self.assertEqual(landing[task + 2]["story"]["audio"]["effect"], "splash.mp3")
        last = dict(scenes(key))["06-scene"]
        self.assertTrue(last["bg"].endswith("05.webp"))
        self.assertTrue(last["items"][-2]["bg"].endswith("06.webp"))

    def test_receipt_changes_the_speaker_and_recipient(self):
        key = "g_jinni_needs_a_signature"
        speakers = [x["replyActor"] for _, chapter in scenes(key) for x in chapter["items"]
                    if x["dialogType"] in {"Talk", "Write"}]
        self.assertEqual(speakers, ["Jinni", "Yusuf"])
        ask, = (r for r in dict(scenes(key))["04-scene"]["items"] if r["dialogType"] == "Talk")
        question = [a["name"] for a in ask["actions"]]
        self.assertIn("Whose signature do I need?", question)
        self.assertIn("Who should sign for the package?", question)
        recipient, = written_answers(key, "05-scene")
        self.assertIn("Amal's. She brought the ferry in.", recipient)
        self.assertTrue(all("Amal" in answer and "Yusuf" not in answer for answer in recipient))
        receipt = dict(scenes(key))["05-scene"]["items"]
        self.assertIn("day of delivery", receipt[2]["name"])

    def test_hidden_boats_and_donkeys_reply(self):
        key = "g_pearl_for_baba_darya"
        trail, = written_answers(key, "05-scene")
        self.assertIn("They might be following our light. Hold it higher.", trail)
        self.assertIn("Maybe they're following us. Hold the pearl up.", trail)
        self.assertTrue(all("must" not in line for line in trail))
        fog = dict(scenes(key))["05-scene"]
        self.assertTrue(fog["bg"].endswith("/fog.webp"))
        reveal, = [i for i, line in enumerate(fog["items"]) if line.get("bg", "").endswith("05.webp")]
        self.assertEqual(fog["items"][reveal - 3]["dialogType"], "Write")
        key = "g_ask_the_donkey"
        asks, = written_answers(key, "04-scene")
        self.assertIn("Who are you waiting for?", asks)
        self.assertTrue(all("who" in answer.lower() for answer in asks))
        knock = dict(scenes(key))["05-scene"]["items"][0]
        self.assertIn("twice", knock["name"])
        self.assertEqual(knock["story"]["audio"]["effect"], "hoof.mp3")

    def test_ring_and_wedding_speech(self):
        key = "g_last_word_in_marrakesh"
        ring = dict(scenes(key))["05-scene"]["items"]
        self.assertTrue(ring[1]["bg"].endswith("/05.webp"))
        self.assertEqual(ring[3]["replyActor"], "Amira")
        words, = written_answers(key, "05-scene")
        self.assertIn("He said it was my turn.", words)
        self.assertIn("He said I'd be next.", words)
        self.assertTrue(all("you" not in s.lower() for s in words))
        key = "g_wedding_in_two_voices"
        wedding = dict(scenes(key))
        self.assertEqual(wedding["03-scene"]["items"][-2]["story"]["audio"]["effect"], "tray.mp3")
        self.assertEqual(wedding["06-scene"]["items"][-3]["story"]["audio"]["effect"], "tap.mp3")
        repair, = written_answers(key, "05-scene")
        self.assertIn("He said go first. Do you think he meant the first dance?", repair)
        self.assertTrue(all("go first" in s.lower() and s.endswith("?") for s in repair))

    def test_gallery_orders_the_clues_before_the_reveals(self):
        key = "g_why_artists_paint"
        chapters = dict(scenes(key))
        self.assertEqual(len(chapters), 8)
        track = chapters["04-scene"]
        self.assertTrue(track["bg"].endswith("02.webp"))
        self.assertEqual(track["items"][2]["replyActor"], "Lina")
        self.assertEqual(track["items"][2]["dialogType"], "Talk")
        self.assertTrue(track["items"][5]["bg"].endswith("04.webp"))
        old = chapters["06-scene"]
        self.assertTrue(old["bg"].endswith("06.webp"))
        self.assertEqual(old["items"][5]["replyActor"], "Guard")
        answers, = written_answers(key, "06-scene")
        self.assertTrue(all("left" in s.lower() and re.search(r"\b(water|waves|sea)\b", s.lower())
                            for s in answers))
        self.assertIn("Restore the light on the left because it's the only one reflected in the water.", answers)
        end = chapters["08-scene"]
        self.assertTrue(end["bg"].endswith("mural.webp"))
        self.assertTrue(end["items"][-1]["bg"].endswith("08.webp"))

    def test_greeting_and_paint_are_used_again_with_a_new_partner(self):
        key = "g_hello_egg"
        chapters = dict(scenes(key))
        for ch in ("01-scene", "02-scene"):
            self.assertEqual({a["id"] for a in chapters[ch]["actors"]}, {"Egg", "Mia"})
        call, = (r for r in chapters["04-scene"]["items"] if r["dialogType"] == "Talk")
        names = [a["name"] for a in call["actions"] if a["isCorrect"]]
        self.assertIn("Hi, Pip!", names)
        self.assertTrue(all("Pip" in s for s in names))
        meet, = written_answers(key, "05-scene")
        self.assertIn("What's your name?", meet)
        self.assertTrue(all("Bea" not in s for s in meet))
        key = "g_green_sun"
        colors, = written_answers(key, "05-scene")
        self.assertTrue(all("yellow" in s.lower() and "please" in s.lower() for s in colors))
        self.assertIn("Could I have some yellow paint, please?", colors)
        last = dict(scenes(key))["06-scene"]
        self.assertTrue(last["bg"].endswith("05.webp"))
        self.assertTrue(last["items"][3]["bg"].endswith("06.webp"))

    def test_boot_count_and_ticket_window(self):
        key = "g_ten_boots"
        boots = dict(scenes(key))
        self.assertTrue(boots["01-scene"]["items"][3]["bg"].endswith("/07.webp"))
        self.assertNotEqual(boots["02-scene"]["items"][-1]["story"]["audio"]["effect"],
                            boots["03-scene"]["items"][0]["story"]["audio"]["effect"])
        count, = written_answers(key, "05-scene")
        self.assertIn("Ten.", count)
        self.assertTrue(all("ten" in s.lower() for s in count))
        self.assertTrue(boots["06-scene"]["bg"].endswith("/05.webp"))
        self.assertTrue(boots["06-scene"]["items"][1]["bg"].endswith("/06.webp"))
        door, = written_answers("g_door_for_dot", "05-scene")
        self.assertIn("A big square, please!", door)
        self.assertIn("Big square!", door)
        self.assertTrue(all("square" in s.lower() and re.search("big|large", s.lower()) for s in door))

    def test_tails_and_noses(self):
        curtain = dict(scenes("g_whose_tail"))["04-scene"]["items"]
        task, = (r for r in curtain if r["dialogType"] == "Talk")
        family = [a["name"] for a in task["actions"]]
        self.assertIn("Your sister!", family)
        self.assertTrue(all("your" in s.lower() and "sis" in s.lower() for s in family))
        key = "g_two_noses"
        robot = dict(scenes(key))
        for n in range(1, 6):
            self.assertNotIn("Zip", {x["actor"] for x in robot[f"{n:02}-scene"]["items"]})
        found, = written_answers(key, "05-scene")
        self.assertIn("Mouth!", found)
        self.assertTrue(all("mouth" in s.lower() for s in found))
        beginning = robot["01-scene"]["items"]
        end = robot["06-scene"]["items"]
        self.assertNotEqual(beginning[1]["story"]["audio"]["effect"], beginning[2]["story"]["audio"]["effect"])
        self.assertEqual(beginning[2]["story"]["audio"]["effect"], end[-2]["story"]["audio"]["effect"])

    def test_dragon_changes_roles_before_the_apples_are_baked(self):
        key = "g_dragon_lunch"
        cast = [x["replyActor"] for _, chapter in scenes(key) for x in chapter["items"] if x["actions"]]
        self.assertEqual(cast, ["Dragon", "Nora", "Nora", "Dragon"])
        invite, = (r for r in dict(scenes(key))["05-scene"]["items"] if r["dialogType"] == "Talk")
        offer = [a["name"] for a in invite["actions"]]
        preference, = written_answers(key, "06-scene")
        self.assertIn("Apples?", offer)
        self.assertIn("I like apples.", preference)
        self.assertTrue(all("apple" in s.lower() and len(s.split()) >= 3 for s in preference))
        end = dict(scenes(key))["06-scene"]
        self.assertTrue(end["bg"].endswith("05.webp"))
        self.assertTrue(end["items"][3]["bg"].endswith("06.webp"))
        self.assertEqual(end["items"][3]["story"]["audio"]["effect"], "puff.mp3")

    def test_two_meows_and_two_sevens(self):
        key = "g_meowing_shoe"
        chapter = dict(scenes(key))["04-scene"]
        self.assertEqual([x["story"]["audio"]["effect"] for x in chapter["items"]
                          if x.get("story", {}).get("audio", {}).get("effect")], ["toy.mp3", "cat.mp3"])
        place, = written_answers(key, "05-scene")
        self.assertIn("On the bookcase!", place)
        self.assertTrue(all(("shelf" in answer.lower() or "bookcase" in answer.lower() or "the books" in answer.lower())
                            and "on " in answer.lower() for answer in place))
        self.assertIn("He's on the top shelf!", place)
        self.assertIn("Dad, he's on the top shelf!", place)
        self.assertNotIn("Dad, he's under the shelf!", place)
        key = "g_two_sevens"
        way, = written_answers(key, "05-scene")
        self.assertIn("How do I get backstage?", way)
        self.assertIn("Which way do I go?", way)
        last = dict(scenes(key))["06-scene"]
        self.assertTrue(last["bg"].endswith("/05.webp"))
        self.assertEqual(last["items"][1]["story"]["search"]["targets"], ["drum"])
        self.assertTrue(last["items"][6]["bg"].endswith("/06.webp"))

    def test_asking_for_a_dog_or_a_bucket(self):
        key = "g_milos_sock"
        question, = written_answers(key, "04-scene")
        self.assertTrue(all("sock" in s and "collar" not in s for s in question))
        self.assertIn("Have you seen a dog carrying a sock?", question)
        self.assertIn("Did you see a white dog with a red sock in his mouth?", question)
        card, = [c for group in audit.read("module/stories.json")["cats"]
                 for c in group["activities"] if c["rUrl"] == key]
        module = audit.read("module/" + key + ".json")
        self.assertEqual(card["description"], module["description"])
        self.assertNotIn(card["description"], question)
        self.assertEqual(card["translates"], module["translates"])
        key = "g_grandpas_beach"
        ask, = written_answers(key, "04-scene")
        self.assertTrue(all("bucket" in s.lower() or "pail" in s.lower() for s in ask))
        self.assertIn("My bucket, please.", ask)
        self.assertIn("Could you bring me the red bucket, please?", ask)
        tower = dict(scenes(key))["05-scene"]
        self.assertTrue(tower["bg"].endswith("/04.webp"))
        self.assertTrue(tower["items"][2]["bg"].endswith("/05.webp"))

    def test_the_scarf_changes_the_conversation_but_both_paths_require_comfort(self):
        key = "g_scared_of_people"
        chapters = dict(scenes(key))
        third = chapters["03-scene"]["items"]
        self.assertEqual(third[3]["story"]["words"], ["Can", "I", "open", "the", "door?"])
        self.assertEqual(third[8]["replyActor"], "Mia")
        for action, path, line in zip(third[8]["actions"], ((9, 10), (11, 12, 13)),
                                      ("Hold on to my scarf", "You said you'd stay close")):
            self.assertFalse(action["countsAsAnswer"])
            self.assertEqual(action["score"], 0)
            self.assertEqual(action["story"]["next"], third[path[0]]["story"]["id"])
            self.assertEqual(third[path[-1]]["story"]["next"], third[14]["story"]["id"])
            state = action["story"]["set"]
            callbacks = []
            for row in chapters["05-scene"]["items"]:
                cond = row.get("story", {}).get("condition")
                if cond:
                    self.assertEqual(cond["operator"], "==")
                    self.assertEqual(cond["variable"], "s73Scarf")
                    if state[cond["variable"]] == cond["value"]:
                        callbacks.append(row["name"])
            self.assertEqual(len(callbacks), 1)
            self.assertTrue(callbacks[0].startswith(line))
        comfort, = written_answers(key, "05-scene")
        self.assertTrue({"It's OK. I'm here.", "I won't let go.", "Yes, I'll stay."} <= comfort)
        self.assertTrue(chapters["06-scene"]["items"][1]["bg"].endswith("/pug.webp"))

    def test_candles_are_confirmed_before_the_balloon_order(self):
        key = "g_candle_mixup"
        chapter = dict(scenes(key))["02-scene"]
        self.assertIn("listen", chapter["requiredStoryFeatures"])
        call = chapter["items"][4]
        self.assertEqual((call["actor"], call["replyActor"], call["story"]["listen"]), ("Lily", "Jo", "call"))
        self.assertEqual([a["name"] for a in call["actions"] if a["isCorrect"]], ["13, right?"])
        order, = written_answers(key, "05-scene")
        self.assertTrue(all(" or " in x and re.search("13|thirteen", x.lower())
                            and re.search("30|thirty", x.lower()) for x in order))
        self.assertIn("Did you say thirty or thirteen balloons?", order)
        self.assertIn("Thirteen or thirty balloons?", order)
        self.assertTrue(all("balloons" in text for text in order))
        self.assertEqual(dict(scenes(key))["05-scene"]["items"][9]["name"], "Thirty.")

    def test_the_island_and_the_green_coat(self):
        directions, = written_answers("g_boat_tickets", "05-scene")
        self.assertIn("Go straight to the little blue boat, then turn left.", directions)
        self.assertIn("Go straight. Turn left at the blue boat.", directions)
        self.assertTrue(all("blue boat" in s and "left" in s and "right" not in s for s in map(str.lower, directions)))
        owner, = written_answers("g_pocket_hello", "05-scene")
        self.assertTrue({"My sister's!", "Esi's!", "It's my little sister's.", "It belongs to Esi!"} <= owner)
        self.assertTrue(all("Esi" in s or "sister" in s for s in owner))

    def test_when_to_rain_and_where_to_turn(self):
        key = "g_cloud_on_a_string"
        requests, = written_answers(key, "05-scene")
        self.assertIn("Rain here, please!", requests)
        self.assertIn("Could you water the flowers?", requests)
        self.assertTrue(all("please" in s.lower() or s.endswith("?") for s in requests))
        last = dict(scenes(key))["06-scene"]
        self.assertEqual(last["items"][0]["story"]["audio"]["effect"], "rain.mp3")
        key = "g_stove_on_skates"
        turn, = written_answers(key, "05-scene")
        self.assertTrue({"Turn right!", "Into the snowbank!"} <= turn)
        self.assertTrue(all("left" not in s and ("right" in s.lower() or "snow" in s.lower()) for s in turn))
        last = dict(scenes(key))["06-scene"]
        self.assertTrue(last["bg"].endswith("/drift.webp"))
        self.assertTrue(last["items"][1]["bg"].endswith("/06.webp"))

    def test_toy_orders_are_heard_before_the_courier_asks_again(self):
        key = 'g_two_red_boxes'
        chapters = dict(scenes(key))
        task, = [x for x in chapters['02-scene']['items'] if x['actions']]
        self.assertEqual((task['actor'], task['name'], task['replyActor']), ('Tom', 'A ship.', 'Nina'))
        self.assertEqual(task['story']['listen'], 'call')
        answer, = [a['name'] for a in task['actions'] if a['isCorrect']]
        self.assertIn('sail', answer)
        order = chapters['04-scene']['items']
        step = order[2]['story']
        self.assertNotIn('replyActor', order[2])
        self.assertEqual(step['puzzle']['kind'], 'voices')
        slot, = step['puzzle']['slots']
        self.assertEqual(slot['say'], 'A sheep, please.')
        correct, = [a for a in step['puzzle']['options'] if a['name'] == slot['answer']]
        self.assertTrue(correct['image'].endswith('/ear.webp'))
        self.assertEqual(order[4]['actor'], 'Nina')
        self.assertIn('ear', order[4]['name'])
        clarification, = written_answers(key, '05-scene')
        self.assertTrue({'Did you say a ship or a sheep?', 'Sheep or ship?'} <= clarification)
        self.assertFalse({'Can you repeat that?', 'Sorry?', 'Pardon?'} & clarification)

    def test_two_shifts_and_one_salad(self):
        key = 'g_moon_night_off'
        shift, = (r for r in dict(scenes(key))['05-scene']['items'] if r['dialogType'] == 'Talk')
        time, = written_answers(key, '06-scene')
        self.assertIn('The Leaves!', {a['name'] for a in shift['actions'] if a['isCorrect']})
        self.assertIn('Get up at sunrise.', time)
        self.assertFalse({'Sunrise.', 'At sunrise.', 'At dawn.'} & time)
        self.assertNotIn('At midnight.', time)
        meal, = written_answers('g_capybara_lunch', '05-scene')
        self.assertTrue({'A salad without onions, please.', 'Salad, no onions.'} <= meal)
        self.assertTrue(all('salad' in s.lower() and 'onion' in s for s in meal))

    def test_recipe_and_factory_orders(self):
        quantity, = written_answers('g_recipe_hats', '05-scene')
        self.assertTrue({'Half a cup.', 'We need half a cup of sugar.'} <= quantity)
        recipe = dict(scenes('g_recipe_hats'))['05-scene']['items']
        self.assertIn('three, half a cup, one spoonful', recipe[1]['name'])
        self.assertIn('eggs, sugar, cocoa', recipe[2]['name'])
        steps, = written_answers('g_left_shoes', '05-scene')
        self.assertTrue(all('right' in s.lower() and 'button' in s.lower() for s in steps))
        self.assertIn('Before you press the button, move the lever to the right.', steps)
        self.assertIn('Press the button after you move the lever to the right.', steps)
        self.assertNotIn('Press the button before you move the lever to the right.', steps)

    def test_chalk_rule_is_free_and_decides_the_result(self):
        key = 'g_chalk_lines'
        chapters = dict(scenes(key))
        third = chapters['03-scene']['items']
        rule = third[5]
        self.assertNotIn('mistakes', rule.get('story', {}))
        self.assertEqual(rule['replyActor'], 'Maya')
        self.assertEqual(len(rule['actions']), 2)
        for i, (value, winner) in enumerate([('in', "Maya's team did."), ('out', "Jay's team did.")]):
            action = rule['actions'][i]
            self.assertTrue(action['isCorrect'])
            self.assertFalse(action['countsAsAnswer'])
            self.assertEqual(action['score'], 0)
            self.assertEqual(action['story']['next'], third[6 + i]['story']['id'])
            self.assertEqual(third[6 + i]['story']['next'], third[8]['story']['id'])
            state = action['story']['set']
            self.assertEqual(state, {'s84Line': value})
            lines = []
            for scene in ['05-scene', '06-scene']:
                for item in chapters[scene]['items']:
                    cond = item.get('story', {}).get('condition')
                    if cond and state[cond['variable']] == cond['value']:
                        self.assertEqual(cond['operator'], '==')
                        lines.append(item['name'])
            self.assertEqual(len(lines), 5)
            self.assertEqual(lines[0], 'Maya, remind me. What did we agree about the line?')
            self.assertIn('big feet', lines[1])
            self.assertIn('your shot counts' if value == 'in' else "your shot doesn't count", lines[2])
            self.assertEqual(lines[-1], winner)
        proposal, = (r for r in chapters['04-scene']['items'] if r['dialogType'] == 'Talk')
        teams = {a['name'] for a in proposal['actions'] if a['isCorrect']}
        self.assertIn('How about three on three?', teams)
        self.assertNotIn("Let's play two on two.", teams)

    def test_exchange_and_calendar(self):
        exchange, = written_answers('g_tent_for_two', '05-scene')
        self.assertTrue({"I'd like to exchange it.", 'Can I exchange it?'} <= exchange)
        self.assertNotIn('Can I have a refund?', exchange)
        key = 'g_moving_day'
        chapters = dict(scenes(key))
        call = chapters['03-scene']['items'][3]
        self.assertEqual((call['story']['listen'], call['name']), ('call', 'May sixth.'))
        date = next(r for r in chapters['04-scene']['items'] if r['actions'])
        self.assertEqual(' '.join(date['story']['words']), 'I need the truck on June fifth.')
        request, = written_answers(key, '05-scene')
        self.assertIn('Could you repeat the full date?', request)
        self.assertNotIn('June fifth.', request)

    def test_dish_soap_and_haircut(self):
        what, = written_answers('g_bubbles_in_the_hall', '05-scene')
        self.assertIn('I put dish soap in the dishwasher.', what)
        self.assertTrue(all('dishwasher' in s and ('soap' in s or 'liquid' in s) for s in what))
        requests, = written_answers('g_pepper_haircut', '05-scene')
        self.assertIn("Can you cut Pepper's hair at ten?", requests)
        self.assertIn('Could you give Pepper a haircut at ten?', requests)
        self.assertNotIn('Could you give Pepper a haircut before noon?', requests)
        self.assertNotIn('Could you give Pepper a haircut at eleven thirty?', requests)
        self.assertFalse(any('at three' in s or 'at 3' in s for s in requests))

    def test_mail_recipients_and_lost_property(self):
        key = 'g_reply_all'
        chapters = dict(scenes(key))
        targets = [a['name'] for i in ['03-scene', '05-scene'] for r in chapters[i]['items']
                   if r['dialogType'] == 'Normal' for a in r['actions'] if a['isCorrect']]
        self.assertEqual(targets, ["I'll reply to everyone."])
        edit = chapters['05-scene']['items'][3]['story']['puzzle']
        self.assertEqual(edit['kind'], 'proofread')
        self.assertEqual([t if isinstance(t, str) else t['options'][t['answer']] for t in edit['tokens']],
                         ['To:', 'Leo and Ruby', 'Cc:', 'Nobody'])
        self.assertIn("Could you bring the projector?", written_answers(key, '05-scene')[0])
        asks, = written_answers('g_talking_bag', '05-scene')
        self.assertTrue({"What's inside?", 'What did you have in your bag?'} <= asks)
        self.assertFalse(any('parrot' in x.lower() for x in asks))

    def test_club_picnic_gear_is_hidden_until_size_is_known(self):
        key = 'g_floating_picnic'
        chapters = dict(scenes(key))
        message = chapters['03-scene']['items'][4]
        self.assertEqual((message['story']['listen'], message['replyActor']), ('call', 'Kim'))
        self.assertIn('gonna', message['name'])
        self.assertIn('wanna', message['name'])
        counter = chapters['05-scene']
        self.assertTrue(counter['bg'].endswith('/04.webp'))
        self.assertEqual(counter['items'][1]['actions'][0]['name'], 'A small, please.')
        self.assertTrue(counter['items'][3]['bg'].endswith('/05.webp'))
        gear, = written_answers(key, '05-scene')
        self.assertTrue(all(re.search('four|4', s) for s in gear))
        self.assertIn("I'll bring four life jackets to the dock.", gear)

    def test_frog_prop_and_a_question_for_the_finder(self):
        key = 'g_frog_crown'
        request = next(r for r in dict(scenes(key))['04-scene']['items'] if r['actions'])
        self.assertEqual(' '.join(request['story']['words']), 'Please give Flora a paper crown.')
        crown, = written_answers(key, '05-scene')
        self.assertTrue(all(re.search(r'\bthe crown with (?:a|the) red\b', s.lower()) for s in crown))
        self.assertIn('Return the crown with the red stone.', crown)
        places, = written_answers('g_magpie_alibi', '05-scene')
        self.assertTrue({'Where did you find it?', 'Where did you find the ring?'} <= places)
        self.assertFalse(any('did you found' in s for s in places))

    def test_time_clues_and_units_of_flour(self):
        date, = written_answers('g_five_minute_market', '05-scene')
        self.assertIn('Come at dawn on the first Saturday in May.', date)
        self.assertIn('Come on the first Saturday of May at sunrise.', date)
        self.assertTrue(all('first Saturday' in s and 'May' in s and
                            any(p in s.lower() for p in ['dawn', 'sunrise', 'sun comes up', 'sun rises'])
                            for s in date))
        quantity, = written_answers('g_giant_pancake', '05-scene')
        self.assertTrue({'We need three bags of flour.', 'Three bags of flour, please.'} <= quantity)
        self.assertFalse(any('bucket' in s or 'six' in s.lower() for s in quantity))

    def test_when_pedaling_can_stop(self):
        key = 'g_keep_pedaling'
        rows = dict(scenes(key))
        before = next(r for r in rows['04-scene']['items'] if r['actions'])
        self.assertEqual(' '.join(before['story']['words']), 'Keep pedaling until the green light comes on.')
        self.assertIn('green light comes on', rows['05-scene']['items'][0]['name'])
        after, = written_answers(key, '05-scene')
        self.assertIn('You can stop pedaling now.', after)
        self.assertFalse(any('stop to pedal' in s.lower() for s in after))

    def test_badges_and_the_literal_cake(self):
        answer, = written_answers('g_magic_badges', '05-scene')
        self.assertTrue(all('climber' in s for s in answer))
        key = 'g_when_pigs_fly'
        lines = dict(scenes(key))['05-scene']['items']
        cake = next(r for r in lines if r['name'] == 'Piece of cake!')
        self.assertNotIn('проще', cake['translates'][0]['name'].lower())
        meaning, = written_answers(key, '05-scene')
        self.assertIn('I meant it would be easy.', meaning)
        self.assertNotIn('A big piece, please.', meaning)

    def test_report_the_mark_and_pause_for_the_announcement(self):
        marks, = written_answers('g_fountain_whale', '05-scene')
        self.assertIn('She said her whale has a yellow star on its tail.', marks)
        self.assertIn('Lily told me her toy whale had a yellow star on his tail.', marks)
        self.assertTrue(all('yellow star' in s and 'tail' in s and
                            (' said ' in s or ' told me ' in s) for s in marks))
        key = 'g_tour_by_ferry'
        plan, = written_answers(key, '05-scene')
        self.assertIn("Let's pause when the light comes on.", plan)
        self.assertNotIn("Let's pause.", plan)
        self.assertIn('below the speaker', dict(scenes(key))['05-scene']['items'][1]['name'])

    def test_elephant_detour_and_predictions(self):
        routes, = written_answers('g_elephant_path', '05-scene')
        self.assertIn('They walk through here because the fence blocks their way to the pond.', routes)
        self.assertTrue(all('through ' in s and 'because ' in s.lower() and 'fence ' in s for s in routes))
        forecast, = written_answers('g_leonardos_apprentice', '05-scene')
        self.assertIn("I think it'll land on the table.", forecast)
        self.assertIn('It would land more gently.', forecast)
        self.assertNotIn('It landed on the table.', forecast)

    def test_screen_deadline_and_late_reveals(self):
        requests, = written_answers('g_bed_by_window', '05-scene')
        self.assertIn('Could you move the screen by six?', requests)
        self.assertIn('Would you mind pulling the screen back before six?', requests)
        self.assertTrue(all('screen' in s and (' by ' in s or ' before ' in s) for s in requests))
        for key, line in [('g_fountain_whale', 5), ('g_elephant_path', 3),
                          ('g_bed_by_window', 3)]:
            scene = dict(scenes(key))['06-scene']
            self.assertFalse(scene['bg'].endswith('/06.webp'))
            self.assertFalse(any(r.get('bg') for r in scene['items'][:line-1]))
            self.assertTrue(scene['items'][line-1]['bg'].endswith('/06.webp'))

        flight = dict(scenes("g_leonardos_apprentice"))["06-scene"]
        self.assertNotIn("/06.webp", json.dumps([flight["bg"], flight["items"][:5]]))
        self.assertEqual(flight["items"][5]["actor"], "Pietro")
        self.assertTrue(flight["items"][6]["bg"].endswith("/06.webp"))

    def test_the_letter_or_the_drawing(self):
        key = 'g_ink_on_your_cuff'
        chapters = dict(scenes(key))
        for i in range(2, 7):
            portraits = {actor['id']: actor['image'] for actor in chapters[f'0{i}-scene']['actors']}
            self.assertEqual(portraits, {'Lea': '/story/s104/img/lea.webp', 'Theo': '/story/s104/img/theo.webp'})
            for image in portraits.values():
                self.asset(image)
        self.assertIn('two dots for eyes', chapters['04-scene']['items'][4]['name'])
        question, = written_answers(key, '05-scene')
        self.assertIn('May I ask why you drew a snail?', question)
        self.assertIn('May I ask why a snail?', question)
        self.assertIn('Would you mind if I asked why you chose a snail?', question)
        self.assertIn('Could you tell me the story behind the blue snail?', question)
        self.assertNotIn('Did you write to me?', question)
        scarf = chapters['05-scene']['items'][-1]
        self.assertIn('scarf, too', scarf['name'])
        self.assertEqual(scarf['bg'], chapters['06-scene']['bg'])
        self.assertTrue(scarf['bg'].endswith('/scarf.webp'))
        self.asset(scarf['bg'])
        self.assertEqual(scarf['story']['audio']['effect'], 'pen.mp3')
        last = chapters['06-scene']['items']
        labels = {line['story']['id']: i for i, line in enumerate(last)
                  if line.get('story', {}).get('id')}
        self.assertEqual(set(labels), {'letter', 'drawing', 'together', 'when', 'invited'})
        self.assertEqual(len(last[0]['actions']), 2)
        self.assertEqual({a['story']['next'] for a in last[0]['actions']}, {'letter', 'drawing'})
        for action in last[0]['actions']:
            self.assertFalse(action['countsAsAnswer'])
            self.assertTrue(action['isCorrect'])
            self.assertEqual(action['score'], 0)
            target = action['story']['next']
            i, path = labels[target], []
            self.assertTrue(last[i]['bg'].endswith(f'/{target}.webp'))
            self.asset(last[i]['bg'])
            while last[i]['dialogType'] != 'Talk':
                self.assertNotIn(i, path)
                path.append(i)
                following = last[i].get('story', {}).get('next')
                i = labels[following] if following else i + 1
            self.assertEqual(path, ([1, 2] if target == 'letter' else [3, 4]) + [5, 6, 7])
            self.assertEqual(i, 8)
            self.assertEqual([last[j].get('story', {}).get('audio', {}).get('effect') for j in path]
                             .count('pen.mp3'), 1)
            self.assertTrue(last[path[2]]['bg'].endswith('/06.webp'))
            self.assertTrue(last[path[-1]]['bg'].endswith('/ink.webp'))
            self.asset(last[path[-1]]['bg'])

    def test_lea_can_invite_theo_or_hear_the_invitation_on_skip(self):
        scene = dict(scenes('g_ink_on_your_cuff'))['06-scene']
        self.assertIn('talk', scene['requiredStoryFeatures'])
        task, = [row for row in scene['items'] if row['dialogType'] == 'Talk']
        self.assertEqual(task['replyActor'], 'Lea')
        self.assertNotIn('same table', task['name'].lower())
        self.assertNotIn('words', task['story'])
        self.assertEqual(task['story']['mistakes']['hintAfter'], 2)
        self.assertFalse(task['story']['mistakes']['penalty'])
        answers = {answer_key(a['name']) for a in task['actions']}
        self.assertEqual(len(answers), len(task['actions']))
        for text in ('Same table tomorrow?', 'Would you like to share this table again tomorrow?',
                     'Can we meet here tomorrow?', 'I was hoping we could sit here again tomorrow.'):
            self.assertIn(answer_key(text), answers)
        for text in ('Do you mind if I sit here?', 'Meet me here today.', 'Same table next week?'):
            self.assertNotIn(answer_key(text), answers)
        # On skip, the player hears Lea's example after the retry line is skipped.
        # On success, every accepted answer leads directly to Theo.
        retry, example, response, ending = scene['items'][scene['items'].index(task) + 1:]
        self.assertEqual(task['story']['onMiss'], retry['story']['id'])
        self.assertEqual((example['actor'], example['name']), ('Lea', 'Same table tomorrow?'))
        self.assertNotIn('next', task['story'])
        self.assertNotIn('next', example.get('story', {}))
        self.assertTrue(all(a['isCorrect'] and a['story']['next'] == response['story']['id']
                            for a in task['actions']))
        self.assertEqual(response['actor'], 'Theo')
        self.assertIn('mailman', response['name'])
        self.assertEqual((ending['actor'], ending['name']), ('Lea', "Let's give him the day off."))

    def test_what_vera_saw_and_what_ada_regrets(self):
        sighting, = written_answers('g_postman_at_war', '05-scene')
        self.assertIn('Vera saw someone carrying a red thermos toward North Station.', sighting)
        self.assertIn('Someone with a red thermos was seen heading towards North Station.', sighting)
        self.assertTrue(all('North Station' in s and 'red thermos' in s and
                            'Ruth' not in s and 'train' not in s for s in sighting))
        regret, = written_answers('g_letters_from_sunday', '05-scene')
        self.assertIn("I wish I'd told you sooner that I was scared.", regret)
        self.assertIn('If only I had told you how afraid I was.', regret)
        self.assertNotIn("I wish I'd canceled dinner.", regret)

    def test_responsibility_and_both_clearances(self):
        log, = written_answers('g_right_to_forget', '05-scene')
        self.assertIn('The original memory was erased by the server owner.', log)
        self.assertIn('The owner of the server deleted the original recording.', log)
        self.assertTrue(all('owner' in s and 'original' in s.lower() and 'client' not in s for s in log))
        agreement, = written_answers('g_waiting_for_ice', '05-scene')
        self.assertIn("We'll share the berth until both ships are cleared to leave.", agreement)
        self.assertIn("We'll stop sharing the berth provided that both ships are cleared to leave.", agreement)
        self.assertNotIn("We'll share the berth until one ship is cleared to leave.", agreement)

    def test_what_the_mayor_promised(self):
        key = 'g_mayors_ribbon'
        chapters = dict(scenes(key))
        recording, = [r for r in chapters['03-scene']['items'] if r['actions']]
        self.assertEqual(recording['story']['listen'], 'call')
        self.assertEqual(recording['actor'], 'Ines')
        self.assertEqual(recording['replyActor'], 'Ruth')
        self.assertEqual(recording['name'], "We'll open the bridge… to bikes, too.")
        questions, = written_answers(key, '05-scene')
        self.assertIn('Can cyclists ride all the way across the bridge today?', questions)
        self.assertIn('Will people have to get off their bikes to cross the bridge today?', questions)
        self.assertIn('As of today, can cyclists ride across the bridge without dismounting?', questions)
        self.assertTrue(all('today' in s.lower() for s in questions))
        self.assertNotIn('Can cyclists walk across today?', questions)

    def test_broadcast_permission_has_a_scope(self):
        key = 'g_off_the_record'
        consent, = written_answers(key, '05-scene')
        self.assertIn('May we air just the new ending and credit you by name?', consent)
        self.assertIn('Can we put just the new ending on the record?', consent)
        self.assertTrue(all(re.search(r'\b(only|just) the (new|second|purple)\b', s.lower())
                            for s in consent))
        self.assertNotIn('May we use the interview?', consent)
        scene = dict(scenes(key))['05-scene']['items']
        self.assertIn('Leave everything else out.', scene[-1]['name'])

    def test_two_heights_and_a_pause(self):
        key = 'g_room_for_two_pianos'
        chapters = dict(scenes(key))
        early = [r['name'] for r in chapters['02-scene']['items'] if r['actor'] == 'Vera']
        self.assertEqual(early.count('By all means, take it.'), 2)
        items = chapters['03-scene']['items']
        self.assertGreaterEqual(items[3]['story']['audio']['pauseMs'], 1000)
        self.assertEqual(items[4]['name'], early[0])
        self.assertEqual(items[4]['story']['listen'], 'call')
        seat = chapters['04-scene']
        self.assertTrue(seat['bg'].endswith('/03.webp'))
        self.assertTrue(seat['items'][3]['bg'].endswith('/04.webp'))
        offers, = written_answers(key, '05-scene')
        self.assertIn('How about we check both heights together?', offers)
        self.assertNotIn('Give me the stool.', offers)

    def test_guided_replies_before_the_first_independent_attempt(self):
        for key, chapter, actor, phrase in [
            ('g_modal_kingdom', '03-scene', 'Sir Arthur',
             'The new law says I must challenge every dragon.'),
            ('g_great_escape', '04-scene', 'Ruby',
             'This belt is holding the door shut.'),
        ]:
            chapters = dict(scenes(key))
            lines = chapters[chapter]['items']
            task, = [line for line in lines if 'words' in line.get('story', {})]
            script = task['story']
            self.assertEqual(task['replyActor'], actor)
            self.assertEqual(' '.join(script['words']), phrase)
            self.assertEqual([a['name'] for a in task['actions']], [phrase])
            self.assertNotIn(phrase, script['mistakes']['hint'])
            self.assertEqual(script['onMiss'], lines[lines.index(task) + 1]['story']['id'])
            self.assertTrue(any(line['actions'] for name, scene in chapters.items()
                                if name < chapter for line in scene['items']))
            first = next(name for name, scene in chapters.items()
                         if any(line['dialogType'] == 'Write' for line in scene['items']))
            self.assertLess(chapter, first)


if __name__ == "__main__":
    unittest.main()
