"""Ducklings count the boots on their feet before adding the one on the pond."""
import unittest

import check_story_translations as audit
from story_actions import sequence
from test_story_actions import accepted, lines, scene, script
from test_story_genres import after_reply, answer_key

try:
    from PIL import Image
except ImportError:
    Image = None


KEY = "g_ten_boots"


class TenBoots(unittest.TestCase):
    def test_kit_sees_the_same_feet_on_a_retry(self):
        audit.check_story(KEY)
        self.assertEqual(list(sequence(KEY)), "choice words talk write place write".split())
        first, jump, path, count = [lines("s64", n) for n in range(1, 5)]
        self.assertEqual(first[1]["image"], jump[0]["image"])
        self.assertEqual(jump[0]["name"], "Two feet. Two boots.")
        self.assertEqual(accepted(path[4]), {"one"})
        self.assertEqual(script(count[3])["words"], ["How", "many", "boots?"])
        self.assertNotIn("how many", count[3]["name"].lower())
        self.assertEqual(after_reply(count, count[3]), count[5])
        self.assertNotIn("nine", " ".join(r["name"] for r in count[:7]).lower())
        self.assertNotIn("nine", audit.read(f"module/{KEY}.json")["description"].lower())
        for rows, i, asset in [(path, 4, "04"), (count, 6, "group"), (lines("s64", 6), 10, "leaf")]:
            self.assertEqual(rows[i]["replyActor"], "Kit")
            self.assertEqual(rows[i]["actor"], "Max")
            self.assertEqual(rows[i-1]["bg"], f"/story/s64/bg/{asset}.webp")
            self.assertEqual({r["image"] for r in rows[i-1:i+2]}, {rows[i-1]["bg"]})
            self.assertEqual(script(rows[i])["onMiss"], script(rows[i+1])["id"])
        self.assertIn("eight", count[7]["name"].lower())
        talk, retry, model, missing = count[6:10]
        self.assertNotIn("next", script(talk))
        self.assertEqual(model["image"], talk["image"])
        self.assertEqual((model["actor"], model["name"]), ("Kit", "Nine."))
        self.assertEqual({script(a)["next"] for a in talk["actions"]}, {script(missing)["id"]})
        self.assertIn("missing", missing["name"])

    @unittest.skipIf(Image is None, "Pillow is needed to sample the illustrated feet")
    def test_four_pairs_and_maxs_bare_foot(self):
        # Interior points of each boot, not red highlights reflected in the puddles.
        groups = {
            "07": ([(89,171),(111,171),(196,159),(218,159),(298,179),(323,179),
                    (133,328),(168,325),(243,331),(280,331)], []),
            "04": ([(38,287),(84,287),(294,303)], [(221,233)]),
            "group": ([(89,161),(117,161),(191,152),(223,152),(307,162),(331,162),
                       (128,317),(159,317),(299,330)], [(241,301)]),
            "leaf": ([(201,173),(232,174),(306,181),(341,182)], []),
            "again": ([(85,274),(159,241),(243,250),(299,293)], []),
        }
        for key, (boots, feet) in groups.items():
            with self.subTest(frame=key), Image.open(audit.ROOT / f"story/s64/bg/{key}.webp") as img:
                self.assertEqual(img.size, (406, 406))
                for point in boots + feet:
                    red, green, blue = img.getpixel(point)[:3]
                    self.assertGreater(red, blue + 70)
                    if point in feet:
                        self.assertGreater(green, blue + 60)
                    else:
                        self.assertGreater(red, green + 70)
                        self.assertLess(abs(green - blue), 50)

    def test_on_their_feet_in_all_and_a_different_noun(self):
        ui = audit.read(f"module/{KEY}.json")["storyTranslations"]
        prior = set()
        cases = {
            4: (["9", "9 boots", "Nine.", "Nine boots.", "We've got nine on.", "We are wearing nine boots.",
                 "We have nine boots on.", "I counted nine."], ["Ten.", "Nine boot.", "Nine feet."]),
            5: (["Ten.", "Ten boots.", "I see ten.", "We have ten boots in all!"],
                ["Nine.", "Ten boats.", "One boot."]),
            6: (["One.", "One boat.", "There's one boat."], ["One boot.", "Ten.", "One leaf."]),
        }
        for n in range(1, 7):
            for row in lines("s64", n):
                if row["dialogType"] in {"Talk", "Write"}:
                    yes, no = cases[n]
                    forms = accepted(row)
                    if n != 4:
                        self.assertTrue(all(not any(c.isdigit() for c in f) for f in forms))
                    self.assertEqual(len(forms), len(row["actions"]))
                    self.assertTrue(forms.isdisjoint(prior))
                    self.assertTrue(forms.issuperset(map(answer_key, yes)))
                    self.assertTrue(forms.isdisjoint(map(answer_key, no)))
                    self.assertNotIn("words", script(row))
                    model, = script(row)["results"]["words"]
                    self.assertIn(answer_key(model["name"]), forms)
                    help_ = script(row)["mistakes"]
                    self.assertFalse(help_["penalty"])
                    self.assertEqual(help_["hintAfter"], 2)
                    self.assertEqual(ui[help_["hint"]], {
                        a["lang"].split("-")[0]: f'✓ {model["name"]} · {a["name"]}'
                        for a in model["translates"]})
                prior.add(answer_key(row["name"]))

    def test_the_frog_gives_the_boot_back_before_we_count_boats(self):
        cast = {a["id"]: a for a in scene("s64", 6)["actors"]}
        finale = lines("s64", 6)
        self.assertEqual(script(finale[4])["puzzle"]["kind"], "place")
        self.assertNotIn("replyActor", finale[4])
        self.assertEqual(after_reply(finale, finale[4]), finale[6])
        self.assertTrue(finale[7]["bg"].endswith("/return.webp"))
        self.assertEqual(script(finale[7])["audio"]["effect"], "leaf.mp3")
        self.assertEqual(finale[8]["actor"], "FrogBoat")
        self.assertIn("Your boot", finale[8]["name"])
        self.assertTrue(cast["FrogBoat"]["image"].endswith("/captain.webp"))
        for k in ["name", "voice", "sex"]:
            self.assertEqual(cast["FrogBoat"][k], cast["Frog"][k])
        self.assertEqual(finale[9]["name"], "Max puts it on.")
        self.assertIn("boats", finale[10]["name"])
        self.assertEqual(after_reply(finale, finale[10])["actor"], "FrogBoat")
        self.assertTrue(finale[-1]["bg"].endswith("/again.webp"))
        self.assertEqual(script(finale[-1])["audio"], script(lines("s64", 2)[-1])["audio"])
        self.assertNotEqual(script(finale[-1])["audio"], script(lines("s64", 3)[0])["audio"])
