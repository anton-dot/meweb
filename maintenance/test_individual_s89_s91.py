"""Two different audiences in one email thread and two jobs in a voice message."""
from itertools import product
import unittest

from story_actions import sequence
from test_story_actions import accepted, lines, scene, script
from test_story_genres import after_reply, answer_key


class Invitations(unittest.TestCase):
    def test_correct_both_fields_before_writing(self):
        self.assertEqual(list(sequence("g_reply_all")), ["choice", "words", "proofread", "write"])
        self.assertEqual(accepted(lines("s89", 3)[5]), {"i'll reply to everyone"})
        rows = lines("s89", 5)
        field = rows[3]
        self.assertNotIn("replyActor", field)
        self.assertEqual(script(field)["onMiss"], script(rows[4])["id"])
        self.assertEqual(after_reply(rows, field), rows[5])
        board = script(field)["puzzle"]
        to, cc = board["tokens"][1::2]
        possible = product(range(len(to["options"])), range(len(cc["options"])))
        for i, j in possible:
            delivered = (to["options"][i], cc["options"][j])
            self.assertEqual((i, j) == (to["answer"], cc["answer"]), delivered == ("Leo and Ruby", "Nobody"))
        self.assertEqual(board["demo"], [1, "w1", 3, "w1"])
        self.assertEqual(rows[6]["replyActor"], "Ava")
        self.assertIn(answer_key("Leo, Ruby, could you bring the projector?"), accepted(rows[6]))
        self.assertNotIn(answer_key("I'll email Leo and Ruby."), accepted(rows[6]))

    def test_the_second_rabbit_gets_a_copy(self):
        self.assertTrue(scene("s89", 5)["bg"].endswith("/yard.webp"))
        end = scene("s89", 6)
        rows = end["items"]
        self.assertTrue(end["bg"].endswith("/05.webp"))
        self.assertEqual(script(rows[0])["audio"]["effect"], "projector.mp3")
        self.assertTrue(rows[1]["bg"].endswith("/rabbit.webp"))
        self.assertTrue(rows[3]["bg"].endswith("/06.webp"))
        self.assertTrue(all("/img/" in a["image"] for a in end["actors"]))
        self.assertIn("copy", rows[-1]["name"])


class Picnic(unittest.TestCase):
    def test_find_the_friend_before_picking_his_size(self):
        self.assertEqual(list(sequence("g_floating_picnic")), ["choice", "words", "missing", "choice", "talk", "write"])
        rows = lines("s91", 4)
        row = rows[9]
        board = script(row)["puzzle"]
        before, after = ({c["name"]: c["image"] for c in board[k]} for k in ("before", "after"))
        self.assertEqual(set(before), set(board["options"]))
        self.assertEqual(len(set(before.values())), 4)
        self.assertLess(after.items(), before.items())
        self.assertEqual(set(before) - set(after), {"Ben"})
        self.assertEqual(board["demo"], ["look", board["options"].index("Ben")])
        self.assertEqual(script(row)["onMiss"], script(rows[10])["id"])
        self.assertEqual(after_reply(rows, row)["name"], "Ben! Can we add him?")
        self.assertIn("Ben wears a small", rows[4]["name"])
        self.assertEqual(accepted(lines("s91", 5)[1]), {"a small please"})

    def test_after_a_new_call_kim_promises_her_share(self):
        rows = lines("s91", 5)
        self.assertEqual(script(rows[4])["listen"], "call")
        self.assertIn("gonna get the paddles", rows[4]["name"])
        self.assertIn("wanna bring", rows[4]["name"])
        self.assertNotIn("jacket", rows[5]["name"])
        self.assertEqual(rows[5]["replyActor"], "Kim")
        answers = accepted(rows[5])
        self.assertIn("i'm gonna bring all four life jackets", answers)
        self.assertFalse(any("paddle" in t or "canoe" in t for t in answers))
        self.assertEqual(script(after_reply(rows, rows[7]))["audio"]["effect"], "splash.mp3")
        end = scene("s91", 6)
        self.assertEqual([p.split("/")[-1] for p in [end["bg"], end["items"][2]["bg"], end["items"][4]["bg"]]],
                         ["paddle.webp", "net.webp", "lunch.webp"])
